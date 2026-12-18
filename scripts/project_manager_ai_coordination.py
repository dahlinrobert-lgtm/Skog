"""Bounded offline coordination fixture. No dispatch, persistence or real authority."""
from dataclasses import dataclass
from threading import Lock

import project_manager_ai_routing as routing
from project_manager_ai_routing import (
    ApprovalFixture, BudgetFixture, Decision, Settlement, Task,
    _amount, _check, _currency, _hash, _ident, _sha, task_sha256,
)

MAX_NODES = 32


@dataclass(frozen=True)
class Dependency:
    task_id: str
    output_sha256: str


@dataclass(frozen=True)
class BoundInput:
    base_sha256: str
    dependencies: tuple[Dependency, ...]


def bound_input_sha256(base_sha256, dependencies):
    _check(_sha(base_sha256) and type(dependencies) is tuple
           and len(dependencies) <= MAX_NODES and all(
               type(d) is Dependency and _ident(d.task_id) and _sha(d.output_sha256)
               for d in dependencies)
           and len({d.task_id for d in dependencies}) == len(dependencies),
           "dependency schema")
    return _hash(BoundInput(base_sha256, dependencies))


@dataclass(frozen=True)
class Node:
    task: Task
    base_sha256: str
    dependencies: tuple[Dependency, ...]
    expected_output_sha256: str
    approval_sha256: str


@dataclass(frozen=True)
class Plan:
    round_id: str
    owner_id: str
    source_commit: str
    token_limit: int
    cost_limit_micros: int
    currency: str
    nodes: tuple[Node, ...]


@dataclass(frozen=True)
class PlanApproval:
    owner_id: str
    plan_sha256: str
    approved: bool


@dataclass(frozen=True)
class Handoff:
    plan_sha256: str
    task_id: str
    approval_sha256: str
    settlement_evidence_sha256: str
    output_sha256: str
    reviewer_id: str
    independent: bool


@dataclass(frozen=True)
class Incident:
    plan_sha256: str
    task_id: str
    reporter_id: str
    evidence_sha256: str


@dataclass(frozen=True)
class Snapshot:
    plan_sha256: str
    status: str
    budget: routing.BudgetSnapshot
    handoffs: tuple[Handoff, ...]
    incidents: tuple[Incident, ...]
    settlement_statuses: tuple
    execution_allowed: bool = False
    promotion_evidence: bool = False


def approval_sha256(approval):
    _check(type(approval) is ApprovalFixture, "routing approval schema")
    return _hash(approval)


def plan_sha256(plan):
    _check(type(plan) is Plan and _ident(plan.round_id) and _ident(plan.owner_id)
           and _amount(plan.token_limit) and _amount(plan.cost_limit_micros)
           and _currency(plan.currency) and type(plan.nodes) is tuple
           and 1 <= len(plan.nodes) <= MAX_NODES, "coordination plan schema")
    outputs, inputs, approvals = {}, set(), set()
    for node in plan.nodes:
        _check(type(node) is Node, "node schema")
        t = node.task
        task_sha256(t)
        _check(t.task_id not in outputs and t.input_sha256 not in inputs
               and _sha(node.expected_output_sha256) and _sha(node.approval_sha256)
               and node.approval_sha256 not in approvals
               and t.data_class == "synthetic" and t.input_cleared is True
               and t.source_commit == plan.source_commit and t.currency == plan.currency
               and t.reviewer_id != plan.owner_id,
               "node pin or scope")
        _check(t.input_sha256 == bound_input_sha256(node.base_sha256, node.dependencies),
               "bound input mismatch")
        _check(all(outputs.get(d.task_id) == d.output_sha256 for d in node.dependencies),
               "dependency must refer to exact prior output")
        outputs[t.task_id] = node.expected_output_sha256
        inputs.add(t.input_sha256)
        approvals.add(node.approval_sha256)
    return _hash(plan)


class CoordinationFixture:
    """One local lock and one budget for the entire preregistered graph."""

    def __init__(self, plan, approval):
        pin = plan_sha256(plan)
        _check(type(approval) is PlanApproval and approval.owner_id == plan.owner_id
               and approval.plan_sha256 == pin and approval.approved is True,
               "coordination owner binding")
        self._plan, self._pin = plan, pin
        self._nodes = {n.task.task_id: n for n in plan.nodes}
        self._budget = BudgetFixture(plan.token_limit, plan.cost_limit_micros, plan.currency)
        self._handoffs, self._statuses, self._incidents = {}, {}, {}
        self._lock = Lock()

    def _held(self):
        return bool(self._incidents) or self._budget.snapshot().hold

    def reserve(self, task_id, left, right, grant, approval=None):
        with self._lock:
            _check(_ident(task_id) and task_id in self._nodes, "unplanned task")
            if self._held():
                return Decision("global_hold")
            node = self._nodes[task_id]
            if any(d.task_id not in self._handoffs or
                   self._handoffs[d.task_id].output_sha256 != d.output_sha256
                   for d in node.dependencies):
                return Decision("dependency_hold")
            if (type(approval) is not ApprovalFixture or approval.owner_id != self._plan.owner_id
                    or approval_sha256(approval) != node.approval_sha256):
                return Decision("plan_approval_hold")
            return self._budget.reserve(node.task, left, right, grant, approval)

    def settle(self, settlement):
        # Even during a hold, retain actual reviewed consumption of reserved work.
        with self._lock:
            decision = self._budget.settle(settlement)
            self._statuses[settlement.task_id] = decision.status
            return decision

    def handoff(self, h):
        _check(type(h) is Handoff and _sha(h.plan_sha256) and _ident(h.task_id)
               and _sha(h.approval_sha256) and _sha(h.settlement_evidence_sha256)
               and _sha(h.output_sha256) and _ident(h.reviewer_id)
               and h.independent is True, "handoff schema")
        with self._lock:
            node = self._nodes.get(h.task_id)
            _check(node is not None and h.plan_sha256 == self._pin
                   and h.task_id not in self._handoffs, "handoff binding or replay")
            if self._held():
                return Decision("global_hold")
            b = self._budget.snapshot()
            s = next((s for s in b.settlements if s.task_id == h.task_id), None)
            _check(s is not None and self._statuses.get(h.task_id) == "synthetic_settled"
                   and h.approval_sha256 == s.approval_sha256 == node.approval_sha256
                   and h.settlement_evidence_sha256 == s.evidence_sha256
                   and h.reviewer_id == s.reviewer_id == node.task.reviewer_id,
                   "handoff review binding")
            if h.output_sha256 != node.expected_output_sha256:
                # A bound reviewer reports an unexpected output: retain and latch.
                self._incidents[h.task_id] = Incident(
                    self._pin, h.task_id, h.reviewer_id, _hash(h))
                return Decision("output_hold")
            self._handoffs[h.task_id] = h
            return Decision("synthetic_handoff")

    def incident(self, incident):
        i = incident
        _check(type(i) is Incident and _sha(i.plan_sha256) and _ident(i.task_id)
               and _ident(i.reporter_id) and _sha(i.evidence_sha256), "incident schema")
        with self._lock:
            node = self._nodes.get(i.task_id)
            _check(node is not None and i.plan_sha256 == self._pin
                   and i.reporter_id in (self._plan.owner_id, node.task.reviewer_id)
                   and i.task_id not in self._incidents
                   and all(x.evidence_sha256 != i.evidence_sha256 for x in self._incidents.values())
                   and any(r.task.task_id == i.task_id for r in self._budget.snapshot().reservations),
                   "incident binding or replay")
            self._incidents[i.task_id] = i
            return Decision("global_hold")

    def snapshot(self):
        with self._lock:
            b = self._budget.snapshot()
            if b.hold or self._incidents:
                status = "global_hold"
            elif "review_hold" in self._statuses.values():
                status = "review_hold"
            elif len(self._handoffs) == len(self._nodes):
                status = "synthetic_complete"
            else:
                status = "incomplete"
            return Snapshot(self._pin, status, b, tuple(self._handoffs.values()),
                            tuple(self._incidents.values()), tuple(self._statuses.items()))
