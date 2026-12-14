"""Synthetic signed administrative intent, not an authorization service.

Trust anchor, ledger identity and exact expected state come from trusted caller.
Verification alone does not consume an intent or authorize a database mutation.
"""
import json
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

DOMAIN = b"skog/synthetic-property-admin-intent/v1\x00"


def digest(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("digest")
    return value


def body(ledger_id, epoch, generation, current, replacement, action):
    digest(ledger_id)
    if type(epoch) is not int or not 0 <= epoch < 2**63 - 1:
        raise ValueError("epoch")
    if type(generation) is not int or not 0 <= generation < 2**63 - 1:
        raise ValueError("generation")
    if current is not None:
        digest(current)
    if replacement is not None:
        digest(replacement)
    if type(action) is not str or not (
        (action == "rotate" and current is not None and replacement is not None and current != replacement)
        or (action == "revoke" and current is not None and replacement is None)
        or (action == "recover" and current is None and replacement is not None)
    ):
        raise ValueError("action")
    return dict(ledger_id=ledger_id, epoch=epoch, generation=generation,
                current=current, replacement=replacement, action=action)


def message(value):
    return DOMAIN + json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def issue(intent, *, private_key):
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("admin private key")
    canonical = body(**intent)
    return {"body": canonical, "signature": private_key.sign(message(canonical)).hex()}


def verify(envelope, *, trusted_admin, expected_intent):
    if type(trusted_admin) is not bytes or len(trusted_admin) != 32:
        raise ValueError("admin trust anchor")
    if type(envelope) is not dict or set(envelope) != {"body", "signature"}:
        raise ValueError("envelope")
    value = envelope["body"]
    expected = body(**expected_intent)
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("body")
    canonical = body(**value)
    if canonical != expected:
        raise ValueError("intent mismatch")
    signature = envelope["signature"]
    if type(signature) is not str or not re.fullmatch(r"[0-9a-f]{128}", signature):
        raise ValueError("signature")
    try:
        Ed25519PublicKey.from_public_bytes(trusted_admin).verify(bytes.fromhex(signature), message(canonical))
    except InvalidSignature as exc:
        raise ValueError("admin authentication") from exc
    return canonical
