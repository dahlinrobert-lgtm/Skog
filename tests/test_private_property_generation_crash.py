import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from scripts.private_property_generation_ledger import provision, accept
from scripts.private_property_authenticated_pin import issue
from scripts.private_property_generation_reader import GenerationReader
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query


class CrashBoundaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger.sqlite3"
        provision(self.path)
        self.key = b"A"*32
        self.fixture = VersionedIndexTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.publish()
        self.store = self.fixture.store
        create_projection(self.store)
        self.pin = freeze(self.store)
        self.accept(self.pin, 2)

    def accept(self, pin, generation):
        return accept(self.path, issue(pin, generation, fixture_key=self.key),
                      trusted_key=self.key, expected_generation=generation)

    def reader(self, pin, generation):
        reader = GenerationReader(self.path, self.store,
                                  issue(pin, generation, fixture_key=self.key),
                                  trusted_key=self.key, expected_generation=generation)
        self.addCleanup(reader.close)
        return reader

    def crash(self, after):
        # os._exit bypasses exception handling, rollback and connection cleanup.
        code = """
import os, sys
from scripts import private_property_generation_ledger as ledger
from scripts.private_property_authenticated_pin import issue
def crash(db):
    if sys.argv[2] == 'after':
        db.commit()
    os._exit(73)
ledger._commit = crash
key = b'A'*32
pin = ('a'*64, 'b'*64, 'c'*64, 'd'*64, 'v2')
ledger.accept(sys.argv[1], issue(pin, 3, fixture_key=key),
              trusted_key=key, expected_generation=3)
"""
        result = subprocess.run([sys.executable, "-c", code, str(self.path),
                                 "after" if after else "before"],
                                capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 73, result.stderr.decode(errors="replace"))

    def test_process_exit_before_commit(self):
        self.crash(False)
        self.assertEqual(self.accept(self.pin, 2), self.pin)
        self.assertNotEqual(self.reader(self.pin, 2).search(query(), authorized=True)["status"], "blocked")

    def test_process_exit_after_commit(self):
        self.crash(True)
        with self.assertRaises(ValueError):
            self.accept(self.pin, 2)
        self.assertEqual(self.reader(self.pin, 2).search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(self.accept(("a"*64, "b"*64, "c"*64, "d"*64, "v2"), 3)[4], "v2")

    def test_pointer_first_transition(self):
        old = self.reader(self.pin, 2)
        expected = search(self.store, query(), pin=self.pin, authorized=True)
        self.assertNotEqual(expected["status"], "blocked")
        self.assertEqual(old.search(query(), authorized=True), expected)
        self.fixture.publish("v2")
        create_projection(self.store)
        pin = freeze(self.store)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(self.reader(pin, 3).search(query(), authorized=True)["status"], "blocked")
        self.accept(pin, 3)
        self.assertEqual(self.reader(pin, 3).search(query(), authorized=True), expected)

    def test_ledger_first_blocks_old_active_pointer(self):
        old = self.reader(self.pin, 2)
        self.assertNotEqual(old.search(query(), authorized=True)["status"], "blocked")
        self.accept(("a"*64, "b"*64, "c"*64, "d"*64, "v2"), 3)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        self.assertEqual(self.reader(self.pin, 2).search(query(), authorized=True)["status"], "blocked")

    def test_missing_ledger_and_denial(self):
        reader = self.reader(self.pin, 2)
        self.path.unlink()
        self.assertEqual(reader.search(query(), authorized=False)["status"], "blocked")
        self.assertEqual(reader.search(query(), authorized=True)["status"], "blocked")
        self.assertFalse(self.path.exists())
