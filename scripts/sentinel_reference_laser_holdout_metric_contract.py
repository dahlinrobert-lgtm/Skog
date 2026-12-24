"""Bind the synthetic holdout custody to the existing two-class metric.

Never accept a separately supplied metric roster. The projection preserves
every group, family, support flag and reference class from validated custody.
Receipts bind content only, not authentic chronology or model execution.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_holdout_metric_contract"}')
    raise SystemExit(2)

from . import sentinel_reference_laser_calibration_holdout_contract as held
from . import sentinel_reference_laser_two_class_metric_contract as metric


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_holdout_metric_consistent": census is not None,
            "synthetic_holdout_metric_census": census,
            "actual_reference_verified": False, "actual_policy_frozen_verified": False,
            "actual_independence_verified": False, "actual_model_execution_verified": False,
            "actual_accuracy_verified": False, "model_evaluation_authorized": False,
            "customer_release_authorized": False, "network_requests": 0}


def rehearse_holdout_metrics(roster, roster_receipt, labels, label_receipt, policy,
                             calibration_receipt, holdout_receipt, results, result_receipt):
    """Derive the metric denominator from the validated split, without I/O."""
    custody = held.rehearse_calibration_holdout(
        roster, roster_receipt, labels, label_receipt, policy,
        calibration_receipt, holdout_receipt)
    if custody["synthetic_holdout_consistent"] is not True:
        return _report("fixture_holdout_custody_rejected")
    by_group = {label["group"]: label for label in labels}
    projected = [{"group": r["group"], "family": r["family"],
                  "split": "test" if r["split"] == "holdout" else "validation",
                  "reference_class": by_group[r["group"]]["reference_class"],
                  "support": by_group[r["group"]]["support"]} for r in roster]
    metric_roster_pin = {"synthetic_only": True, "target": "fixture_explicit_two_class",
                         "roster_sha256": metric._hash(projected)}
    # Reject malformed results before hashing caller-provided content.
    if (type(results) is not list or len(results) != custody["synthetic_holdout_census"]["split_groups"]["holdout"]
            or any(type(r) is not dict or set(r) != {"group", "decision"}
                   or type(r["group"]) is not str or r["group"] not in metric.GROUPS
                   or type(r["decision"]) is not str
                   or r["decision"] not in metric.OUTCOMES + (metric.UNSUPPORTED,)
                   for r in results)):
        return _report("fixture_holdout_results_rejected")
    metric_result_pin = {"synthetic_only": True,
                         "roster_receipt_sha256": metric._hash(metric_roster_pin),
                         "results_sha256": metric._hash(results)}
    expected = {"synthetic_only": True, "holdout_receipt_sha256": metric._hash(holdout_receipt),
                "metric_result_receipt_sha256": metric._hash(metric_result_pin)}
    if not metric._matches(result_receipt, expected):
        return _report("fixture_holdout_metric_receipt_rejected")
    report = metric.rehearse_two_class_metrics(projected, metric_roster_pin, results, metric_result_pin)
    if report["synthetic_metric_consistent"] is not True:
        return _report("fixture_holdout_metric_rejected")
    c, m = custody["synthetic_holdout_census"], report["synthetic_metric_census"]
    if (m["test_groups"] != c["split_groups"]["holdout"]
            or m["non_test_groups"] != c["split_groups"]["calibration"]
            or sum(m["unsupported_reference_by_class"].values()) != c["unsupported_reference_groups"]["holdout"]
            or any(sum(m["supported_matrix"][k].values()) != v
                   for k, v in c["supported_reference_counts"]["holdout"].items())):
        return _report("fixture_holdout_denominator_mismatch")
    return _report("synthetic_holdout_metric_complete", {
        "holdout_receipt_sha256": expected["holdout_receipt_sha256"],
        "metric_result_receipt_sha256": expected["metric_result_receipt_sha256"],
        "holdout_metrics": m})
