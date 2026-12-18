import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from project_manager_ai_consultant import (
    ConsultantFixture,Mandate,OwnerConsent,Delivery,Revocation,mandate_sha256,
    CAPABILITIES,MAX_MANDATE_SECONDS,
)
from project_manager_ai_routing import Task,Settlement
from project_manager_ai_evidence import LedgerError
from project_manager_ai_responsibility import ALWAYS_DENIED,Grant,may_propose,promotion_eligible
from test_project_manager_ai_comparison import digest


class ConsultantTests(unittest.TestCase):
    def setUp(self):
        self.now=200000
        task=Task("consult-1","docs","analysis_draft","public",digest("input"),"a"*40,
                  "fixture/reviewer",True,1000,100,"SEK")
        self.m=Mandate(task,"fixture/provider","fixture/model-v1","fixture/owner",digest("rubric"),
                       digest("release"),digest("terms"),self.now-10,self.now+3600)
        self.configure(self.m)

    def configure(self,m):
        self.m=m
        self.pin=mandate_sha256(m)
        self.f=ConsultantFixture(m,self.pin)
        self.consent=OwnerConsent(m.owner_id,self.pin,True)

    def reserve(self):
        return self.f.reserve(self.now,self.consent)

    def delivery(self,r,**kw):
        s=Settlement(self.m.task.task_id,r.reservation_sha256,self.m.task.reviewer_id,
                     True,"passed",500,50,"SEK",digest("review"))
        return Delivery(self.pin,digest("output"),self.m.rubric_sha256,replace(s,**kw))

    def assert_inert(self,r):
        self.assertFalse(r.execution_allowed)
        self.assertFalse(r.grant_allowed)
        self.assertFalse(r.promotion_evidence)

    def test_owner_selected_consultant_no_qualification_or_comparison(self):
        r=self.reserve()
        self.assertEqual(r.status,"synthetic_consultant_reserved")
        self.assert_inert(r)
        self.assertEqual(self.f.snapshot(self.now).held_tokens,1000)
        result=self.f.settle(self.delivery(r),self.now)
        self.assertTrue(result.reviewed_draft)
        self.assert_inert(result)
        s=self.f.snapshot(self.now)
        self.assertEqual((s.spent_tokens,s.spent_cost_micros,s.held_tokens),(500,50,0))

    def test_each_advisory_capability_and_allowed_data_class(self):
        for cap in CAPABILITIES:
            for cls in ("synthetic","public","sanitized"):
                self.configure(replace(self.m,task=replace(self.m.task,capability=cap,data_class=cls)))
                self.assertEqual(self.reserve().status,"synthetic_consultant_reserved")

    def test_forbidden_permissions_and_sensitive_data(self):
        for cap in ALWAYS_DENIED|{"coordinate_approved_work","isolated_branch_proposal","shell","delegate"}:
            with self.assertRaises(LedgerError):
                mandate_sha256(replace(self.m,task=replace(self.m.task,capability=cap)))
        for cls in ("restricted","production","raw","personal","secret"):
            with self.assertRaises(LedgerError):
                mandate_sha256(replace(self.m,task=replace(self.m.task,data_class=cls)))
        with self.assertRaises(LedgerError):
            mandate_sha256(replace(self.m,task=replace(self.m.task,input_cleared=False)))

    def test_owner_approval_exact_and_no_auto_start(self):
        self.assertEqual(self.f.reserve(self.now).status,"owner_hold")
        for consent in (replace(self.consent,owner_id="fixture/other"),
                        replace(self.consent,mandate_sha256=digest("wrong")),
                        replace(self.consent,approved=1),replace(self.consent,approved=False)):
            self.assertEqual(self.f.reserve(self.now,consent).status,"owner_hold")
        self.assertEqual(self.f.snapshot(self.now).held_tokens,0)
        for kw in ({"model_version":"fixture/other-version"},{"provider_id":"fixture/new"},
                   {"data_release_sha256":digest("different")},{"provider_terms_sha256":digest("different")},
                   {"task":replace(self.m.task,token_reservation=999)},
                   {"task":replace(self.m.task,input_sha256=digest("other"))}):
            other=replace(self.m,**kw)
            f=ConsultantFixture(other,mandate_sha256(other))
            self.assertEqual(f.reserve(self.now,self.consent).status,"owner_hold")

    def test_manifest_validation(self):
        for kw in ({"owner_id":self.m.task.reviewer_id},{"provider_id":"real-provider"},
                   {"model_version":self.m.owner_id},{"rubric_sha256":"0"*64},
                   {"data_release_sha256":"bad"},{"provider_terms_sha256":"bad"},
                   {"expires_at":self.m.issued_at+MAX_MANDATE_SECONDS+1},
                   {"expires_at":True},{"task":replace(self.m.task,token_reservation=0)}):
            with self.assertRaises(LedgerError):
                mandate_sha256(replace(self.m,**kw))
        with self.assertRaises(LedgerError):
            ConsultantFixture(self.m,digest("wrong"))

    def test_duplicate_and_concurrent_reservations(self):
        bar=Barrier(2)
        def run():
            bar.wait(timeout=5)
            return self.reserve().status
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(run) for _ in range(2)]
            self.assertEqual(sorted(j.result(timeout=5) for j in jobs),
                             ["duplicate_hold","synthetic_consultant_reserved"])
        self.assertEqual(self.f.snapshot(self.now).held_tokens,1000)

    def test_review_binding_and_replay(self):
        r=self.reserve()
        for kw in ({"reviewer_id":self.m.model_version},{"independent":False},
                   {"task_id":"other"},{"approval_sha256":digest("wrong")},
                   {"tokens":True},{"evidence_sha256":"bad"}):
            with self.assertRaises(LedgerError):
                self.f.settle(self.delivery(r,**kw),self.now)
        with self.assertRaises(LedgerError):
            self.f.settle(replace(self.delivery(r),rubric_sha256=digest("wrong")),self.now)
        self.assertIsNone(self.f.snapshot(self.now).delivery)
        d=self.delivery(r)
        self.f.settle(d,self.now)
        with self.assertRaises(LedgerError):
            self.f.settle(d,self.now)

    def test_unknown_usage_retains_capacity(self):
        for kw in ({"tokens":None},{"cost_micros":None},{"currency":"USD"}):
            self.configure(self.m)
            r=self.reserve()
            self.assertEqual(self.f.settle(self.delivery(r,**kw),self.now).status,"usage_hold")
            s=self.f.snapshot(self.now)
            self.assertEqual((s.held_tokens,s.held_cost_micros,s.spent_tokens),(1000,100,0))
            self.assertFalse(s.result.reviewed_draft)

    def test_overrun_full_cost_and_failed_review_retained(self):
        for kw,status in (({"tokens":1500,"cost_micros":110},"overrun_hold"),
                          ({"outcome":"failed"},"review_hold"),
                          ({"outcome":"disputed"},"review_hold"),
                          ({"outcome":"critical"},"critical_hold")):
            self.configure(self.m)
            d=self.delivery(self.reserve(),**kw)
            self.assertEqual(self.f.settle(d,self.now).status,status)
            s=self.f.snapshot(self.now)
            self.assertEqual((s.spent_tokens,s.spent_cost_micros),
                             (d.settlement.tokens,d.settlement.cost_micros))
            self.assertFalse(s.result.reviewed_draft)

    def test_expiry_and_clock_rollback_never_reopen(self):
        r=self.reserve()
        self.assertEqual(self.f.snapshot(self.m.expires_at).result.status,"expired_hold")
        self.assertEqual(self.f.settle(self.delivery(r),self.now).status,"expired_hold")
        self.assertIsNone(self.f.snapshot(self.m.expires_at).reviewed_at)
        self.configure(self.m)
        self.reserve()
        self.assertEqual(self.f.snapshot(self.now-1).result.status,"clock_hold")

    def test_historical_review_retained_after_expiry(self):
        r=self.reserve()
        self.f.settle(self.delivery(r),self.now)
        s=self.f.snapshot(self.m.expires_at)
        self.assertEqual(s.result.status,"expired_hold")
        self.assertEqual(s.reviewed_at,self.now)
        self.assertIsNotNone(s.delivery)

    def test_revocation_before_or_after_reservation_preserves_usage(self):
        for reserved in (False,True):
            self.configure(self.m)
            r=self.reserve() if reserved else None
            self.f.revoke(Revocation(self.pin,self.m.owner_id,digest("revoked")))
            self.assertEqual(self.reserve().status,"revoked_hold")
            if reserved:
                self.assertEqual(self.f.settle(self.delivery(r),self.now).status,"revoked_hold")
                self.assertEqual(self.f.snapshot(self.now).spent_tokens,500)
        self.assertIsNone(self.f.snapshot(self.now).reviewed_at)

    def test_consultant_cannot_be_used_as_grant_or_promotion_evidence(self):
        r=self.reserve()
        result=self.f.settle(self.delivery(r),self.now)
        self.assertFalse(may_propose(result,self.m.model_version,"docs","patch_draft",input_cleared=True))
        self.assertFalse(promotion_eligible(Grant(self.m.model_version,"docs",0,True),1,
                                           [result]*3,owner_approved=True))
        self.assert_inert(result)


if __name__=="__main__":
    unittest.main()
