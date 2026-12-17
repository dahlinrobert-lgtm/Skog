"""Integrated offline identity/clock/head proof + test SQLite crash boundaries."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import multiprocessing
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
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_gate as gate
from scripts import rewetting_pilot_head_proof_rehearsal as headproof
from scripts import rewetting_pilot_identity_rehearsal as identity
from scripts import rewetting_pilot_integrated_rehearsal as integrated
from scripts import rewetting_pilot_plan_only as base
from test_rewetting_pilot_artifact_review import baseline, pack, expected
from test_rewetting_pilot_egress_review import egress, report

NOW=1_800_000_000
RKEY=b"r"*32
OKEY=b"o"*32
HKEY=b"h"*32


class IntegratedTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard=patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.journal=Path(self.tmp.name)/"journal.sqlite"
        self.checkpoint=Path(self.tmp.name)/"checkpoint.sqlite"
        integrated.initialize_fixture(self.journal,self.checkpoint)
        self.policy=identity.Policy(7,identity.Actor("fixture-workload-issuer","fixture-broker",
                                                     "fixture-service","service"),
                                    identity.Actor("fixture-owner-issuer","fixture-owner-app",
                                                   "fixture-owner","human"))
        self.witness=self.new_witness()
        self.plan=pack(baseline());self.pe=expected(self.plan)
        self.census,self.ce=egress()
        self.activation=approval.ActivationClaim("d"*40,"e"*64,"789","1","f"*32)
        self.window=approval.Window(NOW,NOW+100,NOW+200,NOW+300)
        self.approval_id="a"*32
        self.challenge="b"*32

    def new_witness(self, **kw):
        return integrated.IntegratedWitness(self.journal,self.checkpoint,**{
            "policy":self.policy,"custody_epoch":3,"requester_test_key":RKEY,
            "approver_test_key":OKEY,"head_test_key":HKEY,**kw})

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
        self.activation=replace(self.activation,run_id="790",nonce="1"*32)

    def inputs(self, action="allow"):
        review=paired.review(self.plan,self.pe,self.census,self.ce)
        network=approval.DecisionBinding("c"*40,base.sha256(base.canonical_json(review)))
        raw=approval.proposal(self.plan,self.pe,self.census,self.ce,
                              decision=network,activation=self.activation,window=self.window)
        binding=identity.Binding(base.sha256(raw),self.approval_id,self.activation,self.window)
        requester=identity.requester_bytes(self.policy,binding)
        owner=identity.approver_bytes(self.policy,binding,requester,action)
        (generation,digest),_=self.witness.snapshot()
        expectation=headproof.HeadExpectation(3,generation,digest,binding.request_sha256,
                                             self.activation.run_id,self.challenge,NOW,NOW+10)
        head_raw=headproof.expected_bytes(expectation)
        samples=tuple(clock.SyntheticTimeSample(binding.request_sha256,self.activation.run_id,p,
                                                NOW+i*10,NOW+i*10+1)
                      for i,p in enumerate(clock.PHASES))
        return {"binding":binding,"requester_raw":requester,
                "requester_mac":identity.fixture_mac(RKEY,"requester",requester),
                "owner_raw":owner,"owner_mac":identity.fixture_mac(OKEY,"approver",owner),
                "request_raw":raw,"plan_raw":self.plan,"plan_expected":self.pe,
                "census_raw":self.census,"census_expected":self.ce,"network_decision":network,
                "samples":samples,"current_policies":(self.policy,)*3,"revoked":(False,)*3,
                "head_expectation":expectation,"head_raw":head_raw,
                "head_mac":headproof.fixture_mac(HKEY,head_raw)}

    def reserve(self, action="allow", **changes):
        return self.witness.reserve(**{**self.inputs(action),**changes})

    def rows(self):
        with sqlite3.connect(self.journal) as db:
            return db.execute("SELECT * FROM integrated_fixture_journal ORDER BY seq").fetchall()

    def test_exact_identity_head_and_timing_persist_never_authorize(self):
        r=self.reserve()
        self.assertEqual(r["status"],"synthetic_integrated_consumption_only")
        row=self.rows()[0]
        self.assertEqual(row[5],self.approval_id)
        self.assertEqual(row[7:9],(7,3))
        self.assertEqual(row[12:15],(r["identity_receipt_sha256"],r["head_proof_sha256"],r["timing_sha256"]))
        self.assertNotEqual(row[10],row[11])
        self.assertEqual(self.witness.snapshot(),((1,r["journal_sha256"]),False))
        for flag in ("requester_authenticated","owner_authenticated","personal_mfa_verified",
                     "independent_persons_verified","trusted_policy_verified","trusted_revocation_verified",
                     "trusted_clock_verified","trusted_owner_approval_verified","witness_authenticated",
                     "fresh_external_head_verified","witness_durable_verified","independent_checkpoint_custody_verified",
                     "authoritative_ledger_verified","source_contact_authorized","execution_allowed","live_enabled",
                     "publication_allowed"):
            self.assertIs(r[flag],False)

    def test_distinct_plan_but_same_approval_id_rejected(self):
        self.reserve()
        self.next_plan();self.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"duplicate_consumption"):
            self.reserve()
        self.assertEqual(len(self.rows()),1)
        self.approval_id="c"*32
        self.assertEqual(self.reserve()["generation"],2)

    def test_canonical_replay_with_new_head_and_challenge(self):
        self.reserve()
        self.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"duplicate_consumption"):
            self.reserve()
        self.assertEqual(len(self.rows()),1)

    def test_same_challenge_new_request_and_approval_rejected(self):
        self.reserve()
        self.next_plan();self.approval_id="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"duplicate_consumption"):
            self.reserve()
        self.assertEqual(len(self.rows()),1)

    def test_same_generation_tampered_identity_digest_held(self):
        self.reserve()
        with sqlite3.connect(self.journal) as db:
            db.execute("UPDATE integrated_fixture_journal SET approver_sha256=?",("f"*64,))
        self.next_plan();self.approval_id="c"*32;self.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"storage_hold"):
            self.reserve()
        self.assertTrue(self.witness.snapshot()[1])

    def test_terminal_deny_durable_and_new_allow_rejected(self):
        self.assertEqual(self.reserve("deny")["status"],"synthetic_terminal_denial")
        self.assertEqual(self.rows()[0][-1],"deny")
        self.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(len(self.rows()),1)

    def test_pre_revocation_or_policy_change_denied_no_write(self):
        for changes in ({"revoked":(True,False,False)},{"revoked":(None,False,False)},
                        {"current_policies":(replace(self.policy,epoch=8),self.policy,self.policy)}):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve(**changes)
        self.assertEqual(self.rows(),[])

    def test_later_revocation_keeps_consumed_and_held(self):
        r=self.reserve(revoked=(False,True,False))
        self.assertEqual(r["status"],"synthetic_consumed_then_held")
        self.assertEqual(len(self.rows()),1)
        self.assertTrue(self.witness.snapshot()[1])
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()

    def test_unknown_pre_contact_policy_keeps_consumed(self):
        r=self.reserve(current_policies=(self.policy,self.policy,None))
        self.assertEqual(r["status"],"synthetic_consumed_then_held")
        self.assertEqual(len(self.rows()),1)

    def test_stale_head_even_correct_mac_and_fresh_challenge(self):
        self.reserve()
        self.next_plan();self.approval_id="c"*32;self.challenge="c"*32
        args=self.inputs()
        stale=replace(args["head_expectation"],generation=0,journal_sha256=integrated.durable._digest([]))
        raw=headproof.expected_bytes(stale)
        with self.assertRaisesRegex(approval.ProposalRejected,"expected_head_mismatch"):
            self.witness.reserve(**{**args,"head_expectation":stale,"head_raw":raw,
                                    "head_mac":headproof.fixture_mac(HKEY,raw)})
        self.assertEqual(len(self.rows()),1)

    def test_head_expiry_interval_wrong_epoch_and_wrong_mac(self):
        args=self.inputs()
        for exp in (replace(args["head_expectation"],expires_at=NOW+1),
                    replace(args["head_expectation"],epoch=4)):
            raw=headproof.expected_bytes(exp)
            with self.assertRaises(approval.ProposalRejected):
                self.witness.reserve(**{**args,"head_expectation":exp,"head_raw":raw,
                                       "head_mac":headproof.fixture_mac(HKEY,raw)})
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(head_mac="a"*64)
        self.assertEqual(self.rows(),[])

    def test_wrong_owner_proof_never_persists(self):
        args=self.inputs()
        raw=base.canonical_json({**json.loads(args["owner_raw"]),"scope":"control-provisioning"})
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(owner_raw=raw,owner_mac=identity.fixture_mac(OKEY,"approver",raw))
        self.assertEqual(self.rows(),[])

    def test_concurrent_exactly_one_consumed(self):
        args=self.inputs();barrier=threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                return self.witness.reserve(**args)["status"]
            except approval.ProposalRejected:
                return "denied"
        with ThreadPoolExecutor(2) as pool:
            futures=[pool.submit(attempt) for _ in range(2)]
            self.assertCountEqual([f.result(timeout=15) for f in futures],
                                  ["synthetic_integrated_consumption_only","denied"])
        self.assertEqual(len(self.rows()),1)

    def test_dual_restore_retained_witness_rejects_even_new_plan(self):
        jold=self.journal.with_suffix(".old");cold=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.journal,jold);shutil.copyfile(self.checkpoint,cold)
        self.reserve()
        shutil.copyfile(jold,self.journal);shutil.copyfile(cold,self.checkpoint)
        self.next_plan();self.approval_id="c"*32;self.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"storage_hold"):
            self.reserve()
        self.assertTrue(self.witness.snapshot()[1])
        self.assertEqual(self.rows(),[])

    def test_single_checkpoint_restore_held(self):
        old=self.checkpoint.with_suffix(".old");shutil.copyfile(self.checkpoint,old)
        self.reserve();shutil.copyfile(old,self.checkpoint)
        self.next_plan();self.approval_id="c"*32;self.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertTrue(self.witness.snapshot()[1])

    def test_lost_ack_after_witness_advance_holds_and_no_replay(self):
        def fault(phase):
            if phase=="after_witness_advance":
                raise RuntimeError("fixture lost ack")
        with patch.object(integrated,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(len(self.rows()),1)
        self.assertEqual(self.witness.snapshot()[0][0],1)
        self.assertTrue(self.witness.snapshot()[1])
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()

    def test_actual_process_exit_boundaries_with_supervisor_hold(self):
        # Fork inherits only a copy of the witness. The retained supervisor
        # explicitly latches unknown on exit; it never accepts child state.
        if "fork" not in multiprocessing.get_all_start_methods():
            self.skipTest("fork required for synthetic process crash fixture")
        for phase,expected_rows in (("before_journal_commit",0),("after_journal_commit",1),
                                    ("after_checkpoint_commit",1)):
            with self.subTest(phase=phase),tempfile.TemporaryDirectory() as td:
                self.journal=Path(td)/"j";self.checkpoint=Path(td)/"c"
                integrated.initialize_fixture(self.journal,self.checkpoint)
                self.witness=self.new_witness()
                args=self.inputs()
                def crash():
                    def fault(p):
                        if p==phase:
                            os._exit(73)
                    with patch.object(integrated,"_fault",side_effect=fault):
                        self.witness.reserve(**args)
                    os._exit(74)
                child=multiprocessing.get_context("fork").Process(target=crash)
                child.start();child.join(timeout=15)
                if child.is_alive():
                    child.terminate();child.join();self.fail("child timeout")
                self.assertEqual(child.exitcode,73)
                self.assertEqual(len(self.rows()),expected_rows)
                self.witness.mark_unknown()
                with self.assertRaisesRegex(approval.ProposalRejected,"fixture_held"):
                    self.witness.reserve(**args)

    def test_genesis_recreation_rejected_nonempty_and_negative_control(self):
        jold=self.journal.with_suffix(".old");cold=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.journal,jold);shutil.copyfile(self.checkpoint,cold)
        self.reserve()
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness()
        # Explicit negative control: losing witness *and* restoring both
        # disks permits replay. No real independent custody is proven.
        shutil.copyfile(jold,self.journal);shutil.copyfile(cold,self.checkpoint)
        self.witness=self.new_witness()
        self.assertEqual(self.reserve()["generation"],1)

    def test_key_separation_and_legacy_schema_not_accepted(self):
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness(head_test_key=OKEY)
        with tempfile.TemporaryDirectory() as td:
            a,b=Path(td)/"j",Path(td)/"c"
            integrated.durable.initialize_fixture(a,b)
            with self.assertRaises(approval.ProposalRejected):
                integrated.IntegratedWitness(a,b,policy=self.policy,custody_epoch=3,
                                             requester_test_key=RKEY,approver_test_key=OKEY,head_test_key=HKEY)


if __name__=="__main__":
    unittest.main()
