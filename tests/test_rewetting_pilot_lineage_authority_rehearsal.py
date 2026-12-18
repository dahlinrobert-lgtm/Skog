"""One-shot durable inert review: process exits, CAS and rollback boundaries."""
import multiprocessing
import os
import sqlite3
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_lineage_authority_rehearsal as authority
import test_rewetting_pilot_epoch_review as fixture

AKEY=b"L"*32


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fixture required")
class LineageAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.EpochReviewTests("test_consumed_identities_and_inert_receipt_no_file_mutation")
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.d=self.f.d
        self.init_paths=self.d.paths
        folder=self.d.path.parent.parent/"lineage"
        folder.mkdir()
        self.path=folder/"authority.sqlite"
        self.paths=(*self.init_paths,self.path)

    def enroll(self,census=None):
        self.pin=(census or self.f.observe()).pin
        authority.initialize_fixture(*self.paths,retained_pin=self.pin,
                  old_policy=self.f.policy,old_custody_epoch=3,witness_test_key=fixture.fixture.KEY,
                  authority_test_key=AKEY)
        return self.reopen()

    def reopen(self,**changes):
        return authority.DurableLineageAuthority(*self.paths,**{
            "retained_pin":self.pin,"requester_recovery_test_key":fixture.RKEY,
            "owner_recovery_test_key":fixture.OKEY,"witness_test_key":fixture.fixture.KEY,
            "authority_test_key":AKEY,**changes})

    def test_consumption_exact_readback_four_files_unchanged(self):
        self.d.reserve()
        a=self.enroll()
        before=[p.read_bytes() for p in self.init_paths]
        args=self.f.args(self.pin)
        result=a.review(**args)
        self.assertEqual(before,[p.read_bytes() for p in self.init_paths])
        self.assertTrue(result["fixture_lineage_consumed"])
        self.assertTrue(result["successor_held"])
        for flag in (*authority.FALSE_FLAGS,"external_lineage_authority_verified"):
            self.assertIs(result[flag],False)
        snap=self.reopen().snapshot()
        self.assertEqual(snap,{"generation":1,"consumed":True,
                              "receipt_sha256":result["fixture_lineage_receipt_sha256"],
                              "successor_held":True,"execution_allowed":False})
        with self.assertRaisesRegex(approval.ProposalRejected,"consumed"):
            self.reopen().review(**args)
        with self.assertRaisesRegex(approval.ProposalRejected,"consumed"):
            self.reopen().review(**self.f.args(self.pin))

    def test_all_four_predecessor_locks_held_at_authority_commit(self):
        a=self.enroll()
        seen=[]
        def fault(phase):
            if phase=="before_commit":
                for path in self.init_paths:
                    with sqlite3.connect(path,timeout=0,isolation_level=None) as db:
                        with self.assertRaises(sqlite3.OperationalError):
                            db.execute("BEGIN IMMEDIATE")
                    seen.append(path)
        with patch.object(a,"_fault",side_effect=fault):
            a.review(**self.f.args(self.pin))
        self.assertEqual(seen,list(self.init_paths))

    def crash(self,a,phase,args):
        def run():
            with patch.object(a,"_fault",side_effect=lambda p:os._exit(71) if p==phase else None):
                a.review(**args)
            os._exit(72)
        self.d.child(run,{71})

    def test_exit_before_commit_no_consumption_no_receipt(self):
        a=self.enroll()
        args=self.f.args(self.pin)
        self.crash(a,"before_commit",args)
        b=self.reopen()
        self.assertFalse(b.snapshot()["consumed"])
        self.assertTrue(b.review(**args)["fixture_lineage_consumed"])

    def test_exit_after_commit_lost_receipt_no_reissue(self):
        a=self.enroll()
        args=self.f.args(self.pin)
        self.crash(a,"after_commit",args)
        b=self.reopen()
        self.assertTrue(b.snapshot()["consumed"])
        self.assertTrue(b.snapshot()["receipt_sha256"])
        with self.assertRaisesRegex(approval.ProposalRejected,"consumed"):
            b.review(**args)

    def concurrent(self,args):
        def run(arg):
            try:
                self.reopen().review(**arg)
            except approval.ProposalRejected:
                os._exit(22)
            os._exit(21)
        children=[multiprocessing.get_context("fork").Process(target=run,args=(arg,)) for arg in args]
        for p in children:
            p.start()
        for p in children:
            self.d.join(p,{21,22})
        self.assertEqual(sorted(p.exitcode for p in children),[21,22])
        self.assertTrue(self.reopen().snapshot()["consumed"])

    def test_same_request_concurrent_only_one_commit(self):
        self.enroll()
        args=self.f.args(self.pin)
        self.concurrent([args,args])

    def test_distinct_requests_same_predecessor_only_one_commit(self):
        self.enroll()
        self.concurrent([self.f.args(self.pin),self.f.args(self.pin)])

    def test_stale_full_pin_after_enrollment_no_commit(self):
        a=self.enroll()
        self.d.w.prove(self.d.ticket())
        with self.assertRaisesRegex(approval.ProposalRejected,"retained_pin_mismatch"):
            a.review(**self.f.args(self.pin))
        self.assertFalse(a.snapshot()["consumed"])

    def test_all_four_rollback_rejected_with_retained_authority(self):
        old=[p.read_bytes() for p in self.init_paths]
        self.d.reserve()
        a=self.enroll()
        for p,raw in zip(self.init_paths,old,strict=True):
            p.write_bytes(raw)
        with self.assertRaisesRegex(approval.ProposalRejected,"retained_pin_mismatch"):
            a.review(**self.f.args(self.pin))
        self.assertFalse(a.snapshot()["consumed"])

    def test_authority_rollback_same_predecessor_negative_control(self):
        a=self.enroll()
        old=self.path.read_bytes()
        args=self.f.args(self.pin)
        first=a.review(**args)
        self.path.write_bytes(old)
        b=self.reopen()
        self.assertFalse(b.snapshot()["consumed"])
        self.assertEqual(b.review(**args),first)
        self.assertFalse(first["execution_allowed"])
        self.assertFalse(first["epoch_transition_applied"])

    def test_pending_intent_and_missing_nonce_stay_held(self):
        self.d.crash_reserve("after_advance_commit",False)
        a=self.enroll()
        result=a.review(**self.f.args(self.pin))
        self.assertTrue(result["predecessor_held"])
        self.assertTrue(result["successor_held"])
        self.assertFalse(result["nonce_census_complete"])
        self.assertEqual(result["last_event_kind"],"intent")
        self.assertTrue(a.snapshot()["consumed"])

    def test_invalid_mac_no_consumption(self):
        a=self.enroll()
        args=self.f.args(self.pin,owner_mac=b"?"*32)
        with self.assertRaises(approval.ProposalRejected):
            a.review(**args)
        self.assertFalse(a.snapshot()["consumed"])

    def test_missing_alias_existing_and_wrong_key_reject(self):
        self.enroll()
        with self.assertRaises(approval.ProposalRejected):
            self.enroll()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(authority_test_key=b"Z"*32)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen(authority_test_key=fixture.RKEY)
        self.path.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        self.assertFalse(self.path.exists())
        os.link(self.d.path,self.path)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_authenticated_state_tamper_reject(self):
        a=self.enroll()
        a.review(**self.f.args(self.pin))
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE lineage_authority_fixture SET mac=?",(b"Z"*32,))
        with self.assertRaisesRegex(approval.ProposalRejected,"mac_mismatch"):
            self.reopen()

    def test_explicit_enrollment_rejects_stale_pin(self):
        c=self.f.observe()
        self.d.w.prove(self.d.ticket())
        with self.assertRaisesRegex(approval.ProposalRejected,"enrollment_pin_mismatch"):
            self.enroll(c)
        self.assertFalse(self.path.exists())

    def test_correct_mac_cannot_make_receipt_execution_allowed(self):
        import json
        a=self.enroll()
        a.review(**self.f.args(self.pin))
        with sqlite3.connect(self.path) as db:
            obj=json.loads(db.execute("SELECT state FROM lineage_authority_fixture").fetchone()[0])
            obj["receipt"]["execution_allowed"]=True
            obj["receipt_sha256"]=authority.epoch._digest(obj["receipt"])
            raw=authority._encode(obj)
            db.execute("UPDATE lineage_authority_fixture SET state=?,mac=?",
                       (raw,authority._mac(AKEY,raw)))
        with self.assertRaisesRegex(approval.ProposalRejected,"receipt_invalid"):
            self.reopen()
