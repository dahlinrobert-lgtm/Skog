"""P0.5b.1 pure invented customer-projection rehearsal, never publication.

Typed assertions and independent fixture expectations are not authenticated
rights or spatial evidence. No network, source records, storage or UI I/O.
"""
from dataclasses import asdict, dataclass
from datetime import date
import hashlib
import json

from scripts import shared_field_privacy_rehearsal as p01
from scripts import shared_privacy_combination_rehearsal as combination
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle
from scripts import shared_privacy_assessment_journal_rehearsal as assessment

CONTRACT_SHA256 = "00b4f9760543685eabbb55da92d721146b693836791bbbf714d95afa83da1093"
SOURCE = "skogsstyrelsen_harvest_notifications_only"
ATTRIBUTION = "synthetic_attribution_candidate"
SURFACES = ("feed_list", "detail", "watch_history")
RECIPIENT = "synthetic_customer_candidate"
ROW_FIELDS = ("source_label", "scope_slot", "selection_role", "event_kind",
              "relation_kind", "relation_quality", "geometry_basis", "source_received_day",
              "observed_day", "observation_kind", "intersection_area_ha",
              "share_property_pct", "share_source_pct", "area_display_state",
              "attribution_label")
SCOPE_FIELDS = ("source_label", "scope_slot", "selection_role", "coverage_status",
                "freshness_status", "result_state")
# Two decimals are solely an invented fixture arithmetic convention.
# Not a product decision, anonymity threshold or actual release precision.


@dataclass(frozen=True)
class Selection:
    slot: int
    role: str
    shared_boundary_verified: bool = False


@dataclass(frozen=True)
class Context:
    session: str
    recipient: str
    surface: str
    case: str
    selection: tuple
    # An artificial current request/review tick, not wall-clock authority.
    tick: int


@dataclass(frozen=True)
class Day:
    role: str
    value: str | None
    qualified: bool


@dataclass(frozen=True)
class Review:
    slot: int
    row_qualified: bool
    area_evidence: str
    received: Day
    observed: Day
    observation_kind: str
    freshness: str
    attribution_qualified: bool
    receipt: str


@dataclass(frozen=True)
class ZeroProof:
    # Separate, exact independently expected proof per no-relation slot.
    slot: int
    binding: str
    receipt: str
    complete_scope: bool
    no_suppressed: bool


@dataclass(frozen=True)
class Projection:
    gate: p01.Result
    # Internal detached synthetic bytes only; not a response or authority.
    candidate_bytes: bytes | None = None
    candidate_sha256: str | None = None
    # Internal fixture binding, not authenticated ticket or durable recheck.
    candidate_binding: str | None = None


def _canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _hash(domain, value):
    return hashlib.sha256(domain + b"\0" + _canonical(value)).hexdigest()


def _context(c):
    p01._need(type(c) is Context and type(c.session) is str
              and lifecycle.ALIAS.fullmatch(c.session) is not None
              and type(c.recipient) is str and c.recipient == RECIPIENT
              and type(c.surface) is str and c.surface in SURFACES
              and type(c.case) is str and c.case in ("J01", "J02")
              and p01._tick(c.tick), "context_shape")
    p01._need(type(c.selection) is tuple and 1 <= len(c.selection) <= 8,
              "selection_shape")
    for s in c.selection:
        p01._need(type(s) is Selection and type(s.slot) is int and 0 <= s.slot < 8
                  and type(s.role) is str and s.role in ("selected_property",
                                                         "shared_boundary_neighbor")
                  and type(s.shared_boundary_verified) is bool
                  and s.shared_boundary_verified == (s.role == "shared_boundary_neighbor"),
                  "selection_role")
    slots = tuple(s.slot for s in c.selection)
    p01._need(tuple(sorted(set(slots))) == slots, "selection_roster")


def _day(d, role):
    p01._need(type(d) is Day and type(d.role) is str and d.role == role
              and type(d.qualified) is bool, "day_role")
    if d.value is not None:
        p01._need(type(d.value) is str and len(d.value) == 10, "day_shape")
        try:
            ok = date.fromisoformat(d.value).isoformat() == d.value
        except ValueError:
            ok = False
        p01._need(ok, "day_shape")
    # Unknown or unqualified dates never borrow another date.
    return d.value if d.qualified else None


def _review(r, slot, case, observation):
    p01._need(type(r) is Review and type(r.slot) is int and r.slot == slot
              and type(r.row_qualified) is bool and type(r.attribution_qualified) is bool
              and type(r.area_evidence) is str
              and r.area_evidence in ("qualified", "withheld", "denominator_unknown")
              and p01._digest(r.receipt), "review_shape")
    received = _day(r.received, "notification_received")
    observed = _day(r.observed, "source_observed")
    # A replay has no independent observation-kind evidence in P0.4b.
    # Do not silently upgrade it to later or historic activity.
    expected_kind = (("historical_observation" if case == "J02" else
                      "later_comparable_observation") if observation == "OBSERVED" else
                     "baseline" if observation == "BASELINE" and case == "J01" else None)
    p01._need(expected_kind is not None and type(r.observation_kind) is str
              and r.observation_kind == expected_kind, "observation_kind")
    p01._need(type(r.freshness) is str and r.freshness == (
        "historical_qualified" if case == "J02" else "current_qualified"), "freshness_unqualified")
    # In this narrow fixture a received day later than an observed day is
    # inconsistent; never repair or coerce either source role.
    p01._need(received is None or observed is None or received <= observed, "date_order")
    return received, observed


def zero_binding(context, request, journal, heads, copies, review):
    """Fixture binding recipe only; caller must independently obtain expectation.

    This does NOT establish coverage, signer authority or truthful absence.
    """
    return _hash(b"p05b1-zero", {"context": asdict(context), "request": asdict(request),
                 "journal": asdict(journal), "heads": [asdict(h) for h in heads],
                 "copies": [asdict(c) for c in copies], "review": asdict(review)})


def _round2(numerator, denominator):
    # Exact integer half-up arithmetic, then JSON number with <=2 decimals.
    return ((2 * numerator * 100 + denominator) // (2 * denominator)) / 100


def _area(rel, evidence):
    if rel.kind == "boundary":
        return None, None, None, "not_applicable"
    if evidence != "qualified":
        return None, None, None, "withheld"
    a = _round2(rel.overlap, 10000)
    p = _round2(100 * rel.overlap, rel.parcel_area)
    s = _round2(100 * rel.overlap, rel.source_area)
    return a, p, s, "below_precision" if 0 in (a, p, s) else "quantified"


def _payload(scope, rows):
    return _canonical({"scopes": scope, "rows": rows})


def _unavailable():
    # Identical public-shaped candidate for all unqualified inputs: no
    # existence/count, hidden record or selection metadata in this branch.
    raw = _payload([dict(zip(SCOPE_FIELDS, (None, None, None, "unknown",
                                           "unknown", "unavailable")))], [])
    return Projection(p01.Result("synthetic_projection_unavailable", "unavailable"),
                      raw, hashlib.sha256(raw).hexdigest())


def project(contract, matrix, policy, inherited, rubric, expected_context, context,
            expected_request, request, expected_journal, journal,
            expected_heads, actual_heads, copies, expected_reviews, reviews,
            expected_zero, zero):
    """Return only detached canonical candidate bytes; every actual gate HOLD.

    Exactly one asserted relation per selected slot in this rehearsal, not a
    full event search or new customer API. Independent calls can qualify
    independent scopes; one incomplete supplied roster is not partially shown.
    """
    try:
        p01._need(type(contract) is bytes and 0 < len(contract) <= p01.MAX_BYTES
                  and hashlib.sha256(contract).hexdigest() == CONTRACT_SHA256, "contract_pin")
        _context(expected_context)
        _context(context)
        p01._need(expected_context == context, "current_context")
        result = combination.inspect(matrix, policy, inherited, rubric,
                                     expected_request, request, expected_journal, journal,
                                     expected_heads, actual_heads, copies, context.tick)
        p01._need(result.gate.classification == "synthetic_relation_metadata_consistent",
                  "combination")
        assessed = assessment.review_journal(policy, inherited, rubric,
                                             expected_journal, journal, context.tick)
        p01._need(assessed.gate.classification == "synthetic_journal_metadata_consistent"
                  and not (assessed.recorded_restriction or assessed.evidence_gap
                           or assessed.conditions_open), "review_open")
        roster = tuple(s.slot for s in context.selection)
        p01._need(context.case == request.case and roster == request.roster,
                  "request_scope")
        p01._need(all(type(v) is tuple and len(v) == len(roster)
                      for v in (expected_reviews, reviews)), "review_roster")
        decoded = []
        for slot, old, r in zip(roster, expected_reviews, reviews):
            _review(old, slot, context.case, request.observation)
            decoded.append(_review(r, slot, context.case, request.observation))
            p01._need(old == r and r.row_qualified and r.attribution_qualified,
                      "review_context")
        p01._need(len({r.receipt for r in reviews}) == len(reviews), "review_receipt_alias")
        p01._need(all(k in ("polygon_positive", "boundary", "none")
                      for k in result.relation_kinds), "unsupported_relation")
        # No implicit zero on suppressed/unknown/unsupported relations.
        missing = tuple(rel.slot for rel in request.relations if rel.kind == "none")
        p01._need(all(type(v) is tuple and len(v) == len(missing)
                      for v in (expected_zero, zero)), "zero_roster")
        for slot, old, proof in zip(missing, expected_zero, zero):
            for z in (old, proof):
                p01._need(type(z) is ZeroProof and type(z.slot) is int and z.slot == slot
                          and p01._digest(z.binding) and p01._digest(z.receipt)
                          and z.complete_scope is True and z.no_suppressed is True, "zero_proof")
            ix = roster.index(slot)
            p01._need(proof == old and proof.binding == zero_binding(
                context, request, journal, actual_heads, copies, reviews[ix]), "zero_binding")
        receipts = [r.receipt for r in reviews] + [z.receipt for z in zero]
        p01._need(len(set(receipts)) == len(receipts), "receipt_alias")
        scopes, rows = [], []
        for sel, rel, r, (received, observed) in zip(context.selection, request.relations,
                                                   reviews, decoded):
            state = "verified_no_positive_relation" if rel.kind == "none" else "candidate_rows"
            scopes.append(dict(zip(SCOPE_FIELDS, (SOURCE, sel.slot, sel.role, "complete",
                                                  r.freshness, state))))
            if rel.kind == "none":
                continue
            a, p, s, area_state = _area(rel, r.area_evidence)
            rows.append(dict(zip(ROW_FIELDS, (
                SOURCE, sel.slot, sel.role, "planned_notification",
                "boundary_contact" if rel.kind == "boundary" else "polygon_positive",
                "qualified_fixture_only", "current_property_geometry", received, observed,
                r.observation_kind, a, p, s, area_state, ATTRIBUTION))))
        raw = _payload(scopes, rows)
        payload_sha = hashlib.sha256(raw).hexdigest()
        binding = _hash(b"p05b1-projection", {
            "contract_sha256": CONTRACT_SHA256, "matrix_sha256": combination.MATRIX_SHA256,
            "policy_sha256": hashlib.sha256(policy).hexdigest(),
            "inherited_sha256": hashlib.sha256(inherited).hexdigest(),
            "rubric_sha256": hashlib.sha256(rubric).hexdigest(),
            "context": asdict(context), "request": asdict(request), "journal": asdict(journal),
            "heads": [asdict(h) for h in actual_heads], "copies": [asdict(c) for c in copies],
            "reviews": [asdict(r) for r in reviews], "zero": [asdict(z) for z in zero],
            "payload_sha256": payload_sha})
        return Projection(p01.Result("synthetic_projection_candidate", "ok"), raw,
                          payload_sha, binding)
    except p01._Reject:
        return _unavailable()
