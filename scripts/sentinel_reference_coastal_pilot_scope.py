"""Offline synthetic rehearsal of the approved small coastal feasibility scope.

This checks hypothetical selected slots, not geographic evidence or selection.
The existing selection, custody and independent-reference contracts remain
separate. No I/O, source adapter, geometry engine, or evaluation.
"""
from dataclasses import dataclass
from datetime import date
import re

from scripts.sentinel_window_plan import plan_windows

MUNICIPALITIES = frozenset({"2580", "2582"})
ANCHOR_FIRST = date(2022, 1, 1)
ANCHOR_LAST = date(2025, 12, 31)
AS_OF = date(2026, 12, 18)
MAX_PER_ROLE = 5
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


@dataclass(frozen=True)
class SyntheticPilotSlot:
    slot_id: str
    role: str
    municipality: str
    anchor: date
    stratum: str
    dependency_group: str
    contained_in_municipality: bool
    contained_in_reviewed_study_mask: bool
    forest_frame_confirmed: bool
    matched_positive: str | None = None


def _token(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid bounded fixture token")
    return value


def review_synthetic_pilot_scope(slots: tuple[SyntheticPilotSlot, ...], *,
                                 confirm_synthetic: bool) -> dict:
    """Check proposed frozen slots; failures do not replace or promote cases.

    Geographic flags and strata are hypothetical upstream evidence; no spatial
    containment, mask approval, provenance or real sample is verified here.
    """
    if confirm_synthetic is not True:
        raise ValueError("synthetic fixture confirmation required")
    if type(slots) is not tuple or not 1 <= len(slots) <= 2 * MAX_PER_ROLE:
        raise ValueError("invalid fixture slot count")
    entries = {}
    groups = set()
    roles = {"potential_positive": 0, "potential_control": 0}
    windows = {}
    for slot in slots:
        if type(slot) is not SyntheticPilotSlot:
            raise ValueError("invalid fixture slot")
        sid = _token(slot.slot_id)
        group = _token(slot.dependency_group)
        _token(slot.stratum)
        if sid in entries or group in groups:
            raise ValueError("duplicate or dependent selected slot")
        if type(slot.role) is not str or slot.role not in roles:
            raise ValueError("invalid candidate role")
        if type(slot.municipality) is not str or slot.municipality not in MUNICIPALITIES:
            raise ValueError("outside municipality scope")
        if any(value is not True for value in (slot.contained_in_municipality,
                                               slot.contained_in_reviewed_study_mask,
                                               slot.forest_frame_confirmed)):
            raise ValueError("unconfirmed geographic or forest-frame containment")
        if type(slot.anchor) is not date or not ANCHOR_FIRST <= slot.anchor <= ANCHOR_LAST:
            raise ValueError("outside fixed anchor period")
        # Reuse the existing largest cumulative Sentinel window, not a new
        # model window. It is a planning window, not a true event date.
        window = next(w for w in plan_windows(slot.anchor, AS_OF)
                      if w["before_days"] == 60 and w["after_days"] == 360)
        if window["status"] != "eligible":
            raise ValueError("window not mature at fixed cutoff")
        if slot.role == "potential_positive" and slot.matched_positive is not None:
            raise ValueError("positive may not refer to a matched positive")
        if slot.role == "potential_control":
            _token(slot.matched_positive)
        roles[slot.role] += 1
        if roles[slot.role] > MAX_PER_ROLE:
            raise ValueError("role quota exceeded")
        entries[sid] = slot
        groups.add(group)
        windows[sid] = window
    matched = set()
    for slot in entries.values():
        if slot.role != "potential_control":
            continue
        positive = entries.get(slot.matched_positive)
        if positive is None or positive.role != "potential_positive":
            raise ValueError("control has no selected positive")
        if positive.slot_id in matched:
            raise ValueError("more than one control per positive")
        if (slot.municipality, slot.stratum, slot.anchor) != (
                positive.municipality, positive.stratum, positive.anchor):
            raise ValueError("control does not match fixed stratum and window")
        matched.add(positive.slot_id)
    return {
        "synthetic_only": True, "scope_fixture_accepted": True,
        "as_of": AS_OF.isoformat(), "selected_counts": roles,
        "unfilled_slots": {role: MAX_PER_ROLE - count for role, count in roles.items()},
        "windows": {sid: windows[sid] for sid in sorted(windows)},
        "actual_geography_verified": False, "actual_selection_verified": False,
        "real_reference_verified": False, "model_evaluation_authorized": False,
        "source_requests": 0,
    }
