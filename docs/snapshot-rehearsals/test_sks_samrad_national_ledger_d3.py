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

import sks_samrad_national_ledger_d3 as d3
import sks_samrad_national_checkpoint_d2 as d2
from sks_daily_semantic_parity_f3 import Hold
from test_sks_samrad_national_checkpoint_d2 import cohort,freeze
from test_sks_daily_semantic_parity_f3 import pair


class DurableFixture(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect","socket.create_connection","socket.getaddrinfo"):
            guard=patch(target,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"synthetic.sqlite"
        self.origin=d3.create(self.path)
        self.states=cohort(9,3)
        self.w=d2.witnesses(self.states)

    def commit(self,i,anchor):
        return d3.append(self.path,self.w[:i],anchor,self.states[i],self.w[i])

    def baseline(self):
        return self.commit(0,self.origin).anchor

    def mutate(self,sql,params=()):
        with sqlite3.connect(self.path) as conn:
            conn.execute(sql,params)

    def test_create_only_and_missing(self):
        with self.assertRaises(FileExistsError):
            d3.create(self.path)
        with self.assertRaises(Hold):
            d3.audit(self.path.with_name("missing.sqlite"),(),self.origin)
        self.assertFalse(self.path.with_name("missing.sqlite").exists())
        self.assertEqual(d3.audit(self.path,(),self.origin).anchor,self.origin)

    def test_multiday_restart_and_checkpoint(self):
        anchor=self.origin
        for i in range(len(self.states)):
            result=self.commit(i,anchor)
            anchor=result.anchor
            self.assertEqual(result.latest,self.states[i])
        self.assertEqual(anchor.checkpoint_day,self.w[7].day)
        self.assertEqual(d3.audit(self.path,self.w,anchor).latest,self.states[-1])
        self.assertEqual(d3.audit(self.path,self.w,self.origin).anchor,anchor)
        with sqlite3.connect(self.path) as c:
            self.assertEqual(c.execute("SELECT seq FROM ledger WHERE kind='full'").fetchall(),[(1,),(8,)])

    def test_stale_cas_and_duplicate_day(self):
        a=self.baseline()
        with self.assertRaises(Hold):
            self.commit(0,self.origin)
        with self.assertRaises(Hold):
            d3.append(self.path,self.w[:1],a,self.states[0],self.w[0])
        self.assertEqual(d3.audit(self.path,self.w[:1],a).latest,self.states[0])

    def test_two_writers_one_winner(self):
        a=self.baseline()
        barrier=threading.Barrier(2)
        def writer():
            barrier.wait(timeout=5)
            try:
                self.commit(1,a)
                return "committed"
            except Hold:
                return "hold"
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=list(pool.map(lambda _:writer(),range(2)))
        self.assertCountEqual(outcomes,["committed","hold"])
        self.assertEqual(d3.audit(self.path,self.w[:2],a).latest,self.states[1])

    def test_competing_distinct_candidate_same_day(self):
        a=self.baseline()
        first=self.states[1]
        other=d3.d1._build(first.context,"f"*64,first.counts,first.rows)
        targets=(first,other)
        barrier=threading.Barrier(2)
        def writer(target):
            witness=d2.witnesses((target,))[0]
            barrier.wait(timeout=5)
            try:
                return d3.append(self.path,self.w[:1],a,target,witness)
            except Hold:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(writer,targets))
        winners=[r for r in result if r is not None]
        self.assertEqual(len(winners),1)
        win=winners[0]
        self.assertEqual(d3.audit(self.path,self.w[:1]+d2.witnesses((win.latest,)),a),win)
        loser=other if win.latest==first else first
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1]+d2.witnesses((loser,)),a)

    def test_missing_ledger_member_not_fallback(self):
        a=self.baseline()
        self.mutate("DELETE FROM ledger WHERE seq=1")
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1],a)
        with self.assertRaises(Hold):
            d3.audit(self.path,(),self.origin)

    def test_rollback_after_blob_and_before_commit(self):
        a=self.baseline()
        for stage in ("after_blob","before_commit"):
            def fault(current):
                if current==stage:
                    raise RuntimeError("synthetic interrupt")
            with self.assertRaises(RuntimeError):
                d3.append(self.path,self.w[:1],a,self.states[1],self.w[1],fault=fault)
            self.assertEqual(d3.audit(self.path,self.w[:1],a).latest,self.states[0])
        self.commit(1,a)

    def test_hard_process_exit_before_commit_and_lost_receipt(self):
        a=self.baseline()
        code="""
import os,sys
from unittest.mock import patch
from contextlib import ExitStack
import sks_samrad_national_ledger_d3 as d3
import sks_samrad_national_checkpoint_d2 as d2
from test_sks_samrad_national_checkpoint_d2 import cohort
with ExitStack() as stack:
    for name in ('socket.socket.connect','socket.create_connection','socket.getaddrinfo'):
        stack.enter_context(patch(name,side_effect=AssertionError('network forbidden')))
    states=cohort(9,3); w=d2.witnesses(states)
    anchor=d3.audit(sys.argv[1],w[:1],d3.genesis()).anchor
    def fault(stage):
        if stage==sys.argv[2]:
            os._exit(73)
    d3.append(sys.argv[1],w[:1],anchor,states[1],w[1],fault=fault)
"""
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(p or ".").resolve()) for p in sys.path))
        for stage in ("after_blob","before_commit","after_commit"):
            result=subprocess.run([sys.executable,"-B","-c",code,str(self.path),stage],
                                  env=env,capture_output=True,timeout=10)
            self.assertEqual(result.returncode,73,result.stderr.decode())
            if stage!="after_commit":
                self.assertEqual(d3.audit(self.path,self.w[:1],a).latest,self.states[0])
            else:
                recovered=d3.audit(self.path,self.w[:2],a)
                self.assertEqual(recovered.latest,self.states[1])
                with self.assertRaises(Hold):
                    self.commit(1,a)

    def test_orphan_detected_not_adopted_or_deleted(self):
        a=self.baseline()
        self.mutate("INSERT INTO blobs VALUES (?,?)",("f"*64,b"orphan"))
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1],a)
        with self.assertRaises(Hold):
            self.commit(1,a)
        with sqlite3.connect(self.path) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM blobs").fetchone(),(2,))

    def test_tampered_blob_and_pointer(self):
        a=self.baseline()
        with sqlite3.connect(self.path) as c:
            raw=c.execute("SELECT payload FROM blobs").fetchone()[0]
        self.mutate("UPDATE blobs SET payload=?",(raw+b"x",))
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1],a)
        self.mutate("UPDATE blobs SET payload=?",(raw,))
        self.mutate("UPDATE pointer SET tip=?",("f"*64,))
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1],a)

    def test_earlier_ledger_corruption_detected_after_checkpoint(self):
        a=self.origin
        for i in range(9):
            a=self.commit(i,a).anchor
        self.mutate("UPDATE ledger SET previous=? WHERE seq=1",("f"*64,))
        with self.assertRaises(Hold):
            d3.audit(self.path,self.w,a)

    def test_wrong_witness_and_anchor(self):
        a=self.baseline()
        for w,anchor in ((replace(self.w[0],sha256="f"*64),a),
                         (self.w[0],replace(a,sha256="f"*64))):
            with self.assertRaises(Hold):
                d3.audit(self.path,(w,),anchor)
        with self.assertRaises(Hold):
            d3.append(self.path,self.w[:1],a,self.states[1],replace(self.w[1],sha256="f"*64))

    def test_rekey_and_partial_do_not_advance(self):
        a,b=pair()[0],pair()[0]
        b=replace(b,context=replace(b.context,delivery_day="2027-01-01"))
        b.rows[0]["stable_id"]="aaaaaaaa-1111-4111-8111-111111111111"
        states=(freeze(a),freeze(b));w=d2.witnesses(states)
        anchor=d3.append(self.path,(),self.origin,states[0],w[0]).anchor
        with self.assertRaises(Hold):
            d3.append(self.path,w[:1],anchor,states[1],w[1])
        with self.assertRaises(Hold):
            freeze(replace(b,completeness_attested=False))
        self.assertEqual(d3.audit(self.path,w[:1],anchor).latest,states[0])

    def test_total_limit_and_lock_hold(self):
        a=self.baseline()
        with patch.object(d3,"MAX_TOTAL",1),self.assertRaises(Hold):
            d3.audit(self.path,self.w[:1],a)
        with sqlite3.connect(self.path,isolation_level=None) as conn:
            conn.execute("BEGIN IMMEDIATE")
            with self.assertRaises(Hold):
                self.commit(1,a)
            conn.rollback()
        self.assertEqual(d3.audit(self.path,self.w[:1],a).latest,self.states[0])


if __name__=="__main__":
    unittest.main()
