import hashlib
import sqlite3
import unittest
from unittest.mock import patch

from scripts import google_drive_gpkg_fixture as f


class GeoPackageFixtureTests(unittest.TestCase):
    def test_exact_pin(self):
        raw=f.build_fixture()
        self.assertEqual(len(raw),f.EXPECTED_SIZE)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),f.EXPECTED_SHA256)
        self.assertEqual(hashlib.md5(raw).hexdigest(),f.EXPECTED_MD5)

    def test_repeatable(self):
        self.assertEqual(f.build_fixture(),f.build_fixture())

    def test_database_and_geometry(self):
        receipt=f.assess_fixture(f.build_fixture())
        for key in ("byte_identity_verified","synthetic_database_verified","synthetic_geometry_verified"):
            self.assertTrue(receipt[key])

    def test_authority_always_false(self):
        receipt=f.assess_fixture(f.build_fixture())
        self.assertEqual(receipt["decision"],"HOLD")
        for key in ("source_schema_verified","real_geometry_verified","transport_verified",
                    "file_read_authorized","upload_authorized","pilot_authorized","publication_authorized"):
            self.assertFalse(receipt[key])

    def test_wrong_size_or_type_never_opens_database(self):
        raw=f.build_fixture()
        with patch.object(f.sqlite3,"connect") as connect:
            for bad in (raw[:-1],raw+b"x",bytearray(raw),None,"text"):
                self.assertFalse(f.assess_fixture(bad)["byte_identity_verified"])
            connect.assert_not_called()

    def test_same_size_corruption_never_opens_database(self):
        raw=f.build_fixture()
        bad=raw[:-1]+bytes([raw[-1]^1])
        with patch.object(f.sqlite3,"connect") as connect:
            self.assertEqual(f.assess_fixture(bad)["reason"],"fixture_pin_mismatch")
            connect.assert_not_called()

    def test_database_error_fails_closed(self):
        with patch.object(f.sqlite3,"connect",side_effect=sqlite3.DatabaseError("test")):
            receipt=f.assess_fixture(f.build_fixture())
            self.assertTrue(receipt["byte_identity_verified"])
            self.assertFalse(receipt["synthetic_geometry_verified"])

    def test_missing_deserialize_fails_closed(self):
        class Fake:
            def close(self): pass
        with patch.object(f.sqlite3,"connect",return_value=Fake()):
            self.assertFalse(f.assess_fixture(f.build_fixture())["synthetic_database_verified"])

    def test_database_mismatch_fails_closed(self):
        with patch.object(f,"_check_database",return_value=False):
            self.assertFalse(f.assess_fixture(f.build_fixture())["synthetic_geometry_verified"])

    def test_pin_drift(self):
        with patch.object(f,"EXPECTED_SHA256","0"*64):
            with self.assertRaises(ValueError):
                f.build_fixture()
