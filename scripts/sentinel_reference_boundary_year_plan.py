"""Synthetic annual-boundary evidence planning, not historical containment QA."""
from datetime import date

from scripts.sentinel_reference_coastal_pilot_scope import (
    ANCHOR_FIRST, ANCHOR_LAST, AS_OF, MUNICIPALITIES,
)
from scripts.sentinel_window_plan import plan_windows

ALLOWED_YEARS = frozenset(range(2021, 2027))


def plan_synthetic_boundary_years(municipality, anchor, listed_years, *,
                                  confirm_synthetic=False):
    """Distinguish anchor-year and full-window review requirements.

    Listed years are hypothetical metadata availability only. Annual file labels
    are not temporal validity evidence; no geometry or provenance is accepted.
    """
    if confirm_synthetic is not True:
        raise ValueError("synthetic confirmation required")
    if type(municipality) is not str or municipality not in MUNICIPALITIES:
        raise ValueError("outside municipality scope")
    if type(anchor) is not date or not ANCHOR_FIRST <= anchor <= ANCHOR_LAST:
        raise ValueError("outside fixed anchor period")
    if type(listed_years) is not tuple or len(listed_years) > len(ALLOWED_YEARS):
        raise ValueError("invalid annual inventory")
    if any(type(y) is not int or y not in ALLOWED_YEARS for y in listed_years):
        raise ValueError("out-of-scope inventory year")
    if len(set(listed_years)) != len(listed_years):
        raise ValueError("duplicate inventory year")
    window = next(w for w in plan_windows(anchor, AS_OF)
                  if w["before_days"] == 60 and w["after_days"] == 360)
    if window["status"] != "eligible":
        raise ValueError("window not mature at fixed cutoff")
    first = date.fromisoformat(window["start"]).year
    last = date.fromisoformat(window["end"]).year
    years = tuple(range(first, last + 1))
    if not set(years) <= ALLOWED_YEARS:
        raise ValueError("unexpected observation span")
    return {
        "synthetic_only": True, "municipality": municipality,
        "anchor_year": anchor.year, "window": window.copy(),
        "full_window_review_years": list(years),
        "listed_metadata_only_years": [y for y in years if y in listed_years],
        "missing_metadata_years": [y for y in years if y not in listed_years],
        "anchor_year_listed": anchor.year in listed_years,
        "reference_time_policy_approved": False,
        "annual_validity_verified": False, "historical_fitness_verified": False,
        "cross_provider_equivalence_verified": False,
        "geometry_verified": False, "actual_selection_verified": False,
        "actual_reference_verified": False, "model_evaluation_authorized": False,
        "network_requests": 0,
    }
