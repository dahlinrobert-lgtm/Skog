import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from test_project_manager_ai_comparison import plan, round_fixture, digest
from project_manager_ai_evidence import LedgerError
from project_manager_ai_responsibility import Grant
from project_manager_ai_routing import ApprovalFixture, Settlement, Task, task_sha256
from project_manager_ai_coordination import (
    CoordinationFixture, Dependency, Handoff, Incident, Node, Plan, PlanApproval,
    approval_sha256, bound_input_sha256, plan_sha256,
)


class CoordinationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = round_fixture(plan("a"), tokens=5, cost=5, elapsed=5)
        cls.b = round_fixture(plan("b"), tokens=10, cost=10, elapsed=10)
        cls.c = round_fixture(plan("c"), tokens=2, cost=2, elapsed=2)

    def setUp(self):
        self.approvals = {}
        self.root = self.node("root", (), self.a, self.b)
        self.parallel = self.node("parallel", (), self.c, self.b)
        deps = tuple(Dependency(n.task.task_id, n.expected_output_sha256)
                     for n in (self.root, self.parallel))
        self.child = self.node("child", deps, self.a, self.b)
        self.plan = Plan("fixture/coordination", self.a.plan.owner_id, "a"*40,
                         180, 180, "SEK", (self.root, self.parallel, self.child))
        self.fixture = self.create(self.plan)

    def node(self, name, deps, left, right):
        base = digest("input-"+name)
        t = Task(name, "docs", "synthetic_review", "synthetic", bound_input_sha256(base, deps),
                 "a"*40, left.plan.reviewer_id, True, 60, 60, "SEK")
        approval = ApprovalFixture(left.plan.owner_id, task_sha256(t), left.plan.model_id,
                                   left.plan_sha256, left.head, right.plan_sha256, right.head, True)
        self.approvals[name] = (left, right, Grant(left.plan.model_id, "docs", 0, True), approval)
        return Node(t, base, deps, digest("output-"+name), approval_sha256(approval))

    def create(self, p):
        return CoordinationFixture(p, PlanApproval(p.owner_id, plan_sha256(p), True))

    def reserve(self, name):
        return self.fixture.reserve(name, *self.approvals[name])

    def settlement(self, r, **kw):
        return replace(Settlement(r.task.task_id, r.approval_sha256, r.task.reviewer_id,
                                  True, "passed", 40, 30, "SEK",
                                  digest("settlement-"+r.task.task_id)), **kw)

    def handoff(self, s, **kw):
        return replace(Handoff(plan_sha256(self.plan), s.task_id, s.approval_sha256,
                               s.evidence_sha256, digest("output-"+s.task_id),
                               s.reviewer_id, True), **kw)

    def finish(self, name, **kw):
        r = self.reserve(name).reservation
        s = self.settlement(r, **kw)
        self.assertEqual(self.fixture.settle(s).status, "synthetic_settled")
        self.assertEqual(self.fixture.handoff(self.handoff(s)).status, "synthetic_handoff")
        return s

    def test_two_models_join_complete_budget(self):
        self.assertEqual(self.reserve("child").status, "dependency_hold")
        r1 = self.reserve("root")
        r2 = self.reserve("parallel")
        self.assertNotEqual(r1.reservation.model_id, r2.reservation.model_id)
        self.assertEqual(self.fixture.snapshot().budget.held_tokens, 120)
        s1, s2 = self.settlement(r1.reservation), self.settlement(r2.reservation)
        self.fixture.settle(s1)
        self.fixture.settle(s2)
        self.assertEqual(self.reserve("child").status, "dependency_hold")
        self.fixture.handoff(self.handoff(s1))
        self.assertEqual(self.reserve("child").status, "dependency_hold")
        self.fixture.handoff(self.handoff(s2))
        self.finish("child")
        snapshot = self.fixture.snapshot()
        self.assertEqual(snapshot.status, "synthetic_complete")
        self.assertEqual((snapshot.budget.spent_tokens, snapshot.budget.spent_cost_micros), (120, 90))
        self.assertEqual(snapshot.budget.held_tokens, 0)
        self.assertFalse(snapshot.execution_allowed)
        self.assertFalse(snapshot.promotion_evidence)

    def test_invalid_graph_and_input_pins(self):
        for nodes in ((self.child, self.root, self.parallel), (self.root, self.root),
                      (self.root, replace(self.parallel, task=replace(self.parallel.task,
                          input_sha256=self.root.task.input_sha256))),
                      (replace(self.root, base_sha256=digest("wrong")),),
                      (replace(self.root, dependencies=(Dependency("root", self.root.expected_output_sha256),)),),
                      (self.root, self.parallel, replace(self.child, dependencies=(
                          Dependency("root", digest("bad")),))),
                      (replace(self.root, task=replace(self.root.task, data_class="production")),),
                      (replace(self.root, task=replace(self.root.task, source_commit="b"*40)),),
                      (replace(self.root, task=replace(self.root.task, reviewer_id=self.plan.owner_id)),),
                      (), (self.root,)*33):
            with self.subTest(nodes=len(nodes)), self.assertRaises(LedgerError):
                plan_sha256(replace(self.plan, nodes=nodes))

    def test_plan_owner_and_exact_routing_approval(self):
        pin = plan_sha256(self.plan)
        for owner, p, approved in (("bad",pin,True),(self.plan.owner_id,digest("bad"),True),
                                   (self.plan.owner_id,pin,1)):
            with self.assertRaises(LedgerError):
                CoordinationFixture(self.plan, PlanApproval(owner,p,approved))
        a,b,g,approval = self.approvals["root"]
        for wrong in (None, replace(approval, owner_id="other"), self.approvals["parallel"][-1]):
            self.assertEqual(self.fixture.reserve("root",a,b,g,wrong).status,"plan_approval_hold")
        self.assertEqual(self.fixture.reserve("root",a,b,replace(g,active=False),approval).status,
                         "responsibility_hold")
        self.assertEqual(self.fixture.snapshot().budget.reservations,())

    def test_handoff_requires_verified_settlement_and_exact_binding(self):
        r = self.reserve("root").reservation
        s = self.settlement(r)
        h = self.handoff(s)
        with self.assertRaises(LedgerError):
            self.fixture.handoff(h)
        self.fixture.settle(s)
        before = self.fixture.snapshot()
        for kw in ({"plan_sha256":digest("other")}, {"task_id":"parallel"},
                   {"approval_sha256":digest("other")}, {"settlement_evidence_sha256":digest("other")},
                   {"reviewer_id":r.model_id}, {"independent":1}):
            with self.assertRaises(LedgerError):
                self.fixture.handoff(replace(h, **kw))
            self.assertEqual(self.fixture.snapshot(),before)
        self.fixture.handoff(h)
        with self.assertRaises(LedgerError):
            self.fixture.handoff(h)

    def test_wrong_output_latches_and_preserves_charge(self):
        s = self.settlement(self.reserve("root").reservation)
        self.fixture.settle(s)
        self.assertEqual(self.fixture.handoff(self.handoff(s,output_sha256=digest("wrong"))).status,
                         "output_hold")
        snap = self.fixture.snapshot()
        self.assertEqual(snap.status,"global_hold")
        self.assertEqual(snap.budget.spent_tokens,40)
        self.assertEqual(len(snap.incidents),1)
        self.assertEqual(snap.handoffs,())
        self.assertEqual(self.reserve("parallel").status,"global_hold")

    def test_failed_or_disputed_dependency_never_unblocks(self):
        for outcome in ("failed","disputed"):
            self.fixture = self.create(self.plan)
            s = self.settlement(self.reserve("root").reservation,outcome=outcome)
            self.assertEqual(self.fixture.settle(s).status,"review_hold")
            with self.assertRaises(LedgerError):
                self.fixture.handoff(self.handoff(s))
            self.finish("parallel")
            self.assertEqual(self.reserve("child").status,"dependency_hold")
            self.assertEqual(self.fixture.snapshot().status,"review_hold")

    def test_global_hold_for_usage_overrun_or_critical(self):
        for kw in ({"tokens":None},{"cost_micros":100},{"outcome":"critical"}):
            self.fixture = self.create(self.plan)
            r1,r2 = self.reserve("root").reservation,self.reserve("parallel").reservation
            self.fixture.settle(self.settlement(r1,**kw))
            self.assertEqual(self.fixture.snapshot().status,"global_hold")
            self.assertEqual(self.reserve("child").status,"global_hold")
            s2 = self.settlement(r2)
            self.fixture.settle(s2)
            self.assertEqual(self.fixture.handoff(self.handoff(s2)).status,"global_hold")
            self.assertEqual(len(self.fixture.snapshot().budget.settlements),2)

    def test_late_incident_invalidates_completion_not_history(self):
        self.finish("root")
        self.finish("parallel")
        self.finish("child")
        before = self.fixture.snapshot()
        i = Incident(before.plan_sha256,"root",self.plan.owner_id,digest("late"))
        for bad in (replace(i,reporter_id=self.a.plan.model_id),replace(i,plan_sha256=digest("bad"))):
            with self.assertRaises(LedgerError):
                self.fixture.incident(bad)
        self.fixture.incident(i)
        after = self.fixture.snapshot()
        self.assertEqual(after.status,"global_hold")
        self.assertEqual(after.handoffs,before.handoffs)
        self.assertEqual(after.budget,before.budget)
        with self.assertRaises(LedgerError):
            self.fixture.incident(i)

    def test_concurrent_roots_compete_for_one_budget(self):
        self.plan = replace(self.plan,token_limit=100,cost_limit_micros=100)
        self.fixture = self.create(self.plan)
        bar = Barrier(2)
        def run(name):
            bar.wait(timeout=5)
            return self.reserve(name).status
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1,f2 = pool.submit(run,"root"),pool.submit(run,"parallel")
            self.assertEqual(sorted((f1.result(timeout=5),f2.result(timeout=5))),
                             ["insufficient_budget","synthetic_reserved"])
        self.assertEqual(self.fixture.snapshot().budget.held_tokens,60)

    def test_unplanned_or_duplicate_reservation(self):
        with self.assertRaises(LedgerError):
            self.fixture.reserve("unplanned",*self.approvals["root"])
        self.reserve("root")
        self.assertEqual(self.reserve("root").status,"duplicate_task")

    def test_critical_comparison_holds_all_tasks(self):
        a,b,g,approval = self.approvals["root"]
        critical = round_fixture(plan("b"),count=1,outcome="critical")
        self.assertEqual(self.fixture.reserve("root",a,critical,g,approval).status,"critical_hold")
        self.assertEqual(self.reserve("parallel").status,"global_hold")


if __name__ == "__main__":
    unittest.main()
