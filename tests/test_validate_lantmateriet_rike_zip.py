"""Synthetic only: no Lantmäteriet network or real delivery."""
import io
import hashlib
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from scripts.validate_lantmateriet_rike_zip import ArchiveValidationError, inspect_archive


def make_gpkg() -> bytes:
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp) / "sample.gpkg"
        with sqlite3.connect(p) as db:
            db.execute("CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT)")
            db.execute("CREATE TABLE gpkg_contents (table_name TEXT, data_type TEXT, srs_id INTEGER)")
            db.execute("CREATE TABLE gpkg_geometry_columns (table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER)")
            db.execute("CREATE TABLE rike (id INTEGER)")
            db.execute("INSERT INTO gpkg_contents VALUES ('rike','features',3006)")
            db.execute("INSERT INTO gpkg_geometry_columns VALUES ('rike','geom','MULTIPOLYGON',3006)")
        return p.read_bytes()


def make_zip(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, value in members:
            z.writestr(name, value)
    return buffer.getvalue()


class RikeOfflineTests(unittest.TestCase):
    def run_archive(self, content: bytes, expected=None):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "candidate.zip"
            p.write_bytes(content)
            return inspect_archive(p, expected_bytes=len(content) if expected is None else expected)

    def test_valid_synthetic_gpkg_metadata(self):
        report = self.run_archive(make_zip([("candidate.gpkg", make_gpkg())]))
        self.assertEqual(report["sqlite_integrity"], "ok")
        self.assertEqual(report["layers"][0]["srs_id"], 3006)
        self.assertFalse(report["land_boundary_verified"])
        self.assertFalse(report["source_authenticity_verified"])
        self.assertEqual(report["asset_downloads"], 0)

    def test_observed_hash_pin_applied_before_zip_unpack(self):
        data = make_zip([("sample.gpkg", make_gpkg())])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "candidate.zip"
            path.write_bytes(data)
            with self.assertRaisesRegex(ArchiveValidationError, "SHA256 mismatch"):
                inspect_archive(path, expected_bytes=len(data), expected_sha256="0" * 64)
            report = inspect_archive(path, expected_bytes=len(data),
                                     expected_sha256=hashlib.sha256(data).hexdigest())
            self.assertEqual(report["source_zip_sha256"], hashlib.sha256(data).hexdigest())

    def test_size_mismatch(self):
        data = make_zip([("sample.gpkg", make_gpkg())])
        with self.assertRaisesRegex(ArchiveValidationError, "size differs"):
            self.run_archive(data, expected=len(data)+1)

    def test_path_traversal(self):
        data = make_zip([("../escaped.gpkg", make_gpkg())])
        with self.assertRaisesRegex(ArchiveValidationError, "Unsafe"):
            self.run_archive(data)

    def test_multiple_gpkg_rejected(self):
        g = make_gpkg()
        data = make_zip([("one.gpkg",g),("two.gpkg",g)])
        with self.assertRaisesRegex(ArchiveValidationError, "exactly one"):
            self.run_archive(data)

    def test_missing_gpkg_rejected(self):
        data = make_zip([("notes.txt", b"hello")])
        with self.assertRaisesRegex(ArchiveValidationError, "exactly one"):
            self.run_archive(data)

    def test_bad_sqlite_rejected(self):
        data = make_zip([("bad.gpkg",b"not a sqlite database")])
        with self.assertRaises(sqlite3.DatabaseError):
            self.run_archive(data)

    def test_invalid_zip_rejected(self):
        with self.assertRaises(ArchiveValidationError):
            self.run_archive(b"not a ZIP file")

    def test_orphan_geometry_declaration(self):
        with tempfile.TemporaryDirectory() as temp:
            gpkg = Path(temp) / "sample.gpkg"
            gpkg.write_bytes(make_gpkg())
            with sqlite3.connect(gpkg) as db:
                db.execute("INSERT INTO gpkg_geometry_columns VALUES ('orphan','geom','POLYGON',3006)")
            data = make_zip([("sample.gpkg",gpkg.read_bytes())])
        with self.assertRaisesRegex(ArchiveValidationError, "Orphan"):
            self.run_archive(data)

    def test_duplicate_archive_entry_rejected(self):
        data = make_zip([("sample.gpkg", make_gpkg()), ("sample.gpkg", make_gpkg())])
        with self.assertRaisesRegex(ArchiveValidationError, "Duplicate"):
            self.run_archive(data)

    def test_geometry_source_is_not_interpreted(self):
        data = make_zip([("sample.gpkg", make_gpkg())])
        report = self.run_archive(data)
        self.assertIsNone(report["layers"][0]["feature_count"])
        self.assertFalse(report["geometry_validity_checked"])
        self.assertFalse(report["administrative_level_verified"])


if __name__ == "__main__":
    unittest.main()
