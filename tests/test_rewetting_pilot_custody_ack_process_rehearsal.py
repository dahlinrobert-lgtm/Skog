"""Actual fork/exit, bounded ACK pipe and existing retained witness tests."""
import dataclasses
import os
import time
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_ack_process_rehearsal as p
from scripts import rewetting_pilot_custody_ack_rehearsal as a
from scripts import rewetting_pilot_custody_wire_rehearsal as wire
from scripts import rewetting_pilot_remote_custody_rehearsal as r
from scripts import rewetting_pilot_epoch_review as epoch
from scripts import rewetting_pilot_approval_contract as approval
import test_rewetting_pilot_custody_ack_rehearsal as fixture
import test_rewetting_pilot_durable_event_anchor_rehearsal as anchor_fixture


@unittest.skipUnless(os.name=='posix' and hasattr(os,'fork'),'POSIX fork required')
class AckProcessTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture.AckTests()
        self.f.setUp()
        self.worker = p.FixtureWorker(self.f.attempt)
        self.addCleanup(self.worker.close)
        self.i = self.f.start()

    def fault(self,phase):
        def die(at):
            if at==phase:
                os._exit(73)
        with patch.object(p,'_fault',side_effect=die):
            with self.assertRaises(r.Rejected):
                self.worker.run(self.i)
        self.assertTrue(self.worker._reaped)
        self.f.held()
        with self.assertRaises(r.Rejected):
            p.FixtureWorker(self.f.attempt).run(self.i)

    def test_exact_worker_ack_and_exact_census_readback(self):
        result = self.worker.run(self.i)
        self.assertEqual(result['status'],'ack_matched_held')
        self.assertEqual(self.worker._worker_exit,0)
        self.assertTrue(self.worker._reaped)
        self.assertEqual(self.worker.snapshot(),self.i.raw)
        # Separate synthetic reader evidence; not an actual provider readback.
        self.f.store.slots[self.i.slot] = self.worker.snapshot()
        self.assertTrue(self.f.confirm()['fixture_exact_readback'])
        self.f.held('confirmed_held')

    def test_exit_before_fixture_commit(self):
        self.fault('before_fixture_commit')
        self.assertIsNone(self.worker.snapshot())

    def test_exit_after_commit_before_ack(self):
        self.fault('after_fixture_commit')
        self.assertEqual(self.worker.snapshot(),self.i.raw)

    def test_exit_after_header_truncated(self):
        self.fault('after_ack_header')
        self.assertEqual(self.worker.snapshot(),self.i.raw)

    def test_exit_after_full_ack_nonzero_rejected(self):
        self.fault('after_ack_body')
        self.assertEqual(self.worker._worker_exit,73)

    def test_exit_after_eof_nonzero_rejected(self):
        self.fault('after_ack_eof')
        self.assertEqual(self.worker._worker_exit,73)

    def test_stalled_ack_or_exit_killed_and_reaped(self):
        for phase in ('after_fixture_commit','after_ack_header','after_ack_eof'):
            with self.subTest(phase=phase):
                f = fixture.AckTests()
                f.setUp()
                f.attempt = a.RetainedAttempt(fixture.GENESIS,reader_key=fixture.KEY,
                                              writer_key=fixture.WKEY,timeout_seconds=.25)
                i = f.start()
                worker = p.FixtureWorker(f.attempt)
                try:
                    def stall(at):
                        if at==phase:
                            time.sleep(8)
                    start=time.monotonic()
                    with patch.object(p,'_fault',side_effect=stall):
                        with self.assertRaises(r.Rejected):
                            worker.run(i)
                    self.assertLess(time.monotonic()-start,3)
                    self.assertTrue(worker._reaped)
                    self.assertEqual(worker.snapshot(),i.raw)
                    f.held()
                finally:
                    worker.close()

    def test_oversize_header_rejected_before_body(self):
        def malformed(fd,slot,intent,key):
            os.write(fd,(a.MAX_ACK_BYTES+1).to_bytes(4,'big'))
            time.sleep(8)
        with patch.object(p,'_child',side_effect=malformed):
            with self.assertRaisesRegex(r.Rejected,'wire_size'):
                self.worker.run(self.i)
        self.assertTrue(self.worker._reaped)
        self.f.held()

    def test_extra_byte_or_second_frame_rejected(self):
        for extra in (b'x',b'\0\0\0\1x'):
            f=fixture.AckTests();f.setUp();i=f.start();w=p.FixtureWorker(f.attempt)
            try:
                def malformed(fd,slot,intent,key):
                    raw=f.ack(intent)
                    os.write(fd,len(raw).to_bytes(4,'big')+raw+extra)
                    os._exit(0)
                with patch.object(p,'_child',side_effect=malformed):
                    with self.assertRaisesRegex(r.Rejected,'wire_extra_bytes'):
                        w.run(i)
                f.held()
            finally:
                w.close()

    def test_wrong_mac_clean_exit_still_held(self):
        def malformed(fd,slot,intent,key):
            raw=a.sign_ack_fixture(a.ack_body(intent,'created'),b'x'*32)
            os.write(fd,len(raw).to_bytes(4,'big')+raw)
            os._exit(0)
        with patch.object(p,'_child',side_effect=malformed):
            with self.assertRaisesRegex(r.Rejected,'ack_mac'):
                self.worker.run(self.i)
        self.f.held()

    def test_clean_ack_but_restart_before_readback_never_reissues(self):
        self.worker.run(self.i)
        self.f.held()
        with self.assertRaises(r.Rejected):
            self.f.confirm()
        with self.assertRaises(r.Rejected):
            p.FixtureWorker(self.f.attempt).run(self.i)

    def test_wrong_envelope_never_dispatches(self):
        bad=dataclasses.replace(self.i,ack_challenge='d'*32)
        with self.assertRaises(r.Rejected):
            self.worker.run(bad)
        self.assertFalse(self.worker._dispatched)
        self.assertEqual(self.worker.run(self.i)['status'],'ack_matched_held')

    def test_no_second_worker_before_or_after_ack(self):
        with patch.object(self.f.attempt,'accept_ack',side_effect=r.Rejected('fixture')):
            with self.assertRaises(r.Rejected):
                self.worker.run(self.i)
        with self.assertRaises(r.Rejected):
            p.FixtureWorker(self.f.attempt).run(self.i)

    def test_frame_cap_does_not_change_census_wire_capacity(self):
        self.assertGreater(wire.MAX_WIRE_BYTES,a.MAX_ACK_BYTES)
        self.assertEqual(wire.MAX_WIRE_BYTES,768*1024)


@unittest.skipUnless(os.name=='posix' and hasattr(os,'fork'),'POSIX fork required')
class RetainedRestartTests(unittest.TestCase):
    def setUp(self):
        self.f=anchor_fixture.DurableAnchorTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def observe(self):
        return epoch.observe_fixture(*self.f.paths,**self.f.keys)

    def review(self,seen,**changes):
        event=self.f.d.events()[-1]
        args=dict(retained_pin=seen.pin,request_sha256=event.request_sha256,
                  approval_id=event.approval_id,**self.f.keys)
        args.update(changes)
        return p.retained_restart_review(*self.f.paths,**args)

    def test_parent_exit_after_durable_intent_before_worker_retains_hold(self):
        self.f.crash_reserve('after_advance_commit',False)
        seen=self.observe()
        self.assertTrue(seen.held)
        result=self.review(seen)
        self.assertFalse(result['nonce_census_complete'])
        self.assertFalse(result['retry_allowed'])
        self.assertFalse(result['fixture_remote_commit_verified'])
        self.assertTrue(all(result[k] is False for k in r.FLAGS))
        self.f.s=self.f.reopen()
        with self.assertRaises(approval.ProposalRejected):
            self.f.reserve()
        self.assertEqual(self.f.d.events()[-1].kind,'intent')

    def test_parent_exit_after_worker_before_confirmation_witness_mismatch(self):
        self.f.crash_reserve('before_advance_commit',True)
        with self.assertRaises(approval.ProposalRejected):
            self.observe()
        self.assertEqual(len(self.f.f.rows()),1)
        with self.assertRaises(approval.ProposalRejected):
            self.f.reopen()

    def test_parent_exit_after_confirmation_existing_consumption_held(self):
        self.f.crash_reserve('after_advance_commit',True)
        seen=self.observe()
        self.assertTrue(seen.nonce_census_complete)
        result=self.review(seen)
        self.assertFalse(result['retry_allowed'])
        self.assertFalse(result['fixture_remote_commit_verified'])

    def test_old_retained_pin_rejected_and_foreign_consumption_rejected(self):
        old=self.observe()
        self.f.reserve()
        seen=self.observe()
        with self.assertRaises(r.Rejected):
            self.review(old)
        with self.assertRaises(r.Rejected):
            self.review(seen,request_sha256='0'*64)

    def test_witness_missing_never_recreated(self):
        self.f.reserve()
        seen=self.observe()
        self.f.path.unlink()
        with self.assertRaises((approval.ProposalRejected,OSError)):
            self.review(seen)
        self.assertFalse(self.f.path.exists())
