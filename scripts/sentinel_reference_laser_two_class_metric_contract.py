"""Artificial two-class denominator custody; not an actual model evaluation.

A separate invented reference roster is pinned before the invented result
receipt. Pins bind content, not chronology, independence or forestry truth.
Every test group receives a disposition, including unsupported/missing cases.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_two_class_metric_contract"}')
    raise SystemExit(2)

import hashlib
import json

MAX_GROUPS = 32
GROUPS = tuple("fixture_g%02d" % i for i in range(MAX_GROUPS))
FAMILIES = tuple("fixture_f%02d" % i for i in range(MAX_GROUPS))
KNOWN = ("fixture_clearcut", "fixture_thinning", "fixture_stable")
CHALLENGE = ("fixture_storm_damage", "fixture_selective_harvest", "fixture_partial_harvest",
             "fixture_other_change", "fixture_mixed_change")
UNCERTAIN = ("fixture_harvest_unspecified", "fixture_indeterminate")
CLASSES = KNOWN + CHALLENGE + UNCERTAIN
CANDIDATES = ("fixture_clearcut_candidate", "fixture_thinning_candidate")
ABSTAIN = "fixture_indeterminate"
MISSING = "fixture_missing_prediction"
UNSUPPORTED = "fixture_unsupported_reference"
OUTCOMES = CANDIDATES + (ABSTAIN, MISSING)


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _matches(receipt, expected):
    return (type(receipt) is dict and set(receipt) == set(expected)
            and all(type(receipt[k]) is type(v) and receipt[k] == v for k, v in expected.items()))


def _fraction(n, d):
    return {"numerator": n, "denominator": d} if d else None


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_metric_consistent": census is not None,
            "synthetic_metric_census": census, "actual_reference_verified": False,
            "actual_subtype_verified": False, "actual_split_isolation_verified": False,
            "actual_independence_verified": False, "actual_model_execution_verified": False,
            "actual_accuracy_verified": False, "actual_scope_or_timing_verified": False,
            "model_evaluation_authorized": False, "customer_release_authorized": False,
            "network_requests": 0}


def _class_metrics(matrix, index):
    # Restricted to supported known reference groups only. A competing
    # candidate is a decided non-target, not a claim of stable forest.
    target, other = CANDIDATES[index], CANDIDATES[1-index]
    positive = matrix[KNOWN[index]]
    negative = {o: sum(matrix[k][o] for k in KNOWN if k != KNOWN[index]) for o in OUTCOMES}
    tp, fn, fp, tn = positive[target], positive[other], negative[target], negative[other]
    counts = dict(tp=tp, fp=fp, tn=tn, fn=fn, positive_abstain=positive[ABSTAIN],
                  negative_abstain=negative[ABSTAIN], positive_missing=positive[MISSING],
                  negative_missing=negative[MISSING])
    positives, negatives = sum(positive.values()), sum(negative.values())
    decided = tp+fp+tn+fn
    return {"counts": counts, "supported_positive_groups": positives,
            "supported_negative_groups": negatives,
            "decided_known_metrics": {"precision": _fraction(tp, tp+fp),
                                      "recall": _fraction(tp, tp+fn),
                                      "specificity": _fraction(tn, tn+fp)},
            "all_supported_positive_recall": _fraction(tp, positives),
            "all_supported_negative_specificity": _fraction(tn, negatives),
            "known_candidate_coverage": _fraction(decided, positives+negatives)}


def rehearse_two_class_metrics(roster, roster_receipt, results, result_receipt):
    """Count artificial group-level outcomes with no silently dropped test row.

    No stable/no-change prediction is accepted from the candidate-only policy.
    Unsupported reference and unavailable prediction are different from
    deliberate abstention. Challenge and uncertain truth are visible separately;
    they are not silently treated as stable negatives or independent labels.
    """
    if type(roster) is not list or not 1 <= len(roster) <= MAX_GROUPS:
        return _report("fixture_roster_rejected")
    groups, families = {}, {}
    for row in roster:
        if (type(row) is not dict or set(row) != {"group", "family", "split", "reference_class", "support"}
                or any(type(row[k]) is not str for k in ("group", "family", "split", "reference_class"))
                or row["group"] not in GROUPS or row["family"] not in FAMILIES
                or row["split"] not in ("train", "validation", "test")
                or row["reference_class"] not in CLASSES or type(row["support"]) is not bool):
            return _report("fixture_roster_row_rejected")
        if row["group"] in groups:
            return _report("fixture_duplicate_group")
        if row["family"] in families:
            return _report("fixture_cross_split_family" if families[row["family"]] != row["split"]
                           else "fixture_duplicate_family")
        groups[row["group"]] = row
        families[row["family"]] = row["split"]
    expected_roster = {"synthetic_only": True, "target": "fixture_explicit_two_class",
                       "roster_sha256": _hash(roster)}
    if not _matches(roster_receipt, expected_roster):
        return _report("fixture_roster_receipt_rejected")
    test = {g: r for g, r in groups.items() if r["split"] == "test"}
    if not test:
        return _report("fixture_no_test_groups")
    if type(results) is not list or len(results) != len(test):
        return _report("fixture_result_count_rejected")
    seen = {}
    for row in results:
        if (type(row) is not dict or set(row) != {"group", "decision"}
                or type(row["group"]) is not str or row["group"] not in test
                or row["group"] in seen or type(row["decision"]) is not str):
            return _report("fixture_result_scope_rejected")
        allowed = OUTCOMES if test[row["group"]]["support"] else (UNSUPPORTED,)
        if row["decision"] not in allowed:
            return _report("fixture_result_disposition_rejected")
        seen[row["group"]] = row["decision"]
    expected_result = {"synthetic_only": True, "roster_receipt_sha256": _hash(roster_receipt),
                       "results_sha256": _hash(results)}
    if not _matches(result_receipt, expected_result):
        return _report("fixture_result_receipt_rejected")
    matrix = {cls: dict.fromkeys(OUTCOMES, 0) for cls in CLASSES}
    unsupported = dict.fromkeys(CLASSES, 0)
    for group, row in test.items():
        cls, outcome = row["reference_class"], seen[group]
        if outcome == UNSUPPORTED:
            unsupported[cls] += 1
        else:
            matrix[cls][outcome] += 1
    totals = {o: sum(matrix[c][o] for c in CLASSES) for o in OUTCOMES}
    supported = sum(totals.values())
    if supported + sum(unsupported.values()) != len(test):
        return _report("fixture_denominator_rejected")
    strata = {name: sum(sum(matrix[c].values()) for c in classes)
              for name, classes in (("known", KNOWN), ("challenge", CHALLENGE), ("uncertain", UNCERTAIN))}
    return _report("synthetic_two_class_metric_complete", {
        "roster_groups": len(roster), "non_test_groups": len(roster)-len(test), "test_groups": len(test),
        "supported_test_groups": supported, "unsupported_reference_by_class": unsupported,
        "supported_stratum_groups": strata, "supported_outcome_totals": totals, "supported_matrix": matrix,
        "supported_candidate_coverage": _fraction(sum(totals[c] for c in CANDIDATES), supported),
        "all_test_candidate_coverage": _fraction(sum(totals[c] for c in CANDIDATES), len(test)),
        "reference_support_coverage": _fraction(supported, len(test)),
        "class_metrics": {KNOWN[i]: _class_metrics(matrix, i) for i in range(2)}})
