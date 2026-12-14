"""Offline Ed25519 proof; trust anchor supplied independently by caller."""
import json
import re
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from scripts.private_property_authenticated_pin import payload

DOMAIN = b"skog/synthetic-property-ed25519/v1\x00"


def message(body):
    return DOMAIN + json.dumps(body, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True).encode("ascii")


def issue(pin, generation, *, private_key):
    if not isinstance(private_key, Ed25519PrivateKey):
        raise ValueError("private key required")
    body = payload(pin, generation)
    return {"body": body, "signature": private_key.sign(message(body)).hex()}


def verify(envelope, *, trusted_key, expected_generation):
    if type(trusted_key) is not bytes or len(trusted_key) != 32:
        raise ValueError("trusted public key")
    if type(expected_generation) is not int or not 1 <= expected_generation < 2**63:
        raise ValueError("trusted generation")
    if type(envelope) is not dict or set(envelope) != {"body", "signature"}:
        raise ValueError("envelope")
    body, signature = envelope["body"], envelope["signature"]
    if type(body) is not dict or set(body) != {"schema", "scope", "generation", "pin"}:
        raise ValueError("body")
    if type(body["schema"]) is not int or body["schema"] != 1 or type(body["scope"]) is not str or body["scope"] != "synthetic-property-index" or type(body["pin"]) is not list:
        raise ValueError("schema")
    canonical = payload(body["pin"], body["generation"])
    if canonical["generation"] != expected_generation:
        raise ValueError("generation")
    if type(signature) is not str or not re.fullmatch(r"[0-9a-f]{128}", signature):
        raise ValueError("signature")
    try:
        Ed25519PublicKey.from_public_bytes(trusted_key).verify(bytes.fromhex(signature), message(canonical))
    except InvalidSignature as exc:
        raise ValueError("authentication") from exc
    return tuple(canonical["pin"])
