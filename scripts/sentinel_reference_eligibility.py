"""Synthetic-only eligibility contract; not a reference register or label authority."""
from dataclasses import dataclass
from datetime import date

CLASSES = frozenset({"positive_harvest", "negative_stable", "other_change", "indeterminate"})
DIRECT_SOURCES = frozenset({"independent_aerial", "independent_field"})
KNOWN_SOURCES = DIRECT_SOURCES | {
    "sentinel", "completed_harvest", "notification", "absence_only", "modelled", "unknown"
}
STATES = frozenset({"unchanged_forest", "harvest", "other_change", "uncertain"})


@dataclass(frozen=True)
class SyntheticReference:
    source: str
    requested_class: str
    before: date
    after: date
    window_start: date
    window_end: date
    before_state: str
    after_state: str
    independent_verified: bool
    product_provenance_verified: bool
    rights_verified: bool
    actual_acquisition_dates_verified: bool
    same_area_coverage_verified: bool
    temporal_adequacy_reviewed: bool
    blinded_selection: bool
    blinded_review: bool
    reviewer_agreement: bool
    stability_over_window_verified: bool


def review_synthetic(reference: SyntheticReference, *, confirm_synthetic: bool) -> dict:
    """Fail closed on malformed input; never attest real-world evidence.

    The booleans are hypothetical independently reviewed evidence in test fixtures,
    not assertions this function can verify. No external I/O or identifiers.
    """
    if confirm_synthetic is not True or type(reference) is not SyntheticReference:
        raise ValueError("synthetic fixture confirmation required")
    for value, allowed in (
        (reference.source, KNOWN_SOURCES),
        (reference.requested_class, CLASSES),
        (reference.before_state, STATES),
        (reference.after_state, STATES),
    ):
        if type(value) is not str or value not in allowed:
            raise ValueError("invalid categorical fixture value")
    for value in (reference.before, reference.after, reference.window_start, reference.window_end):
        if type(value) is not date:
            raise ValueError("expected date, not timestamp or string")
    if reference.before >= reference.after or reference.window_start >= reference.window_end:
        raise ValueError("invalid date order")

    gates = {
        "independence": reference.independent_verified,
        "product_provenance": reference.product_provenance_verified,
        "rights": reference.rights_verified,
        "acquisition_dates": reference.actual_acquisition_dates_verified,
        "same_area_coverage": reference.same_area_coverage_verified,
        "temporal_adequacy": reference.temporal_adequacy_reviewed,
        "blinded_selection": reference.blinded_selection,
        "blinded_review": reference.blinded_review,
        "reviewer_agreement": reference.reviewer_agreement,
        "stability_over_window": reference.stability_over_window_verified,
    }
    if any(type(value) is not bool for value in gates.values()):
        raise ValueError("expected explicit boolean gates")
    reasons = [key for key, value in gates.items() if not value and key != "stability_over_window"]
    if reference.source not in DIRECT_SOURCES:
        reasons.append("not_direct_independent_source")
    if reference.requested_class == "indeterminate":
        reasons.append("indeterminate_requested")
    elif reference.requested_class == "negative_stable":
        if reference.before_state != "unchanged_forest" or reference.after_state != "unchanged_forest":
            reasons.append("stable_forest_not_observed_twice")
        if not reference.stability_over_window_verified:
            reasons.append("stability_over_window")
        if not (reference.before <= reference.window_start < reference.window_end <= reference.after):
            reasons.append("negative_window_not_bracketed")
    else:
        expected_after = "harvest" if reference.requested_class == "positive_harvest" else "other_change"
        if reference.before_state != "unchanged_forest" or reference.after_state != expected_after:
            reasons.append("change_not_observed")
        # Conservatively require the whole hypothetical event interval inside
        # the evaluation window; overlapping-only intervals remain indeterminate.
        if not (reference.window_start <= reference.before < reference.after <= reference.window_end):
            reasons.append("event_interval_not_contained")

    result_class = "indeterminate" if reasons else reference.requested_class
    return {
        "synthetic_only": True,
        "fixture_class": result_class,
        "fixture_eligible": not reasons,
        "reason_codes": reasons,
        "real_reference_verified": False,
        "model_evaluation_authorized": False,
    }
