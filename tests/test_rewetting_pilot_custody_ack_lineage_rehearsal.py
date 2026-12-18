"""Existing fifth-file ACK claim, real exits and all-local rollback controls."""
import dataclasses
import os
import sqlite3
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_ack_lineage_rehearsal as integrated
from scripts import rewetting_pilot_custody_ack_process_rehearsal as process
from scripts import rewetting_pilot_custody_ack_rehearsal as ack
from scripts import rewetting_pilot_lineage_authority_rehearsal as lineage
from scripts import rewetting_pilot_remote_custody_rehearsal as r
from scripts import rewetting_pilot_approval_contract as approval
import test_rewetting_pilot_lineage_authority_rehearsal as fixture
import test_rewetting_pilot_remote_custody_rehearsal as remote

KEY=b'x'*32
WKEY=b'y'*32
W=r.ClockWindow
C1,C2,C3='a'*32,'b'*32,'c'*32
ERRORS=(approval.ProposalRejected,r.Rejected)


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fixture required")
class AckLineageTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.LineageAuthorityTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.f.d.reserve()
        self.f.enroll()
        self.pin=self.f.pin
        self.row=self.f.d.f.rows()[-1]
        self.keys=dict(old_policy=self.f.f.policy,old_custody_epoch=3)

    def authority(self):
        return lineage.DurableAckAuthority(*self.f.paths,retained_pin=self.pin,
                   requester_recovery_test_key=fixture.fixture.RKEY,
                   owner_recovery_test_key=fixture.fixture.OKEY,
                   witness_test_key=fixture.fixture.fixture.KEY,authority_test_key=fixture.AKEY)

    def start(self,**changes):
        row=self.row
        q=r.Request(3,row[1],row[2],'a'*40,row[3],1,row[4],row[5],row[9],
                    self.pin.event_sha256,r.REPOSITORY,1,1000,2000)
        q=dataclasses.replace(q,**changes)
        prior=r.Pin(q.epoch,0,r.ZERO,q.policy_sha256)
        a=ack.RetainedAttempt(prior,reader_key=KEY,writer_key=WKEY,timeout_seconds=2)
        pre=r.Census(r.SCOPE,q.epoch,r.READER,C1,11,True,None,(),(),"")
        pre=dataclasses.replace(pre,mac=r.census_mac(KEY,pre))
        i=a.begin(q,pre=pre,pre_challenge=C1,post_challenge=C2,ack_challenge=C3,
                  before=W(10,10),after=W(12,12),window=W(14,14))
        worker=process.FixtureWorker(a)
        self.addCleanup(worker.close)
        return a,i,worker

    def run_bound(self,w,i,auth=None):
        return integrated.run_bound_worker(w,i,auth or self.authority(),**self.keys)

    def inspect(self,digest):
        return self.authority().inspect_hold(expected_receipt_sha256=digest,**self.keys)

    def test_exact_claim_before_handoff_and_readback(self):
        a,i,w=self.start()
        original=process.FixtureWorker.run
        def verify(worker,intent):
            self.assertTrue(self.authority().snapshot()["consumed"])
            self.assertEqual(self.inspect(self.authority().snapshot()["receipt_sha256"])["intent_sha256"],i.sha256)
            return original(worker,intent)
        with patch.object(process.FixtureWorker,"run",new=verify):
            result=self.run_bound(w,i)
        self.assertEqual(result["fixture_lineage_intent_sha256"],i.sha256)
        self.assertEqual(w.snapshot(),i.raw)
        post=r.Census(r.SCOPE,3,r.READER,C2,17,True,None,(i.slot,),(i.raw,),"")
        post=dataclasses.replace(post,mac=r.census_mac(KEY,post))
        self.assertTrue(a.confirm(post,before=W(16,16),after=W(18,18))["fixture_exact_readback"])
        self.assertTrue(all(result[k] is False for k in r.FLAGS))
        self.assertFalse(self.inspect(result["fixture_lineage_claim_receipt_sha256"])["retry_allowed"])

    def test_new_attempt_no_reissue_and_epoch_review_mutually_exclusive(self):
        a,i,w=self.start()
        self.run_bound(w,i)
        a2,i2,w2=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w2,i2)
        self.assertFalse(w2._dispatched)
        with self.assertRaises(approval.ProposalRejected):
            self.f.reopen().review(**self.f.f.args(self.pin))

    def test_consumption_fields_match_one_row_not_individual_sets(self):
        for changes in ({"request_sha256":"0"*64},{"plan_sha256":"0"*64},
                        {"run_id":"999"},{"nonce":"0"*32},{"approval_id":"0"*32}):
            a,i,w=self.start(**changes)
            with self.assertRaises(ERRORS):
                self.run_bound(w,i)
            self.assertFalse(w._dispatched)
            self.assertFalse(self.authority().snapshot()["consumed"])

    def test_event_head_policy_epoch_mismatch(self):
        for changes in ({"event_head_sha256":"0"*64},{"policy_sha256":"0"*64},{"epoch":4}):
            a,i,w=self.start(**changes)
            with self.assertRaises(ERRORS):
                self.run_bound(w,i)
            self.assertFalse(w._dispatched)

    def test_changed_intent_raw_and_slot_rejected(self):
        a,i,w=self.start()
        for bad in (dataclasses.replace(i,raw=b'bad'),dataclasses.replace(i,slot=r.slot(3,2))):
            with self.assertRaises(ERRORS):
                self.authority().claim(bad,**self.keys)
        self.assertFalse(self.authority().snapshot()["consumed"])

    def test_stale_witness_after_enrollment(self):
        self.f.d.w.prove(self.f.d.ticket())
        a,i,w=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w,i)
        self.assertFalse(w._dispatched)

    def test_parent_exit_before_claim_commit_no_handoff(self):
        a,i,w=self.start()
        auth=self.authority()
        def run():
            with patch.object(auth,"_fault",side_effect=lambda phase:os._exit(71) if phase=="before_ack_commit" else None):
                self.run_bound(w,i,auth)
            os._exit(72)
        self.f.d.child(run,{71})
        self.assertFalse(self.authority().snapshot()["consumed"])

    def test_parent_exit_after_claim_commit_no_reissue(self):
        a,i,w=self.start()
        auth=self.authority()
        def run():
            with patch.object(auth,"_fault",side_effect=lambda phase:os._exit(71) if phase=="after_ack_commit" else None):
                self.run_bound(w,i,auth)
            os._exit(72)
        self.f.d.child(run,{71})
        snap=self.authority().snapshot()
        self.assertTrue(snap["consumed"])
        self.assertEqual(self.inspect(snap["receipt_sha256"])["intent_sha256"],i.sha256)
        a2,i2,w2=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w2,i2)
        self.assertFalse(w2._dispatched)

    def test_parent_exit_after_clean_ack_before_readback(self):
        a,i,w=self.start()
        def run():
            result=self.run_bound(w,i)
            if result["status"]=="ack_matched_held":
                os._exit(71)
            os._exit(72)
        self.f.d.child(run,{71})
        snap=self.authority().snapshot()
        self.assertTrue(snap["consumed"])
        held=self.inspect(snap["receipt_sha256"])
        self.assertFalse(held["fixture_remote_commit_verified"])
        a2,i2,w2=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w2,i2)
        self.assertFalse(w2._dispatched)

    def test_child_exit_after_commit_claim_stays_consumed(self):
        a,i,w=self.start()
        def die(phase):
            if phase=="after_fixture_commit":
                os._exit(73)
        with patch.object(process,"_fault",side_effect=die):
            with self.assertRaises(ERRORS):
                self.run_bound(w,i)
        self.assertEqual(w.snapshot(),i.raw)
        self.assertTrue(self.authority().snapshot()["consumed"])
        self.assertEqual(a.restart_hold()["status"],"unknown_held")

    def test_fifth_restore_detected_by_retained_receipt_but_negative_control(self):
        old=self.f.path.read_bytes()
        a,i,w=self.start()
        receipt=self.run_bound(w,i)["fixture_lineage_claim_receipt_sha256"]
        self.f.path.write_bytes(old)
        with self.assertRaises(ERRORS):
            self.inspect(receipt)
        # Without external receipt pin at launch, restored genesis can replay fixture.
        a2,i2,w2=self.start()
        self.assertEqual(self.run_bound(w2,i2)["fixture_lineage_intent_sha256"],i.sha256)

    def test_all_five_restore_negative_control_and_external_receipt_detection(self):
        old=[p.read_bytes() for p in self.f.paths]
        a,i,w=self.start()
        receipt=self.run_bound(w,i)["fixture_lineage_claim_receipt_sha256"]
        for path,raw in zip(self.f.paths,old,strict=True):
            path.write_bytes(raw)
        with self.assertRaises(ERRORS):
            self.inspect(receipt)
        a2,i2,w2=self.start()
        self.assertEqual(self.run_bound(w2,i2)["fixture_lineage_intent_sha256"],i.sha256)

    def test_receipt_mac_tamper_no_reissue(self):
        a,i,w=self.start()
        self.run_bound(w,i)
        with sqlite3.connect(self.f.path) as db:
            db.execute("UPDATE lineage_authority_fixture SET mac=?",(b'0'*32,))
        with self.assertRaises(ERRORS):
            self.authority()

    def test_wrong_expected_receipt_refused(self):
        a,i,w=self.start()
        self.run_bound(w,i)
        with self.assertRaises(ERRORS):
            self.inspect("0"*64)

    def test_two_processes_same_claim_only_one(self):
        a,i,w=self.start()
        def run():
            try:
                self.authority().claim(i,**self.keys)
            except ERRORS:
                os._exit(22)
            os._exit(21)
        import multiprocessing
        children=[multiprocessing.get_context("fork").Process(target=run) for _ in range(2)]
        for child in children: child.start()
        for child in children: self.f.d.join(child,{21,22})
        self.assertEqual(sorted(child.exitcode for child in children),[21,22])

    def test_epoch_review_consumed_first_blocks_ack(self):
        self.f.reopen().review(**self.f.f.args(self.pin))
        a,i,w=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w,i)
        self.assertFalse(w._dispatched)

    def test_all_four_predecessor_locks_held_at_ack_commit(self):
        a,i,w=self.start()
        auth=self.authority()
        seen=[]
        def fault(phase):
            if phase=="before_ack_commit":
                for path in self.f.init_paths:
                    with sqlite3.connect(path,timeout=0,isolation_level=None) as db:
                        with self.assertRaises(sqlite3.OperationalError):
                            db.execute("BEGIN IMMEDIATE")
                    seen.append(path)
        with patch.object(auth,"_fault",side_effect=fault):
            self.run_bound(w,i,auth)
        self.assertEqual(seen,list(self.f.init_paths))

    def test_mixed_existing_identities_from_two_rows_rejected(self):
        # Fresh separate fixture with two completed rows, then explicitly enroll.
        f=fixture.LineageAuthorityTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.d.reserve()
        first=f.d.f.rows()[0]
        f.d.f.next_plan();f.d.f.approval_id="c"*32;f.d.f.challenge="c"*32
        f.d.reserve()
        f.enroll()
        self.f=f;self.pin=f.pin;self.row=f.d.f.rows()[-1]
        a,i,w=self.start(approval_id=first[5])
        with self.assertRaises(ERRORS):
            self.run_bound(w,i)
        self.assertFalse(w._dispatched)
        self.assertFalse(self.authority().snapshot()["consumed"])

    def test_denied_confirmed_row_never_handoff(self):
        f=fixture.LineageAuthorityTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        args=f.d.inputs();args.update(f.d.f.inputs("deny"))
        f.d.s.reserve(**args)
        f.enroll()
        self.f=f;self.pin=f.pin;self.row=f.d.f.rows()[-1]
        a,i,w=self.start()
        with self.assertRaises(ERRORS):
            self.run_bound(w,i)
        self.assertFalse(w._dispatched)
