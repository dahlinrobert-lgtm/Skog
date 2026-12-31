from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import sks_daily_durable_budget_d3b as d
import sks_daily_request_budget_f2 as f2
from sks_daily_route_policy_f1 import Observation
from sks_daily_semantic_parity_f3 import Hold
from test_sks_daily_request_budget_f2 import LIMITS,NOW,ticket
from test_sks_daily_route_policy_f1 import CTX,ROUTES


def intent(key="new",product="samrad",route="ZIP",at=NOW,size=100,timeout=5,
           observations=(),start=None,end=None,**flags):
    context=CTX if product=="samrad" else replace(CTX,product=product,layers=("features",))
    return d.Intent(context,ROUTES,observations,ticket(key,product,route,at,size,timeout),
                    at,at-10 if start is None else start,at+10 if end is None else end,**flags)


class DurableBudget(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect","socket.create_connection","socket.getaddrinfo"):
            guard=patch(target,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"budget.sqlite"
        self.origin=d.create(self.path,limits=LIMITS)

    def reserve(self,anchor,i,expected="reserved"):
        r=d.reserve(self.path,anchor,i)
        self.assertEqual(r.reason,expected)
        self.assertFalse(r.production_authorized or r.dispatch_authorized or r.snapshot_written)
        if expected!="reserved":
            self.assertEqual(r.anchor,anchor)
        return r

    def mutate(self,sql,params=()):
        with sqlite3.connect(self.path) as c:
            c.execute(sql,params)

    def test_create_only_and_missing(self):
        with self.assertRaises(FileExistsError):
            d.create(self.path,limits=LIMITS)
        with self.assertRaises(Hold):
            d.audit(self.path.with_name("missing.sqlite"),self.origin)
        self.assertEqual(d.audit(self.path,self.origin).journal,())

    def test_shared_provider_minute_restart_and_fallback(self):
        a=self.reserve(self.origin,intent("a","planned_harvest")).anchor
        obs=(Observation("ZIP","RESOURCE_UNAVAILABLE"),)
        a=self.reserve(a,intent("b","completed_harvest",at=NOW+1)).anchor
        self.reserve(a,intent("c",at=NOW+2),"provider_minute")
        r=self.reserve(a,intent("c",at=NOW+60))
        self.assertEqual(len(r.journal),3)

    def test_hour_and_day_across_windows(self):
        a=self.origin
        for n in range(4):
            a=self.reserve(a,intent(str(n),at=NOW+n*60)).anchor
        self.reserve(a,intent("hour",at=NOW+240),"provider_hour")
        a=self.reserve(a,intent("four","planned_harvest",at=NOW+3600)).anchor
        a=self.reserve(a,intent("five","completed_harvest",at=NOW+7200)).anchor
        self.reserve(a,intent("day","completed_harvest",at=NOW+10800),"provider_day")
        self.reserve(a,intent("boundary",at=NOW+86400))

    def test_product_and_bytes_limits(self):
        a=self.reserve(self.origin,intent("a",size=750)).anchor
        self.reserve(a,intent("b",at=NOW+61),"product_bytes")
        a=self.reserve(a,intent("b","planned_harvest",at=NOW+61,size=250)).anchor
        self.reserve(a,intent("c","completed_harvest",at=NOW+122),"provider_bytes")
        # New disposable ledger for per-product limit independent of bytes.
        path=self.path.with_name("product.sqlite")
        a=d.create(path,limits=LIMITS)
        for n in range(4):
            a=d.reserve(path,a,intent(str(n),at=NOW+n*4000,size=1)).anchor
        self.assertEqual(d.reserve(path,a,intent("fifth",at=NOW+16000,size=1)).reason,"product_day")

    def test_failed_attempt_not_refunded_and_no_key_retry(self):
        a=self.reserve(self.origin,intent("primary",size=700)).anchor
        obs=(Observation("ZIP","RESOURCE_UNAVAILABLE"),)
        self.reserve(a,intent("fallback",route="FILE",at=NOW+1,size=101,observations=obs,prior_keys=("primary",)),"product_bytes")
        a=self.reserve(a,intent("fallback",route="FILE",at=NOW+1,size=100,observations=obs,prior_keys=("primary",))).anchor
        self.reserve(a,intent("primary",at=NOW+61),"invalid_request")
        self.assertEqual(sum(r.max_bytes for r in d.audit(self.path,a).journal),800)

    def test_fallback_requires_matching_charged_prefix(self):
        obs=(Observation("ZIP","RESOURCE_UNAVAILABLE"),)
        self.reserve(self.origin,intent("file",route="FILE",observations=obs),
                     "prior_reservation_missing")
        a=self.reserve(self.origin,intent("zip")).anchor
        self.reserve(a,intent("file","planned_harvest","FILE",at=NOW+60,
                              observations=obs,prior_keys=("zip",)),
                     "prior_reservation_missing")
        a=self.reserve(a,intent("file",route="FILE",at=NOW+60,
                                observations=obs,prior_keys=("zip",))).anchor
        obs2=obs+(Observation("FILE","RESOURCE_UNAVAILABLE"),)
        self.reserve(a,intent("rest",route="REST",at=NOW+120,
                              observations=obs2,prior_keys=("file","zip")),
                     "prior_reservation_missing")
        r=self.reserve(a,intent("rest",route="REST",at=NOW+120,
                                observations=obs2,prior_keys=("zip","file")))
        self.assertEqual(len(r.journal),3)

    def test_route_provider_hold_deadline_and_clock(self):
        for status in ("DENIED","RATE_LIMIT","UNKNOWN","INVALID"):
            self.reserve(self.origin,intent(observations=(Observation("ZIP",status),)),"route_hold")
        self.reserve(self.origin,intent(provider_hold=True),"provider_hold")
        self.reserve(self.origin,intent(already_committed=True),"route_hold")
        self.reserve(self.origin,intent(timeout=11),"deadline")
        self.reserve(self.origin,intent(end=NOW),"invalid_window")
        a=self.reserve(self.origin,intent()).anchor
        self.reserve(a,intent("earlier",at=NOW-1),"invalid_journal")

    def test_policy_anchor_and_key_cannot_reset(self):
        a=self.reserve(self.origin,intent()).anchor
        with self.assertRaises(Hold):
            d.audit(self.path,replace(a,limits=replace(LIMITS,minute=3)))
        with self.assertRaises(Hold):
            d.reserve(self.path,self.origin,intent("other"))
        self.reserve(a,intent(at=NOW+86400),"invalid_request")

    def test_parallel_competing_writers_one_winner(self):
        barrier=threading.Barrier(2)
        def writer(i):
            barrier.wait(timeout=5)
            try:
                return self.reserve(self.origin,i)
            except Hold:
                return None
        candidates=(intent("a","planned_harvest"),intent("b","completed_harvest"))
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(writer,candidates))
        winners=[r for r in outcomes if r is not None]
        self.assertEqual(len(winners),1)
        self.assertEqual(len(d.audit(self.path,winners[0].anchor).journal),1)

    def test_actual_process_exit_and_reconcile(self):
        code="""
import os,sys
from contextlib import ExitStack
from unittest.mock import patch
import sks_daily_durable_budget_d3b as d
from test_sks_daily_durable_budget_d3b import intent,LIMITS
with ExitStack() as stack:
    for name in ('socket.socket.connect','socket.create_connection','socket.getaddrinfo'):
        stack.enter_context(patch(name,side_effect=AssertionError('network forbidden')))
    def fault(stage):
        if stage==sys.argv[2]:
            os._exit(73)
    d.reserve(sys.argv[1],d.genesis(LIMITS),intent(),fault=fault)
"""
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(p or ".").resolve()) for p in sys.path))
        for stage in ("after_insert","before_commit","after_commit"):
            result=subprocess.run([sys.executable,"-B","-c",code,str(self.path),stage],
                                  env=env,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,73,result.stderr.decode())
            r=d.reconcile(self.path,self.origin,intent())
            self.assertFalse(r.dispatch_authorized)
            if stage!="after_commit":
                self.assertEqual(r.status,"NOT_RESERVED_FIXTURE_ONLY")
                self.assertEqual(r.journal,())
            else:
                self.assertEqual(r.status,"ALREADY_RESERVED_FIXTURE_ONLY")
                self.assertEqual(len(r.journal),1)
                with self.assertRaises(Hold):
                    d.reconcile(self.path,self.origin,intent("different"))
                self.reserve(r.anchor,intent(),"invalid_request")

    def test_reconcile_does_not_skip_multiple_events(self):
        a=self.reserve(self.origin,intent()).anchor
        self.reserve(a,intent("second"))
        with self.assertRaises(Hold):
            d.reconcile(self.path,self.origin,intent())

    def test_corruption_missing_member_and_noncanonical(self):
        a=self.reserve(self.origin,intent()).anchor
        with sqlite3.connect(self.path) as c:
            raw=c.execute("SELECT event FROM reservations").fetchone()[0]
        self.mutate("UPDATE reservations SET event=?",(b" "+raw,))
        with self.assertRaises(Hold):
            d.audit(self.path,a)
        self.mutate("UPDATE reservations SET event=?",(raw,))
        self.mutate("UPDATE pointer SET tip=?",("f"*64,))
        with self.assertRaises(Hold):
            d.audit(self.path,a)
        self.mutate("UPDATE pointer SET tip=?",(a.sha256,))
        self.mutate("DELETE FROM reservations")
        with self.assertRaises(Hold):
            d.audit(self.path,a)

    def test_cap_and_busy_writer(self):
        a=self.reserve(self.origin,intent()).anchor
        with patch.object(d,"MAX_EVENTS",1):
            self.reserve(a,intent("next"),"ledger_capacity")
        with patch.object(d,"MAX_EVENT_BYTES",1),self.assertRaises(Hold):
            d.audit(self.path,a)
        with sqlite3.connect(self.path,isolation_level=None) as conn:
            conn.execute("BEGIN IMMEDIATE")
            with self.assertRaises(Hold):
                d.reserve(self.path,a,intent("other"))
            conn.rollback()
        self.assertEqual(len(d.audit(self.path,a).journal),1)


if __name__=="__main__":
    unittest.main()
