import contextlib
import hashlib
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import sentinel_reference_completed_backup_schema as review


class CompletedBackupSchemaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        db = self.root / "fixture.gpkg"
        conn = sqlite3.connect(db)
        try:
            conn.executescript("""
                PRAGMA application_id=1196444487;
                PRAGMA user_version=10300;
                CREATE TABLE gpkg_contents(table_name TEXT,data_type TEXT,srs_id INTEGER);
                CREATE TABLE gpkg_geometry_columns(table_name TEXT,column_name TEXT,
                    geometry_type_name TEXT,srs_id INTEGER,z INTEGER,m INTEGER);
                CREATE TABLE gpkg_spatial_ref_sys(srs_id INTEGER,organization TEXT,organization_coordsys_id INTEGER);
                CREATE TABLE UtfordAvverkningYta(fid INTEGER PRIMARY KEY,
                    geom MULTIPOLYGON, Kommunnr INTEGER, Avvdatum DATETIME);
                INSERT INTO gpkg_contents VALUES('UtfordAvverkningYta','features',3006);
                INSERT INTO gpkg_geometry_columns VALUES('UtfordAvverkningYta','geom','MULTIPOLYGON',3006,0,0);
                INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'EPSG',3006);
                INSERT INTO UtfordAvverkningYta VALUES(1,X'FF',2580,'unread date');
            """)
        finally:
            conn.close()
        self.path = self.root / review.pin.TARGET
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.write(db, "fixture.gpkg")
        self.before = self.path.read_bytes()

    def run_review(self, **kw):
        with patch.object(review.pin, "EXPECTED_BYTES", self.path.stat().st_size), \
             patch.object(review.pin, "EXPECTED_SHA256", hashlib.sha256(self.before).hexdigest()), \
             patch.object(review, "RESERVE", 0), contextlib.redirect_stdout(io.StringIO()):
            return review.review(self.path, **kw)

    def test_metadata_only(self):
        r = self.run_review(confirmed=True)
        self.assertEqual(r["status"], "completed_backup_schema_census_complete")
        self.assertTrue(r["gpkg_member_crc_verified"])
        self.assertEqual(r["feature_rows_read"], 0)
        self.assertFalse(r["date_values_read"])
        self.assertFalse(r["municipality_scope_verified"])
        self.assertFalse(r["actual_reference_verified"])
        self.assertFalse(r["zip_crc_verified"])  # only GPKG member checked
        self.assertNotIn("unread date", str(r))
        self.assertEqual(self.path.read_bytes(), self.before)
        self.assertFalse(list(self.root.glob("completed-schema-*")))

    def test_confirmation_first(self):
        with patch.object(review.local, "_path_info", side_effect=AssertionError):
            with self.assertRaisesRegex(review.Error, "confirmation_required"):
                review.review(self.path)

    def test_digest_mismatch(self):
        self.path.write_bytes(self.before[:-1] + bytes([self.before[-1] ^ 1]))
        with self.assertRaisesRegex(review.Error, "candidate_hash_mismatch"):
            self.run_review(confirmed=True)

    def test_disk_budget(self):
        with patch.object(review.shutil, "disk_usage", return_value=type("D", (), {"free": 0})()):
            with self.assertRaisesRegex(review.Error, "local_disk_budget_denied"):
                self.run_review(confirmed=True)
        self.assertFalse(list(self.root.glob("completed-schema-*")))

    def test_expansion_budget(self):
        with patch.object(review, "MAX_EXPANDED", 100):
            with self.assertRaisesRegex(review.Error, "completed_zip_expansion_or_scope_denied"):
                self.run_review(confirmed=True)

    def test_missing_field_cleanup(self):
        with patch.object(review.schema, "_schema", return_value={"feature_tables": [
            {"table": review.TABLE, "srs": {"srs_id": 3006, "organization": "EPSG",
              "organization_coordsys_id": 3006}, "geometry_type": "MULTIPOLYGON", "columns": []}]}):
            with self.assertRaisesRegex(review.Error, "completed_pilot_columns_denied"):
                self.run_review(confirmed=True)
        self.assertFalse(list(self.root.glob("completed-schema-*")))

    def test_wrong_table_cleanup(self):
        with patch.object(review.schema, "_schema", return_value={"feature_tables": [{"table": "wrong"}]}):
            with self.assertRaisesRegex(review.Error, "completed_layer_scope_denied"):
                self.run_review(confirmed=True)
        self.assertFalse(list(self.root.glob("completed-schema-*")))

    def test_wrong_crs(self):
        with patch.object(review.schema, "_schema", return_value={"feature_tables": [
            {"table": review.TABLE, "srs": {}, "geometry_type": "MULTIPOLYGON"}]}):
            with self.assertRaisesRegex(review.Error, "completed_layer_geometry_metadata_denied"):
                self.run_review(confirmed=True)
