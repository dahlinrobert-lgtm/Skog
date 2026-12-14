import copy
import unittest
from unittest.mock import patch

from scripts.private_property_authenticated_pin import issue, verify, admit
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query


class AuthenticatedPinTests(unittest.TestCase):
    def setUp(self):
        fixture = VersionedIndexTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.publish()
        self.fixture = fixture
        self.store = fixture.store
        self.path = create_projection(self.store)
        self.pin = freeze(self.store)
        self.key = b"A" * 32
        self.envelope = issue(self.pin, 2, fixture_key=self.key)

    def verify(self, envelope, generation=2, key=None):
        return verify(envelope, trusted_key=self.key if key is None else key,
                      expected_generation=generation)

    def test_valid_and_parity(self):
        self.assertEqual(self.verify(self.envelope), self.pin)
        reader = admit(self.store, self.envelope, trusted_key=self.key,
                       expected_generation=2)
        self.addCleanup(reader.close)
        expected = search(self.store, query(), pin=self.pin, authorized=True)
        self.assertNotEqual(expected["status"], "blocked")
        self.assertEqual(reader.search(query(), authorized=True), expected)
        self.assertEqual(reader.search(query(), authorized=False)["status"], "blocked")
        self.path.write_bytes(self.path.read_bytes() + b" ")
        self.assertEqual(reader.search(query(), authorized=True)["status"], "blocked")

    def test_each_pin_field_tamper(self):
        for i in range(5):
            with self.subTest(field=i):
                e = copy.deepcopy(self.envelope)
                e["body"]["pin"][i] = "f"*64 if i < 4 else "other"
                with self.assertRaises(ValueError):
                    self.verify(e)

    def test_wrong_key_and_generation(self):
        for key in (b"B"*32, b"", None):
            if key is None:
                continue
            with self.assertRaises(ValueError):
                self.verify(self.envelope, key=key)
        for generation in (1, 3, True, 0):
            with self.assertRaises(ValueError):
                self.verify(self.envelope, generation)
        old = issue(self.pin, 1, fixture_key=self.key)
        with self.assertRaises(ValueError):
            self.verify(old)

    def test_malformed_and_scope(self):
        for field, value in (("schema", True), ("scope", "production"),
                             ("generation", True), ("pin", ["../x"]*5)):
            e = copy.deepcopy(self.envelope)
            e["body"][field] = value
            with self.assertRaises(ValueError):
                self.verify(e)
        for e in ({}, None, {**self.envelope, "extra": 1},
                  {**self.envelope, "mac": "0"*64}):
            with self.assertRaises(ValueError):
                self.verify(e)

    def test_reject_before_reader_creation(self):
        with patch("scripts.private_property_authenticated_pin.ReusableSnapshot",
                   side_effect=AssertionError("unexpected reader")):
            with self.assertRaises(ValueError):
                admit(self.store, self.envelope, trusted_key=b"B"*32,
                      expected_generation=2)

    def test_strict_boundaries(self):
        for generation in (False, 0, -1, 2**63, 2.0, "2", None):
            with self.subTest(generation=generation), self.assertRaises(ValueError):
                issue(self.pin, generation, fixture_key=self.key)
        for version in ("", ".", "..", "../v2", "v/2", "v\\2", "v\n", "å", "a"*65):
            with self.subTest(version=version), self.assertRaises(ValueError):
                issue((*self.pin[:4], version), 2, fixture_key=self.key)
        for digest in ("A"*64, "a"*63, "a"*65, "g"*64, None):
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                issue((digest, *self.pin[1:]), 2, fixture_key=self.key)
        for key in (None, bytearray(32), b"A"*31, b"A"*33, "A"*32):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(self.envelope, trusted_key=key, expected_generation=2)

    def test_generation_relabel_and_cross_envelope_splice(self):
        old = issue(self.pin, 1, fixture_key=self.key)
        old["body"]["generation"] = 2
        with self.assertRaises(ValueError):
            self.verify(old)
        other = issue((*self.pin[:4], "other"), 2, fixture_key=self.key)
        for body, tag in ((other["body"], self.envelope["mac"]),
                          (self.envelope["body"], other["mac"])):
            with self.assertRaises(ValueError):
                self.verify({"body": body, "mac": tag})

    def test_canonical_order_and_detached_pin(self):
        e = copy.deepcopy(self.envelope)
        e["body"] = dict(reversed(list(e["body"].items())))
        verified = self.verify(e)
        e["body"]["pin"][0] = "f"*64
        self.assertEqual(verified, self.pin)

    def test_version_switch_and_replay(self):
        # The trusted generation is supplied externally, not persisted here.
        old = admit(self.store, self.envelope, trusted_key=self.key,
                    expected_generation=2)
        self.addCleanup(old.close)
        expected = old.search(query(), authorized=True)
        self.assertNotEqual(expected["status"], "blocked")
        self.fixture.publish("v2")
        create_projection(self.store)
        new_pin = freeze(self.store)
        new = issue(new_pin, 3, fixture_key=self.key)
        with self.assertRaises(ValueError):
            self.verify(self.envelope, generation=3)
        self.assertEqual(old.search(query(), authorized=True)["status"], "blocked")
        fresh = admit(self.store, new, trusted_key=self.key, expected_generation=3)
        self.addCleanup(fresh.close)
        self.assertEqual(fresh.search(query(), authorized=True), expected)

    def test_valid_mac_does_not_bypass_byte_gates(self):
        for filename in ("active.json", "manifest.json", "catalog.json",
                         "experimental-selective.sqlite3"):
            path = (self.store.root / filename if filename == "active.json"
                    else self.path.parent / filename)
            raw = path.read_bytes()
            reader = admit(self.store, self.envelope, trusted_key=self.key,
                           expected_generation=2)
            try:
                path.write_bytes(raw + b" ")
                result = reader.search(query(), authorized=True)
                self.assertEqual(result["status"], "blocked")
                self.assertEqual(result["candidates"], [])
            finally:
                path.write_bytes(raw)
                reader.close()
