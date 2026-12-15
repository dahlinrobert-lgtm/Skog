"""Synthetic shared read transaction tests; no production adoption."""
import sqlite3
import multiprocessing
import tempfile
from scripts.private_property_versioned_index import SyntheticIndexStore
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_ed25519_pin import issue
from tests.test_private_property_reference_catalog import query
from tests import test_private_property_digest_revoke_ordering as base


class SharedLedgerTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.DigestRevokeOrderingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        old, self.expected = self.fixture.make_reader()
        self.path = self.fixture.path
        self.store = old.reader._store
        self.pin = old.pin
        self.intent = self.fixture.signed(0, self.fixture.old, None, "revoke", 2)

    def reader(self):
        r = SharedLedgerReader(self.path, self.store,
            issue(self.pin, 2, private_key=self.fixture.old),
            trusted_key=self.fixture.issuer_public, expected_generation=2)
        self.addCleanup(r.close)
        return r

    def test_two_readers_overlap_and_signed_revoke_waits(self):
        readers = [self.reader(), self.reader()]
        entered = [Event(), Event()]
        release = Event()
        attempted = Event()
        original = sqlite3.connect
        class AdminConnection(sqlite3.Connection):
            def __exit__(self, *args):
                attempted.set()
                return super().__exit__(*args)
        def connect(*args, **kwargs):
            kwargs["factory"] = AdminConnection
            return original(*args, **kwargs)
        def read(i):
            search = readers[i].reader.search
            def pause(*args, **kwargs):
                entered[i].set()
                if not release.wait(5):
                    raise AssertionError("release timeout")
                return search(*args, **kwargs)
            with patch.object(readers[i].reader, "search", side_effect=pause):
                return readers[i].search(query(), authorized=True)
        def revoke():
            with patch("scripts.private_property_admin_cas.sqlite3.connect", side_effect=connect):
                return self.fixture.apply(self.intent)
        with ThreadPoolExecutor(max_workers=3) as pool:
            try:
                futures = [pool.submit(read, i) for i in range(2)]
                for event in entered:
                    self.assertTrue(event.wait(3))
                writer = pool.submit(revoke)
                self.assertTrue(attempted.wait(3))
                self.assertFalse(writer.done())
            finally:
                release.set()
            for future in futures:
                self.assertEqual(future.result(timeout=10), self.expected)
            self.assertEqual(writer.result(timeout=10), 1)
        for reader in readers:
            self.assertEqual(reader.search(query(), authorized=True), blocked())

    def test_wal_rejected(self):
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        reader = self.reader()
        with patch.object(reader.reader, "search", side_effect=AssertionError("must not serve")):
            self.assertEqual(reader.search(query(), authorized=True), blocked())

    def test_revoke_first(self):
        reader = self.reader()
        self.assertEqual(self.fixture.apply(self.intent), 1)
        with patch.object(reader.reader, "search", side_effect=AssertionError("must not serve")):
            self.assertEqual(reader.search(query(), authorized=True), blocked())

    def test_hash_failure(self):
        reader = self.reader()
        before = self.fixture.state()
        with patch("scripts.private_property_reusable_snapshot_probe.digest", side_effect=OSError("fixture")):
            self.assertEqual(reader.search(query(), authorized=True), blocked())
        self.assertEqual(self.fixture.state(), before)
        self.assertEqual(self.fixture.apply(self.intent), 1)
        self.assertEqual(reader.search(query(), authorized=True), blocked())


def paused_process(path, root, envelope, key, entered, release, custody):
    # Keep any crash-created private temporary files within the parent fixture.
    tempfile.tempdir = str(custody)
    reader = SharedLedgerReader(path, SyntheticIndexStore(root), envelope,
                                trusted_key=key, expected_generation=2)
    def pause(*args, **kwargs):
        entered.set()
        if not release.wait(20):
            raise AssertionError("parent did not release")
        return blocked()
    try:
        with patch.object(reader.reader, "search", side_effect=pause):
            reader.search(query(), authorized=True)
    finally:
        reader.close()


class SharedLedgerProcessTests(SharedLedgerTests):
    def test_killed_reader_releases_shared_lock_for_signed_revoke(self):
        ctx = multiprocessing.get_context("spawn")
        entered, release = ctx.Event(), ctx.Event()
        with tempfile.TemporaryDirectory() as custody:
            process = ctx.Process(target=paused_process, args=(
                self.path, self.store.root, issue(self.pin, 2, private_key=self.fixture.old),
                self.fixture.issuer_public, entered, release, custody))
            process.start()
            try:
                self.assertTrue(entered.wait(10))
                # An independent connection cannot acquire exclusive access.
                with closing(sqlite3.connect(self.path, timeout=0)) as db:
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        db.execute("BEGIN EXCLUSIVE")
                process.kill()
                process.join(10)
                self.assertFalse(process.is_alive())
                self.assertNotEqual(process.exitcode, 0)
                self.assertEqual(self.fixture.apply(self.intent), 1)
                self.assertEqual(self.reader().search(query(), authorized=True), blocked())
            finally:
                release.set()
                if process.is_alive():
                    process.kill()
                process.join(10)

    def test_pending_writer_excludes_new_readers(self):
        # SQLite's failed COMMIT with timeout=0 leaves the write transaction
        # active and the pending lock held. No sleep-based scheduling.
        reader = self.reader()
        entered, release = Event(), Event()
        def pause(*args, **kwargs):
            entered.set()
            if not release.wait(10):
                raise AssertionError("release timeout")
            return self.expected
        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                with patch.object(reader.reader, "search", side_effect=pause):
                    future = pool.submit(reader.search, query(), authorized=True)
                    self.assertTrue(entered.wait(5))
                    with closing(sqlite3.connect(self.path, timeout=0)) as writer:
                        writer.execute("BEGIN IMMEDIATE")
                        writer.execute("UPDATE state SET generation=generation")
                        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                            writer.commit()
                        with closing(sqlite3.connect(self.path, timeout=0)) as newcomer:
                            with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                                newcomer.execute("SELECT * FROM state").fetchall()
                        release.set()
                        self.assertEqual(future.result(timeout=10), self.expected)
                        writer.rollback()
                self.assertEqual(self.fixture.apply(self.intent), 1)
                self.assertEqual(self.reader().search(query(), authorized=True), blocked())
            finally:
                release.set()
