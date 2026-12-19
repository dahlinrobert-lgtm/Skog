"""Opt-in municipal pointer gate over an injected, snapshot-consistent transport.

No Azure client, credentials, dispatch, or production wiring. The caller must
provide independently trusted approval pins; this module does not authenticate
them or establish the immutability of delivery objects. The transport must
provide authoritative not-found, single-request CAS and definite conflicts.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Protocol

MAX_MANIFEST = 256 * 1024
MAX_POINTER = 16 * 1024
MAX_PACKAGE = 80 * 1024 * 1024
_SHA = re.compile(r"[0-9a-f]{64}")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


class ActivationRejected(ValueError):
    """No pointer write was attempted."""


class DefinitiveConflict(RuntimeError):
    """Transport guarantees that this one conditional write did not commit."""


class ActivationConflict(RuntimeError):
    """A definitive CAS rejection: no automatic retry/rebase."""


class ActivationOutcomeUnknown(RuntimeError):
    """A write may have committed; hold and reconcile, never blindly retry."""


@dataclass(frozen=True)
class Snapshot:
    raw: bytes
    etag: str


@dataclass(frozen=True)
class Predecessor:
    delivery_id: str
    pointer_sha256: str
    etag: str


@dataclass(frozen=True)
class ApprovalPins:
    municipality_code: str
    delivery_id: str
    manifest_sha256: str
    qa_candidate_sha256: str
    package_sha256: str
    package_bytes: int
    # None explicitly approves create-only if the pointer is absent.
    predecessor: Predecessor | None


class ActivationTransport(Protocol):
    def read_snapshot(self, name: str, max_bytes: int) -> Snapshot | None:
        """One coherent bytes/ETag snapshot; None ONLY for verified absence."""
        ...

    def write_pointer_once(self, name: str, raw: bytes, *, expected_etag: str | None) -> str:
        """Single CAS, None means If-None-Match: *. Return committed ETag.
        Raise DefinitiveConflict only for a proven non-commit. No SDK retries.
        """
        ...


def _hash(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ActivationRejected("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ActivationRejected("non-finite JSON number")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ActivationRejected("non-finite JSON number")
    return number


def _json(raw: bytes) -> dict:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_constant=_invalid_constant, parse_float=_finite_float)
    except (ValueError, RecursionError) as error:
        raise ActivationRejected("invalid JSON") from error
    if type(value) is not dict:
        raise ActivationRejected("expected JSON object")
    return value


def _etag(value: object) -> bool:
    # Treat provider revision tokens as opaque; no wildcard or empty revision.
    return (type(value) is str and 0 < len(value) <= 256
            and all(33 <= ord(c) <= 126 for c in value) and value != "*")


def _matches(pattern, value) -> bool:
    return type(value) is str and pattern.fullmatch(value) is not None


def _validate_pins(pins: ApprovalPins) -> None:
    if (type(pins) is not ApprovalPins
            or not _matches(re.compile(r"[0-9]{4}"), pins.municipality_code)
            or not _matches(_TOKEN, pins.delivery_id)
            or any(not _matches(_SHA, h) for h in (pins.manifest_sha256,
                   pins.qa_candidate_sha256, pins.package_sha256))
            or type(pins.package_bytes) is not int
            or not 0 < pins.package_bytes <= MAX_PACKAGE):
        raise ActivationRejected("invalid approval pins")
    old = pins.predecessor
    if old is not None and (type(old) is not Predecessor
            or not _matches(_TOKEN, old.delivery_id)
            or old.delivery_id == pins.delivery_id
            or not _matches(_SHA, old.pointer_sha256) or not _etag(old.etag)):
        raise ActivationRejected("invalid approved predecessor")


def _read(transport, name, cap):
    snapshot = transport.read_snapshot(name, cap)
    if snapshot is None:
        return None
    if (type(snapshot) is not Snapshot or type(snapshot.raw) is not bytes
            or not 0 < len(snapshot.raw) <= cap or not _etag(snapshot.etag)):
        raise ActivationRejected("invalid bounded snapshot")
    return snapshot


def _require(transport, name, cap):
    snapshot = _read(transport, name, cap)
    if snapshot is None:
        raise ActivationRejected("required approved object missing")
    return snapshot


def _verify_candidate(manifest: dict, pins: ApprovalPins, entry: dict) -> None:
    if (manifest.get("status") != "complete" or manifest.get("complete") is not True
            or manifest.get("delivery_id") != pins.delivery_id
            or type(manifest.get("packages")) is not list
            or _canonical({"packages": manifest["packages"]}) != _canonical({"packages": [entry]})):
        raise ActivationRejected("delivery does not match exact single package")
    qa = manifest.get("qa_candidate")
    if type(qa) is not dict:
        raise ActivationRejected("QA candidate absent")
    try:
        digest = _hash(_canonical(qa))
    except (ValueError, TypeError, RecursionError) as error:
        raise ActivationRejected("invalid QA candidate") from error
    if (digest != pins.qa_candidate_sha256
            or manifest.get("qa_candidate_sha256") != digest
            or qa.get("status") != "qa_candidate_only"
            or qa.get("municipality_code") != pins.municipality_code
            or qa.get("package_sha256") != pins.package_sha256
            or type(qa.get("package_bytes")) is not int
            or qa["package_bytes"] != pins.package_bytes
            or any(qa.get(key) is not False for key in
                   ("azure_write_authorized", "pointer_activation_authorized",
                    "national_release_authorized", "customer_publication_authorized"))):
        raise ActivationRejected("QA pin or identity mismatch")
    expected = {"schema_version": 1, "delivery_id": pins.delivery_id,
                "status": "qa_candidate_only", "complete": False, "packages": [entry]}
    inner = qa.get("delivery_manifest_candidate")
    if type(inner) is not dict or _canonical(inner) != _canonical(expected):
        raise ActivationRejected("QA delivery binding mismatch")


def _pointer_payload(pins, pointer_fields):
    code, delivery = pins.municipality_code, pins.delivery_id
    manifest_name = f"deliveries/{delivery}/manifest.json"
    package_name = f"deliveries/{delivery}/packages/{code}.zip"
    pointer = {"municipality_code": code, "delivery_id": delivery,
               "delivery_manifest_blob": manifest_name, "delivery_manifest_sha256": pins.manifest_sha256,
               "package_blob": package_name, "package_sha256": pins.package_sha256,
               "package_bytes": pins.package_bytes, "status": "active"}
    if set(pointer_fields) & set(pointer):
        raise ActivationRejected("pointer extension overlaps core identity")
    pointer.update(pointer_fields)
    return pointer


def activate_pinned(transport: ActivationTransport, pins: ApprovalPins) -> dict:
    """Verify approved bytes and predecessor; make at most one pointer attempt.

    A readback mismatch or any non-definitive error after entering write is HOLD.
    Returned receipt only attests the observed transport result, not live readiness.
    """
    return _activate_pinned(transport, pins, pointer_fields={})


def _activate_pinned(transport: ActivationTransport, pins: ApprovalPins, *, pointer_fields: dict) -> dict:
    """Shared CAS core; only trusted offline candidate adapters add fields."""
    _validate_pins(pins)
    code, delivery = pins.municipality_code, pins.delivery_id
    manifest_name = f"deliveries/{delivery}/manifest.json"
    package_name = f"deliveries/{delivery}/packages/{code}.zip"
    pointer_name = f"municipalities/{code}/active.json"
    entry = {"file": f"packages/{code}.zip", "sha256": pins.package_sha256,
             "bytes": pins.package_bytes}
    manifest = _require(transport, manifest_name, MAX_MANIFEST)
    if _hash(manifest.raw) != pins.manifest_sha256:
        raise ActivationRejected("approved manifest digest mismatch")
    _verify_candidate(_json(manifest.raw), pins, entry)
    package = _require(transport, package_name, pins.package_bytes)
    if len(package.raw) != pins.package_bytes or _hash(package.raw) != pins.package_sha256:
        raise ActivationRejected("approved package digest mismatch")

    current = _read(transport, pointer_name, MAX_POINTER)
    predecessor = pins.predecessor
    if predecessor is None:
        if current is not None:
            raise ActivationRejected("create-only predecessor already exists")
        expected_etag = None
    else:
        if (current is None or current.etag != predecessor.etag
                or _hash(current.raw) != predecessor.pointer_sha256):
            raise ActivationRejected("approved predecessor no longer current")
        old = _json(current.raw)
        if (old.get("municipality_code") != code or old.get("delivery_id") != predecessor.delivery_id
                or old.get("status") != "active"):
            raise ActivationRejected("approved predecessor identity mismatch")
        expected_etag = predecessor.etag

    pointer = _pointer_payload(pins, pointer_fields)
    raw = _canonical(pointer)
    if len(raw) > MAX_POINTER:
        raise ActivationRejected("pointer exceeds limit")
    try:
        committed_etag = transport.write_pointer_once(pointer_name, raw, expected_etag=expected_etag)
    except DefinitiveConflict as error:
        raise ActivationConflict("conditional write rejected; no retry") from error
    except Exception as error:
        raise ActivationOutcomeUnknown("pointer write result unknown; reconcile") from error
    try:
        if not _etag(committed_etag) or committed_etag == expected_etag:
            raise ValueError("invalid commit revision")
        observed = _require(transport, pointer_name, MAX_POINTER)
        if observed.raw != raw or observed.etag != committed_etag:
            raise ValueError("readback differs from committed revision")
    except Exception as error:
        raise ActivationOutcomeUnknown("pointer readback not confirmed; reconcile") from error
    return {"status": "verified_transport_readback", "pointer": pointer,
            "pointer_sha256": _hash(raw), "committed_etag": committed_etag,
            "manifest_sha256": pins.manifest_sha256, "qa_candidate_sha256": pins.qa_candidate_sha256,
            "live_readiness_verified": False}
