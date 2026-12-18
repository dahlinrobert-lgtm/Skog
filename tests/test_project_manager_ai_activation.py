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
import project_manager_ai_coordination as c
from project_manager_ai_activation import (
    Attestation, Manifest, OwnerDecision, ReadinessFixture, Revocation,
    REQUIRED, MAX_APPROVAL_AGE, MAX_EVIDENCE_AGE, manifest_sha256,
    coordination_snapshot_sha256,
)


class ActivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = round_fixture(plan("a"), tokens=5, cost=5, elapsed=5)
        cls.b = round_fixture(plan("b"), tokens=10, cost=10, elapsed=10)

    def setUp(self):
        a,b = self.a,self.b
        t = Task("root","docs","synthetic_review","synthetic",
                 c.bound_input_sha256(digest("base"),()),"a"*40,a.plan.reviewer_id,
                 True,60,60,"SEK")
        approval = ApprovalFixture(a.plan.owner_id,task_sha256(t),a.plan.model_id,
                                   a.plan_sha256,a.head,b.plan_sha256,b.head,True)
        node = c.Node(t,digest("base"),(),digest("output"),c.approval_sha256(approval))
        p = c.Plan("fixture/round",a.plan.owner_id,"a"*40,100,100,"SEK",(node,))
        self.rehearsal = c.CoordinationFixture(p,c.PlanApproval(p.owner_id,c.plan_sha256(p),True))
        self.manifest_base = Manifest("fixture/pilot","fixture/provider","fixture/family-a",
                                      a.plan.model_id,p.owner_id,t.reviewer_id,t.scope,
                                      t.source_commit,0,t.capability,t.data_class,100,100,"SEK",
                                      c.plan_sha256(p),digest("placeholder"))
        self.r = self.rehearsal.reserve(t.task_id,a,b,Grant(a.plan.model_id,"docs",0,True),approval).reservation
        s = Settlement(t.task_id,self.r.approval_sha256,t.reviewer_id,True,
                       "passed",40,40,"SEK",digest("settlement"))
        self.rehearsal.settle(s)
        self.rehearsal.handoff(c.Handoff(c.plan_sha256(p),t.task_id,self.r.approval_sha256,
                                        s.evidence_sha256,node.expected_output_sha256,t.reviewer_id,True))
        self.m = replace(self.manifest_base,
                         coordination_snapshot_sha256=coordination_snapshot_sha256(self.rehearsal.snapshot()))
        self.now = 200000
        self.f = self.fixture(self.m)

    def fixture(self,m):
        return ReadinessFixture(m,manifest_sha256(m),self.rehearsal)

    def att(self,kind,**kw):
        return replace(Attestation(manifest_sha256(self.m),kind,self.m.reviewer_id,
                                   digest("ev-"+kind),self.now-60,True),**kw)

    def head(self):
        return self.f.snapshot()[1]

    def fill(self,exceptions=None):
        exceptions = exceptions or {}
        for k in REQUIRED:
            self.f.append(self.head(),self.att(k,**exceptions.get(k,{})))

    def decision(self,**kw):
        return replace(OwnerDecision(manifest_sha256(self.m),self.head(),self.m.owner_id,
                                     self.now-10,self.now+100,True),**kw)

    def assert_inert(self,result):
        self.assertFalse(result.execution_allowed)
        self.assertFalse(result.grant_allowed)
        self.assertFalse(result.promotion_evidence)

    def test_complete_rehearsal_still_never_authorizes(self):
        self.fill()
        state = self.f.snapshot()
        result = self.f.assess(self.head(),self.now,self.decision())
        self.assertEqual(result.status,"synthetic_ready")
        self.assertTrue(result.simulated_ready)
        self.assert_inert(result)
        self.assertEqual(self.f.snapshot(),state)

    def test_every_required_evidence_is_mandatory(self):
        for omitted in REQUIRED:
            self.f = self.fixture(self.m)
            for k in REQUIRED:
                if k != omitted:
                    self.f.append(self.head(),self.att(k))
            r = self.f.assess(self.head(),self.now,self.decision())
            self.assertEqual((r.status,r.missing),("missing_evidence_hold",(omitted,)))
            self.assert_inert(r)

    def test_manifest_initial_level_and_synthetic_only(self):
        for kw in ({"level":1},{"level":True},{"data_class":"sanitized"},
                   {"capability":"merge"},{"provider_id":"real-provider"},
                   {"token_limit":0},{"cost_limit_micros":True},{"currency":"sek"},
                   {"owner_id":self.m.reviewer_id},{"source_commit":"bad"},
                   {"model_version":"latest"},{"coordination_plan_sha256":"0"*64}):
            with self.subTest(kw=kw),self.assertRaises(LedgerError):
                manifest_sha256(replace(self.m,**kw))
        with self.assertRaises(LedgerError):
            ReadinessFixture(self.m,digest("wrong"),self.rehearsal)

    def test_manifest_budget_and_version_changes_invalidate_approval(self):
        self.fill()
        old = self.decision()
        for kw in ({"token_limit":101},{"cost_limit_micros":101},{"provider_id":"fixture/other"},
                   {"model_id":"fixture/other-family"},{"pilot_id":"fixture/other-pilot"}):
            original = self.m
            self.m = replace(original,**kw)
            self.f = self.fixture(self.m)
            self.fill()
            self.assertEqual(self.f.assess(self.head(),self.now,old).status,"owner_hold")
            self.m = original

    def test_scope_and_exact_model_version_binding(self):
        for kw in ({"scope":"other"},{"source_commit":"b"*40},{"currency":"USD"},
                   {"reviewer_id":"fixture/other"},{"model_version":"fixture/other-version"}):
            m = replace(self.m,**kw)
            self.assertEqual(self.fixture(m).assess(
                self.fixture(m).snapshot()[1],self.now).status,"coordination_scope_hold")

    def test_coordination_pin_mismatch(self):
        for kw in ({"coordination_plan_sha256":digest("wrong-plan")},
                   {"coordination_snapshot_sha256":digest("wrong-snapshot")}):
            f = self.fixture(replace(self.m,**kw))
            self.assertEqual(f.assess(f.snapshot()[1],self.now).status,"coordination_hold")

    def test_late_coordination_incident_overrides_ready(self):
        self.fill()
        owner = self.decision()
        self.assertTrue(self.f.assess(self.head(),self.now,owner).simulated_ready)
        self.rehearsal.incident(c.Incident(self.m.coordination_plan_sha256,"root",
                                           self.m.owner_id,digest("late")))
        result = self.f.assess(self.head(),self.now,owner)
        self.assertEqual(result.status,"coordination_hold")
        self.assert_inert(result)

    def test_attestation_schema_and_replay_are_nonmutating(self):
        a = self.att(REQUIRED[0])
        before = self.f.snapshot()
        for kw in ({"reviewer_id":self.m.model_version},{"manifest_sha256":digest("wrong")},
                   {"kind":"unknown"},{"passed":1},{"observed_at":True},{"artifact_sha256":"0"*64}):
            with self.assertRaises(LedgerError):
                self.f.append(self.head(),replace(a,**kw))
            self.assertEqual(self.f.snapshot(),before)
        self.f.append(self.head(),a)
        after = self.f.snapshot()
        for replay in (a,self.att(REQUIRED[1],artifact_sha256=a.artifact_sha256)):
            with self.assertRaises(LedgerError):
                self.f.append(self.head(),replay)
        self.assertEqual(self.f.snapshot(),after)

    def test_failed_evidence_never_ready_or_replaced(self):
        self.fill({REQUIRED[0]:{"passed":False}})
        self.assertEqual(self.f.assess(self.head(),self.now,self.decision()).status,"failed_evidence_hold")
        with self.assertRaises(LedgerError):
            self.f.append(self.head(),self.att(REQUIRED[0]))

    def test_evidence_freshness_future_and_expired(self):
        for ts in (self.now-MAX_EVIDENCE_AGE-1,self.now+1):
            self.f = self.fixture(self.m)
            self.fill({REQUIRED[0]:{"observed_at":ts}})
            self.assertEqual(self.f.assess(self.head(),self.now,self.decision()).status,"freshness_hold")
        self.f = self.fixture(self.m)
        self.fill({REQUIRED[0]:{"observed_at":self.now-MAX_EVIDENCE_AGE}})
        self.assertTrue(self.f.assess(self.head(),self.now,self.decision()).simulated_ready)

    def test_owner_binding_and_expiry(self):
        self.fill()
        for kw in ({"manifest_sha256":digest("wrong")},{"readiness_head_sha256":digest("wrong")},
                   {"owner_id":self.m.reviewer_id},{"approved":False},{"approved":1},
                   {"issued_at":self.now+1},{"issued_at":self.now-61},
                   {"expires_at":self.now},{"expires_at":self.now+MAX_APPROVAL_AGE},
                   {"issued_at":True}):
            self.assertEqual(self.f.assess(self.head(),self.now,self.decision(**kw)).status,"owner_hold")
        self.assertEqual(self.f.assess(self.head(),self.now).status,"owner_hold")

    def test_stale_head_and_concurrent_appends(self):
        head = self.head()
        bar = Barrier(2)
        def run(k):
            bar.wait(timeout=5)
            try:
                self.f.append(head,self.att(k))
                return "accepted"
            except LedgerError:
                return "rejected"
        with ThreadPoolExecutor(max_workers=2) as pool:
            a,b = (pool.submit(run,k) for k in REQUIRED[:2])
            self.assertEqual(sorted((a.result(timeout=5),b.result(timeout=5))),["accepted","rejected"])
        self.assertEqual(len(self.f.snapshot()[0].attestations),1)
        self.assertEqual(self.f.assess(head,self.now).status,"head_hold")

    def test_revocation_is_sticky_and_stale_owner_cannot_replay(self):
        self.fill()
        old = self.head()
        decision = self.decision()
        r = Revocation(manifest_sha256(self.m),self.m.owner_id,digest("revocation"))
        for bad in (replace(r,reporter_id=self.m.model_version),
                    replace(r,manifest_sha256=digest("wrong"))):
            with self.assertRaises(LedgerError):
                self.f.revoke(old,bad)
        self.f.revoke(old,r)
        self.assertEqual(self.f.snapshot()[0].attestations,tuple(self.att(k) for k in REQUIRED))
        for head in (old,self.head()):
            result = self.f.assess(head,self.now,decision)
            self.assertEqual(result.status,"revoked_hold")
            self.assert_inert(result)
        with self.assertRaises(LedgerError):
            self.f.revoke(self.head(),r)
        with self.assertRaises(LedgerError):
            self.f.append(self.head(),self.att(REQUIRED[0]))

    def test_expired_decision_no_grant_and_invalid_clock(self):
        self.fill()
        decision = self.decision()
        self.assertTrue(self.f.assess(self.head(),self.now,decision).simulated_ready)
        result = self.f.assess(self.head(),decision.expires_at,decision)
        self.assertEqual(result.status,"owner_hold")
        self.assert_inert(result)
        with self.assertRaises(LedgerError):
            self.f.assess(self.head(),True,decision)


if __name__ == "__main__":
    unittest.main()
