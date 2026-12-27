"""T2B.2: bind typed, invented source receipts to the T2B.1 matrix.

No provider schema, real dates/coverage, I/O, rights, or independent truth.
Inputs and reference pairs have distinct uses; a fixture hash is not a signature.
"""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json

from scripts.sentinel_fusion_metadata_match_synthetic import (
    SyntheticMetadataRow, review_synthetic_match, synthetic_scope_digest,
)
from scripts.sentinel_reference_coastal_pilot_scope import (
    AS_OF, TOKEN, review_synthetic_pilot_scope,
)
from scripts.sentinel_reference_orthophoto_intervals import (
    SyntheticObservation, observation, review_synthetic_intervals,
)


@dataclass(frozen=True)
class SyntheticTimePolicy:
    slot_id: str
    earliest_change_limit: date  # invented before-event boundary, not reported anchor truth
    prediction_cutoff: date


@dataclass(frozen=True)
class SyntheticOpticalEpoch:
    acquisition_id: str
    first: date
    last: date
    footprint: str
    acquisition_days_confirmed: bool


@dataclass(frozen=True)
class SyntheticSentinelPair:
    before: SyntheticOpticalEpoch
    after: SyntheticOpticalEpoch


@dataclass(frozen=True)
class SyntheticLaserInput:
    scan_id: str
    delivery_id: str
    first: date
    last: date
    footprint: str
    scan_date_association_confirmed: bool


@dataclass(frozen=True)
class SyntheticMosaicBenchmark:
    mosaic_id: str
    first: date
    last: date
    footprint: str
    pixel_date_provenance_confirmed: bool
    geographic_qa_confirmed: bool


@dataclass(frozen=True)
class SyntheticSourceReceipt:
    slot_id: str
    dependency_group: str
    policy_digest: str
    receipt_id: str
    source: str
    rights: str
    payload: object


@dataclass(frozen=True)
class SyntheticOrthoReferenceReceipt:
    slot_id: str
    dependency_group: str
    policy_digest: str
    receipt_id: str
    before: SyntheticObservation
    after: SyntheticObservation


_TYPES = {
    "sentinel2_l2a": SyntheticSentinelPair,
    "ordinary_orthophoto": SyntheticObservation,
    "laser_tree_height": SyntheticLaserInput,
    "satmosaik": SyntheticMosaicBenchmark,
}
_ROLES = {
    "sentinel2_l2a": "optical_input_pair",
    "ordinary_orthophoto": "pre_event_input",
    "laser_tree_height": "pre_event_input",
    "satmosaik": "historical_benchmark_only",
}


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _token(value):
    _require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid_token")


def _bool(value):
    _require(type(value) is bool, "boolean_required")


def _coverage(value):
    _require(type(value) is str and value in ("unknown", "disjoint", "partial", "full"),
             "invalid_footprint")


def _interval(first, last):
    _require(type(first) is date and type(last) is date and first <= last < AS_OF,
             "invalid_acquisition_interval")


def _policy(slots, policies, confirm_synthetic):
    scope = review_synthetic_pilot_scope(slots, confirm_synthetic=confirm_synthetic)
    scope_digest = synthetic_scope_digest(slots, confirm_synthetic=True)
    roster = {s.slot_id: s for s in slots}
    _require(type(policies) is tuple and len(policies) == len(slots), "policy_roster_mismatch")
    indexed = {}
    for p in policies:
        _require(type(p) is SyntheticTimePolicy, "invalid_time_policy")
        _token(p.slot_id)
        _require(p.slot_id in roster and p.slot_id not in indexed, "policy_slot_mismatch")
        slot = roster[p.slot_id]
        window = scope["windows"][p.slot_id]
        start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
        _require(type(p.earliest_change_limit) is date and type(p.prediction_cutoff) is date
                 and start <= p.earliest_change_limit <= slot.anchor
                 <= p.prediction_cutoff <= end, "invalid_policy_dates")
        indexed[p.slot_id] = p
    # Match pair policy as well as existing stratum/anchor; no favourable cutoff drift.
    for slot in slots:
        if slot.matched_positive is not None:
            p, q = indexed[slot.slot_id], indexed[slot.matched_positive]
            _require((p.earliest_change_limit, p.prediction_cutoff)
                     == (q.earliest_change_limit, q.prediction_cutoff), "matched_policy_mismatch")
    records = [[k, indexed[k].earliest_change_limit.isoformat(),
                indexed[k].prediction_cutoff.isoformat()] for k in sorted(indexed)]
    digest = sha256(json.dumps(["SAT-FUSION-T2B2-fixture-v1", scope_digest, records],
                               separators=(",", ":"), ensure_ascii=True).encode("ascii")).hexdigest()
    return roster, indexed, scope, scope_digest, digest


def synthetic_policy_digest(slots, policies, *, confirm_synthetic):
    return _policy(slots, policies, confirm_synthetic)[4]


def _combine_coverage(a, b):
    for status in ("disjoint", "unknown", "partial", "full"):
        if status in (a, b):
            return status
    raise ValueError("invalid_footprint")


def _epoch(e):
    _require(type(e) is SyntheticOpticalEpoch, "invalid_optical_epoch")
    _token(e.acquisition_id)
    _interval(e.first, e.last)
    _coverage(e.footprint)
    _bool(e.acquisition_days_confirmed)


def _derive(source, payload, slot, policy, window):
    start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
    if source == "sentinel2_l2a":
        b, a = payload.before, payload.after
        _epoch(b)
        _epoch(a)
        _require(b.acquisition_id != a.acquisition_id, "shared_optical_acquisition")
        coverage = _combine_coverage(b.footprint, a.footprint)
        known = b.acquisition_days_confirmed and a.acquisition_days_confirmed
        # The reported anchor is a planning separator, not proof of actual change.
        valid = (start <= b.first and b.last < policy.earliest_change_limit
                 <= slot.anchor <= a.first <= a.last <= policy.prediction_cutoff)
    elif source == "ordinary_orthophoto":
        _require(payload.area_token == slot.slot_id, "input_area_mismatch")
        interval, _ = observation(payload)
        coverage = "full" if interval is not None else "unknown"
        known = interval is not None
        valid = known and interval[1] < policy.earliest_change_limit
    elif source == "laser_tree_height":
        _token(payload.scan_id)
        _token(payload.delivery_id)
        _interval(payload.first, payload.last)
        _coverage(payload.footprint)
        _bool(payload.scan_date_association_confirmed)
        coverage = payload.footprint
        known = payload.scan_date_association_confirmed
        valid = payload.last < policy.earliest_change_limit
    else:
        _token(payload.mosaic_id)
        _interval(payload.first, payload.last)
        _coverage(payload.footprint)
        _bool(payload.pixel_date_provenance_confirmed)
        _bool(payload.geographic_qa_confirmed)
        coverage = payload.footprint if payload.geographic_qa_confirmed else "unknown"
        known = payload.pixel_date_provenance_confirmed
        # Historical benchmark only, never model input; no cutoff implication.
        valid = start <= payload.first and payload.last <= end
    return (coverage, "matched" if known and valid else "conflict" if known else "unknown",
            "confirmed_fixture" if known else "unknown")


def review_synthetic_source_receipts(slots, policies, receipts, references=(), *, confirm_synthetic):
    roster, indexed, scope, scope_digest, digest = _policy(slots, policies, confirm_synthetic)
    _require(type(receipts) is tuple and len(receipts) <= len(slots) * len(_TYPES), "receipt_budget")
    _require(type(references) is tuple and len(references) <= len(slots), "reference_budget")
    seen_ids, seen_keys, input_captures = set(), set(), set()
    rows = []

    def bound(r):
        for value in (r.slot_id, r.dependency_group, r.receipt_id):
            _token(value)
        _require(type(r.policy_digest) is str and r.policy_digest == digest, "stale_policy")
        _require(r.slot_id in roster and r.dependency_group == roster[r.slot_id].dependency_group,
                 "slot_group_mismatch")
        _require(r.receipt_id not in seen_ids, "duplicate_receipt_id")
        seen_ids.add(r.receipt_id)
        return roster[r.slot_id]

    for r in receipts:
        _require(type(r) is SyntheticSourceReceipt, "invalid_source_receipt")
        slot = bound(r)
        _require(type(r.source) is str and r.source in _TYPES, "invalid_source")
        _require(type(r.payload) is _TYPES[r.source], "wrong_source_payload")
        key = (r.slot_id, r.source)
        _require(key not in seen_keys, "duplicate_slot_source")
        seen_keys.add(key)
        coverage, temporal, semantics = _derive(r.source, r.payload, slot, indexed[r.slot_id],
                                                scope["windows"][r.slot_id])
        if r.source == "ordinary_orthophoto":
            # Include even unresolved input contributors: unknown is not independent.
            _, ids = observation(r.payload)
            input_captures.update(ids)
        rows.append(SyntheticMetadataRow(r.slot_id, r.dependency_group, scope_digest, r.source,
                    r.receipt_id, "present", coverage, temporal, semantics, r.rights))
    reference_slots = set()
    ref_results = []
    for r in references:
        _require(type(r) is SyntheticOrthoReferenceReceipt, "invalid_reference_receipt")
        slot = bound(r)
        _require(r.slot_id not in reference_slots, "duplicate_reference_slot")
        reference_slots.add(r.slot_id)
        result = review_synthetic_intervals(slot.anchor, slot.role, r.before, r.after,
                                            confirm_synthetic=True)
        _, b = observation(r.before)
        _, a = observation(r.after)
        reasons = list(result["reason_codes"])
        if r.before.area_token != slot.slot_id or r.after.area_token != slot.slot_id:
            reasons.append("reference_area_mismatch")
        if (b | a) & input_captures:
            reasons.append("input_reference_capture_reuse")
        ref_results.append({"slot_id": r.slot_id,
                            "status": "synthetic_reference_interval_unresolved" if reasons
                            else "synthetic_reference_interval_feasible",
                            "reason_codes": reasons})
    result = review_synthetic_match(slots, tuple(rows), confirm_synthetic=True)
    return {"status": "synthetic_source_receipts_complete", "policy_digest": digest,
            "source_roles": dict(_ROLES), "matrix": result,
            "reference_intervals": sorted(ref_results, key=lambda x: x["slot_id"]),
            "reference_missing_slots": len(slots) - len(reference_slots),
            "actual_independence_verified": False, "actual_reference_verified": False,
            "actual_input_cutoff_verified": False, "source_requests": 0}
