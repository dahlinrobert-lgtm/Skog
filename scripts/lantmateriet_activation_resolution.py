"""Offline-only local fixture release of an observed and verified target.

A separate Ed25519 resolution authority approves a fresh exact observation.
The same SQLite write lock fences synchronous fake dispatch and release.
No remote service can be made quiescent by this local lock: this is not a
production authorization or Azure fencing mechanism. No pointer write here.
"""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_activation_reconciliation import (
    ReconciliationObservation, observe_unresolved_activation,
)
from scripts.lantmateriet_pinned_activation import _canonical, _hash
from scripts.lantmateriet_signed_activation import (
    ApprovalDenied, LedgerOutcomeUnknown, _authority, _epoch, _hex, _transaction,
)

DOMAIN = b"skog/synthetic-municipal-resolution/v1\x00"
MAX_WINDOW = 60


@dataclass(frozen=True)
class ResolutionIntent:
    ledger_id: str
    original_nonce: str
    reservation_sha256: str
    observation_sha256: str
    decision_nonce: str
    issued_at: int
    expires_at: int
    disposition: str = "ACK_VERIFIED_TARGET"


@dataclass(frozen=True)
class ResolutionReceipt:
    decision_sha256: str
    observation_sha256: str
    local_fixture_hold_released: bool = True
    causal_commit_proven: bool = False
    production_authorized: bool = False


def observation_sha256(observation):
    if type(observation) is not ReconciliationObservation:
        raise ApprovalDenied("invalid observation")
    return _hash(_canonical(asdict(observation)))


def resolution_bytes(intent):
    if (type(intent) is not ResolutionIntent or not _hex(intent.ledger_id,64)
            or not _hex(intent.original_nonce,32) or not _hex(intent.decision_nonce,32)
            or intent.original_nonce == intent.decision_nonce
            or not _hex(intent.reservation_sha256,64) or not _hex(intent.observation_sha256,64)
            or not _epoch(intent.issued_at) or not _epoch(intent.expires_at)
            or not 0 < intent.expires_at-intent.issued_at <= MAX_WINDOW
            or intent.disposition != "ACK_VERIFIED_TARGET"):
        raise ApprovalDenied("invalid resolution intent")
    return DOMAIN + _canonical(asdict(intent))


def _time(intent, clock):
    now = clock()
    if not _epoch(now) or not intent.issued_at <= now < intent.expires_at:
        raise ApprovalDenied("resolution outside trusted window")
    return now


def resolve_verified_target(transport, request, request_signature, intent, signature,
                            *, path, ledger_id, trusted_key, resolution_key, clock):
    """Append one local release only for fresh verified target, under fence.

    Neither absence nor predecessor observation is sufficient for release.
    Original reservation/outcome remains immutable and cannot be reused.
    """
    fingerprint = _authority(ledger_id,resolution_key)
    _authority(ledger_id,trusted_key)
    if resolution_key == trusted_key:
        raise ApprovalDenied("independent resolution authority required")
    message = resolution_bytes(intent)
    if (intent.ledger_id != ledger_id or intent.original_nonce != request.nonce
            or type(signature) is not bytes or len(signature) != 64):
        raise ApprovalDenied("resolution envelope mismatch")
    try:
        Ed25519PublicKey.from_public_bytes(resolution_key).verify(signature,message)
    except InvalidSignature as exc:
        raise ApprovalDenied("resolution authentication failed") from exc
    _time(intent,clock)
    try:
        with _transaction(path,ledger_id,trusted_key) as (db,extended):
            if not extended:
                raise ApprovalDenied("legacy ledger has no dispatch fence")
            if db.execute("SELECT fingerprint FROM resolution_authority").fetchall() != [(fingerprint,)]:
                raise ApprovalDenied("resolution authority mismatch")
            _time(intent,clock)
            # Read-only observation uses separate coherent read transactions.
            # BEGIN IMMEDIATE excludes all cooperating dispatchers/other
            # resolution writers until our decision commits or rolls back.
            observed = observe_unresolved_activation(transport,request,request_signature,
                        path=path,ledger_id=ledger_id,trusted_key=trusted_key)
            if (observed.status != "TARGET_OBSERVED_BYTES_VERIFIED"
                    or not observed.target_bytes_verified or not observed.hold_required
                    or observed.reservation_sha256 != intent.reservation_sha256
                    or observation_sha256(observed) != intent.observation_sha256):
                raise ApprovalDenied("fresh exact verified target required")
            resolved_at = _time(intent,clock)
            digest = _hash(message)
            db.execute("INSERT INTO resolution VALUES (?,?,?,?,?,?)",
                       (request.nonce,intent.decision_nonce,digest,_hash(signature),
                        intent.observation_sha256,resolved_at))
    except sqlite3.IntegrityError as exc:
        raise ApprovalDenied("resolution already consumed or invalid") from exc
    except sqlite3.Error as exc:
        raise LedgerOutcomeUnknown("resolution durability uncertain; hold") from exc
    return ResolutionReceipt(digest,intent.observation_sha256)
