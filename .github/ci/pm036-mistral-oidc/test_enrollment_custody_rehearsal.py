"""Offline synthetic concurrency, restart and hard process-exit tests."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from enrollment_custody_rehearsal import FIXTURE, initialize, inspect, consume

REAL_CONNECT = sqlite3.connect


def crash_child(path, phase):
    # Kill the child at the exact local commit boundary, not a provider boundary.
    import os
    class ExitConnection(sqlite3.Connection):
        def commit(self):
            if phase == "before":
                os._exit(71)
            super().commit()
            os._exit(72)
    with patch("sqlite3.connect", side_effect=lambda *a, **k:
               REAL_CONNECT(*a, **k, factory=ExitConnection)):
        consume(path, dict(FIXTURE), now=1050)
    raise AssertionError("crash injection not reached")


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.sqlite"
        self.check(initialize(self.path), "fixture_initialized", "unused")

    def check(self, receipt, reason, state, committed=False):
        self.assertEqual((receipt.reason, receipt.state,
                          receipt.synthetic_commit_observed),
                         (reason, state, committed))
        self.assertEqual(receipt.disposition, "HOLD")
        for key in ("enrollment_allowed", "token_request_allowed", "api_allowed",
                    "spend_allowed", "provider_verified", "production_custody_verified"):
            self.assertIs(getattr(receipt, key), False)
        self.assertEqual(len(asdict(receipt)), 10)

    def use(self, packet=None, now=1050, stop=False):
        return consume(self.path, dict(FIXTURE) if packet is None else packet,
                       now=now, stop=stop)

    def test_once_and_reopen(self):
        self.check(self.use(), "synthetic_commit_observed", "spent", True)
        self.check(inspect(self.path), "spent_outcome_unknown", "spent")
        self.check(self.use(), "spent_outcome_unknown", "spent")

    def test_concurrent_eight_connections(self):
        barrier = threading.Barrier(8)
        def worker(_):
            barrier.wait(timeout=5)
            return self.use()
        with ThreadPoolExecutor(max_workers=8) as pool:
            receipts = list(pool.map(worker, range(8)))
        self.assertEqual(sum(r.synthetic_commit_observed for r in receipts), 1)
        for r in receipts:
            if r.synthetic_commit_observed:
                self.check(r, "synthetic_commit_observed", "spent", True)
            else:
                self.check(r, "spent_outcome_unknown", "spent")

    def test_reinitialize_does_not_reset(self):
        self.use()
        self.check(initialize(self.path), "custody_unknown", "unknown")
        self.check(inspect(self.path), "spent_outcome_unknown", "spent")

    def test_missing_never_recreated(self):
        self.path.unlink()
        self.check(self.use(), "custody_unknown", "unknown")
        self.check(inspect(self.path), "custody_unknown", "unknown")
        self.assertFalse(self.path.exists())

    def test_malformed_store(self):
        self.path.write_bytes(b"not a sqlite fixture")
        self.check(self.use(), "custody_unknown", "unknown")
        self.check(inspect(self.path), "custody_unknown", "unknown")

    def test_empty_store(self):
        self.path.write_bytes(b"")
        self.check(self.use(), "custody_unknown", "unknown")
        self.check(initialize(self.path), "custody_unknown", "unknown")

    def test_missing_row(self):
        with sqlite3.connect(self.path) as conn:
            conn.execute("DELETE FROM custody")
        self.check(self.use(), "custody_unknown", "unknown")

    def test_alternate_identity(self):
        self.check(self.use(dict(FIXTURE, attempt_id="mock-alternate")),
                   "fixture_rejected", "unknown")
        self.check(inspect(self.path), "unused_fixture_observed", "unused")

    def test_altered_approval_even_if_valid(self):
        self.check(self.use(dict(FIXTURE, approval_end=1119)),
                   "fixture_rejected", "unknown")

    def test_expiry_and_stop(self):
        self.check(self.use(now=1080), "fixture_rejected", "unknown")
        self.check(self.use(stop=True), "stop", "unknown")
        self.check(inspect(self.path), "unused_fixture_observed", "unused")

    def test_locked_store(self):
        lock = sqlite3.connect(self.path, isolation_level=None)
        try:
            lock.execute("BEGIN IMMEDIATE")
            self.check(self.use(), "custody_unknown", "unknown")
        finally:
            lock.close()
        self.check(inspect(self.path), "unused_fixture_observed", "unused")

    def test_commit_error_before(self):
        class FailConnection(sqlite3.Connection):
            def commit(self):
                raise sqlite3.OperationalError("synthetic before")
        with patch("sqlite3.connect", side_effect=lambda *a, **k:
                   REAL_CONNECT(*a, **k, factory=FailConnection)):
            self.check(self.use(), "custody_unknown", "unknown")
        self.check(inspect(self.path), "unused_fixture_observed", "unused")

    def test_commit_error_after(self):
        class FailConnection(sqlite3.Connection):
            def commit(self):
                super().commit()
                raise sqlite3.OperationalError("synthetic after")
        with patch("sqlite3.connect", side_effect=lambda *a, **k:
                   REAL_CONNECT(*a, **k, factory=FailConnection)):
            self.check(self.use(), "custody_unknown", "unknown")
        self.check(self.use(), "spent_outcome_unknown", "spent")

    def crash(self, phase, code):
        run = subprocess.run([sys.executable, __file__, "--crash",
                              str(self.path), phase],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, code, run.stderr)
        self.assertEqual(run.stdout, b"")

    def test_hard_exit_before_commit(self):
        self.crash("before", 71)
        self.check(inspect(self.path), "unused_fixture_observed", "unused")
        # No simulated handoff exists before commit; no real retry authorization.

    def test_hard_exit_after_commit(self):
        self.crash("after", 72)
        self.check(inspect(self.path), "spent_outcome_unknown", "spent")
        self.check(self.use(), "spent_outcome_unknown", "spent")

    def test_copied_precommit_db_exposes_rollback_gap(self):
        copy = self.path.with_name("copy.sqlite")
        copy.write_bytes(self.path.read_bytes())
        self.check(self.use(), "synthetic_commit_observed", "spent", True)
        # Separate store copies are NOT covered by SQLite's local CAS.
        self.check(consume(copy, dict(FIXTURE), now=1050),
                   "synthetic_commit_observed", "spent", True)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--crash":
        crash_child(sys.argv[2], sys.argv[3])
    else:
        unittest.main()
