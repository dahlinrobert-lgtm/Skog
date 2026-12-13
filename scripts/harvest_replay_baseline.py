"""Reviewed run #2 baseline; experimental cross-run comparison only."""
BASELINE_RUN = 49102830410
EXPECTED_FIELDS = {
    "version": "harvest-derived-parity/v1",
    "snapshot_id": "20261202T180727Z",
    "source_sha256": "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2",
    "canonical_sha256": "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325",
    "runtime": {"shapely":"2.2.0","geos":"3.14.1","pyproj":"3.8.0","proj":"9.8.1"},
    "partition": {"version":"harvest-quarantine/v1","source_count":133809,
        "projected_count":133799,"quarantine_count":10,
        "quarantine_reasons":{"invalid_source":8,"projected_invalid_topology":2},
        "identity_partition_verified":True,"historical_crs_verified":False,
        "serving_approved":False,"source_removal_inference_allowed":False},
    "exact_disposition_parity": True,
    "geometry_digest_coverage": 133799,
    "manifest_binding_verified": True,
    "same_process_geometry_replay_verified": True,
    "historical_crs_verified": False,
    "serving_approved": False,
    "source_removal_inference_allowed": False,
    "replay_commitment_version": "harvest-replay-commitment/v1",
    "replay_commitment_sha256": "74db0a9dc3bb102c27b36c7ca36e91bcebb6c79f6e16d95b972fcdeafaf289f2",
}

def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(exact(actual[k], v) for k,v in expected.items())
    return actual == expected

def verify_baseline(report):
    for key, expected in EXPECTED_FIELDS.items():
        if key not in report or not exact(report[key], expected):
            raise ValueError("reviewed replay baseline mismatch: " + key)
    return {"cross_run_baseline_verified": True, "baseline_run_id": BASELINE_RUN}
