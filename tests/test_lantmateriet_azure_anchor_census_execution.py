"""Public synthetic fixtures: no Azure, credentials or live transport."""
from dataclasses import replace
import json
import multiprocessing as mp
from pathlib import Path
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_azure_anchor_census_execution import (
    Disposition, Reply, disposition_bytes, execute_fixture, _reserve, _one,
)
from scripts.lantmateriet_azure_anchor_census_plan import Rejected, MAX_BODY
from tests.test_lantmateriet_azure_anchor_census_plan import scope, body

KEY = Ed25519PrivateKey.from_private_bytes(b"\x93" * 32)
REV = "a" * 40


def sign(s, per=5000, total=30000, revision=REV):
    signature = KEY.sign(disposition_bytes(s, revision, per, total))
    return Disposition(revision, per, total, signature)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        now = int(time.time())
        self.s = scope(not_before=now - 1, expires=now + 120)
        self.replies = [Reply(200, json.dumps(body(self.s, i)).encode()) for i in range(8)]

    def run_fixture(self, *, s=None, disposition=None, replies=None, root=None, revision=REV):
        s = self.s if s is None else s
        return execute_fixture(s, sign(s) if disposition is None else disposition, revision,
                               self.root if root is None else root,
                               self.replies if replies is None else replies)

    def test_complete_still_hold_and_no_private_data(self):
        report = self.run_fixture()
        self.assertEqual(report["fixture_attempts_started"], 8)
        self.assertEqual(report["observed_requests"], 8)
        self.assertEqual(report["coverage"], "all_responses_observed_unverified")
        self.assertIsNone(report["fixture_execution_stop"])
        self.assertTrue(report["direct_child_cleanup_confirmed"])
        for key in ("owner_authorized", "release", "live_dispatch", "effective_permissions_verified",
                    "exact_version_worm_verified", "independent_restore_domain_verified"):
            self.assertFalse(report[key])
        self.assertEqual(report["decision"], "HOLD")
        for value in (self.s.account_id, self.s.nonce, self.s.principal, "PRIVATE_IP"):
            self.assertNotIn(value, json.dumps(report))

    def test_replay_different_disposition_same_nonce(self):
        self.replies[0] = Reply(403, b"private error")
        self.run_fixture()
        for d in (sign(self.s), sign(self.s, per=3000, total=12000)):
            with self.assertRaises(Rejected):
                self.run_fixture(disposition=d)
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_signature_revision_and_budget_tampering(self):
        d = sign(self.s)
        for changed in (replace(d, signature=b"x"*64), replace(d, per_request_ms=4000),
                        replace(d, revision="b"*40), replace(d, total_ms=30001)):
            with self.assertRaises(Rejected):
                self.run_fixture(disposition=changed)
        with self.assertRaises(Rejected):
            self.run_fixture(disposition=d, revision="b"*40)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_scope_and_expiry_binding(self):
        with self.assertRaises(Rejected):
            self.run_fixture(s=replace(self.s, nonce="b"*32), disposition=sign(self.s))
        with self.assertRaises(Rejected):
            sign(replace(self.s, container="other-container"))
        expired = replace(self.s, not_before=self.s.not_before-10, expires=self.s.not_before)
        with self.assertRaises(Rejected):
            self.run_fixture(s=expired, disposition=sign(expired))
        self.assertFalse(list(self.root.iterdir()))

    def test_invalid_budget(self):
        for per,total in ((0,1000),(25001,30000),(1000,999),(1000,300001),(True,1000)):
            with self.assertRaises(Rejected):
                sign(self.s, per=per, total=total)

    def test_non_200_stops_without_reading_error(self):
        self.replies[1] = Reply(403, b"private-secret")
        r = self.run_fixture()
        self.assertEqual(r["fixture_attempts_started"], 2)
        self.assertEqual(r["fixture_execution_stop"], "metadata_unavailable")
        self.assertNotIn("private-secret", json.dumps(r))

    def test_invalid_metadata_stops_prefix(self):
        self.replies[0] = Reply(200, b'{"a":1,"a":2}')
        r = self.run_fixture()
        self.assertEqual(r["fixture_attempts_started"], 1)
        self.assertEqual(r["fixture_execution_stop"], "invalid_or_incomplete_metadata")

    def test_stream_oversize_stops_and_never_observes(self):
        self.replies[0] = Reply(200, b"x"*(MAX_BODY+1))
        r = self.run_fixture()
        self.assertEqual(r["fixture_attempts_started"], 1)
        self.assertEqual(r["observed_requests"], 0)
        self.assertEqual(r["fixture_execution_stop"], "response_budget_exceeded")
        self.assertTrue(r["direct_child_cleanup_confirmed"])

    def test_exact_stream_boundary(self):
        raw = self.replies[0].body
        self.replies[0] = Reply(200, raw + b" "*(MAX_BODY-len(raw)))
        self.replies[1] = Reply(403, b"")
        r = self.run_fixture()
        self.assertEqual(r["fixture_attempts_started"], 2)
        self.assertEqual(r["rows"][0]["status"], "observed_unverified")

    def test_hang_before_during_and_after_response(self):
        for i,case in enumerate(("before","read","after","ignore_term")):
            with self.subTest(case=case):
                s = replace(self.s, nonce=f"{i+1:032x}")
                replies = self.replies.copy()
                replies[0] = replace(replies[0], case=case)
                r = self.run_fixture(s=s, disposition=sign(s, per=400,total=2000), replies=replies)
                self.assertEqual(r["fixture_attempts_started"], 1)
                self.assertEqual(r["fixture_execution_stop"], "deadline")
                self.assertEqual(r["observed_requests"], 0)
                self.assertTrue(r["direct_child_cleanup_confirmed"])
                self.assertFalse(mp.active_children())
                with self.assertRaises(Rejected):
                    self.run_fixture(s=s, replies=replies)

    def test_worker_wrong_request_binding_never_observed(self):
        result, status, raw, started, cleanup = _one(
            mp.get_context("spawn"), self.s, 0, "0"*64, self.replies[0],
            time.monotonic()+5)
        self.assertEqual((result,status,raw), ("invalid_result",None,None))
        self.assertTrue(started)
        self.assertTrue(cleanup)

    def test_child_crash(self):
        self.replies[0] = replace(self.replies[0], case="crash")
        r = self.run_fixture()
        self.assertEqual(r["fixture_execution_stop"], "process_error")
        self.assertEqual(r["fixture_attempts_started"], 1)
        self.assertTrue(r["direct_child_cleanup_confirmed"])

    def test_total_deadline_does_not_dispatch_next(self):
        self.replies[1] = replace(self.replies[1], case="read")
        r = self.run_fixture(disposition=sign(self.s, per=600,total=600))
        self.assertEqual(r["fixture_execution_stop"], "deadline")
        self.assertLessEqual(r["fixture_attempts_started"], 2)
        self.assertTrue(r["direct_child_cleanup_confirmed"])

    def test_exclusive_reservation_race(self):
        def attempt(_):
            try:
                _reserve(self.root, self.s)
                return True
            except Rejected:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(16))), 1)

    def test_preexisting_partial_marker_blocks(self):
        (self.root / (self.s.nonce+".hold")).touch()
        with self.assertRaises(Rejected):
            self.run_fixture()

    def test_missing_and_symlink_root_block(self):
        missing = self.root / "missing"
        link = self.root / "link"
        link.symlink_to(self.root, target_is_directory=True)
        for root in (missing, link):
            with self.assertRaises(Rejected):
                self.run_fixture(root=root)

    def test_invalid_fixture_rejected_before_reservation(self):
        for replies in ([], self.replies[:7], [Reply(True,b"")]+self.replies[1:],
                        [Reply(200,b"x"*(MAX_BODY+2))]+self.replies[1:]):
            with self.assertRaises(Rejected):
                self.run_fixture(replies=replies)
        self.assertFalse(list(self.root.iterdir()))


if __name__ == "__main__":
    unittest.main()
