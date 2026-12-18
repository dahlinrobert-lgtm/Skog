import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
# Reuse exact synthetic candidate construction from the existing comparison suite.
from test_project_manager_ai_comparison import plan, round_fixture, digest
import project_manager_ai_evidence as ledger
from project_manager_ai_responsibility import Grant
from project_manager_ai_routing import (
    ApprovalFixture, BudgetFixture, Settlement, Task, task_sha256,
)


class RoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = round_fixture(plan("a"), tokens=5, cost=5, elapsed=5)
        cls.b = round_fixture(plan("b"), tokens=10, cost=10, elapsed=10)

    def setUp(self):
        self.budget = BudgetFixture(100, 100, "SEK")
        self.grant = Grant(self.a.plan.model_id, "docs", 0, True)

    def task(self, n=1, **kw):
        return replace(Task(f"task-{n}", "docs", "synthetic_review", "synthetic",
                            digest(f"task-input-{n}"), "a"*40, self.a.plan.reviewer_id,
                            True, 60, 60, "SEK"), **kw)

    def approval(self, t, a=None, b=None, **kw):
        a,b = a or self.a,b or self.b
        fixture = ApprovalFixture(a.plan.owner_id, task_sha256(t), a.plan.model_id,
                                  a.plan_sha256, a.head,b.plan_sha256,b.head,True)
        return replace(fixture, **kw)

    def reserve(self, t=None, grant=None, approval=None):
        t=t or self.task()
        return self.budget.reserve(t,self.a,self.b,grant or self.grant,
                                   approval or self.approval(t))

    def settlement(self, r, **kw):
        return replace(Settlement(r.task.task_id,r.approval_sha256,r.task.reviewer_id,
                             True,"passed",40,40,"SEK",digest("settle-"+r.task.task_id)), **kw)

    def test_reservation_never_dispatches_and_accounting(self):
        d=self.reserve()
        self.assertEqual(d.status,"synthetic_reserved")
        self.assertFalse(d.execution_allowed)
        s=self.budget.snapshot()
        self.assertEqual((s.held_tokens,s.available_tokens,s.spent_tokens),(60,40,0))
        result=self.budget.settle(self.settlement(d.reservation))
        self.assertEqual(result.status,"synthetic_settled")
        self.assertFalse(result.execution_allowed)
        s=self.budget.snapshot()
        self.assertEqual((s.held_tokens,s.available_tokens,s.spent_tokens),(0,60,40))
        self.assertEqual((s.held_cost_micros,s.available_cost_micros,s.spent_cost_micros),(0,60,40))
        self.assertEqual(len(s.reservations),1)
        self.assertEqual(len(s.settlements),1)

    def test_no_owner_no_reservation(self):
        t=self.task()
        self.assertEqual(self.budget.reserve(t,self.a,self.b,self.grant).status,"owner_hold")
        self.assertEqual(self.budget.snapshot().reservations,())

    def test_owner_binding_both_heads_and_task(self):
        t=self.task()
        for kw in ({"owner_id":"other"},{"task_sha256":digest("wrong")},
                   {"model_id":self.b.plan.model_id},{"left_plan_sha256":self.b.plan_sha256},
                   {"right_head":self.a.head},{"approved":1},{"approved":False}):
            self.assertEqual(self.reserve(t,approval=self.approval(t,**kw)).status,"owner_hold")
        self.assertEqual(self.budget.snapshot().reservations,())

    def test_grant_must_be_separate_active_exact_scope_and_level(self):
        for g in (replace(self.grant,active=False),replace(self.grant,suspended=True),
                  replace(self.grant,model_id=self.b.plan.model_id),replace(self.grant,scope="other"),
                  replace(self.grant,level=1)):
            self.assertEqual(self.reserve(grant=g).status,"responsibility_hold")
        self.assertEqual(self.reserve(self.task(capability="patch_draft")).status,"responsibility_hold")
        self.assertEqual(self.reserve(self.task(capability="merge")).status,"responsibility_hold")

    def test_data_and_scope_reviewer(self):
        for cls in ("sanitized","restricted","production"):
            self.assertEqual(self.reserve(self.task(data_class=cls)).status,"data_hold")
        self.assertEqual(self.reserve(self.task(input_cleared=False)).status,"data_hold")
        for kw in ({"scope":"other"},{"source_commit":"b"*40},{"reviewer_id":"other"}):
            self.assertEqual(self.reserve(self.task(**kw)).status,"scope_or_review_hold")

    def test_tie_tradeoff_or_incomplete_cannot_select(self):
        for b in (round_fixture(plan("b"),tokens=5,cost=5,elapsed=5),
                  round_fixture(plan("b"),tokens=2,cost=10,elapsed=10),
                  round_fixture(plan("b"),count=1),
                  round_fixture(plan("b",scope="other"))):
            t=self.task()
            self.assertEqual(self.budget.reserve(t,self.a,b,self.grant).status,"comparison_hold")

    def test_critical_comparison_holds_fixture(self):
        b=round_fixture(plan("b"),count=1,outcome="critical")
        self.assertEqual(self.budget.reserve(self.task(),self.a,b,self.grant).status,"critical_hold")
        self.assertTrue(self.budget.snapshot().hold)
        self.assertEqual(self.reserve().status,"budget_hold")

    def test_budget_and_currency_must_match(self):
        self.assertEqual(self.reserve(self.task(currency="USD")).status,"currency_hold")
        self.assertEqual(self.reserve(self.task(token_reservation=101)).status,"insufficient_budget")
        self.assertEqual(self.reserve(self.task(cost_reservation_micros=101)).status,"insufficient_budget")
        self.assertEqual(self.budget.snapshot().reservations,())

    def test_oversubscription_and_reuse(self):
        self.assertEqual(self.reserve().status,"synthetic_reserved")
        self.assertEqual(self.reserve().status,"duplicate_task")
        self.assertEqual(self.reserve(self.task(2,input_sha256=self.task().input_sha256)).status,"duplicate_task")
        self.assertEqual(self.reserve(self.task(2)).status,"insufficient_budget")

    def test_two_concurrent_reservations_cannot_oversubscribe(self):
        barrier=Barrier(2)
        def run(n):
            t=self.task(n)
            barrier.wait(timeout=5)
            return self.reserve(t).status
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1,f2=pool.submit(run,1),pool.submit(run,2)
            result=sorted((f1.result(timeout=5), f2.result(timeout=5)))
        self.assertEqual(result,["insufficient_budget","synthetic_reserved"])
        self.assertEqual(self.budget.snapshot().held_tokens,60)

    def test_missing_usage_latches_hold_and_retains_reservation(self):
        for kw in ({"tokens":None},{"cost_micros":None},{"currency":"USD"}):
            self.budget=BudgetFixture(100,100,"SEK")
            r=self.reserve().reservation
            self.assertEqual(self.budget.settle(self.settlement(r,**kw)).status,"usage_hold")
            s=self.budget.snapshot()
            self.assertTrue(s.hold)
            self.assertEqual((s.held_tokens,s.held_cost_micros),(60,60))
            self.assertEqual(self.reserve(self.task(2)).status,"budget_hold")

    def test_overrun_accounted_not_clipped(self):
        r=self.reserve().reservation
        self.assertEqual(self.budget.settle(self.settlement(r,tokens=120,cost_micros=90)).status,"overrun_hold")
        s=self.budget.snapshot()
        self.assertEqual((s.spent_tokens,s.available_tokens,s.spent_cost_micros),(120,-20,90))
        self.assertTrue(s.hold)

    def test_failed_disputed_charge_and_critical_hold(self):
        for outcome in ("failed","disputed","critical"):
            self.budget=BudgetFixture(100,100,"SEK")
            r=self.reserve().reservation
            d=self.budget.settle(self.settlement(r,outcome=outcome))
            self.assertEqual(d.status,"critical_hold" if outcome=="critical" else "review_hold")
            self.assertEqual(self.budget.snapshot().spent_tokens,40)
            self.assertEqual(self.budget.snapshot().hold,outcome=="critical")

    def test_bad_settlement_does_not_change_state(self):
        r=self.reserve().reservation
        state=self.budget.snapshot()
        for kw in ({"reviewer_id":r.model_id},{"independent":False},{"tokens":True},
                   {"approval_sha256":digest("bad")},{"task_id":"other"},
                   {"cost_micros":-1},{"evidence_sha256":"0"*64}):
            with self.assertRaises(ledger.LedgerError):
                self.budget.settle(self.settlement(r,**kw))
            self.assertEqual(self.budget.snapshot(),state)

    def test_replay_settlement_and_evidence(self):
        r=self.reserve().reservation
        s=self.settlement(r)
        self.budget.settle(s)
        with self.assertRaises(ledger.LedgerError):
            self.budget.settle(s)
        r2=self.reserve(self.task(2)).reservation
        with self.assertRaises(ledger.LedgerError):
            self.budget.settle(self.settlement(r2,evidence_sha256=s.evidence_sha256))
        self.assertEqual(len(self.budget.snapshot().settlements),1)

    def test_zero_observed_and_exact_ceiling(self):
        r=self.reserve(self.task(token_reservation=100,cost_reservation_micros=100)).reservation
        self.assertEqual(self.budget.snapshot().available_tokens,0)
        self.budget.settle(self.settlement(r,tokens=0,cost_micros=0))
        self.assertEqual(self.budget.snapshot().available_tokens,100)

    def test_invalid_budget_and_task_shapes(self):
        for args in ((True,100,"SEK"),(100,-1,"SEK"),(100,100,"sek")):
            with self.assertRaises(ledger.LedgerError):
                BudgetFixture(*args)
        for kw in ({"token_reservation":True},{"cost_reservation_micros":-1},
                   {"input_sha256":"bad"},{"input_cleared":1}):
            with self.assertRaises(ledger.LedgerError):
                self.reserve(self.task(**kw))


if __name__ == "__main__":
    unittest.main()
