"""Offline synthetic receipt/parent observation contract. Never authorizes execution.

The caller's observations are not independently authenticated. This checks only
consistency of a fixed test case, not provenance, isolation or a hard deadline.
No file, process, network or trust-store operation is performed here.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_evidence_contract"}')
    raise SystemExit(2)

import json
from types import MappingProxyType

MAX_STDOUT = 1024
MAX_ELAPSED_NS = 30_000_000_000
MAX_BINARY_BYTES = 4 * 1024 * 1024
FIXTURE_SHA256 = "8f04c27407f8082faf5e54b853caf7889a5fccca357e8f653799ab5a10d0d114"
# Fixed, reviewed compile-time variants only; the original default is unchanged.
FIXTURE_PINS = MappingProxyType({
    "pattern": FIXTURE_SHA256,
    "inventory_utf8": "e02a8396e4053adfc8e8b7651f673f411696e65113f808bb24cce07a66d85fdc",
    "inventory_bom": "1f417cea554762ecda4917c1381fb6dc94bc853b87e64f3f6e8ee34fb4c085c6",
})
SOURCE_PINS = MappingProxyType({
    "guarded_reader_job_composition": "86c69314afc934a3734ba538124bc6df741d6284821afb43c00ba4659aad4e0b",
    "path_fixture": "514887165775766035a3ab5410688aeae6196ba92194bc0e583ae93df3c1098c",
    "reader_fixture": "ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45",
    "job_fixture": "278b32ff5e855020e30fef7846294268e01dcb03b9d27d8c0e7eecee801a0f83",
})


def _report(reason, consistent=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_receipt_consistent": consistent,
            "actual_runtime_provenance_verified": False,
            "actual_network_isolation_verified": False,
            "physical_residency_verified": False,
            "hard_os_deadline_verified": False,
            "native_binding_authorized": False, "census_authorized": False,
            "listing_authorized": False, "download_authorized": False}


def _strict(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()))


def _digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def verify_guarded_fixture(stdout, stderr, parent, *, fixture_kind="pattern"):
    """Strictly compare one bounded child success against outer test observations.

    The test selects only a fixed known fixture kind; no arbitrary expected
    digest, owner report, path or authority can be supplied.
    """
    if type(fixture_kind) is not str or fixture_kind not in FIXTURE_PINS:
        return _report("fixture_binding_rejected")
    if type(stdout) is not bytes or not 1 <= len(stdout) <= MAX_STDOUT or type(stderr) is not bytes or stderr:
        return _report("capture_rejected")
    if not stdout.endswith(b"\n") or stdout.count(b"\n") != 1 or b"\r" in stdout.rstrip(b"\r\n"):
        return _report("capture_rejected")
    keys = {"platform", "capture_complete", "direct_exit_code", "elapsed_ns", "stdout_bytes", "stderr_bytes",
            "source_sha256", "binary_before_sha256", "binary_after_sha256", "binary_bytes",
            "fixture_count", "fixture_bytes", "fixture_links", "fixture_sha256"}
    if type(parent) is not dict or set(parent) != keys or type(parent["platform"]) is not str or parent["platform"] not in ("win32", "linux"):
        return _report("parent_shape_rejected")
    windows = parent["platform"] == "win32"
    if (parent["capture_complete"] is not True or type(parent["direct_exit_code"]) is not int or parent["direct_exit_code"] != 0
            or type(parent["elapsed_ns"]) is not int or not 0 < parent["elapsed_ns"] <= MAX_ELAPSED_NS
            or type(parent["stdout_bytes"]) is not int or parent["stdout_bytes"] != len(stdout)
            or type(parent["stderr_bytes"]) is not int or parent["stderr_bytes"] != 0):
        return _report("parent_capture_rejected")
    if (not _strict(parent["source_sha256"], dict(SOURCE_PINS)) or not _digest(parent["binary_before_sha256"])
            or not _digest(parent["binary_after_sha256"]) or parent["binary_before_sha256"] != parent["binary_after_sha256"]
            or type(parent["binary_bytes"]) is not int or not 1 <= parent["binary_bytes"] <= MAX_BINARY_BYTES):
        return _report("artifact_binding_rejected")
    fixture_expected = {"fixture_count": 1 if windows else 0, "fixture_bytes": 4096 if windows else 0,
                        "fixture_links": 1 if windows else 0, "fixture_sha256": FIXTURE_PINS[fixture_kind] if windows else None}
    if not _strict({k: parent[k] for k in fixture_expected}, fixture_expected):
        return _report("fixture_binding_rejected")
    try:
        receipt = json.loads(stdout.decode("ascii"), object_pairs_hook=_unique)
    except (ValueError, RecursionError):
        return _report("receipt_rejected")
    expected = {"decision": "HOLD", "reason": "composition_windows_complete" if windows else "composition_metadata_complete",
                "metadata_fixture_passed": True, "windows_job_fixture_passed": windows,
                "owner_entrypoint": False, "private_files_read": 0, "network_requests": 0,
                "actual_runtime_provenance_verified": False, "actual_network_isolation_verified": False,
                "hard_os_deadline_verified": False, "certificate_store_accessed": False,
                "native_binding_authorized": False, "census_authorized": False,
                "listing_authorized": False, "download_authorized": False}
    if not _strict(receipt, expected):
        return _report("receipt_rejected")
    return _report("synthetic_observation_consistent", True)
