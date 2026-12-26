"""Inert private metadata wrapper/custody proposal. Synthetic bytes only.

No filesystem, process, network, workflow, provider or upload operation.
Matching a declared receipt is not attestation or authority.
"""
import hashlib

TARGET = "dahlinrobert-lgtm/skogssikt-beta-qualification"
VERSION = "1.66.0"
PINS = {
    "pm035-playwright-metadata-preflight.py":
        (7540, "fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d"),
    "pm035-playwright-metadata-preflight.test.py":
        (5542, "56057420e7f611dc73e6af8256dc497561ab61c5bf997a0565d90712b0d57a66"),
    "pm035-playwright-metadata-transport.py":
        (11622, "33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2"),
    "pm035-playwright-metadata-transport.test.py":
        (9995, "82a93cf05b3d0d7587e925435de5f0cef23dbf3cc953bd3d2daa44ed38c26dd3"),
}
PREFIX = ("attempt-started.json", "index.json", "tag-receipt.json",
          "manifest.json", "playwright.json", "playwright-core.json", "release.json")
SUMMARY = "summary.json"
MAX_RAW = 2 * 1024 * 1024
MAX_GENERATED = 4096
MAX_TOTAL = 5 * MAX_RAW + 3 * MAX_GENERATED
LIMITS = {name: MAX_GENERATED if name in
          ("attempt-started.json", "tag-receipt.json", SUMMARY) else MAX_RAW
          for name in (*PREFIX, SUMMARY)}
SCHEMA = "pm035-private-synthetic-custody-v1"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def hold():
    return {"decision": "HOLD", "source_authenticity_verified": False,
            "external_settings_verified": False, "custody_verified": False,
            "budget_verified": False, "owner_execution_authorized": False,
            "workflow_activation_authorized": False, "metadata_authorized": False,
            "acquisition_authorized": False, "browser_authorized": False,
            "hosting_authorized": False, "publication_authorized": False,
            "actual_browser_runs": 0}


def plan(sources):
    """Check exact approved byte inputs; return a non-executable review plan."""
    require(type(sources) is dict and set(sources) == set(PINS), "source scope")
    for name, (size, digest) in PINS.items():
        raw = sources[name]
        require(type(raw) is bytes and len(raw) == size and sha(raw) == digest,
                "source mismatch")
    return {"schema": "pm035-private-wrapper-proposal-v1", "target": TARGET,
            "version": VERSION, "fixture_only": True, "workflow_exists": False,
            "future_workflow_path": ".github/workflows/pm035-consolidated-metadata-01.yml",
            "future_fixed_ref": "refs/heads/ci/pm035-consolidated-metadata-01",
            "source_pins": {n: {"bytes": s, "sha256": h} for n, (s, h) in PINS.items()},
            "runner": "ubuntu-24.04", "max_runs": 1, "max_job_seconds": 300,
            "max_parent_seconds": 120, "max_gets": 5, "max_bytes_each": MAX_RAW,
            "package_layer_binary_gets": 0, "browser_starts": 0,
            "default_input": "DO-NOT-RUN", "future_confirmation_format":
            "RUN-METADATA-ONLY:<reviewed-revision>",
            "transport_scope": "PM035-METADATA-ONLY-1.66.0",
            "permissions": {}, "proposed_retention_days": 3,
            "stages": ["same-job-host-check", "exact-source-check",
                       "exclusive-private-output", "separately-approved-metadata-only",
                       "private-inventory-and-receipt", "separate-custody-readback"],
            "required_reviews": ["private-repository-identity-and-access",
                                 "owner-execution-decision", "support-and-origin",
                                 "account-budget-and-stop-spending", "default-token-and-actions-policy",
                                 "private-artifact-route-and-original-byte-custody",
                                 "same-job-host-and-deadline", "fixed-ref-and-zero-run-census"],
            "file_limits": dict(LIMITS), "max_total_bytes": MAX_TOTAL,
            "public_raw_artifact": False, "public_receipt_details": False,
            **hold()}


def review_synthetic(packet, contents):
    """Check declared synthetic receipt versus opaque test bytes.

    Input is already an in-memory flat mapping, not a zip or actual filesystem.
    A complete-shaped fixture means only byte/roster agreement. Partial prefix
    plus optional summary is preserved as incomplete, never counted as success.
    """
    require(type(packet) is dict and set(packet) == {
        "schema", "kind", "visibility", "transport_decision", "files"}, "packet shape")
    require(packet["schema"] == SCHEMA and packet["kind"] == "SYNTHETIC_ONLY"
            and packet["visibility"] == "PRIVATE_DECLARED", "synthetic scope")
    require(type(packet["transport_decision"]) is str and
            packet["transport_decision"] in ("HOLD", "CONSISTENT_METADATA_ONLY"),
            "transport decision")
    declared = packet["files"]
    require(type(contents) is dict and type(declared) is dict and
            set(contents) == set(declared) and set(contents) <= set(LIMITS), "file scope")
    body = set(contents) - {SUMMARY}
    require(body == set(PREFIX[:len(body)]), "not an observed-prefix roster")
    # The transport writes summary only after successful creation of the attempt
    # marker. No summary by itself can be accepted as evidence.
    require(SUMMARY not in contents or PREFIX[0] in contents, "summary without attempt")
    total = 0
    for name in contents:
        raw = contents[name]
        item = declared[name]
        require(type(raw) is bytes and 0 < len(raw) <= LIMITS[name], "file size")
        require(type(item) is dict and set(item) == {"bytes", "sha256"}
                and type(item["bytes"]) is int and item["bytes"] == len(raw)
                and item["sha256"] == sha(raw), "receipt mismatch")
        total += len(raw)
    require(total <= MAX_TOTAL, "total size")
    full = set(contents) == set(LIMITS)
    consistent = packet["transport_decision"] == "CONSISTENT_METADATA_ONLY"
    require(not consistent or full, "success without complete roster")
    state = ("SYNTHETIC_COMPLETE_SHAPE" if consistent else
             "SYNTHETIC_PARTIAL_OR_FAILED" if contents else "SYNTHETIC_NO_RECEIPT")
    # Do not expose paths, hashes, raw bytes or declared transport outcome.
    return {"state": state, "present_count": len(contents),
            "expected_count": len(LIMITS), "synthetic_only": True, **hold()}
