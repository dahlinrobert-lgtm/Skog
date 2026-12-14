import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from scripts.private_property_authenticated_pin import issue
from scripts.private_property_generation_ledger import provision, accept


class GenerationLedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "trusted.sqlite3"
        provision(self.path)
        self.key = b"A"*32
        self.pin = ("a"*64, "b"*64, "c"*64, "d"*64, "v1")

    def accept(self, generation, pin=None):
        pin = self.pin if pin is None else pin
        return accept(self.path, issue(pin, generation, fixture_key=self.key),
                      trusted_key=self.key, expected_generation=generation)

    def test_restart_replay_and_idempotence(self):
        self.assertEqual(self.accept(2), self.pin)
        self.assertEqual(self.accept(3), self.pin)
        self.assertEqual(self.accept(3), self.pin)
        with self.assertRaises(ValueError):
            self.accept(2)

    def test_same_generation_conflict(self):
        self.accept(2)
        with self.assertRaises(ValueError):
            self.accept(2, (*self.pin[:4], "v2"))
        self.assertEqual(self.accept(2), self.pin)

    def test_failed_commit_preserves_previous(self):
        self.accept(2)
        with patch("scripts.private_property_generation_ledger._commit",
                   side_effect=OSError("interrupted before commit")):
            with self.assertRaises(OSError):
                self.accept(3)
        self.assertEqual(self.accept(2), self.pin)
        self.accept(3)
        with self.assertRaises(ValueError):
            self.accept(2)

    def test_concurrent_generations(self):
        def attempt(generation):
            try:
                self.accept(generation)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(attempt, (2, 4, 3, 5)))
        self.assertTrue(results[-1])
        for generation in (2, 3, 4):
            with self.assertRaises(ValueError):
                self.accept(generation)
        self.assertEqual(self.accept(5), self.pin)

    def test_missing_and_no_reprovision(self):
        self.accept(2)
        with self.assertRaises(FileExistsError):
            provision(self.path)
        self.path.unlink()
        with self.assertRaises(sqlite3.Error):
            self.accept(3)
        self.assertFalse(self.path.exists())

    def test_invalid_mac_does_not_advance(self):
        self.accept(2)
        e = issue(self.pin, 3, fixture_key=b"B"*32)
        with self.assertRaises(ValueError):
            accept(self.path, e, trusted_key=self.key, expected_generation=3)
        self.assertEqual(self.accept(2), self.pin)

    def test_missing_row_fails_closed(self):
        from contextlib import closing
        with closing(sqlite3.connect(self.path)) as db:
            with db:
                db.execute("DELETE FROM state")
        with self.assertRaises(ValueError):
            self.accept(3)
