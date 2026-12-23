"""Inert calibration/holdout custody rehearsal; no fitted policy or release.

Invented local coordinates, dates and lineage tokens are not actual parcel
geometry, source independence, chronology, sample size or forestry criteria.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_calibration_holdout_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_scan_date_contract as scan
from . import sentinel_reference_laser_two_class_metric_contract as metric

GROUPS = metric.GROUPS
FAMILIES = metric.FAMILIES
LINEAGES = tuple("fixture_l%02d" % i for i in range(64))
LABELS = tuple("fixture_label%02d" % i for i in range(32))
SPLITS = ("calibration", "holdout")
_REQUIRED_HOLDOUT = ("fixture_storm_damage", "fixture_selective_harvest", "fixture_mixed_change")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _matches(receipt, expected):
    return (type(receipt) is dict and set(receipt) == set(expected)
            and all(type(receipt[k]) is type(v) and receipt[k] == v for k, v in expected.items()))


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_holdout_consistent": census is not None,
            "synthetic_holdout_census": census, "actual_reference_verified": False,
            "actual_independence_verified": False, "actual_spatial_split_verified": False,
            "actual_temporal_split_verified": False, "actual_policy_frozen_verified": False,
            "actual_calibration_verified": False, "actual_accuracy_verified": False,
            "model_evaluation_authorized": False, "customer_release_authorized": False, "network_requests": 0}


def _separate(a, b):
    # Strict separation including touching edges; invented grid units, not
    # a real forest spatial buffer or a CRS assertion.
    return a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]


def rehearse_calibration_holdout(roster, roster_receipt, labels, label_receipt, policy,
                                calibration_receipt, holdout_receipt):
    """Bind all groups, separate label artifacts, and an unfitted policy.

    Exact receipts prove content only. They neither prove prior freezing nor
    that a reported reference was independently acquired or accurately labelled.
    """
    if type(roster) is not list or not 1 <= len(roster) <= 32:
        return _report("fixture_roster_rejected")
    groups, families, inputs = {}, {}, {}
    for row in roster:
        if (type(row) is not dict or set(row) != {"group", "family", "split", "bounds",
                                                  "before_day", "after_day", "input_lineages"}
                or any(type(row[k]) is not str for k in ("group", "family", "split"))
                or row["group"] not in GROUPS or row["family"] not in FAMILIES or row["split"] not in SPLITS
                or type(row["bounds"]) is not list or len(row["bounds"]) != 4
                or any(type(v) is not int or not 0 <= v <= 4096 for v in row["bounds"])
                or not (row["bounds"][0] < row["bounds"][2] and row["bounds"][1] < row["bounds"][3])
                or not scan._day(row["before_day"]) or not scan._day(row["after_day"])
                or row["before_day"] >= row["after_day"]
                or type(row["input_lineages"]) is not list or not 1 <= len(row["input_lineages"]) <= 3
                or any(type(x) is not str or x not in LINEAGES for x in row["input_lineages"])
                or row["input_lineages"] != sorted(set(row["input_lineages"]))):
            return _report("fixture_roster_row_rejected")
        if row["group"] in groups:
            return _report("fixture_duplicate_group")
        if row["family"] in families:
            return _report("fixture_cross_split_family" if families[row["family"]] != row["split"]
                           else "fixture_duplicate_family")
        for lineage in row["input_lineages"]:
            if lineage in inputs and inputs[lineage] != row["split"]:
                return _report("fixture_cross_split_input_lineage")
            inputs[lineage] = row["split"]
        families[row["family"]] = row["split"]
        groups[row["group"]] = row
    if not _matches(roster_receipt, {"synthetic_only": True, "roster_sha256": _hash(roster)}):
        return _report("fixture_roster_receipt_rejected")
    cohorts = {s: [r for r in roster if r["split"] == s] for s in SPLITS}
    if not all(cohorts.values()):
        return _report("fixture_missing_split")
    for a in cohorts["calibration"]:
        for b in cohorts["holdout"]:
            if not _separate(a["bounds"], b["bounds"]):
                return _report("fixture_spatial_split_overlap")
            if a["after_day"] >= b["before_day"]:
                return _report("fixture_temporal_split_overlap")
    for cohort in cohorts.values():
        for i, a in enumerate(cohort):
            for b in cohort[i+1:]:
                if not _separate(a["bounds"], b["bounds"]):
                    return _report("fixture_within_split_area_overlap")
    if type(labels) is not list or len(labels) != len(roster):
        return _report("fixture_label_count_rejected")
    by_group, artifacts, reference_lineages = {}, set(), {}
    for label in labels:
        if (type(label) is not dict or set(label) != {"group", "reference_class", "support", "source_kind",
                                                       "label_id", "reference_lineage", "observation_day"}
                or type(label["group"]) is not str or label["group"] not in groups or label["group"] in by_group
                or type(label["reference_class"]) is not str or label["reference_class"] not in metric.CLASSES
                or type(label["support"]) is not bool or type(label["source_kind"]) is not str):
            return _report("fixture_label_scope_rejected")
        group = groups[label["group"]]
        if label["support"]:
            if (label["source_kind"] not in ("fixture_field_reference", "fixture_separate_orthophoto_reference")
                    or type(label["label_id"]) is not str or label["label_id"] not in LABELS
                    or type(label["reference_lineage"]) is not str or label["reference_lineage"] not in LINEAGES
                    or not scan._day(label["observation_day"])
                    or not group["before_day"] < label["observation_day"] <= group["after_day"]):
                return _report("fixture_reference_context_rejected")
            if label["label_id"] in artifacts:
                return _report("fixture_duplicate_label_artifact")
            lineage = label["reference_lineage"]
            if lineage in inputs:
                return _report("fixture_reference_input_lineage_overlap")
            if lineage in reference_lineages and reference_lineages[lineage] != group["split"]:
                return _report("fixture_cross_split_reference_lineage")
            artifacts.add(label["label_id"])
            reference_lineages[lineage] = group["split"]
        elif (label["reference_class"] != "fixture_indeterminate" or label["source_kind"] != "fixture_missing"
              or any(label[k] is not None for k in ("label_id", "reference_lineage", "observation_day"))):
            return _report("fixture_unsupported_label_rejected")
        by_group[label["group"]] = label
    if not _matches(label_receipt, {"synthetic_only": True, "roster_receipt_sha256": _hash(roster_receipt),
                                    "labels_sha256": _hash(labels)}):
        return _report("fixture_label_receipt_rejected")
    # Identity of the unfitted artificial policy. No actual thresholds or
    # fitted parameters may be substituted into this exercise.
    expected_policy = {"synthetic_only": True, "policy_id": "fixture_unfitted_two_class",
                       "candidate_contract_sha256": "042251e88d7728eb27505e3ed57a3072ad6339d474bc6bba86f2e6b6d574655e",
                       "metric_contract_sha256": "36c26ec27735a9d5e1a86e2ae3a89925f9c5d161860654fbdd39bbac3c493734"}
    if not _matches(policy, expected_policy):
        return _report("fixture_policy_rejected")
    projections = {s: [by_group[r["group"]] for r in cohorts[s]] for s in SPLITS}
    expected_cal = {"synthetic_only": True, "policy_sha256": _hash(policy),
                    "calibration_roster_sha256": _hash(cohorts["calibration"]),
                    "calibration_labels_sha256": _hash(projections["calibration"])}
    if not _matches(calibration_receipt, expected_cal):
        return _report("fixture_calibration_receipt_rejected")
    expected_holdout = {"synthetic_only": True, "calibration_receipt_sha256": _hash(calibration_receipt),
                        "roster_receipt_sha256": _hash(roster_receipt), "label_receipt_sha256": _hash(label_receipt),
                        "holdout_roster_sha256": _hash(cohorts["holdout"]),
                        "holdout_labels_sha256": _hash(projections["holdout"])}
    if not _matches(holdout_receipt, expected_holdout):
        return _report("fixture_holdout_receipt_rejected")
    counts = {s: dict.fromkeys(metric.CLASSES, 0) for s in SPLITS}
    missing = dict.fromkeys(SPLITS, 0)
    for s, rows in projections.items():
        for label in rows:
            if label["support"]:
                counts[s][label["reference_class"]] += 1
            else:
                missing[s] += 1
        # Constructed coverage exercise only; not a statistically sufficient
        # number of reference groups or a production acceptance criterion.
        required = metric.KNOWN + (_REQUIRED_HOLDOUT if s == "holdout" else ())
        if any(counts[s][cls] == 0 for cls in required):
            return _report("fixture_reference_strata_missing")
    return _report("synthetic_holdout_custody_complete", {
        "roster_groups": len(roster), "split_groups": {s: len(cohorts[s]) for s in SPLITS},
        "supported_reference_counts": counts, "unsupported_reference_groups": missing,
        "distinct_label_artifacts": len(artifacts), "distinct_input_lineages": len(inputs),
        "distinct_reference_lineages": len(reference_lineages)})
