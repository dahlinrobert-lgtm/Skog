"""Actual cross-commit process death and separately retained rollback-domain tests."""
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_json
from scripts.lantmateriet_reader_head_anchor import HeadAnchor
from scripts.lantmateriet_remote_anchor_supervisor_journal import _seal,Result
from scripts.lantmateriet_remote_anchor_supervisor_witness import (
    WitnessedSupervisorJournal,provision_pair,_anchor_binding,
)
from scripts.lantmateriet_remote_anchor_worker import rehearse

LEDGER = "1"*64
ANCHOR = "2"*64
NONCE = "a"*32
OTHER = "b"*32
BUDGET = 2500
JOURNAL_MODULE = "scripts.lantmateriet_remote_anchor_supervisor_journal"


def crash(root,anchor_path,when):
    j = WitnessedSupervisorJournal(root,LEDGER,anchor_path,ANCHOR)
    original = j.anchor.advance
    def advance(before,after):
        if when=="before-admission-witness" and after[0]==1:
            os._exit(81)
        if when=="before-outcome-witness" and after[0]==2:
            os._exit(84)
        original(before,after)
        if when=="after-admission-witness" and after[0]==1:
            os._exit(82)
        if when=="after-outcome-witness" and after[0]==2:
            os._exit(85)
    j.anchor.advance = advance
    if when=="after-admission-commit":
        with patch(JOURNAL_MODULE+".rehearse",side_effect=lambda *a,**k:os._exit(83)):
            j.run(NONCE,"ok",deadline_ms=BUDGET)
    else:
        j.run(NONCE,"ok",deadline_ms=BUDGET)
        if when=="after-outcome-commit":
            os._exit(86)
    os._exit(99)


def backup(src,dst):
    with sqlite3.connect(src) as db,sqlite3.connect(dst) as target:
        db.backup(target)


@unittest.skipUnless(sys.platform=="linux","local SQLite and flock fixture")
class WitnessedSupervisorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base/"journal"
        self.path = self.root/"supervisor.sqlite"
        self.anchor = self.base/"retained.sqlite"
        provision_pair(self.root,LEDGER,self.anchor,ANCHOR)

    def open(self):
        j = WitnessedSupervisorJournal(self.root,LEDGER,self.anchor,ANCHOR)
        self.addCleanup(j.close)
        return j

    def counts(self):
        with sqlite3.connect(self.path) as db,sqlite3.connect(self.anchor) as ad:
            return (db.execute("SELECT COUNT(*) FROM event").fetchone()[0],
                    ad.execute("SELECT COUNT(*) FROM anchor").fetchone()[0])

    def denied(self):
        with patch(JOURNAL_MODULE+".rehearse") as launch:
            with self.assertRaises((ActivationRejected,FileNotFoundError)):
                self.open()
            launch.assert_not_called()

    def used(self,state):
        j = self.open()
        s = j.status()
        self.assertEqual(s.state,state)
        self.assertTrue(s.hold)
        self.assertFalse(s.release_authorized)
        with patch(JOURNAL_MODULE+".rehearse") as launch:
            for n in (NONCE,OTHER):
                with self.assertRaises(ActivationRejected):
                    j.run(n,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()
        j.close()
        return s

    def actual_crash(self,when,code):
        p = mp.get_context("spawn").Process(target=crash,args=(self.root,self.anchor,when))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,code)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def complete(self):
        j = self.open()
        s = j.run(NONCE,"ok",deadline_ms=BUDGET)
        self.assertEqual(s.state,"CONFIRMED_CLEANUP_KEEP_HOLD")
        self.assertEqual(self.counts(),(2,2))
        j.close()
        return s

    def test_exact_paired_history_and_restart(self):
        self.assertEqual(self.complete(),self.used("CONFIRMED_CLEANUP_KEEP_HOLD"))
        self.assertEqual(self.counts(),(2,2))

    def test_death_before_admission_witness_no_spawn(self):
        self.actual_crash("before-admission-witness",81)
        self.assertEqual(self.counts(),(0,0))
        self.assertFalse((self.root/"worker").exists())
        # No admission committed in either store, so virgin fixture remains.
        j = self.open()
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        self.assertTrue(j.run(NONCE,"ok",deadline_ms=BUDGET).hold)

    def test_death_after_admission_witness_before_journal_commit(self):
        self.actual_crash("after-admission-witness",82)
        self.assertEqual(self.counts(),(0,1))
        self.assertFalse((self.root/"worker").exists())
        self.denied()

    def test_death_after_paired_admission_before_spawn(self):
        self.actual_crash("after-admission-commit",83)
        self.assertEqual(self.counts(),(1,1))
        self.assertFalse((self.root/"worker").exists())
        self.used("PENDING_KEEP_HOLD")

    def test_death_before_outcome_witness(self):
        self.actual_crash("before-outcome-witness",84)
        self.assertEqual(self.counts(),(1,1))
        self.assertTrue((self.root/"worker"/"anchor.sqlite").exists())
        self.used("PENDING_KEEP_HOLD")

    def test_death_after_outcome_witness_before_journal_commit(self):
        self.actual_crash("after-outcome-witness",85)
        self.assertEqual(self.counts(),(1,2))
        self.assertTrue((self.root/"worker"/"anchor.sqlite").exists())
        self.denied()

    def test_death_after_outcome_commit(self):
        self.actual_crash("after-outcome-commit",86)
        self.assertEqual(self.counts(),(2,2))
        self.used("CONFIRMED_CLEANUP_KEEP_HOLD")

    def test_actual_whole_supervisor_directory_rollback(self):
        old = self.base/"old-root"
        shutil.copytree(self.root,old)
        self.complete()
        self.root.rename(self.base/"completed-root")
        old.rename(self.root)  # worker directory also rolled back
        self.assertEqual(self.counts(),(0,2))
        self.denied()

    def test_anchor_only_rollback(self):
        old = self.base/"old-anchor.sqlite"
        backup(self.anchor,old)
        self.complete()
        os.replace(old,self.anchor)
        self.assertEqual(self.counts(),(2,0))
        self.denied()

    def test_admission_snapshot_rollback_does_not_hide_outcome(self):
        j = self.open()
        old = self.base/"admission.sqlite"
        def save(*args,**kwargs):
            backup(self.path,old)
            return rehearse(*args,**kwargs)
        with patch(JOURNAL_MODULE+".rehearse",side_effect=save):
            j.run(NONCE,"ok",deadline_ms=BUDGET)
        j.close()
        os.replace(old,self.path)
        self.assertEqual(self.counts(),(1,2))
        self.denied()

    def test_same_count_valid_signed_different_outcome(self):
        self.complete()
        j = self.open()
        with sqlite3.connect(self.path) as db:
            raw = db.execute("SELECT payload FROM event WHERE seq=1").fetchone()[0]
            other = j._outcome(raw,_json(raw)["body"],
                               Result("CLEANUP_UNCONFIRMED","STARTING",None,0,None,None))
            db.execute("UPDATE event SET payload=? WHERE seq=2",(_seal(other),))
        j.close()
        self.denied()

    def test_same_final_head_changed_anchor_prefix(self):
        self.complete()
        with sqlite3.connect(self.anchor) as db:
            db.execute("UPDATE anchor SET digest=? WHERE seq=1",("e"*64,))
            db.execute("UPDATE anchor SET previous=? WHERE seq=2",("e"*64,))
        self.denied()  # full prefix, not just latest count/digest

    def test_anchor_failure_before_admission_does_not_launch(self):
        j = self.open()
        with patch.object(j.anchor,"advance",side_effect=OSError("fixture")),patch(JOURNAL_MODULE+".rehearse") as launch:
            with self.assertRaises(OSError):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()
        self.assertEqual(self.counts(),(0,0))

    def test_anchor_commit_then_lost_ack_prevents_dispatch(self):
        j = self.open()
        original = j.anchor.advance
        def lost(before,after):
            original(before,after)
            raise TimeoutError("fixture lost anchor acknowledgement")
        with patch.object(j.anchor,"advance",side_effect=lost),patch(JOURNAL_MODULE+".rehearse") as launch:
            with self.assertRaises(TimeoutError):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()
        j.close()
        self.assertEqual(self.counts(),(0,1))
        self.denied()

    def test_actual_late_receipt_remains_witnessed_hold(self):
        j = self.open()
        s = j.run(NONCE,"after-result",deadline_ms=BUDGET)
        self.assertTrue(s.hold)
        with sqlite3.connect(self.path) as db:
            raw = db.execute("SELECT payload FROM event WHERE seq=2").fetchone()[0]
        r = _json(raw)["body"]["result"]
        self.assertEqual(r["status"],"DEADLINE")
        self.assertIsNone(r["receipt"])
        j.close()
        self.assertEqual(self.counts(),(2,2))
        self.used("CONFIRMED_CLEANUP_KEEP_HOLD")

    def test_replaced_anchor_after_open_denies_dispatch(self):
        j = self.open()
        old = self.base/"old-anchor"
        os.replace(self.anchor,old)
        shutil.copyfile(old,self.anchor)
        with patch(JOURNAL_MODULE+".rehearse") as launch:
            with self.assertRaises(ActivationRejected):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()

    def test_anchor_lock_and_missing_identity(self):
        a = HeadAnchor(self.anchor,_anchor_binding(LEDGER,ANCHOR))
        try:
            with self.assertRaises(BlockingIOError):
                self.open()
        finally:
            a.close()
        with self.assertRaises(ActivationRejected):
            WitnessedSupervisorJournal(self.root,LEDGER,self.anchor,"3"*64)
        self.anchor.unlink()
        self.denied()

    def test_no_alias_or_reprovision(self):
        with self.assertRaises(ActivationRejected):
            provision_pair(self.root,LEDGER,self.anchor,ANCHOR)
        with self.assertRaises(ActivationRejected):
            WitnessedSupervisorJournal(self.root,LEDGER,self.path,ANCHOR)
        alias = self.base/"alias.sqlite"
        os.link(self.anchor,alias)
        with self.assertRaises(ActivationRejected):
            self.open()
        alias.unlink()
        alias.symlink_to(self.anchor)
        with self.assertRaises(ActivationRejected):
            WitnessedSupervisorJournal(self.root,LEDGER,alias,ANCHOR)

    def test_coordinated_rollback_is_explicitly_outside_model(self):
        old_root,old_anchor = self.base/"old-root",self.base/"old-anchor"
        shutil.copytree(self.root,old_root)
        backup(self.anchor,old_anchor)
        self.complete()
        self.root.rename(self.base/"completed-root")
        old_root.rename(self.root)
        os.replace(old_anchor,self.anchor)
        # Both stores reverted: no external fact remains. Do not launch.
        self.assertEqual(self.open().status().state,"EMPTY_KEEP_HOLD")


if __name__=="__main__":
    unittest.main()
