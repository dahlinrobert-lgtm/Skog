"""Separate local checkpoint fixture, crash/restore and concurrency tests."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import multiprocessing
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_clock_rehearsal as clock
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_plan_only as base
from scripts import rewetting_pilot_gate as gate
from test_rewetting_pilot_artifact_review import baseline, pack, expected
from test_rewetting_pilot_egress_review import egress, report

NOW=1_800_000_000


class DurableTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard=patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.journal=Path(self.tmp.name)/"journal.sqlite"
        self.checkpoint=Path(self.tmp.name)/"checkpoint.sqlite"
        durable.initialize_fixture(self.journal,self.checkpoint)
        self.plan=pack(baseline());self.pe=expected(self.plan)
        self.census,self.ce=egress()
        receipt=paired.review(self.plan,self.pe,self.census,self.ce)
        self.decision=approval.DecisionBinding("c"*40,base.sha256(base.canonical_json(receipt)))
        self.activation=approval.ActivationClaim("d"*40,"e"*64,"789","1","f"*32)
        self.window=approval.Window(NOW,NOW+100,NOW+200,NOW+300)

    def reserve(self, activation=None, samples=None, **kw):
        activation=self.activation if activation is None else activation
        raw=approval.proposal(self.plan,self.pe,self.census,self.ce,
                              decision=self.decision,activation=activation,window=self.window)
        digest=base.sha256(raw)
        if samples is None:
            samples=tuple(clock.SyntheticTimeSample(digest,activation.run_id,phase,
                                                    NOW+i*10,NOW+i*10+1)
                          for i,phase in enumerate(clock.PHASES))
        return durable.reserve_fixture(kw.get("journal",self.journal),kw.get("checkpoint",self.checkpoint),
                                       raw,digest,self.plan,self.pe,self.census,self.ce,
                                       decision=self.decision,activation=activation,
                                       window=self.window,samples=samples)

    def count(self):
        with sqlite3.connect(self.journal) as db:
            return db.execute("SELECT COUNT(*) FROM rehearsal_journal").fetchone()[0]

    def next_plan(self):
        files=baseline()
        files["plan.json"]=gate.canonical_plan("1"*40)
        obj=json.loads(files["evidence.json"])
        obj.update(checkout_revision="1"*40,workflow_revision="1"*40,
                   run_id="124",plan_sha256=base.sha256(files["plan.json"]),
                   plan_bytes=len(files["plan.json"]))
        files["evidence.json"]=base.canonical_json(obj)
        self.plan=pack(files)
        self.pe=replace(expected(self.plan,files["plan.json"]),revision="1"*40,
                        run_id="124",artifact_id="457")
        obj=report()
        obj.update(checkout_revision="2"*40,workflow_revision="2"*40,run_id="988",
                   declared_plan_revision="1"*40,declared_plan_sha256=self.pe.plan_sha256)
        self.census,self.ce=egress(obj)
        self.ce=replace(self.ce,revision="2"*40,run_id="988",artifact_id="655")
        receipt=paired.review(self.plan,self.pe,self.census,self.ce)
        self.decision=approval.DecisionBinding("c"*40,base.sha256(base.canonical_json(receipt)))
        self.activation=replace(self.activation,run_id="790",nonce="1"*32)

    def test_distinct_plan_advances_generation(self):
        self.reserve()
        self.next_plan()
        result=self.reserve()
        self.assertEqual(result["generation"],2)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],2)

    def test_mismatch_blocks_even_distinct_plan(self):
        old=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.checkpoint,old)
        self.reserve()
        shutil.copyfile(old,self.checkpoint)
        self.next_plan()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    def test_consumption_persists_and_never_authorizes(self):
        result=self.reserve()
        self.assertEqual(result["generation"],1)
        self.assertEqual(result["status"],"synthetic_consumption_only")
        for flag in ("independent_checkpoint_custody_verified","authoritative_ledger_verified",
                     "trusted_clock_verified","trusted_owner_approval_verified",
                     "source_contact_authorized","execution_allowed","live_enabled","publication_allowed"):
            self.assertIs(result[flag],False)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    def test_same_plan_new_run_nonce_denied(self):
        self.reserve()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(activation=replace(self.activation,run_id="790",nonce="1"*32))
        self.assertEqual(self.count(),1)

    def test_concurrent_exactly_one_consumed(self):
        barrier=threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                return self.reserve()["status"]
            except approval.ProposalRejected:
                return "denied"
        with ThreadPoolExecutor(2) as pool:
            futures=[pool.submit(attempt) for _ in range(2)]
            self.assertCountEqual([f.result(timeout=15) for f in futures],
                                  ["synthetic_consumption_only","denied"])
        self.assertEqual(self.count(),1)

    def test_restored_journal_stopped(self):
        old=self.journal.with_suffix(".old")
        shutil.copyfile(self.journal,old)
        self.reserve()
        shutil.copyfile(old,self.journal)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),0)

    def test_restored_checkpoint_stopped(self):
        old=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.checkpoint,old)
        self.reserve()
        shutil.copyfile(old,self.checkpoint)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    def test_same_generation_tampered_content_denied(self):
        self.reserve()
        with sqlite3.connect(self.journal) as db:
            db.execute("UPDATE rehearsal_journal SET sample_sha256=?",("a"*64,))
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    def test_dual_restore_demonstrates_unprotected_fixture_limit(self):
        # Both files are under caller control in this lab. Restoring them
        # together defeats local detection; never claim authoritative custody.
        jold=self.journal.with_suffix(".old")
        cold=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.journal,jold)
        shutil.copyfile(self.checkpoint,cold)
        self.reserve()
        shutil.copyfile(jold,self.journal)
        shutil.copyfile(cold,self.checkpoint)
        result=self.reserve()
        self.assertEqual(result["generation"],1)
        self.assertFalse(result["authoritative_ledger_verified"])
        self.assertFalse(result["execution_allowed"])

    def test_missing_checkpoint_not_recreated(self):
        self.checkpoint.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertFalse(self.checkpoint.exists())

    def test_missing_journal_not_recreated(self):
        self.journal.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertFalse(self.journal.exists())

    def test_shared_path_and_hardlink_rejected(self):
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(checkpoint=self.journal)
        link=self.checkpoint.with_suffix(".link")
        os.link(self.journal,link)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(checkpoint=link)

    def test_incompatible_schema_denied(self):
        with sqlite3.connect(self.journal) as db:
            db.execute("CREATE TRIGGER unexpected AFTER INSERT ON rehearsal_journal BEGIN SELECT 1; END")
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),0)

    def test_tampered_checkpoint_denied_even_at_gen_zero(self):
        with sqlite3.connect(self.checkpoint) as db:
            db.execute("UPDATE rehearsal_checkpoint SET journal_sha256=?",("f"*64,))
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),0)

    def test_expired_time_denied_before_state_change(self):
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(samples=())
        self.assertEqual(self.count(),0)

    def test_fault_before_journal_commit_leaves_empty(self):
        with patch.object(durable,"_fault",side_effect=RuntimeError("fixture")):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve()
        self.assertEqual(self.count(),0)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],0)

    def crash(self, phase):
        # Linux CI: actual process abrupt exit, with SQLite connections open.
        def child():
            def fault(current):
                if current==phase:
                    os._exit(75)
            with patch.object(durable,"_fault",side_effect=fault):
                self.reserve()
        proc=multiprocessing.get_context("fork").Process(target=child)
        proc.start();proc.join(12)
        if proc.is_alive():
            proc.kill();proc.join()
        self.assertEqual(proc.exitcode,75)
        proc.close()

    @unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(),"Linux fork fixture")
    def test_process_crash_before_commit_rolls_back(self):
        self.crash("before_journal_commit")
        self.assertEqual(self.count(),0)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],0)

    @unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(),"Linux fork fixture")
    def test_process_crash_between_commits_holds(self):
        self.crash("before_checkpoint_commit")
        self.assertEqual(self.count(),1)
        with self.assertRaisesRegex(approval.ProposalRejected,"checkpoint_mismatch_hold"):
            durable._observe(self.journal,self.checkpoint)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    @unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(),"Linux fork fixture")
    def test_process_crash_after_both_commits_consumed(self):
        self.crash("after_checkpoint_commit")
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],1)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.count(),1)

    def test_ambiguous_checkpoint_ack_no_receipt_and_no_replay(self):
        def fault(phase):
            if phase=="after_checkpoint_commit":
                raise RuntimeError("lost ack")
        with patch.object(durable,"_fault",side_effect=fault):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve()
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],1)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()


if __name__=="__main__":
    unittest.main()
