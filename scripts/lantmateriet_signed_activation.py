"""Offline-only signed one-use municipal activation rehearsal.

Same Ed25519 primitive as private_property_ed25519_pin, distinct purpose/domain.
The trusted caller supplies the public key, ledger identity and clock. A local
SQLite ledger is NOT a rollback-proof or distributed authority. No Azure
client, production credentials, signer or live route. Extended fixture ledgers
serialize fake dispatch and resolution with a SQLite transaction fence.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_pinned_activation import (
    ActivationConflict, ActivationOutcomeUnknown, ActivationRejected, _canonical, _hash,
    _pointer_payload,
)
from scripts.lantmateriet_pinned_version_custody import (
    CustodyApproval, _validate_approval, _version_pointer_fields, activate_version_pinned,
)

DOMAIN = b"skog/synthetic-municipal-activation/v1\x00"
MAX_WINDOW = 900
MAX_EPOCH = 4102444800
_META = "CREATE TABLE authority (id TEXT PRIMARY KEY NOT NULL, fingerprint TEXT NOT NULL)"
_RESERVATIONS = ("CREATE TABLE reservation (nonce TEXT PRIMARY KEY NOT NULL, "
                 "intent TEXT UNIQUE NOT NULL, target TEXT UNIQUE NOT NULL, "
                 "municipality TEXT NOT NULL, pointer_sha256 TEXT NOT NULL, "
                 "request_sha256 TEXT NOT NULL, signature_sha256 TEXT NOT NULL, "
                 "reserved_at INTEGER NOT NULL)")
_OUTCOMES = ("CREATE TABLE outcome (nonce TEXT PRIMARY KEY NOT NULL REFERENCES reservation(nonce), "
             "state TEXT NOT NULL CHECK(state IN ('VERIFIED','REJECTED','CONFLICT','UNKNOWN')) , "
             "etag TEXT)")
_SCHEMA = {"authority": _META, "reservation": _RESERVATIONS, "outcome": _OUTCOMES}
_RESOLUTION_AUTHORITY = "CREATE TABLE resolution_authority (fingerprint TEXT PRIMARY KEY NOT NULL)"
_RESOLUTION = ("CREATE TABLE resolution (nonce TEXT PRIMARY KEY NOT NULL REFERENCES reservation(nonce), "
               "decision_nonce TEXT UNIQUE NOT NULL, decision_sha256 TEXT UNIQUE NOT NULL, "
               "signature_sha256 TEXT NOT NULL, observation_sha256 TEXT NOT NULL, "
               "resolved_at INTEGER NOT NULL)")
_EXTENDED_SCHEMA = dict(_SCHEMA, resolution_authority=_RESOLUTION_AUTHORITY, resolution=_RESOLUTION)


class ApprovalDenied(ValueError):
    """No CAS attempted by this admission call."""


class LedgerOutcomeUnknown(RuntimeError):
    """Reservation or outcome durability uncertain; hold, never retry."""


@dataclass(frozen=True)
class SignedRequest:
    ledger_id: str
    nonce: str
    issued_at: int
    expires_at: int
    custody: CustodyApproval


def _hex(value, n):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{"+str(n)+r"}", value) is not None


def _epoch(value):
    return type(value) is int and 0 < value <= MAX_EPOCH


def _authority(ledger_id, trusted_key):
    if not _hex(ledger_id,64) or type(trusted_key) is not bytes or len(trusted_key) != 32:
        raise ApprovalDenied("invalid independent authority")
    return _hash(trusted_key)


def request_bytes(transport, request):
    """Canonical exact signed request; does not sign, reserve or dispatch."""
    if (type(request) is not SignedRequest or not _hex(request.ledger_id,64)
            or not _hex(request.nonce,32) or not _epoch(request.issued_at)
            or not _epoch(request.expires_at)
            or not 0 < request.expires_at-request.issued_at <= MAX_WINDOW):
        raise ApprovalDenied("invalid request")
    _validate_approval(transport, request.custody)
    return DOMAIN + _canonical(asdict(request))


def _now(request, clock):
    now = clock()
    if not _epoch(now) or not request.issued_at <= now < request.expires_at:
        raise ApprovalDenied("approval outside trusted time window")
    return now


def provision(path, *, ledger_id, trusted_key, resolution_key=None):
    """Explicit local fixture provisioning. Admission never creates a ledger."""
    fingerprint = _authority(ledger_id,trusted_key)
    schema = _SCHEMA
    if resolution_key is not None:
        resolution_fingerprint = _authority(ledger_id,resolution_key)
        if resolution_key == trusted_key:
            raise ApprovalDenied("resolution requires independent authority")
        schema = _EXTENDED_SCHEMA
    path = Path(path)
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            for sql in schema.values():
                db.execute(sql)
            db.execute("INSERT INTO authority VALUES (?,?)",(ledger_id,fingerprint))
            if resolution_key is not None:
                db.execute("INSERT INTO resolution_authority VALUES (?)",(resolution_fingerprint,))


def _validate_ledger(db, ledger_id, fingerprint):
    rows = db.execute("SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'").fetchall()
    actual = {r[0]:(r[1],r[2]) for r in rows}
    extended = actual == {k:("table",v) for k,v in _EXTENDED_SCHEMA.items()}
    if not extended and actual != {k:("table",v) for k,v in _SCHEMA.items()}:
        raise ApprovalDenied("unexpected ledger schema")
    if db.execute("SELECT id,fingerprint FROM authority").fetchall() != [(ledger_id,fingerprint)]:
        raise ApprovalDenied("ledger authority mismatch")
    if extended:
        keys = db.execute("SELECT fingerprint FROM resolution_authority").fetchall()
        if len(keys) != 1 or not _hex(keys[0][0],64) or keys[0][0] == fingerprint:
            raise ApprovalDenied("invalid independent resolution authority")
    return extended


@contextmanager
def _transaction(path, ledger_id, trusted_key):
    fingerprint = _authority(ledger_id,trusted_key)
    uri = Path(path).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri,uri=True,timeout=5,isolation_level=None)) as db:
        if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
            raise ApprovalDenied("unexpected ledger journal mode")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        try:
            extended = _validate_ledger(db,ledger_id,fingerprint)
            yield db, extended
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise


def _reservation_identity(request, message, signature):
    a = request.custody
    p = a.activation
    municipality = _hash(_canonical({"scope":asdict(a.package.scope),"code":p.municipality_code}))
    target = _hash(_canonical({"municipality":municipality,"delivery":p.delivery_id}))
    intent = _hash(_canonical(asdict(a)))
    pointer = _hash(_canonical(_pointer_payload(p,_version_pointer_fields(a))))
    return (request.nonce,intent,target,municipality,pointer,_hash(message),_hash(signature))


def _reserve(path, request, trusted_key, clock, message, signature):
    identity = _reservation_identity(request,message,signature)
    municipality = identity[3]
    try:
        with _transaction(path,request.ledger_id,trusted_key) as (db,extended):
            now = _now(request,clock)
            exclusion = (" AND NOT EXISTS (SELECT 1 FROM resolution x WHERE x.nonce=r.nonce)"
                         if extended else "")
            if db.execute("""SELECT 1 FROM reservation r LEFT JOIN outcome o ON r.nonce=o.nonce
                             WHERE r.municipality=? AND (o.state IS NULL OR o.state='UNKNOWN')"""
                          +exclusion+" LIMIT 1",(municipality,)).fetchone():
                raise ApprovalDenied("municipality has unresolved activation")
            db.execute("INSERT INTO reservation VALUES (?,?,?,?,?,?,?,?)",(*identity,now))
        return extended
    except sqlite3.IntegrityError as exc:
        raise ApprovalDenied("approval already consumed or ledger rejected") from exc
    except sqlite3.Error as exc:
        raise LedgerOutcomeUnknown("reservation durability uncertain; hold") from exc


def _finish(path, request, trusted_key, state, etag=None):
    try:
        with _transaction(path,request.ledger_id,trusted_key) as (db,extended):
            # Append a terminal observation, never modify/remove reservation.
            db.execute("INSERT INTO outcome VALUES (?,?,?)",(request.nonce,state,etag))
    except Exception as exc:
        raise LedgerOutcomeUnknown("outcome recording uncertain; hold") from exc


class _TimeCheckedTransport:
    def __init__(self, transport, request, clock):
        self._transport, self._request, self._clock = transport, request, clock

    @property
    def scope(self):
        return self._transport.scope

    def read_version(self,*args):
        return self._transport.read_version(*args)

    def read_snapshot(self,*args):
        return self._transport.read_snapshot(*args)

    def write_pointer_once(self,name,raw,*,expected_etag):
        # If time check fails after reservation, the existing CAS core treats
        # the write boundary conservatively as unknown. No dispatch occurs.
        _now(self._request,self._clock)
        return self._transport.write_pointer_once(name,raw,expected_etag=expected_etag)


def _authenticate_request(transport, request, signature, ledger_id, trusted_key):
    """Authenticate exact historical intent; caller determines time semantics."""
    _authority(ledger_id,trusted_key)
    message = request_bytes(transport,request)
    if request.ledger_id != ledger_id or type(signature) is not bytes or len(signature) != 64:
        raise ApprovalDenied("invalid signed envelope")
    try:
        Ed25519PublicKey.from_public_bytes(trusted_key).verify(signature,message)
    except InvalidSignature as exc:
        raise ApprovalDenied("approval authentication failed") from exc
    return message


def _activate_fenced(transport, request, trusted_key, path, clock, message, signature):
    """Local synchronous fixture: same DB write lock fences dispatch and release.

    Reservation was committed separately. No genuine remote dispatch is safe
    under this fence: a remote service can outlive the local process/lock.
    """
    failure = None
    try:
        with _transaction(path,request.ledger_id,trusted_key) as (db,extended):
            if not extended:
                raise ApprovalDenied("fenced ledger required")
            identity = _reservation_identity(request,message,signature)
            row = db.execute("""SELECT nonce,intent,target,municipality,pointer_sha256,
                               request_sha256,signature_sha256,reserved_at
                               FROM reservation WHERE nonce=?""",(request.nonce,)).fetchone()
            if (row is None or row[:7] != identity or not _epoch(row[7])
                    or not request.issued_at <= row[7] < request.expires_at
                    or db.execute("SELECT 1 FROM outcome WHERE nonce=?",(request.nonce,)).fetchone()
                    or db.execute("SELECT 1 FROM resolution WHERE nonce=?",(request.nonce,)).fetchone()):
                raise ApprovalDenied("reserved attempt no longer eligible")
            try:
                _now(request,clock)
                result = activate_version_pinned(_TimeCheckedTransport(transport,request,clock),request.custody)
            except Exception as exc:
                failure = exc
                state = ("CONFLICT" if isinstance(exc,ActivationConflict) else
                         "REJECTED" if isinstance(exc,(ActivationRejected,ApprovalDenied)) else "UNKNOWN")
                db.execute("INSERT INTO outcome VALUES (?,?,NULL)",(request.nonce,state))
            else:
                db.execute("INSERT INTO outcome VALUES (?,?,?)",
                           (request.nonce,"VERIFIED",result["committed_etag"]))
    except sqlite3.Error as exc:
        raise LedgerOutcomeUnknown("fenced outcome durability uncertain; hold") from exc
    if failure is not None:
        raise failure
    return result


def activate_signed_once(transport, request, signature, *, path, ledger_id, trusted_key, clock):
    """Authenticate exact intent, durably consume, then invoke existing CAS.

    Reservation commits before *any* storage read. A crash or uncertain write
    remains unresolved and blocks other deliveries for that municipality.
    No retry/rebase; a new approval cannot override a pending/unknown outcome.
    """
    message = _authenticate_request(transport,request,signature,ledger_id,trusted_key)
    _now(request,clock)
    extended = _reserve(path,request,trusted_key,clock,message,signature)
    if extended:
        return _activate_fenced(transport,request,trusted_key,path,clock,message,signature)
    try:
        result = activate_version_pinned(_TimeCheckedTransport(transport,request,clock),request.custody)
    except ActivationConflict:
        _finish(path,request,trusted_key,"CONFLICT")
        raise
    except ActivationRejected:
        _finish(path,request,trusted_key,"REJECTED")
        raise
    except Exception:
        _finish(path,request,trusted_key,"UNKNOWN")
        raise
    _finish(path,request,trusted_key,"VERIFIED",result["committed_etag"])
    return result
