from dataclasses import replace
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_lock_ledger as ledger
from scripts import sentinel_reference_lock_store as store
from scripts.sentinel_reference_selection_manifest import freeze_synthetic_selection
from test_sentinel_reference_selection_manifest import fixtures, quotas, sha
from test_sentinel_reference_lock_ledger import EMPTY, PAYLOAD, MODEL, PROTOCOL


def lock_args(seed=7, lock_id="lock1", run_id="run1"):
    candidates, plan = fixtures(), quotas(3)
    manifest = freeze_synthetic_selection(candidates, plan, frame_version="fixture-v1",
                                          seed=seed, confirm_synthetic=True)
    return dict(lock_id=lock_id, run_id=run_id, manifest=manifest,
                expected_manifest_sha256=sha(manifest), candidates=candidates, quotas=plan,
                frame_version="fixture-v1", seed=seed, model_sha256=MODEL, protocol_sha256=PROTOCOL)


def race_writer(path, checkpoint, claim, result_id, barrier, queue):
    try:
        barrier.wait(timeout=10)
        head = store.append_stored_synthetic_result(Path(path), trusted_checkpoint=checkpoint,
                    claim=claim, result_id=result_id, payload=result_id.encode(),
                    confirm_synthetic=True)
        queue.put(("committed", result_id, head))
    except store.StaleCheckpoint:
        queue.put(("stale", result_id, None))
    except Exception as exc:
        queue.put(("error", result_id, repr(exc)))


def crash_writer(path, checkpoint, claim, after_commit):
    def terminate(conn):
        if after_commit:
            conn.commit()
        os._exit(73)
    with patch.object(store, "_commit", terminate):
        store.append_stored_synthetic_result(Path(path), trusted_checkpoint=checkpoint,
            claim=claim, result_id="crash-result", payload=PAYLOAD, confirm_synthetic=True)


class LockStoreTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.sqlite"
        self.assertEqual(store.initialize_synthetic_store(self.path, confirm_synthetic=True), EMPTY)

    def lock(self, checkpoint=EMPTY, **kwargs):
        return store.append_stored_synthetic_lock(self.path, trusted_checkpoint=checkpoint,
                         confirm_synthetic=True, **lock_args(**kwargs))

    def result(self, checkpoint, claim, result_id="result1", payload=PAYLOAD):
        return store.append_stored_synthetic_result(self.path, trusted_checkpoint=checkpoint,
                       claim=claim, result_id=result_id, payload=payload, confirm_synthetic=True)

    def read(self, checkpoint):
        return store.read_synthetic_history(self.path, trusted_checkpoint=checkpoint,
                                            confirm_synthetic=True)

    def verify(self, checkpoint, claim, result_id="result1", payload=PAYLOAD):
        return store.verify_stored_synthetic_result(self.path, trusted_checkpoint=checkpoint,
                          claim=claim, result_id=result_id, payload=payload, confirm_synthetic=True)

    def test_create_only_and_missing_open_does_not_create(self):
        with self.assertRaises(FileExistsError):
            store.initialize_synthetic_store(self.path, confirm_synthetic=True)
        missing = self.path.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.Error):
            store.read_synthetic_history(missing, trusted_checkpoint=EMPTY, confirm_synthetic=True)
        self.assertFalse(missing.exists())
        with self.assertRaises(ValueError):
            store.initialize_synthetic_store(missing, confirm_synthetic=1)
        self.assertFalse(missing.exists())

    def test_reopen_and_match_pure_ledger_exactly(self):
        expected_history, expected_head, expected_claim = ledger.append_synthetic_lock(
            (), trusted_checkpoint=EMPTY, confirm_synthetic=True, **lock_args())
        head, claim = self.lock()
        self.assertEqual((head, claim), (expected_head, expected_claim))
        self.assertEqual(self.read(head), expected_history)
        expected_history, expected_head = ledger.append_synthetic_result(expected_history,
            trusted_checkpoint=head, claim=claim, result_id="result1", payload=PAYLOAD,
            confirm_synthetic=True)
        head = self.result(head, claim)
        self.assertEqual(head, expected_head)
        self.assertEqual(self.read(head), expected_history)
        result = self.verify(head, claim)
        self.assertTrue(result["binding_verified"])
        self.assertFalse(result["durable_custody_verified"])
        self.assertFalse(result["model_evaluation_authorized"])

    def test_stale_checkpoint_and_replay_leave_head_intact(self):
        head, claim = self.lock()
        end = self.result(head, claim)
        with self.assertRaises(store.StaleCheckpoint):
            self.result(head, claim, result_id="other")
        with self.assertRaises(ValueError):
            self.result(end, claim, result_id="other")
        with self.assertRaises(store.StaleCheckpoint):
            self.read(EMPTY)
        self.assertEqual(len(self.read(end)), 2)

    def test_invalid_claim_rolls_back(self):
        head, claim = self.lock()
        with self.assertRaises(ValueError):
            self.result(head, replace(claim, model_sha256="0"*64))
        self.assertEqual(len(self.read(head)), 1)
        self.assertTrue(self.verify(self.result(head, claim), claim)["binding_verified"])

    def test_exception_after_insert_and_head_update_rolls_back(self):
        head, claim = self.lock()
        with patch.object(store, "_commit", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                self.result(head, claim)
        self.assertEqual(len(self.read(head)), 1)
        self.assertEqual(len(self.read(self.result(head, claim))), 2)

    def test_busy_writer_fails_without_partial_append(self):
        head, claim = self.lock()
        conn = sqlite3.connect(self.path, isolation_level=None)
        try:
            conn.execute("BEGIN IMMEDIATE")
            with patch.object(store, "BUSY_SECONDS", 0.05):
                with self.assertRaises(sqlite3.OperationalError):
                    self.result(head, claim)
            self.assertEqual(len(self.read(head)), 1)
        finally:
            conn.close()
        self.assertTrue(self.verify(self.result(head, claim), claim)["binding_verified"])

    def test_old_receipt_remains_valid_at_new_head(self):
        head, claim = self.lock()
        head = self.result(head, claim)
        head, second = self.lock(head, seed=8, lock_id="lock2", run_id="run2")
        head = self.result(head, second, result_id="result2")
        self.assertTrue(self.verify(head, claim)["binding_verified"])
        self.assertTrue(self.verify(head, second, result_id="result2")["binding_verified"])

    def test_direct_entry_tamper_fails_against_external_pin(self):
        head, claim = self.lock()
        head = self.result(head, claim)
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE entries SET entry=? WHERE sequence=2", (b'{}',))
        with self.assertRaises(ValueError):
            self.read(head)

    def test_direct_checkpoint_and_truncation_detected(self):
        head, _ = self.lock()
        with sqlite3.connect(self.path) as conn:
            conn.execute("DELETE FROM entries")
        with self.assertRaises(ValueError):
            self.read(head)
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE state SET count=0, head=?", (ledger.GENESIS,))
        with self.assertRaises(store.StaleCheckpoint):
            self.read(head)

    def test_oversized_entry_rejected_before_decode(self):
        head, _ = self.lock()
        with sqlite3.connect(self.path) as conn:
            conn.execute("UPDATE entries SET entry=zeroblob(?)", (store.MAX_ENTRY_BYTES+1,))
        with patch.object(store, "_decode", side_effect=AssertionError("must not decode")):
            with self.assertRaises(ValueError):
                self.read(head)

    def _join(self, process, expected=0):
        process.join(15)
        if process.is_alive():
            process.terminate()
            process.join(5)
            self.fail("synthetic process timed out")
        self.assertEqual(process.exitcode, expected)

    def test_independent_process_writers_compare_and_swap(self):
        head, claim = self.lock()
        ctx = multiprocessing.get_context("spawn")
        barrier, queue = ctx.Barrier(2), ctx.Queue()
        workers = [ctx.Process(target=race_writer, args=(str(self.path), head, claim, rid, barrier, queue))
                   for rid in ("race-a", "race-b")]
        try:
            for p in workers:
                p.start()
            for p in workers:
                self._join(p)
            answers = [queue.get(timeout=5) for _ in workers]
            self.assertEqual(sorted(a[0] for a in answers), ["committed", "stale"])
            _, winner, end = next(a for a in answers if a[0] == "committed")
            self.assertEqual(len(self.read(end)), 2)
            self.assertTrue(self.verify(end, claim, winner, winner.encode())["binding_verified"])
        finally:
            for p in workers:
                if p.is_alive():
                    p.terminate()
                    p.join(5)
            queue.close()
            queue.join_thread()

    def test_process_exit_before_commit_recovers_prior_head(self):
        head, claim = self.lock()
        worker = multiprocessing.get_context("spawn").Process(
            target=crash_writer, args=(str(self.path), head, claim, False))
        worker.start()
        self._join(worker, 73)
        # Reopen through a writer first to recover any hot rollback journal;
        # never promote a recovered checkpoint solely from the database.
        end = self.result(head, claim)
        self.assertTrue(self.verify(end, claim)["binding_verified"])

    def test_process_exit_after_commit_reconciles_predicted_head(self):
        head, claim = self.lock()
        expected, predicted = ledger.append_synthetic_result(self.read(head),
            trusted_checkpoint=head, claim=claim, result_id="crash-result", payload=PAYLOAD,
            confirm_synthetic=True)
        worker = multiprocessing.get_context("spawn").Process(
            target=crash_writer, args=(str(self.path), head, claim, True))
        worker.start()
        self._join(worker, 73)
        with self.assertRaises(store.StaleCheckpoint):
            self.read(head)
        self.assertEqual(self.read(predicted), expected)
        self.assertTrue(self.verify(predicted, claim, "crash-result")["binding_verified"])
        with self.assertRaises(ValueError):
            self.result(predicted, claim)


if __name__ == "__main__":
    unittest.main()
