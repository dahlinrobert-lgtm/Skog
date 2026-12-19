"""Offline-only independent signature for a verified pending reader head.

Only exact AFTER with an append-only START/ADMIT is confirmable. BEFORE cannot
distinguish rollback from noncommit; release/change/ACK/HOLD remain blocked.
The signature authorizes witness confirmation only, never reader release.
"""
from dataclasses import asdict, dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _epoch, _hex

DOMAIN = b"skog/synthetic-reader-head-recovery/v1\x00"
MAX_WINDOW = 60
ALLOWED = frozenset({"START","ADMIT"})


@dataclass(frozen=True)
class HeadObservation:
    binding_sha256: str
    before_rev: int
    before_head: str
    after_rev: int
    after_head: str
    observed_rev: int
    observed_head: str
    event_kind: str
    payload_sha256: str
    status: str


@dataclass(frozen=True)
class HeadRecoveryIntent:
    observation: HeadObservation
    nonce: str
    issued_at: int
    expires_at: int
    disposition: str = "CONFIRM_EXACT_NON_RELEASING_AFTER"


@dataclass(frozen=True)
class HeadRecoveryReceipt:
    decision_sha256: str
    after_rev: int
    after_head: str
    witness_confirmed: bool = True
    reader_released: bool = False
    deletion_authorized: bool = False
    production_authorized: bool = False


def recovery_bytes(intent):
    if type(intent) is not HeadRecoveryIntent or type(intent.observation) is not HeadObservation:
        raise ActivationRejected("invalid recovery intent")
    o=intent.observation
    if (any(not _hex(v,64) for v in (o.binding_sha256,o.before_head,o.after_head,
                                      o.observed_head,o.payload_sha256))
            or any(type(v) is not int or v<0 for v in (o.before_rev,o.after_rev,o.observed_rev))
            or o.after_rev!=o.before_rev+1 or (o.observed_rev,o.observed_head)!=(o.after_rev,o.after_head)
            or o.status!="EXACT_AFTER_SAFE" or o.event_kind not in ALLOWED
            or not _hex(intent.nonce,32) or not _epoch(intent.issued_at) or not _epoch(intent.expires_at)
            or not 0<intent.expires_at-intent.issued_at<=MAX_WINDOW
            or intent.disposition!="CONFIRM_EXACT_NON_RELEASING_AFTER"):
        raise ActivationRejected("invalid or non-confirmable recovery intent")
    return DOMAIN+_canonical(asdict(intent))


def encode_recovery(intent,signature,resolved_at):
    recovery_bytes(intent)
    if type(signature) is not bytes or len(signature)!=64 or not _epoch(resolved_at):
        raise ActivationRejected("invalid recovery signature envelope")
    return _canonical({"intent":asdict(intent),"signature":signature.hex(),"resolved_at":resolved_at})


def verify_recovery(raw,*,binding,before,after):
    try:
        envelope=_json(raw)
        if set(envelope)!={"intent","signature","resolved_at"} or raw!=_canonical(envelope):
            raise ActivationRejected("invalid recovery record")
        obj=dict(envelope["intent"])
        obj["observation"]=HeadObservation(**obj["observation"])
        intent=HeadRecoveryIntent(**obj)
        message=recovery_bytes(intent)
        o=intent.observation
        authority=_json(binding).get("head_recovery_key")
        if (not _hex(authority,64) or not _hex(envelope["signature"],128)
                or o.binding_sha256!=_hash(binding)
                or (o.before_rev,o.before_head)!=before or (o.after_rev,o.after_head)!=after
                or not _epoch(envelope["resolved_at"])
                or not intent.issued_at<=envelope["resolved_at"]<intent.expires_at):
            raise ActivationRejected("recovery binding mismatch")
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority)).verify(
            bytes.fromhex(envelope["signature"]),message)
        return intent
    except (InvalidSignature,TypeError,KeyError,ValueError) as exc:
        raise ActivationRejected("invalid recovery authentication or shape") from exc
