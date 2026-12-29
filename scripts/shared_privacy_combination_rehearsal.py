"""P0.4b bounded, invented relation/composition diagnostics; never an authority.

Inputs are synthetic assertions, not a geometry engine or evaluated records.
No I/O, actual queries, release, storage, trusted clocks, or legal judgment.
"""
from dataclasses import dataclass, replace
import hashlib

from scripts import shared_field_privacy_rehearsal as p01
from scripts import shared_privacy_assessment_journal_rehearsal as journal
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle

MATRIX_SHA256 = "3e1ae155718fa03ca6ea69306b04311166540d96b9a54dc4dfad1cde28c5e90d"
HARVEST, PROPERTY = p01.PROFILES[1:]
USES = tuple(p01.UseKey(source, p01.FIXTURE_VERSION, p01.FIXTURE_GROUP_VIEW,
                       field, p01.CLASSES["location_linkage"][0], "derive",
                       p01.FIXTURE_SURFACE)
             for source, field in ((HARVEST, "geometry"), (PROPERTY, "property_geometry")))
SCOPE = journal.Scope(USES, journal.COMBINATION_PURPOSE)
# Deliberately artificial fixed roster. No real anonymity threshold.
COHORT_SIZE = 8
MIN_FIXTURE_GROUP = 3
FULL_MASK = (1 << COHORT_SIZE) - 1
ALIASES = ("synthetic-harvest", "synthetic-property")
BLOCKED = {"J03": "diary_parcel_link_deferred",
           "J04": "independent_layers_no_event_link",
           "J05": "actual_signal_unqualified",
           "J06": "cross_source_composition_deferred",
           "J07": "raw_property_export_restricted"}


@dataclass(frozen=True)
class Relation:
    slot: int  # invented ordinal, not property identity
    kind: str  # asserted geometric relationship
    overlap: int  # artificial area units
    source_area: int
    parcel_area: int


@dataclass(frozen=True)
class Request:
    case: str
    scope: journal.Scope
    versions: tuple
    coverage: tuple  # independent source status
    observation: str
    date_role: str
    crs_verified: bool
    geometry_valid: bool
    roster: tuple
    relations: tuple
    projection: str


@dataclass(frozen=True)
class Result:
    gate: p01.Result
    relation_kinds: tuple = ()
    # No parcel/source IDs, raw geometry, areas, counts or receipts echoed.
    historical_owner_inferred: bool = False
    action_inferred: bool = False
    absence_inferred: bool = False
    alert_inferred: bool = False


def _check_matrix(raw):
    p01._need(type(raw) is bytes and 0 < len(raw) <= p01.MAX_BYTES
              and hashlib.sha256(raw).hexdigest() == MATRIX_SHA256, "matrix_pin")


def _request(r):
    p01._need(type(r) is Request and type(r.case) is str, "request_shape")
    p01._need(r.case in ("J01", "J02"), BLOCKED.get(r.case, "unknown_case"))
    p01._need(type(r.scope) is journal.Scope and r.scope == SCOPE, "exact_combination_scope")
    p01._need(type(r.versions) is tuple and len(r.versions) == 2
              and all(type(v) is str and lifecycle.ALIAS.fullmatch(v) for v in r.versions),
              "fixture_versions")
    p01._need(type(r.coverage) is tuple and len(r.coverage) == 2
              and all(type(v) is str and v in ("complete", "partial", "failed", "stale", "unknown")
                      for v in r.coverage), "source_coverage")
    p01._need(type(r.observation) is str and r.observation in lifecycle.OBSERVATIONS,
              "observation_status")
    p01._need(type(r.date_role) is str and r.date_role == (
        "notification_received" if r.case == "J01" else "historical_observed_current_geometry"),
        "date_role")
    p01._need(r.projection == "relation_metadata_only" and type(r.projection) is str,
              "projection_scope")
    p01._need(type(r.crs_verified) is bool and type(r.geometry_valid) is bool,
              "geometry_quality_shape")
    p01._need(type(r.roster) is tuple and 1 <= len(r.roster) <= 8
              and all(type(i) is int and 0 <= i < 8 for i in r.roster)
              and tuple(sorted(set(r.roster))) == r.roster, "selected_roster")
    p01._need(type(r.relations) is tuple and len(r.relations) == len(r.roster),
              "relation_coverage")
    for slot, rel in zip(r.roster, r.relations):
        p01._need(type(rel) is Relation and type(rel.slot) is int and rel.slot == slot,
                  "relation_roster")
        p01._need(type(rel.kind) is str and rel.kind in
                  ("polygon_positive", "boundary", "point", "line", "near", "none", "unknown"),
                  "relation_kind")
        p01._need(all(type(n) is int and 0 <= n <= 1_000_000 for n in
                       (rel.overlap, rel.source_area, rel.parcel_area)), "area_shape")
        if rel.kind == "polygon_positive":
            p01._need(0 < rel.overlap <= min(rel.source_area, rel.parcel_area), "positive_area")
        else:
            p01._need(rel.overlap == 0, "nonpolygon_area")


def inspect(matrix, policy, inherited, rubric, expected, candidate,
            expected_journal, candidate_journal, expected_heads, actual_heads,
            copies, tick):
    """Check current asserted relationship metadata; HOLD even on positive form.

    P0.2b journal and P0.3a fences reused, no synthetic receipt upgrades scope.
    This pure seam is not the independent durable P0.3c recheck.
    """
    try:
        _check_matrix(matrix)
        _request(expected)
        _request(candidate)
        p01._need(expected == candidate, "current_request_mismatch")
        j = journal.review_journal(policy, inherited, rubric,
                                   expected_journal, candidate_journal, tick)
        p01._need(j.gate.classification == "synthetic_journal_metadata_consistent",
                  "journal_unverified")
        p01._need(candidate_journal.scope == candidate.scope, "journal_scope")
        p01._need(not j.recorded_restriction, "recorded_binding_restriction")
        # A qualitative finding does not automatically veto a fixture diagnostic.
        # Missing evidence remains a HOLD; no diagnostic can be a real release.
        p01._need(all(type(x) is tuple and len(x) == 2 for x in
                      (expected_heads, actual_heads, copies)), "copy_roster")
        for use, alias, prior, current, copy in zip(USES, ALIASES, expected_heads,
                                                    actual_heads, copies):
            target = lifecycle.Target(replace(use, operation="persist"), alias)
            p01._need(type(prior) is lifecycle.Fence and prior.target == target
                      and type(current) is lifecycle.Fence and current.target == target
                      and type(copy) is lifecycle.Copy and copy.lane == "derived",
                      "copy_scope")
            outcome = lifecycle.check_copy(policy, inherited, prior, current, copy, tick)
            p01._need(outcome.fixture_copy_consistent, "current_copy_unverified")
        if (candidate.coverage != ("complete", "complete")
                or candidate.observation not in ("BASELINE", "OBSERVED", "REPLAY")
                or not candidate.crs_verified or not candidate.geometry_valid):
            return Result(p01.Result("synthetic_relation_abstained", "incomplete_or_unverified"))
        # Preserve every qualified relation in declared order; no winner.
        # An unknown relation must not be rewritten into an empty result.
        kinds = tuple(rel.kind for rel in candidate.relations)
        if "unknown" in kinds:
            return Result(p01.Result("synthetic_relation_abstained", "unknown_relation"))
        return Result(p01.Result("synthetic_relation_metadata_consistent", "ok"), kinds)
    except p01._Reject as err:
        return Result(p01.Result("unverified", str(err)))


@dataclass(frozen=True)
class Cohort:
    mask: int
    head: str
    compartment: str = "synthetic-fixed-compartment"
    surface: str = p01.FIXTURE_SURFACE


@dataclass(frozen=True)
class History:
    # Single immutable selection across sessions/head changes, not a durable store.
    selection: Cohort | None = None


@dataclass(frozen=True)
class Composition:
    gate: p01.Result
    history: History | None = None
    replay: bool = False


def _cohort(q):
    p01._need(type(q) is Cohort and type(q.mask) is int and 0 < q.mask < FULL_MASK
              and p01._digest(q.head) and q.compartment == "synthetic-fixed-compartment"
              and q.surface == p01.FIXTURE_SURFACE, "cohort_scope")
    n = q.mask.bit_count()
    p01._need(MIN_FIXTURE_GROUP <= n <= COHORT_SIZE - MIN_FIXTURE_GROUP, "small_group_or_complement")


def composition(matrix, expected_history, actual_history, expected_query, query, expected_head):
    """Negative cumulative-risk rehearsal. No counts/results are released.

    One fixed cohort per fixture compartment; exact replay only. No resets on
    filters, sessions or new heads. Both histories rolled back together cannot
    be detected by equality. Not an anonymization algorithm.
    """
    try:
        _check_matrix(matrix)
        for h in (expected_history, actual_history):
            p01._need(type(h) is History, "history_shape")
            if h.selection is not None:
                _cohort(h.selection)
        p01._need(expected_history == actual_history, "current_history_mismatch")
        _cohort(expected_query)
        _cohort(query)
        p01._need(expected_query == query and p01._digest(expected_head)
                  and query.head == expected_head, "current_query_or_head")
        if actual_history.selection is not None:
            p01._need(query == actual_history.selection, "composition_repeated_or_changed")
            return Composition(p01.Result("synthetic_composition_replay", "ok"),
                               actual_history, True)
        return Composition(p01.Result("synthetic_composition_shape_consistent", "ok"),
                           History(query))
    except p01._Reject as err:
        return Composition(p01.Result("unverified", str(err)))


def generic_signal(matrix, kind, pixels_requested):
    """J05 generic metadata only; never infer change or no change."""
    try:
        _check_matrix(matrix)
        p01._need(type(kind) is str and kind in ("invented_signal", "unknown")
                  and pixels_requested is False, "actual_signal_unqualified")
        return Result(p01.Result("synthetic_signal_abstained", "no_actual_evidence"))
    except p01._Reject as err:
        return Result(p01.Result("unverified", str(err)))
