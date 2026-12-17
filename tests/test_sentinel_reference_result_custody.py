from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_result_custody as custody
from scripts.sentinel_reference_scoped_result import build_synthetic_scoped_result
from test_sentinel_reference_scoped_result import prepared
from test_sentinel_reference_post_review import context, sha
from test_sentinel_reference_evaluation_intent import reviewed, INTENT


def reserve(path, c):
    args = {k: v for k, v in c.items() if k not in
            ("claim", "expected_claim_sha256", "results")}
    custody.initialize_synthetic_result_custody(path, **args)


def alternative(c):
    a, b = c["results"]
    results = (replace(a, dummy_payload=b"x"*32), b)
    claim = build_synthetic_scoped_result(c["scope"], expected_scope_sha256=c["expected_scope_sha256"],
                                         results=results, confirm_synthetic=True)
    return c | {"results": results, "claim": claim, "expected_claim_sha256": sha(claim)}


class ResultCustody(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "custody.sqlite"
        self.c = prepared()

    def init(self):
        reserve(self.path, self.c)

    def consume(self, c=None):
        return custody.consume_synthetic_result(self.path, **(self.c if c is None else c))

    def recover(self, c=None):
        return custody.recover_synthetic_result_receipt(self.path, **(self.c if c is None else c))

    def test_exact_reservation_and_receipt(self):
        self.init()
        self.assertIsNone(self.recover())
        raw = self.consume()
        obj = json.loads(raw)
        self.assertEqual(obj["claim_sha256"], self.c["expected_claim_sha256"])
        self.assertEqual(obj["scope_sha256"], self.c["expected_scope_sha256"])
        self.assertEqual(obj["intent_sha256"], self.c["expected_intent_sha256"])
        self.assertTrue(obj["fixture_result_committed"])
        for flag in ("actual_model_execution_verified", "model_evaluation_authorized", "real_reference_verified"):
            self.assertIs(obj[flag], False)
        self.assertEqual(self.recover(), raw)
        self.assertEqual(self.recover(), raw)
        self.assertNotIn(b"reviewed_groups", raw)
        self.assertNotIn(b"dummy_payload", raw)

    def test_create_only_no_implicit_creation(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.consume()
        self.assertFalse(self.path.exists())
        self.init()
        with self.assertRaises(FileExistsError):
            self.init()
        self.consume()
        with self.assertRaises(FileExistsError):
            self.init()

    def test_duplicate_and_changed_claim(self):
        self.init()
        receipt = self.consume()
        for c in (self.c, alternative(self.c)):
            with self.assertRaises(ValueError):
                self.consume(c)
        with self.assertRaises(ValueError):
            self.recover(alternative(self.c))
        self.assertEqual(self.recover(), receipt)

    def test_stale_reservation_and_changed_scope(self):
        self.init()
        for c in (prepared(key=b"x"*32),
                  prepared(reviewed(context()) | {"intent": replace(INTENT,run_id="run-b")})):
            with self.assertRaises(ValueError):
                self.consume(c)
            with self.assertRaises(ValueError):
                self.recover(c)
        self.assertIsNone(self.recover())

    def test_repin_or_wrong_payload_fails_without_consumption(self):
        self.init()
        for c in (self.c | {"expected_claim_sha256": "0"*64},
                  self.c | {"results": self.c["results"][:-1]},
                  self.c | {"expected_report_sha256": "0"*64},
                  self.c | {"confirm_synthetic": False}):
            with self.assertRaises(ValueError):
                self.consume(c)
        self.assertIsNone(self.recover())

    def test_invalid_reservation_not_created(self):
        with self.assertRaises(ValueError):
            reserve(self.path, self.c | {"expected_scope_sha256": "0"*64})
        self.assertFalse(self.path.exists())

    def test_two_competing_threads_exactly_one_commit(self):
        self.init()
        barrier = threading.Barrier(2)
        def worker(c):
            barrier.wait(timeout=5)
            try:
                return self.consume(c)
            except ValueError:
                return None
        alt = alternative(self.c)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker,c) for c in (self.c,alt)]
            results = [f.result(timeout=10) for f in futures]
        self.assertEqual(sum(r is not None for r in results),1)
        winner, loser = (self.c,alt) if results[0] is not None else (alt,self.c)
        self.assertEqual(self.recover(winner), next(r for r in results if r is not None))
        with self.assertRaises(ValueError):
            self.recover(loser)

    def test_corrupt_receipt_fails_closed(self):
        self.init()
        self.consume()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE custody SET receipt=?", (b"{}",))
        for operation in (self.consume,self.recover):
            with self.assertRaises(ValueError):
                operation()

    def test_exception_before_commit_rolls_back(self):
        self.init()
        with patch.object(custody,"_commit",side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                self.consume()
        self.assertIsNone(self.recover())
        self.assertEqual(self.consume(), self.recover())

    def crash(self, after_commit):
        # Actual process exit (not a Python exception) at commit seam.
        program = """
import os, sys
from pathlib import Path
sys.path.insert(0, '.')
sys.path.insert(0, 'tests')
from scripts import sentinel_reference_result_custody as c
from test_sentinel_reference_scoped_result import prepared
def crash(conn):
    if sys.argv[2] == 'after':
        conn.commit()
    os._exit(73)
c._commit = crash
c.consume_synthetic_result(Path(sys.argv[1]), **prepared())
"""
        run = subprocess.run([sys.executable,"-I","-S","-B","-c",program,str(self.path),
                              "after" if after_commit else "before"],
                             cwd=Path(__file__).resolve().parents[1],timeout=15,
                             capture_output=True)
        self.assertEqual(run.returncode,73,run.stderr)

    def test_process_exit_before_commit(self):
        self.init()
        self.crash(False)
        # A writer may have to recover SQLite's hot rollback journal. The
        # first normal writer must not infer a previously consumed claim.
        self.assertEqual(self.consume(), self.recover())

    def test_process_exit_after_commit_read_only_recovery(self):
        self.init()
        self.crash(True)
        raw = self.recover()
        self.assertIsNotNone(raw)
        with self.assertRaises(ValueError):
            self.consume()
        self.assertEqual(self.recover(),raw)


if __name__ == "__main__":
    unittest.main()
