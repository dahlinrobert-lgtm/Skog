"""Artificial clearcut-candidate/abstention rehearsal, never a classifier.

Rebuild paired height features and bind a separate invented context receipt.
All cutoffs and context categories are fixture-only, not forestry thresholds
or evidence of the cause of an actual forest change.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_clearcut_candidate_contract"}')
    raise SystemExit(2)

import hashlib
import json
import struct
from . import sentinel_reference_laser_change_features_contract as features

_CONTEXT_KEYS = {"synthetic_only", "epsg", "bounds", "before_day", "after_day",
                 "optical_signal", "treatment_context", "competing_context"}
_OPTICAL = ("fixture_canopy_loss", "fixture_no_corroboration", "fixture_unknown")
_TREATMENT = ("fixture_clearcut_indication", "fixture_partial_harvest_indication", "fixture_unknown")
_COMPETING = ("fixture_no_conflict_observed", "fixture_storm_conflict", "fixture_other_conflict", "fixture_unknown")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, candidate=False):
    return {"decision": "HOLD", "reason": reason, "synthetic_clearcut_candidate": candidate,
            "actual_physical_change_verified": False, "actual_clearcut_verified": False,
            "actual_cause_verified": False, "actual_context_verified": False,
            "actual_accuracy_verified": False, "model_evaluation_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def rehearse_clearcut_candidate(before, after, feature_receipt, context, receipt):
    """Require a complete fictional area, dates, morphology and context.

    The context is supplied hypothetical evidence, not an actual observation;
    no-conflict-observed does not prove absence of storm or another cause.
    Valid indication plus artificial morphology produces at most a candidate.
    """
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
                   for k, allowed in (("optical_signal", _OPTICAL),
                                      ("treatment_context", _TREATMENT),
                                      ("competing_context", _COMPETING)))
            or type(context["before_day"]) is not str or type(context["after_day"]) is not str):
        return _report("fixture_context_rejected")
    expected = {"synthetic_only": True, "feature_receipt_sha256": _hash(feature_receipt),
                "context_sha256": _hash(context)}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_candidate_receipt_rejected")
    n = c["total_pixels"]
    # Conservative fixture-only area gate; zero/low/missing or unordered samples
    # never contribute to a positive height-loss claim.
    if n < 16 or c["excluded_pixels"] or c["non_increasing_date_pixels"]:
        return _report("fixture_complete_pair_required")
    if ({a["acquisition_day"] for a in before["associations"]} != {context["before_day"]}
            or {a["acquisition_day"] for a in after["associations"]} != {context["after_day"]}):
        return _report("fixture_context_dates_mismatch")
    # Invented diagnostic thresholds: at least 3/4 of area shows >=50 dm
    # loss, at least 3/4 of large-loss pixels connected, and >=3/4 of area
    # has both large loss and low-but-usable post-height (5..20 dm).
    # These are NOT calibrated forestry rules, and low post-height alone
    # does not mean cleared forest.
    residual = sum(a-b >= 50 and 5 <= b <= 20
                   for (a,), (b,) in zip(struct.iter_unpack("<h", before["payload"]),
                                         struct.iter_unpack("<h", after["payload"])))
    if (c["large_loss_pixels"]*4 < n*3
            or c["largest_large_loss_component"]*4 < c["large_loss_pixels"]*3
            or residual*4 < n*3):
        return _report("fixture_morphology_not_candidate")
    if context["competing_context"] != "fixture_no_conflict_observed":
        return _report("fixture_competing_cause_unresolved")
    if (context["optical_signal"] != "fixture_canopy_loss"
            or context["treatment_context"] != "fixture_clearcut_indication"):
        return _report("fixture_context_insufficient")
    return _report("synthetic_clearcut_candidate_only", True)
