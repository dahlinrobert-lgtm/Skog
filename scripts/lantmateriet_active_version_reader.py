"""Offline-only read of an independently pinned active municipal snapshot.

Freshness is at the one coherent pointer observation, not at read completion.
A trusted caller provisions the pin independently of storage; authentication,
retention and production transport are deliberately outside this candidate.
"""
from dataclasses import dataclass
from typing import Protocol

from scripts.lantmateriet_pinned_activation import (
    ActivationRejected, MAX_MANIFEST, MAX_POINTER, Snapshot, _canonical,
    _hash, _pointer_payload, _require, _verify_candidate, _json,
)
from scripts.lantmateriet_pinned_version_custody import (
    CustodyApproval, Scope, VersionPin, VersionSnapshot, _ETAG, _SHA, _match,
    _validate_approval, _version_pointer_fields, _VersionAdapter,
)


class ReadTransport(Protocol):
    scope: Scope

    def read_snapshot(self, name: str, max_bytes: int) -> Snapshot | None: ...
    def read_version(self, scope: Scope, name: str, version_id: str,
                     max_bytes: int) -> VersionSnapshot | None: ...


@dataclass(frozen=True)
class ActiveReadPin:
    approval: CustodyApproval
    pointer_sha256: str
    pointer_etag: str


@dataclass(frozen=True)
class VerifiedActiveSnapshot:
    pin: ActiveReadPin
    package: bytes
    manifest: bytes
    live_readiness_verified: bool = False


def read_active_version(transport: ReadTransport, pin: ActiveReadPin) -> VerifiedActiveSnapshot:
    """Return full bytes only after all checks; no retry, fallback or writes.

    A rotation after the initial pointer read does not invalidate already
    approved retained bytes; a subsequent read with stale pins fails instead
    of silently rebasing. This does not guarantee future retention.
    """
    adapter = _observe_active_pointer(transport, pin)
    package, manifest = _read_approved_delivery(adapter, pin.approval)
    return VerifiedActiveSnapshot(pin, package, manifest)


def _observe_active_pointer(transport, pin):
    """Shared exact observation, before any delivery-body reads."""
    if (type(pin) is not ActiveReadPin or not _match(_SHA, pin.pointer_sha256)
            or not _match(_ETAG, pin.pointer_etag)):
        raise ActivationRejected("invalid independent pointer pin")
    a = pin.approval
    _validate_approval(transport, a)
    p = a.activation
    expected = _canonical(_pointer_payload(p, _version_pointer_fields(a)))
    if _hash(expected) != pin.pointer_sha256:
        raise ActivationRejected("pointer pin disagrees with approved version custody")
    adapter = _VersionAdapter(transport, a)
    observed = _require(adapter, adapter.pointer, MAX_POINTER)
    if observed.etag != pin.pointer_etag or observed.raw != expected:
        raise ActivationRejected("active pointer differs from independent pin")
    return adapter


def _read_approved_delivery(adapter, a):
    """Shared full-byte verifier; caller separately establishes pointer evidence."""
    p = a.activation
    # Shared custody bridge checks manifest exact version, bytes and custody.
    manifest = _require(adapter, a.manifest.name, MAX_MANIFEST).raw
    entry = {"file": f"packages/{p.municipality_code}.zip",
             "bytes": p.package_bytes, "sha256": p.package_sha256}
    _verify_candidate(_json(manifest), p, entry)
    package = _require(adapter, a.package.name, p.package_bytes).raw
    return package, manifest
