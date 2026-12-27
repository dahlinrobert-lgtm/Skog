import hashlib
import io
import unittest
import zipfile
from unittest.mock import patch

from scripts import google_drive_zip_fixture as fixture


class GoogleDriveZipFixtureTest(unittest.TestCase):
    def setUp(self):
        self.payload = fixture.build_fixture()

    def test_exact_independent_pin(self):
        self.assertEqual(len(self.payload), 640)
        self.assertEqual(hashlib.sha256(self.payload).hexdigest(),
                         "10047c4a52f439aed352e556ca741a33471a78668d42b7a15418fba7c7f291ad")

    def test_reproducibility(self):
        self.assertEqual(self.payload, fixture.build_fixture())

    def test_exact_members(self):
        with zipfile.ZipFile(io.BytesIO(self.payload)) as z:
            self.assertEqual(z.namelist(), ["manifest.json", "probe.bin"])
            self.assertEqual(z.read("probe.bin"), bytes(range(256)))
            self.assertEqual(len(z.read("manifest.json")), 166)
            self.assertIsNone(z.testzip())

    def test_positive_never_authorizes(self):
        result = fixture.assess_fixture(self.payload)
        self.assertTrue(result["byte_identity_verified"])
        self.assertTrue(result["archive_verified"])
        self.assertEqual(result["decision"], "HOLD")
        for field in ("transport_verified", "file_read_authorized",
                      "upload_authorized", "pilot_authorized", "publication_authorized"):
            self.assertIs(result[field], False)

    def test_truncated_appended_and_wrong_types_never_parse(self):
        variants = [self.payload[:-1], self.payload + b"x",
                    bytearray(self.payload), memoryview(self.payload), None, ""]
        with patch.object(fixture.zipfile, "ZipFile", side_effect=AssertionError):
            for variant in variants:
                with self.subTest(t=type(variant)):
                    self.assertFalse(fixture.assess_fixture(variant)["archive_verified"])

    def test_same_size_mutation_never_parses(self):
        mutated = bytes([self.payload[0] ^ 1]) + self.payload[1:]
        with patch.object(fixture.zipfile, "ZipFile", side_effect=AssertionError):
            result = fixture.assess_fixture(mutated)
        self.assertEqual(result["reason"], "fixture_pin_mismatch")
        self.assertFalse(result["byte_identity_verified"])

    def test_relocated_member_never_parses(self):
        # Same length, malicious-looking member name; exact hash must refuse it.
        mutated = self.payload.replace(b"manifest.json", b"../probe.json")
        self.assertEqual(len(mutated), len(self.payload))
        self.assertNotEqual(mutated, self.payload)
        with patch.object(fixture.zipfile, "ZipFile", side_effect=AssertionError):
            self.assertFalse(fixture.assess_fixture(mutated)["archive_verified"])

    def test_fixed_pin_blocks_builder_drift(self):
        with patch.object(fixture, "EXPECTED_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "fixture_pin_mismatch"):
                fixture.build_fixture()

    def test_parser_error_fails_closed(self):
        with patch.object(fixture.zipfile, "ZipFile", side_effect=zipfile.BadZipFile):
            result = fixture.assess_fixture(self.payload)
        self.assertTrue(result["byte_identity_verified"])
        self.assertFalse(result["archive_verified"])
        self.assertEqual(result["decision"], "HOLD")

    def test_no_payload_or_path_in_receipt(self):
        result = fixture.assess_fixture(self.payload)
        self.assertNotIn(fixture.EXPECTED_SHA256, str(result))
        self.assertNotIn("probe.bin", str(result))
        self.assertNotIn("manifest.json", str(result))


if __name__ == "__main__":
    unittest.main()
