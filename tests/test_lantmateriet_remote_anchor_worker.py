"""Actual blocked local write workers and post-reap read-only diagnostics."""
from dataclasses import replace
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected, _hash
from scripts.lantmateriet_reader_head_anchor import HeadAnchor
from scripts.lantmateriet_durable_remote_anchor import RemoteJournal, DurableAnchorClient
from scripts.lantmateriet_remote_anchor_observation import (
    ObservationChallenge, ObservationVerifier, observe_pending,
)
from scripts.lantmateriet_remote_head_anchor import _own
from scripts.lantmateriet_remote_anchor_worker import (
    _CLIENT, _SERVICE, _NOW, _fixture, rehearse, verify_evidence,
)

NONCE = "a"*32
OBSERVER = Ed25519PrivateKey.from_private_bytes(b"\x54"*32)
DEADLINE = 2500


@unittest.skipUnless(sys.platform == "linux", "local direct child and flock fixture")
class WorkerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"once"
        self.binding,self.scope,self.cid,self.sid,self.before,self.after,self.request,self.reply = _fixture(NONCE)

    def run_case(self, case, status, phase, client_count, service_count, state, *, killed=None):
        r = rehearse(self.root, NONCE, case, deadline_ms=DEADLINE)
        self.assertEqual((r.status,r.phase),(status,phase))
        self.assertTrue(r.hold)
        evidence = verify_evidence(r, nonce=NONCE, case=case, deadline_ms=DEADLINE)
        self.assertTrue(evidence["direct_child_reaped"])
        self.assertFalse(evidence["release"])
        if killed is not None:
            self.assertEqual(r.exit_code,killed)
            self.assertGreaterEqual(r.elapsed_ms,DEADLINE)
            self.assertLess(r.elapsed_ms,DEADLINE+4000)
        if status != "VERIFIED_LOCAL_RECEIPT_KEEP_HOLD":
            self.assertIsNone(r.receipt)
        # Reacquire every cooperating file lock in read-only mode after actual reap.
        common = dict(scope=self.scope,client_key=_own(_CLIENT),server_key=_own(_SERVICE),
                      observation_only=True)
        for label,jid,count in (("client",self.cid,client_count),("service",self.sid,service_count)):
            j = RemoteJournal(self.root/(label+".sqlite"), role=label.upper(), journal_id=jid, **common)
            try:
                c,_,_,pending,observed = j.status()
                self.assertEqual(c,count)
                if count == 1:
                    self.assertEqual(pending[0],self.request)
                if count == 2:
                    self.assertEqual(observed,self.after)
            finally:
                j.close()
        a = HeadAnchor(self.root/"anchor.sqlite",self.binding,observation_only=True)
        try:
            a.verify(state)
        finally:
            a.close()
        with self.assertRaises(FileExistsError):
            rehearse(self.root,NONCE,case,deadline_ms=DEADLINE)
        return r

    def observe(self, classification):
        paths = {n:self.root/(n+".sqlite") for n in ("client","service","anchor")}
        old = {n:p.read_bytes() for n,p in paths.items()}
        q = ObservationChallenge(self.scope,self.cid,self.sid,_hash(self.request),
                                 "b"*32,_NOW,_NOW+30)
        frame = observe_pending(q,binding=self.binding,client_path=paths["client"],
                                service_path=paths["service"],anchor_path=paths["anchor"],
                                client_key=_own(_CLIENT),server_key=_own(_SERVICE),
                                observer_key=OBSERVER,clock=lambda:_NOW)
        v = ObservationVerifier(observer_key=_own(OBSERVER),client_key=_own(_CLIENT),
                                server_key=_own(_SERVICE),clock=lambda:_NOW)
        self.assertEqual(v.verify(q,frame)["classification"],classification)
        self.assertEqual(old,{n:p.read_bytes() for n,p in paths.items()})
        with self.assertRaises(ActivationRejected):
            DurableAnchorClient(journal_path=paths["client"],journal_id=self.cid,scope=self.scope,
                                client_key=_CLIENT,server_key=_own(_SERVICE),clock=lambda:_NOW,
                                transport=lambda _:self.fail("unexpected retry"))

    def test_clean_exit_exact_receipt_still_hold(self):
        r = self.run_case("ok","VERIFIED_LOCAL_RECEIPT_KEEP_HOLD","RESULT",2,2,self.after,killed=None)
        self.assertEqual(r.receipt,self.reply)
        self.assertEqual(r.exit_code,0)

    def test_block_after_client_request(self):
        self.run_case("client-before","DEADLINE","CLIENT_REQUEST",1,0,self.before,killed=-signal.SIGTERM)
        self.observe("NO_SERVICE_RECORD_HOLD")

    def test_block_after_service_request(self):
        self.run_case("service-before","DEADLINE","SERVICE_REQUEST",1,1,self.before,killed=-signal.SIGTERM)
        self.observe("BEFORE_UNCERTAIN_HOLD")

    def test_block_after_real_anchor_commit(self):
        self.run_case("service-after","DEADLINE","ANCHOR_COMMITTED",1,1,self.after,killed=-signal.SIGTERM)
        self.observe("AFTER_WITHOUT_RECEIPT_HOLD")

    def test_block_after_durable_service_receipt(self):
        self.run_case("client-after","DEADLINE","SERVICE_RECEIPT",1,2,self.after,killed=-signal.SIGTERM)
        self.observe("APPLIED_RECEIPT_HOLD")

    def test_block_after_complete_shared_receipt(self):
        self.run_case("after-result","DEADLINE","RESULT",2,2,self.after,killed=-signal.SIGTERM)

    def test_sigkill_escalation_actual_worker(self):
        self.run_case("ignore-term","DEADLINE","SERVICE_REQUEST",1,1,self.before,killed=-signal.SIGKILL)
        self.observe("BEFORE_UNCERTAIN_HOLD")

    def test_crash_after_complete_shared_receipt(self):
        r = self.run_case("crash-result","REJECTED","RESULT",2,2,self.after)
        self.assertEqual(r.exit_code,76)

    def test_partial_shared_receipt(self):
        self.run_case("partial-result","REJECTED","CLIENT_RECEIPT",2,2,self.after)

    def test_wrong_shared_receipt(self):
        self.run_case("wrong-result","REJECTED","RESULT",2,2,self.after)

    def test_missing_shared_receipt(self):
        self.run_case("missing-result","REJECTED","CLIENT_RECEIPT",2,2,self.after)

    def test_unconfirmed_cleanup_never_attests(self):
        # Simulate unavailable cleanup confirmation after the real child has exited.
        with patch("scripts.lantmateriet_remote_anchor_worker._reap",return_value=False):
            r = rehearse(self.root,NONCE,"ok",deadline_ms=DEADLINE)
        self.assertEqual(r.status,"CLEANUP_UNCONFIRMED")
        self.assertIsNone(r.evidence)
        self.assertIsNone(r.receipt)
        with self.assertRaises(ActivationRejected):
            verify_evidence(r,nonce=NONCE,case="ok",deadline_ms=DEADLINE)

    def test_evidence_tamper_and_mismatched_attempt(self):
        r = self.run_case("ok","VERIFIED_LOCAL_RECEIPT_KEEP_HOLD","RESULT",2,2,self.after)
        for altered in (replace(r,evidence=r.evidence[:-1]+b" "),
                        replace(r,receipt=None),replace(r,hold=False),
                        replace(r,elapsed_ms=r.elapsed_ms+1)):
            with self.assertRaises(ActivationRejected):
                verify_evidence(altered,nonce=NONCE,case="ok",deadline_ms=DEADLINE)
        for nonce,case,budget in (("c"*32,"ok",DEADLINE),(NONCE,"after-result",DEADLINE),
                                  (NONCE,"ok",DEADLINE+1)):
            with self.assertRaises(ActivationRejected):
                verify_evidence(r,nonce=nonce,case=case,deadline_ms=budget)

    def test_spawn_error_no_receipt_or_attestation(self):
        with patch("multiprocessing.process.BaseProcess.start",side_effect=OSError("fixture")):
            r = rehearse(self.root,NONCE,"ok",deadline_ms=DEADLINE)
        self.assertEqual(r.status,"SUPERVISOR_ERROR")
        self.assertIsNone(r.receipt)
        self.assertIsNone(r.evidence)
        self.assertTrue(r.hold)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_invalid_inputs_no_provision(self):
        for nonce,case,budget in (("bad","ok",DEADLINE),(NONCE,"arbitrary",DEADLINE),
                                  (NONCE,"ok",True),(NONCE,"ok",99)):
            with self.assertRaises(ValueError):
                rehearse(self.root,nonce,case,deadline_ms=budget)
        self.assertFalse(self.root.exists())


if __name__ == "__main__":
    unittest.main()
