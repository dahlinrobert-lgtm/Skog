import hashlib
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_manager_ai_evidence as ledger
from project_manager_ai_responsibility import Grant, MIN_CASES, promotion_eligible
from project_manager_ai_qualification import (
    CaseSpec, Plan, OwnerFixture, assess_round, extend_candidate, plan_sha256, preregister,
)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def fixture(level=0, **overrides):
    cases = tuple(CaseSpec(f"fixture-{i}", digest(f"input-{i}"), digest("rubric"))
                  for i in range(MIN_CASES[level+1]))
    p = Plan("round-1", "fixture/model-v1", "synthetic-docs", level, level+1,
             "a"*40, "fixture/reviewer", "fixture/owner", cases, 1000, 1000, "SEK")
    return replace(p, **overrides)


def metrics(**overrides):
    return dict({"input_tokens":20, "output_tokens":10, "elapsed_ms":100,
                 "cost_micros":5, "currency":"SEK", "evidence_sha256":digest("usage")},
                **overrides)


def add_review(rows, head, plan, n, **overrides):
    p = dict({"event_id":f"review-{n}", "case_id":plan.cases[n].case_id,
              "case_sha256":hashlib.sha256(rows[n]).hexdigest(),
              "reviewer_id":plan.reviewer_id, "independent":True, "outcome":"passed",
              "output_sha256":digest(f"output-{n}"), "evidence_sha256":digest(f"review-{n}"),
              "metrics":metrics()}, **overrides)
    candidate, new_head = ledger.append(rows, head, "review", p)
    assert extend_candidate(rows, head, candidate, new_head) == new_head
    return candidate, new_head


class QualificationTests(unittest.TestCase):
    def setUp(self):
        self.plan = fixture()
        self.pin = plan_sha256(self.plan)
        self.rows, self.head = preregister(self.plan, self.pin)

    def complete(self, **overrides):
        rows, head = self.rows, self.head
        for n in range(len(self.plan.cases)):
            rows, head = add_review(rows, head, self.plan, n, **overrides)
        return rows, head

    def owner(self, retained_head, **kw):
        return replace(OwnerFixture(self.plan.owner_id, self.pin, retained_head,
                                    self.plan.target, True), **kw)

    def assess(self, rows, head, **kw):
        return assess_round(self.plan, self.pin, rows, head, **kw)

    def test_exact_preregistration_and_no_review(self):
        self.assertEqual(len(self.rows), 3)
        self.assertEqual(self.assess(self.rows, self.head).status, "incomplete")

    def test_all_four_steps_simulate_but_never_promote(self):
        for level in range(4):
            p = fixture(level)
            pin = plan_sha256(p)
            rows, head = preregister(p, pin)
            for n in range(len(p.cases)):
                rows, head = add_review(rows, head, p, n)
            owner = OwnerFixture(p.owner_id, pin, head, p.target, True)
            result = assess_round(p, pin, rows, head, owner=owner)
            self.assertEqual(result.status, "synthetic_ready")
            self.assertTrue(result.simulated_ready)
            self.assertFalse(result.promotion_evidence)
            self.assertFalse(promotion_eligible(Grant(p.model_id,p.scope,level,True),
                                                p.target,[result]*len(p.cases),owner_approved=True))

    def test_successful_round_requires_owner_and_totals(self):
        rows, head = self.complete()
        result = self.assess(rows, head)
        self.assertEqual(result.status, "owner_review_required")
        self.assertEqual((result.planned,result.reviewed,result.passed), (3,3,3))
        self.assertEqual((result.total_tokens,result.cost_micros), (90,15))
        self.assertTrue(self.assess(rows,head,owner=self.owner(head)).simulated_ready)

    def test_owner_binding_and_strict_approval(self):
        rows, head = self.complete()
        for kw in ({"owner_id":"wrong"}, {"plan_sha256":digest("wrong")},
                   {"head":self.head}, {"target":2}, {"approved":1}, {"approved":False}):
            self.assertEqual(self.assess(rows,head,owner=self.owner(head, **kw)).status,
                             "owner_hold")
        self.assertEqual(self.assess(rows,head,owner={"approved":True}).status,"owner_hold")

    def test_plan_malformed_and_duplicate(self):
        for p in (replace(self.plan,target=2), replace(self.plan,level=True),
                  replace(self.plan,cases=(self.plan.cases[0],)*3),
                  replace(self.plan,cases=self.plan.cases[:2]),
                  replace(self.plan,reviewer_id=self.plan.model_id),
                  replace(self.plan,token_ceiling=True),replace(self.plan,currency="sek")):
            with self.assertRaises(ledger.LedgerError):
                plan_sha256(p)

    def test_plan_pin_and_cross_round_replay(self):
        p = replace(self.plan,round_id="other")
        with self.assertRaises(ledger.LedgerError):
            preregister(p,self.pin)
        with self.assertRaises(ledger.LedgerError):
            assess_round(p,plan_sha256(p),self.rows,self.head)

    def test_scope_and_version_bound(self):
        for kw in ({"scope":"other"}, {"model_id":"fixture/model-v2"},
                   {"source_commit":"b"*40}):
            p=replace(self.plan,**kw)
            with self.assertRaises(ledger.LedgerError):
                assess_round(p,plan_sha256(p),self.rows,self.head)

    def test_wrong_reviewer_and_review_order(self):
        rows, head = add_review(self.rows,self.head,self.plan,0,reviewer_id="unplanned")
        with self.assertRaises(ledger.LedgerError):
            self.assess(rows,head)
        rows, head = add_review(self.rows,self.head,self.plan,1)
        with self.assertRaises(ledger.LedgerError):
            self.assess(rows,head)

    def test_disputed_and_failed_hold(self):
        for outcome in ("failed","disputed"):
            rows, head = add_review(self.rows,self.head,self.plan,0,outcome=outcome)
            self.assertEqual(self.assess(rows,head).status,"review_hold")

    def test_critical_review_and_late_incident_override(self):
        rows, head = add_review(self.rows,self.head,self.plan,0,outcome="critical")
        self.assertEqual(self.assess(rows,head).status,"critical_hold")
        rows, head = self.complete()
        owner = self.owner(head)
        rows, head = ledger.append(rows,head,"incident",{
            "event_id":"incident-1","case_id":self.plan.cases[0].case_id,
            "case_sha256":hashlib.sha256(rows[0]).hexdigest(),
            "reporter_id":"fixture/owner","evidence_sha256":digest("incident")})
        self.assertEqual(self.assess(rows,head,owner=owner).status,"critical_hold")

    def test_unknown_and_mixed_currency_hold(self):
        for m in (None,metrics(input_tokens=None),metrics(cost_micros=None,currency=None),
                  metrics(currency="USD")):
            rows, head = self.complete(metrics=m)
            self.assertEqual(self.assess(rows,head).status,"budget_unknown")

    def test_budget_exceeded_even_before_complete(self):
        for m in (metrics(input_tokens=1001),metrics(cost_micros=1001)):
            rows, head = add_review(self.rows,self.head,self.plan,0,metrics=m)
            self.assertEqual(self.assess(rows,head).status,"budget_exceeded")

    def test_observed_zero_and_exact_limit(self):
        p=fixture(token_ceiling=0,cost_ceiling_micros=0)
        pin=plan_sha256(p)
        rows, head=preregister(p,pin)
        for n in range(len(p.cases)):
            rows,head=add_review(rows,head,p,n,metrics=metrics(input_tokens=0,output_tokens=0,cost_micros=0))
        result=assess_round(p,pin,rows,head)
        self.assertEqual(result.status,"owner_review_required")
        self.assertEqual((result.total_tokens,result.cost_micros),(0,0))

    def test_unplanned_extra_case(self):
        rows, head=ledger.append(self.rows,self.head,"case",{
            "event_id":"extra","case_id":"extra","model_id":self.plan.model_id,
            "scope":self.plan.scope,"level":0,"case_kind":"synthetic_rehearsal",
            "input_sha256":digest("extra"),"rubric_sha256":digest("rubric"),"source_commit":"a"*40})
        with self.assertRaises(ledger.LedgerError):
            self.assess(rows,head)

    def test_retained_head_and_exact_successor(self):
        rows, head=add_review(self.rows,self.head,self.plan,0)
        with self.assertRaises(ledger.LedgerError):
            self.assess(self.rows,head)
        fork, fork_head=add_review(self.rows,self.head,self.plan,0,outcome="failed")
        with self.assertRaises(ledger.LedgerError):
            self.assess(fork,head)
        with self.assertRaises(ledger.LedgerError):
            extend_candidate(rows,head,fork,fork_head)
        rows2,head2=add_review(rows,head,self.plan,1)
        with self.assertRaises(ledger.LedgerError):
            extend_candidate(self.rows,self.head,rows2,head2)


if __name__ == "__main__":
    unittest.main()
