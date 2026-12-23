"""Artificial thinning-candidate/abstention rehearsal, never a classifier.

Paired normalized heights, narrow linear loss patterns and hypothetical
context only. Track indications, even if height-derived, are not independent
truth. All numerical rules describe an invented fixture, not forestry.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_thinning_candidate_contract"}')
    raise SystemExit(2)

import hashlib
import json
import struct
from . import sentinel_reference_laser_change_features_contract as features
from . import sentinel_reference_laser_scan_date_contract as scan

_CONTEXT_KEYS = {"synthetic_only", "epsg", "bounds", "before_day", "after_day",
                 "optical_signal", "treatment_context", "competing_context",
                 "track_source", "track_observation_day"}
_ALLOWED = {
    "optical_signal": ("fixture_partial_canopy_loss", "fixture_extensive_loss", "fixture_unknown"),
    "treatment_context": ("fixture_thinning_indication", "fixture_selective_harvest_indication",
                          "fixture_clearcut_indication", "fixture_unknown"),
    "competing_context": ("fixture_no_conflict_observed", "fixture_storm_conflict",
                          "fixture_other_conflict", "fixture_unknown"),
    "track_source": ("fixture_height_track_indication", "fixture_orthophoto_track_indication",
                     "fixture_no_track_indication", "fixture_conflicting_track_indication",
                     "fixture_unknown"),
}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, candidate=False):
    return {"decision": "HOLD", "reason": reason, "synthetic_thinning_candidate": candidate,
            "actual_physical_change_verified": False, "actual_thinning_verified": False,
            "actual_cause_verified": False, "actual_track_evidence_verified": False,
            "actual_context_verified": False, "actual_independence_verified": False,
            "actual_accuracy_verified": False, "model_evaluation_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def _parallel_tracks(indices, width):
    """Two one-pixel straight, separated, overlapping runs, either axis.

    Strict artificial morphology: not a real track detector. Curves, mixed
    patterns, single or interrupted tracks do not pass this fixture.
    """
    points = [divmod(i, width) for i in indices]
    for axis in (0, 1):
        lines = {}
        for point in points:
            lines.setdefault(point[axis], set()).add(point[1-axis])
        if len(lines) != 2:
            continue
        a, b = sorted(lines)
        if b-a < 2:
            continue
        first, second = lines[a], lines[b]
        if (len(first) >= 3 and len(second) >= 3
                and len(first) == max(first)-min(first)+1
                and len(second) == max(second)-min(second)+1
                and len(first & second) >= 3):
            return True
    return False


def rehearse_thinning_candidate(before, after, feature_receipt, context, receipt):
    """Combine exact synthetic paired inputs with distinct context evidence."""
    checked = features.rehearse_change_features(before, after, feature_receipt)
    if checked["synthetic_change_features_consistent"] is not True:
        return _report("fixture_change_features_required")
    h = before["header"]
    c = checked["synthetic_change_features"]
    if (type(context) is not dict or set(context) != _CONTEXT_KEYS
            or context["synthetic_only"] is not True or type(context["epsg"]) is not int
            or context["epsg"] != h["epsg"]
            or type(context["bounds"]) is not list or len(context["bounds"]) != 4
            or any(type(v) is not int for v in context["bounds"])
            or context["bounds"] != h["bounds"]
            or any(type(context[k]) is not str or context[k] not in allowed
                   for k, allowed in _ALLOWED.items())
            or not scan._day(context["before_day"]) or not scan._day(context["after_day"])
            or not scan._day(context["track_observation_day"])):
        return _report("fixture_context_rejected")
    expected = {"synthetic_only": True, "feature_receipt_sha256": _hash(feature_receipt),
                "context_sha256": _hash(context)}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_thinning_receipt_rejected")
    n = c["total_pixels"]
    if n < 36 or c["excluded_pixels"] or c["non_increasing_date_pixels"]:
        return _report("fixture_complete_pair_required")
    if ({a["acquisition_day"] for a in before["associations"]} != {context["before_day"]}
            or {a["acquisition_day"] for a in after["associations"]} != {context["after_day"]}
            or not context["before_day"] < context["track_observation_day"] <= context["after_day"]):
        return _report("fixture_context_dates_mismatch")
    # Invented diagnostic range: 1/8..1/2 area loses >=50 dm, at least
    # half retains >=80 dm with <=20 dm change, and the large-loss pixels
    # form two narrow parallel low-height runs. Not calibrated thresholds.
    gaps, retained = set(), 0
    for i, ((a,), (b,)) in enumerate(zip(struct.iter_unpack("<h", before["payload"]),
                                        struct.iter_unpack("<h", after["payload"]))):
        if a-b >= 50 and 5 <= b <= 20:
            gaps.add(i)
        if a >= 80 and b >= 80 and abs(a-b) <= 20:
            retained += 1
    if (len(gaps) != c["large_loss_pixels"] or len(gaps)*8 < n
            or len(gaps)*2 > n or retained*2 < n or not _parallel_tracks(gaps, h["width"])):
        return _report("fixture_morphology_not_candidate")
    if context["competing_context"] != "fixture_no_conflict_observed":
        return _report("fixture_competing_cause_unresolved")
    if (context["optical_signal"] != "fixture_partial_canopy_loss"
            or context["treatment_context"] != "fixture_thinning_indication"
            or context["track_source"] not in ("fixture_height_track_indication",
                                                "fixture_orthophoto_track_indication")):
        return _report("fixture_context_insufficient")
    return _report("synthetic_thinning_candidate_only", True)
