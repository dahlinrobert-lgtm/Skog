"""Offline-only active-pointer + exact manifest/package full-byte rehearsal.

Generated range bytes and synthetic QA claims, not a real GPKG or SDK wire.
The existing full-byte capture and version/active reader are used unchanged
in meaning. Parent observes RSS, enforces sampled cap and direct-child
deadline/reaping. The bytes stay in children; no customer API or hard memory
limit. No network, storage writes, external paths, or arbitrary worker inputs.
"""
import os
import sys
import time

from scripts.lantmateriet_active_version_reader import ActiveReadPin, read_active_version
from scripts.lantmateriet_pinned_activation import (
    ApprovalPins, Snapshot, _canonical, _hash, _pointer_payload,
)
from scripts.lantmateriet_pinned_version_custody import (
    CustodyApproval, Scope, VersionPin, _custody, _version_pointer_fields,
)
from scripts.lantmateriet_pinned_version_sdk import VersionReadGate, _capture_full_version
from scripts.lantmateriet_pinned_read_budget import Chunk, Head
from scripts.lantmateriet_pinned_cohort_resource import (
    SIZE, READY, _expected, _payload, _run_cohort,
)
from scripts.lantmateriet_pinned_worker_supervisor import Phase, _Body, _pack

SCOPE = Scope("syntheticaccount", "fixture-custody")
VERSION = "2026-12-19T12:00:00.0000001Z"
MAX_RSS = 1536 * 1024 * 1024  # fixture cap, not a production sizing decision


def _fixture(slot, expected):
    code, delivery = str(9760+slot), f"full-fixture-{slot}"
    pkg = VersionPin(SCOPE, f"deliveries/{delivery}/packages/{code}.zip",
                     VERSION, expected.etag, expected.sha256, expected.bytes_verified)
    entry = {"file": f"packages/{code}.zip", "bytes": pkg.size, "sha256": pkg.sha256}
    inner = {"schema_version": 1, "delivery_id": delivery, "status": "qa_candidate_only",
             "complete": False, "packages": [entry]}
    qa = {"status": "qa_candidate_only", "municipality_code": code,
          "package_sha256": pkg.sha256, "package_bytes": pkg.size,
          "delivery_manifest_candidate": inner,
          **{key: False for key in ("azure_write_authorized", "pointer_activation_authorized",
                                     "national_release_authorized", "customer_publication_authorized")}}
    qa_sha = _hash(_canonical(qa))
    custody = _custody(pkg, code, delivery, qa_sha)
    custody_sha = _hash(_canonical(custody))
    raw = _canonical(dict(inner, status="complete", complete=True, qa_candidate=qa,
                     qa_candidate_sha256=qa_sha, custody=custody, custody_sha256=custody_sha))
    man = VersionPin(SCOPE, f"deliveries/{delivery}/manifest.json", VERSION,
                     '"manifest-fixture"', _hash(raw), len(raw))
    approval = CustodyApproval(ApprovalPins(code, delivery, man.sha256, qa_sha,
                                            pkg.sha256, pkg.size, None), pkg, man, custody_sha)
    pointer = _canonical(_pointer_payload(approval.activation, _version_pointer_fields(approval)))
    return ActiveReadPin(approval, _hash(pointer), '"pointer-fixture"'), pointer, raw


class _Ranges:
    def __init__(self, gate, slot, manifest, blocked, phase):
        self.g, self.slot, self.manifest, self.blocked, self.phase = gate, slot, manifest, blocked, phase
        p = gate.pin
        self.url = f"https://{p.scope.account}.blob.core.windows.net/{p.scope.container}/{p.name}?versionid={p.version_id}"

    def head(self, name):
        p = self.g.pin
        self.g.before_dispatch("HEAD", self.url, [])
        self.g.accept_response(200, [("ETag", p.etag), ("Content-Length", str(p.size)),
                                   ("x-ms-version-id", p.version_id)], _Body(b"", "ok", self.phase))
        return Head(p.size, p.etag)

    def read_at(self, name, etag, offset, length):
        p = self.g.pin
        end = offset+length-1
        self.g.before_dispatch("GET", self.url, [("if-match", etag), ("range", f"bytes={offset}-{end}")])
        raw = (_payload(self.slot, offset, length) if self.manifest is None
               else self.manifest[offset:offset+length])
        time.sleep(0.003)  # deliberate observability pacing
        data = self.g.accept_response(206, [("ETag", etag), ("Content-Length", str(length)),
            ("Content-Range", f"bytes {offset}-{end}/{p.size}"), ("x-ms-version-id", p.version_id)],
            _Body(raw, "block-read" if self.blocked else "ok", self.phase))
        return Chunk(data, etag)


class _Transport:
    scope = SCOPE

    def __init__(self, slot, expected, blocked, phase):
        self.pin, self.pointer, self.manifest = _fixture(slot, expected)
        self.slot, self.blocked, self.phase = slot, blocked, phase
        self.calls = []
        self.package_gate = None

    def read_snapshot(self, name, cap):
        if (name != f"municipalities/{self.pin.approval.activation.municipality_code}/active.json"
                or len(self.pointer) > cap):
            raise ValueError("unexpected pointer read")
        self.calls.append("pointer")
        return Snapshot(self.pointer, self.pin.pointer_etag)

    def read_version(self, scope, name, version_id, max_bytes):
        a = self.pin.approval
        p = a.manifest if name == a.manifest.name else a.package
        if (scope, name, version_id, max_bytes) != (p.scope, p.name, p.version_id, p.size):
            raise ValueError("unexpected exact pin")
        manifest = self.manifest if p == a.manifest else None
        self.calls.append("manifest" if manifest is not None else "package")
        gate = VersionReadGate(p)
        if manifest is None:
            self.package_gate = gate
        return _capture_full_version(_Ranges(gate, self.slot, manifest,
                                             self.blocked and manifest is None, self.phase),
                                     gate, max_bytes=max_bytes)


def _worker(slot, blocked, expected, phase, packet, start, release):
    try:
        transport = _Transport(slot, expected, blocked, phase)
        phase.value = READY
        while not start.value:
            time.sleep(0.005)
        phase.value = Phase.VERIFYING
        result = read_active_version(transport, transport.pin)
        if (result.pin != transport.pin or _hash(result.package) != expected.sha256
                or len(result.package) != SIZE or result.manifest != transport.manifest
                or transport.calls != ["pointer", "manifest", "package"]
                or transport.package_gate.budget.forwarded_requests != expected.forwarded_requests
                or transport.package_gate.budget.reserved_range_bytes != expected.reserved_range_bytes):
            raise ValueError("full-byte evidence mismatch")
        packet[:] = _pack(expected)
        phase.value = Phase.RESULT
        # Keep the immutable full-byte result alive through the sampled window.
        while not release.value:
            time.sleep(0.005)
        if len(result.package) != SIZE:
            raise ValueError("invalid final buffer")
    except Exception:
        os._exit(74)


def rehearse_full_byte_cohort(workers, *, blocked=False, deadline_ms=8000, rss_limit=MAX_RSS):
    if (sys.platform != "linux" or type(workers) is not int or workers not in (1, 2, 4)
            or type(blocked) is not bool or blocked and workers == 1
            or type(deadline_ms) is not int or not 2000 <= deadline_ms <= 10000
            or type(rss_limit) is not int or not 0 < rss_limit <= MAX_RSS):
        raise ValueError("invalid full-byte cohort fixture")
    expected = tuple(_expected(i) for i in range(workers))
    return _run_cohort(expected, blocked, deadline_ms, _worker, rss_limit=rss_limit)
