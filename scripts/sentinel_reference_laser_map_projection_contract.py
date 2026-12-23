"""Internal synthetic map-review projection, never a customer geometry layer.

Rebuild the candidate from its exact artificial observations. Review extent
is local pixel space only, not a change footprint, GeoJSON or a real CRS.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_map_projection_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_two_class_candidate_contract as candidate
from . import sentinel_reference_laser_change_features_contract as features

CELLS = tuple("fixture_cell%02d" % i for i in range(16))
_CLASSES = {"fixture_clearcut_candidate": "fixture_review_clearcut_candidate",
            "fixture_thinning_candidate": "fixture_review_thinning_candidate",
            "fixture_indeterminate": "fixture_review_indeterminate"}
_CANDIDATE_FLAGS = ("actual_physical_change_verified", "actual_clearcut_verified",
                    "actual_thinning_verified", "actual_cause_verified", "actual_context_verified",
                    "actual_track_evidence_verified", "actual_independence_verified",
                    "actual_accuracy_verified", "model_evaluation_authorized", "customer_release_authorized")
_FEATURE_FLAGS = ("actual_geometry_verified", "actual_scan_dates_verified", "actual_physical_change_verified",
                  "actual_cause_verified", "actual_clearcut_verified", "actual_thinning_verified",
                  "actual_accuracy_verified", "customer_release_authorized", "model_evaluation_authorized")
_CHANGE_KEYS = ("total_pixels", "excluded_pixels", "non_increasing_date_pixels", "loss_pixels",
                "equal_pixels", "gain_pixels", "loss_dm_sum", "gain_dm_sum", "large_loss_pixels",
                "large_loss_components", "largest_large_loss_component")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _matches(receipt, expected):
    return (type(receipt) is dict and set(receipt) == set(expected)
            and all(type(receipt[k]) is type(v) and receipt[k] == v for k, v in expected.items()))


def _report(reason, preview=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_preview_consistent": preview is not None,
            "synthetic_internal_preview": preview, "customer_map_payload": None, "customer_feed_payload": None,
            "actual_geometry_verified": False, "actual_change_verified": False,
            "actual_class_verified": False, "actual_event_date_verified": False,
            "actual_quality_verified": False, "actual_rights_verified": False,
            "customer_release_authorized": False, "network_requests": 0}


def _closed_report(report, flags, fields):
    return (type(report) is dict and set(report) == set(flags) | set(fields) | {"decision", "network_requests"}
            and type(report["decision"]) is str and report["decision"] == "HOLD"
            and type(report["network_requests"]) is int and report["network_requests"] == 0
            and all(report[k] is False for k in flags))


def rehearse_map_projection(before, after, feature_receipt, context, common_receipt, request, receipt):
    """Make at most a local synthetic preview; no customer geometry or event.

    Valid, unresolved evidence can appear only in the review category.
    Missing/invalid evidence creates no preview and is not a no-change signal.
    The review extent is the observation support rectangle, not a detected
    physical change extent. Dates are observations, never a treatment date.
    """
    if (type(request) is not dict or set(request) != {"synthetic_only", "view", "cell"}
            or request["synthetic_only"] is not True
            or type(request["view"]) is not str or request["view"] != "fixture_internal_map_review"
            or type(request["cell"]) is not str or request["cell"] not in CELLS):
        return _report("fixture_review_request_rejected")
    checked = candidate.rehearse_two_class_candidate(before, after, feature_receipt, context, common_receipt)
    if not _closed_report(checked, _CANDIDATE_FLAGS, ("reason", "synthetic_candidate")):
        return _report("fixture_candidate_report_rejected")
    cls, reason = checked["synthetic_candidate"], checked["reason"]
    if type(cls) is not str or cls not in _CLASSES or type(reason) is not str:
        return _report("fixture_candidate_report_rejected")
    if cls == "fixture_indeterminate":
        # Dual-positive conflict or malformed/missing evidence is an integrity
        # hold, not an ordinary unresolved map item.
        if reason not in ("fixture_context_unresolved", "fixture_no_coherent_candidate"):
            return _report("fixture_review_evidence_required")
    elif reason != "fixture_single_candidate_only":
        return _report("fixture_candidate_report_rejected")
    expected = {"synthetic_only": True, "request_sha256": _hash(request),
                "feature_receipt_sha256": _hash(feature_receipt),
                "common_receipt_sha256": _hash(common_receipt), "candidate_result_sha256": _hash(checked)}
    if not _matches(receipt, expected):
        return _report("fixture_projection_receipt_rejected")
    change = features.rehearse_change_features(before, after, feature_receipt)
    if (not _closed_report(change, _FEATURE_FLAGS, ("reason", "synthetic_change_features_consistent",
                                                    "synthetic_change_features"))
            or change["reason"] != "synthetic_change_features_complete"
            or change["synthetic_change_features_consistent"] is not True):
        return _report("fixture_quality_report_rejected")
    counts = change["synthetic_change_features"]
    w, h = before["header"]["width"], before["header"]["height"]
    if (type(counts) is not dict or set(counts) != set(_CHANGE_KEYS)
            or any(type(v) is not int or v < 0 for v in counts.values())
            or counts["total_pixels"] != w*h or counts["excluded_pixels"] or counts["non_increasing_date_pixels"]
            or sum(counts[k] for k in ("loss_pixels", "equal_pixels", "gain_pixels")) != w*h
            or counts["large_loss_pixels"] > counts["loss_pixels"]
            or counts["largest_large_loss_component"] > counts["large_loss_pixels"]
            or counts["large_loss_components"] > counts["large_loss_pixels"]):
        return _report("fixture_quality_report_rejected")
    # Local grid only: no CRS, transform, source coordinates, raw data, area
    # estimate, calibrated confidence, provider/parcel identifier or GeoJSON.
    preview = {"synthetic_only": True, "view": "fixture_internal_map_review",
               "preview_ref": "fixture_preview_" + _hash(receipt), "cell": request["cell"],
               "category": _CLASSES[cls], "candidate_state": cls, "candidate_reason": reason,
               "local_extent": {"frame": "fixture_pixel_grid", "bounds": [0, 0, w, h],
                                "role": "fixture_observation_support_not_change_footprint"},
               "observation_period": {"before_day": context["before_day"], "after_day": context["after_day"],
                                      "treatment_date": None},
               "quality": {"total_pixels": counts["total_pixels"], "usable_ordered_pixels": w*h,
                           "loss_pixels": counts["loss_pixels"], "equal_pixels": counts["equal_pixels"],
                           "gain_pixels": counts["gain_pixels"], "large_loss_pixels": counts["large_loss_pixels"],
                           "calibrated_confidence": None},
               "projection_receipt_sha256": _hash(receipt), "customer_visibility": "not_assessed",
               "rights_evidence_ref": None}
    return _report("synthetic_internal_map_preview_complete", preview)
