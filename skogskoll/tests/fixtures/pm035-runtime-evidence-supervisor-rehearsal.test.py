"""Actual local child enforcement; no external provider or private file access."""
import hashlib
from pathlib import Path
import runpy
import signal
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
T = runpy.run_path(str(HERE / "pm035-runtime-evidence-supervisor-rehearsal.py"))
SOURCE = (HERE / "pm035-runtime-evidence-supervisor-worker.py").read_bytes()


class Tests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        for key in ("real_host_qualified", "real_transport_qualified", "execution_authorized",
                    "acquisition_authorized", "runtime_qualified", "browser_authorized"):
            self.assertIs(result[key], False)
        self.assertEqual(result["actual_provider_requests"], 0)
        self.assertIsNone(result["actual_wire_bytes"])
        self.assertNotIn("receipt.bin", str(result))
        self.assertNotIn("https:", str(result))

    def run_mode(self, mode):
        out = T["rehearse"](SOURCE, mode)
        self.assert_hold(out)
        self.assertTrue(out["child_started"])
        self.assertTrue(out["child_reaped"])
        self.assertTrue(out["artifact_cleaned"])
        self.assertGreater(out["child_maxrss_kib"], 0)
        self.assertLessEqual(out["cleanup_elapsed_ms"], T["CLEANUP_MS"])
        return out

    def test_exact_pinned_source_no_arbitrary_worker(self):
        self.assertEqual(hashlib.sha256(SOURCE).hexdigest(), T["WORKER_PIN"])
        with patch.object(T["subprocess"], "Popen", side_effect=AssertionError("spawned")):
            for src in (SOURCE+b" ", SOURCE.decode(), b""):
                with self.assertRaises(ValueError):
                    T["rehearse"](src)
            for mode in ("UNKNOWN", "OK --url", None, ["OK"]):
                with self.assertRaises(ValueError):
                    T["rehearse"](SOURCE, mode)

    def test_actual_wireless_child_policy_and_receipt(self):
        out=self.run_mode("OK")
        self.assertEqual(out["reason"],"synthetic_complete")
        self.assertTrue(out["rehearsal_pass"])
        self.assertEqual(out["exit_code"],0)
        self.assertTrue(out["receipt_match"])
        self.assertTrue(out["observed_worker_policy_receipt"])
        self.assertTrue(out["artifact_match"])
        self.assertEqual(out["artifact_bytes"],len(T["ARTIFACT"]))
        self.assertEqual(out["stdout_bytes"],len(T["EXPECTED_STDOUT"]))
        self.assertEqual(out["stderr_bytes"],0)
        self.assertLessEqual(out["child_maxrss_kib"],T["RSS_ACCEPT_KIB"])
        self.assertFalse(out["kill_sent"])
        # Exact child receipt requires actual denied socket/socketpair/open
        # and MemoryError on oversized allocation after rlimit readback.
        for key in ("socket_creation_denied","socketpair_denied","new_file_open_denied",
                    "oversized_allocation_denied","rlimits_readback","seccomp_loaded"):
            self.assertIs(T["EXPECTED"][key],True)

    def test_external_deadline_kills_and_reaps_sleeping_child(self):
        out=self.run_mode("HANG")
        self.assertTrue(out["test_ready_observed"])
        self.assertTrue(out["deadline_hit"])
        self.assertTrue(out["kill_sent"])
        self.assertEqual(out["exit_code"],-signal.SIGKILL)
        self.assertEqual(out["reason"],"wall_deadline")
        self.assertGreaterEqual(out["elapsed_to_stop_ms"],T["HANG_WALL_MS"])
        self.assertLess(out["total_elapsed_ms"],T["HANG_WALL_MS"]+T["CLEANUP_MS"]+500)
        self.assertFalse(out["rehearsal_pass"])

    def test_kernel_cpu_limit_terminates_busy_child(self):
        out=self.run_mode("CPU")
        self.assertTrue(out["test_ready_observed"])
        self.assertEqual(out["reason"],"worker_exit")
        self.assertIn(out["exit_code"],(-signal.SIGXCPU,-signal.SIGKILL))
        self.assertFalse(out["kill_sent"])
        self.assertFalse(out["deadline_hit"])
        self.assertFalse(out["rehearsal_pass"])

    def test_stdout_budget_stops_after_one_excess_byte(self):
        out=self.run_mode("OUTPUT_OVERFLOW")
        self.assertEqual(out["reason"],"stdout_cap")
        self.assertEqual(out["stdout_bytes"],T["OUT_CAP"]+1)
        self.assertFalse(out["receipt_match"])
        self.assertFalse(out["rehearsal_pass"])

    def test_any_stderr_fails_closed(self):
        out=self.run_mode("STDERR")
        self.assertEqual(out["reason"],"worker_stderr")
        self.assertGreater(out["stderr_bytes"],0)
        self.assertLessEqual(out["stderr_bytes"],T["ERR_CAP"]+1)
        self.assertFalse(out["rehearsal_pass"])

    def test_kernel_file_size_limit_blocks_one_excess_byte(self):
        out=self.run_mode("FILE_OVERFLOW")
        self.assertEqual(out["exit_code"],23)  # worker saw EFBIG at cap+1
        self.assertEqual(out["artifact_bytes"],T["FILE_CAP"])
        self.assertEqual(out["reason"],"worker_exit")
        self.assertFalse(out["artifact_match"])
        self.assertFalse(out["rehearsal_pass"])

    def test_invalid_receipt_cannot_turn_exit_zero_into_pass(self):
        out=self.run_mode("BAD_RECEIPT")
        self.assertEqual(out["exit_code"],0)
        self.assertTrue(out["artifact_match"])
        self.assertEqual(out["reason"],"receipt_mismatch")
        self.assertFalse(out["rehearsal_pass"])

    def test_missing_receipt_fails_closed(self):
        out=self.run_mode("NO_RECEIPT")
        self.assertEqual(out["exit_code"],0)
        self.assertEqual(out["stdout_bytes"],0)
        self.assertEqual(out["reason"],"receipt_mismatch")
        self.assertFalse(out["rehearsal_pass"])

    def test_exact_artifact_readback_required(self):
        out=self.run_mode("WRONG_ARTIFACT")
        self.assertEqual(out["exit_code"],0)
        self.assertTrue(out["receipt_match"])
        self.assertEqual(out["reason"],"artifact_mismatch")
        self.assertFalse(out["rehearsal_pass"])

    def test_spawn_failure_cleans_owned_temporary_file(self):
        with patch.object(T["subprocess"],"Popen",side_effect=OSError("synthetic start failure")):
            out=T["rehearse"](SOURCE)
        self.assert_hold(out)
        self.assertFalse(out["child_started"])
        self.assertTrue(out["artifact_cleaned"])
        self.assertEqual(out["reason"],"host_or_monitor_failure")
        self.assertFalse(out["rehearsal_pass"])

    def test_unsupported_host_never_attempts_spawn(self):
        with patch.dict(T["rehearse"].__globals__,{"supported":lambda:False}), \
             patch.object(T["subprocess"],"Popen",side_effect=AssertionError("spawned")):
            out=T["rehearse"](SOURCE)
        self.assert_hold(out)
        self.assertFalse(out["child_started"])
        self.assertEqual(out["reason"],"host_unsupported")

    def test_peak_rss_acceptance_is_not_hard_rss_limit(self):
        with patch.dict(T["rehearse"].__globals__,{"RSS_ACCEPT_KIB":1}):
            out=T["rehearse"](SOURCE)
        self.assert_hold(out)
        self.assertTrue(out["child_reaped"])
        self.assertTrue(out["artifact_cleaned"])
        self.assertTrue(out["receipt_match"])
        self.assertEqual(out["reason"],"rss_acceptance")
        self.assertFalse(out["rehearsal_pass"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
