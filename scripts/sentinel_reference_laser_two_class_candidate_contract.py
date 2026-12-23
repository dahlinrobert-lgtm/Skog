"""Common artificial clearcut/thinning arbitration; never a classifier.

Both child policies receive the same normalized pair and one pinned invented
context. Neither agreement nor track absence establishes real treatment truth.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_two_class_candidate_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_change_features_contract as features
from . import sentinel_reference_laser_clearcut_candidate_contract as clearcut
from . import sentinel_reference_laser_thinning_candidate_contract as thinning
from . import sentinel_reference_laser_scan_date_contract as scan

_SHARED = {"synthetic_only", "epsg", "bounds", "before_day", "after_day"}
_ALLOWED = {
    "optical_signal": ("fixture_partial_canopy_loss", "fixture_extensive_loss",
                       "fixture_unknown", "fixture_mixed"),
    "treatment_context": ("fixture_thinning_indication", "fixture_clearcut_indication",
                          "fixture_selective_harvest_indication", "fixture_unknown", "fixture_mixed"),
    "competing_context": ("fixture_no_conflict_observed", "fixture_storm_conflict",
                          "fixture_other_conflict", "fixture_unknown"),
    "track_source": ("fixture_height_track_indication", "fixture_orthophoto_track_indication",
                     "fixture_no_track_indication", "fixture_conflicting_track_indication", "fixture_unknown"),
}
_FLAGS = ("actual_physical_change_verified", "actual_clearcut_verified",
          "actual_thinning_verified", "actual_cause_verified", "actual_context_verified",
          "actual_track_evidence_verified", "actual_independence_verified",
          "actual_accuracy_verified", "model_evaluation_authorized", "customer_release_authorized")
_NEGATIVE_REASONS = ("fixture_change_features_required", "fixture_context_rejected",
                     "fixture_candidate_receipt_rejected", "fixture_thinning_receipt_rejected",
                     "fixture_complete_pair_required", "fixture_context_dates_mismatch",
                     "fixture_morphology_not_candidate", "fixture_competing_cause_unresolved",
                     "fixture_context_insufficient")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _pin(feature_receipt, context):
    return {"synthetic_only": True, "feature_receipt_sha256": _hash(feature_receipt),
            "context_sha256": _hash(context)}


def _report(reason, candidate="fixture_indeterminate"):
    return {"decision": "HOLD", "reason": reason, "synthetic_candidate": candidate,
            **dict.fromkeys(_FLAGS, False), "network_requests": 0}


def _child_candidate(report, kind):
    """Strict child schema: malformed or upgraded authority cannot propagate."""
    flag = "synthetic_" + kind + "_candidate"
    flags = set(_FLAGS) - ({"actual_thinning_verified", "actual_track_evidence_verified",
                            "actual_independence_verified"} if kind == "clearcut"
                           else {"actual_clearcut_verified"})
    if (type(report) is not dict or set(report) != flags | {flag, "decision", "reason", "network_requests"}
            or report["decision"] != "HOLD" or type(report["network_requests"]) is not int
            or report["network_requests"] != 0 or any(report[k] is not False for k in flags)
            or type(report[flag]) is not bool or type(report["reason"]) is not str):
        return None
    if report[flag]:
        return True if report["reason"] == "synthetic_" + kind + "_candidate_only" else None
    return False if report["reason"] in _NEGATIVE_REASONS else None


def _arbitrate(c, t, context):
    if c is None or t is None:
        return _report("fixture_child_report_rejected")
    if c and t:
        return _report("fixture_dual_candidate_conflict")
    if (context["competing_context"] != "fixture_no_conflict_observed"
            or context["optical_signal"] in ("fixture_unknown", "fixture_mixed")
            or context["treatment_context"] in ("fixture_unknown", "fixture_mixed",
                                                "fixture_selective_harvest_indication")
            or context["track_source"] in ("fixture_unknown", "fixture_conflicting_track_indication")):
        return _report("fixture_context_unresolved")
    # Positive track context opposes a clearcut-only interpretation. A no-track
    # indication is merely absence of a fictional observation, never proof.
    if (c and context["optical_signal"] == "fixture_extensive_loss"
            and context["treatment_context"] == "fixture_clearcut_indication"
            and context["track_source"] == "fixture_no_track_indication"):
        return _report("fixture_single_candidate_only", "fixture_clearcut_candidate")
    if (t and context["optical_signal"] == "fixture_partial_canopy_loss"
            and context["treatment_context"] == "fixture_thinning_indication"
            and context["track_source"] in ("fixture_height_track_indication",
                                            "fixture_orthophoto_track_indication")):
        return _report("fixture_single_candidate_only", "fixture_thinning_candidate")
    return _report("fixture_no_coherent_candidate")


def rehearse_two_class_candidate(before, after, feature_receipt, context, receipt):
    checked = features.rehearse_change_features(before, after, feature_receipt)
    if checked["synthetic_change_features_consistent"] is not True:
        return _report("fixture_change_features_required")
    h = before["header"]
    if (type(context) is not dict or set(context) != _SHARED | set(_ALLOWED) | {"track_observation_day"}
            or context["synthetic_only"] is not True or type(context["epsg"]) is not int
            or context["epsg"] != h["epsg"] or type(context["bounds"]) is not list
            or len(context["bounds"]) != 4 or any(type(v) is not int for v in context["bounds"])
            or context["bounds"] != h["bounds"]
            or any(type(context[k]) is not str or context[k] not in allowed for k, allowed in _ALLOWED.items())
            or any(not scan._day(context[k]) for k in ("before_day", "after_day", "track_observation_day"))):
        return _report("fixture_context_rejected")
    expected = _pin(feature_receipt, context)
    if (type(receipt) is not dict or set(receipt) != set(expected)
            or any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_common_receipt_rejected")
    change = checked["synthetic_change_features"]
    if change["excluded_pixels"] or change["non_increasing_date_pixels"]:
        return _report("fixture_complete_pair_required")
    if ({a["acquisition_day"] for a in before["associations"]} != {context["before_day"]}
            or {a["acquisition_day"] for a in after["associations"]} != {context["after_day"]}
            or not context["before_day"] < context["track_observation_day"] <= context["after_day"]):
        return _report("fixture_context_dates_mismatch")
    cc = {k: context[k] for k in _SHARED | {"competing_context"}}
    cc["optical_signal"] = {"fixture_extensive_loss": "fixture_canopy_loss",
                            "fixture_partial_canopy_loss": "fixture_no_corroboration"}.get(
                                context["optical_signal"], "fixture_unknown")
    cc["treatment_context"] = {
        "fixture_clearcut_indication": "fixture_clearcut_indication",
        "fixture_thinning_indication": "fixture_partial_harvest_indication",
        "fixture_selective_harvest_indication": "fixture_partial_harvest_indication",
    }.get(context["treatment_context"], "fixture_unknown")
    tc = dict(context)
    for k in ("optical_signal", "treatment_context"):
        if tc[k] == "fixture_mixed":
            tc[k] = "fixture_unknown"
    c = clearcut.rehearse_clearcut_candidate(before, after, feature_receipt, cc, _pin(feature_receipt, cc))
    t = thinning.rehearse_thinning_candidate(before, after, feature_receipt, tc, _pin(feature_receipt, tc))
    return _arbitrate(_child_candidate(c, "clearcut"), _child_candidate(t, "thinning"), context)
