"""Replay artificial holdout candidate inputs, then separately join reference labels.

The input seal excludes labels; it binds invented group scope and policy
identity, not authenticity, independent acquisition or proof of prior freezing.
No caller-supplied classification outcome is accepted.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_holdout_candidate_contract"}')
    raise SystemExit(2)

from . import sentinel_reference_laser_calibration_holdout_contract as held
from . import sentinel_reference_laser_holdout_metric_contract as bridge
from . import sentinel_reference_laser_two_class_candidate_contract as candidate
from . import sentinel_reference_laser_two_class_metric_contract as metric

_OBSERVATION = {"before", "after", "feature_receipt", "context", "receipt"}
_PIN = {"synthetic_only", "feature_receipt_sha256", "context_sha256"}


def _hex(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_holdout_candidate_consistent": census is not None,
            "synthetic_holdout_candidate_census": census,
            "actual_input_lineage_verified": False, "actual_reference_verified": False,
            "actual_policy_frozen_verified": False, "actual_independence_verified": False,
            "actual_model_execution_verified": False, "actual_accuracy_verified": False,
            "model_evaluation_authorized": False, "customer_release_authorized": False,
            "network_requests": 0}


def rehearse_holdout_candidates(roster, roster_receipt, labels, label_receipt, policy,
                                calibration_receipt, holdout_receipt, items, input_receipt):
    custody = held.rehearse_calibration_holdout(
        roster, roster_receipt, labels, label_receipt, policy, calibration_receipt, holdout_receipt)
    if custody["synthetic_holdout_consistent"] is not True:
        return _report("fixture_holdout_custody_rejected")
    groups = {r["group"]: r for r in roster if r["split"] == "holdout"}
    if type(items) is not list or len(items) != len(groups):
        return _report("fixture_candidate_item_count_rejected")
    members = {}
    manifest = []
    for item in items:
        if (type(item) is not dict or set(item) != {"group", "input_lineages", "observation"}
                or type(item["group"]) is not str or item["group"] not in groups
                or item["group"] in members):
            return _report("fixture_candidate_item_scope_rejected")
        group = item["group"]
        row = groups[group]
        if (type(item["input_lineages"]) is not list
                or len(item["input_lineages"]) != len(row["input_lineages"])
                or any(type(v) is not str for v in item["input_lineages"])
                or item["input_lineages"] != row["input_lineages"]):
            return _report("fixture_candidate_lineage_rejected")
        observation = item["observation"]
        pin = None
        if observation is not None:
            if type(observation) is not dict or set(observation) != _OBSERVATION:
                return _report("fixture_candidate_observation_rejected")
            pin = observation["receipt"]
            if (type(pin) is not dict or set(pin) != _PIN or pin["synthetic_only"] is not True
                    or any(not _hex(pin[k]) for k in _PIN - {"synthetic_only"})):
                return _report("fixture_candidate_observation_rejected")
        members[group] = observation
        manifest.append({"group": group, "group_scope_sha256": metric._hash(row),
                         "candidate_receipt_sha256": metric._hash(pin) if pin is not None else None})
    expected = {"synthetic_only": True, "policy_sha256": metric._hash(policy),
                "holdout_roster_sha256": holdout_receipt["holdout_roster_sha256"],
                "input_manifest_sha256": metric._hash(sorted(manifest, key=lambda x: x["group"]))}
    if not metric._matches(input_receipt, expected):
        return _report("fixture_candidate_input_receipt_rejected")
    predictions = []
    for group, row in groups.items():
        observation = members[group]
        if observation is None:
            predictions.append({"group": group, "decision": metric.MISSING})
            continue
        checked = candidate.rehearse_two_class_candidate(**observation)
        # A broken receipt, missing QA, invalid dates or child failure is not
        # an abstention. Only coherent replay/explicit ambiguity is countable.
        if (type(checked) is not dict or set(checked) != set(candidate._FLAGS) | {
                "decision", "reason", "synthetic_candidate", "network_requests"}
                or checked["decision"] != "HOLD" or type(checked["network_requests"]) is not int
                or checked["network_requests"] != 0 or any(checked[k] is not False for k in candidate._FLAGS)):
            return _report("fixture_candidate_replay_rejected")
        prediction = checked["synthetic_candidate"]
        reason = checked["reason"]
        if not ((reason == "fixture_single_candidate_only" and prediction in metric.CANDIDATES)
                or (reason in ("fixture_context_unresolved", "fixture_no_coherent_candidate",
                               "fixture_dual_candidate_conflict") and prediction == metric.ABSTAIN)):
            return _report("fixture_candidate_replay_rejected")
        context = observation["context"]
        if (context["bounds"] != row["bounds"] or context["before_day"] != row["before_day"]
                or context["after_day"] != row["after_day"]):
            return _report("fixture_candidate_group_binding_rejected")
        predictions.append({"group": group, "decision": prediction})
    # Only now join the reference labels. An unsupported reference does not
    # erase a replayed prediction from the separate prediction provenance.
    refs = {r["group"]: r for r in labels}
    results = [{"group": r["group"], "decision": r["decision"] if refs[r["group"]]["support"]
                else metric.UNSUPPORTED} for r in predictions]
    projected = [{"group": r["group"], "family": r["family"],
                  "split": "test" if r["split"] == "holdout" else "validation",
                  "reference_class": refs[r["group"]]["reference_class"],
                  "support": refs[r["group"]]["support"]} for r in roster]
    mp = {"synthetic_only": True, "target": "fixture_explicit_two_class",
          "roster_sha256": metric._hash(projected)}
    rp = {"synthetic_only": True, "roster_receipt_sha256": metric._hash(mp),
          "results_sha256": metric._hash(results)}
    receipt = {"synthetic_only": True, "holdout_receipt_sha256": metric._hash(holdout_receipt),
               "metric_result_receipt_sha256": metric._hash(rp)}
    report = bridge.rehearse_holdout_metrics(roster, roster_receipt, labels, label_receipt, policy,
                                            calibration_receipt, holdout_receipt, results, receipt)
    if report["synthetic_holdout_metric_consistent"] is not True:
        return _report("fixture_candidate_metric_rejected")
    return _report("synthetic_holdout_candidate_complete", {
        "input_receipt_sha256": metric._hash(input_receipt),
        "prediction_rows_sha256": metric._hash(predictions),
        "prediction_counts": {outcome: sum(r["decision"] == outcome for r in predictions)
                              for outcome in metric.OUTCOMES},
        "metric_census": report["synthetic_holdout_metric_census"]})
