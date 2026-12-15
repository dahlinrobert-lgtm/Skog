"""Regression cases for benchmark classification; no runtime safety downgrade."""
import unittest
import queue
import sqlite3
import tempfile
import time
from pathlib import Path
from threading import Event
from unittest.mock import patch
from scripts.private_property_managed_steady_load import classify_lookup, await_gate, worker, observed_sqlite_connect, observed_digest, digest_snapshot
from scripts.private_property_reusable_snapshot_probe import blocked


class ManagedSteadyClassificationTests(unittest.TestCase):
    def setUp(self):
        self.expected = {"status": "candidate", "candidates": [{"reference": "SYNTHETIC"}],
                         "unresolved_matching_features": [], "ambiguous_reasons": []}

    def test_exact_parity_is_success(self):
        self.assertEqual(classify_lookup(dict(self.expected), self.expected), "success")

    def test_fail_closed_is_reported_as_denied_not_a_success(self):
        self.assertEqual(classify_lookup(blocked(), self.expected), "denied")

    def test_changed_result_with_same_status_remains_a_hard_failure(self):
        changed = dict(self.expected, candidates=[])
        with self.assertRaisesRegex(AssertionError, "lookup parity mismatch"):
            classify_lookup(changed, self.expected)

    def test_other_status_remains_a_hard_failure(self):
        with self.assertRaisesRegex(AssertionError, "lookup parity mismatch"):
            classify_lookup({"status": "ambiguous"}, self.expected)




class ManagedSteadyAbortOrderingTests(unittest.TestCase):
    def test_abort_takes_precedence_over_a_set_commit_flag(self):
        committed, abort = Event(), Event()
        committed.set()
        abort.set()
        self.assertFalse(await_gate(committed, abort, .01, "revoke"))

    def test_abort_interrupts_pending_commit(self):
        self.assertFalse(await_gate(Event(), self._set_event(), .01, "revoke"))

    @staticmethod
    def _set_event():
        event = Event()
        event.set()
        return event

    def test_event_timeout_is_not_reported_as_commit(self):
        with self.assertRaisesRegex(AssertionError, "revoke timeout"):
            await_gate(Event(), Event(), .001, "revoke")

    def test_aborted_warm_reader_never_runs_post_commit_checks(self):
        expected = {"status": "candidate", "candidates": [],
                    "unresolved_matching_features": [], "ambiguous_reasons": []}
        class FakeReader:
            calls = 0
            def __init__(self, *args, **kwargs):
                pass
            def search(self, *args, **kwargs):
                self.calls += 1
                return dict(expected)
            def close(self):
                pass
        start, stop, committed, abort = Event(), Event(), Event(), Event()
        abort.set()
        ready, reports = queue.Queue(), queue.Queue()
        instance = FakeReader()
        with patch("scripts.private_property_managed_steady_load.GenerationReader",
                   return_value=instance):
            worker(None, Path("."), None, None, [{}], [expected],
                   start, stop, committed, abort, ready, reports)
        self.assertIs(ready.get_nowait(), True)
        self.assertTrue(reports.empty())
        self.assertEqual(instance.calls, 1)
        self.assertFalse(committed.is_set())

    def test_fail_closed_warmup_is_not_labeled_parity_error_or_commit(self):
        expected = {"status": "candidate", "candidates": [],
                    "unresolved_matching_features": [], "ambiguous_reasons": []}
        class FakeReader:
            def __init__(self, *args, **kwargs):
                pass
            def search(self, *args, **kwargs):
                return blocked()
            def close(self):
                pass
        ready, reports = queue.Queue(), queue.Queue()
        committed, abort = Event(), Event()
        with patch("scripts.private_property_managed_steady_load.GenerationReader", FakeReader):
            with self.assertRaisesRegex(AssertionError, "warmup fail-closed denial"):
                worker(None, Path("."), None, None, [{}], [expected],
                       Event(), Event(), committed, abort, ready, reports)
        self.assertIn("warmup fail-closed denial", ready.get_nowait())
        self.assertIn("warmup fail-closed denial", reports.get_nowait()["worker_error"])
        self.assertFalse(committed.is_set())


class ObservedLedgerLockTests(unittest.TestCase):
    def test_successful_begin_records_wait_and_hold_until_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.sqlite3"
            waits, conflicts, holds = [], [], []
            connect = observed_sqlite_connect(sqlite3.connect, waits, conflicts, holds)
            db = connect(path, timeout=0.1)
            try:
                db.execute("BEGIN IMMEDIATE")
                db.execute("SELECT 1")
                time.sleep(0.002)
            finally:
                db.close()
            self.assertEqual(len(waits), 1)
            self.assertEqual(len(holds), 1)
            self.assertEqual(conflicts, [])
            self.assertGreaterEqual(holds[0], 1)
            self.assertGreaterEqual(waits[0], 0)

    def test_failed_begin_is_not_counted_as_held_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.sqlite3"
            waits, conflicts, holds = [], [], []
            connect = observed_sqlite_connect(sqlite3.connect, waits, conflicts, holds)
            holder = sqlite3.connect(path)
            waiter = None
            try:
                holder.execute("BEGIN IMMEDIATE")
                waiter = connect(path, timeout=0.01)
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    waiter.execute("BEGIN IMMEDIATE")
            finally:
                if waiter is not None:
                    waiter.close()
                holder.rollback()
                holder.close()
            self.assertEqual(len(waits), 1)
            self.assertEqual(conflicts, [1])
            self.assertEqual(holds, [])


class ObservedDigestCostTests(unittest.TestCase):
    def test_digest_wrapper_preserves_results_and_tracks_safe_categories(self):
        observations = {}
        called = []
        def original(path):
            called.append(str(path))
            return "full-byte-" + Path(path).name
        measured = observed_digest(original, observations)
        self.assertEqual(measured(Path("/synthetic/experimental-selective.sqlite3")),
                         "full-byte-experimental-selective.sqlite3")
        self.assertEqual(measured(Path("/private/verified.sqlite3")),
                         "full-byte-verified.sqlite3")
        self.assertEqual(measured(Path("/synthetic/active.json")), "full-byte-active.json")
        self.assertEqual(len(called), 3)
        snapshot = digest_snapshot(observations)
        self.assertEqual(set(snapshot), {"source_sqlite", "private_snapshot", "metadata"})
        self.assertTrue(all(v["attempts"] == 1 and v["errors"] == 0
                            and v["elapsed_ms"] >= 0 for v in snapshot.values()))
        self.assertNotIn("/private/", str(snapshot))
        observations.clear()
        self.assertEqual(len(snapshot), 3)

    def test_digest_errors_remain_fail_closed_and_are_counted(self):
        observations = {}
        def failure(path):
            raise OSError("hash source unavailable")
        measured = observed_digest(failure, observations)
        with self.assertRaisesRegex(OSError, "hash source unavailable"):
            measured(Path("experimental-selective.sqlite3"))
        self.assertEqual(observations["source_sqlite"]["attempts"], 1)
        self.assertEqual(observations["source_sqlite"]["errors"], 1)
        self.assertGreaterEqual(observations["source_sqlite"]["elapsed_ms"], 0)

if __name__ == "__main__":
    unittest.main()
