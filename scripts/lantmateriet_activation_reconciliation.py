"""Read-only rehearsal of unresolved signed municipal activation.

Observations are NOT proof of who committed, non-commit, worker quiescence,
future retention or permission to resume. No ledger/remote write or release.
The caller supplies original historical signed request and trusted authority.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from scripts.lantmateriet_active_version_reader import _read_approved_delivery
from scripts.lantmateriet_pinned_activation import (
    MAX_POINTER, _canonical, _hash, _json, _pointer_payload, _read,
)
from scripts.lantmateriet_pinned_version_custody import (
    _ETAG, _match, _require_scope, _version_pointer_fields, _VersionAdapter,
)
from scripts.lantmateriet_signed_activation import (
    ApprovalDenied, _authority, _authenticate_request, _epoch,
    _reservation_identity, _validate_ledger,
)


@dataclass(frozen=True)
class ReconciliationObservation:
    reservation_sha256: str
    ledger_state: str
    status: str
    pointer_sha256: str | None = None
    pointer_etag: str | None = None
    target_bytes_verified: bool = False
    hold_required: bool = True
    causal_commit_proven: bool = False
    noncommit_proven: bool = False
    resolution_authorized: bool = False
    live_readiness_verified: bool = False


def _reserved_state(path, request, signature, message, trusted_key):
    """Coherent read-only transaction; never create/recover/write ledger."""
    identity = _reservation_identity(request,message,signature)
    fingerprint = _authority(request.ledger_id,trusted_key)
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri,uri=True,timeout=5,isolation_level=None)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            extended = _validate_ledger(db,request.ledger_id,fingerprint)
            if extended and db.execute("SELECT 1 FROM resolution WHERE nonce=?",(request.nonce,)).fetchone():
                raise ApprovalDenied("reservation already resolved")
            row = db.execute("""SELECT nonce,intent,target,municipality,pointer_sha256,
                               request_sha256,signature_sha256,reserved_at
                               FROM reservation WHERE nonce=?""",(request.nonce,)).fetchone()
            if (row is None or row[:7] != identity or not _epoch(row[7])
                    or not request.issued_at <= row[7] < request.expires_at):
                raise ApprovalDenied("historical reservation does not match signed request")
            outcome = db.execute("SELECT state,etag FROM outcome WHERE nonce=?",
                                 (request.nonce,)).fetchone()
            if outcome not in (None,("UNKNOWN",None)):
                raise ApprovalDenied("reservation is not unresolved")
            db.execute("COMMIT")
            return _hash(_canonical({"reservation":list(row)})), "PENDING" if outcome is None else "UNKNOWN"
    except sqlite3.Error as exc:
        raise ApprovalDenied("unreadable reconciliation ledger; hold") from exc


def observe_unresolved_activation(transport, request, signature, *, path, ledger_id, trusted_key):
    """Reauthenticate expired historical evidence, read exact pointer twice.

    Only matching reserved request is eligible, including reservation time
    inside its original window. Current expiry is intentionally irrelevant:
    this operation cannot execute the approval. Output is diagnostic evidence.
    An unresolved producer might still be running; observations never unlock.
    """
    message = _authenticate_request(transport,request,signature,ledger_id,trusted_key)
    reservation, state = _reserved_state(path,request,signature,message,trusted_key)
    a = request.custody
    p = a.activation
    name = f"municipalities/{p.municipality_code}/active.json"
    expected = _canonical(_pointer_payload(p,_version_pointer_fields(a)))

    def report(status, snapshot=None, verified=False):
        return ReconciliationObservation(reservation,state,status,
                    _hash(snapshot.raw) if snapshot else None,
                    snapshot.etag if snapshot else None,verified)

    def pointer():
        _require_scope(transport,a.package.scope)
        result = _read(transport,name,MAX_POINTER)
        if result is not None and not _match(_ETAG,result.etag):
            raise ApprovalDenied("invalid strong pointer revision")
        return result

    # A transport exception is not evidence of absence/non-commit.
    try:
        first = pointer()
        verified = False
        if first is None:
            status = "ABSENT_OBSERVED" if p.predecessor is None else "DIVERGENT_OBSERVED"
        elif first.raw == expected:
            if p.predecessor is not None and first.etag == p.predecessor.etag:
                status = "DIVERGENT_OBSERVED"
            else:
                status = "TARGET_OBSERVED_UNVERIFIED"
                try:
                    _read_approved_delivery(_VersionAdapter(transport,a),a)
                    verified = True
                    status = "TARGET_OBSERVED_BYTES_VERIFIED"
                except Exception:
                    # No fallback to latest, no partial result.
                    pass
        elif (p.predecessor is not None and first.etag == p.predecessor.etag
                and _hash(first.raw) == p.predecessor.pointer_sha256):
            old = _json(first.raw)
            status = ("PREDECESSOR_OBSERVED" if old.get("status") == "active"
                      and old.get("municipality_code") == p.municipality_code
                      and old.get("delivery_id") == p.predecessor.delivery_id
                      else "DIVERGENT_OBSERVED")
        else:
            status = "DIVERGENT_OBSERVED"
        second = pointer()
        result = report(status,first,verified) if first == second else report("POINTER_CHANGED")
    except Exception:
        result = report("OBSERVATION_UNAVAILABLE")

    try:
        if _reserved_state(path,request,signature,message,trusted_key) != (reservation,state):
            return report("LEDGER_CHANGED")
    except ApprovalDenied:
        return report("LEDGER_CHANGED")
    return result
