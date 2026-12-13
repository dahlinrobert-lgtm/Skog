"""Offline comparison; never publish private identities or geometry digests."""
import json
from .national_harvest_projection_census import study
from .harvest_derived_geometry_proof import derive
from .harvest_derived_commitment import commitment, VERSION as COMMITMENT_VERSION

def compare(*, source_bytes, expected_sha256, snapshot_id):
    envelope = derive(source_bytes=source_bytes, expected_sha256=expected_sha256,
                      snapshot_id=snapshot_id)
    private = []
    report = study(json.loads(source_bytes)["cutting_notifications"]["features"],
                   private_dispositions=private)
    if private != envelope["private_dispositions"]:
        raise ValueError("exact disposition parity mismatch")
    if report["identity_partition"] != envelope["partition"]:
        raise ValueError("aggregate partition parity mismatch")
    expected = [i for i, status, reason in private if status == "projected"]
    if expected != [i for i, digest in envelope["private_geometry_digests"]]:
        raise ValueError("geometry digest coverage mismatch")
    return {"version": "harvest-derived-parity/v1",
            "source_sha256": expected_sha256, "snapshot_id": snapshot_id,
            "partition": report["identity_partition"],
            "exact_disposition_parity": True,
            "geometry_digest_coverage": len(expected),
            "replay_commitment_version": COMMITMENT_VERSION,
            "replay_commitment_sha256": commitment(envelope),
            "runtime": envelope["runtime"],
            "historical_crs_verified": False, "serving_approved": False}
