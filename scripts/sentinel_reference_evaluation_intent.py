"""Private synthetic post-review intent; neither execution authorization nor a lock ledger."""
from dataclasses import dataclass
import json

from scripts.sentinel_reference_blind_batch import (
    SyntheticBatchAssignment, SyntheticBatchSubmission, _bounded, _pinned_exact,
)
from scripts.sentinel_reference_blind_review import _digest
from scripts.sentinel_reference_post_review import BINARY, verify_synthetic_post_review
from scripts.sentinel_reference_selection_manifest import SyntheticCandidate, SyntheticQuota, _token


@dataclass(frozen=True)
class SyntheticEvaluationIntent:
    intent_id: str
    run_id: str
    model_sha256: str
    protocol_sha256: str


def freeze_synthetic_evaluation_intent(intent: SyntheticEvaluationIntent, *,
                                       report: bytes, expected_report_sha256: str,
                                       receipt: bytes, expected_receipt_sha256: str,
                                       plan: bytes, expected_plan_sha256: str,
                                       selection: bytes, selection_sha256: str,
                                       candidates: tuple[SyntheticCandidate, ...],
                                       quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                       seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                       submissions: tuple[SyntheticBatchSubmission, ...],
                                       confirm_synthetic: bool) -> bytes:
    """Bind the final hypothetical reference snapshot and exact test scope.

    All upstream bytes are rebuilt from separately expected inputs. This
    creates a private content commitment only, not trusted timing, an
    immutable ledger, proof of model/protocol bytes or permission to evaluate.
    """
    if confirm_synthetic is not True or type(intent) is not SyntheticEvaluationIntent:
        raise ValueError("synthetic intent confirmation required")
    _token(intent.intent_id)
    _token(intent.run_id)
    _digest(intent.model_sha256)
    _digest(intent.protocol_sha256)
    verify_synthetic_post_review(
        report, expected_report_sha256=expected_report_sha256, receipt=receipt,
        expected_receipt_sha256=expected_receipt_sha256, plan=plan,
        expected_plan_sha256=expected_plan_sha256, selection=selection,
        selection_sha256=selection_sha256, candidates=candidates, quotas=quotas,
        frame_version=frame_version, seed=seed, assignments=assignments,
        submissions=submissions, confirm_synthetic=True)
    reviewed = json.loads(report)
    denom = reviewed["test_binary_candidate_group_count"]
    if reviewed["blockers"] or type(denom) is not int or denom < 2:
        raise ValueError("blocked post-review report cannot form intent")
    # Keep whole group membership and reviewed classes privately, including
    # non-test groups and other-change groups. The scope is derived, never
    # provided by a caller or chosen after seeing any model outputs.
    groups = []
    test_ids = []
    other_test_ids = []
    for group in reviewed["groups"]:
        cls = group["group_class"]
        if group["blockers"] or cls not in (*BINARY, "other_change"):
            raise ValueError("blocked group cannot form intent")
        gid, split = group["group_id"], group["split"]
        members = [m["row_id"] for m in group["members"]]
        groups.append({"group_id": gid, "split": split, "stratum": group["stratum"],
                       "row_ids": members, "reviewed_fixture_class": cls})
        if split == "test":
            (test_ids if cls in BINARY else other_test_ids).append(gid)
    if (len(test_ids) != denom or len(groups) != reviewed["selected_group_count"]
            or sum(len(g["row_ids"]) for g in groups) != reviewed["selected_row_count"]):
        raise ValueError("incomplete intent group accounting")
    return _bounded({
        "schema": "sentinel-reference-synthetic-post-review-intent-v1",
        "synthetic_only": True, "private_reference_artifact": True,
        "intent_id": intent.intent_id, "run_id": intent.run_id,
        "model_sha256": intent.model_sha256, "protocol_sha256": intent.protocol_sha256,
        "selection_sha256": selection_sha256, "plan_sha256": expected_plan_sha256,
        "batch_receipt_sha256": expected_receipt_sha256,
        "post_review_report_sha256": expected_report_sha256,
        "scope_policy": "all-reviewed-binary-test-groups-one-per-frozen-group-v1",
        "reviewed_groups": groups, "binary_test_group_ids": test_ids,
        "other_change_test_group_ids": other_test_ids,
        "binary_test_candidate_group_count": denom,
        "actual_model_bytes_verified": False, "actual_protocol_bytes_verified": False,
        "trusted_time_verified": False, "durable_custody_verified": False,
        "one_use_consumption_verified": False, "statistical_independence_verified": False,
        "real_reference_verified": False, "model_evaluation_authorized": False,
    })


def verify_synthetic_evaluation_intent(frozen_intent: bytes, *, expected_intent_sha256: str,
                                       intent: SyntheticEvaluationIntent,
                                       report: bytes, expected_report_sha256: str,
                                       receipt: bytes, expected_receipt_sha256: str,
                                       plan: bytes, expected_plan_sha256: str,
                                       selection: bytes, selection_sha256: str,
                                       candidates: tuple[SyntheticCandidate, ...],
                                       quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                       seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                       submissions: tuple[SyntheticBatchSubmission, ...],
                                       confirm_synthetic: bool) -> dict:
    rebuilt = freeze_synthetic_evaluation_intent(
        intent, report=report, expected_report_sha256=expected_report_sha256,
        receipt=receipt, expected_receipt_sha256=expected_receipt_sha256,
        plan=plan, expected_plan_sha256=expected_plan_sha256,
        selection=selection, selection_sha256=selection_sha256, candidates=candidates,
        quotas=quotas, frame_version=frame_version, seed=seed, assignments=assignments,
        submissions=submissions, confirm_synthetic=confirm_synthetic)
    _pinned_exact(frozen_intent, expected_intent_sha256, rebuilt)
    return {"synthetic_only": True, "intent_sha256": expected_intent_sha256,
            "exact_rebuild_verified": True, "real_reference_verified": False,
            "model_evaluation_authorized": False, "one_use_consumption_verified": False}
