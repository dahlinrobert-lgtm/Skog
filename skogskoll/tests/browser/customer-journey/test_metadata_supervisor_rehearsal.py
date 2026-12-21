"""Actual local fixed synthetic children only; no network or browser."""
import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

import metadata_supervisor_rehearsal as supervisor

@unittest.skipUnless(sys.platform == "linux", "Linux-only candidate")
class SupervisorTests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["status"], "hold")
        for key in ("hard_deadline_verified", "network_bytes_verified",
                    "transport_verified", "acquisition_authorized", "execution_authorized"):
            self.assertIs(result[key], False)

    def test_positive_sterile_environment(self):
        with patch.dict(os.environ, {"SYNTHETIC_SECRET": "PRIVATE_FIXTURE",
                                    "HTTPS_PROXY": "https://invalid.invalid"}):
            result = supervisor.rehearse("ok")
        self.assert_hold(result)
        self.assertEqual(result["fixture_status"], "passed")
        self.assertEqual(result["reason"], "fixture_pass")
        self.assertEqual(result["stdout_bytes_read"], 10)
        self.assertEqual(result["stderr_bytes_read"], 0)
        self.assertTrue(result["child_reaped"])
        self.assertFalse(result["kill_requested"])
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))

    def test_hang_killed_and_reaped(self):
        for mode in ("hang", "closed_hang"):
            with self.subTest(mode=mode):
                result = supervisor.rehearse(mode, 200)
                self.assert_hold(result)
                self.assertEqual(result["reason"], "fixture_deadline")
                self.assertTrue(result["child_started"])
                self.assertTrue(result["kill_requested"])
                self.assertTrue(result["child_reaped"])
                self.assertLess(result["elapsed_ms"], 2000)

    def test_output_flood_bounded(self):
        result = supervisor.rehearse("flood")
        self.assert_hold(result)
        self.assertEqual(result["reason"], "stdout_overflow")
        self.assertEqual(result["stdout_bytes_read"], supervisor.MAX_OUTPUT+1)
        self.assertTrue(result["child_reaped"])
        self.assertTrue(result["kill_requested"])

    def test_exact_cap_not_overflow(self):
        result = supervisor.rehearse("exact_cap")
        self.assertEqual(result["reason"], "unexpected_output")
        self.assertEqual(result["stdout_bytes_read"], supervisor.MAX_OUTPUT)
        self.assertTrue(result["child_reaped"])

    def test_stderr_rejected_and_sanitized(self):
        result = supervisor.rehearse("stderr")
        self.assert_hold(result)
        self.assertEqual(result["reason"], "stderr_output")
        self.assertEqual(result["stderr_bytes_read"], 1)
        self.assertTrue(result["child_reaped"])
        self.assertNotIn("fixture-private", json.dumps(result))

    def test_nonzero_and_wrong_output(self):
        for mode, reason in (("nonzero", "child_nonzero"), ("wrong", "unexpected_output")):
            result = supervisor.rehearse(mode)
            self.assert_hold(result)
            self.assertEqual(result["reason"], reason)
            self.assertTrue(result["child_reaped"])
            self.assertNotIn("fixture-private", json.dumps(result))

    def test_scope_and_pin_fail_before_spawn(self):
        with patch.object(subprocess, "Popen", side_effect=AssertionError):
            for mode, ms in (("network", 100), ("ok", 0), ("ok", 2001), ("ok", True), ([], 100)):
                result = supervisor.rehearse(mode, ms)
                self.assertEqual(result["reason"], "invalid_scope")
                self.assertFalse(result["child_started"])
            with patch.object(supervisor, "FIXTURE", "bad"):
                result = supervisor.rehearse("ok")
                self.assertEqual(result["reason"], "fixture_digest_mismatch")
                self.assertFalse(result["child_started"])

    def test_spawn_failure_sanitized(self):
        with patch.object(subprocess, "Popen", side_effect=OSError("PRIVATE_FIXTURE")):
            result = supervisor.rehearse("ok")
        self.assert_hold(result)
        self.assertEqual(result["reason"], "fixture_process_error")
        self.assertFalse(result["child_started"])
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))

    def test_cleanup_failure_cannot_pass(self):
        class FakeProcess:
            stdout = stderr = None
            def poll(self):
                return None
            def kill(self):
                raise OSError("private")
        # Fail before pipe registration (fake streams), then fail cleanup.
        with patch.object(subprocess, "Popen", return_value=FakeProcess()), \
             patch.object(supervisor.selectors, "DefaultSelector", side_effect=OSError):
            result = supervisor.rehearse("ok")
        self.assert_hold(result)
        self.assertEqual(result["reason"], "cleanup_unverified")
        self.assertFalse(result["child_reaped"])
        self.assertTrue(result["kill_requested"])

if __name__ == "__main__":
    unittest.main()
