"""Externally retained synthetic generation CAS, rollback and lost ACK controls."""
import dataclasses
import os
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_generation_rehearsal as g
from scripts import rewetting_pilot_custody_ack_process_rehearsal as process
from scripts import rewetting_pilot_lineage_authority_rehearsal as lineage
from scripts import rewetting_pilot_remote_custody_rehearsal as r
import test_rewetting_pilot_custody_ack_lineage_rehearsal as fixture

GKEY=b'g'*32
CHALLENGE='d'*32
ERRORS=fixture.ERRORS


@unittest.skipUnless(os.name=='posix' and hasattr(os,'fork'),'POSIX fixture required')
class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.AckLineageTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.witness=g.RetainedGenerationFixture(self.f.pin,fixture_key=GKEY)

    def inputs(self):
        a,i,w=self.f.start()
        p=self.witness.issue_enrolled_proof(i.sha256,CHALLENGE)
        return a,i,w,p

    def run_guarded(self,w,i,p,**changes):
        args=dict(proof=p,challenge=CHALLENGE,proof_key=GKEY,**self.f.keys)
        auth=changes.pop('authority',None) or self.f.authority()
        witness=changes.pop('witness',self.witness)
        args.update(changes)
        return g.run_guarded_worker(w,i,auth,witness,**args)

    def test_exact_external_reservation_before_local_claim_and_seal_before_handoff(self):
        a,i,w,p=self.inputs()
        auth=self.f.authority()
        original_claim=auth.claim
        original_run=process.FixtureWorker.run
        def at_claim(*args,**kw):
            self.assertEqual(self.witness.snapshot()['generation'],1)
            self.assertFalse(auth.snapshot()['consumed'])
            return original_claim(*args,**kw)
        def at_handoff(worker,intent):
            snap=self.witness.snapshot()
            self.assertEqual(snap['generation'],2)
            self.assertEqual(snap['receipt_sha256'],auth.snapshot()['receipt_sha256'])
            return original_run(worker,intent)
        with patch.object(auth,'claim',side_effect=at_claim),patch.object(process.FixtureWorker,'run',new=at_handoff):
            out=self.run_guarded(w,i,p,authority=auth)
        self.assertEqual(out['fixture_generation'],2)
        self.assertEqual(w.snapshot(),i.raw)
        self.assertTrue(all(out[k] is False for k in r.FLAGS))
        self.assertFalse(out['external_generation_authority_verified'])
        self.assertFalse(self.witness.snapshot()['retry_allowed'])

    def test_missing_proof_or_witness_no_claim(self):
        for mode in ('proof','witness'):
            a,i,w,p=self.inputs()
            with self.assertRaises(ERRORS):
                if mode=='proof':
                    self.run_guarded(w,i,None)
                else:
                    self.run_guarded(w,i,p,witness=None)
            self.assertFalse(w._dispatched)
            self.assertEqual(self.witness.snapshot()['generation'],0)

    def test_wrong_mac_and_distinct_key(self):
        for proof,key in ((None,b'z'*32),(None,fixture.KEY)):
            a,i,w,p=self.inputs()
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p,proof_key=key)
            self.assertFalse(w._dispatched)
        a,i,w,p=self.inputs()
        with self.assertRaises(ERRORS):
            self.run_guarded(w,i,dataclasses.replace(p,mac='0'*64))

    def test_valid_mac_wrong_pin_intent_challenge(self):
        for changes in ({'pin_sha256':'0'*64},{'intent_sha256':'0'*64},{'challenge':'e'*32}):
            a,i,w,p=self.inputs()
            bad=g.sign_fixture(dataclasses.replace(p,**changes),GKEY)
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,bad)
            self.assertFalse(w._dispatched)
        self.assertEqual(self.witness.snapshot()['generation'],0)

    def test_signed_stale_future_or_wrong_generation(self):
        for mode in ('stale','future','sealed'):
            a,i,w,p=self.inputs()
            if mode=='stale':
                bad=dataclasses.replace(p,issued_ns=p.issued_ns-g.MAX_AGE_NS-1)
            elif mode=='future':
                bad=dataclasses.replace(p,issued_ns=p.issued_ns+g.MAX_AGE_NS)
            else:
                bad=dataclasses.replace(p,generation=2,stage='sealed_held',receipt_sha256='1'*64)
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,g.sign_fixture(bad,GKEY))
            self.assertFalse(w._dispatched)

    def test_challenge_reuse_with_ack_not_accepted(self):
        a,i,w,p=self.inputs()
        p=self.witness.issue_enrolled_proof(i.sha256,i.ack_challenge)
        with self.assertRaises(ERRORS):
            self.run_guarded(w,i,p,challenge=i.ack_challenge)
        self.assertFalse(w._dispatched)

    def test_concurrent_same_fresh_proof_one_external_reservation(self):
        a,i,w,p=self.inputs()
        results=[]
        barrier=threading.Barrier(2)
        def reserve():
            barrier.wait()
            try:
                self.witness.reserve(p,intent_sha256=i.sha256,challenge=CHALLENGE)
                results.append(True)
            except r.Rejected:
                results.append(False)
        t=[threading.Thread(target=reserve) for _ in range(2)]
        for x in t:x.start()
        for x in t:x.join(2)
        self.assertEqual(sorted(results),[False,True])
        self.assertEqual(self.witness.snapshot()['generation'],1)

    def test_reservation_lost_reply_burns_external_attempt(self):
        a,i,w,p=self.inputs()
        reserve=self.witness.reserve
        def lost(*args,**kw):
            reserve(*args,**kw)
            raise r.Rejected('fixture_lost_reserve_reply')
        with patch.object(self.witness,'reserve',side_effect=lost):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],1)
        self.assertFalse(self.f.authority().snapshot()['consumed'])
        self.assertFalse(w._dispatched)
        self.assert_no_replay(p)

    def assert_no_replay(self,p):
        a,i,w=self.f.start()
        with self.assertRaises(ERRORS):
            self.run_guarded(w,i,p)
        self.assertFalse(w._dispatched)
        with self.assertRaises(ERRORS):
            self.witness.issue_enrolled_proof(i.sha256,'e'*32)

    def test_local_claim_failure_after_external_reserve_no_retry(self):
        a,i,w,p=self.inputs()
        auth=self.f.authority()
        with patch.object(auth,'claim',side_effect=r.Rejected('fixture')):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p,authority=auth)
        self.assertEqual(self.witness.snapshot()['generation'],1)
        self.assertFalse(w._dispatched)
        self.assert_no_replay(p)

    def test_local_readback_mismatch_after_commit_no_handoff(self):
        a,i,w,p=self.inputs()
        auth=self.f.authority()
        with patch.object(auth,'inspect_hold',return_value={'intent_sha256':'0'*64,'receipt_sha256':'0'*64}):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p,authority=auth)
        self.assertTrue(auth.snapshot()['consumed'])
        self.assertEqual(self.witness.snapshot()['generation'],1)
        self.assertFalse(w._dispatched)

    def test_seal_lost_reply_no_handoff_or_retry(self):
        a,i,w,p=self.inputs()
        seal=self.witness.seal
        def lost(**kw):
            seal(**kw)
            raise r.Rejected('fixture_lost_seal_reply')
        with patch.object(self.witness,'seal',side_effect=lost):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],2)
        self.assertFalse(w._dispatched)
        self.assert_no_replay(p)

    def test_signed_seal_wrong_receipt_no_handoff(self):
        a,i,w,p=self.inputs()
        seal=self.witness.seal
        def wrong(**kw):
            result=seal(**kw)
            return g.sign_fixture(dataclasses.replace(result,receipt_sha256='0'*64),GKEY)
        with patch.object(self.witness,'seal',side_effect=wrong):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],2)
        self.assertFalse(w._dispatched)

    def test_child_exit_after_commit_both_claims_held(self):
        a,i,w,p=self.inputs()
        def die(phase):
            if phase=='after_fixture_commit':
                os._exit(73)
        with patch.object(process,'_fault',side_effect=die):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(w.snapshot(),i.raw)
        self.assertTrue(self.f.authority().snapshot()['consumed'])
        self.assertEqual(self.witness.snapshot()['generation'],2)
        self.assertEqual(a.restart_hold()['status'],'unknown_held')

    def test_fifth_restore_blocked_before_local_claim(self):
        old=self.f.f.path.read_bytes()
        a,i,w,p=self.inputs()
        self.run_guarded(w,i,p)
        self.f.f.path.write_bytes(old)
        self.assertFalse(self.f.authority().snapshot()['consumed'])
        self.assert_no_replay(p)
        self.assertFalse(self.f.authority().snapshot()['consumed'])

    def test_all_five_restore_blocked_before_local_claim(self):
        old=[path.read_bytes() for path in self.f.f.paths]
        a,i,w,p=self.inputs()
        self.run_guarded(w,i,p)
        for path,raw in zip(self.f.f.paths,old,strict=True):
            path.write_bytes(raw)
        self.assert_no_replay(p)
        self.assertFalse(self.f.authority().snapshot()['consumed'])

    def test_rollback_while_external_pending_still_blocked(self):
        old=[path.read_bytes() for path in self.f.f.paths]
        a,i,w,p=self.inputs()
        auth=self.f.authority()
        with patch.object(auth,'claim',side_effect=r.Rejected('fixture')):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p,authority=auth)
        for path,raw in zip(self.f.f.paths,old,strict=True):
            path.write_bytes(raw)
        self.assert_no_replay(p)
        self.assertEqual(self.witness.snapshot()['generation'],1)

    def test_external_witness_recreated_negative_control(self):
        old=[path.read_bytes() for path in self.f.f.paths]
        a,i,w,p=self.inputs()
        self.run_guarded(w,i,p)
        for path,raw in zip(self.f.f.paths,old,strict=True):
            path.write_bytes(raw)
        # Replacing the independently surviving object defeats the fixture.
        self.witness=g.RetainedGenerationFixture(self.f.pin,fixture_key=GKEY)
        a,i,w,p=self.inputs()
        self.assertEqual(self.run_guarded(w,i,p)['fixture_generation'],2)

    def test_local_consumed_without_external_state_refuses_before_reserve(self):
        a,i,w,p=self.inputs()
        self.f.authority().claim(i,**self.f.keys)
        with self.assertRaises(ERRORS):
            self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],0)
        self.assertFalse(w._dispatched)

    def test_seal_before_reserve_and_duplicate_seal_rejected(self):
        a,i,w,p=self.inputs()
        args=dict(intent_sha256=i.sha256,challenge=CHALLENGE,receipt_sha256='1'*64)
        with self.assertRaises(ERRORS):
            self.witness.seal(**args)
        self.witness.reserve(p,intent_sha256=i.sha256,challenge=CHALLENGE)
        with self.assertRaises(ERRORS):
            self.witness.seal(**{**args,'challenge':'e'*32})
        self.witness.seal(**args)
        with self.assertRaises(ERRORS):
            self.witness.seal(**args)

    def test_local_restore_during_seal_refused_on_final_readback(self):
        old=self.f.f.path.read_bytes()
        a,i,w,p=self.inputs()
        seal=self.witness.seal
        def restore(**kw):
            result=seal(**kw)
            self.f.f.path.write_bytes(old)
            return result
        with patch.object(self.witness,'seal',side_effect=restore):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],2)
        self.assertFalse(w._dispatched)
        self.assert_no_replay(p)

    def test_deadline_expiry_after_external_reserve_keeps_pending(self):
        a,i,w,p=self.inputs()
        reserve=self.witness.reserve
        def expire(*args,**kw):
            reserve(*args,**kw)
            a._deadline=0
        with patch.object(self.witness,'reserve',side_effect=expire):
            with self.assertRaises(ERRORS):
                self.run_guarded(w,i,p)
        self.assertEqual(self.witness.snapshot()['generation'],1)
        self.assertFalse(self.f.authority().snapshot()['consumed'])
        self.assertFalse(w._dispatched)
