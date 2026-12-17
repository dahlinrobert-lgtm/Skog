"""Actual fork/pipe/exit/timeout fixtures; no real authority or network."""
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import time
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_integrated_rehearsal as integrated
from scripts import rewetting_pilot_plan_only as base
from scripts import rewetting_pilot_supervisor_rehearsal as supervisor
import test_rewetting_pilot_integrated_rehearsal as fixture


@unittest.skipUnless(os.name=="posix" and hasattr(os,"fork"),"POSIX fork fixture required")
class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.IntegratedTests("test_exact_identity_head_and_timing_persist_never_authorize")
        self.addCleanup(self.f.doCleanups)
        self.f.setUp()
        self.s=self.new_supervisor()
        self.f.witness=self.s._witness

    def new_supervisor(self):
        return supervisor.FixtureSupervisor(
            self.f.journal,self.f.checkpoint,policy=self.f.policy,custody_epoch=3,
            requester_test_key=fixture.RKEY,approver_test_key=fixture.OKEY,head_test_key=fixture.HKEY)

    def reserve(self,action="allow",**changes):
        return self.s.reserve(**{**self.f.inputs(action),**changes})

    def assert_hold(self,expected_rows):
        before=self.s.snapshot()
        self.assertTrue(before["held"])
        self.assertEqual(len(self.f.rows()),expected_rows)
        with self.assertRaisesRegex(approval.ProposalRejected,"supervisor_held"):
            self.reserve()
        self.assertEqual(self.s.snapshot(),before)

    def test_exact_ack_clean_exit_and_independent_local_readback(self):
        result=self.reserve()
        self.assertEqual(result["status"],"synthetic_integrated_consumption_only")
        self.assertTrue(result["worker_ack_fixture_matched"])
        self.assertTrue(result["worker_exit_clean_observed"])
        self.assertTrue(result["parent_readback_fixture_matched"])
        self.assertFalse(result["independent_process_custody_verified"])
        self.assertFalse(result["execution_allowed"])
        self.assertFalse(result["source_contact_authorized"])
        self.assertEqual(self.s.snapshot()["head"],(1,result["journal_sha256"]))
        self.f.next_plan();self.f.approval_id="c"*32;self.f.challenge="c"*32
        self.assertEqual(self.reserve()["generation"],2)
        self.assertEqual(self.s.snapshot()["worker_attempts"],2)

    def test_known_duplicate_no_worker_dispatch(self):
        self.reserve()
        self.f.challenge="c"*32
        with self.assertRaisesRegex(approval.ProposalRejected,"duplicate"):
            self.reserve()
        self.assertEqual(self.s.snapshot()["worker_attempts"],1)
        self.assertFalse(self.s.snapshot()["held"])

    def test_deny_is_terminal_with_clean_ack(self):
        r=self.reserve("deny")
        self.assertEqual(r["status"],"synthetic_terminal_denial")
        self.assertEqual(self.f.rows()[0][-1],"deny")
        self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["worker_attempts"],1)

    def test_later_revocation_with_ack_retained_and_held(self):
        r=self.reserve(revoked=(False,True,False))
        self.assertEqual(r["status"],"synthetic_consumed_then_held")
        self.assertEqual(self.s.snapshot()["head"][0],1)
        self.assert_hold(1)

    def test_preflight_invalid_proof_no_worker_dispatch(self):
        with self.assertRaises(approval.ProposalRejected):
            self.reserve(owner_mac="a"*64)
        self.assertEqual(self.s.snapshot()["worker_attempts"],0)
        self.assertEqual(self.f.rows(),[])

    def test_worker_actual_exit_before_reservation(self):
        def fault(phase):
            if phase=="before_worker_reserve":
                os._exit(71)
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_hold(0)

    def test_worker_actual_exit_between_commits(self):
        def fault(phase):
            if phase=="after_journal_commit":
                os._exit(72)
        with patch.object(integrated,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["head"][0],0)
        self.assert_hold(1)

    def test_worker_actual_exit_after_checkpoint_before_ack(self):
        def fault(phase):
            if phase=="after_checkpoint_commit":
                os._exit(73)
        with patch.object(integrated,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["head"][0],0)
        self.assert_hold(1)

    def test_worker_acks_then_nonzero_exit(self):
        def fault(phase):
            if phase=="after_worker_ack":
                os._exit(79)
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_hold(1)

    def test_partial_or_malformed_ack_clean_exit_holds(self):
        with patch.object(supervisor,"_ack_bytes",return_value=b'{"schema":'),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_hold(1)

    def test_oversized_ack_bound_and_hold(self):
        def child(witness,inputs,fd):
            os.write(fd,b"x"*(supervisor.MAX_ACK_BYTES+1))
            os.close(fd)
            os._exit(0)
        with patch.object(supervisor,"_child",side_effect=child),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assert_hold(0)

    def test_correct_ack_without_commit_never_advances(self):
        inputs=self.f.inputs()
        w=self.s._witness
        row=w._prepare(**inputs)
        expected=w._result(row,(1,integrated.durable._digest([row])),
                           inputs["current_policies"],inputs["revoked"])
        payload=base.canonical_json(expected)
        def child(witness,inputs,fd):
            os.write(fd,payload)
            os.close(fd)
            os._exit(0)
        with patch.object(supervisor,"_child",side_effect=child),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["head"][0],0)
        self.assert_hold(0)

    def test_timeout_before_commit_kills_and_reaps_worker(self):
        actual_fork=os.fork
        pids=[]
        def fork():
            pid=actual_fork()
            if pid:
                pids.append(pid)
            return pid
        def fault(phase):
            if phase=="before_worker_reserve":
                time.sleep(5)
        started=time.monotonic()
        with patch.object(supervisor.os,"fork",side_effect=fork),patch.object(supervisor,"_fault",side_effect=fault):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve(timeout_ms=100)
        self.assertLess(time.monotonic()-started,3.0)
        self.assertEqual(len(pids),1)
        with self.assertRaises(ChildProcessError):
            os.waitpid(pids[0],os.WNOHANG)
        self.assert_hold(0)

    def test_full_ack_but_exit_hangs_timeout_holds_consumption(self):
        def fault(phase):
            if phase=="after_worker_ack":
                time.sleep(5)
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve(timeout_ms=600)
        self.assert_hold(1)

    def test_parent_lost_ack_after_advance_holds(self):
        def fault(phase):
            if phase=="after_parent_advance":
                raise RuntimeError("fixture caller acknowledgement lost")
        with patch.object(supervisor,"_fault",side_effect=fault),self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["head"][0],1)
        self.assert_hold(1)

    def test_retained_parent_dual_restore_rejects_before_dispatch(self):
        jold=self.f.journal.with_suffix(".old")
        cold=self.f.checkpoint.with_suffix(".old")
        shutil.copyfile(self.f.journal,jold);shutil.copyfile(self.f.checkpoint,cold)
        self.reserve()
        shutil.copyfile(jold,self.f.journal);shutil.copyfile(cold,self.f.checkpoint)
        self.f.next_plan();self.f.approval_id="c"*32;self.f.challenge="c"*32
        with self.assertRaises(approval.ProposalRejected):
            self.reserve()
        self.assertEqual(self.s.snapshot()["worker_attempts"],1)
        self.assert_hold(0)

    def test_parent_restart_nonempty_denied_all_domain_restore_negative_control(self):
        jold=self.f.journal.with_suffix(".old")
        cold=self.f.checkpoint.with_suffix(".old")
        shutil.copyfile(self.f.journal,jold);shutil.copyfile(self.f.checkpoint,cold)
        self.reserve()
        with self.assertRaises(approval.ProposalRejected):
            self.new_supervisor()
        # Loss of parent memory PLUS both files restored permits replay;
        # that is a deliberately negative control, not a recovery procedure.
        shutil.copyfile(jold,self.f.journal);shutil.copyfile(cold,self.f.checkpoint)
        self.s=self.new_supervisor()
        self.f.witness=self.s._witness
        self.assertEqual(self.reserve()["generation"],1)

    def test_fork_failure_latches_hold_without_journal_write(self):
        with patch.object(supervisor.os,"fork",side_effect=OSError("fixture fork failed")):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve()
        self.assert_hold(0)

    def test_non_main_thread_dispatch_denied(self):
        args=self.f.inputs()
        with ThreadPoolExecutor(1) as pool:
            result=pool.submit(self.s.reserve,**args)
            with self.assertRaisesRegex(approval.ProposalRejected,"single_thread_posix_required"):
                result.result(timeout=3)
        self.assertEqual(self.s.snapshot()["worker_attempts"],0)

    def test_invalid_timeout_no_dispatch(self):
        for value in (True,0,5001,None):
            with self.assertRaises(approval.ProposalRejected):
                self.reserve(timeout_ms=value)
        self.assertEqual(self.s.snapshot()["worker_attempts"],0)


if __name__=="__main__":
    unittest.main()
