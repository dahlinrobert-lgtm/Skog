import contextlib
import hashlib
import zipfile
import io
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_census as census


class CompletedAttributeCensusTests(unittest.TestCase):
    def records(self, rows):
        with patch.object(census, "EXPECTED_ROWS", len(rows)):
            return census._records(rows, time.monotonic() + 10)

    def test_date_types_and_years(self):
        rows = [("2580", v) for v in (None, "", 2022, 1.5, b"x",
                  "2024-02-30", "2024-02-29", "2025-12-23T12:10:02Z",
                  "2023-01-01 12:00:00", "2021-12-31", "2026-01-01", "ambiguous")]
        result = self.records(rows)
        g = result["target_municipalities"]["2580"]
        self.assertEqual(g["rows"], 12)
        self.assertEqual(sum(g["date_kinds"].values()), 12)
        self.assertEqual(g["date_kinds"]["invalid_iso"], 1)
        self.assertEqual(g["date_kinds"]["iso_datetime_offset"], 1)
        self.assertEqual(g["stored_years"], {"before_2022": 1, "2022": 0, "2023": 1,
                                             "2024": 1, "2025": 1, "after_2025": 1})
        self.assertNotIn("ambiguous", str(result))
        self.assertNotIn("2025-12-23", str(result))

    def test_denominator_and_exact_codes(self):
        r = self.records([("2580", None), ("2582", "2022-01-01"), ("2501", None),
                          (None, None), ("", None), ("2580 ", None), (2580, None)])
        self.assertEqual(r["national_rows_read"], 7)
        self.assertEqual(r["other_four_digit_code_rows"], 1)
        self.assertEqual(r["missing_municipality_rows"], 2)
        self.assertEqual(r["malformed_municipality_rows"], 2)
        self.assertEqual(r["target_municipalities"]["2580"]["rows"], 1)
        self.assertEqual(r["target_municipalities"]["2582"]["rows"], 1)

    def test_wrong_count(self):
        with patch.object(census, "EXPECTED_ROWS", 2):
            with self.assertRaisesRegex(census.Error, "row_count_mismatch"):
                census._records([("2580", None)], time.monotonic() + 10)

    def test_row_budget(self):
        with patch.object(census, "EXPECTED_ROWS", 0):
            with self.assertRaisesRegex(census.Error, "budget_denied"):
                census._records([("2580", None)], time.monotonic() + 10)

    def test_deadline(self):
        with self.assertRaisesRegex(census.Error, "budget_denied"):
            census._records([("2580", None)], time.monotonic() - 1)

    def test_outside_projection_denied(self):
        with self.assertRaisesRegex(census.Error, "projection_denied"):
            self.records([("2501", "2024-01-01")])

    def test_readonly_sqlite_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "fixture.gpkg"
            db = sqlite3.connect(path)
            try:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, geom BLOB)")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?)",
                               [("2580", "2024-03-01", b"secret geometry"),
                                ("2582", "2025-01-01T10:00:00+02:00", b"x"),
                                ("2580 ", "unread", b"x"), ("2501", "unread", b"x")])
                db.commit()
            finally:
                db.close()
            before = path.read_bytes()
            with patch.object(census, "EXPECTED_ROWS", 4):
                r = census._scan(path)
            self.assertEqual(r["target_municipalities"]["2580"]["rows"], 1)
            self.assertEqual(r["target_municipalities"]["2582"]["stored_years"]["2025"], 1)
            self.assertEqual(r["malformed_municipality_rows"], 1)
            self.assertNotIn("secret", str(r))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_member_pin_before_scan(self):
        with patch.object(census, "_scan", side_effect=AssertionError):
            with self.assertRaisesRegex(census.Error, "member_pin_mismatch"):
                census._inspect(None, {}, 1, 0, "bad")

    def test_schema_pin_before_scan(self):
        report = {"feature_tables": [{"columns": [], "geometry_type": "POLYGON",
                   "geometry_column": "geom", "z": 0, "m": 0}],
                   "gpkg_user_version": 10400, "feature_columns_total": 20,
                   "other_contents_count": 0}
        with patch.object(census, "_scan", side_effect=AssertionError):
            with self.assertRaisesRegex(census.Error, "schema_pin_mismatch"):
                census._inspect(None, report, census.MEMBER_BYTES, census.MEMBER_CRC, census.MEMBER_SHA)

    def test_pinned_zip_integration_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            gpkg = root / "fixture.gpkg"
            db = sqlite3.connect(gpkg)
            try:
                db.executescript("""
                    PRAGMA application_id=1196444487;
                    PRAGMA user_version=10400;
                    CREATE TABLE gpkg_contents(table_name TEXT,data_type TEXT,srs_id INTEGER);
                    CREATE TABLE gpkg_geometry_columns(table_name TEXT,column_name TEXT,
                        geometry_type_name TEXT,srs_id INTEGER,z INTEGER,m INTEGER);
                    CREATE TABLE gpkg_spatial_ref_sys(srs_id INTEGER,organization TEXT,organization_coordsys_id INTEGER);
                    INSERT INTO gpkg_contents VALUES('UtfordAvverkningYta','features',3006);
                    INSERT INTO gpkg_geometry_columns VALUES('UtfordAvverkningYta','geom','POLYGON',3006,0,0);
                    INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'EPSG',3006);
                """)
                cols = ",".join("extra%d TEXT" % n for n in range(16))
                db.execute("CREATE TABLE UtfordAvverkningYta(fid INTEGER PRIMARY KEY,geom POLYGON,"
                           "Kommunnr TEXT(4),Avvdatum DATETIME," + cols + ")")
                db.execute("INSERT INTO UtfordAvverkningYta(fid,geom,Kommunnr,Avvdatum) "
                           "VALUES(1,X'FF','2580','2024-01-01')")
                db.commit()
            finally:
                db.close()
            path = root / census.source.pin.TARGET
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.write(gpkg, "fixture.gpkg")
                crc = z.getinfo("fixture.gpkg").CRC
            before = path.read_bytes()
            with patch.object(census.source.pin, "EXPECTED_BYTES", len(before)), \
                 patch.object(census.source.pin, "EXPECTED_SHA256", hashlib.sha256(before).hexdigest()), \
                 patch.object(census.source, "RESERVE", 0), \
                 patch.object(census, "MEMBER_BYTES", gpkg.stat().st_size), \
                 patch.object(census, "MEMBER_CRC", crc), \
                 patch.object(census, "MEMBER_SHA", hashlib.sha256(gpkg.read_bytes()).hexdigest()), \
                 patch.object(census, "EXPECTED_ROWS", 1), contextlib.redirect_stdout(io.StringIO()):
                result = census.review(path, confirmed=True)
                self.assertEqual(result["status"], "completed_backup_attribute_census_complete")
                self.assertTrue(result["temporary_cleanup_complete"])
                self.assertEqual(result["feature_rows_read"], 1)
                self.assertFalse(result["geometry_values_read"])
                self.assertFalse(result["actual_reference_verified"])
                self.assertFalse(list(root.glob("completed-schema-*")))
                with patch.object(census, "EXPECTED_ROWS", 2):
                    with self.assertRaisesRegex(census.Error, "row_count_mismatch"):
                        census.review(path, confirmed=True)
                self.assertFalse(list(root.glob("completed-schema-*")))
            self.assertEqual(path.read_bytes(), before)

    def test_confirmation_first(self):
        with patch.object(census.source, "_review", side_effect=AssertionError):
            with self.assertRaisesRegex(census.Error, "confirmation_required"):
                census.review(None)


if __name__ == "__main__":
    unittest.main()
