"""Synthetic full-size transport-envelope probe in the existing Linux limits.

No source payload access, GIS installation, network, token or dispatch.
Package version nomination is not a binary/runtime identity attestation.
"""
import base64
from contextlib import contextmanager
import io
import json
from importlib.metadata import version
import resource
import time

from .samrad_archive_receipt import sha
from .samrad_compatibility_audit import git_blob_id
from .samrad_combined_reader import Pin, _Reader, exact_roster, MAX_RAW_BYTES, MAX_ENVELOPE_BYTES
from .samrad_history_host import ROOT, apply_host_limits, load_identity_helpers, ADDRESS_BYTES
from .samrad_history_audit_cli import METADATA
from .samrad_planned_context import CONTEXT_SHA256
from .samrad_dual_profile_audit import _read_metadata

PACKAGES = {"shapely": "2.2.0", "pyproj": "3.8.0", "jsonschema": "4.26.0"}


def dependency_status():
    """Never claim full dependency qualification from version strings alone."""
    try:
        matches = sum(version(k) == v for k, v in PACKAGES.items())
    except Exception:
        matches = None
    return {"package_versions_matching": matches, "package_versions_expected": len(PACKAGES),
            "native_runtime_identity": "NOT_QUALIFIED",
            "dependency_status": "HOLD"}


def synthetic_bytes(index, size):
    prefix = index.to_bytes(4, "big")
    return prefix + b"x" * (size - len(prefix))


def synthetic_roster(real):
    result = []
    for i, p in enumerate(real):
        raw = synthetic_bytes(i, p.size)
        result.append(Pin(p.path, git_blob_id(raw), p.size, sha(raw) if p.sha256 else None))
    return tuple(result)


def fake_opener(roster):
    by_blob = {p.blob: (i, p) for i, p in enumerate(roster)}

    @contextmanager
    def open_response(blob):
        i, pin = by_blob[blob]
        raw = synthetic_bytes(i, pin.size)
        # Match the historical JSON/base64 envelope representation, including
        # line breaks. Retain at most one generated body in the fake provider.
        envelope = json.dumps({"sha": blob, "size": pin.size, "encoding": "base64",
                               "content": base64.encodebytes(raw).decode("ascii")}).encode()
        with io.BytesIO(envelope) as stream:
            yield 200, "identity", stream
    return open_response


def rehearsal():
    report = {"status": "HOLD", "execution_status": "HOLD",
              "reason": "host_or_synthetic_reader_hold", "data_read_authorized": False,
              "publication_authorized": False, "real_replay_resource_fit": "NOT_QUALIFIED"}
    started = time.monotonic()
    try:
        apply_host_limits()
        load_identity_helpers(ROOT / "scripts/build_harvest_event_bundle.py")
        metadata = METADATA + (("samrad-s3d-planned-context-20261231.json", CONTEXT_SHA256),)
        raw = [_read_metadata(ROOT / "docs/snapshot-rehearsals" / name) for name, _ in metadata]
        real = exact_roster(*raw)
        roster = synthetic_roster(real)
        reader = _Reader(roster, fake_opener(roster))
        for pin in roster:
            reader.read(pin.entry())
        result = reader.summary()
        if result["status"] != "PASS_READER_ONLY":
            return report
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        if not (0 < peak < ADDRESS_BYTES and result["verified_raw_bytes"] == MAX_RAW_BYTES
                and result["consumed_envelope_bytes"] <= MAX_ENVELOPE_BYTES):
            return report
        report.update(status="PASS_SYNTHETIC_ENVELOPE_HOST_ONLY",
                      reason="full_size_fake_envelopes_verified",
                      peak_rss_bytes=peak, elapsed_seconds=round(time.monotonic() - started, 3),
                      reader=result, dependencies=dependency_status())
    except Exception:
        pass
    return report


if __name__ == "__main__":
    result = rehearsal()
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["status"] == "PASS_SYNTHETIC_ENVELOPE_HOST_ONLY" else 1)
