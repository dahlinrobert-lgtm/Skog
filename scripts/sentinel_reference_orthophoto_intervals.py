"""Synthetic AOI acquisition-interval rehearsal for the frozen coastal pilot.

Uses invented normalized observations only. No STAC/asset parsing, network,
geometry or label authority. Coverage and contributor reconciliation are
hypothetical inputs, not verified by this module.
"""
from dataclasses import dataclass
from datetime import date
import re

from scripts.sentinel_reference_coastal_pilot_scope import AS_OF, ANCHOR_FIRST, ANCHOR_LAST
from scripts.sentinel_window_plan import plan_windows

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
MAX_CONTRIBUTORS = 64  # synthetic rehearsal budget, not a supplier limit
ROLES = ("potential_positive", "potential_control")


@dataclass(frozen=True)
class SyntheticCapture:
    capture_id: str
    first_day: date
    last_day: date


@dataclass(frozen=True)
class SyntheticObservation:
    area_token: str
    dominant_day: date
    item_first_day: date
    item_last_day: date
    contributors: tuple[SyntheticCapture, ...]
    complete_contributor_inventory: bool
    full_same_area_coverage: bool
    acquisition_days_verified: bool


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def token(value):
    require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid_fixture_token")


def day(value):
    require(type(value) is date, "expected_normalized_calendar_day")


def observation(value):
    require(type(value) is SyntheticObservation, "synthetic_observation_required")
    token(value.area_token)
    for d in (value.dominant_day, value.item_first_day, value.item_last_day):
        day(d)
    require(value.item_first_day <= value.dominant_day <= value.item_last_day < AS_OF,
            "invalid_item_interval")
    gates = (value.complete_contributor_inventory, value.full_same_area_coverage,
             value.acquisition_days_verified)
    require(all(type(gate) is bool for gate in gates), "explicit_boolean_gates_required")
    require(type(value.contributors) is tuple and len(value.contributors) <= MAX_CONTRIBUTORS,
            "contributor_budget")
    ids = set()
    for item in value.contributors:
        require(type(item) is SyntheticCapture, "synthetic_capture_required")
        token(item.capture_id)
        day(item.first_day)
        day(item.last_day)
        require(item.capture_id not in ids, "duplicate_capture")
        require(value.item_first_day <= item.first_day <= item.last_day <= value.item_last_day,
                "capture_outside_item_interval")
        ids.add(item.capture_id)
    if not all(gates) or not ids:
        return None, ids
    return (min(x.first_day for x in value.contributors),
            max(x.last_day for x in value.contributors)), ids


def review_synthetic_intervals(anchor, role, before, after, *, confirm_synthetic):
    require(confirm_synthetic is True, "synthetic_confirmation_required")
    day(anchor)
    require(ANCHOR_FIRST <= anchor <= ANCHOR_LAST, "anchor_outside_scope")
    require(type(role) is str and role in ROLES, "unknown_role")
    window = next(w for w in plan_windows(anchor, AS_OF)
                  if w["before_days"] == 60 and w["after_days"] == 360)
    require(window["status"] == "eligible", "window_not_mature")
    first, first_ids = observation(before)
    last, last_ids = observation(after)
    start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
    reasons = []
    if before.area_token != after.area_token:
        reasons.append("area_mismatch")
    if first_ids & last_ids:
        reasons.append("shared_capture")
    if first is None or last is None:
        reasons.append("incomplete_aoi_acquisition_evidence")
    else:
        if first[1] >= last[0]:
            reasons.append("observation_intervals_overlap_or_touch")
        if role == "potential_positive" and not (start <= first[0] and last[1] <= end):
            reasons.append("positive_interval_outside_window")
        if role == "potential_control" and not (first[1] <= start and end <= last[0]):
            reasons.append("control_window_not_bracketed")
    def days(interval):
        return [d.isoformat() for d in interval] if interval is not None else None
    return {"status": "synthetic_interval_feasible" if not reasons else "synthetic_interval_unresolved",
            "synthetic_only": True, "reason_codes": reasons, "window": window,
            "before_aoi_days": days(first), "after_aoi_days": days(last),
            "actual_aoi_coverage_verified": False, "actual_acquisition_dates_verified": False,
            "actual_selection_verified": False, "real_reference_verified": False,
            "stability_verified": False, "model_evaluation_authorized": False,
            "assets_requested": False, "source_requests": 0, "customer_publication": False}
