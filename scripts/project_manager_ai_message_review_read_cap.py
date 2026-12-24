"""Disposable six-read cap rehearsal; never an operational tool dispatcher.

This is a fixed synthetic plan with trusted temporary POSIX custody. No network,
credentials, arbitrary callback or provider route exists. Caller-retained pins
and injected context are hypotheses, not authenticated grants, clocks or a
separate trust domain. A consumed attempt is not refunded by parsing failure.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import tempfile
from threading import Lock

from project_manager_ai_message_broker_custody import CustodyError, canonical, digest, require
from project_manager_ai_message_broker_fixture import Head
from project_manager_ai_message_broker_witness import MAX_BYTES, _create

PILOT = "PM-036-PCP-DIRECT-RETURN-014"
PREFIX = "pm036-review-cap-"
REPO = "mock-owner/mock-review"
REV = "a" * 40  # symbolic, not a real commit
GRANT = "mock-review-grant"
SESSION = "mock-review-session"
OP = "mock_get_file_contents"
PATHS = tuple(f"fixtures/mock-review-{n:02}.txt" for n in range(1, 7))
LIMIT = len(PATHS)
ISSUED = 100
EXPIRES = 700  # virtual clock seconds; not a wall-clock assertion


@dataclass(frozen=True)
class Request:
    grant: str
    session: str
    repo: str
    revision: str
    operation: str
    path: str


@dataclass(frozen=True)
class Context:
    now: int = ISSUED
    approved: bool = True
    budget_known: bool = True
    deadline_known: bool = True
    extra_cost_ore: int = 0
    stopped: bool = False
    revoked: bool = False


@dataclass(frozen=True)
class Readout:
    reason: str
    pin: Head | None = None
    attempts: int = 0
    observed: int = 0
    pending: bool = False
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


def request(index):
    require(type(index) is int and 0 <= index < LIMIT, "item_scope")
    return Request(GRANT, SESSION, REPO, REV, OP, PATHS[index])


def _blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def mock_response(index):
    """Fixed local response bytes; never calls a provider."""
    q = request(index)
    content = f"Synthetic review data {index + 1}\n"
    raw = content.encode("utf-8")
    return canonical({"result": {"content": [
        {"type": "text", "text": f"successfully downloaded text file (SHA: {_blob(raw)})"},
        {"type": "resource", "resource": {"text": content, "mimeType": "text/plain",
                                         "uri": f"mock://{q.repo}/{q.revision}/{q.path}"}},
    ]}})


BINDING = digest(canonical({"pilot": PILOT, "requests": [asdict(request(i)) for i in range(LIMIT)],
                            "responses": [digest(mock_response(i)) for i in range(LIMIT)],
                            "limit": LIMIT, "issued": ISSUED, "expires": EXPIRES, "extra_cost_ore": 0}))
GENESIS = Head(0, digest(canonical({"pilot": PILOT, "binding": BINDING})))
_OUTCOMES = ("captured_exact", "schema_or_bytes_hold", "response_unknown", "context_after_attempt_hold")


def _same_pin(a, b):
    return type(a) is Head and type(a.count) is int and type(a.sha256) is str and a == b


def _same_request(a, b):
    return type(a) is Request and all(type(v) is str for v in asdict(a).values()) and a == b


def _context(c, previous):
    return (type(c) is Context and type(c.now) is int and ISSUED <= c.now < EXPIRES
            and c.now >= previous and c.approved is True and c.budget_known is True
            and c.deadline_known is True and type(c.extra_cost_ore) is int and c.extra_cost_ore == 0
            and c.stopped is False and c.revoked is False)


def _record(prior, now, outcome=None):
    index = prior.count // 2
    require(0 <= index < LIMIT and type(now) is int and ISSUED <= now < EXPIRES,
            "record_scope")
    attempt = prior.count % 2 == 0
    require((attempt and outcome is None) or (not attempt and type(outcome) is str and outcome in _OUTCOMES), "record_kind")
    fields = {"pilot": PILOT, "binding": BINDING, "prior": asdict(prior), "at": now,
              "request": asdict(request(index)), "kind": "attempt" if attempt else "observation"}
    if not attempt:
        fields["outcome"] = outcome
        # No raw response storage, and no fabricated provider receipt.
        fields["mock_response_sha256"] = digest(mock_response(index)) if outcome == "captured_exact" else None
    raw = canonical(fields)
    require(0 < len(raw) <= MAX_BYTES, "record_capacity")
    return raw, Head(prior.count + 1, digest(raw))


@dataclass(frozen=True)
class _State:
    pin: Head
    last_time: int
    terminal: bool

    @property
    def attempts(self):
        return (self.pin.count + 1) // 2

    @property
    def pending(self):
        return bool(self.pin.count % 2)

    @property
    def observed(self):
        return self.pin.count // 2 - int(self.terminal)


def _name(count):
    return f"record-{count:02}.json"


class ReviewReadCapFixture:
    """External-to-model *local rehearsal*, no authority or actual dispatch API.

    Every synthetic reservation precedes observation. One unresolved attempt
    blocks the entire remaining plan. An invalid preflight is denied without
    mutation; the supervising caller must stop (it is not a new grant).
    """
    def __init__(self, root):
        self.root = Path(root).absolute()
        require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_fixture_only")
        require(self.root.name.startswith(PREFIX) and self.root.parent.resolve() == Path(tempfile.gettempdir()).resolve()
                and self.root.is_dir() and not self.root.is_symlink(), "disposable_root_required")
        self._active = None
        self._local_lock = Lock()

    def _state(self):
        require(self.root.is_dir() and not self.root.is_symlink(), "root_unavailable")
        try:
            entries = set()
            with os.scandir(self.root) as items:
                for item in items:
                    require(len(entries) < 2 * LIMIT and item.is_file(follow_symlinks=False), "inventory_extent_or_type")
                    entries.add(item.name)
            require(entries == {_name(n) for n in range(1, len(entries) + 1)}, "nonprefix_inventory")
            pin, last, terminal = GENESIS, ISSUED, False
            for n in range(1, len(entries) + 1):
                require(not terminal, "after_terminal")
                with (self.root / _name(n)).open("rb") as stream:
                    raw = stream.read(MAX_BYTES + 1)
                require(0 < len(raw) <= MAX_BYTES, "record_capacity")
                try:
                    obj = json.loads(raw)
                    now = obj["at"]
                    outcome = obj.get("outcome")
                except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
                    raise CustodyError("record_schema") from error
                require(type(now) is int and now >= last, "clock_rollback")
                exact, candidate = _record(pin, now, outcome)
                require(raw == exact, "record_binding")
                pin, last = candidate, now
                terminal = outcome is not None and outcome != "captured_exact"
            return _State(pin, last, terminal)
        except OSError as error:
            raise CustodyError("root_unavailable") from error

    def _readout(self, reason, state):
        return Readout(reason, state.pin, state.attempts, state.observed, state.pending)

    def inspect(self, retained):
        """Read-only retained-pin comparison; never adopts a disk-derived anchor."""
        try:
            s = self._state()
            require(_same_pin(retained, s.pin), "retained_pin_mismatch")
            return self._readout("terminal_hold" if s.terminal else "attempt_pending" if s.pending
                                 else "cap_exhausted" if s.attempts == LIMIT else "prefix_exact", s)
        except CustodyError as error:
            return Readout(str(error))

    def _append(self, state, now, outcome=None):
        raw, candidate = _record(state.pin, now, outcome)
        # Exclusive marker creation + fsync precedes the synthetic dispatch seam.
        # On an ambiguous failure do not retry or repair. A surviving marker costs one attempt.
        _create(self.root / _name(candidate.count), raw)
        after = self._state()
        require(_same_pin(after.pin, candidate), "candidate_pin_mismatch")
        return after

    def reserve(self, retained, req, context):
        """Retain one *mock* attempt, before any response or hypothetical dispatch."""
        try:
            s = self._state()
            require(_same_pin(retained, s.pin), "retained_pin_mismatch")
            require(not s.terminal, "terminal_hold")
            require(not s.pending, "attempt_pending")
            require(s.attempts < LIMIT, "cap_exhausted")
            require(_context(context, s.last_time), "context_hold")
            require(_same_request(req, request(s.attempts)), "request_scope_or_duplicate")
            after = self._append(s, context.now)
            with self._local_lock:
                self._active = after.pin
            return self._readout("mock_attempt_retained", after)
        except CustodyError as error:
            return Readout(str(error))

    def observe(self, retained, req, context, response):
        """Classify already-captured synthetic bytes; no refetch, no retry.

        The fixed canonical nested response is the only success case. Unknown,
        unexpected shape, invalid bytes or changed context consume the attempt
        and close the rehearsal. Invalid binding/pin never writes.
        """
        try:
            s = self._state()
            require(_same_pin(retained, s.pin), "retained_pin_mismatch")
            require(s.pending and not s.terminal, "no_pending_attempt")
            require(_same_request(req, request(s.attempts - 1)), "request_scope_or_duplicate")
            # Never adopt a surviving pending attempt from another instance or
            # after restart. Consume the same-instance capture seam before append.
            with self._local_lock:
                require(_same_pin(self._active, s.pin), "no_live_mock_capture")
                self._active = None
            if not _context(context, s.last_time):
                # Record closure at last retained virtual timestamp, not an untrusted new time.
                now, outcome = s.last_time, "context_after_attempt_hold"
            else:
                now = context.now
                if response is None:
                    outcome = "response_unknown"
                elif type(response) is bytes and len(response) <= MAX_BYTES and response == mock_response(s.attempts - 1):
                    outcome = "captured_exact"
                else:
                    outcome = "schema_or_bytes_hold"
            return self._readout(outcome, self._append(s, now, outcome))
        except CustodyError as error:
            return Readout(str(error))
