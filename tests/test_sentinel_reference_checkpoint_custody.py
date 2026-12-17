import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

from scripts import sentinel_reference_checkpoint_custody as custody
from scripts import sentinel_reference_lock_ledger as ledger
from scripts import sentinel_reference_lock_store as store
from test_sentinel_reference_lock_store import lock_args
from test_sentinel_reference_lock_ledger import EMPTY, PAYLOAD


def interrupted(custody_path, data_path, intent, claim, boundary):
    def exit_now(*args):
        os._exit(73)
    def commit_then_exit(conn):
        conn.commit()
        os._exit(73)
    target = {"before_data_commit": (store, "_commit", exit_now),
              "after_data_commit": (custody, "_finish", exit_now),
              "before_custody_commit": (custody, "_commit_confirmation", exit_now),
              "after_custody_commit": (custody, "_commit_confirmation", commit_then_exit)}[boundary]
    with patch.object(*target):
        custody.apply_synthetic_result(Path(custody_path), Path(data_path), intent=intent,
            claim=claim, result_id="result1", payload=PAYLOAD, confirm_synthetic=True)


def race_prepare(custody_path, data_path, prior, claim, identity, barrier, queue):
    try:
        barrier.wait(timeout=10)
        intent = custody.prepare_synthetic_result(Path(custody_path), Path(data_path),
            expected_checkpoint=prior, intent_id=identity, claim=claim, result_id=identity,
            payload=identity.encode(), confirm_synthetic=True)
        queue.put(("prepared", intent))
    except ValueError:
        queue.put(("rejected", identity))
    except Exception as exc:
        queue.put(("error", repr(exc)))


class CheckpointCustodyTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / "data.sqlite"
        self.anchor = Path(self.temp.name) / "custody.sqlite"
        store.initialize_synthetic_store(self.data, confirm_synthetic=True)
        self.assertEqual(custody.initialize_synthetic_custody(self.anchor, self.data,
                            confirm_synthetic=True), custody.CustodyState(EMPTY, None))

    def state(self):
        return custody.read_synthetic_custody(self.anchor, confirm_synthetic=True)

    def lock(self):
        intent = custody.prepare_synthetic_lock(self.anchor, self.data, expected_checkpoint=EMPTY,
                                  intent_id="lock-intent", confirm_synthetic=True, **lock_args())
        self.assertEqual(self.state(), custody.CustodyState(EMPTY, intent))
        self.assertEqual(store.read_synthetic_history(self.data, trusted_checkpoint=EMPTY,
                                                    confirm_synthetic=True), ())
        return custody.apply_synthetic_lock(self.anchor, self.data, intent=intent,
                                            confirm_synthetic=True, **lock_args())

    def prepare(self, head, claim, identity="result-intent", **changes):
        args = dict(expected_checkpoint=head, intent_id=identity, claim=claim,
                    result_id="result1", payload=PAYLOAD, confirm_synthetic=True)
        return custody.prepare_synthetic_result(self.anchor, self.data, **(args | changes))

    def apply(self, intent, claim, **changes):
        args = dict(intent=intent, claim=claim, result_id="result1", payload=PAYLOAD,
                    confirm_synthetic=True)
        return custody.apply_synthetic_result(self.anchor, self.data, **(args | changes))

    def recover(self, intent):
        return custody.reconcile_synthetic_pending(self.anchor, self.data, intent=intent,
                                                    confirm_synthetic=True)

    def verify(self, head, claim):
        return store.verify_stored_synthetic_result(self.data, trusted_checkpoint=head,
            claim=claim, result_id="result1", payload=PAYLOAD, confirm_synthetic=True)

    def _join(self, process, expected=0):
        process.join(15)
        if process.is_alive():
            process.terminate()
            process.join(5)
            self.fail("fixture process timed out")
        self.assertEqual(process.exitcode, expected)

    def crash(self, intent, claim, boundary):
        worker = multiprocessing.get_context("spawn").Process(target=interrupted,
            args=(str(self.anchor), str(self.data), intent, claim, boundary))
        worker.start()
        self._join(worker, 73)

    def test_roundtrip_prepared_pin_and_receipt(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        end = self.apply(intent, claim)
        self.assertEqual(end, intent.successor)
        self.assertEqual(self.state(), custody.CustodyState(end, None))
        self.assertTrue(self.verify(end, claim)["binding_verified"])
        self.assertFalse(self.verify(end, claim)["model_evaluation_authorized"])

    def test_lost_lock_receipt_reconstructed_after_reconciliation(self):
        intent = custody.prepare_synthetic_lock(self.anchor, self.data, expected_checkpoint=EMPTY,
                     intent_id="lock-intent", confirm_synthetic=True, **lock_args())
        with self.assertRaises(ValueError):
            custody.read_confirmed_synthetic_history(self.anchor, self.data, confirm_synthetic=True)
        with patch.object(custody, "_finish", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                custody.apply_synthetic_lock(self.anchor, self.data, intent=intent,
                                             confirm_synthetic=True, **lock_args())
        self.assertEqual(self.recover(intent), "confirmed_prepared_successor")
        claim = custody.read_confirmed_synthetic_lock_claim(self.anchor, self.data,
                            lock_id="lock1", confirm_synthetic=True)
        self.assertEqual(claim.lock_receipt_sha256, intent.successor.head_sha256)
        self.assertTrue(self.verify(self.apply(self.prepare(intent.successor, claim), claim),
                                    claim)["binding_verified"])

    def test_prior_pending_not_promoted_and_exact_retry(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.assertEqual(self.recover(intent), "pending_not_committed")
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        self.assertEqual(self.apply(intent, claim), intent.successor)

    def test_changed_operation_or_intent_rejected_without_write(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        for kwargs in ({"payload": b"substituted"}, {"result_id": "other"},
                       {"intent": replace(intent, intent_id="other")},
                       {"intent": replace(intent, kind="lock")}):
            args = dict(intent=intent, claim=claim, result_id="result1", payload=PAYLOAD,
                        confirm_synthetic=True)
            with self.assertRaises(ValueError):
                custody.apply_synthetic_result(self.anchor, self.data, **(args | kwargs))
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        self.assertEqual(len(store.read_synthetic_history(self.data, trusted_checkpoint=head,
                                                          confirm_synthetic=True)), 1)

    def test_replay_stale_and_conflicting_pending(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        with self.assertRaises(ValueError):
            self.prepare(head, claim, identity="another")
        end = self.apply(intent, claim)
        for prior, identity in ((head, "new"), (end, "lock-intent"), (end, "result-intent")):
            with self.assertRaises(ValueError):
                self.prepare(prior, claim, identity=identity)
        with self.assertRaises(ValueError):
            self.recover(intent)
        with self.assertRaises(ValueError):
            self.apply(intent, claim)

    def test_crash_before_data_commit_preserves_pending(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.crash(intent, claim, "before_data_commit")
        self.assertEqual(self.recover(intent), "pending_not_committed")
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        self.assertTrue(self.verify(self.apply(intent, claim), claim)["binding_verified"])

    def test_crash_after_data_commit_recovers_only_predicted_successor(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.crash(intent, claim, "after_data_commit")
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        self.assertEqual(self.recover(intent), "confirmed_prepared_successor")
        self.assertEqual(self.state(), custody.CustodyState(intent.successor, None))
        self.assertTrue(self.verify(intent.successor, claim)["binding_verified"])

    def test_crash_during_custody_confirmation_rolls_back_custody(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.crash(intent, claim, "before_custody_commit")
        self.assertEqual(self.state(), custody.CustodyState(head, intent))
        self.assertEqual(self.recover(intent), "confirmed_prepared_successor")

    def test_crash_after_confirmation_is_already_completed(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.crash(intent, claim, "after_custody_commit")
        self.assertEqual(self.state(), custody.CustodyState(intent.successor, None))
        self.assertTrue(self.verify(intent.successor, claim)["binding_verified"])
        with self.assertRaises(ValueError):
            self.recover(intent)

    def test_valid_but_unprepared_data_branch_is_not_adopted(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        alternate = store.append_stored_synthetic_result(self.data, trusted_checkpoint=head,
                    claim=claim, result_id="alternate", payload=b"alternate", confirm_synthetic=True)
        self.assertNotEqual(alternate, intent.successor)
        with self.assertRaises(store.StaleCheckpoint):
            self.recover(intent)
        self.assertEqual(self.state(), custody.CustodyState(head, intent))

    def test_corruption_at_predicted_head_is_not_promoted(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        self.crash(intent, claim, "after_data_commit")
        with sqlite3.connect(self.data) as conn:
            conn.execute("UPDATE entries SET entry=? WHERE sequence=2", (b'{}',))
        with self.assertRaises(ValueError):
            self.recover(intent)
        self.assertEqual(self.state(), custody.CustodyState(head, intent))

    def test_two_independent_preparers_only_one_pending(self):
        head, claim = self.lock()
        ctx = multiprocessing.get_context("spawn")
        barrier, queue = ctx.Barrier(2), ctx.Queue()
        workers = [ctx.Process(target=race_prepare, args=(str(self.anchor), str(self.data),
                       head, claim, identity, barrier, queue)) for identity in ("race-a", "race-b")]
        try:
            for worker in workers:
                worker.start()
            for worker in workers:
                self._join(worker)
            answers = [queue.get(timeout=5) for _ in workers]
            self.assertEqual(sorted(a[0] for a in answers), ["prepared", "rejected"])
            winner = next(i for status, i in answers if status == "prepared")
            self.assertEqual(self.state().pending, winner)
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join(5)
            queue.close()
            queue.join_thread()

    def test_create_only_alias_and_no_implicit_creation(self):
        with self.assertRaises(FileExistsError):
            custody.initialize_synthetic_custody(self.anchor, self.data, confirm_synthetic=True)
        with self.assertRaises(ValueError):
            custody.initialize_synthetic_custody(self.data, self.data, confirm_synthetic=True)
        if hasattr(os, "link"):
            alias = self.data.with_name("alias.sqlite")
            os.link(self.data, alias)
            with self.assertRaises(ValueError):
                custody.initialize_synthetic_custody(alias, self.data, confirm_synthetic=True)
        missing = self.data.with_name("missing.sqlite")
        with self.assertRaises(sqlite3.Error):
            custody.read_synthetic_custody(missing, confirm_synthetic=True)
        self.assertFalse(missing.exists())

    def test_corrupt_custody_chain_and_fake_confirmation_rejected(self):
        head, claim = self.lock()
        intent = self.prepare(head, claim)
        with sqlite3.connect(self.anchor) as conn:
            conn.execute("UPDATE state SET count=?,head=?", (intent.successor.count, intent.successor.head_sha256))
        with self.assertRaises(ValueError):
            self.state()


if __name__ == "__main__":
    unittest.main()
