from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import subprocess
import sys
import sqlite3

import sks_samrad_historical_membership_f4a as f
import sks_samrad_composed_fixture_d3c as c
import sks_daily_durable_budget_d3b as b
import sks_daily_request_budget_f2 as f2
import sks_samrad_national_ledger_d3 as s
from sks_daily_semantic_parity_f3 import Hold
from test_sks_samrad_composed_fixture_d3c import fixture,NOW
from test_sks_daily_durable_budget_d3b import intent

LIMITS=f2.Limits(5,8,12,8,4000,2000)


class HistoricalMembership(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect","socket.create_connection","socket.getaddrinfo"):
            guard=patch(name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name)
        self.cp=root/"control.sqlite";self.bp=root/"budget.sqlite";self.sp=root/"snapshot.sqlite"
        self.origin=b.create(self.bp,limits=LIMITS)
        self.snapshot=s.create(self.sp)
        self.control=c.record_control(self.cp,c.create_control(self.cp,NOW-10,NOW+10),
                                      now=NOW,stop=False)
        self.current=self.origin
        self.plan,self.evidence,self.target=fixture(self.origin,self.snapshot)
        self.pin=c.plan_pin(self.plan)
        self.proof=f.evidence_pin(self.plan,self.pin,self.evidence)

    def reserve(self):
        r=c.reserve(self.cp,self.bp,self.sp,self.control,self.plan,self.pin)
        self.assertEqual(r.status,"RESERVED_FIXTURE_ONLY")
        self.current=r.anchor

    def other(self,key="other",product="planned_harvest",size=5):
        r=b.reserve(self.bp,self.current,intent(key,product,size=size))
        self.assertEqual(r.status,"RESERVED_FIXTURE_ONLY")
        self.current=r.anchor

    def finish(self,**kwargs):
        return f.finish(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,
                        self.current,self.evidence,self.proof,**kwargs)

    def project(self,evidence=None,proof=None):
        v=f.project(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,self.current,
                    evidence=evidence,proof=proof)
        self.assertFalse(v.production_authorized or v.dispatch_authorized or v.publication_authorized)
        return v

    def baseline(self):
        self.reserve();self.other()
        r=self.finish()
        return r

    def next_plan(self,r):
        self.plan,self.evidence,self.target=fixture(r.budget_anchor,r.snapshot_anchor,
                                      (self.plan.target,),day="2027-01-01",key="zip2",change=True)
        self.pin=c.plan_pin(self.plan)
        self.proof=f.evidence_pin(self.plan,self.pin,self.evidence)

    def test_multiple_products_progress_and_baseline(self):
        self.reserve();self.other();self.other("completed","completed_harvest")
        m=f.membership(self.bp,self.plan,self.pin,self.current)
        self.assertEqual((m.charged,m.ordinal),(True,1))
        r=self.finish()
        self.assertEqual(r.budget_anchor,self.current)
        v=self.project(self.evidence,self.proof)
        self.assertEqual(v.status,"COMPLETE_FIXTURE_ONLY")
        self.assertTrue(v.baseline_only);self.assertFalse(v.stale)
        self.assertIsNone(v.change_counts)
        self.assertEqual(v.counts,(1,1,1))

    def test_next_delta_and_historical_nonzero_prefix(self):
        r=self.baseline();self.next_plan(r)
        self.reserve();self.other("completed","completed_harvest")
        self.finish()
        v=self.project(self.evidence,self.proof)
        self.assertEqual(v.change_counts,(0,1,0))
        self.assertFalse(v.baseline_only or v.stale)
        self.assertEqual(v.observed_day,"2027-01-01")

    def test_failure_after_prior_good_retains_stale_and_no_changes(self):
        r=self.baseline();self.next_plan(r);self.reserve();self.other("completed","completed_harvest")
        e=f.Failure(self.plan.intent.request.key,self.plan.intent.context,"PARTIAL",NOW,10)
        v=self.project(e,f.evidence_pin(self.plan,self.pin,e))
        self.assertEqual(v.status,"STALE_FAILED_FIXTURE_ONLY")
        self.assertEqual((v.requested_day,v.observed_day),("2027-01-01","2026-12-31"))
        self.assertEqual(v.counts,(1,1,1))
        self.assertTrue(v.stale);self.assertIsNone(v.change_counts)

    def test_no_baseline_is_not_zero_or_deletion(self):
        self.reserve()
        e=f.Failure("zip",self.plan.intent.context,"FAILED",NOW)
        v=self.project(e,f.evidence_pin(self.plan,self.pin,e))
        self.assertEqual(v.status,"NO_BASELINE_FIXTURE_ONLY")
        self.assertTrue(v.stale)
        self.assertIsNone(v.counts);self.assertIsNone(v.observed_day);self.assertIsNone(v.change_counts)

    def test_complete_uncommitted_and_unconfirmed_never_fresh(self):
        self.reserve()
        self.assertTrue(self.project(self.evidence,self.proof).stale)
        self.finish()
        v=self.project()
        self.assertEqual(v.status,"COMMITTED_UNCONFIRMED_FIXTURE_ONLY")
        self.assertTrue(v.stale);self.assertIsNone(v.change_counts)

    def test_wrong_ordinal_later_matching_intent_not_adopted(self):
        self.other()
        r=b.reserve(self.bp,self.current,self.plan.intent)
        self.assertEqual(r.status,"RESERVED_FIXTURE_ONLY")
        self.current=r.anchor
        with self.assertRaises(Hold):
            self.finish()
        self.assertIsNone(s.audit(self.sp,(),self.snapshot).latest)

    def test_stale_current_and_fake_prefix_rejected(self):
        self.reserve();older=self.current;self.other()
        with self.assertRaises(Hold):
            f.membership(self.bp,self.plan,self.pin,older)
        altered=replace(self.plan,budget_before=replace(self.origin,sha256="f"*64))
        with self.assertRaises(Hold):
            f.membership(self.bp,altered,c.plan_pin(altered),self.current)

    def test_wrong_evidence_pin_context_and_future_failure(self):
        self.reserve()
        with self.assertRaises(Hold):
            f.finish(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,self.current,
                     self.evidence,"f"*64)
        bad=f.Failure("wrong",self.plan.intent.context,"FAILED",NOW)
        with self.assertRaises(Hold):
            f.evidence_pin(self.plan,self.pin,bad)
        future=replace(bad,key="zip",observed_at=NOW+1)
        with self.assertRaises(Hold):
            self.project(future,f.evidence_pin(self.plan,self.pin,future))

    def test_oversize_failure_evidence_and_receipt_tampering(self):
        self.reserve()
        oversize=f.Failure("zip",self.plan.intent.context,"OVERSIZE",NOW,501)
        v=self.project(oversize,f.evidence_pin(self.plan,self.pin,oversize))
        self.assertTrue(v.stale)
        with self.assertRaises(Hold):
            f.evidence_pin(self.plan,self.pin,replace(oversize,reason="PARTIAL"))
        changed=replace(self.evidence,received_bytes=449)
        with self.assertRaises(Hold):
            f.finish(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,self.current,
                     changed,self.proof)
        self.assertIsNone(s.audit(self.sp,(),self.snapshot).latest)

    def test_failure_without_reservation_and_contradiction_after_commit(self):
        e=f.Failure("zip",self.plan.intent.context,"FAILED",NOW)
        proof=f.evidence_pin(self.plan,self.pin,e)
        with self.assertRaises(Hold):
            self.project(e,proof)
        self.reserve();self.finish()
        with self.assertRaises(Hold):
            self.project(e,proof)

    def test_stop_blocks_finish_but_not_stale_readback(self):
        self.reserve();self.other()
        self.control=c.record_control(self.cp,self.control,now=NOW+1,stop=True)
        with self.assertRaises(Hold):
            self.finish()
        e=f.Failure("zip",self.plan.intent.context,"DENIED",NOW+1)
        v=self.project(e,f.evidence_pin(self.plan,self.pin,e))
        self.assertTrue(v.stale);self.assertIsNone(v.observed_day)

    def test_tamper_later_event_and_snapshot_without_charge(self):
        self.reserve();self.other()
        with sqlite3.connect(self.bp) as db:
            db.execute("UPDATE reservations SET tip=? WHERE seq=2",("f"*64,))
        with self.assertRaises(Hold):
            self.finish()
        other=self.bp.with_name("fresh.sqlite");b.create(other,limits=LIMITS)
        s.append(self.sp,(),self.snapshot,self.target,self.plan.target)
        with self.assertRaises(Hold):
            f.project(self.cp,other,self.sp,self.control,self.plan,self.pin,self.origin)

    def test_process_exit_after_snapshot_commit_with_later_budget(self):
        self.reserve();self.other()
        code="""
import sys,os
from contextlib import ExitStack
from unittest.mock import patch
import sks_samrad_historical_membership_f4a as f
import sks_samrad_composed_fixture_d3c as c
import sks_daily_durable_budget_d3b as b
import sks_samrad_national_ledger_d3 as s
from test_sks_samrad_historical_membership_f4a import LIMITS,NOW,fixture,intent
with ExitStack() as stack:
    for name in ('socket.socket.connect','socket.create_connection','socket.getaddrinfo'):
        stack.enter_context(patch(name,side_effect=AssertionError('network forbidden')))
    cp,bp,sp,stage=sys.argv[1:]
    control=c._next(c.genesis(NOW-10,NOW+10),NOW,False)
    plan,evidence,_=fixture(b.genesis(LIMITS),s.genesis())
    pin=c.plan_pin(plan)
    current=b._advance(b._advance(plan.budget_before,b._encode(plan.intent)),b._encode(intent('other','planned_harvest',size=5)))
    def fault(current_stage):
        if current_stage==stage:
            os._exit(73)
    f.finish(cp,bp,sp,control,plan,pin,current,evidence,f.evidence_pin(plan,pin,evidence),fault=fault)
"""
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(p or ".").resolve()) for p in sys.path))
        for stage,stale in (("before_commit",True),("after_commit",False)):
            r=subprocess.run([sys.executable,"-B","-c",code,str(self.cp),str(self.bp),
                              str(self.sp),stage],env=env,capture_output=True,timeout=10)
            self.assertEqual(r.returncode,73,r.stderr.decode())
            self.assertEqual(self.project(self.evidence,self.proof).stale,stale)


if __name__=="__main__":
    unittest.main()
