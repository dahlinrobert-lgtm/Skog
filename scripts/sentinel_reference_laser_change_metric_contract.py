"""Artificial group-level clearcut metric rehearsal, not model evaluation.

A harvest label without independently established subtype is not a clearcut
label. Partial harvest and storm damage are distinct challenge groups, not
stable-forest negatives. No source/label/prediction/timing authority.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_change_metric_contract"}')
    raise SystemExit(2)

import hashlib
import json

MAX_GROUPS = 32
GROUPS = tuple("fixture_g%02d" % i for i in range(MAX_GROUPS))
FAMILIES = tuple("fixture_f%02d" % i for i in range(MAX_GROUPS))
CLASSES = ("fixture_clearcut", "fixture_stable", "fixture_partial_harvest",
           "fixture_storm_damage", "fixture_other_change", "fixture_harvest_unspecified",
           "fixture_indeterminate")
BINARY = CLASSES[:2]
CHALLENGE = CLASSES[2:5]
PREDICTIONS = ("fixture_clearcut_alert", "fixture_no_alert", "fixture_abstain")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_metric_consistent": census is not None,
            "synthetic_metric_census": census, "actual_reference_verified": False,
            "actual_subtype_verified": False, "actual_split_isolation_verified": False,
            "actual_model_execution_verified": False, "actual_accuracy_verified": False,
            "actual_scope_or_timing_verified": False, "model_evaluation_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def _fraction(n, d):
    return {"numerator": n, "denominator": d} if d else None


def rehearse_change_metrics(roster, roster_receipt, predictions, result_receipt):
    """Closed hypothetical cohort projection; not the existing private intent.

    Caller-held exact pins bind an invented roster and results, not chronology.
    One family/group per observation unit. Other-change alerts tracked apart
    from binary clearcut-vs-stable metrics. Abstention is never a true negative.
    """
    if type(roster) is not list or not 1 <= len(roster) <= MAX_GROUPS:
        return _report("fixture_roster_rejected")
    groups, family_splits = {}, {}
    for row in roster:
        if (type(row) is not dict or set(row) != {"group", "family", "split", "reference_class", "support"}
                or any(type(row[k]) is not str for k in ("group", "family", "split", "reference_class"))
                or row["group"] not in GROUPS or row["family"] not in FAMILIES
                or row["split"] not in ("train", "validation", "test")
                or row["reference_class"] not in CLASSES or type(row["support"]) is not bool):
            return _report("fixture_roster_row_rejected")
        if row["group"] in groups:
            return _report("fixture_duplicate_group")
        if row["family"] in family_splits:
            return _report("fixture_cross_split_family" if family_splits[row["family"]] != row["split"]
                           else "fixture_duplicate_family")
        family_splits[row["family"]] = row["split"]
        groups[row["group"]] = row
    expected_roster = {"synthetic_only": True, "target": "fixture_explicit_clearcut",
                       "roster_sha256": _hash(roster)}
    if (type(roster_receipt) is not dict or set(roster_receipt) != set(expected_roster)
            or any(type(roster_receipt[k]) is not type(v) or roster_receipt[k] != v
                   for k, v in expected_roster.items())):
        return _report("fixture_roster_receipt_rejected")
    targets = {g: r["reference_class"] for g, r in groups.items()
               if r["split"] == "test" and r["support"] and r["reference_class"] in BINARY + CHALLENGE}
    if not any(cls in BINARY for cls in targets.values()):
        return _report("fixture_no_binary_test_reference")
    if type(predictions) is not list or len(predictions) != len(targets):
        return _report("fixture_prediction_count_rejected")
    seen = {}
    for row in predictions:
        if (type(row) is not dict or set(row) != {"group", "decision"}
                or type(row["group"]) is not str or row["group"] not in targets
                or row["group"] in seen or type(row["decision"]) is not str
                or row["decision"] not in PREDICTIONS):
            return _report("fixture_prediction_scope_rejected")
        seen[row["group"]] = row["decision"]
    expected_result = {"synthetic_only": True, "roster_receipt_sha256": _hash(roster_receipt),
                       "predictions_sha256": _hash(predictions)}
    if (type(result_receipt) is not dict or set(result_receipt) != set(expected_result)
            or any(type(result_receipt[k]) is not type(v) or result_receipt[k] != v
                   for k, v in expected_result.items())):
        return _report("fixture_metric_receipt_rejected")
    excluded_non_test = excluded_unsupported = excluded_uncertain = 0
    for row in roster:
        if row["split"] != "test":
            excluded_non_test += 1
        elif not row["support"]:
            excluded_unsupported += 1
        elif row["reference_class"] not in BINARY + CHALLENGE:
            excluded_uncertain += 1
    counts = dict(tp=0, fp=0, tn=0, fn=0, positive_abstain=0, negative_abstain=0)
    challenges = {cls: dict(alert=0, no_alert=0, abstain=0) for cls in CHALLENGE}
    for group, cls in targets.items():
        decision = seen[group]
        if cls in CHALLENGE:
            challenges[cls][{"fixture_clearcut_alert": "alert", "fixture_no_alert": "no_alert",
                             "fixture_abstain": "abstain"}[decision]] += 1
        elif cls == BINARY[0]:
            counts[{"fixture_clearcut_alert": "tp", "fixture_no_alert": "fn",
                    "fixture_abstain": "positive_abstain"}[decision]] += 1
        else:
            counts[{"fixture_clearcut_alert": "fp", "fixture_no_alert": "tn",
                    "fixture_abstain": "negative_abstain"}[decision]] += 1
    tp, fp, tn, fn = (counts[k] for k in ("tp", "fp", "tn", "fn"))
    decided = tp+fp+tn+fn
    binary = sum(counts.values())
    challenge_count = sum(sum(c.values()) for c in challenges.values())
    if binary + challenge_count + excluded_non_test + excluded_unsupported + excluded_uncertain != len(roster):
        return _report("fixture_metric_denominator_rejected")
    # Conditional metrics are explicitly restricted to decided binary groups.
    # No challenge alert is silently included in stable negatives; no rate
    # claims are made on real data and no zero-denominator defaults to 0 or 1.
    metrics = {"precision": _fraction(tp, tp+fp), "recall": _fraction(tp, tp+fn),
               "specificity": _fraction(tn, tn+fp), "f1": _fraction(2*tp, 2*tp+fp+fn)}
    return _report("synthetic_change_metric_complete", {
        "roster_groups": len(roster), "binary_groups": binary, "binary_decided": decided,
        "excluded_non_test": excluded_non_test, "excluded_unsupported": excluded_unsupported,
        "excluded_uncertain_or_unspecified": excluded_uncertain, "challenge_groups": challenge_count,
        "binary_counts": counts, "challenge_counts": challenges,
        "binary_decision_coverage": _fraction(decided, binary), "decided_binary_metrics": metrics,
        "complete_binary_metrics": metrics if decided == binary else None})
