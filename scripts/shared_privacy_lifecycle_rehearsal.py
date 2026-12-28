"""P0.3a: immutable synthetic privacy lifecycle fence, not storage or a grant.

The independently provided state and action are fixture expectations, not an
authenticated current head or a legal decision. No file/network/clock I/O.
"""
from dataclasses import dataclass, replace
import re

from scripts import shared_field_privacy_rehearsal as p01

# Raw and log are deliberately not admitted in this rehearsal. All lanes are
# tested as possible resurrection surfaces, not as approved storage locations.
LANES = ("normalized", "index", "derived", "cache", "export", "backup")
DENIED_LANES = ("raw", "log")
ALIAS = re.compile(r"synthetic-[a-z0-9-]{1,48}")
ACTIONS = ("correct", "restrict", "erase", "retention_expiry")
OBSERVATIONS = ("BASELINE", "OBSERVED", "QUARANTINED_INCOMPLETE", "REPLAY",
                "HOLD_SOURCE", "HOLD_INVALID", "HOLD_RUN_CONFLICT",
                "HOLD_STALE_REVISION", "HOLD_LATE_OBSERVATION")


@dataclass(frozen=True)
class Target:
    use: p01.UseKey
    alias: str


@dataclass(frozen=True)
class Fence:
    target: Target
    generation: int
    status: str
    lane_digests: tuple
    decision_receipt: str
    effective_tick: int
    retention_until_tick: int
    review_until_tick: int
    preservation_required: bool


@dataclass(frozen=True)
class Action:
    target: Target
    prior_generation: int
    next_generation: int
    prior_receipt: str
    decision_receipt: str
    kind: str
    decided_tick: int
    valid_until_tick: int
    replacement_digests: tuple = ()


@dataclass(frozen=True)
class Copy:
    target: Target
    generation: int
    lane: str
    digest: str


@dataclass(frozen=True)
class Outcome:
    gate: p01.Result
    state: Fence | None = None
    fixture_copy_consistent: bool = False


def _target(index, target):
    p01._need(type(target) is Target and type(target.use) is p01.UseKey
              and type(target.alias) is str and ALIAS.fullmatch(target.alias)
              is not None, "target_shape")
    k = target.use
    p01._need(all(p01._token(getattr(k, n)) for n in p01.KEYS), "use_key_shape")
    p01._need(k.product_version == p01.FIXTURE_VERSION
              and k.operation == "persist"
              and k.recipient_or_surface == p01.FIXTURE_SURFACE, "fixture_context_only")
    located = index.get((k.source_id, k.view, k.field_path))
    p01._need(located is not None, "unknown_field")
    p01._need(k.purpose_id == p01.CLASSES[located[0]][0], "purpose_mismatch")


def _lane_digests(pairs):
    p01._need(type(pairs) is tuple and len(pairs) == len(LANES), "lane_coverage")
    for lane, pair in zip(LANES, pairs):
        p01._need(type(pair) is tuple and len(pair) == 2 and type(pair[0]) is str
                  and pair[0] == lane and p01._digest(pair[1]), "lane_digest")
    p01._need(len({pair[1] for pair in pairs}) == len(LANES), "lane_digest_alias")


def _fence(index, state):
    p01._need(type(state) is Fence, "fence_shape")
    _target(index, state.target)
    p01._need(p01._tick(state.generation) and state.generation > 0
              and p01._digest(state.decision_receipt)
              and type(state.status) is str and state.status in ("active", "restricted", "erased")
              and type(state.preservation_required) is bool, "fence_fields")
    p01._need(all(p01._tick(v) for v in (state.effective_tick,
                  state.retention_until_tick, state.review_until_tick)), "fence_time")
    # Restriction/erasure may occur after the old retention deadline.
    if state.status == "active":
        p01._need(state.effective_tick < min(state.retention_until_tick,
                                             state.review_until_tick), "active_time")
        _lane_digests(state.lane_digests)
        p01._need(state.decision_receipt not in dict(state.lane_digests).values(),
                  "receipt_alias")
    else:
        p01._need(type(state.lane_digests) is tuple and not state.lane_digests,
                  "suppressed_has_projection")
    p01._need(not (state.status == "erased" and state.preservation_required),
              "preservation_conflict")


def _current(policy, inherited, expected, actual, as_of):
    index = p01._index(policy, inherited)
    _fence(index, expected)
    _fence(index, actual)
    p01._need(actual == expected, "current_fence_mismatch")
    p01._need(p01._tick(as_of) and actual.effective_tick <= as_of, "current_time")
    return index


def _action(index, state, action, as_of):
    p01._need(type(action) is Action, "action_shape")
    _target(index, action.target)
    p01._need(action.target == state.target, "action_scope")
    p01._need(p01._tick(action.prior_generation) and p01._tick(action.next_generation)
              and action.prior_generation == state.generation
              and action.next_generation == state.generation + 1
              and type(action.prior_receipt) is str
              and action.prior_receipt == state.decision_receipt,
              "action_generation")
    p01._need(p01._digest(action.decision_receipt)
              and action.decision_receipt != state.decision_receipt
              and action.decision_receipt not in dict(state.lane_digests).values(),
              "action_receipt")
    p01._need(type(action.kind) is str and action.kind in ACTIONS, "action_kind")
    p01._need(p01._tick(action.decided_tick) and p01._tick(action.valid_until_tick)
              and state.effective_tick < action.decided_tick <= as_of < action.valid_until_tick,
              "action_time")
    p01._need(state.status != "erased", "erasure_terminal")
    if action.kind == "correct":
        # No return from restricted to active, no implicit extension of either clock.
        p01._need(state.status == "active" and as_of < min(state.retention_until_tick,
                                                        state.review_until_tick),
                  "correction_not_current")
        _lane_digests(action.replacement_digests)
        p01._need(not set(dict(state.lane_digests).values()).intersection(
                     dict(action.replacement_digests).values())
                  and action.decision_receipt not in dict(action.replacement_digests).values()
                  and state.decision_receipt not in dict(action.replacement_digests).values(),
                  "replacement_not_fresh")
    else:
        p01._need(type(action.replacement_digests) is tuple and not action.replacement_digests,
                  "unexpected_replacement")
    if action.kind == "erase":
        p01._need(not state.preservation_required, "preservation_conflict")
    if action.kind == "retention_expiry":
        p01._need(state.status == "active" and action.decided_tick >= state.retention_until_tick,
                  "expiry_not_due")


def propose(policy, inherited, expected_state, actual_state, expected_action, candidate, as_of):
    """Propose a new fictitious fence only, never delete data or change history."""
    try:
        index = _current(policy, inherited, expected_state, actual_state, as_of)
        _action(index, actual_state, expected_action, as_of)
        _action(index, actual_state, candidate, as_of)
        p01._need(candidate == expected_action, "current_action_mismatch")
        status = {"correct": "active", "restrict": "restricted", "erase": "erased",
                  "retention_expiry": "restricted"}[candidate.kind]
        next_state = replace(actual_state, generation=candidate.next_generation,
                             status=status, lane_digests=candidate.replacement_digests,
                             decision_receipt=candidate.decision_receipt,
                             effective_tick=candidate.decided_tick)
        _fence(index, next_state)
        return Outcome(p01.Result("synthetic_fence_proposed", "ok"), next_state)
    except p01._Reject as err:
        # No unvalidated input is returned on failure.
        return Outcome(p01.Result("unverified", str(err)))


def check_copy(policy, inherited, expected_state, actual_state, candidate, as_of):
    """Check exact future projection/restore metadata against current fixture.

    A digest consistency result does not authorize actual disclosure, restore,
    storage or claim that old bytes have been physically removed.
    """
    try:
        index = _current(policy, inherited, expected_state, actual_state, as_of)
        p01._need(type(candidate) is Copy, "copy_shape")
        _target(index, candidate.target)
        p01._need(candidate.target == actual_state.target, "copy_scope")
        p01._need(type(candidate.lane) is str and candidate.lane in LANES,
                  "lane_not_admitted")
        p01._need(actual_state.status == "active", "fence_suppressed")
        p01._need(as_of < min(actual_state.retention_until_tick,
                             actual_state.review_until_tick), "retention_or_review_expired")
        p01._need(p01._tick(candidate.generation)
                  and candidate.generation == actual_state.generation, "copy_generation")
        p01._need(p01._digest(candidate.digest)
                  and candidate.digest == dict(actual_state.lane_digests)[candidate.lane],
                  "copy_digest")
        return Outcome(p01.Result("synthetic_copy_metadata_consistent", "ok"),
                       fixture_copy_consistent=True)
    except p01._Reject as err:
        return Outcome(p01.Result("unverified", str(err)))


def observe(policy, inherited, expected_state, actual_state, observation_code, as_of):
    """Source continuity status cannot become a privacy decision."""
    try:
        _current(policy, inherited, expected_state, actual_state, as_of)
        p01._need(type(observation_code) is str and observation_code in OBSERVATIONS,
                  "unknown_observation_code")
        return Outcome(p01.Result("synthetic_source_observation_no_fence_change", "ok"),
                       actual_state)
    except p01._Reject as err:
        return Outcome(p01.Result("unverified", str(err)))
