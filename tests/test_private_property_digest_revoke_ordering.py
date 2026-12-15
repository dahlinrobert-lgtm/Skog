"""Deterministic synthetic read/revoke ordering while the real full-byte hash is paused.

Only instruments test calls; neither GenerationReader nor administrative CAS changes.
"""
import sqlite3
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import tempfile
from threading import Event
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_admin_intent import body, issue
from scripts.private_property_admin_cas import apply
from scripts.private_property_issuer_lifecycle import fingerprint
from scripts.private_property_ed25519_reader import GenerationReader
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_streaming_probe import digest as original_digest, freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue as sign_pin
from tests.test_private_property_reference_catalog import query
from tests.test_private_property_versioned_index import VersionedIndexTests


class DigestRevokeOrderingTests(unittest.TestCase):
    """Use actual signed CAS and verified snapshots, not mock authorization."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger.sqlite3"
        self.admin = Ed25519PrivateKey.generate()
        self.old = Ed25519PrivateKey.generate()
        self.id = "a" * 64
        self.admin_public = self.admin.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.issuer_public = self.old.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        provision(self.path, trusted_key=self.issuer_public,
                  admin_key=self.admin_public, ledger_id=self.id)

    def signed(self, epoch, issuer, replacement, action, generation=0):
        current = fingerprint(self.issuer_public) if issuer is not None else None
        new = (fingerprint(replacement.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw))
               if replacement is not None else None)
        return issue(body(self.id, epoch, generation, current, new, action),
                     private_key=self.admin)

    def apply(self, intent):
        return apply(self.path, intent, trusted_admin=self.admin_public,
                     ledger_id=self.id)

    def state(self):
        with sqlite3.connect(self.path) as db:
            return tuple(db.execute(sql).fetchall() for sql in (
                "SELECT * FROM admin_state", "SELECT * FROM issuer",
                "SELECT * FROM revoked ORDER BY fingerprint", "SELECT * FROM rotation_floor",
                "SELECT * FROM state"))

    def make_reader(self):
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        create_projection(fixture.store)
        pin = freeze(fixture.store)
        envelope = sign_pin(pin, 2, private_key=self.old)
        accept(self.path, envelope, trusted_key=self.issuer_public, expected_generation=2)
        reader = GenerationReader(self.path, fixture.store, envelope,
                                  trusted_key=self.issuer_public, expected_generation=2)
        self.addCleanup(reader.close)
        expected = search(fixture.store, query(), pin=pin, authorized=True)
        self.assertNotEqual(expected, blocked())
        return reader, expected

    def test_digest_read_first_revoke_cannot_commit_until_reader_finishes(self):
        reader, expected = self.make_reader()
        entered, release, begin_attempt = Event(), Event(), Event()
        digest_calls = []
        first = {"pause": True}
        def paused_digest(path):
            digest_calls.append(path.name)
            if first["pause"]:
                first["pause"] = False
                entered.set()
                if not release.wait(5):
                    raise AssertionError("digest release timeout")
            return original_digest(path)
        # Instrument the actual BEGIN IMMEDIATE attempt by the administrator.
        original_connect = sqlite3.connect
        class TrackAdmin(sqlite3.Connection):
            def execute(self, sql, *args):
                if sql == "BEGIN IMMEDIATE":
                    begin_attempt.set()
                return super().execute(sql, *args)
        def admin_connect(*args, **kwargs):
            kwargs["factory"] = TrackAdmin
            return original_connect(*args, **kwargs)
        intent = self.signed(0, self.old, None, "revoke", 2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            try:
                def read():
                    with patch("scripts.private_property_reusable_snapshot_probe.digest",
                               side_effect=paused_digest):
                        return reader.search(query(), authorized=True)
                reading = pool.submit(read)
                self.assertTrue(entered.wait(5))
                # Prove the ledger is locked throughout hashing.
                with closing(original_connect(self.path, timeout=0)) as db:
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        db.execute("BEGIN IMMEDIATE")
                def revoke():
                    with patch("scripts.private_property_admin_cas.sqlite3.connect",
                               side_effect=admin_connect):
                        return self.apply(intent)
                revoking = pool.submit(revoke)
                self.assertTrue(begin_attempt.wait(5))
                self.assertFalse(revoking.done())
            finally:
                release.set()
            self.assertEqual(reading.result(timeout=10), expected)
            self.assertGreaterEqual(len(digest_calls), 1)
            self.assertEqual(revoking.result(timeout=10), 1)
        for _ in range(5):
            self.assertEqual(reader.search(query(), authorized=True), blocked())

    def test_digest_revoke_first_prevents_hashing_and_denies_reader(self):
        reader, _ = self.make_reader()
        intent = self.signed(0, self.old, None, "revoke", 2)
        self.assertEqual(self.apply(intent), 1)
        with patch("scripts.private_property_reusable_snapshot_probe.digest",
                   side_effect=AssertionError("digest must not run after revoke")) as seen:
            for _ in range(5):
                self.assertEqual(reader.search(query(), authorized=True), blocked())
            self.assertEqual(seen.call_count, 0)
        with self.assertRaises(ValueError):
            self.apply(intent)

    def test_digest_failure_rolls_back_no_admin_state_and_closes_reader(self):
        reader, _ = self.make_reader()
        prior = self.state()
        calls = []
        def broken(path):
            calls.append(path.name)
            raise OSError("synthetic hash source failure")
        with patch("scripts.private_property_reusable_snapshot_probe.digest",
                   side_effect=broken):
            self.assertEqual(reader.search(query(), authorized=True), blocked())
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.state(), prior)
        self.assertEqual(reader.search(query(), authorized=True), blocked())
        intent = self.signed(0, self.old, None, "revoke", 2)
        self.assertEqual(self.apply(intent), 1)
        self.assertEqual(reader.search(query(), authorized=True), blocked())

    def test_failed_hash_read_first_does_not_obscure_signed_revoke(self):
        reader, _ = self.make_reader()
        entered, release = Event(), Event()
        calls = []
        def failing_digest(path):
            calls.append(path.name)
            entered.set()
            if not release.wait(5):
                raise AssertionError("digest release timeout")
            raise OSError("injected digest failure")
        prior = self.state()
        intent = self.signed(0, self.old, None, "revoke", 2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            try:
                def read():
                    with patch("scripts.private_property_reusable_snapshot_probe.digest",
                               side_effect=failing_digest):
                        return reader.search(query(), authorized=True)
                reading = pool.submit(read)
                self.assertTrue(entered.wait(5))
                with closing(sqlite3.connect(self.path, timeout=0)) as db:
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        db.execute("BEGIN IMMEDIATE")
                revoking = pool.submit(self.apply, intent)
                self.assertFalse(revoking.done())
            finally:
                release.set()
            self.assertEqual(reading.result(timeout=10), blocked())
            self.assertEqual(revoking.result(timeout=10), 1)
        self.assertEqual(len(calls), 1)
        self.assertNotEqual(self.state(), prior)
        for _ in range(5):
            self.assertEqual(reader.search(query(), authorized=True), blocked())


if __name__ == "__main__":
    unittest.main()
