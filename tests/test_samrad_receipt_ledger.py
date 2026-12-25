import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from scripts.samrad_archive_receipt import SOURCE, canonical, sha
from scripts.samrad_receipt_ledger import (
    initialize, stage_intent, finish, recovery_status, append,
)


class LedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "receipts.sqlite"
        self.seed, self.scope = "a"*40, "b"*64
        self.anchor = initialize(self.path, self.seed, self.scope)
        self.pins = {"seed": self.seed, "scope_hash": self.scope,
                     "parent": self.seed, "commit": "c"*40, "readback_head": "c"*40,
                     "source_commit": "d"*40, "checked_at": "2000-01-02T00:00:00Z",
                     "path": "data/samrad_snapshots/samrad_20000102T000000Z.json.gz",
                     "manifest_sha256": "e"*64, "snapshot_sha256": "f"*64,
                     "previous_receipt_sha256": None}
        self.receipt = canonical({**self.pins, "schema_version": 1,
                                  "status": "qualified_offline_only", "source_id": SOURCE,
                                  "blob": "1"*40, "bytes": 31, "source_total_reconciled": False})

    def stage(self, pins=None, anchor=None):
        return stage_intent(self.path, self.seed, self.scope, anchor or self.anchor,
                            self.pins if pins is None else pins)

    def status(self, anchor, head=None):
        return recovery_status(self.path, self.seed, self.scope, anchor, head or self.seed)

    def complete(self, anchor, pins=None):
        return finish(self.path, self.seed, self.scope, anchor,
                      self.pins if pins is None else pins, self.root, self.root / "reader")

    def test_explicit_bootstrap_no_overwrite(self):
        with self.assertRaises(FileExistsError):
            initialize(self.path, self.seed, self.scope)
        self.assertEqual(self.status(self.anchor)["status"], "settled_local_only")

    def test_missing_database_no_implicit_creation(self):
        self.path.unlink()
        with self.assertRaises(sqlite3.OperationalError):
            self.status(self.anchor)
        self.assertFalse(self.path.exists())

    def test_pending_recovery_classifies_before_and_after_external_append(self):
        tail = self.stage()
        self.assertEqual(self.status(tail)["status"], "pending_not_published_hold")
        self.assertEqual(self.status(tail, self.pins["commit"])["status"], "pending_readback_required_hold")
        self.assertEqual(self.status(tail, "9"*40)["status"], "hold_head_diverged")
        self.assertFalse(self.status(tail, self.pins["commit"])["publication_authorized"])

    def test_stale_anchor_and_duplicate_intent(self):
        tail = self.stage()
        with self.assertRaisesRegex(ValueError, "external anchor mismatch"):
            self.stage()
        with self.assertRaisesRegex(ValueError, "unresolved prior intent"):
            self.stage(anchor=tail)

    def test_wrong_seed_or_scope_and_parent(self):
        for key, value in [("seed", "9"*40), ("scope_hash", "9"*64), ("parent", "9"*40)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.stage({**self.pins, key: value})
        self.assertEqual(self.status(self.anchor)["status"], "settled_local_only")

    def test_no_receipt_without_intent(self):
        with self.assertRaisesRegex(ValueError, "pending intent mismatch"):
            self.complete(self.anchor)

    def test_changed_pins_do_not_call_qualifier(self):
        tail = self.stage()
        with patch("scripts.samrad_receipt_ledger.qualify_receipt") as qualifier:
            with self.assertRaises(ValueError):
                self.complete(tail, {**self.pins, "source_commit": "9"*40})
            qualifier.assert_not_called()

    def test_validation_failure_keeps_pending(self):
        tail = self.stage()
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", side_effect=ValueError("bad readback")):
            with self.assertRaisesRegex(ValueError, "bad readback"):
                self.complete(tail)
        self.assertEqual(self.status(tail, self.pins["commit"])["status"], "pending_readback_required_hold")

    def test_incomplete_receipt_rejected(self):
        tail = self.stage()
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", return_value=b"{}"):
            with self.assertRaises(ValueError):
                self.complete(tail)
        self.assertEqual(self.status(tail)["status"], "pending_not_published_hold")

    def test_atomic_finish_and_anchor_gap_holds(self):
        tail = self.stage()
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", return_value=self.receipt):
            result = self.complete(tail)
        with self.assertRaisesRegex(ValueError, "external anchor mismatch"):
            self.status(tail, self.pins["commit"])
        self.assertEqual(self.status(result["tail"], self.pins["commit"])["status"], "settled_local_only")
        self.assertEqual(result["receipt"], self.receipt)
        with self.assertRaises(ValueError):
            self.complete(result["tail"])

    def test_failure_after_insert_rolls_back(self):
        tail = self.stage()
        def fail(db, state, kind, payload):
            append(db, state, kind, payload)
            raise RuntimeError("simulated failure before commit")
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", return_value=self.receipt), \
                patch("scripts.samrad_receipt_ledger.append", side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.complete(tail)
        self.assertEqual(self.status(tail, self.pins["commit"])["status"], "pending_readback_required_hold")

    def test_rollback_copy_detected(self):
        backup = self.root / "old.sqlite"
        shutil.copyfile(self.path, backup)
        tail = self.stage()
        shutil.copyfile(backup, self.path)
        with self.assertRaisesRegex(ValueError, "external anchor mismatch"):
            self.status(tail)

    def test_tamper_detected(self):
        tail = self.stage()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE events SET payload=?", (canonical({"forged": True}),))
        with self.assertRaisesRegex(ValueError, "ledger chain mismatch"):
            self.status(tail)

    def test_previous_receipt_chain_and_replay(self):
        tail = self.stage()
        with patch("scripts.samrad_receipt_ledger.qualify_receipt", return_value=self.receipt):
            result = self.complete(tail)
        with self.assertRaises(ValueError):
            self.stage(anchor=result["tail"])
        next_pins = {**self.pins, "parent": self.pins["commit"], "commit": "2"*40,
                     "readback_head": "2"*40, "path": "data/samrad_snapshots/samrad_20000103T000000Z.json.gz",
                     "checked_at": "2000-01-03T00:00:00Z", "previous_receipt_sha256": sha(self.receipt)}
        next_tail = self.stage(next_pins, result["tail"])
        self.assertEqual(self.status(next_tail, next_pins["commit"])["status"], "pending_readback_required_hold")


if __name__ == "__main__":
    unittest.main()
