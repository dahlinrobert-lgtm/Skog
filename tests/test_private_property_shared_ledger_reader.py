"""Synthetic shared read transaction tests; no production adoption."""
import sqlite3
import json
import subprocess
import sys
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


class SharedLedgerProcessTests(SharedLedgerTests):
    def test_killed_reader_releases_shared_lock_for_signed_revoke(self):
        # A standalone child avoids multiprocessing semaphore locks surviving
        # SIGKILL and ensures stdout readiness is bounded by the parent.
        child = r"""
import json,sys
from pathlib import Path
from unittest.mock import patch
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import query

reader = SharedLedgerReader(Path(sys.argv[1]),
    SyntheticIndexStore(Path(sys.argv[2])), json.loads(sys.argv[3]),
    trusted_key=bytes.fromhex(sys.argv[4]), expected_generation=2)
def paused(*args, **kwargs):
    print("HOLDING_SHARED_LOCK", flush=True)
    sys.stdin.buffer.read(1)
    return blocked()
try:
    with patch.object(reader.reader, "search", side_effect=paused):
        reader.search(query(), authorized=True)
finally:
    reader.close()
"""
        envelope = issue(self.pin, 2, private_key=self.fixture.old)
        proc = subprocess.Popen(
            [sys.executable, "-u", "-c", child, str(self.path),
             str(self.store.root), json.dumps(envelope),
             self.fixture.issuer_public.hex()],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True)
        try:
            # Even if the child never emits READY, kill it before joining the
            # parent-side readline thread (avoids indefinite executor shutdown).
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    ready = pool.submit(proc.stdout.readline)
                    self.assertEqual(ready.result(timeout=10).strip(),
                                     "HOLDING_SHARED_LOCK")
                    with closing(sqlite3.connect(self.path, timeout=0)) as db:
                        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                            db.execute("BEGIN EXCLUSIVE")
                    proc.kill()
                    self.assertIsNotNone(proc.wait(timeout=10))
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(self.fixture.apply(self.intent), 1)
                    self.assertEqual(self.reader().search(query(), authorized=True),
                                     blocked())
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait(timeout=10)
        finally:
            proc.stdin.close()
            proc.stdout.close()
            proc.stderr.close()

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
