"""Offline frozen snapshot binding; aggregate-only output."""
import hashlib
import json
from .harvest_derived_parity import compare
from .harvest_derived_geometry_proof import derive
from .harvest_derived_test_envelope import replay_matches
from .harvest_derived_commitment import commitment

EXPECTED = {
    "source_snapshot_id": "20261202T180727Z",
    "record_count": 133809,
    "canonical_sha256": "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325",
    "export_bytes": 319998857,
    "export_sha256": "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2",
}

def verify_binding(raw, manifest, restore, expected):
    for key, value in expected.items():
        if manifest.get(key) != value:
            raise ValueError("manifest binding mismatch")
    if len(raw) != expected["export_bytes"] or hashlib.sha256(raw).hexdigest() != expected["export_sha256"]:
        raise ValueError("export binding mismatch")
    for key in ("source_snapshot_id", "record_count", "canonical_sha256"):
        if restore.get(key) != expected[key]:
            raise ValueError("restore binding mismatch")
    if restore.get("status") != "complete" or restore.get("read_only") is not True or restore.get("source_archive_modified") is not False:
        raise ValueError("restore preservation mismatch")
    features = json.loads(raw)["cutting_notifications"]["features"]
    if not isinstance(features, list) or len(features) != expected["record_count"]:
        raise ValueError("feature count mismatch")

def replay(raw, manifest, restore, *, expected):
    verify_binding(raw, manifest, restore, expected)
    args = dict(source_bytes=raw, expected_sha256=expected["export_sha256"],
                snapshot_id=expected["source_snapshot_id"])
    report = compare(**args)
    first, second = derive(**args), derive(**args)
    replay_matches(first, second)
    if first["partition"] != report["partition"] or first["runtime"] != report["runtime"]:
        raise ValueError("replay aggregate mismatch")
    if commitment(first) != report["replay_commitment_sha256"]:
        raise ValueError("replay commitment mismatch")
    return {**report, "manifest_binding_verified": True,
            "same_process_geometry_replay_verified": True,
            "canonical_sha256": expected["canonical_sha256"],
            "source_removal_inference_allowed": False}
