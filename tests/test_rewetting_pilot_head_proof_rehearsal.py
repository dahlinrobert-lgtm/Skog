"""Offline correctly-MACed stale/foreign head rejection; test key only."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import socket
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_head_proof_rehearsal as proof
from scripts import rewetting_pilot_plan_only as base

KEY=b"x"*32
NOW=1_800_000_000


class HeadProofTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard=patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.expected=proof.HeadExpectation(2,7,"a"*64,"b"*64,"789","c"*32,NOW,NOW+10)
        self.raw=proof.expected_bytes(self.expected)
        self.mac=proof.fixture_mac(KEY,self.raw)
        self.verifier=proof.SyntheticHeadVerifier(self.expected,fixture_key=KEY)

    def verify(self,raw=None,mac=None,now=NOW):
        raw=self.raw if raw is None else raw
        return self.verifier.verify_once(raw,proof.fixture_mac(KEY,raw) if mac is None else mac,
                                         now_utc_epoch=now)

    def test_exact_mac_never_authorizes(self):
        obj=self.verify()
        self.assertEqual(obj["generation"],7)
        self.assertTrue(obj["fixture_challenge_consumed"])
        for flag in ("witness_authenticated","fresh_external_head_verified","trusted_clock_verified",
                     "independent_checkpoint_custody_verified","authoritative_ledger_verified",
                     "trusted_owner_approval_verified","source_contact_authorized","execution_allowed",
                     "live_enabled","publication_allowed"):
            self.assertIs(obj[flag],False)

    def test_correct_mac_stale_generation_even_new_challenge(self):
        stale=proof.expected_bytes(replace(self.expected,generation=6,journal_sha256="d"*64))
        with self.assertRaisesRegex(approval.ProposalRejected,"fixture_head_binding_mismatch"):
            self.verify(raw=stale)

    def test_correct_mac_old_epoch(self):
        with self.assertRaises(approval.ProposalRejected):
            self.verify(raw=proof.expected_bytes(replace(self.expected,epoch=1)))

    def test_wrong_digest_same_generation(self):
        with self.assertRaises(approval.ProposalRejected):
            self.verify(raw=proof.expected_bytes(replace(self.expected,journal_sha256="d"*64)))

    def test_old_challenge_and_new_run(self):
        for kw in ({"challenge":"d"*32},{"request_sha256":"d"*64},{"run_id":"790"},
                   {"issued_at":NOW-1,"expires_at":NOW+9}):
            with self.subTest(kw=kw),self.assertRaises(approval.ProposalRejected):
                self.verify(raw=proof.expected_bytes(replace(self.expected,**kw)))

    def test_expiry_exclusive_and_clock_type(self):
        for now in (NOW-1,NOW+10,NOW+11,True,None):
            with self.subTest(now=now),self.assertRaises(approval.ProposalRejected):
                self.verify(now=now)
        self.assertEqual(self.verify(now=NOW+9)["status"],"synthetic_head_binding_only")

    def test_wrong_mac_and_key(self):
        for mac in (None,"d"*64,proof.fixture_mac(b"y"*32,self.raw)):
            # None explicitly tests absent MAC via direct call.
            with self.assertRaises(approval.ProposalRejected):
                self.verifier.verify_once(self.raw,mac,now_utc_epoch=NOW)
        with self.assertRaises(approval.ProposalRejected):
            proof.SyntheticHeadVerifier(self.expected,fixture_key=b"")

    def test_canonical_scope_and_extra_keys(self):
        obj=json.loads(self.raw)
        for kw in ({"scope":"provision"},{"repository":"other/repo"},{"run_attempt":"2"},
                   {"synthetic_only":False},{"execution_allowed":True}):
            with self.assertRaises(approval.ProposalRejected):
                self.verify(raw=base.canonical_json({**obj,**kw}))
        with self.assertRaises(approval.ProposalRejected):
            self.verify(raw=self.raw+b"\n")

    def test_replay_same_challenge_denied(self):
        self.verify()
        with self.assertRaisesRegex(approval.ProposalRejected,"fixture_challenge_consumed"):
            self.verify()

    def test_concurrent_same_fixture_one_result(self):
        barrier=threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                return self.verify()["status"]
            except approval.ProposalRejected:
                return "denied"
        with ThreadPoolExecutor(2) as pool:
            futures=[pool.submit(attempt) for _ in range(2)]
            self.assertCountEqual([f.result(timeout=10) for f in futures],
                                  ["synthetic_head_binding_only","denied"])

    def test_malformed_expectation(self):
        for kw in ({"epoch":0},{"generation":True},{"generation":129},{"challenge":"0"*32},
                   {"run_id":"０１２"},{"expires_at":NOW+11},{"issued_at":NOW+10}):
            with self.subTest(kw=kw),self.assertRaises(approval.ProposalRejected):
                replace(self.expected,**kw)

    def test_recreated_verifier_demonstrates_no_durable_replay_claim(self):
        self.verify()
        fresh=proof.SyntheticHeadVerifier(self.expected,fixture_key=KEY)
        obj=fresh.verify_once(self.raw,self.mac,now_utc_epoch=NOW)
        self.assertTrue(obj["fixture_challenge_consumed"])
        self.assertFalse(obj["authoritative_ledger_verified"])
        self.assertFalse(obj["execution_allowed"])


if __name__=="__main__":
    unittest.main()
