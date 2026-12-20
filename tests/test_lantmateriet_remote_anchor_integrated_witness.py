"""Actual integrated provider/supervisor witness boundary rehearsals."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash
from scripts.lantmateriet_remote_head_anchor import _frame,_own
from scripts.lantmateriet_remote_anchor_generation_deadline import DeadlineGenerationSupervisor
from scripts.lantmateriet_remote_anchor_integrated_witness import (
    IntegratedWitnessSupervisor,provision,verify_observation,OBSERVATION,_launch_integrated,
)
from tests.test_lantmateriet_remote_anchor_provider_witness import service,fresh,backup,WID
from tests.test_lantmateriet_remote_anchor_generation_supervisor import OBSERVER,LEDGER,ANCHOR
from tests.test_lantmateriet_remote_anchor_writer_rotation import OLD,NEW,NOW,make

MODULE = "scripts.lantmateriet_remote_anchor_integrated_witness"
BUDGET = 1500


def journal(base):
    return IntegratedWitnessSupervisor(base/"supervisor",LEDGER,base/"supervisor-witness",ANCHOR,
                                         provider=service(base),observer=_own(OBSERVER))


def parent_death(base,request,after):
    j = journal(base)
    def launch(*args):
        if after:
            _launch_integrated(*args)
        os._exit(81)
    with patch(MODULE+"._launch_integrated",side_effect=launch):
        j.run(request,deadline_ms=3000)
    os._exit(99)


class IntegratedWitnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        fresh(self.base)
        self.s = service(self.base)
        provision(self.base/"supervisor",LEDGER,self.base/"supervisor-witness",ANCHOR,
                  provider=self.s,observer=_own(OBSERVER))
        self.raw = make(self.s,"CAS","a"*32)

    def open(self):
        j = journal(self.base)
        self.addCleanup(j.close)
        return j

    def counts(self):
        result = []
        for path,table in (("provider","event"),("witness","anchor"),
                           ("supervisor/supervisor.sqlite","event"),("supervisor-witness","anchor")):
            with sqlite3.connect(self.base/path) as db:
                result.append(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0])
        return tuple(result)

    def q(self,j):
        return {"journal":_hash(j.binding),"scope":self.s.scope,"nonce":"b"*32,
                "request_sha256":_hash(self.raw),"issued":NOW,"expires":NOW+20}

    def observe(self,j):
        q = self.q(j)
        raw = j.observe(q,observer_key=OBSERVER,clock=lambda:NOW)
        b = verify_observation(q,raw,binding=j.binding,scope=self.s.scope,observer=_own(OBSERVER),now=NOW)
        self.assertTrue(b["hold"])
        self.assertFalse(b["release"])
        return b

    def rotate(self):
        self.s.dispatch(make(self.s,"ROTATE","c"*32))

    def test_four_store_success_then_rotation(self):
        j = self.open()
        s = j.run(self.raw,deadline_ms=3000)
        self.assertEqual(s.state,"RECEIPT_KEEP_HOLD")
        self.assertEqual(self.counts(),(1,1,2,2))
        self.rotate()
        b = self.observe(j)
        self.assertEqual((b["admitted_provider_prefix"][0],b["outcome_provider_prefix"][0],
                          b["provider_prefix"][0]),(0,1,2))
        self.assertEqual(b["generation"],2)
        j.close()
        self.assertEqual(self.open().status(),s)

    def test_timeout_before_commit_rolls_back_both(self):
        j = self.open()
        s = j.run(self.raw,"in-transaction",deadline_ms=BUDGET)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertEqual(self.counts(),(0,0,2,2))
        self.assertEqual(self.observe(j)["classification"],"NO_EXACT_RECEIPT_KEEP_HOLD")

    def test_timeout_after_witness_before_provider_commit(self):
        j = self.open()
        with self.assertRaises(ActivationRejected):
            j.run(self.raw,"after-witness",deadline_ms=BUDGET)
        self.assertEqual(self.counts(),(0,1,1,1))
        with self.assertRaises(ActivationRejected):
            j.status()
        with self.assertRaises(ActivationRejected):
            self.observe(j)
        with patch(MODULE+"._launch_integrated") as launch:
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            launch.assert_not_called()

    def test_timeout_after_provider_commit_retains_uncertain_receipt(self):
        j = self.open()
        s = j.run(self.raw,"after-commit",deadline_ms=BUDGET)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertEqual(self.counts(),(1,1,2,2))
        self.assertEqual(self.observe(j)["classification"],"EXACT_RECEIPT_KEEP_HOLD")

    def test_hung_after_result_no_accepted_receipt(self):
        j = self.open()
        s = j.run(self.raw,"after-result",deadline_ms=BUDGET)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertEqual(self.counts(),(1,1,2,2))

    def test_rotation_between_admission_and_child(self):
        j = self.open()
        def rotate_launch(*args):
            self.rotate()
            return _launch_integrated(*args)
        with patch(MODULE+"._launch_integrated",side_effect=rotate_launch):
            s = j.run(self.raw,deadline_ms=3000)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertEqual(self.counts(),(1,1,2,2))
        self.assertEqual(self.observe(j)["classification"],"NO_EXACT_RECEIPT_KEEP_HOLD")

    def test_same_head_signed_fork_between_admission_and_spawn_denied(self):
        fork = self.base/"fork"
        fork.mkdir()
        for name in ("provider","witness"):
            backup(self.base/name,fork/name)
        other = service(fork)
        other.dispatch(make(other,"CAS","d"*32))
        self.s.dispatch(self.raw)
        self.assertEqual(self.s.status(),other.status())
        self.raw = make(self.s,"CAS","e"*32,after=[2,"b"*64])
        j = self.open()
        def fork_launch(*args):
            for name in ("provider","witness"):
                backup(fork/name,self.base/name)
            return _launch_integrated(*args)
        with patch(MODULE+"._launch_integrated",side_effect=fork_launch):
            with self.assertRaises(ActivationRejected):
                j.run(self.raw,deadline_ms=3000)
        self.assertEqual(self.counts(),(1,1,1,1))

    def test_provider_only_rollback_before_spawn(self):
        backup(self.base/"provider",self.base/"old-provider")
        self.rotate()
        self.raw = make(self.s,"CAS","a"*32,writer=NEW)
        j = self.open()
        def rollback_launch(*args):
            backup(self.base/"old-provider",self.base/"provider")
            return _launch_integrated(*args)
        with patch(MODULE+"._launch_integrated",side_effect=rollback_launch):
            with self.assertRaises(ActivationRejected):
                j.run(self.raw,deadline_ms=3000)
        self.assertEqual(self.counts(),(0,1,1,1))

    def test_provider_witness_only_rollback_after_outcome(self):
        backup(self.base/"witness",self.base/"old-witness")
        j = self.open()
        j.run(self.raw,deadline_ms=3000)
        backup(self.base/"old-witness",self.base/"witness")
        with self.assertRaises(ActivationRejected):
            self.observe(j)
        self.assertEqual(self.counts(),(1,0,2,2))

    def test_coordinated_provider_pair_rollback_detected_by_outcome_prefix(self):
        for name in ("provider","witness"):
            backup(self.base/name,self.base/("old-"+name))
        j = self.open()
        j.run(self.raw,"after-commit",deadline_ms=BUDGET)
        for name in ("provider","witness"):
            backup(self.base/("old-"+name),self.base/name)
        self.assertEqual(self.s.status().event_count,0)  # provider pair alone accepts old prefix
        with self.assertRaises(ActivationRejected):
            j.status()
        with self.assertRaises(ActivationRejected):
            self.observe(j)
        self.assertEqual(self.counts(),(0,0,2,2))

    def test_supervisor_witness_only_rollback_denied(self):
        backup(self.base/"supervisor-witness",self.base/"old-supervisor-witness")
        j = self.open()
        j.run(self.raw,deadline_ms=3000)
        backup(self.base/"old-supervisor-witness",self.base/"supervisor-witness")
        with self.assertRaises(ActivationRejected):
            j.status()

    def test_supervisor_only_rollback_denied(self):
        backup(self.base/"supervisor"/"supervisor.sqlite",self.base/"old-journal")
        j = self.open()
        j.run(self.raw,deadline_ms=3000)
        backup(self.base/"old-journal",j.path)
        with self.assertRaises(ActivationRejected):
            j.status()

    def test_unconfirmed_cleanup_pending_no_retry(self):
        j = self.open()
        with patch(MODULE+"._launch_integrated",return_value=(None,None)) as launch:
            s = j.run(self.raw)
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            launch.assert_called_once()
        self.assertEqual(s.state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.counts(),(0,0,1,1))
        self.assertIsNone(self.observe(j)["outcome_provider_prefix"])

    def actual_parent_death(self,after):
        p = mp.get_context("spawn").Process(target=parent_death,args=(self.base,self.raw,after))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,81)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assertEqual(self.counts(),(int(after),int(after),1,1))
        j = self.open()
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        self.assertEqual(self.observe(j)["classification"],"EXACT_RECEIPT_KEEP_HOLD" if after else "NO_EXACT_RECEIPT_KEEP_HOLD")

    def test_parent_death_before_spawn(self):
        self.actual_parent_death(False)

    def test_parent_death_after_reap_before_outcome(self):
        self.actual_parent_death(True)

    def test_wrong_signed_observation_prefix_rejected(self):
        j = self.open()
        j.run(self.raw,deadline_ms=3000)
        b = self.observe(j)
        q = self.q(j)
        for mod in ({"provider_prefix":[0,"a"*64]},{"outcome_provider_prefix":None},{"cleanup_sha256":None}):
            with self.subTest(mod=mod),self.assertRaises(ActivationRejected):
                verify_observation(q,_frame(dict(b,**mod),OBSERVER,OBSERVATION),
                              binding=j.binding,scope=self.s.scope,observer=_own(OBSERVER),now=NOW)

    def test_legacy_supervisor_cannot_open_witnessed_provider(self):
        with self.assertRaises(ActivationRejected):
            DeadlineGenerationSupervisor(self.base/"supervisor",LEDGER,self.base/"supervisor-witness",ANCHOR,
                                         provider=self.s,observer=_own(OBSERVER))

    def test_exact_dispatch_prefix_required(self):
        with self.s._transaction() as db:
            old = list(self.s._history(db)[0])
        self.rotate()
        raw = make(self.s,"CAS","a"*32,writer=NEW)
        with self.assertRaises(ActivationRejected):
            self.s.dispatch_at_prefix(raw,old)
        self.assertEqual(self.counts(),(1,1,0,0))
