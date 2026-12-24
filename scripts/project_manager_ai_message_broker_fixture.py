"""In-memory synthetic broker rehearsal, never operational authority.

Only the existing public synthetic source/view is accepted. Caller-supplied
actor/owner context and clock are fixture assumptions, NOT authentication.
No HTTP, model calls, filesystem, durable custody or project writes.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
from threading import Lock

from project_manager_ai_message_text_view import (
    SOURCE, SourcePin, SLOTS, MAX_RECEIPT_BYTES, prepare, review,
)

WORK_ID = "PM-036-PCP-BROKER-001"
VIEW_SHA = "6299e57e490bb0013cb9c94135bb44239029e470d6473a1c84b5c43855792caf"
OWNER = "mock-owner"
MAX_TTL = 300
MAX_TIME = 2**63 - 1
_ID = re.compile(r"mock-[a-z0-9][a-z0-9-]{0,62}")


def _ident(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _time(value):
    return type(value) is int and 0 <= value <= MAX_TIME


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Grant:
    grant_id: str
    actor_id: str
    slot: str
    source: SourcePin
    view_sha256: str
    issued_at: int
    expires_at: int
    operations: tuple


@dataclass(frozen=True)
class OwnerConsent:
    owner_id: str
    grant_sha256: str
    approved: bool


@dataclass(frozen=True)
class ActorContext:
    """Injected trusted fixture context, separate from body/receipt claims."""
    grant_id: str
    actor_id: str
    slot: str


@dataclass(frozen=True)
class Revocation:
    owner_id: str
    grant_sha256: str


@dataclass(frozen=True)
class Head:
    count: int
    sha256: str


@dataclass(frozen=True)
class Event:
    kind: str
    grant_id: str
    request_id: str
    evidence_sha256: str
    classification: str
    at: int


@dataclass(frozen=True)
class Snapshot:
    head: Head
    last_write_time: int
    events: tuple


@dataclass(frozen=True)
class Result:
    reason: str
    head: Head
    observation: str | None = None
    content: str | None = None
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False


def grant_sha256(g):
    if (type(g) is not Grant or not _ident(g.grant_id) or not _ident(g.actor_id)
            or g.actor_id in (OWNER, g.grant_id)
            or type(g.slot) is not str or g.slot not in SLOTS
            or type(g.source) is not SourcePin or g.source != SOURCE
            or type(g.source.byte_count) is not int
            or any(type(v) is not str for v in (g.source.revision, g.source.blob_sha, g.source.sha256))
            or type(g.view_sha256) is not str or g.view_sha256 != VIEW_SHA
            or not _time(g.issued_at) or not _time(g.expires_at)
            or not 1 <= g.expires_at - g.issued_at <= MAX_TTL
            or type(g.operations) is not tuple or any(type(v) is not str for v in g.operations)
            or g.operations not in (("read",), ("read", "receipt"))):
        raise ValueError("fixture grant scope")
    return _digest({"work_id": WORK_ID, "grant": asdict(g)})


class BrokerFixture:
    """Explicit local calls only. All state is lost on new instance/restart."""

    def __init__(self, raw, presented, grants, consents):
        view = prepare(raw, SOURCE, SOURCE)
        if (view.content is None or type(presented) is not str or presented != view.content
                or hashlib.sha256(presented.encode("utf-8")).hexdigest() != VIEW_SHA):
            raise ValueError("fixture source/view mismatch")
        if (type(grants) is not tuple or not 1 <= len(grants) <= 2
                or type(consents) is not tuple or len(consents) != len(grants)):
            raise ValueError("fixture grant scope")
        pins = tuple(grant_sha256(g) for g in grants)
        if (len({g.grant_id for g in grants}) != len(grants)
                or len({g.actor_id for g in grants}) != len(grants)
                or len({g.slot for g in grants}) != len(grants)):
            raise ValueError("fixture grant conflict")
        if any(type(c) is not OwnerConsent or type(c.owner_id) is not str or c.owner_id != OWNER
               or type(c.grant_sha256) is not str or c.grant_sha256 != pin
               or c.approved is not True for c, pin in zip(consents, pins)):
            raise ValueError("fixture owner consent")
        self._raw, self._view, self._grants = raw, presented, grants
        self._lock = Lock()
        self._state = Snapshot(
            Head(0, _digest({"work_id": WORK_ID, "grants": pins, "view": VIEW_SHA})),
            max(g.issued_at for g in grants), (),
        )

    def snapshot(self):
        """Operator fixture observation, not an external read endpoint."""
        with self._lock:
            return self._state

    def _result(self, reason, observation=None, content=None):
        return Result(reason, self._state.head, observation, content)

    def _common(self, expected, now):
        if (type(expected) is not Head or type(expected.count) is not int
                or type(expected.sha256) is not str or expected != self._state.head):
            return "stale_head"
        if not _time(now) or now < self._state.last_write_time:
            return "clock_unknown_or_rollback"
        return None

    def _grant(self, actor, operation, now):
        if (type(actor) is not ActorContext or not _ident(actor.grant_id)
                or not _ident(actor.actor_id) or type(actor.slot) is not str):
            return None, "actor_context_unknown"
        g = next((x for x in self._grants if x.grant_id == actor.grant_id), None)
        if g is None or (g.actor_id, g.slot) != (actor.actor_id, actor.slot):
            return None, "actor_scope_mismatch"
        if operation not in g.operations:
            return None, "operation_denied"
        if any(e.kind == "revoke" and e.grant_id == g.grant_id for e in self._state.events):
            return None, "revoked"
        if not g.issued_at <= now < g.expires_at:
            return None, "not_active"
        return g, None

    def _append(self, event):
        old = self._state
        head = Head(old.head.count + 1, _digest({"previous": asdict(old.head), "event": asdict(event)}))
        self._state = Snapshot(head, event.at, old.events + (event,))

    def read(self, expected, actor, now):
        """Pure observed-state read; no receipt, counter, lease or write."""
        with self._lock:
            reason = self._common(expected, now)
            if reason:
                return self._result(reason)
            _, reason = self._grant(actor, "read", now)
            if reason:
                return self._result(reason)
            return self._result("synthetic_read_only", content=self._view)

    def submit(self, expected, actor, now, request_id, receipt):
        """Separate conceptual write, bounded local history; not an HTTP API."""
        with self._lock:
            reason = self._common(expected, now)
            if reason:
                return self._result(reason)
            g, reason = self._grant(actor, "receipt", now)
            if reason:
                return self._result(reason)
            if not _ident(request_id) or type(receipt) is not bytes or not 1 <= len(receipt) <= MAX_RECEIPT_BYTES:
                return self._result("receipt_scope_or_size")
            digest = hashlib.sha256(receipt).hexdigest()
            old = next((e for e in self._state.events if e.kind == "receipt" and e.grant_id == g.grant_id), None)
            if old:
                if (old.request_id, old.evidence_sha256) == (request_id, digest):
                    return self._result("exact_replay", old.classification)
                return self._result("terminal_receipt_conflict")
            r = review(self._raw, SOURCE, SOURCE, self._view, ((g.slot, receipt),))
            if (r.status != "HOLD" or not r.source_bytes_checked or not r.display_matches
                    or r.execution_allowed is not False or r.model_bytes_verified is not False
                    or r.identity_verified is not False or r.provenance_verified is not False
                    or len(r.observations) != 1
                    or r.observations[0].slot != g.slot):
                return self._result("review_unexpected")
            classification = r.observations[0].classification
            if classification not in ("TEXT_MATCH_ONLY", "UNKNOWN", "REJECT"):
                return self._result("review_unexpected")
            # Persist no arbitrary receipt/body here, only metadata + digest.
            # First bounded attempted receipt is terminal even for unknown/reject.
            self._append(Event("receipt", g.grant_id, request_id, digest, classification, now))
            return self._result("synthetic_receipt_observed", classification)

    def revoke(self, expected, owner_context, now):
        """Separate fixture-owner action; never inferred from a receipt."""
        with self._lock:
            reason = self._common(expected, now)
            if reason:
                return self._result(reason)
            if (type(owner_context) is not Revocation or type(owner_context.owner_id) is not str
                    or owner_context.owner_id != OWNER
                    or type(owner_context.grant_sha256) is not str):
                return self._result("revocation_scope_unknown")
            g = next((x for x in self._grants if grant_sha256(x) == owner_context.grant_sha256), None)
            if g is None:
                return self._result("revocation_pin_mismatch")
            if any(e.kind == "revoke" and e.grant_id == g.grant_id for e in self._state.events):
                return self._result("already_revoked")
            self._append(Event("revoke", g.grant_id, g.grant_id,
                               _digest(asdict(owner_context)), "REVOKED", now))
            return self._result("synthetic_revoked")
