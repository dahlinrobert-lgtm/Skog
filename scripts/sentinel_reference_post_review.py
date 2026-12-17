"""Private synthetic group accounting after blind review; never a model-evaluation gate."""
import json

from scripts.sentinel_reference_blind_batch import (
    STATUSES, SyntheticBatchAssignment, SyntheticBatchSubmission,
    verify_synthetic_batch_receipt, _bounded, _pinned_exact,
)
from scripts.sentinel_reference_cohort_guard import SPLITS
from scripts.sentinel_reference_selection_manifest import SyntheticCandidate, SyntheticQuota
from scripts.sentinel_reference_eligibility import CLASSES

BINARY = ("positive_harvest", "negative_stable")


def audit_synthetic_post_review(receipt: bytes, *, expected_receipt_sha256: str,
                                plan: bytes, expected_plan_sha256: str,
                                selection: bytes, selection_sha256: str,
                                candidates: tuple[SyntheticCandidate, ...],
                                quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                submissions: tuple[SyntheticBatchSubmission, ...],
                                confirm_synthetic: bool) -> bytes:
    """Preserve the exact pre-review selected components and reconcile whole groups.

    The private batch verifier rebuilds selection, plan and votes from supplied
    trusted inputs, not merely from receipt digests. Newly noticed equal packet
    descriptors across frozen groups block accounting; never regroup or reselect
    after review. Equality of supplied hashes is only fixture evidence, not GIS
    adjacency, actual byte custody or statistical independence.
    """
    verify_synthetic_batch_receipt(
        receipt, expected_receipt_sha256=expected_receipt_sha256,
        plan=plan, expected_plan_sha256=expected_plan_sha256,
        selection=selection, selection_sha256=selection_sha256,
        candidates=candidates, quotas=quotas, frame_version=frame_version, seed=seed,
        assignments=assignments, submissions=submissions, confirm_synthetic=confirm_synthetic)
    manifest = json.loads(selection)
    batch = json.loads(receipt)
    groups = sorted((g for g in manifest["group_ledger"] if g["included"]),
                    key=lambda g: g["group_id"])
    by_row = {r["row_id"]: r for r in batch["rows"]}
    group_for = {}
    split_for = {}
    for g in groups:
        gid = g["group_id"]
        if gid in split_for or g["split"] not in SPLITS:
            raise ValueError("invalid frozen group")
        split_for[gid] = g["split"]
        for rid in g["rows"]:
            if rid in group_for:
                raise ValueError("row appears in multiple frozen groups")
            group_for[rid] = gid
    if (set(group_for) != set(manifest["selected_row_ids"]) or set(by_row) != set(group_for)
            or len(batch["rows"]) != len(group_for)):
        raise ValueError("post-review row accounting mismatch")
    if manifest["frame_audit"]["cross_split_group_count"] or manifest["frame_audit"]["temporal_violations"]:
        raise ValueError("frozen frame violated split isolation")

    # Evidence digests share one namespace across before/after roles. Area
    # digests are a distinct namespace. Include pending and abstaining packets
    # in the check: their missing decisions cannot hide a dependency.
    occurrences = {}
    for a in assignments:
        p = a.packet
        if p is None:
            continue
        for key in (("area", p.area_sha256), ("evidence", p.before_evidence_sha256),
                    ("evidence", p.after_evidence_sha256)):
            occurrences.setdefault(key, set()).add(a.row_id)
    conflicts = []
    conflicted = set()
    for (kind, digest), rows in sorted(occurrences.items()):
        linked = sorted({group_for[rid] for rid in rows})
        if len(linked) > 1:
            splits = sorted({split_for[gid] for gid in linked})
            conflicts.append({"kind": kind, "sha256": digest, "row_ids": sorted(rows),
                              "group_ids": linked, "splits": splits,
                              "cross_split": len(splits) > 1})
            conflicted.update(linked)

    def partition():
        return {"rows": 0, "groups": 0, "row_status_counts": dict.fromkeys(STATUSES, 0),
                "candidate_group_classes": dict.fromkeys(sorted(CLASSES - {"indeterminate"}), 0),
                "blocked_groups": 0}
    partitions = {split: partition() for split in SPLITS}
    reports = []
    for g in groups:
        gid, split = g["group_id"], g["split"]
        counts = dict.fromkeys(STATUSES, 0)
        classes = set()
        members = []
        p = partitions[split]
        p["groups"] += 1
        for rid in g["rows"]:
            r = by_row[rid]
            status, cls = r["status"], r["fixture_class"]
            counts[status] += 1
            p["rows"] += 1
            p["row_status_counts"][status] += 1
            if status == "eligible_fixture":
                if cls not in CLASSES - {"indeterminate"}:
                    raise ValueError("eligible receipt has invalid class")
                classes.add(cls)
            else:
                if cls != "indeterminate":
                    raise ValueError("unresolved receipt has determinate class")
            # Full private receipt remains pinned separately; preserve status
            # and membership here without including model output or original label.
            members.append({"row_id": rid, "status": status, "fixture_class": cls})
        reasons = []
        if counts["eligible_fixture"] != len(members):
            reasons.append("unresolved_member")
        if len(classes) > 1:
            reasons.append("mixed_review_classes")
        if gid in conflicted:
            reasons.append("packet_digest_crosses_frozen_groups")
        if reasons:
            group_class = "indeterminate"
            p["blocked_groups"] += 1
        else:
            if len(classes) != 1:
                raise ValueError("empty homogeneous group")
            group_class = next(iter(classes))
            p["candidate_group_classes"][group_class] += 1
        reports.append({"group_id": gid, "split": split, "stratum": g["stratum"],
                        "members": members, "row_status_counts": counts,
                        "eligible_member_classes": sorted(classes),
                        "group_class": group_class, "blockers": reasons})

    blockers = []
    if any("unresolved_member" in g["blockers"] for g in reports):
        blockers.append("unresolved_selected_group")
    if any("mixed_review_classes" in g["blockers"] for g in reports):
        blockers.append("mixed_selected_group")
    if conflicts:
        blockers.append("packet_digest_crosses_frozen_groups")
    if any(c["cross_split"] for c in conflicts):
        blockers.append("packet_digest_crosses_splits")
    if not all(partitions[s]["groups"] for s in ("development", "test")):
        blockers.append("missing_development_or_test")
    test_classes = partitions["test"]["candidate_group_classes"]
    if not all(test_classes[c] for c in BINARY):
        blockers.append("missing_positive_or_negative_test_group")
    # Conservative fixture policy: any unresolved or conflicting selected
    # group in any split suppresses even the candidate binary denominator.
    # This is not a statistical missingness correction or an evaluation.
    denominator = None if blockers else sum(test_classes[c] for c in BINARY)
    return _bounded({
        "schema": "sentinel-reference-synthetic-post-review-v1", "synthetic_only": True,
        "selection_sha256": selection_sha256, "plan_sha256": expected_plan_sha256,
        "batch_receipt_sha256": expected_receipt_sha256,
        "selected_row_count": len(group_for), "selected_group_count": len(groups),
        "excluded_frame_row_count": len(manifest["excluded_row_ids"]),
        "groups": reports, "partitions": partitions, "packet_dependency_conflicts": conflicts,
        "blockers": blockers, "test_binary_candidate_group_count": denominator,
        "statistical_independence_verified": False, "actual_geometry_verified": False,
        "actual_evidence_verified": False, "real_reference_verified": False,
        "model_evaluation_authorized": False,
    })


def verify_synthetic_post_review(report: bytes, *, expected_report_sha256: str,
                                 receipt: bytes, expected_receipt_sha256: str,
                                 plan: bytes, expected_plan_sha256: str,
                                 selection: bytes, selection_sha256: str,
                                 candidates: tuple[SyntheticCandidate, ...],
                                 quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                 seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                 submissions: tuple[SyntheticBatchSubmission, ...],
                                 confirm_synthetic: bool) -> dict:
    rebuilt = audit_synthetic_post_review(
        receipt, expected_receipt_sha256=expected_receipt_sha256,
        plan=plan, expected_plan_sha256=expected_plan_sha256, selection=selection,
        selection_sha256=selection_sha256, candidates=candidates, quotas=quotas,
        frame_version=frame_version, seed=seed, assignments=assignments,
        submissions=submissions, confirm_synthetic=confirm_synthetic)
    _pinned_exact(report, expected_report_sha256, rebuilt)
    return {"synthetic_only": True, "report_sha256": expected_report_sha256,
            "exact_rebuild_verified": True, "statistical_independence_verified": False,
            "real_reference_verified": False, "model_evaluation_authorized": False}
