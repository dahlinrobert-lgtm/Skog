"""Offline task routing and budget reservation fixture; never dispatches anything."""
from dataclasses import dataclass, asdict
import hashlib
import json
import re
from threading import Lock

import project_manager_ai_comparison as comparison
import project_manager_ai_evidence as evidence
from project_manager_ai_responsibility import Grant, may_propose, valid_grant

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}")
SHA = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
MAX_TASKS = 256


@dataclass(frozen=True)
class Task:
    task_id: str
    scope: str
    capability: str
    data_class: str
    input_sha256: str
    source_commit: str
    reviewer_id: str
    input_cleared: bool
    token_reservation: int
    cost_reservation_micros: int
    currency: str


@dataclass(frozen=True)
class ApprovalFixture:
    owner_id: str
    task_sha256: str
    model_id: str
    left_plan_sha256: str
    left_head: evidence.Head
    right_plan_sha256: str
    right_head: evidence.Head
    approved: bool


@dataclass(frozen=True)
class Reservation:
    task: Task
    model_id: str
    task_sha256: str
    approval_sha256: str


@dataclass(frozen=True)
class Decision:
    status: str
    reservation: Reservation | None = None
    execution_allowed: bool = False


@dataclass(frozen=True)
class Settlement:
    task_id: str
    approval_sha256: str
    reviewer_id: str
    independent: bool
    outcome: str
    tokens: int | None
    cost_micros: int | None
    currency: str
    evidence_sha256: str


@dataclass(frozen=True)
class BudgetSnapshot:
    reservations: tuple
    settlements: tuple
    spent_tokens: int
    spent_cost_micros: int
    held_tokens: int
    held_cost_micros: int
    available_tokens: int
    available_cost_micros: int
    hold: bool


def _check(flag, message):
    if not flag:
        raise evidence.LedgerError(message)


def _ident(x):
    return type(x) is str and ID.fullmatch(x) is not None


def _sha(x):
    return type(x) is str and SHA.fullmatch(x) is not None and x != evidence.ZERO


def _amount(x):
    return type(x) is int and 0 <= x <= 10**15


def _currency(x):
    return type(x) is str and re.fullmatch(r"[A-Z]{3}", x) is not None


def _hash(value):
    return hashlib.sha256(json.dumps(asdict(value), sort_keys=True,
        separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def task_sha256(task):
    _check(type(task) is Task and all(_ident(v) for v in
           (task.task_id, task.scope, task.capability, task.data_class, task.reviewer_id))
           and _sha(task.input_sha256) and type(task.source_commit) is str
           and COMMIT.fullmatch(task.source_commit) and type(task.input_cleared) is bool
           and _amount(task.token_reservation) and _amount(task.cost_reservation_micros)
           and _currency(task.currency), "task schema")
    return _hash(task)


def _head_matches(value, expected):
    return (type(value) is evidence.Head and type(value.count) is int
            and value == expected)


class BudgetFixture:
    """Single-process, trusted-fixture accounting; no durable authority.

    Estimates include candidate and review work. Reservation and settlement are
    serialized in this instance. No API dispatch, automatic release, or recovery.
    """

    def __init__(self, token_limit, cost_limit_micros, currency):
        _check(_amount(token_limit) and _amount(cost_limit_micros) and _currency(currency),
               "budget schema")
        self._tokens, self._cost, self._currency = token_limit, cost_limit_micros, currency
        self._reservations = {}
        self._settlements = {}
        self._spent_tokens = self._spent_cost = 0
        self._hold = False
        self._lock = Lock()

    def _snapshot(self):
        held = [r for key, r in self._reservations.items()
                if key not in self._settlements or not self._known(self._settlements[key])]
        ht = sum(r.task.token_reservation for r in held)
        hc = sum(r.task.cost_reservation_micros for r in held)
        return BudgetSnapshot(tuple(self._reservations.values()), tuple(self._settlements.values()),
            self._spent_tokens, self._spent_cost, ht, hc,
            self._tokens-self._spent_tokens-ht, self._cost-self._spent_cost-hc, self._hold)

    def _known(self, s):
        return s.tokens is not None and s.cost_micros is not None and s.currency == self._currency

    def snapshot(self):
        with self._lock:
            return self._snapshot()

    def reserve(self, task, left, right, grant, approval=None):
        """Recompute a comparison; require separate fixture grant and exact owner approval."""
        pin = task_sha256(task)
        with self._lock:
            if self._hold:
                return Decision("budget_hold")
            if (task.task_id in self._reservations or any(
                    r.task.input_sha256 == task.input_sha256 for r in self._reservations.values())):
                return Decision("duplicate_task")
            if len(self._reservations) >= MAX_TASKS:
                return Decision("capacity_hold")
            if task.data_class != "synthetic" or task.input_cleared is not True:
                return Decision("data_hold")
            if task.currency != self._currency:
                return Decision("currency_hold")
            result = comparison.compare(left, right)
            if result.status == "critical_hold":
                self._hold = True
                return Decision("critical_hold")
            if result.status != "resource_dominance":
                return Decision("comparison_hold")
            selected = left if left.plan.model_id == result.dominates else right
            plan = selected.plan
            if (task.scope != plan.scope or task.source_commit != plan.source_commit
                    or task.reviewer_id != plan.reviewer_id or task.currency != plan.currency
                    or task.reviewer_id == plan.model_id):
                return Decision("scope_or_review_hold")
            if (type(grant) is not Grant or not valid_grant(grant) or grant.level != plan.level
                    or not may_propose(grant, plan.model_id, task.scope, task.capability,
                                       input_cleared=True)):
                return Decision("responsibility_hold")
            if (type(approval) is not ApprovalFixture or approval.owner_id != plan.owner_id
                    or approval.task_sha256 != pin or approval.model_id != plan.model_id
                    or approval.left_plan_sha256 != left.plan_sha256
                    or approval.right_plan_sha256 != right.plan_sha256
                    or not _head_matches(approval.left_head, left.head)
                    or not _head_matches(approval.right_head, right.head)
                    or approval.approved is not True):
                return Decision("owner_hold")
            budget = self._snapshot()
            if (task.token_reservation > budget.available_tokens
                    or task.cost_reservation_micros > budget.available_cost_micros):
                return Decision("insufficient_budget")
            reservation = Reservation(task, plan.model_id, pin, _hash(approval))
            self._reservations[task.task_id] = reservation
            return Decision("synthetic_reserved", reservation)

    def settle(self, settlement):
        """Record a terminal fixture review; unknown usage retains the reservation and holds."""
        s = settlement
        _check(type(s) is Settlement and _ident(s.task_id) and _sha(s.approval_sha256)
               and _ident(s.reviewer_id) and s.independent is True
               and type(s.outcome) is str and s.outcome in ("passed", "failed", "disputed", "critical")
               and (s.tokens is None or _amount(s.tokens))
               and (s.cost_micros is None or _amount(s.cost_micros))
               and _currency(s.currency) and _sha(s.evidence_sha256), "settlement schema")
        with self._lock:
            r = self._reservations.get(s.task_id)
            _check(r is not None and s.task_id not in self._settlements
                   and s.approval_sha256 == r.approval_sha256
                   and s.reviewer_id == r.task.reviewer_id and s.reviewer_id != r.model_id,
                   "settlement binding or replay")
            _check(all(x.evidence_sha256 != s.evidence_sha256 for x in self._settlements.values()),
                   "settlement evidence replay")
            self._settlements[s.task_id] = s
            if self._known(s):
                self._spent_tokens += s.tokens
                self._spent_cost += s.cost_micros
            else:
                self._hold = True
                return Decision("critical_hold" if s.outcome == "critical" else "usage_hold")
            if (s.tokens > r.task.token_reservation or s.cost_micros > r.task.cost_reservation_micros
                    or s.outcome == "critical"):
                self._hold = True
                return Decision("critical_hold" if s.outcome == "critical" else "overrun_hold")
            if s.outcome != "passed":
                return Decision("review_hold")
            return Decision("synthetic_settled")
