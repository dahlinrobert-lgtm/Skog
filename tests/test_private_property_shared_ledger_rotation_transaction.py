"""Ordinary signed rotation and controlled SQLite rollback on synthetic data.

Test-only fixtures; no process interruption or production configuration changes.
"""
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event, get_ident
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_admin_cas import apply
from scripts.private_property_ed25519_ledger import accept
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_issuer_lifecycle import fingerprint
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from tests.test_private_property_reference_catalog import query
from tests import test_private_property_digest_revoke_ordering as base


class RotationTransactionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.DigestRevokeOrderingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        old, self.expected = self.fixture.make_reader()
        self.path = self.fixture.path
        self.store = old.reader._store
        self.pin = old.pin
        self.new = Ed25519PrivateKey.generate()
        self.new_public = self.new.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.intent = self.fixture.signed(0, self.fixture.old, self.new, "rotate", 2)
        self.before = self.fixture.state()

    def rotate(self):
        return apply(self.path, self.intent, trusted_admin=self.fixture.admin_public,
                     ledger_id=self.fixture.id, replacement=self.new_public)

    def reader(self, key, public, generation):
        r = SharedLedgerReader(self.path, self.store, issue(self.pin, generation, private_key=key),
                               trusted_key=public, expected_generation=generation)
        self.addCleanup(r.close)
        return r

    def old_reader(self):
        return self.reader(self.fixture.old, self.fixture.issuer_public, 2)

    def assert_committed(self):
        expected = ([(self.fixture.id, 1, fingerprint(self.fixture.admin_public))],
                    [(fingerprint(self.new_public),)],
                    [(fingerprint(self.fixture.issuer_public),)],
                    [(2,)], self.before[4])
        self.assertEqual(self.fixture.state(), expected)
        with self.assertRaises(ValueError):
            self.rotate()
        self.assertEqual(self.fixture.state(), expected)
        fresh = self.reader(self.new, self.new_public, 3)
        self.assertEqual(fresh.search(query(), authorized=True), blocked())
        stale = issue(self.pin, 2, private_key=self.new)
        with self.assertRaises(ValueError):
            accept(self.path, stale, trusted_key=self.new_public, expected_generation=2)
        self.assertEqual(self.fixture.state(), expected)
        envelope = issue(self.pin, 3, private_key=self.new)
        accept(self.path, envelope, trusted_key=self.new_public, expected_generation=3)
        self.assertEqual(self.reader(self.new, self.new_public, 3).search(query(), authorized=True),
                         self.expected)
        self.assertEqual(self.old_reader().search(query(), authorized=True), blocked())

    def test_normal_rotation_waits_for_both_shared_reads(self):
        readers = [self.old_reader(), self.old_reader()]
        entered, release = [Event(), Event()], [Event(), Event()]
        committing = Event()
        original = sqlite3.connect
        writer_thread = None

        def read(i):
            search = readers[i].reader.search
            def pause(*args, **kwargs):
                entered[i].set()
                if not release[i].wait(4):
                    raise AssertionError("synthetic read release timeout")
                return search(*args, **kwargs)
            with patch.object(readers[i].reader, "search", side_effect=pause):
                return readers[i].search(query(), authorized=True)

        def connect(*args, **kwargs):
            db = original(*args, **kwargs)
            if get_ident() == writer_thread and args[0] == self.path.resolve().as_uri() + "?mode=rw":
                def observe(statement):
                    if statement == "COMMIT":
                        committing.set()
                db.set_trace_callback(observe)
            return db

        def write():
            nonlocal writer_thread
            writer_thread = get_ident()
            with patch("scripts.private_property_admin_cas.sqlite3.connect", side_effect=connect):
                return self.rotate()

        with ThreadPoolExecutor(max_workers=3) as pool:
            try:
                futures = [pool.submit(read, i) for i in range(2)]
                for event in entered:
                    self.assertTrue(event.wait(3))
                writer = pool.submit(write)
                self.assertTrue(committing.wait(3))
                self.assertFalse(writer.done())
                release[0].set()
                self.assertEqual(futures[0].result(timeout=3), self.expected)
                self.assertFalse(futures[1].done())
                self.assertFalse(writer.done())
                release[1].set()
                self.assertEqual(futures[1].result(timeout=3), self.expected)
                self.assertEqual(writer.result(timeout=6), 1)
            finally:
                for event in release:
                    event.set()
        for reader in readers:
            self.assertEqual(reader.search(query(), authorized=True), blocked())
        self.assert_committed()

    def test_controlled_transaction_failure_preserves_previous_state(self):
        reader = self.old_reader()
        # The temporary test database rejects one transition normally. No
        # service or process is stopped and no production schema is changed.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TRIGGER reject_fixture_epoch BEFORE UPDATE ON admin_state "
                       "BEGIN SELECT RAISE(ABORT, 'fixture rejects epoch update'); END")
        try:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "fixture rejects epoch update"):
                self.rotate()
            self.assertEqual(self.fixture.state(), self.before)
            self.assertEqual(reader.search(query(), authorized=True), self.expected)
        finally:
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("DROP TRIGGER reject_fixture_epoch")
        self.assertEqual(self.rotate(), 1)
        self.assertEqual(reader.search(query(), authorized=True), blocked())
        self.assert_committed()


if __name__ == "__main__":
    unittest.main()
