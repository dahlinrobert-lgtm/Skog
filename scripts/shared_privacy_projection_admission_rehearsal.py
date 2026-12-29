"""P0.5b.2 synthetic receiver: exact prior projection + full graph check.

Trusted disposable SQLite pair only, cooperating writers, no actual source,
identity, public response, renderer, cache, storage or external publish.
The expected metadata is caller-held, not authenticated or monotonic.
"""
from dataclasses import dataclass, replace
import hashlib
import sqlite3

from scripts import shared_privacy_customer_projection_rehearsal as projection
from scripts import shared_privacy_checkpoint_graph_rehearsal as graph
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle
from scripts import shared_privacy_assessment_journal_rehearsal as assessment
from scripts import shared_privacy_combination_rehearsal as combination
from scripts import shared_field_privacy_rehearsal as p01

MAX_PAYLOAD = 16384  # invented bounded fixture, not a production wire limit
OUTPUT_ALIAS = "synthetic-customer-projection"


@dataclass(frozen=True)
class Documents:
    contract: bytes
    matrix: bytes
    policy: bytes
    inherited: bytes
    rubric: bytes


@dataclass(frozen=True)
class Evidence:
    # Independent trusted fixture expectation, not derived from delivery.
    context: projection.Context
    request: combination.Request
    journal: assessment.Journal
    input_heads: tuple
    input_copies: tuple
    reviews: tuple
    zero: tuple


@dataclass(frozen=True)
class Delivery:
    payload: bytes
    sha256: str
    binding: str
    lane: str = "fresh"  # cache/backup not qualified in this rehearsal


@dataclass(frozen=True)
class AdmissionTicket:
    graph_pin: str
    head_pin: str
    copy_tickets: tuple
    payload_sha256: str
    binding: str
    staged_tick: int


@dataclass(frozen=True)
class Outcome:
    gate: p01.Result
    ticket: AdmissionTicket | None = None
    # True only for a momentary metadata recheck under fixture locks.
    fixture_rechecked: bool = False


def fixture_graph():
    """Exact 3-node synthetic roster; no real dependency discovery."""
    targets = tuple(lifecycle.Target(replace(use, operation="persist"), alias)
                    for use, alias in zip(combination.USES, combination.ALIASES))
    output = lifecycle.Target(targets[0].use, OUTPUT_ALIAS)
    return graph.Graph((*targets, output), ((0, 2), (1, 2)))


def _require(condition):
    if not condition:
        raise graph.Hold("admission unavailable")


def _expected(docs, evidence, current, delivery, now, confirmation):
    _require(confirmation is True and type(docs) is Documents
             and type(evidence) is Evidence and type(delivery) is Delivery)
    _require(type(current) is projection.Context and
             type(evidence.context) is projection.Context and p01._tick(now)
             and p01._tick(evidence.context.tick) and evidence.context.tick <= now)
    # Current independent context is checked, not inferred from a staged
    # delivery or a cached ticket. A logout/revocation has no current context.
    projection._context(current)
    _require(current == replace(evidence.context, tick=now))
    _require(type(delivery.payload) is bytes and 0 < len(delivery.payload) <= MAX_PAYLOAD
             and p01._digest(delivery.sha256) and p01._digest(delivery.binding)
             and type(delivery.lane) is str and delivery.lane == "fresh")
    # Recompute from independent fixture evidence. No arbitrary JSON parsing,
    # no trust in sender-supplied digest or optimistic decision.
    p = projection.project(docs.contract, docs.matrix, docs.policy, docs.inherited,
                           docs.rubric, evidence.context, evidence.context,
                           evidence.request, evidence.request, evidence.journal,
                           evidence.journal, evidence.input_heads, evidence.input_heads,
                           evidence.input_copies, evidence.reviews, evidence.reviews,
                           evidence.zero, evidence.zero)
    _require(p.gate.classification == "synthetic_projection_candidate"
             and p.candidate_bytes == delivery.payload
             and p.candidate_sha256 == delivery.sha256
             and p.candidate_binding == delivery.binding
             and hashlib.sha256(delivery.payload).hexdigest() == delivery.sha256)
    # Original projection retains its original observation/review tick; a
    # later check must independently re-evaluate the journal at *now*.
    assessed = assessment.review_journal(docs.policy, docs.inherited, docs.rubric,
                                        evidence.journal, evidence.journal, now)
    _require(assessed.gate.classification == "synthetic_journal_metadata_consistent"
             and not (assessed.recorded_restriction or assessed.evidence_gap
                      or assessed.conditions_open))


def _ticket_shape(t):
    _require(type(t) is AdmissionTicket and p01._digest(t.graph_pin)
             and p01._digest(t.head_pin) and p01._digest(t.payload_sha256)
             and p01._digest(t.binding) and p01._tick(t.staged_tick)
             and type(t.copy_tickets) is tuple and len(t.copy_tickets) == 3)
    for item in t.copy_tickets:
        _require(type(item) is graph.Ticket and p01._digest(item.graph_pin)
                 and p01._digest(item.head_pin) and p01._tick(item.staged_tick)
                 and type(item.copy) is lifecycle.Copy and p01._tick(item.copy.generation)
                 and type(item.copy.target) is lifecycle.Target and
                 type(item.copy.lane) is str and p01._digest(item.copy.digest))


def _locked(primary, custody, docs, evidence, current, delivery, expected_graph,
            expected_heads, output_copy, now, confirmation, expected_ticket=None,
            candidate_ticket=None, staging=False):
    _expected(docs, evidence, current, delivery, now, confirmation)
    _require(type(expected_graph) is graph.Graph and expected_graph == fixture_graph()
             and type(expected_heads) is tuple and len(expected_heads) == 3
             and expected_heads[:2] == evidence.input_heads
             and type(output_copy) is lifecycle.Copy
             and output_copy.target == expected_graph.targets[2]
             and output_copy.lane == "derived" and output_copy.digest == delivery.binding)
    # Independent output fence has derived digest = exact projection binding,
    # which was computed from two input heads, not its own head (no cycle).
    copies = (*evidence.input_copies, output_copy)
    _require(len(copies) == 3 and all(type(c) is lifecycle.Copy and c.lane == "derived"
                                     and c.target == t
                                     for c, t in zip(copies, expected_graph.targets)))
    gp, raw, hp = graph._vector(docs.policy, docs.inherited, expected_graph,
                                expected_heads, now)
    start = evidence.context.tick
    ticket = AdmissionTicket(gp, hp, tuple(graph.Ticket(gp, hp, c, start) for c in copies),
                             delivery.sha256, delivery.binding, start)
    if staging:
        _require(now == start and expected_ticket is None and candidate_ticket is None)
    else:
        _ticket_shape(expected_ticket)
        _ticket_shape(candidate_ticket)
        _require(expected_ticket == ticket == candidate_ticket)

    # Reuse P0.3c's custody-first, primary-second pair reservation and exact
    # vector readers; check all three copies within ONE reservation. Do not
    # chain separate per-copy public stage/recheck transactions.
    def operation(c, p):
        _require(graph._custody(c, gp) == (hp, None, None))
        graph._primary(p, gp, raw)
        for i, copy in enumerate(copies):
            for j, upstream in enumerate(expected_heads):
                if j != i and i in graph._reachable(expected_graph, j):
                    _require(upstream.status == "active" and
                             now < min(upstream.retention_until_tick, upstream.review_until_tick))
            result = lifecycle.check_copy(docs.policy, docs.inherited, expected_heads[i],
                                          expected_heads[i], copy, now)
            _require(result.fixture_copy_consistent)
        if staging:
            return Outcome(p01.Result("synthetic_projection_staged", "ok"), ticket)
        return Outcome(p01.Result("synthetic_projection_rechecked", "ok"),
                       fixture_rechecked=True)
    return graph._pair(primary, custody, confirmation, operation)


def _hold():
    # Fixed failure classification, no payload, receipt, row count or reason.
    return Outcome(p01.Result("synthetic_projection_admission_unavailable", "unavailable"))


def stage(primary, custody, docs, evidence, current, delivery, expected_graph,
          expected_heads, output_copy, now, *, confirm_synthetic):
    """Staged ticket only; never returns display bytes or a grant."""
    try:
        return _locked(primary, custody, docs, evidence, current, delivery, expected_graph,
                       expected_heads, output_copy, now, confirm_synthetic, staging=True)
    except (graph.Hold, p01._Reject, sqlite3.Error, OSError):
        return _hold()


def recheck(primary, custody, docs, evidence, current, delivery, expected_graph,
            expected_heads, output_copy, now, expected_ticket, candidate_ticket,
            *, confirm_synthetic):
    """Momentary recheck only; a write after lock release can invalidate it."""
    try:
        return _locked(primary, custody, docs, evidence, current, delivery, expected_graph,
                       expected_heads, output_copy, now, confirm_synthetic,
                       expected_ticket, candidate_ticket)
    except (graph.Hold, p01._Reject, sqlite3.Error, OSError):
        return _hold()
