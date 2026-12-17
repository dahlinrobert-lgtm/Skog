"""Synthetic class-only census and pinned custody regressions."""
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

from scripts import topografi50_local_mark_classes as classes
from scripts import topografi50_local_mark_schema as schema
from scripts import topografi50_local_mark_crc as crc


class ClassTests(unittest.TestCase):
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
              PRAGMA user_version=10200;
              CREATE TABLE gpkg_contents(table_name TEXT,data_type TEXT,srs_id INTEGER);
              CREATE TABLE gpkg_geometry_columns(table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER,z INTEGER,m INTEGER);
              CREATE TABLE gpkg_spatial_ref_sys(srs_id INTEGER,organization TEXT,organization_coordsys_id INTEGER);
              CREATE TABLE mark(fid INTEGER PRIMARY KEY,geom MULTIPOLYGON,objekttypnr MEDIUMINT,objekttyp TEXT(255),objektidentitet TEXT);
              INSERT INTO mark VALUES(1,X'FF',10,'Vatten','not exported');
              INSERT INTO mark VALUES(2,X'FF',10,'Vatten','not exported');
              INSERT INTO mark VALUES(3,X'FF',10,'Annat','not exported');
              INSERT INTO mark VALUES(4,X'FF',NULL,NULL,'not exported');
              INSERT INTO mark VALUES(5,X'FF',20,'Skog','not exported');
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
        args = dict(EXPECTED_MEMBER_SHA256=hashlib.sha256(data).hexdigest())
        args.update(kw)
        with patch.multiple(crc, EXPECTED_BYTES=len(raw), EXPECTED_SHA256=hashlib.sha256(raw).hexdigest(),
                            EXPECTED_EXPANDED=len(data)), patch.multiple(schema, EXPECTED_CRC32=zlib.crc32(data), RESERVE=0), patch.multiple(classes, **args):
            return classes.review(self.path, confirmed=True)

    def test_counts_nulls_conflicting_labels_and_cleanup(self):
        data = self.fixture()
        raw = self.path.read_bytes()
        out = self.execute(data)
        self.assertEqual(out["feature_rows_read"], 5)
        self.assertEqual(out["distinct_class_pairs"], 4)
        self.assertEqual(out["null_code_rows"], 1)
        self.assertEqual(out["null_label_rows"], 1)
        self.assertIn({"objekttypnr": 10, "objekttyp": "Vatten", "count": 2}, out["class_pairs"])
        self.assertIn({"objekttypnr": 10, "objekttyp": "Annat", "count": 1}, out["class_pairs"])
        self.assertFalse(out["geometry_values_read"])
        self.assertFalse(out["class_mapping_verified"])
        self.assertFalse(out["accepted_reference"])
        self.assertNotIn("not exported", str(out))
        self.assertEqual(list(self.root.iterdir()), [self.path])
        self.assertEqual(self.path.read_bytes(), raw)

    def test_wrong_member_pin(self):
        data = self.fixture()
        with self.assertRaisesRegex(classes.Error,"member_sha256_pin_mismatch"):
            self.execute(data, EXPECTED_MEMBER_SHA256="0"*64)

    def test_row_budget(self):
        data = self.fixture()
        with self.assertRaisesRegex(classes.Error,"class_row_budget_denied"):
            self.execute(data, MAX_FEATURE_ROWS=4)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_pair_budget(self):
        data = self.fixture()
        with self.assertRaisesRegex(classes.Error,"class_pair_budget_denied"):
            self.execute(data, MAX_PAIRS=2)

    def test_noninteger_class(self):
        data = self.fixture("UPDATE mark SET objekttypnr='bad' WHERE fid=1;")
        with self.assertRaisesRegex(classes.Error,"schema_integer_denied"):
            self.execute(data)

    def test_control_class_label(self):
        data = self.fixture("UPDATE mark SET objekttyp='bad'||char(10) WHERE fid=1;")
        with self.assertRaisesRegex(classes.Error,"class_label_denied"):
            self.execute(data)

    def test_wrong_schema(self):
        data = self.fixture("UPDATE gpkg_geometry_columns SET geometry_type_name='POINT';")
        with self.assertRaisesRegex(classes.Error,"mark_schema_pin_mismatch"):
            self.execute(data)

    def test_wrong_crs(self):
        data = self.fixture("UPDATE gpkg_contents SET srs_id=4326; UPDATE gpkg_geometry_columns SET srs_id=4326; UPDATE gpkg_spatial_ref_sys SET srs_id=4326,organization_coordsys_id=4326;")
        with self.assertRaisesRegex(classes.Error,"mark_schema_pin_mismatch"):
            self.execute(data)

    def test_empty(self):
        data = self.fixture("DELETE FROM mark;")
        with self.assertRaisesRegex(classes.Error,"mark_empty"):
            self.execute(data)

    def test_confirmation(self):
        with self.assertRaisesRegex(classes.Error,"confirmation_required"):
            classes.review(self.path)

    def test_deadline(self):
        data = self.fixture()
        with self.assertRaisesRegex(classes.Error,"class_deadline_denied"):
            self.execute(data, MAX_SECONDS=-1)
        self.assertEqual(list(self.root.iterdir()), [self.path])
