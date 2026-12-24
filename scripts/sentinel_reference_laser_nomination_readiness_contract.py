"""Synthetic pre-acquisition decision packet; not a geometry engine or consent.

Compose 15C nomination and the existing local-only archive envelope.
The invented observations model evidence a future private review must obtain.
No actual source, polygon, provider, filesystem, native runtime or owner access.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_nomination_readiness_contract"}')
    raise SystemExit(2)

import hashlib
from . import sentinel_reference_laser_geographic_nomination_contract as geo
from . import sentinel_reference_laser_local_pilot_contract as pilot
from . import sentinel_reference_laser_archive_target_contract as archive


def _fixture_pin(label):
    return hashlib.sha256(("fixture-readiness-v1:" + label).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_decision_packet_consistent": census is not None,
            "synthetic_packet_census": census,
            "actual_boundary_verified": False, "actual_geometry_verified": False,
            "actual_catalog_verified": False, "actual_runtime_verified": False,
            "actual_rights_verified": False, "actual_capacity_verified": False,
            "actual_cost_verified": False, "actual_cell_selected": False,
            "owner_approval_verified": False, "metadata_listing_authorized": False,
            "download_authorized": False, "storage_write_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def rehearse_readiness(scope, candidates, nomination_receipt, observations, limits, receipt):
    """Check a fictional private packet for ONE initial object, not its pair.

    Geometry statements are independent invented observations, not computed
    polygons. Strict covers is required, never a rounded area, centroid, repair
    or bounding-box proxy. The old rectangle gate remains synthetic too.
    Distinct fixture pins are not actual source bytes or authentic attestations.
    """
    nominated = geo.rehearse_nomination(scope, candidates, nomination_receipt)
    if nominated["synthetic_nomination_consistent"] is not True:
        return _report("fixture_nomination_required")
    census = nominated["synthetic_nomination_census"]
    plan = next(row["pilot"] for row in candidates
                if row["cell_id"] == census["nominated_fixture_cell"])
    mapping = plan["mappings"][0]
    boundary = {"synthetic_only": True, "reference": "fixture-fixed-2025-study",
                "municipality": "fixture-2580", "crs": "EPSG:3006",
                "geometry_type": "MultiPolygon", "source_sha256": _fixture_pin("boundary-source"),
                "geometry_sha256": _fixture_pin("boundary-geometry"), "valid": True,
                "native_unchanged": True, "historical_equivalence_claimed": False}
    index = {"synthetic_only": True, "product": "fixture_laser_skog",
             "source_sha256": _fixture_pin("index-source"), "crs": "EPSG:3006",
             "census_receipt_sha256": nomination_receipt["roster_sha256"],
             "cell": census["nominated_fixture_cell"],
             "geometry_sha256": _fixture_pin("index-geometry:" + census["nominated_fixture_cell"]),
             "valid": True, "native_unchanged": True}
    coverage = {"synthetic_only": True, "boundary_geometry_sha256": boundary["geometry_sha256"],
                "index_geometry_sha256": index["geometry_sha256"], "predicate": "covers",
                "covers": True, "intersects": True, "buffer_or_repair": False,
                "used_bbox_or_centroid": False, "runtime_sha256": _fixture_pin("geometry-runtime")}
    catalog = {"synthetic_only": True, "product": "fixture_laser_skog",
               "pilot_receipt_sha256": census["pilot_receipt_sha256"],
               "catalog_sha256": _fixture_pin("catalog"), "metadata_only_observation": True,
               "whole_objects": 1, "declared_bytes": mapping["declared_bytes"]}
    rights = {"synthetic_only": True, "scope_sha256": plan["receipt"]["source_scope_sha256"],
              "terms_sha256": _fixture_pin("terms"), "review": "fixture-private-analysis-only",
              "no_customer_release": True, "no_second_object": True}
    transport = {"synthetic_only": True, "profile_sha256": _fixture_pin("service-profile"),
                 "isolation_sha256": _fixture_pin("isolation"), "tls_sha256": _fixture_pin("tls"),
                 "actual_runtime_started": False}
    expected = {"boundary": boundary, "index": index, "coverage": coverage,
                "catalog": catalog, "rights": rights, "transport": transport}
    if (type(observations) is not dict or set(observations) != set(expected)
            or not all(pilot._exact(observations[k], v, set()) for k, v in expected.items())):
        return _report("fixture_independent_review_observations_rejected")
    if (not pilot._exact(limits, {"synthetic_only": True, "target": "local_only",
                                  "owner_decision": "not_requested", "extra_cost_minor": 0,
                                  "second_object": False, "stage_outside_sync": True},
                         {"max_seconds", "transfer_budget_bytes", "free_bytes", "reserve_bytes"})
            or not pilot._bounded_int(limits["max_seconds"], plan["intent"]["max_transfer_seconds"])
            or not pilot._bounded_int(limits["transfer_budget_bytes"], plan["intent"]["max_transfer_bytes"])):
        return _report("fixture_private_limits_rejected")
    size = mapping["declared_bytes"]
    manifest = archive._fixture_manifest([size])
    envelope = archive.rehearse_target(
        {**archive.PLAN, "manifest_sha256": hashlib.sha256(manifest).hexdigest()},
        manifest, [size],
        {k: limits[k] for k in ("free_bytes", "reserve_bytes", "transfer_budget_bytes")},
        {"kind": "local_only", "fixture_target": "fixture-local-hold", "private": True,
         "separate_scope": True, "synthetic_only": True})
    if envelope["reason"] != "synthetic_local_hold_envelope":
        return _report("fixture_capacity_envelope_rejected")
    expected_receipt = {"synthetic_only": True, "nomination_sha256": pilot._hash(nomination_receipt),
                        "observations_sha256": pilot._hash(observations),
                        "limits_sha256": pilot._hash(limits)}
    if not pilot._exact(receipt, expected_receipt, set()):
        return _report("fixture_readiness_receipt_rejected")
    return _report("synthetic_private_decision_packet_complete", {
        "whole_objects": 1, "declared_fixture_bytes": size,
        "max_fixture_seconds": limits["max_seconds"],
        "local_coexistence_fixture_bytes": envelope["synthetic_envelope"]["local_copy_bytes"],
        "reserve_fixture_bytes": limits["reserve_bytes"],
        "cloud_bytes": 0, "owner_decision": "not_requested"})
