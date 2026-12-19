"""Actual supervisor process death at durable boundaries, offline only."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_activation import ActivationRejected,_hash,_json
from scripts.lantmateriet_remote_anchor_worker import rehearse,Result,_fixture
from scripts.lantmateriet_remote_anchor_supervisor_journal import (
    SupervisorJournal,provision,_seal,MAX_RECORD,
)

LEDGER = "1"*64
NONCE = "a"*32
NEXT = "b"*32
BUDGET = 2500
MODULE = "scripts.lantmateriet_remote_anchor_supervisor_journal"


def crash(root, when):
    journal = SupervisorJournal(root,LEDGER)
    if when == "before-spawn":
        with patch(MODULE+".rehearse",side_effect=lambda *a,**k:os._exit(81)):
            journal.run(NONCE,"ok",deadline_ms=BUDGET)
    if when == "after-worker":
        def fail(*a,**kw):
            rehearse(*a,**kw)
            os._exit(82)
        with patch(MODULE+".rehearse",side_effect=fail):
            journal.run(NONCE,"ok",deadline_ms=BUDGET)
    if when == "before-outcome-commit":
        append = journal._append
        def fail(db,seq,body):
            append(db,seq,body)
            if seq==2:
                os._exit(83)
        journal._append = fail
        journal.run(NONCE,"ok",deadline_ms=BUDGET)
    if when == "after-outcome-commit":
        journal.run(NONCE,"ok",deadline_ms=BUDGET)
        os._exit(84)
    os._exit(99)


def competing(root,started,go):
    j = SupervisorJournal(root,LEDGER)
    def delayed(*args,**kw):
        started.set()  # admission already committed, parent still holds flock
        if not go.wait(8):
            os._exit(94)
        return rehearse(*args,**kw)
    with patch(MODULE+".rehearse",side_effect=delayed):
        j.run(NONCE,"ok",deadline_ms=BUDGET)
    j.close()


@unittest.skipUnless(sys.platform=="linux","local SQLite and flock fixture")
class SupervisorJournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"once"
        provision(self.root,LEDGER)
        self.path = self.root/"supervisor.sqlite"
        self.worker = self.root/"worker"

    def open(self):
        j = SupervisorJournal(self.root,LEDGER)
        self.addCleanup(j.close)
        return j

    def rows(self):
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT seq,payload FROM event ORDER BY seq").fetchall()

    def assert_hold(self,state):
        j = self.open()
        s = j.status()
        self.assertEqual(s.state,state)
        self.assertTrue(s.hold)
        self.assertFalse(s.release_authorized)
        before = self.rows()
        with patch(MODULE+".rehearse") as launch:
            for nonce in (NONCE,NEXT):
                with self.assertRaises(ActivationRejected):
                    j.run(nonce,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()
        self.assertEqual(self.rows(),before)
        j.close()
        return s

    def actual_crash(self,when,code):
        p = mp.get_context("spawn").Process(target=crash,args=(self.root,when))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,code)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def assert_worker_committed(self):
        _,_,_,_,_,after,_,reply = _fixture(NONCE)
        for label in ("client","service"):
            with sqlite3.connect(self.worker/(label+".sqlite")) as db:
                rows = db.execute("SELECT phase,frame FROM event ORDER BY seq").fetchall()
                self.assertEqual([x[0] for x in rows],["REQUEST","RECEIPT"])
                self.assertEqual(rows[1][1],reply)
        from scripts.lantmateriet_reader_head_anchor import HeadAnchor
        a = HeadAnchor(self.worker/"anchor.sqlite",_fixture(NONCE)[0],observation_only=True)
        try:
            a.verify(after)
        finally:
            a.close()

    def test_clean_outcome_restart_still_hold(self):
        j = self.open()
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        s = j.run(NONCE,"ok",deadline_ms=BUDGET)
        self.assertTrue(s.cleanup_confirmed)
        self.assertEqual(s.state,"CONFIRMED_CLEANUP_KEEP_HOLD")
        self.assertEqual(s.request_sha256,_hash(_fixture(NONCE)[6]))
        self.assertEqual(s.outcome_sha256,_hash(self.rows()[1][1]))
        self.assert_worker_committed()
        j.close()
        self.assertEqual(self.assert_hold(s.state),s)

    def test_parent_death_after_admission_before_spawn(self):
        self.actual_crash("before-spawn",81)
        self.assertFalse(self.worker.exists())
        self.assertEqual(len(self.rows()),1)
        self.assertFalse(self.assert_hold("PENDING_KEEP_HOLD").cleanup_confirmed)

    def test_parent_death_after_actual_completed_worker(self):
        self.actual_crash("after-worker",82)
        self.assert_worker_committed()
        self.assertEqual(len(self.rows()),1)
        self.assertFalse(self.assert_hold("PENDING_KEEP_HOLD").cleanup_confirmed)

    def test_parent_death_inside_outcome_transaction(self):
        self.actual_crash("before-outcome-commit",83)
        self.assert_worker_committed()
        self.assertEqual(len(self.rows()),1)
        self.assert_hold("PENDING_KEEP_HOLD")

    def test_parent_death_after_outcome_commit(self):
        self.actual_crash("after-outcome-commit",84)
        self.assert_worker_committed()
        self.assertEqual(len(self.rows()),2)
        self.assertTrue(self.assert_hold("CONFIRMED_CLEANUP_KEEP_HOLD").cleanup_confirmed)

    def test_actual_late_full_receipt_does_not_promote(self):
        j = self.open()
        s = j.run(NONCE,"after-result",deadline_ms=BUDGET)
        self.assert_worker_committed()
        event = _json(self.rows()[1][1])["body"]["result"]
        self.assertEqual(event["status"],"DEADLINE")
        self.assertIsNone(event["receipt"])
        self.assertTrue(s.cleanup_confirmed)
        j.close()
        self.assert_hold("CONFIRMED_CLEANUP_KEEP_HOLD")

    def test_unconfirmed_cleanup_durable_no_receipt(self):
        j = self.open()
        with patch(MODULE+".rehearse",return_value=Result("CLEANUP_UNCONFIRMED","STARTING",None,0,None,None)):
            s = j.run(NONCE,"ok",deadline_ms=BUDGET)
        self.assertEqual(s.state,"UNCONFIRMED_KEEP_HOLD")
        self.assertFalse(s.cleanup_confirmed)
        j.close()
        self.assert_hold(s.state)

    def test_actual_spawn_failure_consumes_admission(self):
        j = self.open()
        with patch("multiprocessing.process.BaseProcess.start",side_effect=OSError("fixture")):
            s = j.run(NONCE,"ok",deadline_ms=BUDGET)
        self.assertEqual(s.state,"UNCONFIRMED_KEEP_HOLD")
        self.assertFalse(s.cleanup_confirmed)
        self.assertEqual(list(self.worker.iterdir()),[])
        j.close()
        self.assert_hold(s.state)

    def test_failed_admission_commit_prevents_launch(self):
        j = self.open()
        with patch.object(j,"_append",side_effect=sqlite3.OperationalError("fixture")),patch(MODULE+".rehearse") as launch:
            with self.assertRaises(sqlite3.OperationalError):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
            launch.assert_not_called()
        self.assertEqual(j.status().state,"EMPTY_KEEP_HOLD")
        self.assertFalse(self.worker.exists())

    def test_failed_outcome_append_keeps_pending(self):
        j = self.open()
        append = j._append
        def fail(db,seq,body):
            append(db,seq,body)
            if seq==2:
                raise sqlite3.OperationalError("fixture")
        with patch.object(j,"_append",side_effect=fail):
            with self.assertRaises(sqlite3.OperationalError):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
        self.assert_worker_committed()
        j.close()
        self.assert_hold("PENDING_KEEP_HOLD")

    def test_actual_competing_supervisor_denied_during_admission(self):
        ctx = mp.get_context("spawn")
        started,go = ctx.Event(),ctx.Event()
        p = ctx.Process(target=competing,args=(self.root,started,go))
        p.start()
        try:
            self.assertTrue(started.wait(8))
            self.assertEqual(len(self.rows()),1)
            with self.assertRaises(BlockingIOError):
                SupervisorJournal(self.root,LEDGER)
            go.set()
            p.join(10)
            self.assertEqual(p.exitcode,0)
        finally:
            go.set()
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assert_hold("CONFIRMED_CLEANUP_KEEP_HOLD")

    def test_wrong_attempt_signed_evidence_keeps_pending(self):
        other = rehearse(self.root/"unrelated",NEXT,"ok",deadline_ms=BUDGET)
        j = self.open()
        with patch(MODULE+".rehearse",return_value=other):
            with self.assertRaises(ActivationRejected):
                j.run(NONCE,"ok",deadline_ms=BUDGET)
        j.close()
        self.assert_hold("PENDING_KEEP_HOLD")

    def test_signed_admission_and_outcome_tamper(self):
        j = self.open()
        j.run(NONCE,"ok",deadline_ms=BUDGET)
        j.close()
        original = self.rows()[1][1]
        for tamper in (original[:-1]+b" ",b"x"*(MAX_RECORD+1)):
            with sqlite3.connect(self.path) as db:
                db.execute("UPDATE event SET payload=? WHERE seq=2",(tamper,))
            with self.assertRaises(ActivationRejected):
                SupervisorJournal(self.root,LEDGER)
        # Outer fixture signature cannot replace the original cleanup signature.
        body = _json(original)["body"]
        body["result"]["elapsed_ms"]+=1
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE event SET payload=? WHERE seq=2",(_seal(body),))
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.root,LEDGER)
        # A correctly fixture-signed but cross-admission outcome is also rejected.
        body = _json(original)["body"]
        body["admission_sha256"]="f"*64
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE event SET payload=? WHERE seq=2",(_seal(body),))
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.root,LEDGER)

    def test_restore_empty_ledger_while_worker_exists_denied(self):
        with sqlite3.connect(self.path) as db:
            old = self.root/"old.sqlite"
            with sqlite3.connect(old) as dst:
                db.backup(dst)
        j = self.open()
        j.run(NONCE,"ok",deadline_ms=BUDGET)
        j.close()
        os.replace(old,self.path)
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.root,LEDGER)
        self.assert_worker_committed()

    def test_missing_ledger_no_reprovision(self):
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            SupervisorJournal(self.root,LEDGER)
        with self.assertRaises(FileExistsError):
            provision(self.root,LEDGER)
        self.assertFalse(self.path.exists())

    def test_worker_without_admission_denied(self):
        self.worker.mkdir()
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.root,LEDGER)

    def test_identity_and_inode_replacement(self):
        with self.assertRaises(ActivationRejected):
            SupervisorJournal(self.root,"2"*64)
        j = self.open()
        alias = self.root/"alias"
        os.link(self.path,alias)
        with self.assertRaises(ActivationRejected):
            j.run(NONCE,"ok",deadline_ms=BUDGET)
        alias.unlink()
        os.replace(self.path,alias)
        self.path.write_bytes(alias.read_bytes())
        with self.assertRaises(ActivationRejected):
            j.status()

    def test_wrong_input_never_admitted(self):
        j = self.open()
        for nonce,case,budget in (("bad","ok",BUDGET),(NONCE,"unknown",BUDGET),(NONCE,"ok",True)):
            with self.assertRaises(ActivationRejected):
                j.run(nonce,case,deadline_ms=budget)
        self.assertEqual(self.rows(),[])


if __name__=="__main__":
    unittest.main()
