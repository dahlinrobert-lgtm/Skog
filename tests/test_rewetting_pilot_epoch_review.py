"""Offline recovery lineage, retained pin rollback and inert hold controls."""
from dataclasses import replace
import os
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_epoch_review as review
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
import test_rewetting_pilot_durable_event_anchor_rehearsal as fixture

RKEY=b"R"*32
OKEY=b"O"*32


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fixture required")
class EpochReviewTests(unittest.TestCase):
    def setUp(self):
        self.d=fixture.DurableAnchorTests("test_persistent_head_and_receipt_before_dispatch")
        self.addCleanup(self.d.doCleanups)
        self.d.setUp()
        self.policy=self.d.f.policy
        self.new_policy=replace(self.policy,epoch=self.policy.epoch+1)

    def observe(self):
        return review.observe_fixture(*self.d.paths,**self.d.keys)

    def verifier(self,pin,**changes):
        return review.EpochReview(pin,**{
            "requester_recovery_test_key":RKEY,"owner_recovery_test_key":OKEY,
            "witness_test_key":fixture.KEY,**changes})

    def args(self,pin,ticket=None,**changes):
        t=ticket or self.d.ticket()
        raw=review.intent_bytes(pin,self.new_policy,4,t)
        return {"old_policy":self.policy,"old_custody_epoch":3,"new_policy":self.new_policy,
                "new_custody_epoch":4,"ticket":t,"raw":raw,
                "requester_mac":review.fixture_mac(RKEY,"requester",raw),
                "owner_mac":review.fixture_mac(OKEY,"owner",raw),**changes}

    def run_review(self,census,**changes):
        return self.verifier(census.pin).review(*self.d.paths,**self.args(census.pin,**changes))

    def test_consumed_identities_and_inert_receipt_no_file_mutation(self):
        self.d.reserve()
        census=self.observe()
        row=self.d.f.rows()[0]
        before=[p.read_bytes() for p in self.d.paths]
        r=self.run_review(census)
        self.assertEqual(before,[p.read_bytes() for p in self.d.paths])
        blocked=dict(r["retained_consumption"])
        for i,col in enumerate(review.COLUMNS,1):
            self.assertIn(row[i],blocked[col])
        self.assertTrue(blocked["witness_challenge"])
        self.assertEqual(r["predecessor"]["consumption_sha256"],review._digest(r["retained_consumption"]))
        self.assertTrue(r["nonce_census_complete"])
        self.assertFalse(r["predecessor_held"])
        self.assertTrue(r["successor_held"])
        for flag in ("epoch_transition_applied","trusted_recovery_verified","independent_custody_verified",
                     "owner_authenticated","requester_authenticated","trusted_clock_verified",
                     "execution_allowed","source_contact_authorized","live_enabled","publication_allowed"):
            self.assertIs(r[flag],False)

    def test_two_confirmed_rows_and_deny_not_forgotten(self):
        args=self.d.inputs()
        args.update(self.d.f.inputs("deny"))
        self.d.s.reserve(**args)
        self.d.f.next_plan();self.d.f.approval_id="c"*32;self.d.f.challenge="c"*32
        self.d.reserve()
        rows=self.d.f.rows()
        self.assertEqual(rows[0][15],"deny")
        r=self.run_review(self.observe())
        for i,col in enumerate(review.COLUMNS,1):
            self.assertEqual(set(dict(r["retained_consumption"])[col]),{row[i] for row in rows})

    def test_pending_intent_without_nonce_stays_held(self):
        self.d.crash_reserve("after_advance_commit",False)
        r=self.run_review(self.observe())
        intent=self.d.d.events()[-1]
        self.assertEqual(r["last_event_kind"],"intent")
        self.assertIn(intent.request_sha256,dict(r["retained_consumption"])["request"])
        self.assertIn(intent.approval_id,dict(r["retained_consumption"])["approval"])
        self.assertFalse(r["nonce_census_complete"])
        self.assertTrue(r["predecessor_held"])
        self.assertTrue(r["successor_held"])

    def test_unknown_hold_after_worker_commit_keeps_exact_row(self):
        with patch.object(supervisor,"_ack_bytes",return_value=b"{}"):
            with self.assertRaises(approval.ProposalRejected):
                self.d.reserve()
        self.assertEqual(len(self.d.f.rows()),1)
        r=self.run_review(self.observe())
        self.assertEqual(r["last_event_kind"],"unknown_hold")
        self.assertTrue(r["nonce_census_complete"])
        self.assertTrue(r["predecessor_held"])
        self.assertIn(self.d.f.rows()[0][4],dict(r["retained_consumption"])["nonce"])

    def test_confirmed_hold_not_cleared(self):
        self.d.s.reserve(**{**self.d.inputs(),"revoked":(False,True,False)})
        r=self.run_review(self.observe())
        self.assertEqual(r["last_event_kind"],"confirmed_hold")
        self.assertTrue(r["predecessor_held"])
        self.assertTrue(r["successor_held"])

    def test_mismatch_before_witness_confirmation_refuses_observe(self):
        self.d.crash_reserve("before_advance_commit",True)
        with self.assertRaises(approval.ProposalRejected):
            self.observe()

    def test_coherent_four_file_rollback_rejected_by_retained_pin(self):
        old=[p.read_bytes() for p in self.d.paths]
        self.d.reserve()
        retained=self.observe()
        args=self.args(retained.pin)
        for p,data in zip(self.d.paths,old,strict=True):
            p.write_bytes(data)
        with self.assertRaisesRegex(approval.ProposalRejected,"retained_pin_mismatch"):
            self.verifier(retained.pin).review(*self.d.paths,**args)
        # Negative control: explicitly adopting rolled-back census defeats freshness,
        # but even this review remains inert/held, never authorization.
        stale=self.observe()
        self.assertNotEqual(stale.pin,retained.pin)
        self.assertTrue(self.run_review(stale)["successor_held"])

    def test_same_event_head_challenge_rollback_rejected(self):
        old=self.d.path.read_bytes()
        self.d.w.prove(self.d.ticket())
        retained=self.observe()
        self.d.path.write_bytes(old)
        stale=self.observe()
        self.assertEqual(stale.pin.event_sha256,retained.pin.event_sha256)
        self.assertNotEqual(stale.pin.witness_state_sha256,retained.pin.witness_state_sha256)
        with self.assertRaisesRegex(approval.ProposalRejected,"retained_pin_mismatch"):
            self.run_review(retained)

    def test_stale_pin_after_fresh_challenge_consumption_rejected(self):
        retained=self.observe()
        self.d.w.prove(self.d.ticket())
        with self.assertRaisesRegex(approval.ProposalRejected,"retained_pin_mismatch"):
            self.run_review(retained)

    def test_new_epochs_must_increment_exactly(self):
        pin=self.observe().pin
        for p,e in ((self.policy,4),(replace(self.policy,epoch=9),4),(self.new_policy,3),
                    (self.new_policy,5),(self.new_policy,True)):
            with self.subTest(p=p,e=e),self.assertRaises(approval.ProposalRejected):
                review.intent_bytes(pin,p,e,self.d.ticket())

    def test_exact_intent_both_roles_and_changed_policy(self):
        c=self.observe()
        args=self.args(c.pin)
        wrong=replace(self.new_policy,approver=replace(self.new_policy.approver,subject="fixture-new-owner"))
        for changes in ({"new_policy":wrong},{"raw":args["raw"]+b" "},
                        {"requester_mac":args["owner_mac"]},{"owner_mac":b"z"*32},
                        {"old_custody_epoch":4}):
            with self.subTest(changes=list(changes)),self.assertRaises(approval.ProposalRejected):
                self.verifier(c.pin).review(*self.d.paths,**{**args,**changes})

    def test_expired_ticket_and_consumed_challenge(self):
        t=self.d.ticket()
        self.d.w.prove(t)
        c=self.observe()
        with self.assertRaises(approval.ProposalRejected):
            self.verifier(c.pin).review(*self.d.paths,**self.args(c.pin,ticket=t))
        fresh=self.d.ticket()
        with self.assertRaises(approval.ProposalRejected):
            review.intent_bytes(c.pin,self.new_policy,4,replace(fresh,now=fresh.expires))

    def test_review_one_use_and_distinct_keys(self):
        c=self.observe()
        v=self.verifier(c.pin)
        args=self.args(c.pin)
        v.review(*self.d.paths,**args)
        with self.assertRaisesRegex(approval.ProposalRejected,"already_used"):
            v.review(*self.d.paths,**args)
        with self.assertRaises(approval.ProposalRejected):
            self.verifier(c.pin,owner_recovery_test_key=RKEY)

    def test_recreated_reviewer_can_repeat_only_inert_review_negative_control(self):
        c=self.observe()
        args=self.args(c.pin)
        first=self.verifier(c.pin).review(*self.d.paths,**args)
        second=self.verifier(c.pin).review(*self.d.paths,**args)
        self.assertEqual(first,second)
        self.assertTrue(second["successor_held"])
        self.assertFalse(second["epoch_transition_applied"])
        self.assertFalse(second["execution_allowed"])
