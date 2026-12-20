"""Actual spawned workers and retained cleanup/rotation diagnostic rehearsals."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash
from scripts.lantmateriet_remote_head_anchor import _frame,_own
from scripts.lantmateriet_remote_anchor_supervisor_journal import _unseal
from scripts.lantmateriet_remote_anchor_generation_supervisor import GenerationSupervisor
from scripts.lantmateriet_remote_anchor_generation_deadline import (
    DeadlineGenerationSupervisor,provision,verify_observation,OBSERVATION,
    EVIDENCE,_CLEANUP,_launch,_check_evidence,
)
from tests.test_lantmateriet_remote_anchor_generation_supervisor import OBSERVER,LEDGER,ANCHOR
from tests.test_lantmateriet_remote_anchor_writer_rotation import (
    OLD,NEW,FENCER,SERVICE,SID,NOW,service,make,provision as provider_provision,
)

MODULE = "scripts.lantmateriet_remote_anchor_generation_deadline"
BUDGET = 1500


def journal(base):
    return DeadlineGenerationSupervisor(base/"supervisor",LEDGER,base/"witness",ANCHOR,
                                        provider=service(base/"provider"),observer=_own(OBSERVER))


def crash(base,request,after):
    j = journal(base)
    def launch(*args):
        if after:
            _launch(*args)
        os._exit(81)
    with patch(MODULE+"._launch",side_effect=launch):
        j.run(request,deadline_ms=3000)
    os._exit(99)


class DeadlineGenerationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.provider_path = self.base/"provider"
        provider_provision(self.provider_path,service_id=SID,writer_key=_own(OLD),
                           fence_key=_own(FENCER),service_key=_own(SERVICE))
        self.s = service(self.provider_path)
        provision(self.base/"supervisor",LEDGER,self.base/"witness",ANCHOR,
                  scope=self.s.scope,observer=_own(OBSERVER))
        self.raw = make(self.s,"CAS","a"*32)

    def open(self):
        j = journal(self.base)
        self.addCleanup(j.close)
        return j

    def challenge(self,j):
        return {"journal":_hash(j.binding),"scope":self.s.scope,"nonce":"b"*32,
                "request_sha256":_hash(self.raw),"issued":NOW,"expires":NOW+20}

    def observe(self,j):
        q = self.challenge(j)
        raw = j.observe(q,observer_key=OBSERVER,clock=lambda:NOW)
        b = verify_observation(q,raw,binding=j.binding,scope=self.s.scope,
                               observer=_own(OBSERVER),now=NOW)
        self.assertTrue(b["hold"])
        self.assertFalse(b["release"])
        return b

    def evidence(self,j):
        with sqlite3.connect(j.path) as db:
            a,o = [_unseal(raw) for (raw,) in db.execute("SELECT payload FROM event ORDER BY seq")]
        receipt = None if o["receipt"] is None else bytes.fromhex(o["receipt"])
        return _check_evidence(a,receipt,bytes.fromhex(o["cleanup"])),a,receipt

    def rotate(self):
        self.s.dispatch(make(self.s,"ROTATE","c"*32))

    def failcase(self,case,*,committed,phase,status="DEADLINE"):
        j = self.open()
        s = j.run(self.raw,case,deadline_ms=BUDGET)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertTrue(s.cleanup_confirmed)
        e,_,receipt = self.evidence(j)
        self.assertIsNone(receipt)
        self.assertEqual(e["phase"],phase)
        self.assertEqual(e["status"],status)
        if status=="DEADLINE":
            self.assertLess(e["elapsed_ms"],BUDGET+2000)
        self.assertEqual(self.s.status().event_count,int(committed))
        b = self.observe(j)
        self.assertIsNotNone(b["cleanup_sha256"])
        self.assertEqual(b["classification"],"EXACT_RECEIPT_KEEP_HOLD" if committed else "NO_EXACT_RECEIPT_KEEP_HOLD")
        with self.assertRaises(ActivationRejected):
            j.run(self.raw)
        j.close()
        j = self.open()
        self.assertEqual(j.status(),s)
        return e

    def test_exact_receipt_and_cleanup_after_rotation(self):
        j = self.open()
        s = j.run(self.raw,deadline_ms=3000)
        self.assertEqual(s.state,"RECEIPT_KEEP_HOLD")
        self.assertTrue(s.cleanup_confirmed)
        e,_,receipt = self.evidence(j)
        self.assertEqual(e["receipt_sha256"],_hash(receipt))
        self.rotate()
        b = self.observe(j)
        self.assertEqual((b["generation"],b["admitted_generation"]),(2,1))
        self.assertEqual(b["receipt_sha256"],_hash(receipt))
        self.assertIsNotNone(b["cleanup_sha256"])

    def test_before_dispatch_deadline(self):
        self.failcase("before",committed=False,phase="BEFORE_DISPATCH")

    def test_actual_transaction_rollback_on_kill(self):
        self.failcase("in-transaction",committed=False,phase="IN_TRANSACTION")

    def test_committed_lost_receipt(self):
        self.failcase("after-commit",committed=True,phase="COMMITTED")

    def test_result_before_hung_exit_rejected(self):
        self.failcase("after-result",committed=True,phase="RESULT")

    def test_sigterm_ignored_then_killed(self):
        e = self.failcase("ignore-term",committed=False,phase="BEFORE_DISPATCH")
        self.assertEqual(e["exit_code"],-9)

    def test_crash_after_result(self):
        e = self.failcase("crash-result",committed=True,phase="RESULT",status="REJECTED")
        self.assertEqual(e["exit_code"],76)

    def test_partial_result(self):
        self.failcase("partial-result",committed=True,phase="COMMITTED",status="REJECTED")

    def test_wrong_result(self):
        self.failcase("wrong-result",committed=True,phase="RESULT",status="REJECTED")

    def test_missing_result(self):
        self.failcase("missing-result",committed=True,phase="COMMITTED",status="REJECTED")

    def test_rotation_between_admission_and_real_spawn(self):
        j = self.open()
        def rotate_launch(*args):
            self.rotate()
            return _launch(*args)
        with patch(MODULE+"._launch",side_effect=rotate_launch):
            s = j.run(self.raw,deadline_ms=3000)
        self.assertEqual(s.state,"CLEANUP_KEEP_HOLD")
        self.assertEqual(self.evidence(j)[0]["exit_code"],77)
        self.assertEqual(self.s.status().event_count,1)
        b = self.observe(j)
        self.assertEqual(b["generation"],2)
        self.assertEqual(b["classification"],"NO_EXACT_RECEIPT_KEEP_HOLD")

    def test_stale_before_admission_no_spawn(self):
        self.rotate()
        j = self.open()
        with patch(MODULE+"._launch") as launch:
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            launch.assert_not_called()
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")

    def test_cleanup_unconfirmed_pending_no_second_launch(self):
        j = self.open()
        with patch(MODULE+"._launch",return_value=(None,None)) as launch:
            s = j.run(self.raw)
            with self.assertRaises(ActivationRejected):
                j.run(self.raw)
            launch.assert_called_once()
        self.assertEqual(s.state,"PENDING_KEEP_HOLD")
        self.assertFalse(s.cleanup_confirmed)
        self.assertIsNone(self.observe(j)["cleanup_sha256"])

    def actual_crash(self,after):
        p = mp.get_context("spawn").Process(target=crash,args=(self.base,self.raw,after))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,81)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        j = self.open()
        self.assertEqual(j.status().state,"PENDING_KEEP_HOLD")
        b = self.observe(j)
        self.assertEqual(b["classification"],"EXACT_RECEIPT_KEEP_HOLD" if after else "NO_EXACT_RECEIPT_KEEP_HOLD")
        self.assertIsNone(b["cleanup_sha256"])
        with self.assertRaises(ActivationRejected):
            j.run(self.raw)

    def test_actual_parent_death_before_spawn(self):
        self.actual_crash(False)

    def test_actual_parent_death_after_reap_before_outcome(self):
        self.actual_crash(True)

    def test_cleanup_binding_and_observation_semantics(self):
        j = self.open()
        j.run(self.raw,deadline_ms=3000)
        b,a,receipt = self.evidence(j)
        for mod in ({"release":True},{"deadline_ms":100},{"elapsed_ms":3000},{"request_sha256":"a"*64}):
            with self.subTest(mod=mod),self.assertRaises(ActivationRejected):
                _check_evidence(a,receipt,_frame(dict(b,**mod),_CLEANUP,EVIDENCE))
        q = self.challenge(j)
        diag = self.observe(j)
        with self.assertRaises(ActivationRejected):
            verify_observation(q,_frame(dict(diag,cleanup_sha256=None),OBSERVER,OBSERVATION),
                              binding=j.binding,scope=self.s.scope,observer=_own(OBSERVER),now=NOW)

    def test_prior_supervisor_cannot_open_new_identity(self):
        with self.assertRaises(ActivationRejected):
            GenerationSupervisor(self.base/"supervisor",LEDGER,self.base/"witness",ANCHOR,
                                 provider=self.s,observer=_own(OBSERVER))
