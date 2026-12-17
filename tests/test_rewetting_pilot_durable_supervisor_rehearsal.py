"""Third SQLite domain, real parent exits and conservative reattachment."""
from dataclasses import replace
import multiprocessing
import os
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_durable_supervisor_rehearsal as persist
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
import test_rewetting_pilot_integrated_rehearsal as fixture


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fork fixture required")
class DurableSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.IntegratedTests("test_exact_identity_head_and_timing_persist_never_authorize")
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.state=Path(self.f.tmp.name)/"supervisor.sqlite"
        persist.initialize_fixture(self.f.journal,self.f.checkpoint,self.state,
                                   policy=self.f.policy,custody_epoch=3)
        self.s=self.reopen()

    def reopen(self,**changes):
        obj=persist.DurableSupervisor(self.f.journal,self.f.checkpoint,self.state,**{
            "policy":self.f.policy,"custody_epoch":3,"requester_test_key":fixture.RKEY,
            "approver_test_key":fixture.OKEY,"head_test_key":fixture.HKEY,**changes})
        if obj._supervisor is not None:
            self.f.witness=obj._supervisor._witness
        return obj

    def reserve(self,action="allow",**changes):
        return self.s.reserve(**{**self.f.inputs(action),**changes})

    def events(self):
        with sqlite3.connect(self.state) as db:
            return [persist.Event(*r[:-1]) for r in db.execute("SELECT * FROM supervisor_fixture_events ORDER BY seq")]

    def assert_reopen_held(self,rows,last):
        self.s=self.reopen()
        self.assertTrue(self.s.snapshot()["held"])
        self.assertEqual(self.s.snapshot()["last_event"],last)
        with self.assertRaisesRegex(approval.ProposalRejected,"durable_supervisor_held"):
            self.reserve()
        self.assertEqual(len(self.f.rows()),rows)
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)

    def test_exact_intent_and_confirmation_then_confirmed_restart(self):
        r=self.reserve()
        events=self.events()
        self.assertEqual([e.kind for e in events],["genesis","intent","confirmed"])
        self.assertEqual(events[1][2:-1],events[2][2:-1])
        self.assertEqual(events[1].approval_id,self.f.approval_id)
        self.assertEqual(events[2].row_sha256,persist._digest(list(self.f.rows()[0])))
        self.assertEqual(events[2].next_sha256,r["journal_sha256"])
        self.assertTrue(r["fixture_intent_confirmed"])
        for flag in ("durable_supervisor_custody_verified","trusted_recovery_verified",
                     "execution_allowed","source_contact_authorized"):
            self.assertIs(r[flag],False)
        self.s=self.reopen()
        self.assertEqual(self.s.snapshot()["head"],(1,r["journal_sha256"]))
        self.f.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"duplicate"):
            self.reserve()
        self.assertEqual(len(self.events()),3)
        self.f.next_plan();self.f.approval_id="c"*32
        self.assertEqual(self.reserve()["generation"],2)

    def test_intent_is_durable_before_worker_dispatch(self):
        actual=supervisor.FixtureSupervisor.reserve
        def verify_intent(obj,**kw):
            events=self.events()
            self.assertEqual(events[-1].kind,"intent")
            self.assertEqual(self.f.rows(),[])
            concurrent=self.reopen()
            self.assertTrue(concurrent.snapshot()["held"])
            self.assertEqual(concurrent.snapshot()["local_dispatch_attempts"],0)
            return actual(obj,**kw)
        with patch.object(supervisor.FixtureSupervisor,"reserve",new=verify_intent):
            self.reserve()
        self.assertEqual(len(self.events()),3)

    def test_deny_confirmed_restart_cannot_reverse(self):
        self.assertEqual(self.reserve("deny")["status"],"synthetic_terminal_denial")
        self.s=self.reopen();self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve("allow")
        self.assertEqual(len(self.f.rows()),1)

    def test_later_revocation_confirmed_hold_survives_restart(self):
        self.assertEqual(self.reserve(revoked=(False,True,False))["status"],"synthetic_consumed_then_held")
        self.assert_reopen_held(1,"confirmed_hold")

    def test_worker_crash_durable_unknown_hold(self):
        def fault(phase):
            if phase=="before_worker_reserve":
                os._exit(71)
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_reopen_held(0,"unknown_hold")

    def test_wrong_ack_or_lost_confirmation_keeps_unknown(self):
        with patch.object(supervisor,"_ack_bytes",return_value=b"{}"),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_reopen_held(1,"unknown_hold")

    def test_pending_intent_not_promoted_even_if_pair_committed(self):
        args=self.f.inputs()
        self.crash("after_worker_return",args)
        self.assertEqual(len(self.f.rows()),1)
        self.assert_reopen_held(1,"intent")

    def crash(self,phase,args):
        def run():
            def fault(p):
                if p==phase:
                    os._exit(73)
            with patch.object(persist,"_fault",side_effect=fault):
                self.s.reserve(**args)
            os._exit(74)
        child=multiprocessing.get_context("fork").Process(target=run)
        child.start();child.join(timeout=15)
        if child.is_alive():
            child.terminate();child.join();self.fail("fixture parent timeout")
        self.assertEqual(child.exitcode,73)

    def test_actual_parent_exit_before_intent_commit_no_dispatch(self):
        self.crash("before_intent_commit",self.f.inputs())
        self.assertEqual(self.f.rows(),[])
        self.s=self.reopen()
        self.assertEqual(self.s.snapshot()["last_event"],"genesis")
        self.assertEqual(self.reserve()["generation"],1)

    def test_actual_parent_exit_after_intent_before_dispatch_holds(self):
        self.crash("after_intent_commit",self.f.inputs())
        self.assert_reopen_held(0,"intent")

    def test_actual_parent_exit_before_confirmation_holds(self):
        self.crash("before_confirmation",self.f.inputs())
        self.assert_reopen_held(1,"intent")

    def test_actual_parent_exit_after_confirmation_lost_reply_no_replay(self):
        self.crash("after_confirmation",self.f.inputs())
        self.s=self.reopen();self.f.challenge="c"*32
        self.assertEqual(self.s.snapshot()["last_event"],"confirmed")
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(len(self.f.rows()),1)
        self.f.next_plan();self.f.approval_id="c"*32
        self.assertEqual(self.reserve()["generation"],2)

    def test_stale_second_supervisor_cannot_dispatch(self):
        first=self.s
        second=self.reopen()
        self.s=first;self.f.witness=first._supervisor._witness
        self.reserve()
        self.s=second;self.f.witness=second._supervisor._witness
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(second.snapshot()["local_dispatch_attempts"],0)
        self.assertEqual(len(self.f.rows()),1)

    def test_restoring_third_only_rejected(self):
        old=self.state.with_suffix(".old")
        shutil.copyfile(self.state,old)
        self.reserve();shutil.copyfile(old,self.state)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_restoring_two_files_with_retained_third_rejected(self):
        jold=self.f.journal.with_suffix(".old");cold=self.f.checkpoint.with_suffix(".old")
        shutil.copyfile(self.f.journal,jold);shutil.copyfile(self.f.checkpoint,cold)
        self.reserve();shutil.copyfile(jold,self.f.journal);shutil.copyfile(cold,self.f.checkpoint)
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_third_only_restore_before_worker_commit_negative_control(self):
        old=self.state.with_suffix(".old")
        shutil.copyfile(self.state,old)
        self.crash("after_intent_commit",self.f.inputs())
        self.assert_reopen_held(0,"intent")
        # No pair mutation occurred, so the third file is the only evidence
        # of the pending dispatch. Losing it permits a retry: the third
        # domain itself must be protected by actual independent custody.
        shutil.copyfile(old,self.state)
        self.s=self.reopen()
        self.assertEqual(self.reserve()["generation"],1)

    def test_all_domain_restore_negative_control(self):
        paths=(self.f.journal,self.f.checkpoint,self.state)
        backups=[p.with_suffix(".old") for p in paths]
        for p,q in zip(paths,backups,strict=True):
            shutil.copyfile(p,q)
        self.reserve()
        for p,q in zip(paths,backups,strict=True):
            shutil.copyfile(q,p)
        # No independent witness is claimed: restoration of all 3 permits
        # exact replay, a negative control that must remain explicit.
        self.s=self.reopen()
        self.assertEqual(self.reserve()["generation"],1)

    def test_changed_epoch_or_policy_and_missing_state_no_bootstrap(self):
        for changes in ({"custody_epoch":4},{"policy":replace(self.f.policy,epoch=8)}):
            with self.assertRaises(approval.ProposalRejected):
                self.reopen(**changes)
        self.state.unlink()
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()
        self.assertFalse(self.state.exists())

    def test_malformed_confirmation_history_rejected(self):
        self.reserve()
        with sqlite3.connect(self.state) as db:
            db.execute("UPDATE supervisor_fixture_events SET ack_sha256=? WHERE kind='confirmed'",("f"*64,))
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_terminal_hold_flip_rejected_even_with_rehashed_last_event(self):
        self.reserve(revoked=(False,True,False))
        event=self.events()[-1]._replace(kind="confirmed")
        with sqlite3.connect(self.state) as db:
            db.execute("UPDATE supervisor_fixture_events SET kind=?,event_sha256=? WHERE seq=?",
                       (event.kind,persist._event_digest(event),event.seq))
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_same_generation_tampered_pair_with_rehashed_checkpoint_rejected(self):
        self.reserve()
        with sqlite3.connect(self.f.journal) as db:
            db.execute("UPDATE integrated_fixture_journal SET approver_sha256=?",("f"*64,))
        digest=persist.durable._digest(self.f.rows())
        with sqlite3.connect(self.f.checkpoint) as db:
            db.execute("UPDATE integrated_fixture_checkpoint SET journal_sha256=?",(digest,))
        with self.assertRaises(approval.ProposalRejected):
            self.reopen()

    def test_alias_or_reinitialization_denied(self):
        with self.assertRaises(approval.ProposalRejected):
            persist.initialize_fixture(self.f.journal,self.f.checkpoint,self.state,
                                       policy=self.f.policy,custody_epoch=3)
        with self.assertRaises(approval.ProposalRejected):
            persist.DurableSupervisor(self.f.journal,self.f.checkpoint,self.f.journal,
                policy=self.f.policy,custody_epoch=3,requester_test_key=fixture.RKEY,
                approver_test_key=fixture.OKEY,head_test_key=fixture.HKEY)

    def test_preflight_invalid_proof_no_intent_or_dispatch(self):
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(owner_mac="a"*64)
        self.assertEqual(len(self.events()),1)
        self.assertEqual(self.f.rows(),[])
        self.assertEqual(self.s.snapshot()["local_dispatch_attempts"],0)


if __name__=="__main__":
    unittest.main()
