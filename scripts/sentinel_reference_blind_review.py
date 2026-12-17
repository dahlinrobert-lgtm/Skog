"""Source-neutral synthetic review packets; no real evidence or reviewer authentication."""
from dataclasses import asdict, dataclass
from datetime import date
import hashlib
import hmac
import json
import re

from scripts.sentinel_reference_eligibility import (
    KNOWN_SOURCES, STATES, SyntheticReference, review_synthetic,
)

SCHEMA = "sentinel-reference-synthetic-blind-packet-v1"
DIGEST = re.compile(r"[0-9a-f]{64}")
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")


@dataclass(frozen=True)
class SyntheticReviewPacket:
    packet_id: str  # opaque fixture identity, not event/row ID
    source: str
    area_sha256: str
    before_evidence_sha256: str
    after_evidence_sha256: str
    before: date
    after: date
    window_start: date
    window_end: date


@dataclass(frozen=True)
class SyntheticReviewVote:
    reviewer_id: str
    packet_sha256: str
    before_state: str
    after_state: str
    stability_over_window: bool
    temporal_adequacy: bool


@dataclass(frozen=True)
class SyntheticCustodianGates:
    independent_verified: bool
    product_provenance_verified: bool
    rights_verified: bool
    actual_acquisition_dates_verified: bool
    same_area_coverage_verified: bool
    blinded_selection: bool
    blinded_review: bool


def _digest(value):
    if type(value) is not str or DIGEST.fullmatch(value) is None:
        raise ValueError("invalid synthetic digest")
    return value


def _token(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid synthetic reviewer")
    return value


def _canonical(value):
    def date_only(obj):
        if type(obj) is date:
            return obj.isoformat()
        raise TypeError("unsupported synthetic packet value")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False, default=date_only).encode("ascii")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def build_synthetic_review_packet(packet: SyntheticReviewPacket, *, confirm_synthetic: bool) -> bytes:
    """Only explicit evidence descriptors; no expected class, split, or predictions.

    Supplied identifiers and digests are fictional, not verified evidence bytes.
    A projection does not prove that the reviewer had no other information.
    """
    if confirm_synthetic is not True or type(packet) is not SyntheticReviewPacket:
        raise ValueError("synthetic fixture confirmation required")
    for value in (packet.packet_id, packet.area_sha256,
                  packet.before_evidence_sha256, packet.after_evidence_sha256):
        _digest(value)
    if packet.before_evidence_sha256 == packet.after_evidence_sha256:
        raise ValueError("distinct evidence observations required")
    if type(packet.source) is not str or packet.source not in KNOWN_SOURCES:
        raise ValueError("unknown source category")
    for value in (packet.before, packet.after, packet.window_start, packet.window_end):
        if type(value) is not date:
            raise ValueError("expected date")
    if packet.before >= packet.after or packet.window_start >= packet.window_end:
        raise ValueError("invalid date order")
    return _canonical({"schema": SCHEMA, "synthetic_only": True, **asdict(packet)})


def reconcile_synthetic_reviews(packet: SyntheticReviewPacket, packet_bytes: bytes, *,
                                expected_packet_sha256: str,
                                expected_reviewers: tuple[str, str],
                                votes: tuple[SyntheticReviewVote, ...],
                                gates: SyntheticCustodianGates,
                                confirm_synthetic: bool) -> dict:
    """Derive a fixture label from two exact-packet decisions, never from a target class.

    The expected digest, reviewer assignment and gates must be kept separately
    by a trusted fixture caller. No signature, real identity, true blinding,
    durable submission, trusted time or custody proof is provided.
    """
    rebuilt = build_synthetic_review_packet(packet, confirm_synthetic=confirm_synthetic)
    pin = _digest(expected_packet_sha256)
    if (type(packet_bytes) is not bytes or len(packet_bytes) != len(rebuilt)
            or not hmac.compare_digest(_sha(packet_bytes), pin)
            or not hmac.compare_digest(rebuilt, packet_bytes)):
        raise ValueError("packet pin or exact rebuild mismatch")
    if type(expected_reviewers) is not tuple or len(expected_reviewers) != 2:
        raise ValueError("exactly two assigned reviewers required")
    reviewers = tuple(_token(value) for value in expected_reviewers)
    if len(set(reviewers)) != 2:
        raise ValueError("distinct assigned reviewers required")
    if type(gates) is not SyntheticCustodianGates or any(
            type(value) is not bool for value in asdict(gates).values()):
        raise ValueError("explicit custodian fixture gates required")
    if type(votes) is not tuple or len(votes) > 2:
        raise ValueError("invalid bounded vote tuple")
    by_id = {}
    for vote in votes:
        if type(vote) is not SyntheticReviewVote:
            raise ValueError("invalid review vote")
        rid = _token(vote.reviewer_id)
        if rid not in reviewers or rid in by_id:
            raise ValueError("unassigned or duplicate reviewer")
        if not hmac.compare_digest(_digest(vote.packet_sha256), pin):
            raise ValueError("vote bound to a different packet")
        for value in (vote.before_state, vote.after_state):
            if type(value) is not str or value not in STATES:
                raise ValueError("invalid vote observation state")
        if type(vote.stability_over_window) is not bool or type(vote.temporal_adequacy) is not bool:
            raise ValueError("explicit vote boolean required")
        if vote.stability_over_window and (
                vote.before_state != "unchanged_forest" or vote.after_state != "unchanged_forest"):
            raise ValueError("contradictory stability assertion")
        by_id[rid] = vote

    ordered = [by_id[rid] for rid in sorted(by_id)]
    def observation(vote):
        return (vote.before_state, vote.after_state, vote.stability_over_window, vote.temporal_adequacy)
    agreement = len(ordered) == 2 and observation(ordered[0]) == observation(ordered[1])
    before, after, stable, adequate = observation(ordered[0]) if agreement else (
        "uncertain", "uncertain", False, False)
    label = "indeterminate"
    if agreement and before == "unchanged_forest":
        if after == "unchanged_forest" and stable:
            label = "negative_stable"
        elif after == "harvest":
            label = "positive_harvest"
        elif after == "other_change":
            label = "other_change"
    reference = SyntheticReference(
        source=packet.source, requested_class=label, before=packet.before, after=packet.after,
        window_start=packet.window_start, window_end=packet.window_end,
        before_state=before, after_state=after, temporal_adequacy_reviewed=adequate,
        reviewer_agreement=agreement, stability_over_window_verified=stable, **asdict(gates),
    )
    eligibility = review_synthetic(reference, confirm_synthetic=True)
    status = ("pending_second_review" if len(ordered) < 2 else
              "disagreement" if not agreement else
              "eligible_fixture" if eligibility["fixture_eligible"] else "abstain")
    receipt = {
        "schema": "sentinel-reference-synthetic-review-receipt-v1",
        "synthetic_only": True, "packet_sha256": pin,
        "assigned_reviewers": sorted(reviewers), "received_reviewers": sorted(by_id),
        "votes_sha256": _sha(_canonical([asdict(vote) for vote in ordered])),
        "custodian_gates_sha256": _sha(_canonical(asdict(gates))),
        "status": status, "observations_agree": agreement, "eligibility": eligibility,
        "actual_evidence_verified": False, "actual_reviewer_identity_verified": False,
        "actual_blinding_verified": False, "real_reference_verified": False,
        "model_evaluation_authorized": False,
    }
    return {**receipt, "receipt_sha256": _sha(_canonical(receipt))}
