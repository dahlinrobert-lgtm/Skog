import tempfile
import unittest
from pathlib import Path
from scripts.private_property_ed25519_ledger import provision, accept
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.private_property_authenticated_pin import issue as hmac_issue
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_ed25519_reader import GenerationReader
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query


class IntegratedEd25519Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ledger.sqlite3"
        self.private = Ed25519PrivateKey.generate()
        self.key = self.private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        provision(self.path, trusted_key=self.key)
        self.fixture = VersionedIndexTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.publish()
        self.store = self.fixture.store
        create_projection(self.store)
        self.pin = freeze(self.store)
        self.accept(self.pin, 2)

    def accept(self, pin, generation):
        return accept(self.path, issue(pin, generation, private_key=self.private),
                      trusted_key=self.key, expected_generation=generation)

    def reader(self, pin, generation):
        reader = GenerationReader(self.path, self.store,
                                  issue(pin, generation, private_key=self.private),
                                  trusted_key=self.key, expected_generation=generation)
        self.addCleanup(reader.close)
        return reader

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

    def test_no_hmac_downgrade(self):
        envelope = hmac_issue(self.pin, 3, fixture_key=self.key)
        with self.assertRaises(ValueError):
            accept(self.path, envelope, trusted_key=self.key, expected_generation=3)
        with self.assertRaises(ValueError):
            GenerationReader(self.path, self.store, envelope,
                             trusted_key=self.key, expected_generation=3)
        self.assertEqual(self.accept(self.pin, 2), self.pin)

    def test_issuer_binding(self):
        other = Ed25519PrivateKey.generate()
        public = other.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        envelope = issue(self.pin, 3, private_key=other)
        with self.assertRaises(ValueError):
            accept(self.path, envelope, trusted_key=public, expected_generation=3)
        reader = GenerationReader(self.path, self.store,
                                  issue(self.pin, 2, private_key=other),
                                  trusted_key=public, expected_generation=2)
        self.addCleanup(reader.close)
        self.assertEqual(reader.search(query(), authorized=True)["status"], "blocked")

    def test_replay_and_conflict(self):
        self.accept(self.pin, 3)
        with self.assertRaises(ValueError):
            self.accept(self.pin, 2)
        with self.assertRaises(ValueError):
            self.accept((*self.pin[:4], "other"), 3)
        self.assertEqual(self.accept(self.pin, 3), self.pin)

    def test_rotation_and_revocation(self):
        from scripts.private_property_issuer_lifecycle import change_issuer
        old = self.reader(self.pin, 2)
        self.assertNotEqual(old.search(query(), authorized=True)["status"], "blocked")
        other = Ed25519PrivateKey.generate()
        public = other.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        change_issuer(self.path, expected_current=self.key, replacement=public)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        with self.assertRaises(ValueError):
            self.accept(self.pin, 3)
        with self.assertRaises(ValueError):
            accept(self.path, issue(self.pin, 2, private_key=other),
                   trusted_key=public, expected_generation=2)
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=public, replacement=self.key)
        envelope = issue(self.pin, 3, private_key=other)
        accept(self.path, envelope, trusted_key=public, expected_generation=3)
        reader = GenerationReader(self.path, self.store, envelope,
                                  trusted_key=public, expected_generation=3)
        self.addCleanup(reader.close)
        self.assertNotEqual(reader.search(query(), authorized=True)["status"], "blocked")
        change_issuer(self.path, expected_current=public)
        self.assertEqual(reader.search(query(), authorized=True)["status"], "blocked")
        with self.assertRaises(ValueError):
            accept(self.path, envelope, trusted_key=public, expected_generation=3)

    def test_rotation_wrong_current_preserves_state(self):
        from scripts.private_property_issuer_lifecycle import change_issuer
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=b"Z"*32)
        self.assertEqual(self.accept(self.pin, 2), self.pin)

    def test_rotation_revocation_fail_closed_after_reopen(self):
        from scripts.private_property_issuer_lifecycle import change_issuer
        other = Ed25519PrivateKey.generate()
        public = other.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        old = self.reader(self.pin, 2)
        change_issuer(self.path, expected_current=self.key, replacement=public)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        with self.assertRaises(ValueError):
            accept(self.path, issue(self.pin, 2, private_key=other),
                   trusted_key=public, expected_generation=2)
        envelope = issue(self.pin, 3, private_key=other)
        accept(self.path, envelope, trusted_key=public, expected_generation=3)
        new_reader = GenerationReader(self.path, self.store, envelope,
                                     trusted_key=public, expected_generation=3)
        self.addCleanup(new_reader.close)
        self.assertNotEqual(new_reader.search(query(), authorized=True)["status"], "blocked")
        change_issuer(self.path, expected_current=public)
        self.assertEqual(new_reader.search(query(), authorized=True)["status"], "blocked")
        with self.assertRaises(ValueError):
            change_issuer(self.path, expected_current=public, replacement=self.key)

