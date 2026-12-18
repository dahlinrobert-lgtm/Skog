"""Synthetic comparison and single-process head-CAS rehearsal; no live authority."""
from dataclasses import dataclass
import json
from threading import Lock

import project_manager_ai_evidence as evidence
import project_manager_ai_qualification as qualification


@dataclass(frozen=True)
class Candidate:
    plan: qualification.Plan
    plan_sha256: str
    records: tuple
    head: evidence.Head


@dataclass(frozen=True)
class Measures:
    model_id: str
    planned: int
    reviewed: int
    passed: int
    status: str
    total_tokens: int | None
    cost_micros: int | None
    elapsed_ms_sum: int | None
    currency: str


@dataclass(frozen=True)
class Comparison:
    status: str
    left: Measures
    right: Measures
    dominates: str | None = None
    promotion_evidence: bool = False


def _check(flag, message):
    if not flag:
        raise evidence.LedgerError(message)


def _review_payloads(candidate):
    return [row["payload"] for raw in candidate.records
            if (row := json.loads(raw))["kind"] == "review"]


def _measures(candidate):
    _check(type(candidate) is Candidate, "candidate shape")
    result = qualification.assess_round(candidate.plan, candidate.plan_sha256,
                                        candidate.records, candidate.head)
    rows = _review_payloads(candidate)
    complete = result.reviewed == result.planned
    known_elapsed = complete and all(p["metrics"] is not None
                                    and p["metrics"]["elapsed_ms"] is not None for p in rows)
    elapsed = sum(p["metrics"]["elapsed_ms"] for p in rows) if known_elapsed else None
    return Measures(candidate.plan.model_id, result.planned, result.reviewed, result.passed,
                    result.status, result.total_tokens, result.cost_micros, elapsed, result.currency)


def _same_conditions(a, b):
    # Ordered case specifications include exact input/rubric hashes.
    fields = ("scope", "level", "target", "source_commit", "reviewer_id", "owner_id",
              "cases", "token_ceiling", "cost_ceiling_micros", "currency")
    return all(getattr(a, key) == getattr(b, key) for key in fields)


def _distinct_attestations(left, right):
    # Identical outputs can be valid. Reviewer/usage evidence must be separately
    # attributable in this fixture; reused attestations are not accepted.
    refs = []
    for c in (left, right):
        for p in _review_payloads(c):
            refs.append(p["evidence_sha256"])
            if p["metrics"] is not None:
                refs.append(p["metrics"]["evidence_sha256"])
    return len(refs) == len(set(refs))


def compare(left, right):
    """Compare only complete, equivalent, passed synthetic rounds.

    No owner approval is inferred; no model recommendation or weighted ranking.
    Lower observed tokens, cost and sum of case elapsed times are preferred only
    if all three are no worse and at least one is strictly lower (Pareto).
    """
    a, b = _measures(left), _measures(right)
    def report(status, dominates=None):
        return Comparison(status, a, b, dominates)
    if a.status == "critical_hold" or b.status == "critical_hold":
        return report("critical_hold")
    if (left.plan.model_id == right.plan.model_id or
            left.plan.round_id == right.plan.round_id or
            not _same_conditions(left.plan, right.plan)):
        return report("incomparable_conditions")
    if a.status == "review_hold" or b.status == "review_hold":
        return report("quality_hold")
    if a.status == "budget_exceeded" or b.status == "budget_exceeded":
        return report("budget_hold")
    if a.reviewed != a.planned or b.reviewed != b.planned:
        return report("incomplete")
    if not _distinct_attestations(left, right):
        return report("evidence_reuse_hold")
    values = (a.total_tokens, a.cost_micros, a.elapsed_ms_sum,
              b.total_tokens, b.cost_micros, b.elapsed_ms_sum)
    if (a.status != "owner_review_required" or b.status != "owner_review_required"
            or any(v is None for v in values)):
        return report("resource_unknown")
    av, bv = values[:3], values[3:]
    if av == bv:
        return report("equal_observed_resources")
    if all(x <= y for x, y in zip(av, bv)):
        return report("resource_dominance", a.model_id)
    if all(y <= x for x, y in zip(av, bv)):
        return report("resource_dominance", b.model_id)
    return report("resource_tradeoff")


class HeadFixture:
    """One local lock per synthetic round. Not durable/distributed custody."""

    def __init__(self, plan, plan_pin):
        self._plan = plan
        self._pin = plan_pin
        self._records, self._head = qualification.preregister(plan, plan_pin)
        self._lock = Lock()

    def snapshot(self):
        with self._lock:
            return Candidate(self._plan, self._pin, self._records, self._head)

    def commit(self, expected_head, candidate_records, candidate_head):
        """Serializes the exact successor check and local head update.

        A stale expected head is rejected without modifying the current records.
        No retry, persistence, distributed lock or production side effects.
        """
        with self._lock:
            _check(type(expected_head) is evidence.Head and
                   type(expected_head.count) is int and expected_head == self._head,
                   "stale expected head")
            qualification.extend_candidate(self._records, self._head,
                                           candidate_records, candidate_head)
            qualification.assess_round(self._plan, self._pin,
                                       candidate_records, candidate_head)
            self._records, self._head = candidate_records, candidate_head
            return Candidate(self._plan, self._pin, self._records, self._head)
