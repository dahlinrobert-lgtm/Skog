"""Synthetic qualification-round orchestration; never produces real authority."""
from dataclasses import dataclass, asdict
import hashlib
import json
import re

import project_manager_ai_evidence as evidence
from project_manager_ai_responsibility import MIN_CASES

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}")
SHA = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    input_sha256: str
    rubric_sha256: str


@dataclass(frozen=True)
class Plan:
    round_id: str
    model_id: str
    scope: str
    level: int
    target: int
    source_commit: str
    reviewer_id: str
    owner_id: str
    cases: tuple
    token_ceiling: int
    cost_ceiling_micros: int
    currency: str


@dataclass(frozen=True)
class OwnerFixture:
    owner_id: str
    plan_sha256: str
    head: evidence.Head
    target: int
    approved: bool


@dataclass(frozen=True)
class Result:
    status: str
    planned: int
    reviewed: int
    passed: int
    total_tokens: int | None
    cost_micros: int | None
    currency: str
    simulated_ready: bool = False
    promotion_evidence: bool = False


def _check(flag, message):
    if not flag:
        raise evidence.LedgerError(message)


def _ident(s):
    return type(s) is str and ID.fullmatch(s) is not None


def _sha(s):
    return type(s) is str and SHA.fullmatch(s) is not None and s != evidence.ZERO


def _amount(v):
    return type(v) is int and 0 <= v <= 10**15


def _valid_plan(plan):
    _check(type(plan) is Plan, "plan type")
    _check(all(_ident(x) for x in (plan.round_id, plan.model_id, plan.scope,
                                  plan.reviewer_id, plan.owner_id)), "plan identities")
    _check(len({plan.model_id, plan.reviewer_id, plan.owner_id}) == 3,
           "synthetic role separation")
    _check(type(plan.level) is int and type(plan.target) is int
           and 0 <= plan.level < len(MIN_CASES)-1 and plan.target == plan.level+1,
           "one level only")
    _check(type(plan.source_commit) is str and COMMIT.fullmatch(plan.source_commit),
           "source commit")
    _check(type(plan.cases) is tuple and len(plan.cases) == MIN_CASES[plan.target],
           "exact planned case count")
    ids, inputs = set(), set()
    for c in plan.cases:
        _check(type(c) is CaseSpec and _ident(c.case_id) and _sha(c.input_sha256)
               and _sha(c.rubric_sha256), "case specification")
        _check(c.case_id not in ids and c.input_sha256 not in inputs, "duplicate plan case")
        ids.add(c.case_id)
        inputs.add(c.input_sha256)
    _check(_amount(plan.token_ceiling) and _amount(plan.cost_ceiling_micros)
           and type(plan.currency) is str and re.fullmatch(r"[A-Z]{3}", plan.currency),
           "explicit synthetic ceilings")


def plan_sha256(plan):
    _valid_plan(plan)
    raw = json.dumps(asdict(plan), sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def preregister(plan, retained_plan_sha256):
    """Create the exact registration prefix. No dispatch or model invocation."""
    _check(plan_sha256(plan) == retained_plan_sha256, "plan pin mismatch")
    rows, head = (), evidence.EMPTY_HEAD
    for i, c in enumerate(plan.cases, 1):
        p = {"event_id": f"register-{retained_plan_sha256}-{i}", "case_id": c.case_id, "model_id": plan.model_id,
             "scope": plan.scope, "level": plan.level, "case_kind": "synthetic_rehearsal",
             "input_sha256": c.input_sha256, "rubric_sha256": c.rubric_sha256,
             "source_commit": plan.source_commit}
        rows, head = evidence.append(rows, head, "case", p)
    return rows, head


def extend_candidate(retained_records, retained_head, candidate_records, candidate_head):
    """Offline CAS shape: exact single append against a retained prefix.

    This is not a storage transaction; two candidates can pass against the same
    pin. The caller must enforce atomicity and exclusive custody in a future step.
    """
    evidence.verify(retained_records, retained_head)
    evidence.verify(candidate_records, candidate_head)
    _check(len(candidate_records) == len(retained_records)+1
           and candidate_records[:-1] == retained_records, "not exact successor")
    return candidate_head


def assess_round(plan, retained_plan_sha256, records, retained_head, *, owner=None):
    """Read-only assessment against independently retained plan/ledger pins.

    Fixture reviewer/owner identities and flags are not authenticated. No Grant
    or Review is produced; public synthetic fixtures never qualify real models.
    """
    prefix, _ = preregister(plan, retained_plan_sha256)
    summary = evidence.verify(records, retained_head)
    _check(records[:len(prefix)] == prefix, "registration prefix mismatch")
    expected = [c.case_id for c in plan.cases]
    review_rows = []
    for raw in records[len(prefix):]:
        row = json.loads(raw)
        _check(row["kind"] in ("review", "incident"), "unplanned registration")
        if row["kind"] == "review":
            p = row["payload"]
            _check(len(review_rows) < len(expected) and
                   p["case_id"] == expected[len(review_rows)], "review sequence/scope")
            _check(p["reviewer_id"] == plan.reviewer_id, "unplanned reviewer")
            review_rows.append(p)
    tokens, cost = 0, 0
    tokens_known, cost_known, currency_ok = True, True, True
    for p in review_rows:
        m = p["metrics"]
        if m is None or m["input_tokens"] is None or m["output_tokens"] is None:
            tokens_known = False
        else:
            tokens += m["input_tokens"] + m["output_tokens"]
        if m is None or m["cost_micros"] is None:
            cost_known = False
        elif m["currency"] != plan.currency:
            currency_ok = False
        else:
            cost += m["cost_micros"]
    # Partial sums are not presented as full-round consumption.
    complete = len(review_rows) == len(expected)
    total_tokens = tokens if tokens_known and complete else None
    total_cost = cost if cost_known and currency_ok and complete else None
    def result(status, ready=False):
        return Result(status, len(expected), len(review_rows), summary.passed_count,
                      total_tokens, total_cost, plan.currency, ready)
    if summary.critical_hold:
        return result("critical_hold")
    if any(p["outcome"] != "passed" for p in review_rows):
        return result("review_hold")
    if tokens > plan.token_ceiling or cost > plan.cost_ceiling_micros:
        return result("budget_exceeded")
    if not currency_ok or not tokens_known or not cost_known:
        return result("budget_unknown")
    if not complete:
        return result("incomplete")
    if owner is None:
        return result("owner_review_required")
    if (type(owner) is not OwnerFixture or owner.owner_id != plan.owner_id
            or owner.plan_sha256 != retained_plan_sha256 or type(owner.head) is not evidence.Head
            or type(owner.head.count) is not int or owner.head != retained_head
            or type(owner.target) is not int or owner.target != plan.target
            or owner.approved is not True):
        return result("owner_hold")
    return result("synthetic_ready", True)
