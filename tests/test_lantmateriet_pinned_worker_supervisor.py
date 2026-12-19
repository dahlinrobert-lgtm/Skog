"""Actual spawned workers; synthetic response guard only."""
import multiprocessing as mp
import os
import unittest
from unittest.mock import patch

from scripts.lantmateriet_pinned_worker_supervisor import Phase, _reap, rehearse
from scripts.lantmateriet_pinned_read_budget import MAX_CHUNK


class SupervisorTests(unittest.TestCase):
    def run_case(self, case, deadline=5000):
        before = {p.pid for p in mp.active_children()}
        result = rehearse(case, deadline_ms=deadline)
        self.assertEqual({p.pid for p in mp.active_children()}, before)
        self.assertIsNotNone(result.exit_code)
        print(f"supervisor fixture {case}: {result.status}, phase={result.phase.name}, "
              f"exit={result.exit_code}, elapsed_ms={result.elapsed_ms}")
        return result

    def test_exact_receipt_after_clean_exit(self):
        result = self.run_case("ok")
        self.assertEqual((result.status, result.phase, result.exit_code),
                         ("VERIFIED", Phase.RESULT, 0))
        self.assertEqual(result.receipt.bytes_verified, MAX_CHUNK + 13)
        self.assertEqual(result.receipt.forwarded_requests, 3)
        self.assertEqual(result.receipt.reserved_range_bytes, MAX_CHUNK + 13)
        self.assertFalse(result.receipt.live_readiness_verified)

    def assert_deadline(self, case, phase):
        result = self.run_case(case, 2000)
        self.assertEqual((result.status, result.phase), ("DEADLINE", phase))
        self.assertNotEqual(result.exit_code, 0)
        self.assertIsNone(result.receipt)
        # Broad test sanity bound, not a hard-real-time claim.
        self.assertLess(result.elapsed_ms, 8000)
        self.assertGreaterEqual(result.elapsed_ms, 1900)
        return result

    def test_blocked_read_terminated(self):
        self.assert_deadline("block-read", Phase.BLOCKED_READ)

    def test_blocked_close_terminated(self):
        self.assert_deadline("block-close", Phase.BLOCKED_CLOSE)

    def test_complete_result_before_hung_exit_not_accepted(self):
        self.assert_deadline("block-after-result", Phase.BLOCKED_EXIT)

    @unittest.skipUnless(os.name == "posix", "POSIX SIGTERM fixture")
    def test_ignored_termination_escalates_to_kill(self):
        result = self.assert_deadline("ignore-terminate", Phase.BLOCKED_READ)
        self.assertEqual(result.exit_code, -9)

    def test_response_guard_failure_has_no_receipt(self):
        result = self.run_case("short-body")
        self.assertEqual((result.status, result.exit_code), ("REJECTED", 74))
        self.assertIsNone(result.receipt)

    def test_partial_missing_and_wrong_packet_rejected(self):
        for case in ("partial-result", "missing-result", "wrong-result"):
            with self.subTest(case=case):
                result = self.run_case(case)
                self.assertEqual((result.status, result.exit_code), ("REJECTED", 0))
                self.assertIsNone(result.receipt)

    def test_result_followed_by_crash_not_accepted(self):
        result = self.run_case("crash-after-result")
        self.assertEqual((result.status, result.phase, result.exit_code),
                         ("REJECTED", Phase.RESULT, 75))
        self.assertIsNone(result.receipt)

    def test_start_failure_never_returns_receipt(self):
        with patch("multiprocessing.process.BaseProcess.start", side_effect=OSError):
            result = rehearse("ok")
        self.assertEqual((result.status, result.exit_code), ("SUPERVISOR_ERROR", None))
        self.assertIsNone(result.receipt)

    def test_unconfirmed_cleanup_is_not_success(self):
        class Unreapable:
            exitcode = None

            def __init__(self):
                self.actions = []

            def terminate(self):
                self.actions.append("terminate")

            def kill(self):
                self.actions.append("kill")

            def join(self, wait):
                self.actions.append(wait)

        process = Unreapable()
        self.assertFalse(_reap(process))
        self.assertEqual(process.actions, ["terminate", 0.5, "kill", 0.5])

    def test_invalid_fixtures_never_start_worker(self):
        for case, deadline in (("other", 1000), ("ok", True), ("ok", 0),
                               ("ok", 10001), (None, 1000)):
            with self.subTest(case=case, deadline=deadline), self.assertRaises(ValueError):
                rehearse(case, deadline_ms=deadline)


if __name__ == "__main__":
    unittest.main()
