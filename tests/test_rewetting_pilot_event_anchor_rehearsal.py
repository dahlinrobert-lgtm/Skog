"""Retained event witness negative controls; no real independent custody."""
from dataclasses import replace
import os
import shutil
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_event_anchor_rehearsal as anchor
from scripts import rewetting_pilot_durable_supervisor_rehearsal as persist
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
import test_rewetting_pilot_durable_supervisor_rehearsal as fixture

KEY=b"a"*32


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fork fixture required")
class AnchorTests(unittest.TestCase):
    def setUp(self):
        self.d=fixture.DurableSupervisorTests("test_exact_intent_and_confirmation_then_confirmed_restart")
        self.addCleanup(self.d.doCleanups)
        self.d.setUp()
        self.f=self.d.f
        self.i=0
        self.w=self.new_witness()
        self.s=self.reopen()

    def new_witness(self):
        return anchor.RetainedEventWitness(policy=self.f.policy,custody_epoch=3,witness_test_key=KEY)

    def ticket(self):
        self.i+=1
        now=fixture.fixture.NOW
        return anchor.Ticket(f"{self.i:032x}",now-1,now+2,now)

    def reopen(self,**changes):
        obj=anchor.AnchoredSupervisor(self.f.journal,self.f.checkpoint,self.d.state,**{
            "policy":self.f.policy,"custody_epoch":3,"requester_test_key":fixture.fixture.RKEY,
            "approver_test_key":fixture.fixture.OKEY,"head_test_key":fixture.fixture.HKEY,
            "witness":self.w,"witness_test_key":KEY,"open_ticket":self.ticket(),**changes})
        if obj._durable._supervisor is not None:
            self.f.witness=obj._durable._supervisor._witness
        return obj

    def reserve(self,**changes):
        return self.s.reserve(**{**self.f.inputs(),
                                "current_ticket":self.ticket(),"intent_ticket":self.ticket(),
                                "outcome_ticket":self.ticket(),**changes})

    def test_exact_intent_before_dispatch_and_confirmation(self):
        actual=supervisor.FixtureSupervisor.reserve
        def verify(obj,**kw):
            self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
            self.assertEqual(self.d.events()[-1].kind,"intent")
            self.assertEqual(self.f.rows(),[])
            return actual(obj,**kw)
        with patch.object(supervisor.FixtureSupervisor,"reserve",new=verify):
            result=self.reserve()
        self.assertTrue(result["fixture_event_anchor_matched"])
        for flag in ("external_event_custody_verified","trusted_recovery_verified",
                     "execution_allowed","source_contact_authorized"):
            self.assertIs(result[flag],False)
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.s=self.reopen()
        self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.f.next_plan();self.f.approval_id="c"*32
        self.assertEqual(self.reserve()["generation"],2)

    def test_lost_intent_ack_before_dispatch_and_third_file_restore(self):
        old=self.d.state.with_suffix(".old")
        shutil.copyfile(self.d.state,old)
        def fault(phase):
            if phase=="after_anchor_advance":
                raise RuntimeError("lost ack")
        with patch.object(self.w,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.w.snapshot()[0],2)
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)
        self.assertEqual(self.f.rows(),[])
        self.assertTrue(self.s.snapshot()["held"])
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        shutil.copyfile(old,self.d.state)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        self.assertEqual(self.f.rows(),[])

    def test_anchor_outage_before_dispatch(self):
        def fault(phase):
            if phase=="before_anchor_advance":
                raise OSError("unavailable")
        with patch.object(self.w,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.w.snapshot()[0],1)
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_lost_confirmation_advance_holds(self):
        def fault(phase):
            if phase=="before_anchor_advance" and self.s._durable._worker_dispatches:
                raise OSError("unavailable")
        with patch.object(self.w,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.w.snapshot()[0],2)
        self.assertEqual(self.d.events()[-1].kind,"confirmed")
        self.assertEqual(len(self.f.rows()),1)
        self.assertTrue(self.s.snapshot()["held"])
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_lost_confirmation_ack_exact_reopen_no_replay(self):
        def fault(phase):
            if phase=="after_anchor_advance" and self.s._durable._worker_dispatches:
                raise OSError("lost ack")
        with patch.object(self.w,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertTrue(self.s.snapshot()["held"])
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.s=self.reopen()
        self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(len(self.f.rows()),1)

    def test_worker_crash_anchors_unknown_hold(self):
        def fault(phase):
            if phase=="before_worker_reserve":
                os._exit(71)
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.w.snapshot(),anchor._pin(self.d.events()[-1]))
        self.assertEqual(self.d.events()[-1].kind,"unknown_hold")
        self.s=self.reopen()
        self.assertTrue(self.s.snapshot()["held"])

    def test_stale_valid_mac_and_fresh_challenge_rejected(self):
        old=self.d.events()[0]
        self.reserve()
        def stale(t):
            return self.w._signed(old,t,"current")
        with patch.object(self.w,"prove",side_effect=stale),self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_expired_replayed_and_tampered_proofs(self):
        t=self.ticket()
        self.reopen(open_ticket=t)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(open_ticket=t)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(open_ticket=replace(self.ticket(),expires=t.now))
        with patch.object(self.w,"prove",return_value=(b"{}",b"a"*32)),self.assertRaises(approval.ProposalRejected):
            self.reopen()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(witness_test_key=b"b"*32)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(witness_test_key=fixture.fixture.HKEY)

    def test_retained_witness_rejects_all_local_rollback_but_recreated_witness_does_not(self):
        files=(self.f.journal,self.f.checkpoint,self.d.state)
        old=[p.read_bytes() for p in files]
        self.reserve()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(witness=self.new_witness())
        for p,data in zip(files,old,strict=True):
            p.write_bytes(data)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        # Explicit negative control: loss of ALL retained state and keys is
        # not protected by this synthetic witness.
        self.w=self.new_witness()
        self.s=self.reopen()
        self.assertEqual(self.reserve()["generation"],1)

    def test_duplicate_phase_challenge_rejected_before_dispatch(self):
        t=self.ticket()
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(current_ticket=t,intent_ticket=t)
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)
        self.assertEqual(self.w.snapshot()[0],1)
