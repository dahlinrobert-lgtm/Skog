"""Private in-memory experimental disposition envelope, never serving approval."""
import hashlib
import json
import re
from .harvest_quarantine_contract import validate_partition, VERSION as PARTITION_VERSION

VERSION = "harvest-derived-test/v1"

def build_envelope(*, source_bytes, expected_sha256, snapshot_id, source_ids,
                   projected_ids, quarantined):
    if not isinstance(source_bytes, bytes) or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256):
        raise ValueError("invalid source binding")
    if hashlib.sha256(source_bytes).hexdigest() != expected_sha256:
        raise ValueError("source hash mismatch")
    if not isinstance(snapshot_id, str) or not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z", snapshot_id):
        raise ValueError("invalid snapshot label")
    source_ids, projected_ids, quarantined = list(source_ids), list(projected_ids), list(quarantined)
    partition = validate_partition(source_ids, projected_ids, quarantined)
    # Independently derive identities from the exact hashed export.
    features = json.loads(source_bytes)["cutting_notifications"]["features"]
    if not isinstance(features, list):
        raise ValueError("invalid source features")
    actual = []
    for feature in features:
        props = feature.get("properties") or {}
        ident = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        if ident in (None, ""):
            raise ValueError("missing source identity")
        actual.append(str(ident))
    if len(actual) != len(source_ids) or sorted(actual) != sorted(source_ids):
        raise ValueError("source identity binding mismatch")
    rows = sorted([(i, "projected", None) for i in projected_ids] +
                  [(i, "quarantined", reason) for i, reason in quarantined])
    return {"version": VERSION, "snapshot_id": snapshot_id,
            "source_sha256": expected_sha256,
            "projection_version": "harvest-projection-study/v1",
            "diagnostic_version": "projection-rejections/v2",
            "partition_version": PARTITION_VERSION,
            "partition": partition, "private_dispositions": rows,
            "historical_crs_verified": False, "serving_approved": False}

def replay_matches(previous, current):
    """Exact same-snapshot envelope equality; no cross-snapshot deletion inference."""
    if previous != current:
        raise ValueError("experimental replay mismatch")
    return True
