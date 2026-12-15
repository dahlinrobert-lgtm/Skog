"""Synthetic signed administrator crash/rotation vs shared SQLite reader.
Test-only: no production adoption, data access, or network calls.
"""
import json
import sqlite3
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Event
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from scripts.private_property_issuer_lifecycle import fingerprint
from scripts.private_property_ed25519_ledger import accept
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_ed25519_pin import issue as issue_pin
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from tests.test_private_property_reference_catalog import query
from tests import test_private_property_digest_revoke_ordering as base


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


class SharedLedgerSignedCrashTests(unittest.TestCase):
    def setUp(self):
        self.fixture = base.DigestRevokeOrderingTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        initial, self.expected = self.fixture.make_reader()
        self.store = initial.reader._store
        self.pin = initial.pin
        self.path = self.fixture.path

    def reader(self, key, generation=2):
        result = SharedLedgerReader(
            self.path, self.store, issue_pin(self.pin, generation, private_key=key),
            trusted_key=public(key), expected_generation=generation)
        self.addCleanup(result.close)
        return result

    def child_crash(self, intent, *, replacement, phase):
        """Inject crash in a real signed CAS transaction, before/after SQLite commit."""
        child = r"""
import json,os,sqlite3,sys
from scripts import private_property_admin_cas
class CrashConnection(sqlite3.Connection):
    def __exit__(self, kind, value, tb):
        if kind is None and sys.argv[6] == 'before':
            os._exit(73)
        result = super().__exit__(kind, value, tb)
        if kind is None and sys.argv[6] == 'after':
            os._exit(73)
        return result
original = sqlite3.connect
def connect(*args, **kwargs):
    kwargs['factory'] = CrashConnection
    return original(*args, **kwargs)
private_property_admin_cas.sqlite3.connect = connect
private_property_admin_cas.apply(
    sys.argv[1], json.loads(sys.argv[2]),
    trusted_admin=bytes.fromhex(sys.argv[3]), ledger_id=sys.argv[4],
    replacement=None if sys.argv[5] == '-' else bytes.fromhex(sys.argv[5]))
"""
        proc = subprocess.run(
            [sys.executable, "-c", child, str(self.path), json.dumps(intent),
             self.fixture.admin_public.hex(), self.fixture.id,
             "-" if replacement is None else public(replacement).hex(), phase],
            capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 73,
                         proc.stderr.decode(errors="replace")[-1200:])

    def apply_rotation(self, intent, replacement):
        from scripts.private_property_admin_cas import apply
        return apply(self.path, intent, trusted_admin=self.fixture.admin_public,
                     ledger_id=self.fixture.id, replacement=public(replacement))

    def test_signed_rotation_crash_before_commit_after_shared_read(self):
        self._crash_case("before")

    def test_signed_rotation_crash_after_commit_after_shared_read(self):
        self._crash_case("after")

    def _crash_case(self, phase):
        old = self.reader(self.fixture.old)
        replacement = Ed25519PrivateKey.generate()
        intent = self.fixture.signed(0, self.fixture.old, replacement, "rotate", 2)
        entered, release = Event(), Event()
        original = old.reader.search
        def paused(*args, **kwargs):
            entered.set()
            if not release.wait(10):
                raise AssertionError("bounded read release timed out")
            return original(*args, **kwargs)

        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                with patch.object(old.reader, "search", side_effect=paused):
                    reading = pool.submit(old.search, query(), authorized=True)
                    self.assertTrue(entered.wait(5))
                    # The shared lock must reject an exclusive writer until this read exits.
                    with closing(sqlite3.connect(self.path, timeout=0)) as db:
                        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                            db.execute("BEGIN EXCLUSIVE")
                    release.set()
                    self.assertEqual(reading.result(timeout=10), self.expected)
            finally:
                release.set()
        before = self.fixture.state()
        self.child_crash(intent, replacement=replacement, phase=phase)
        if phase == "before":
            self.assertEqual(self.fixture.state(), before)
            self.assertEqual(old.search(query(), authorized=True), self.expected)
            self.assertEqual(self.apply_rotation(intent, replacement), 1)
        committed = self.fixture.state()
        self.assertEqual(committed, (
            [(self.fixture.id, 1, fingerprint(self.fixture.admin_public))],
            [(fingerprint(public(replacement)),)],
            [(fingerprint(self.fixture.issuer_public),)],
            [(2,)],
            before[4],
        ))
        self.assertEqual(old.search(query(), authorized=True), blocked())
        # Replay must call the actual CAS (not the revoke-only fixture helper).
        with self.assertRaises(ValueError):
            self.apply_rotation(intent, replacement)
        self.assertEqual(self.fixture.state(), committed)
        # New issuer requires newer generation and explicit signed admission.
        self.assertEqual(self.reader(replacement, 2).search(query(), authorized=True), blocked())
        self.assertEqual(self.reader(replacement, 3).search(query(), authorized=True), blocked())
        with self.assertRaises(ValueError):
            accept(self.path, issue_pin(self.pin, 2, private_key=replacement),
                   trusted_key=public(replacement), expected_generation=2)
        self.assertEqual(self.fixture.state(), committed)
        self.assertEqual(accept(self.path, issue_pin(self.pin, 3, private_key=replacement),
                                trusted_key=public(replacement), expected_generation=3), self.pin)
        self.assertEqual(self.reader(replacement, 3).search(query(), authorized=True), self.expected)
        self.assertEqual(self.reader(self.fixture.old).search(query(), authorized=True), blocked())
