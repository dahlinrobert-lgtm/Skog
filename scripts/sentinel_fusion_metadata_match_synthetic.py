"""T2B.1: reconcile invented metadata dispositions across frozen pilot slots.

No source adapters, real geometry, dates, entitlement, data access or evaluation.
The group and temporal/coverage flags are supplied hypothetical evidence.
"""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from scripts.sentinel_reference_coastal_pilot_scope import (
    MAX_PER_ROLE, TOKEN, review_synthetic_pilot_scope,
)

# Internal fixture labels, not provider collection IDs or an asset allowlist.
SOURCES = ("sentinel2_l2a", "ordinary_orthophoto", "laser_tree_height", "satmosaik")
STATUSES = ("not_selected", "missing", "invalid", "unknown", "unsupported",
            "candidate_overlap", "qualified_metadata")


@dataclass(frozen=True)
class SyntheticMetadataRow:
    slot_id: str
    dependency_group: str
    scope_digest: str
    source: str
    evidence_id: str
    metadata: str
    coverage: str
    temporal: str
    acquisition_semantics: str
    rights: str


def _require(condition, code):
    if not condition:
        raise ValueError(code)


def _token(value):
    _require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid_token")


def _enum(value, allowed):
    _require(type(value) is str and value in allowed, "invalid_enum")


def _scope(slots, confirm_synthetic):
    result = review_synthetic_pilot_scope(slots, confirm_synthetic=confirm_synthetic)
    records = []
    for slot in sorted(slots, key=lambda x: x.slot_id):
        entry = asdict(slot)
        entry["anchor"] = slot.anchor.isoformat()
        entry["window"] = result["windows"][slot.slot_id]
        records.append(entry)
    payload = {"domain": "SAT-FUSION-T2B1-fixture-v1", "as_of": result["as_of"],
               "sources": SOURCES, "slots": records}
    digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True).encode("ascii")).hexdigest()
    return result, digest


def synthetic_scope_digest(slots, *, confirm_synthetic):
    """Bind fixture rows to the same full selected roster; not a signature."""
    return _scope(slots, confirm_synthetic)[1]


def _disposition(row):
    _enum(row.metadata, ("missing", "invalid", "present"))
    _enum(row.coverage, ("unknown", "disjoint", "partial", "full"))
    _enum(row.temporal, ("unknown", "conflict", "matched"))
    _enum(row.acquisition_semantics, ("unknown", "confirmed_fixture"))
    _enum(row.rights, ("unknown", "documentary", "denied", "fixture_allowed"))
    if row.metadata != "present":
        _require((row.coverage, row.temporal, row.acquisition_semantics, row.rights)
                 == ("unknown",) * 4, "nonpresent_metadata_has_claims")
        return row.metadata, ("metadata_" + row.metadata,)
    # A claimed temporal match must not override unconfirmed date semantics.
    _require(row.temporal != "matched" or row.acquisition_semantics == "confirmed_fixture",
             "unbound_temporal_match")
    reasons = []
    if row.coverage != "full":
        reasons.append("coverage_" + row.coverage)
    if row.temporal != "matched":
        reasons.append("temporal_" + row.temporal)
    if row.acquisition_semantics != "confirmed_fixture":
        reasons.append("acquisition_semantics_unknown")
    if row.rights != "fixture_allowed":
        reasons.append("rights_" + row.rights)
    if row.coverage == "disjoint" or row.temporal == "conflict" or row.rights == "denied":
        return "unsupported", tuple(reasons)
    if not reasons:
        return "qualified_metadata", ()
    if row.coverage in ("partial", "full"):
        return "candidate_overlap", tuple(reasons)
    return "unknown", tuple(reasons)


def review_synthetic_match(slots, rows, *, confirm_synthetic):
    """Return one disposition per selected slot × source plus unfilled counts.

    Missing rows cannot disappear from denominators. No classification or
    eligibility result is promoted into real authority or reference truth.
    """
    scope, digest = _scope(slots, confirm_synthetic)
    _require(type(rows) is tuple and len(rows) <= len(slots) * len(SOURCES),
             "invalid_row_budget")
    roster = {x.slot_id: x for x in slots}
    dispositions = {}
    evidence_ids = set()
    for row in rows:
        _require(type(row) is SyntheticMetadataRow, "invalid_fixture_row")
        for value in (row.slot_id, row.dependency_group, row.evidence_id):
            _token(value)
        _enum(row.source, SOURCES)
        _require(type(row.scope_digest) is str and row.scope_digest == digest, "stale_scope")
        _require(row.slot_id in roster, "unknown_slot")
        _require(row.dependency_group == roster[row.slot_id].dependency_group, "group_mismatch")
        key = (row.slot_id, row.source)
        _require(key not in dispositions, "duplicate_slot_source")
        # A receipt is per normalized row, not a sensor acquisition identity.
        # This does not prove wider source or physical independence.
        _require(row.evidence_id not in evidence_ids, "duplicate_evidence_id")
        evidence_ids.add(row.evidence_id)
        dispositions[key] = _disposition(row)
    planned = 2 * MAX_PER_ROLE
    counts = {source: dict.fromkeys(STATUSES, 0) for source in SOURCES}
    outcomes = []
    for source in SOURCES:
        counts[source]["not_selected"] = planned - len(slots)
        for sid in sorted(roster):
            status, reasons = dispositions.get((sid, source), ("missing", ("no_metadata_row",)))
            counts[source][status] += 1
            outcomes.append({"slot_id": sid, "source": source, "status": status,
                             "reason_codes": list(reasons)})
        _require(sum(counts[source].values()) == planned, "unreconciled_counts")
    return {"status": "synthetic_match_complete", "synthetic_only": True,
            "scope_digest": digest, "selected_counts": scope["selected_counts"],
            "unfilled_slots": scope["unfilled_slots"], "planned_per_source": planned,
            "counts_by_source": counts, "outcomes": outcomes,
            "actual_selection_verified": False, "actual_coverage_verified": False,
            "actual_acquisition_dates_verified": False, "actual_rights_verified": False,
            "independent_reference_verified": False, "model_evaluation_authorized": False,
            "assets_requested": False, "source_requests": 0, "customer_publication": False}
