"""Offline-only signed disposition for one immediately preceding reader session.

Trust boundary: a cooperating local supervisor provides the exit witness from
its own direct, reaped child and fixed shared marker. This module checks the
binding and independently signed decision, not a remote attestation or
arbitrary PID/process lookup. Exclusive journal flock is the local fence.
No TTL release, automatic recovery, deletion or Azure authorization.
"""
from dataclasses import asdict, dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _epoch, _hex

DOMAIN = b"skog/synthetic-reader-orphan-disposition/v1\x00"
MAX_WINDOW = 60


@dataclass(frozen=True)
class ExitWitness:
    registry_sha256: str
    checkpoint_revision: int
    owner_session: int
    token: int
    reservation_sha256: str
    marker_sha256: str
    exit_code: int
    confirmed_reap: bool


@dataclass(frozen=True)
class OrphanIntent:
    witness: ExitWitness
    session: int
    revision: int
    decision_nonce: str
    issued_at: int
    expires_at: int
    disposition: str = "ACK_REAPED_LOCAL_ORPHAN"


@dataclass(frozen=True)
class OrphanReceipt:
    decision_sha256: str
    reservation_sha256: str
    token: int
    revision: int
    local_reader_released: bool = True
    deletion_authorized: bool = False
    production_authorized: bool = False


def marker_sha256(registry_sha256,owner_session,token,reservation_sha256):
    return _hash(_canonical({"registry_sha256":registry_sha256,"owner_session":owner_session,
                             "token":token,"reservation_sha256":reservation_sha256}))


def resolution_bytes(intent):
    if type(intent) is not OrphanIntent or type(intent.witness) is not ExitWitness:
        raise ActivationRejected("invalid orphan decision")
    w = intent.witness
    if (not _hex(w.registry_sha256,64) or not _hex(w.reservation_sha256,64)
            or not _hex(w.marker_sha256,64) or w.confirmed_reap is not True
            or type(w.exit_code) is not int or w.exit_code not in (81,82)
            or any(type(v) is not int or v<=0 for v in
                   (w.checkpoint_revision,w.owner_session,w.token,intent.session,intent.revision))
            or w.owner_session != w.checkpoint_revision+1 or w.token != w.owner_session+1
            or intent.session != w.token+1 or intent.revision != intent.session
            or w.marker_sha256 != marker_sha256(w.registry_sha256,w.owner_session,
                                                w.token,w.reservation_sha256)
            or not _hex(intent.decision_nonce,32) or not _epoch(intent.issued_at)
            or not _epoch(intent.expires_at) or not 0<intent.expires_at-intent.issued_at<=MAX_WINDOW
            or intent.disposition != "ACK_REAPED_LOCAL_ORPHAN"):
        raise ActivationRejected("invalid exact local exit evidence or intent")
    return DOMAIN+_canonical(asdict(intent))


def encode_resolution(intent,signature,resolved_at):
    resolution_bytes(intent)
    if type(signature) is not bytes or len(signature)!=64 or not _epoch(resolved_at):
        raise ActivationRejected("invalid signed resolution envelope")
    return _canonical({"intent":asdict(intent),"signature":signature.hex(),"resolved_at":resolved_at})


def verify_record(raw,*,binding,session,revision,token,open_rows):
    """Validate fresh append and every retained ACK during journal replay."""
    try:
        envelope = _json(raw)
        if set(envelope)!={"intent","signature","resolved_at"} or raw!=_canonical(envelope):
            raise ActivationRejected("invalid ACK envelope")
        obj = dict(envelope["intent"])
        obj["witness"] = ExitWitness(**obj["witness"])
        intent = OrphanIntent(**obj)
        message = resolution_bytes(intent)
        w = intent.witness
        authority = _json(binding).get("orphan_resolution_key")
        if (not _hex(authority,64) or not _hex(envelope["signature"],128)
                or w.registry_sha256!=_hash(binding) or intent.session!=session
                or intent.revision!=revision or token!=w.token or token not in open_rows
                or open_rows[token][0]!=w.owner_session
                or _hash(open_rows[token][1])!=w.reservation_sha256
                or not _epoch(envelope["resolved_at"])
                or not intent.issued_at<=envelope["resolved_at"]<intent.expires_at):
            raise ActivationRejected("ACK not bound to exact previous open reservation")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority)).verify(
            bytes.fromhex(envelope["signature"]),message)
        return intent
    except (InvalidSignature,TypeError,KeyError,ValueError) as exc:
        raise ActivationRejected("invalid orphan resolution authentication or shape") from exc
