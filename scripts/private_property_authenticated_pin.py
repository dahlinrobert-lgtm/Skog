"""Offline synthetic authenticated pin contract, not production signing.

HMAC is a fixture-only shared trust boundary. The caller supplies the trusted
key and exact expected generation independently of the untrusted envelope.
No durable rollback state, key distribution or source attestation is implied.
"""
import hashlib
import hmac
import json
import re

from scripts.private_property_reusable_snapshot_probe import ReusableSnapshot

DOMAIN = b"skog/synthetic-property-pin/v1\x00"


def payload(pin, generation):
    if type(generation) is not int or not 1 <= generation < 2**63:
        raise ValueError("generation")
    if type(pin) not in (tuple, list) or len(pin) != 5:
        raise ValueError("pin")
    if any(type(x) is not str or not re.fullmatch(r"[0-9a-f]{64}", x)
           for x in pin[:4]):
        raise ValueError("digest")
    if type(pin[4]) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", pin[4]):
        raise ValueError("version")
    return {"schema": 1, "scope": "synthetic-property-index",
            "generation": generation, "pin": list(pin)}


def mac(key, body):
    if type(key) is not bytes or len(key) != 32:
        raise ValueError("fixture key")
    return hmac.new(key, DOMAIN + json.dumps(body, sort_keys=True,
                    separators=(",", ":"), ensure_ascii=True).encode("ascii"),
                    hashlib.sha256).hexdigest()


def issue(pin, generation, *, fixture_key):
    body = payload(pin, generation)
    return {"body": body, "mac": mac(fixture_key, body)}


def verify(envelope, *, trusted_key, expected_generation):
    if type(expected_generation) is not int or not 1 <= expected_generation < 2**63:
        raise ValueError("trusted generation")
    if type(envelope) is not dict or set(envelope) != {"body", "mac"}:
        raise ValueError("envelope")
    body, tag = envelope["body"], envelope["mac"]
    if type(body) is not dict or set(body) != {"schema", "scope", "generation", "pin"}:
        raise ValueError("body")
    if type(body["schema"]) is not int or body["schema"] != 1 or body["scope"] != "synthetic-property-index":
        raise ValueError("scope")
    if type(body["pin"]) is not list:
        raise ValueError("pin type")
    canonical = payload(body["pin"], body["generation"])
    if canonical["generation"] != expected_generation:
        raise ValueError("generation mismatch")
    if type(tag) is not str or not re.fullmatch(r"[0-9a-f]{64}", tag):
        raise ValueError("tag")
    if not hmac.compare_digest(mac(trusted_key, canonical), tag):
        raise ValueError("authentication")
    return tuple(canonical["pin"])


def admit(store, envelope, *, trusted_key, expected_generation):
    pin = verify(envelope, trusted_key=trusted_key,
                 expected_generation=expected_generation)
    return ReusableSnapshot(store, pin)
