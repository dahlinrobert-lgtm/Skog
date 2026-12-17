"""Synthetic reference cohort bookkeeping, not a statistical validation or splitter."""
from dataclasses import dataclass
import re

from scripts.sentinel_reference_eligibility import CLASSES, SyntheticReference, review_synthetic

SPLITS = ("development", "calibration", "test")
MAX_ROWS = 1000
MAX_KEYS = 16
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")


@dataclass(frozen=True)
class SyntheticCohortRow:
    row_id: str
    split: str
    unit_id: str  # canonical event or stable control site (fixture assertion)
    evidence_id: str
    spatial_blocks: tuple[str, ...]
    acquisition_ids: tuple[str, ...]
    reference: SyntheticReference


def _token(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid bounded synthetic identifier")
    return value


def _tokens(values, minimum):
    if type(values) is not tuple or not minimum <= len(values) <= MAX_KEYS:
        raise ValueError("invalid synthetic key collection")
    checked = tuple(_token(value) for value in values)
    if len(set(checked)) != len(checked):
        raise ValueError("duplicate key within row")
    return checked


def audit_synthetic_cohort(rows: tuple[SyntheticCohortRow, ...], *, confirm_synthetic: bool) -> dict:
    """Group shared canonical units, evidence, blocks or acquisitions transitively.

    IDs, blocks and dates are hypothetical inputs; no geometry, adjacency,
    physical evidence or real independence is verified. Reject duplicate row
    IDs rather than silently dropping them. Count each non-leaking homogeneous
    fully eligible component at most once, not as a proven independent sample.
    """
    if confirm_synthetic is not True:
        raise ValueError("synthetic fixture confirmation required")
    if type(rows) is not tuple or not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError("invalid bounded cohort")
    by_id = {}
    reviews = {}
    parents = {}
    owners = {}

    def root(key):
        while parents[key] != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    def link(a, b):
        a, b = root(a), root(b)
        if a != b:
            parents[max(a, b)] = min(a, b)

    for row in rows:
        if type(row) is not SyntheticCohortRow:
            raise ValueError("invalid cohort row")
        rid = _token(row.row_id)
        if rid in by_id:
            raise ValueError("duplicate row identity")
        if type(row.split) is not str or row.split not in SPLITS:
            raise ValueError("invalid split")
        keys = (
            [("unit", _token(row.unit_id)), ("evidence", _token(row.evidence_id))]
            + [("block", key) for key in _tokens(row.spatial_blocks, 1)]
            + [("acquisition", key) for key in _tokens(row.acquisition_ids, 2)]
        )
        reviews[rid] = review_synthetic(row.reference, confirm_synthetic=True)
        by_id[rid] = row
        parents[rid] = rid
        for key in keys:
            link(rid, owners.setdefault(key, rid))

    components = {}
    for rid in sorted(by_id):
        components.setdefault(root(rid), []).append(rid)

    def partition():
        return {
            "rows": 0,
            "row_classes": dict.fromkeys(sorted(CLASSES), 0),
            "candidate_group_classes": dict.fromkeys(sorted(CLASSES - {"indeterminate"}), 0),
            "abstaining_groups": 0,
            "leaking_group_rows": 0,
        }

    partitions = {split: partition() for split in SPLITS}
    spans = {}
    for rid, row in by_id.items():
        p = partitions[row.split]
        p["rows"] += 1
        p["row_classes"][reviews[rid]["fixture_class"]] += 1
        # Include the evaluation window as well as both evidence acquisitions.
        lower = min(row.reference.before, row.reference.window_start)
        upper = max(row.reference.after, row.reference.window_end)
        if row.split in spans:
            lower = min(lower, spans[row.split][0])
            upper = max(upper, spans[row.split][1])
        spans[row.split] = (lower, upper)

    group_reports = []
    for group, members in sorted(components.items()):
        splits = sorted({by_id[rid].split for rid in members})
        classes = sorted({reviews[rid]["fixture_class"] for rid in members})
        if len(splits) != 1:
            status = "cross_split_leakage"
            for rid in members:
                partitions[by_id[rid].split]["leaking_group_rows"] += 1
        elif len(classes) != 1 or "indeterminate" in classes:
            status = "abstain"
            partitions[splits[0]]["abstaining_groups"] += 1
        else:
            status = "candidate"
            partitions[splits[0]]["candidate_group_classes"][classes[0]] += 1
        group_reports.append({"group_id": group, "rows": members, "splits": splits,
                              "classes": classes, "status": status})

    # Strict synthetic forward-time holdout. Even distinct groups cannot use
    # overlapping or reversed split-wide evidence/evaluation intervals.
    temporal_violations = [
        [left, right]
        for i, left in enumerate(SPLITS)
        for right in SPLITS[i + 1:]
        if left in spans and right in spans and spans[left][1] >= spans[right][0]
    ]
    leakage = sum(g["status"] == "cross_split_leakage" for g in group_reports)
    holdout_present = all(partitions[s]["rows"] > 0 for s in ("development", "test"))
    test_classes = partitions["test"]["candidate_group_classes"]
    binary_classes_present = all(test_classes[c] > 0 for c in ("positive_harvest", "negative_stable"))
    blockers = []
    if leakage:
        blockers.append("cross_split_group_leakage")
    if temporal_violations:
        blockers.append("non_disjoint_forward_time_splits")
    if not holdout_present:
        blockers.append("missing_development_or_test")
    if not binary_classes_present:
        blockers.append("missing_positive_or_negative_test_group")
    # No performance metrics, nor a statistical effective sample size. Suppress
    # even the binary candidate denominator on any cohort-level blocker.
    denominator = None if blockers else sum(test_classes[c] for c in ("positive_harvest", "negative_stable"))
    return {
        "synthetic_only": True, "row_count": len(rows),
        "dependency_group_count": len(components),
        "cross_split_group_count": leakage,
        "temporal_violations": temporal_violations,
        "partitions": partitions, "groups": group_reports,
        "row_reviews": {rid: reviews[rid] for rid in sorted(reviews)},
        "blockers": blockers, "test_binary_candidate_group_count": denominator,
        "statistical_independence_verified": False,
        "real_reference_verified": False, "model_evaluation_authorized": False,
    }
