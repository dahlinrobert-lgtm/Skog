"""Offline-only evidence-join contract for fixed mock submit-only grant.

Pins, clock and stop/revoke state are injected hypotheses. The module does not
authenticate a token, signature, principal, clock, issuer, model, or pin source.
No network, credential, dispatcher, journal, or storage. A matching result is
a documentary rehearsal and cannot authorize the next step or consume a grant.
"""
from dataclasses import dataclass
import hmac
import json
import re

from project_manager_ai_message_broker_custody import canonical, digest
from project_manager_ai_message_submit_fixture import (
    ACTOR, OWNER, SESSION, GRANT, GRANT_HASH, GRANT_ID, REQUEST, RAW, DRAFT,
    MAX_REQUEST,
)

AUDIENCE = "mock-submit-only-boundary"
ACTOR_ISSUER = "mock-client-identity-source"
OWNER_ISSUER = "mock-owner-approval-source"
MODEL_ISSUER = "mock-model-attestation-source"
MODEL = "mock-model-version"
WORKSPACE = "mock-workspace"
MAX_RECEIPT_BYTES = 4096
MAX_AGE = 60  # virtual seconds; proposed offline freshness, not a live TTL
_HEX = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Pins:
    actor: str
    owner: str
    model: str | None


@dataclass(frozen=True)
class Context:
    now: int
    epoch: int
    revoked: bool = False
    stopped: bool = False


@dataclass(frozen=True)
class Result:
    reason: str
    model_evidence: str = "unknown"
    synthetic_binding_match: bool = False
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


class _Reject(ValueError):
    pass


def _check(condition):
    if not condition:
        raise _Reject()


def _pairs(items):
    result = {}
    for key, value in items:
        _check(key not in result)
        result[key] = value
    return result


def _invalid_constant(_):
    raise _Reject()


def _parse(raw, limit):
    _check(type(raw) is bytes and 0 < len(raw) <= limit and b"\x00" not in raw)
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                     parse_constant=_invalid_constant)
    _check(type(obj) is dict)
    return obj


def _pin(raw, pin):
    _check(type(raw) is bytes and 0 < len(raw) <= MAX_RECEIPT_BYTES)
    _check(type(pin) is str and _HEX.fullmatch(pin) is not None)
    _check(hmac.compare_digest(digest(raw), pin))
    obj = _parse(raw, MAX_RECEIPT_BYTES)
    # Receipt encoding is fixed, unlike caller's untrusted request JSON.
    _check(canonical(obj) == raw)
    return obj


def _schema(obj, fixed, context):
    _check(set(obj) == set(fixed) | {"issued", "expires", "epoch"})
    _check(all(type(obj[k]) is type(v) and obj[k] == v for k, v in fixed.items()))
    issued, expires, epoch = obj["issued"], obj["expires"], obj["epoch"]
    _check(type(issued) is int and type(expires) is int and type(epoch) is int)
    _check(epoch == context.epoch and
           GRANT.issued <= issued <= context.now < expires <= GRANT.expires and
           0 < expires - issued <= MAX_AGE and context.now - issued < MAX_AGE)


def _shared(kind, issuer):
    return {"schema": "mock-auth-boundary-v1", "kind": kind, "issuer": issuer,
            "audience": AUDIENCE, "actor": ACTOR, "session": SESSION,
            "grant_hash": GRANT_HASH, "grant_id": GRANT_ID, "request_id": REQUEST,
            "payload_sha256": GRANT.payload_sha256}


def inspect(raw_request, actor_receipt, owner_receipt, model_receipt, pins, context,
            declared_model=None):
    """Compare separately pinned receipts without creating execution authority.

    "model_evidence" is documentary fixture state only, not provenance_verified.
    Missing model evidence remains HOLD even if actor and owner bind exactly.
    Caller/model labels never select issuer, scope, route, or policy.
    """
    try:
        _check(type(context) is Context and type(pins) is Pins)
        _check(type(context.now) is int and type(context.epoch) is int and context.epoch >= 1)
        _check(type(context.revoked) is bool and type(context.stopped) is bool)
        if context.revoked or context.stopped:
            return Result("stop_or_revoke")
        _check(GRANT.issued <= context.now < GRANT.expires)
        _check(declared_model is None or
               (type(declared_model) is str and len(declared_model) <= 128))
        req = _parse(raw_request, MAX_REQUEST)
        _check(set(req) == {"grant_id", "request_id", "draft"})
        _check(type(req["grant_id"]) is str and req["grant_id"] == GRANT_ID)
        _check(type(req["request_id"]) is str and req["request_id"] == REQUEST)
        _check(type(req["draft"]) is str and req["draft"] == DRAFT and
               req["draft"].encode("utf-8") == RAW)
        actor = _pin(actor_receipt, pins.actor)
        _schema(actor, {**_shared("actor_session", ACTOR_ISSUER), "subject": ACTOR,
                        "role": "mock-reserve"}, context)
        owner = _pin(owner_receipt, pins.owner)
        _schema(owner, {**_shared("owner_approval", OWNER_ISSUER), "subject": OWNER,
                        "approved": True, "actor_receipt_sha256": pins.actor}, context)
        # A partial receipt/pin pair is malformed, not equivalent to absence.
        if model_receipt is None and pins.model is None:
            return Result("model_evidence_missing")
        model = _pin(model_receipt, pins.model)
        _schema(model, {**_shared("model_attestation", MODEL_ISSUER),
                        "subject": MODEL, "workspace": WORKSPACE,
                        "actor_receipt_sha256": pins.actor}, context)
        if declared_model is not None and declared_model != MODEL:
            return Result("model_declaration_conflict", "conflict")
        return Result("synthetic_evidence_bound", "fixture_bound", True)
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        return Result("invalid_or_unbound")
