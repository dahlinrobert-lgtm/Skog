"""Offline advisory message fixture. No trust verification, custody or execution.

All Context and Record values are *synthetic trusted caller inputs*, never
authorities inferred from the message bytes. The JSON wire format is a proposed
test contract, not the existing Markdown transport format.
"""
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Optional, Tuple

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_SHA = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_ROLES = frozenset(("owner", "main_ai", "reserve_ai", "independent_reviewer"))
_FIELDS = frozenset(("work_id", "message_id", "sender_role", "project_revision", "parent", "body"))
MAX_BYTES = 16384


@dataclass(frozen=True)
class Pin:
    work_id: str
    message_id: str
    publication_commit: str
    digest: str


@dataclass(frozen=True)
class Record:
    pin: Pin
    admitted: bool


@dataclass(frozen=True)
class Identity:
    pin: Pin
    role: str
    actor: str


@dataclass(frozen=True)
class Scope:
    pin: Pin
    role: str


@dataclass(frozen=True)
class Context:
    current_project_revision: Optional[str]
    identity: Optional[Identity]
    scope: Optional[Scope]
    records: Optional[Tuple[Record, ...]]


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    pin: Optional[Pin] = None
    execution_allowed: bool = False


def _match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def _pin_ok(pin):
    return (type(pin) is Pin and _match(_ID, pin.work_id)
            and _match(_ID, pin.message_id)
            and _match(_COMMIT, pin.publication_commit)
            and _match(_SHA, pin.digest))


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _parse(raw):
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    if type(obj) is not dict or set(obj) != _FIELDS:
        raise ValueError("schema")
    if not (_match(_ID, obj["work_id"]) and _match(_ID, obj["message_id"])
            and type(obj["sender_role"]) is str and obj["sender_role"] in _ROLES
            and _match(_COMMIT, obj["project_revision"])
            and type(obj["body"]) is str):
        raise ValueError("schema")
    parent = obj["parent"]
    if parent is not None:
        if type(parent) is not dict or set(parent) != {"message_id", "publication_commit", "digest"}:
            raise ValueError("parent")
        p = Pin(obj["work_id"], parent["message_id"], parent["publication_commit"], parent["digest"])
        if not _pin_ok(p) or p.message_id == obj["message_id"]:
            raise ValueError("parent")
    return obj


def assess(raw: bytes, expected_digest: Optional[str],
           publication_commit: Optional[str], context: Context) -> Decision:
    """Classify material only. No mutation; caller must preserve ALL evidence.

    Definite integrity/identity/scope violations reject. Unknown evidence holds.
    Conflicting registry entries, stale lineage and stale project revisions
    hold even on exact replay. Only an admitted exact replay is a duplicate.
    """
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        return Decision("REJECT", "input")
    try:
        msg = _parse(raw)
    except (ValueError, UnicodeError, RecursionError):
        return Decision("REJECT", "schema")
    digest = hashlib.sha256(raw).hexdigest()
    if expected_digest is None or publication_commit is None:
        return Decision("HOLD", "pin_unknown")
    if not _match(_SHA, expected_digest) or digest != expected_digest or not _match(_COMMIT, publication_commit):
        return Decision("REJECT", "integrity")
    pin = Pin(msg["work_id"], msg["message_id"], publication_commit, digest)
    def result(status, reason):
        return Decision(status, reason, pin)
    if type(context) is not Context:
        return result("HOLD", "context_unknown")
    identity, scope = context.identity, context.scope
    if identity is not None:
        if (type(identity) is not Identity or not _pin_ok(identity.pin)
                or type(identity.role) is not str or identity.role not in _ROLES
                or not _match(_ID, identity.actor)):
            return result("HOLD", "identity_unknown")
        if identity.pin != pin or identity.role != msg["sender_role"]:
            return result("REJECT", "identity_mismatch")
    if scope is not None:
        if type(scope) is not Scope or not _pin_ok(scope.pin) or type(scope.role) is not str or scope.role not in _ROLES:
            return result("HOLD", "scope_unknown")
        if scope.pin != pin or scope.role != msg["sender_role"]:
            return result("REJECT", "scope_mismatch")
    if identity is None:
        return result("HOLD", "identity_unknown")
    if scope is None:
        return result("HOLD", "scope_unknown")
    if not _match(_COMMIT, context.current_project_revision):
        return result("HOLD", "revision_unknown")
    records = context.records
    if (type(records) is not tuple or any(type(r) is not Record or
            not _pin_ok(r.pin) or type(r.admitted) is not bool for r in records)):
        return result("HOLD", "registry_unknown")
    same = tuple(r for r in records if
                 (r.pin.work_id, r.pin.message_id) == (pin.work_id, pin.message_id))
    if any(r.pin.digest != digest for r in same):
        return result("HOLD", "id_conflict")
    if any(r.pin.publication_commit != publication_commit for r in same):
        return result("HOLD", "publication_conflict")
    if any(r.pin.digest == digest and (r.pin.work_id, r.pin.message_id) !=
           (pin.work_id, pin.message_id) for r in records):
        return result("HOLD", "registry_inconsistent")
    parent = msg["parent"]
    if parent is not None:
        target = Pin(pin.work_id, parent["message_id"], parent["publication_commit"], parent["digest"])
        lineage = tuple(r for r in records if (r.pin.work_id, r.pin.message_id) ==
                        (target.work_id, target.message_id))
        if not lineage or any(r.pin != target or not r.admitted for r in lineage):
            return result("HOLD", "parent_conflict")
    if msg["project_revision"] != context.current_project_revision:
        return result("HOLD", "revision_conflict")
    if same:
        if not all(r.admitted for r in same):
            return result("HOLD", "prior_unadmitted")
        return result("DUPLICATE", "exact_replay")
    return result("ACCEPT", "material_only")
