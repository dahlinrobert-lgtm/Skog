"""Private synthetic review mapping/receipt; not a reviewer portal or evaluation."""
from dataclasses import dataclass
import hmac
import json

from scripts.sentinel_reference_blind_review import (
    SyntheticReviewPacket, SyntheticReviewVote, SyntheticCustodianGates,
    build_synthetic_review_packet, reconcile_synthetic_reviews, _canonical, _sha, _digest,
)
from scripts.sentinel_reference_selection_manifest import (
    MAX_BYTES, MAX_ROWS, SyntheticCandidate, SyntheticQuota, verify_synthetic_selection,
)

UNAVAILABLE = frozenset({"missing_evidence", "unresolved_dates", "unresolved_coverage",
                         "rights_hold", "source_hold"})
STATUSES = ("unavailable", "pending_second_review", "disagreement", "abstain", "eligible_fixture")


@dataclass(frozen=True)
class SyntheticBatchAssignment:
    row_id: str
    packet: SyntheticReviewPacket | None
    reviewers: tuple[str, ...] = ()
    gates: SyntheticCustodianGates | None = None
    unavailable_reason: str | None = None


@dataclass(frozen=True)
class SyntheticBatchSubmission:
    packet_id: str
    votes: tuple[SyntheticReviewVote, ...]


def _pinned_exact(data, pin, rebuilt):
    if (type(data) is not bytes or not 1 <= len(data) <= MAX_BYTES
            or not hmac.compare_digest(_sha(data), _digest(pin))
            or not hmac.compare_digest(data, rebuilt)):
        raise ValueError("private batch pin or exact rebuild mismatch")


def _bounded(body):
    encoded = _canonical(body)
    if len(encoded) > MAX_BYTES:
        raise ValueError("private batch exceeds byte bound")
    return encoded


def freeze_synthetic_review_batch(selection: bytes, *, selection_sha256: str,
                                  candidates: tuple[SyntheticCandidate, ...],
                                  quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                  seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                  confirm_synthetic: bool) -> bytes:
    """Bind every selected row to one packet or explicit unavailable reason.

    Private artifact, never sent to reviewers. Source/time correspondence is
    checked against the frozen hypothetical frame; opaque ID and area/evidence
    association remain separately trusted fixture assertions.
    """
    verify_synthetic_selection(selection, expected_sha256=selection_sha256,
                               candidates=candidates, quotas=quotas, frame_version=frame_version,
                               seed=seed, confirm_synthetic=confirm_synthetic)
    selected = set(json.loads(selection)["selected_row_ids"])
    by_id = {c.row.row_id: c.row.reference for c in candidates}
    if type(assignments) is not tuple or len(assignments) != len(selected):
        raise ValueError("exactly one assignment per selected row required")
    mapped = {}
    seen_packets = set()
    for a in assignments:
        if (type(a) is not SyntheticBatchAssignment or type(a.row_id) is not str
                or a.row_id not in selected or a.row_id in mapped):
            raise ValueError("unknown, excluded or duplicate row")
        if a.packet is None:
            if (type(a.unavailable_reason) is not str or a.unavailable_reason not in UNAVAILABLE
                    or type(a.reviewers) is not tuple or a.reviewers or a.gates is not None):
                raise ValueError("invalid unavailable assignment")
            mapped[a.row_id] = {"row_id": a.row_id, "status": "unavailable",
                                "reason": a.unavailable_reason}
            continue
        if a.unavailable_reason is not None:
            raise ValueError("mapped packet cannot be unavailable")
        raw = build_synthetic_review_packet(a.packet, confirm_synthetic=True)
        if a.packet.packet_id in seen_packets:
            raise ValueError("duplicate opaque packet identity")
        seen_packets.add(a.packet.packet_id)
        ref = by_id[a.row_id]
        for field in ("source", "before", "after", "window_start", "window_end"):
            if getattr(a.packet, field) != getattr(ref, field):
                raise ValueError("packet does not correspond to frozen row source/time")
        pin = _sha(raw)
        # Reuse the exact single-packet validator for roster and gates,
        # without votes or deriving a candidate label at preparation.
        pending = reconcile_synthetic_reviews(a.packet, raw, expected_packet_sha256=pin,
                                              expected_reviewers=a.reviewers, gates=a.gates,
                                              votes=(), confirm_synthetic=True)
        mapped[a.row_id] = {"row_id": a.row_id, "status": "mapped",
                            "packet": json.loads(raw), "packet_sha256": pin,
                            "reviewers": pending["assigned_reviewers"],
                            "custodian_gates_sha256": pending["custodian_gates_sha256"]}
    if mapped.keys() != selected:
        raise ValueError("selected-row accounting mismatch")
    return _bounded({
        "schema": "sentinel-reference-synthetic-private-batch-plan-v1",
        "synthetic_only": True, "selection_sha256": selection_sha256,
        "rows": [mapped[rid] for rid in sorted(mapped)],
        "real_reference_verified": False, "model_evaluation_authorized": False,
    })


def reconcile_synthetic_review_batch(plan: bytes, *, expected_plan_sha256: str,
                                     selection: bytes, selection_sha256: str,
                                     candidates: tuple[SyntheticCandidate, ...],
                                     quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                     seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                     submissions: tuple[SyntheticBatchSubmission, ...],
                                     confirm_synthetic: bool) -> bytes:
    """Rebuild plan and every review, retaining all selected rows.

    Missing submissions receive an explicit pending receipt. An unexpected or
    duplicate submission fails closed instead of being silently dropped.
    A later invocation is a new snapshot, not an append-only vote ledger.
    """
    rebuilt = freeze_synthetic_review_batch(
        selection, selection_sha256=selection_sha256, candidates=candidates, quotas=quotas,
        frame_version=frame_version, seed=seed, assignments=assignments,
        confirm_synthetic=confirm_synthetic)
    _pinned_exact(plan, expected_plan_sha256, rebuilt)
    ids = {a.packet.packet_id for a in assignments if a.packet is not None}
    if type(submissions) is not tuple or len(submissions) > min(MAX_ROWS, len(ids)):
        raise ValueError("invalid bounded submissions")
    received = {}
    for entry in submissions:
        if (type(entry) is not SyntheticBatchSubmission or type(entry.packet_id) is not str
                or entry.packet_id not in ids or entry.packet_id in received):
            raise ValueError("unknown or duplicate packet submission")
        if type(entry.votes) is not tuple or not 1 <= len(entry.votes) <= 2:
            raise ValueError("submission must contain one or two votes")
        received[entry.packet_id] = entry.votes
    by_id = {a.row_id: a for a in assignments}
    results = []
    counts = dict.fromkeys(STATUSES, 0)
    for row in json.loads(rebuilt)["rows"]:
        a = by_id[row["row_id"]]
        if a.packet is None:
            report = {"row_id": a.row_id, "status": "unavailable",
                      "reason": a.unavailable_reason, "fixture_class": "indeterminate"}
        else:
            raw = build_synthetic_review_packet(a.packet, confirm_synthetic=True)
            result = reconcile_synthetic_reviews(
                a.packet, raw, expected_packet_sha256=row["packet_sha256"],
                expected_reviewers=a.reviewers, gates=a.gates,
                votes=received.get(a.packet.packet_id, ()), confirm_synthetic=True)
            report = {"row_id": a.row_id, "packet_id": a.packet.packet_id,
                      "status": result["status"], "fixture_class": result["eligibility"]["fixture_class"],
                      "review_receipt": result}
        counts[report["status"]] += 1
        results.append(report)
    return _bounded({
        "schema": "sentinel-reference-synthetic-private-batch-receipt-v1",
        "synthetic_only": True, "selection_sha256": selection_sha256,
        "plan_sha256": expected_plan_sha256, "rows": results,
        "status_counts": counts, "selected_row_count": len(results),
        "all_selected_rows_accounted": sum(counts.values()) == len(assignments),
        "all_selected_rows_have_two_votes": not (counts["unavailable"] or counts["pending_second_review"]),
        "actual_evidence_verified": False, "actual_reviewer_identity_verified": False,
        "actual_blinding_verified": False, "statistical_independence_verified": False,
        "real_reference_verified": False, "model_evaluation_authorized": False,
    })


def verify_synthetic_batch_receipt(receipt: bytes, *, expected_receipt_sha256: str,
                                   plan: bytes, expected_plan_sha256: str,
                                   selection: bytes, selection_sha256: str,
                                   candidates: tuple[SyntheticCandidate, ...],
                                   quotas: tuple[SyntheticQuota, ...], frame_version: str,
                                   seed: int, assignments: tuple[SyntheticBatchAssignment, ...],
                                   submissions: tuple[SyntheticBatchSubmission, ...],
                                   confirm_synthetic: bool) -> dict:
    """Compare separately held receipt digest and rebuild from expected inputs."""
    rebuilt = reconcile_synthetic_review_batch(
        plan, expected_plan_sha256=expected_plan_sha256, selection=selection,
        selection_sha256=selection_sha256, candidates=candidates, quotas=quotas,
        frame_version=frame_version, seed=seed, assignments=assignments,
        submissions=submissions, confirm_synthetic=confirm_synthetic)
    _pinned_exact(receipt, expected_receipt_sha256, rebuilt)
    return {"synthetic_only": True, "receipt_sha256": expected_receipt_sha256,
            "exact_rebuild_verified": True, "real_reference_verified": False,
            "model_evaluation_authorized": False}
