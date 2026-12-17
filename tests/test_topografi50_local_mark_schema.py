import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

from scripts import topografi50_local_mark_schema as schema
from scripts import topografi50_local_mark_crc as crc


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / "mark_ln25.zip"

    def fixture(self, sql=""):
        db = self.root / "fixture.gpkg"
        con = sqlite3.connect(db)
        try:
            con.executescript("""
              PRAGMA application_id=1196444487;
              PRAGMA user_version=10300;
              CREATE TABLE gpkg_contents(table_name TEXT,data_type TEXT,srs_id INTEGER);
              CREATE TABLE gpkg_geometry_columns(table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER,z INTEGER,m INTEGER);
              CREATE TABLE gpkg_spatial_ref_sys(srs_id INTEGER,organization TEXT,organization_coordsys_id INTEGER);
              CREATE TABLE mark(id INTEGER PRIMARY KEY,geom BLOB,klass TEXT);
              INSERT INTO mark VALUES(1,X'FF','do not read');
              INSERT INTO gpkg_contents VALUES('mark','features',3006);
              INSERT INTO gpkg_geometry_columns VALUES('mark','geom','MULTIPOLYGON',3006,0,0);
              INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'EPSG',3006);
            """ + sql)
            con.commit()
        finally:
            con.close()
        data = db.read_bytes()
        db.unlink()
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("fixture.gpkg", data)
        return data

    def execute(self, data, **kw):
        raw = self.path.read_bytes()
        with patch.multiple(crc, EXPECTED_BYTES=len(raw), EXPECTED_SHA256=hashlib.sha256(raw).hexdigest(),
                            EXPECTED_EXPANDED=len(data)), patch.object(schema, "EXPECTED_CRC32", zlib.crc32(data)), patch.object(schema,"RESERVE",0):
            return schema.review(self.path, confirmed=True, **kw)

    def test_metadata_only_and_cleanup(self):
        data = self.fixture()
        raw = self.path.read_bytes()
        out = self.execute(data)
        self.assertEqual(out["feature_table_count"], 1)
        self.assertEqual(out["feature_rows_read"], 0)
        self.assertEqual(out["feature_tables"][0]["columns"][2]["name"], "klass")
        self.assertEqual(out["feature_tables"][0]["srs"]["srs_id"], 3006)
        self.assertFalse(out["class_values_read"])
        self.assertFalse(out["accepted_reference"])
        self.assertTrue(out["temporary_cleanup_complete"])
        self.assertEqual(list(self.root.iterdir()), [self.path])
        self.assertEqual(self.path.read_bytes(), raw)

    def test_invalid_header(self):
        data = self.fixture("PRAGMA application_id=0;")
        with self.assertRaisesRegex(schema.Error, "sqlite_header"):
            self.execute(data)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_mismatched_crs(self):
        data = self.fixture("UPDATE gpkg_contents SET srs_id=4326;")
        with self.assertRaisesRegex(schema.Error, "feature_srs_mismatch"):
            self.execute(data)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_view_instead_of_feature_table(self):
        data = self.fixture("ALTER TABLE mark RENAME TO original; CREATE VIEW mark AS SELECT * FROM original;")
        with self.assertRaisesRegex(schema.Error, "feature_table_metadata_denied"):
            self.execute(data)

    def test_metadata_view_denied(self):
        data = self.fixture("ALTER TABLE gpkg_contents RENAME TO original; CREATE VIEW gpkg_contents AS SELECT * FROM original;")
        with self.assertRaisesRegex(schema.Error, "gpkg_metadata_tables_denied"):
            self.execute(data)

    def test_bad_geometry_column(self):
        data = self.fixture("UPDATE gpkg_geometry_columns SET column_name='missing';")
        with self.assertRaisesRegex(schema.Error, "feature_column_budget_or_geometry_denied"):
            self.execute(data)

    def test_confirmation(self):
        with self.assertRaisesRegex(schema.Error, "confirmation_required"):
            schema.review(self.path)

    def test_disk_budget(self):
        data = self.fixture()
        with patch.object(schema.shutil, "disk_usage", return_value=type("Disk",(),{"free":0})()):
            with self.assertRaisesRegex(schema.Error, "local_disk_budget_denied"):
                self.execute(data)

    def test_pin_mismatch(self):
        self.fixture()
        with self.assertRaisesRegex(schema.Error, "local_size_mismatch"):
            schema.review(self.path, confirmed=True)

    def test_wrong_name(self):
        with self.assertRaisesRegex(schema.Error, "local_path_denied"):
            schema.review(self.path.with_name("mark_sverige.zip"), confirmed=True)
