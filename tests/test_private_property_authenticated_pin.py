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
