from __future__ import annotations

import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.probe_skogsstyrelsen_planned_zip_rest_parity import (
    EXPECTED_FIELDS,
    compare_sources,
    inspect_geopackage,
    summarize_object_ids,
    _safe_zip_member,
)


class ObjectIdSummaryTests(unittest.TestCase):
    def test_hash_is_order_independent(self):
        first = summarize_object_ids([30, 10, 20])
        second = summarize_object_ids([20, 30, 10])
        self.assertTrue(first["valid"])
        self.assertEqual(first["sha256_sorted_object_ids"], second["sha256_sorted_object_ids"])

    def test_duplicates_are_reported_and_invalid(self):
        result = summarize_object_ids([10, 10, 20])
        self.assertFalse(result["valid"])
        self.assertEqual(result["duplicate_count"], 1)
        self.assertEqual(result["unique_count"], 2)

    def test_non_numeric_id_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_object_ids([1, "not-an-object-id"])


class ZipSafetyTests(unittest.TestCase):
    def test_zip_member_path_validation(self):
        self.assertTrue(_safe_zip_member("sksAvverkAnm.gpkg"))
        self.assertTrue(_safe_zip_member("data/sksAvverkAnm.gpkg"))
        self.assertFalse(_safe_zip_member("../outside.gpkg"))
        self.assertFalse(_safe_zip_member("/absolute.gpkg"))
        self.assertFalse(_safe_zip_member("C:/absolute.gpkg"))


class GeoPackageInspectionTests(unittest.TestCase):
    def _create_test_geopackage(self, path: Path):
        connection = sqlite3.connect(path)
        try:
            connection.executescript(
                """
                CREATE TABLE gpkg_contents (
                    table_name TEXT PRIMARY KEY,
                    data_type TEXT NOT NULL,
                    identifier TEXT,
                    description TEXT DEFAULT '',
                    last_change DATETIME NOT NULL,
                    min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE,
                    srs_id INTEGER
                );
                CREATE TABLE gpkg_geometry_columns (
                    table_name TEXT NOT NULL,
                    column_name TEXT NOT NULL,
                    geometry_type_name TEXT NOT NULL,
                    srs_id INTEGER NOT NULL,
                    z TINYINT NOT NULL,
                    m TINYINT NOT NULL
                );
                CREATE TABLE gpkg_spatial_ref_sys (
                    srs_name TEXT NOT NULL,
                    srs_id INTEGER NOT NULL PRIMARY KEY,
                    organization TEXT NOT NULL,
                    organization_coordsys_id INTEGER NOT NULL,
                    definition TEXT NOT NULL,
                    description TEXT
                );
                CREATE TABLE AvverkningsAnmalanYta (
                    OBJECTID INTEGER PRIMARY KEY,
                    Beteckn TEXT,
                    ArendeAr INTEGER,
                    Inkomdatum TEXT,
                    geom BLOB
                );
                """
            )
            connection.execute(
                "INSERT INTO gpkg_contents (table_name, data_type, identifier, last_change, srs_id) "
                "VALUES (?, ?, ?, ?, ?)",
                ("AvverkningsAnmalanYta", "features", "planned harvest", "2026-12-11T00:00:00Z", 3006),
            )
            connection.execute(
                "INSERT INTO gpkg_geometry_columns VALUES (?, ?, ?, ?, ?, ?)",
                ("AvverkningsAnmalanYta", "geom", "MULTIPOLYGON", 3006, 0, 0),
            )
            connection.execute(
                "INSERT INTO gpkg_spatial_ref_sys VALUES (?, ?, ?, ?, ?, ?)",
                ("SWEREF99 TM", 3006, "EPSG", 3006, "undefined", ""),
            )
            connection.executemany(
                "INSERT INTO AvverkningsAnmalanYta (OBJECTID, Beteckn, ArendeAr, Inkomdatum) "
                "VALUES (?, ?, ?, ?)",
                [
                    (101, "A 100-2026", 2026, "2026-01-02"),
                    (102, "A 101-2026", 2026, "2026-01-03"),
                    (103, "A 102-2026", 2026, "2026-01-04"),
                ],
            )
            connection.commit()
        finally:
            connection.close()

    def test_inspection_reports_aggregates_without_raw_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            temp_dir = Path(directory)
            gpkg = temp_dir / "source.gpkg"
            archive = temp_dir / "source.zip"
            self._create_test_geopackage(gpkg)
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
                output.write(gpkg, arcname="sksAvverkAnm.gpkg")

            report = inspect_geopackage(archive, temp_dir)
            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["layer"]["table_name"], "AvverkningsAnmalanYta")
            self.assertEqual(report["inventory"]["count"], 3)
            self.assertEqual(report["inventory"]["unique_count"], 3)
            self.assertEqual(report["layer"]["spatial_reference"]["organization_code"], 3006)
            self.assertEqual(report["layer"]["beteckn_summary"]["non_empty_count"], 3)
            self.assertNotIn("object_ids", report)
            self.assertNotIn("features", report)


class SourceComparisonTests(unittest.TestCase):
    def test_matching_inventory_and_expected_fields(self):
        ids = [101, 102]
        inventory = summarize_object_ids(ids)
        fields = [{"name": field, "type": "TEXT"} for field in EXPECTED_FIELDS]
        rest = {
            "status": "complete",
            "inventory": {"count": 2, "sha256_sorted_object_ids": inventory["sha256_sorted_object_ids"]},
            "layer": {"field_names": EXPECTED_FIELDS},
        }
        zipped = {
            "status": "complete",
            "inventory": {"count": 2, "sha256_sorted_object_ids": inventory["sha256_sorted_object_ids"]},
            "layer": {"columns": fields},
        }
        comparison = compare_sources(rest, zipped)
        self.assertEqual(comparison["status"], "match")
        self.assertTrue(comparison["object_id_count_and_hash_match"])
        self.assertEqual(comparison["missing_expected_fields"], [])

    def test_inventory_mismatch_is_not_a_match(self):
        rest_ids = summarize_object_ids([101, 102])
        zip_ids = summarize_object_ids([101, 103])
        rest = {
            "status": "complete",
            "inventory": {"count": 2, "sha256_sorted_object_ids": rest_ids["sha256_sorted_object_ids"]},
            "layer": {"field_names": EXPECTED_FIELDS},
        }
        zipped = {
            "status": "complete",
            "inventory": {"count": 2, "sha256_sorted_object_ids": zip_ids["sha256_sorted_object_ids"]},
            "layer": {"columns": [{"name": field, "type": "TEXT"} for field in EXPECTED_FIELDS]},
        }
        self.assertEqual(compare_sources(rest, zipped)["status"], "mismatch")

    def test_missing_source_is_inconclusive(self):
        self.assertEqual(compare_sources(None, None)["status"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
