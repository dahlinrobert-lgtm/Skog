"""Real fork exits and authenticated fourth-file negative controls."""
import multiprocessing
import os
import sqlite3
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_event_anchor_rehearsal as durable
from scripts import rewetting_pilot_event_anchor_rehearsal as anchor
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
import test_rewetting_pilot_durable_supervisor_rehearsal as fixture

KEY=b"a"*32


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fork fixture required")
class DurableAnchorTests(unittest.TestCase):
    def setUp(self):
        self.d=fixture.DurableSupervisorTests("test_exact_intent_and_confirmation_then_confirmed_restart")
        self.addCleanup(self.d.doCleanups)
        self.d.setUp()
        self.f=self.d.f
        path=self.d.state.parent/"witness"
        path.mkdir()
        self.path=path/"anchor.sqlite"
        self.paths=(self.f.journal,self.f.checkpoint,self.d.state,self.path)
        self.keys={"policy":self.f.policy,"custody_epoch":3,"witness_test_key":KEY}
        durable.initialize_fixture(*self.paths,**self.keys)
        self.i=0
        self.w=self.new_witness()
        self.s=self.reopen()

    def new_witness(self,**changes):
        return durable.DurableEventWitness(*self.paths,**{**self.keys,**changes})

    def ticket(self):
        self.i+=1
        now=fixture.fixture.NOW
        return anchor.Ticket(f"{self.i:032x}",now-1,now+2,now)

    def reopen(self,**changes):
        obj=durable.DurableAnchoredSupervisor(*self.paths[:3],**{
            **self.keys,"requester_test_key":fixture.fixture.RKEY,
            "approver_test_key":fixture.fixture.OKEY,"head_test_key":fixture.fixture.HKEY,
            "witness":self.w,"open_ticket":self.ticket(),**changes})
        if obj._durable._supervisor is not None:
            self.f.witness=obj._durable._supervisor._witness
        return obj

    def inputs(self):
        return {**self.f.inputs(),"current_ticket":self.ticket(),"intent_ticket":self.ticket(),
                "outcome_ticket":self.ticket()}

    def reserve(self):
        return self.s.reserve(**self.inputs())

    def child(self,fn,expected):
        proc=multiprocessing.get_context("fork").Process(target=fn)
        proc.start()
        self.join(proc,expected)

    def join(self,proc,expected):
        proc.join(15)
        if proc.is_alive():
            proc.kill();proc.join(5);self.fail("child timeout")
        self.assertIn(proc.exitcode,expected)

    def crash_reserve(self,phase,at_dispatch):
        args=self.inputs()
        def run():
            def fault(p):
                if p==phase and bool(self.s._durable._worker_dispatches)==at_dispatch:
                    os._exit(73)
            with patch.object(self.w,"_fault",side_effect=fault):
                self.s.reserve(**args)
            os._exit(74)
        self.child(run,{73})
        self.w=self.new_witness()

    def test_persistent_head_and_receipt_before_dispatch(self):
        actual=supervisor.FixtureSupervisor.reserve
        def verify(obj,**kw):
            self.assertEqual(self.new_witness().snapshot(),anchor._pin(self.d.events()[-1]))
            self.assertEqual(self.d.events()[-1].kind,"intent")
            self.assertEqual(self.f.rows(),[])
            return actual(obj,**kw)
        with patch.object(supervisor.FixtureSupervisor,"reserve",new=verify):
            result=self.reserve()
        self.assertTrue(result["fixture_durable_event_anchor_matched"])
        for flag in ("external_event_custody_verified","trusted_recovery_verified",
                     "execution_allowed","source_contact_authorized"):
            self.assertIs(result[flag],False)
        self.w=self.new_witness()
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.s=self.reopen()
        self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.f.next_plan();self.f.approval_id="c"*32
        self.assertEqual(self.reserve()["generation"],2)

    def test_current_proof_process_exit_before_commit(self):
        t=self.ticket()
        def run():
            with patch.object(self.w,"_fault",side_effect=lambda p:os._exit(71) if p=="before_current_commit" else None):
                self.w.prove(t)
            os._exit(72)
        self.child(run,{71})
        self.w=self.new_witness()
        self.assertEqual(self.w.prove(t)[0],anchor._proof(self.d.events()[0],t,"current"))

    def test_current_proof_process_exit_after_commit_consumes_challenge(self):
        t=self.ticket()
        def run():
            with patch.object(self.w,"_fault",side_effect=lambda p:os._exit(71) if p=="after_current_commit" else None):
                self.w.prove(t)
            os._exit(72)
        self.child(run,{71})
        self.w=self.new_witness()
        with self.assertRaises(approval.ProposalRejected):
            self.w.prove(t)
        self.assertEqual(self.w.snapshot()[0],1)

    def test_process_exit_before_intent_anchor_commit_reopen_mismatch(self):
        self.crash_reserve("before_advance_commit",False)
        self.assertEqual(self.w.snapshot()[0],1)
        self.assertEqual(self.d.events()[-1].kind,"intent")
        self.assertEqual(self.f.rows(),[])
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_process_exit_after_intent_anchor_commit_pending_hold(self):
        self.crash_reserve("after_advance_commit",False)
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.assertEqual(self.f.rows(),[])
        self.s=self.reopen()
        self.assertTrue(self.s.snapshot()["held"])
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)

    def test_process_exit_before_confirmation_anchor_commit_mismatch(self):
        self.crash_reserve("before_advance_commit",True)
        self.assertEqual(self.w.snapshot()[0],2)
        self.assertEqual(self.d.events()[-1].kind,"confirmed")
        self.assertEqual(len(self.f.rows()),1)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_process_exit_after_confirmation_anchor_commit_exact_reopen_no_replay(self):
        self.crash_reserve("after_advance_commit",True)
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.s=self.reopen()
        self.assertFalse(self.s.snapshot()["held"])
        self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(len(self.f.rows()),1)

    def test_two_processes_same_challenge_only_one_proof(self):
        t=self.ticket()
        def run():
            try:
                self.new_witness().prove(t)
            except approval.ProposalRejected:
                os._exit(22)
            os._exit(21)
        children=[multiprocessing.get_context("fork").Process(target=run) for _ in range(2)]
        for proc in children:
            proc.start()
        for proc in children:
            self.join(proc,{21,22})
        self.assertEqual(sorted(p.exitcode for p in children),[21,22])

    def test_bad_mac_wrong_key_and_epoch_fail_closed(self):
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness(witness_test_key=b"b"*32)
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness(custody_epoch=4)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE event_anchor_fixture SET mac=?",(b"b"*32,))
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness()

    def test_witness_missing_never_recreated_and_alias_rejected(self):
        with self.assertRaises(approval.ProposalRejected):
            durable.initialize_fixture(*self.paths,**self.keys)
        self.path.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness()
        self.assertFalse(self.path.exists())
        os.link(self.d.state,self.path)
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness()

    def test_witness_only_rollback_rejects_reopen(self):
        old=self.path.read_bytes()
        self.reserve()
        self.path.write_bytes(old)
        self.w=self.new_witness()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_all_three_restore_rejected_four_files_restore_negative_control(self):
        old=[p.read_bytes() for p in self.paths]
        self.reserve()
        for p,raw in zip(self.paths[:3],old[:3],strict=True):
            p.write_bytes(raw)
        self.w=self.new_witness()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        # A valid old copy of all four files can still replay; no real monotonic custody.
        self.path.write_bytes(old[3])
        self.w=self.new_witness()
        self.s=self.reopen()
        self.assertEqual(self.reserve()["generation"],1)

    def test_explicit_init_rejects_non_genesis(self):
        self.reserve()
        self.path.unlink()
        with self.assertRaises(approval.ProposalRejected):
            durable.initialize_fixture(*self.paths,**self.keys)
        self.assertFalse(self.path.exists())

    def test_challenge_state_tamper_with_original_mac_fails(self):
        with sqlite3.connect(self.path) as db:
            raw=db.execute("SELECT state FROM event_anchor_fixture").fetchone()[0]
            self.assertIn(b'"used":["',raw)
            db.execute("UPDATE event_anchor_fixture SET state=?",(raw.replace(b'"used":["',b'"used":["f',1),))
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness()

    def test_two_processes_same_prior_only_one_cas(self):
        self.crash_reserve("before_advance_commit",False)
        prior=self.w.snapshot()
        intent=self.d.events()[-1]
        tickets=[self.ticket(),self.ticket()]
        def run(t):
            try:
                self.new_witness().advance(prior,intent,t)
            except approval.ProposalRejected:
                os._exit(22)
            os._exit(21)
        children=[multiprocessing.get_context("fork").Process(target=run,args=(t,)) for t in tickets]
        for proc in children:
            proc.start()
        for proc in children:
            self.join(proc,{21,22})
        self.assertEqual(sorted(p.exitcode for p in children),[21,22])
        self.assertEqual(self.new_witness().snapshot(),anchor._pin(intent))
        # Direct synthetic CAS test is not a recovery path: pending local intent stays held.
        self.s=self.reopen()
        self.assertTrue(self.s.snapshot()["held"])

    def test_same_head_witness_rollback_can_reuse_challenge_negative_control(self):
        old=self.path.read_bytes()
        t=self.ticket()
        proof=self.w.prove(t)
        with self.assertRaises(approval.ProposalRejected):
            self.new_witness().prove(t)
        # A valid old witness image with unchanged event head has no external freshness pin.
        self.path.write_bytes(old)
        self.w=self.new_witness()
        self.assertEqual(self.w.prove(t),proof)
