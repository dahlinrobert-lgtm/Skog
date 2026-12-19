"""Offline-only version-aware custody, QA, manifest and activation candidate.

A trusted transport supplies exact version-addressed immutable snapshots and
a pointer CAS scoped to the pinned account/container. This is not a storage
immutability proof, an authenticated approval, SDK adapter or production API.
The existing CAS core is reused; old pointer schema/API remain unchanged.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Protocol

from scripts.lantmateriet_municipal_qa_candidate import municipal_qa_candidate
from scripts.lantmateriet_pinned_activation import (
    ActivationRejected, ApprovalPins, MAX_MANIFEST, MAX_PACKAGE, MAX_POINTER,
    Snapshot, _activate_pinned, _canonical, _hash, _json, _validate_pins,
)

_ACCOUNT = re.compile(r"[a-z0-9]{3,24}")
_CONTAINER = re.compile(r"[a-z0-9](?:[a-z0-9-]{1,61})[a-z0-9]")
_VERSION = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}Z")
_ETAG = re.compile(r'"[!#-+\--~]{1,253}"')
_SHA = re.compile(r"[0-9a-f]{64}")
_CODE = re.compile(r"[0-9]{4}")
_DELIVERY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


@dataclass(frozen=True)
class Scope:
    account: str
    container: str


@dataclass(frozen=True)
class VersionPin:
    scope: Scope
    name: str
    version_id: str
    etag: str
    sha256: str
    size: int


@dataclass(frozen=True)
class VersionSnapshot:
    actual: VersionPin
    raw: bytes


@dataclass(frozen=True)
class CustodyApproval:
    activation: ApprovalPins
    package: VersionPin
    manifest: VersionPin
    custody_sha256: str


class VersionTransport(Protocol):
    scope: Scope

    def read_version(self, scope: Scope, name: str, version_id: str,
                     max_bytes: int) -> VersionSnapshot | None: ...
    # Pointer methods address ONLY the pinned scope, never delivery objects.
    def read_snapshot(self, name: str, max_bytes: int) -> Snapshot | None: ...
    def write_pointer_once(self, name: str, raw: bytes, *, expected_etag: str | None) -> str: ...


def _match(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def _version(value):
    # Deliberately narrow timestamp-shaped fixture contract, not a claim
    # about all legal Azure version formats. No "latest"/snapshot alias.
    if not _match(_VERSION, value):
        return False
    try:
        datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return False
    return True


def _scope(scope):
    if (type(scope) is not Scope or not _match(_ACCOUNT, scope.account)
            or not _match(_CONTAINER, scope.container) or "--" in scope.container):
        raise ActivationRejected("invalid storage scope")


def _pin(pin, name, cap):
    if (type(pin) is not VersionPin or type(pin.name) is not str or pin.name != name
            or not _version(pin.version_id) or not _match(_ETAG, pin.etag)
            or not _match(_SHA, pin.sha256) or type(pin.size) is not int
            or not 0 < pin.size <= cap):
        raise ActivationRejected("invalid exact version pin")
    _scope(pin.scope)


def _require_scope(transport, scope):
    _scope(transport.scope)
    if transport.scope != scope:
        raise ActivationRejected("transport scope differs from approval")


def _read_version(transport, pin, cap):
    _pin(pin, pin.name, cap)
    _require_scope(transport, pin.scope)
    observed = transport.read_version(pin.scope, pin.name, pin.version_id, pin.size)
    if type(observed) is not VersionSnapshot:
        raise ActivationRejected("pinned version unavailable")
    _pin(observed.actual, pin.name, cap)
    if (observed.actual != pin or type(observed.raw) is not bytes
            or len(observed.raw) != pin.size or _hash(observed.raw) != pin.sha256):
        raise ActivationRejected("pinned version identity or bytes mismatch")
    return observed.raw


def _custody(package, code, delivery, qa_sha):
    return {"schema_version": 1, "status": "version_qa_candidate_only",
            "municipality_code": code, "delivery_id": delivery,
            "package": asdict(package), "qa_candidate_sha256": qa_sha,
            "activation_authorized": False}


def prepare_version_qa(transport: VersionTransport, package: VersionPin, *,
                       municipality_code: str, delivery_id: str, auditor):
    """Run existing bounded QA on precisely the approved version, not latest.

    Returns candidate evidence only. Auditor/transport are trusted injected
    dependencies; independent approval and version retention remain required.
    """
    if not _match(_CODE, municipality_code) or not _match(_DELIVERY, delivery_id):
        raise ActivationRejected("invalid delivery identity")
    _pin(package, f"deliveries/{delivery_id}/packages/{municipality_code}.zip", MAX_PACKAGE)
    raw = _read_version(transport, package, MAX_PACKAGE)
    qa = municipal_qa_candidate(municipality_code=municipality_code, delivery_id=delivery_id,
                               archive_bytes=raw, expected_sha256=package.sha256,
                               expected_bytes=package.size, auditor=auditor)
    custody = _custody(package, municipality_code, delivery_id, _hash(_canonical(qa)))
    return {"qa_candidate": qa, "custody": custody,
            "custody_sha256": _hash(_canonical(custody))}


class _VersionAdapter:
    """Scope-restricted bridge to the shared CAS core; never reads latest delivery."""
    def __init__(self, transport, approval):
        self.transport, self.approval = transport, approval
        p = approval.activation
        self.pointer = f"municipalities/{p.municipality_code}/active.json"

    def read_snapshot(self, name, max_bytes):
        a = self.approval
        p = a.activation
        if name == a.manifest.name:
            raw = _read_version(self.transport, a.manifest, MAX_MANIFEST)
            manifest = _json(raw)
            custody = manifest.get("custody")
            expected = _custody(a.package, p.municipality_code, p.delivery_id,
                                p.qa_candidate_sha256)
            if (type(custody) is not dict or _canonical(custody) != _canonical(expected)
                    or _hash(_canonical(custody)) != a.custody_sha256
                    or manifest.get("custody_sha256") != a.custody_sha256):
                raise ActivationRejected("exact version custody mismatch")
            return Snapshot(raw, a.manifest.etag)
        if name == a.package.name:
            return Snapshot(_read_version(self.transport, a.package, MAX_PACKAGE),
                            a.package.etag)
        if name == self.pointer and max_bytes == MAX_POINTER:
            _require_scope(self.transport, a.package.scope)
            return self.transport.read_snapshot(name, max_bytes)
        raise ActivationRejected("unapproved object")

    def write_pointer_once(self, name, raw, *, expected_etag):
        if name != self.pointer:
            raise ActivationRejected("unapproved pointer")
        _require_scope(self.transport, self.approval.package.scope)
        return self.transport.write_pointer_once(name, raw, expected_etag=expected_etag)


def _validate_approval(transport, approval):
    if type(approval) is not CustodyApproval:
        raise ActivationRejected("invalid custody approval")
    p, pkg, man = approval.activation, approval.package, approval.manifest
    _validate_pins(p)
    _pin(pkg, f"deliveries/{p.delivery_id}/packages/{p.municipality_code}.zip", MAX_PACKAGE)
    _pin(man, f"deliveries/{p.delivery_id}/manifest.json", MAX_MANIFEST)
    if (pkg.scope != man.scope or pkg.sha256 != p.package_sha256 or pkg.size != p.package_bytes
            or man.sha256 != p.manifest_sha256 or not _match(_SHA, approval.custody_sha256)):
        raise ActivationRejected("approval pins disagree")
    _require_scope(transport, pkg.scope)


def _version_pointer_fields(approval):
    p, pkg, man = approval.activation, approval.package, approval.manifest
    return {"storage_scope": asdict(pkg.scope),
              "package_version_id": pkg.version_id, "package_etag": pkg.etag,
              "delivery_manifest_version_id": man.version_id,
              "delivery_manifest_etag": man.etag, "qa_candidate_sha256": p.qa_candidate_sha256,
              "custody_sha256": approval.custody_sha256, "custody_schema_version": 1}


def activate_version_pinned(transport: VersionTransport, approval: CustodyApproval):
    """Revalidate version-addressed QA custody then perform exactly one CAS.

    The pointer contains version IDs for future version-aware readers. Legacy
    consumers must not use this candidate: they might follow mutable names.
    No cross-object atomicity or retention is guaranteed by the pointer CAS.
    """
    _validate_approval(transport, approval)
    return _activate_pinned(_VersionAdapter(transport, approval), approval.activation,
                            pointer_fields=_version_pointer_fields(approval))
