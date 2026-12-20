import multiprocessing as mp
import unittest
from unittest.mock import Mock, patch
from scripts import sentinel_reference_laser_ftps_supervisor_rehearsal as s


class SupervisorTests(unittest.TestCase):
    def assert_blocked(self, result, reason):
        self.assertEqual(result["reason"], reason)
        self.assertIsNone(result["synthetic_census"])
        self.assertIsNone(result["synthetic_listing_sha256"])
        self.assertIsNone(result["synthetic_command_attempts"])
        self.assertFalse(result["synthetic_receipt_accepted"])
        self.assertFalse(result["actual_command_execution_authorized"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual(result["network_requests"], 0)

    def check_worker(self, scenario, reason, timeout=10):
        result = s.rehearse_supervised(scenario, timeout)
        self.assertTrue(result["worker_started"])
        self.assertTrue(result["worker_exit_confirmed"])
        self.assertTrue(result["worker_handle_released"])
        self.assert_blocked(result, reason)
        return result

    def test_complete(self):
        before = {p.pid for p in mp.active_children()}
        result = s.rehearse_supervised()
        self.assertEqual(result["reason"], "synthetic_supervised_rehearsal_complete")
        self.assertTrue(result["synthetic_receipt_accepted"])
        self.assertTrue(result["worker_started"])
        self.assertTrue(result["worker_exit_confirmed"])
        self.assertTrue(result["worker_handle_released"])
        self.assertFalse(result["worker_timed_out"])
        self.assertEqual(result["synthetic_command_attempts"], 9)
        self.assertEqual(result["synthetic_census"], s._expected()["synthetic_census"])
        self.assertEqual(result["synthetic_listing_sha256"], s._expected()["synthetic_listing_sha256"])
        self.assertFalse(result["live_execution_authorized"])
        self.assertEqual({p.pid for p in mp.active_children()}, before)

    def test_failed_transfer(self):
        self.check_worker("transfer_failed", "synthetic_receipt_rejected")

    def test_crash(self):
        self.check_worker("crash", "synthetic_worker_exit_failed")

    def test_crash_after_receipt(self):
        self.check_worker("crash_after_receipt", "synthetic_worker_exit_failed")

    def test_missing_receipt(self):
        self.check_worker("no_receipt", "synthetic_receipt_size_rejected")

    def test_oversize(self):
        self.check_worker("oversize", "synthetic_receipt_size_rejected")

    def test_malformed(self):
        self.check_worker("malformed", "synthetic_receipt_rejected")

    def test_tampered_flags(self):
        self.check_worker("tampered", "synthetic_receipt_rejected")

    def test_hang_in_send(self):
        before = {p.pid for p in mp.active_children()}
        result = self.check_worker("hang_in_send", "synthetic_worker_timeout", 3)
        self.assertTrue(result["worker_timed_out"])
        self.assertTrue(result["synthetic_hang_fixture_entered"])
        self.assertEqual({p.pid for p in mp.active_children()}, before)

    def test_hang_after_receipt(self):
        result = self.check_worker("hang_after_receipt", "synthetic_worker_timeout", 3)
        self.assertTrue(result["worker_timed_out"])
        self.assertTrue(result["synthetic_hang_fixture_entered"])

    def test_no_unknown_scenario(self):
        with patch.object(s.mp, "get_context") as context:
            result = s.rehearse_supervised("https://example.invalid")
            self.assert_blocked(result, "synthetic_scenario_rejected")
            context.assert_not_called()

    def test_bad_timeout(self):
        with patch.object(s.mp, "get_context") as context:
            for value in (True, 0, 0.09, 11, float("nan"), float("inf"), "10", 10**500):
                with self.subTest(value=value):
                    self.assert_blocked(s.rehearse_supervised(timeout_seconds=value),
                                        "synthetic_timeout_rejected")
            context.assert_not_called()

    def test_publish_bound(self):
        buffer = bytearray(s.MAX_RECEIPT_BYTES)
        length = Mock()
        length.value = 0
        with self.assertRaises(ValueError):
            s._publish(buffer, length, b"x"*(s.MAX_RECEIPT_BYTES+1))
        self.assertEqual(length.value, 0)

    def test_escalation(self):
        process = Mock()
        process.exitcode = None
        def kill():
            process.exitcode = -9
        process.kill.side_effect = kill
        self.assertTrue(s._stop(process))
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
        self.assertEqual(process.join.call_count, 2)

    def test_unconfirmed_cleanup(self):
        process = Mock()
        process.exitcode = None
        self.assertFalse(s._stop(process))
        process.terminate.assert_called_once()
        process.kill.assert_called_once()

    def test_already_exited(self):
        process = Mock()
        process.exitcode = 0
        self.assertTrue(s._stop(process))
        process.terminate.assert_not_called()
        process.kill.assert_not_called()

    def test_spawn_setup_failure(self):
        with patch.object(s.mp, "get_context", side_effect=OSError("private")):
            result = s.rehearse_supervised()
        self.assert_blocked(result, "synthetic_supervisor_failed")
        self.assertFalse(result["worker_started"])
        self.assertNotIn("private", str(result))

    def test_release_failure_suppresses_valid_receipt(self):
        class FakeProcess:
            pid = 123
            exitcode = 0
            def __init__(self, target, args, daemon):
                target(*args)
            def start(self):
                pass
            def join(self, timeout):
                pass
            def close(self):
                raise OSError("private")
        ctx = Mock()
        ctx.RawArray.side_effect = lambda typecode, size: bytearray(size)
        ctx.RawValue.side_effect = lambda typecode, value: Mock(value=value)
        ctx.Process = FakeProcess
        with patch.object(s.mp, "get_context", return_value=ctx):
            result = s.rehearse_supervised()
        self.assert_blocked(result, "synthetic_cleanup_unverified")
        self.assertTrue(result["worker_exit_confirmed"])
        self.assertFalse(result["worker_handle_released"])
