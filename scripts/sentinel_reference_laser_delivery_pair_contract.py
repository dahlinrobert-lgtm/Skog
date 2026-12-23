"""Bounded artificial two-delivery custody and comparison rehearsal.

Two documented-in-fixture G3 deliveries only, not a G2 decoder, discovery,
download, normalization or proof of historical provider availability.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_delivery_pair_contract"}')
    raise SystemExit(2)

import hashlib
from . import sentinel_reference_laser_local_pilot_contract as pilot
from . import sentinel_reference_laser_change_features_contract as change

_DELIVERY_KEYS = {"delivery_id", "availability", "pilot", "object_bytes",
                  "observation", "custody"}
_PILOT_KEYS = {"source_plan", "intent", "mappings", "transcript", "receipt"}


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_delivery_pair_consistent": census is not None,
            "synthetic_pair_census": census,
            "actual_historical_availability_verified": False,
            "actual_original_bytes_verified": False,
            "actual_normalization_verified": False,
            "actual_scan_dates_verified": False,
            "actual_comparable_coverage_verified": False,
            "actual_change_or_cause_verified": False,
            "actual_rights_verified": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "model_evaluation_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def rehearse_delivery_pair(before, after, receipt):
    """Bind two independent whole-object plans to normalized cell fixtures.

    Opaque invented bytes and declared normalization custody are not a decoder
    result. Candidate date sets must be wholly ordered, and every usable pixel
    still needs its separate association. No date from filename/modification.
    """
    for delivery, identity in ((before, "fixture-delivery-before"),
                               (after, "fixture-delivery-after")):
        if (type(delivery) is not dict or set(delivery) != _DELIVERY_KEYS
                or type(delivery["delivery_id"]) is not str
                or delivery["delivery_id"] != identity
                or type(delivery["availability"]) is not str
                or delivery["availability"] != "fixture_documented_available"):
            return _report("fixture_delivery_identity_or_availability_rejected")
        p = delivery["pilot"]
        if type(p) is not dict or set(p) != _PILOT_KEYS:
            return _report("fixture_pilot_shape_rejected")
        planned = pilot.rehearse_local_pilot(**p)
        if planned["synthetic_local_pilot_consistent"] is not True:
            return _report("fixture_whole_object_plan_required")
        raw = delivery["object_bytes"]
        if (type(raw) is not bytes
                or len(raw) != planned["synthetic_local_pilot_census"]["declared_transfer_bytes"]):
            return _report("fixture_original_byte_count_rejected")
        obs = delivery["observation"]
        if type(obs) is not dict or set(obs) != change._KEYS:
            return _report("fixture_normalized_observation_shape_rejected")
        if change.scan.rehearse_scan_dates(**obs)["synthetic_scan_date_consistent"] is not True:
            return _report("fixture_scan_date_required")
        row = p["mappings"][0]
        if (obs["header"]["bounds"] != p["intent"]["cell_bounds"]
                or obs["index_rows"] != [{"cell": row["cell"], "scan_days": row["scan_days"]}]):
            return _report("fixture_cell_or_index_custody_mismatch")
        expected = {"synthetic_only": True, "delivery_id": identity,
                    "availability": delivery["availability"],
                    "normalization": "fixture_cell_extract_not_decoded",
                    "original_sha256": hashlib.sha256(raw).hexdigest(),
                    "pilot_receipt_sha256": pilot._hash(p["receipt"]),
                    "scan_receipt_sha256": pilot._hash(obs["receipt"])}
        if not pilot._exact(delivery["custody"], expected, set()):
            return _report("fixture_delivery_custody_rejected")
    b, a = before["pilot"], after["pilot"]
    if (b["intent"]["cell_bounds"] != a["intent"]["cell_bounds"]
            or before["observation"]["header"] != after["observation"]["header"]):
        return _report("fixture_same_cell_grid_required")
    if (before["custody"]["original_sha256"] == after["custody"]["original_sha256"]
            or b["receipt"]["selection_sha256"] == a["receipt"]["selection_sha256"]):
        return _report("fixture_distinct_delivery_bytes_and_selection_required")
    if b["mappings"][0]["scan_days"][-1] >= a["mappings"][0]["scan_days"][0]:
        return _report("fixture_candidate_periods_not_disjoint_ordered")
    expected = {"synthetic_only": True,
                "before_custody_sha256": pilot._hash(before["custody"]),
                "after_custody_sha256": pilot._hash(after["custody"])}
    if not pilot._exact(receipt, expected, set()):
        return _report("fixture_pair_receipt_rejected")
    bo, ao = before["observation"], after["observation"]
    feature_receipt = {"synthetic_only": True,
                       "before_scan_receipt_sha256": pilot._hash(bo["receipt"]),
                       "after_scan_receipt_sha256": pilot._hash(ao["receipt"])}
    report = change.rehearse_change_features(bo, ao, feature_receipt)
    if report["synthetic_change_features_consistent"] is not True:
        return _report("fixture_comparable_observations_required")
    features = report["synthetic_change_features"]
    return _report("synthetic_delivery_pair_complete", {
        "deliveries": 2, "metadata_cells": 1,
        "declared_total_object_bytes": len(before["object_bytes"]) + len(after["object_bytes"]),
        "before_candidate_days": len(b["mappings"][0]["scan_days"]),
        "after_candidate_days": len(a["mappings"][0]["scan_days"]),
        "total_cell_pixels": features["total_pixels"],
        "excluded_pixels": features["excluded_pixels"],
        "eligible_pair_pixels": features["loss_pixels"] + features["equal_pixels"] + features["gain_pixels"],
        "loss_pixels": features["loss_pixels"], "equal_pixels": features["equal_pixels"],
        "gain_pixels": features["gain_pixels"],
    })
