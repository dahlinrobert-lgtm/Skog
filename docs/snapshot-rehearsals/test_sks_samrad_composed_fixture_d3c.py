from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import subprocess
import sys
import sqlite3

import sks_samrad_composed_fixture_d3c as c
import sks_daily_durable_budget_d3b as b
import sks_samrad_national_ledger_d3 as s
import sks_samrad_national_checkpoint_d2 as d2
import sks_samrad_national_delta_d1 as d1
from sks_daily_semantic_parity_f3 import Hold
from sks_daily_route_policy_f1 import Receipt
from test_sks_daily_durable_budget_d3b import intent,LIMITS,NOW
from test_sks_daily_semantic_parity_f3 import pair


def fixture(before_b,before_s,history=(),day="2026-12-31",key="zip",change=False):
    i=intent(key,size=250 if change else 500)
    i=replace(i,context=replace(i.context,delivery_day=day))
    delivery=pair(i.context)[0]
    if change:
        delivery.rows[0]["attrs"]["status"]="closed"
    original="a"*64 if not change else "b"*64
    target=d1.freeze(delivery,original,original_preserved=True)
    evidence=c.Complete(key,delivery,Receipt(i.context,target.counts,target.counts,True,True,True),
                        original,200 if change else 450)
    plan=c.Plan(before_b,before_s,history,i,d2.witnesses((target,))[0])
    return plan,evidence,target


class Composition(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect","socket.create_connection","socket.getaddrinfo"):
            guard=patch(name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        self.cp=root/"control.sqlite";self.bp=root/"budget.sqlite";self.sp=root/"snapshot.sqlite"
        self.before_b=b.create(self.bp,limits=LIMITS)
        self.before_s=s.create(self.sp)
        self.origin=c.create_control(self.cp,NOW-10,NOW+10)
        self.control=c.record_control(self.cp,self.origin,now=NOW,stop=False)
        self.plan,self.evidence,self.target=fixture(self.before_b,self.before_s)
        self.pin=c.plan_pin(self.plan)

    def reserve(self,**kwargs):
        return c.reserve(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,**kwargs)

    def finish(self,evidence=None,**kwargs):
        return c.finish(self.cp,self.bp,self.sp,self.control,self.plan,self.pin,
                        evidence or self.evidence,**kwargs)

    def recover(self):
        r=c.reconcile(self.cp,self.bp,self.sp,self.control,self.plan,self.pin)
        self.assertFalse(r.production_authorized or r.dispatch_authorized or r.publication_authorized)
        return r

    def test_baseline_then_delta(self):
        self.assertEqual(self.recover().status,"NOT_STARTED_FIXTURE_ONLY")
        self.reserve()
        self.assertEqual(self.recover().status,"CHARGED_NO_SNAPSHOT_FIXTURE_ONLY")
        r=self.finish()
        self.assertEqual(r,self.recover())
        self.assertEqual(s.audit(self.sp,(self.plan.target,),r.snapshot_anchor).latest,self.target)
        # Another approved observation, same synthetic time window; budget shared.
        plan,evidence,target=fixture(r.budget_anchor,r.snapshot_anchor,(self.plan.target,),
                                    day="2027-01-01",key="zip2",change=True)
        pin=c.plan_pin(plan)
        charged=c.reserve(self.cp,self.bp,self.sp,self.control,plan,pin)
        self.assertEqual(charged.status,"RESERVED_FIXTURE_ONLY")
        r2=c.finish(self.cp,self.bp,self.sp,self.control,plan,pin,evidence)
        self.assertEqual(s.audit(self.sp,plan.history+(plan.target,),r2.snapshot_anchor).latest,target)
        with sqlite3.connect(self.sp) as conn:
            self.assertEqual(conn.execute("SELECT kind FROM ledger ORDER BY seq").fetchall(),
                             [("full",),("delta",)])

    def test_commit_without_reservation_and_bad_pin(self):
        with self.assertRaises(Hold):
            self.finish()
        with self.assertRaises(Hold):
            c.reserve(self.cp,self.bp,self.sp,self.control,self.plan,"f"*64)
        self.assertEqual(self.recover().status,"NOT_STARTED_FIXTURE_ONLY")

    def test_partial_bytes_wrong_receipt_and_digest_hold(self):
        self.reserve()
        for bad in (replace(self.evidence,delivery=replace(self.evidence.delivery,completeness_attested=False)),
                    replace(self.evidence,received_bytes=501),
                    replace(self.evidence,key="wrong"),
                    replace(self.evidence,receipt=replace(self.evidence.receipt,identity_ok=False)),
                    replace(self.evidence,receipt=replace(self.evidence.receipt,expected_counts=(0,0,0),
                                                         observed_counts=(0,0,0))),
                    replace(self.evidence,original_sha256="b"*64)):
            with self.subTest(bad=bad),self.assertRaises(Hold):
                self.finish(bad)
            self.assertEqual(self.recover().status,"CHARGED_NO_SNAPSHOT_FIXTURE_ONLY")
        self.assertEqual(len(b.audit(self.bp,self.recover().budget_anchor).journal),1)

    def test_stop_latched_and_clock_rollback(self):
        self.reserve()
        with self.assertRaises(Hold):
            c.record_control(self.cp,self.control,now=NOW-1,stop=False)
        stopped=c.record_control(self.cp,self.control,now=NOW+1,stop=True)
        with self.assertRaises(Hold):
            self.finish()
        self.control=stopped
        with self.assertRaises(Hold):
            self.finish()
        with self.assertRaises(Hold):
            c.record_control(self.cp,stopped,now=NOW+2,stop=False)
        self.assertEqual(self.recover().status,"CHARGED_NO_SNAPSHOT_FIXTURE_ONLY")

    def test_wrong_window_and_control_create_only(self):
        with self.assertRaises(FileExistsError):
            c.create_control(self.cp,NOW-10,NOW+10)
        altered=replace(self.plan,intent=replace(self.plan.intent,window_start=NOW-9))
        with self.assertRaises(Hold):
            c.reserve(self.cp,self.bp,self.sp,self.control,altered,c.plan_pin(altered))
        self.assertEqual(self.recover().status,"NOT_STARTED_FIXTURE_ONLY")

    def test_deadline_and_wrong_window(self):
        self.reserve()
        self.control=c.record_control(self.cp,self.control,now=NOW+6,stop=False)
        with self.assertRaises(Hold):
            self.finish()
        with self.assertRaises(Hold):
            c.record_control(self.cp,self.control,now=NOW+10,stop=False)
        self.assertEqual(self.recover().status,"CHARGED_NO_SNAPSHOT_FIXTURE_ONLY")

    def test_provider_stop_before_reservation(self):
        self.control=c.record_control(self.cp,self.control,now=NOW,stop=True)
        with self.assertRaises(Hold):
            self.reserve()
        self.assertEqual(self.recover().status,"NOT_STARTED_FIXTURE_ONLY")

    def test_no_fallback_snapshot_yet(self):
        plan=replace(self.plan,intent=replace(self.plan.intent,request=replace(
            self.plan.intent.request,route="FILE")))
        with self.assertRaises(Hold):
            c.plan_pin(plan)

    def test_duplicate_and_stale_anchor(self):
        self.reserve();self.finish()
        with self.assertRaises(Hold):
            self.reserve()
        with self.assertRaises(Hold):
            self.finish()
        self.assertEqual(self.recover().status,"COMMITTED_FIXTURE_ONLY")

    def test_unrelated_budget_advance_requires_review(self):
        charged=self.reserve()
        b.reserve(self.bp,charged.anchor,intent("other","planned_harvest",size=1))
        with self.assertRaises(Hold):
            self.finish()
        with self.assertRaises(Hold):
            self.recover()
        self.assertIsNone(s.audit(self.sp,(),self.before_s).latest)

    def test_snapshot_without_charge_is_rejected(self):
        s.append(self.sp,(),self.before_s,self.target,self.plan.target)
        with self.assertRaises(Hold):
            self.recover()

    def test_actual_process_exit_at_three_boundaries(self):
        code="""
import sys,os
from contextlib import ExitStack
from unittest.mock import patch
import sks_samrad_composed_fixture_d3c as c
import sks_daily_durable_budget_d3b as b
import sks_samrad_national_ledger_d3 as s
from test_sks_samrad_composed_fixture_d3c import fixture,LIMITS,NOW
with ExitStack() as stack:
    for name in ('socket.socket.connect','socket.create_connection','socket.getaddrinfo'):
        stack.enter_context(patch(name,side_effect=AssertionError('network forbidden')))
    cp,bp,sp,step,stage=sys.argv[1:]
    control=c._next(c.genesis(NOW-10,NOW+10),NOW,False)
    plan,evidence,_=fixture(b.genesis(LIMITS),s.genesis())
    pin=c.plan_pin(plan)
    def fault(current):
        if current==stage:
            os._exit(73)
    if step=='reserve':
        c.reserve(cp,bp,sp,control,plan,pin,fault=fault)
    else:
        c.finish(cp,bp,sp,control,plan,pin,evidence,fault=fault)
"""
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(p or ".").resolve()) for p in sys.path))
        for step,stage,status in (("reserve","after_commit","CHARGED_NO_SNAPSHOT_FIXTURE_ONLY"),
                                  ("finish","before_commit","CHARGED_NO_SNAPSHOT_FIXTURE_ONLY"),
                                  ("finish","after_commit","COMMITTED_FIXTURE_ONLY")):
            r=subprocess.run([sys.executable,"-B","-c",code,str(self.cp),str(self.bp),
                              str(self.sp),step,stage],env=env,capture_output=True,timeout=10)
            self.assertEqual(r.returncode,73,r.stderr.decode())
            self.assertEqual(self.recover().status,status)

    def test_stale_control_and_tamper(self):
        with sqlite3.connect(self.cp) as conn:
            conn.execute("UPDATE control SET tip=?",("f"*64,))
        with self.assertRaises(Hold):
            self.reserve()
        with self.assertRaises(Hold):
            self.recover()
        self.assertEqual(b.audit(self.bp,self.before_b).journal,())


if __name__=="__main__":
    unittest.main()
