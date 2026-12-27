import hashlib
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from scripts import google_drive_gml_fixture as fixture


class GoogleDriveGmlFixtureTest(unittest.TestCase):
    def setUp(self):
        self.payload = fixture.build_fixture()

    def test_exact_pin(self):
        self.assertEqual(len(self.payload), 627)
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         "b51c67e84dd9f11600588d2e63846eba319edcd260456833f4f839f297f70846")

    def test_reproducibility_and_utf8(self):
        self.assertEqual(self.payload, fixture.build_fixture())
        self.assertIn("–".encode(), self.payload)

    def test_exact_synthetic_geometry(self):
        result = fixture.assess_fixture(self.payload)
        for key in ("byte_identity_verified", "xml_well_formed_verified",
                    "synthetic_geometry_verified"):
            self.assertIs(result[key], True)
        self.assertEqual(result["reason"], "exact_synthetic_fixture")

    def test_no_authority(self):
        result = fixture.assess_fixture(self.payload)
        self.assertEqual(result["decision"], "HOLD")
        for field in ("source_schema_verified", "real_geometry_verified", "transport_verified",
                      "file_read_authorized", "upload_authorized", "pilot_authorized",
                      "publication_authorized"):
            self.assertIs(result[field], False)

    def test_wrong_size_and_type_before_parser(self):
        with patch.object(fixture.ET, "fromstring", side_effect=AssertionError):
            for value in (self.payload[:-1], self.payload + b"x",
                          bytearray(self.payload), memoryview(self.payload), None):
                self.assertFalse(fixture.assess_fixture(value)["xml_well_formed_verified"])

    def test_mutated_coordinate_and_namespace_before_parser(self):
        variants = (self.payload.replace(b"2 3", b"9 3"),
                    self.payload.replace(b"gml/3.2", b"gml/3.1"))
        with patch.object(fixture.ET, "fromstring", side_effect=AssertionError):
            for v in variants:
                self.assertEqual(len(v), len(self.payload))
                self.assertEqual(fixture.assess_fixture(v)["reason"], "fixture_pin_mismatch")

    def test_dtd_and_external_refs_before_parser(self):
        variants = (b'<!DOCTYPE x SYSTEM "file:///untrusted">', b'<!ENTITY x SYSTEM "https://example.invalid/x">',
                    b'<xi:include href="https://example.invalid/x"/>')
        with patch.object(fixture.ET, "fromstring", side_effect=AssertionError):
            for v in variants:
                padded = v.ljust(fixture.EXPECTED_SIZE, b" ")
                self.assertFalse(fixture.assess_fixture(padded)["byte_identity_verified"])

    def test_parser_error_fails_closed(self):
        with patch.object(fixture.ET, "fromstring", side_effect=ET.ParseError):
            result = fixture.assess_fixture(self.payload)
        self.assertTrue(result["byte_identity_verified"])
        self.assertFalse(result["xml_well_formed_verified"])

    def test_parser_result_wrong_tree_fails_closed(self):
        bad = ET.fromstring(b"<bad/>")
        with patch.object(fixture.ET, "fromstring", return_value=bad):
            result = fixture.assess_fixture(self.payload)
        self.assertTrue(result["xml_well_formed_verified"])
        self.assertFalse(result["synthetic_geometry_verified"])

    def test_build_pin_drift(self):
        with patch.object(fixture, "EXPECTED_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "fixture_pin_mismatch"):
                fixture.build_fixture()


if __name__ == "__main__":
    unittest.main()
