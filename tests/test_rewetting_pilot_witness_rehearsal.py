"""Retained-head witness fixture, not a protected or durable authority."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import shutil
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_clock_rehearsal as clock
from scripts import rewetting_pilot_durable_rehearsal as durable
from scripts import rewetting_pilot_witness_rehearsal as witness
from scripts import rewetting_pilot_plan_only as base
import test_rewetting_pilot_durable_rehearsal as local


class WitnessTests(unittest.TestCase):
    def setUp(self):
        # Reuse setup helpers, not the underlying test class' test methods.
        local.DurableTests.setUp(self)
        self.witness=witness.SyntheticWitness(self.journal,self.checkpoint)

    def inputs(self, activation=None):
        activation=self.activation if activation is None else activation
        raw=approval.proposal(self.plan,self.pe,self.census,self.ce,
                              decision=self.decision,activation=activation,window=self.window)
        digest=base.sha256(raw)
        samples=tuple(clock.SyntheticTimeSample(digest,activation.run_id,phase,
                                                local.NOW+i*10,local.NOW+i*10+1)
                      for i,phase in enumerate(clock.PHASES))
        return (raw,digest,self.plan,self.pe,self.census,self.ce),{
            "decision":self.decision,"activation":activation,"window":self.window,"samples":samples}

    def reserve(self, activation=None):
        args,kw=self.inputs(activation)
        return witness.reserve_with_witness(self.witness,*args,**kw)

    def next_plan(self):
        local.DurableTests.next_plan(self)

    def save_pair(self):
        a=self.journal.with_suffix(".old")
        b=self.checkpoint.with_suffix(".old")
        shutil.copyfile(self.journal,a);shutil.copyfile(self.checkpoint,b)
        return a,b

    def restore_pair(self, saved):
        shutil.copyfile(saved[0],self.journal)
        shutil.copyfile(saved[1],self.checkpoint)

    def test_strict_successor_never_authorizes(self):
        first=self.reserve()
        self.assertEqual(first["prior_generation"],0)
        self.assertEqual(first["generation"],1)
        self.assertEqual(self.witness.snapshot(),(1,first["journal_sha256"]))
        self.next_plan()
        second=self.reserve()
        self.assertEqual(second["prior_journal_sha256"],first["journal_sha256"])
        self.assertEqual(second["generation"],2)
        for flag in ("independent_checkpoint_custody_verified","witness_durable_verified",
                     "witness_authenticated","authoritative_ledger_verified","trusted_clock_verified",
                     "trusted_owner_approval_verified","source_contact_authorized","execution_allowed",
                     "live_enabled","publication_allowed"):
            self.assertIs(second[flag],False)

    def test_dual_restore_retained_witness_denies_replay(self):
        saved=self.save_pair()
        self.reserve()
        self.restore_pair(saved)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],0)
        self.assertEqual(self.witness.snapshot()[0],1)

    def test_dual_restore_denies_even_new_plan(self):
        saved=self.save_pair()
        self.reserve()
        self.restore_pair(saved)
        self.next_plan()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],0)

    def test_witness_missing_no_local_fallback(self):
        args,kw=self.inputs()
        with self.assertRaisesRegex(approval.ProposalRejected,"synthetic_witness_required"):
            witness.reserve_with_witness(None,*args,**kw)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],0)

    def test_unavailable_store_denies_before_mutation(self):
        self.checkpoint.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.witness.snapshot()[0],0)
        self.assertFalse(self.checkpoint.exists())

    def test_same_plan_new_run_denied(self):
        self.reserve()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(replace(self.activation,run_id="790",nonce="1"*32))
        self.assertEqual(self.witness.snapshot()[0],1)

    def test_local_bypass_advances_pair_but_witness_holds(self):
        args,kw=self.inputs()
        durable.reserve_fixture(self.journal,self.checkpoint,*args,**kw)
        self.next_plan()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.witness.snapshot()[0],0)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],1)

    def test_reenrollment_nonempty_pair_denied(self):
        self.reserve()
        with self.assertRaisesRegex(approval.ProposalRejected,"witness_genesis_mismatch"):
            witness.SyntheticWitness(self.journal,self.checkpoint)

    def test_lost_ack_before_witness_advance_holds(self):
        with patch.object(witness,"_fault",side_effect=lambda phase:
                          (_ for _ in ()).throw(RuntimeError("lost ack"))
                          if phase=="before_witness_advance" else None):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve()
        self.assertEqual(self.witness.snapshot()[0],0)
        self.assertEqual(durable._observe(self.journal,self.checkpoint)[0],1)
        self.next_plan()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()

    def test_lost_ack_after_witness_advance_no_replay(self):
        def fail(phase):
            if phase=="after_witness_advance":
                raise RuntimeError("lost ack")
        with patch.object(witness,"_fault",side_effect=fail):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve()
        self.assertEqual(self.witness.snapshot()[0],1)
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()

    def test_concurrent_same_witness_one_consumption(self):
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
                                  ["synthetic_witness_advance_only","denied"])
        self.assertEqual(self.witness.snapshot()[0],1)

    def test_replaced_witness_plus_dual_restore_demonstrates_limit(self):
        saved=self.save_pair()
        self.reserve()
        self.restore_pair(saved)
        # Replacing the independently retained object is explicitly beyond
        # this model's assumed custody; a fresh witness can accept genesis.
        self.witness=witness.SyntheticWitness(self.journal,self.checkpoint)
        result=self.reserve()
        self.assertEqual(result["generation"],1)
        self.assertFalse(result["witness_durable_verified"])
        self.assertFalse(result["execution_allowed"])


if __name__=="__main__":
    unittest.main()
