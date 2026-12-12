from __future__ import annotations

import sqlite3
import tempfile
import unittest
import zipfile
from urllib.request import Request
from pathlib import Path

from scripts.download_skogsstyrelsen_harvest_backups import (
    BackupError,
    SameHostRedirectHandler,
    inspect_geopackage_zip,
)


def make_gpkg(path: Path, epsg: int = 3006) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.executescript(
            """
            CREATE TABLE gpkg_contents (
                table_name TEXT PRIMARY KEY,
                data_type TEXT NOT NULL,
                identifier TEXT,
                srs_id INTEGER,
                min_x REAL, min_y REAL, max_x REAL, max_y REAL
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
                srs_id INTEGER NOT NULL,
                organization TEXT NOT NULL,
                organization_coordsys_id INTEGER NOT NULL,
                definition TEXT NOT NULL,
                description TEXT
            );
            CREATE TABLE planned (
                fid INTEGER PRIMARY KEY,
                geom BLOB,
                OBJECTID INTEGER
            );
            """
        )
        connection.execute(
            "INSERT INTO gpkg_spatial_ref_sys VALUES (?, ?, ?, ?, ?, ?)",
            ("SWEREF99 TM", epsg, "EPSG", epsg, "undefined", "test fixture"),
        )
        connection.execute(
            "INSERT INTO gpkg_contents VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("planned", "features", "planned", epsg, 200000, 6100000, 900000, 7700000),
        )
        connection.execute(
            "INSERT INTO gpkg_geometry_columns VALUES (?, ?, ?, ?, ?, ?)",
            ("planned", "geom", "MULTIPOLYGON", epsg, 0, 0),
        )
        connection.execute("INSERT INTO planned (geom, OBJECTID) VALUES (NULL, 1)")
        connection.commit()
    finally:
        connection.close()


class HarvestBackupInspectionTests(unittest.TestCase):
    def make_zip(self, root: Path, epsg: int = 3006) -> Path:
        gpkg = root / "sample.gpkg"
        make_gpkg(gpkg, epsg)
        archive_path = root / "sample.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(gpkg, "sample.gpkg")
        return archive_path

    def test_valid_epsg_3006_geopackage_is_inspected_without_feature_values(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = self.make_zip(Path(temp))
            report = inspect_geopackage_zip(archive_path)
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["crs_validation"], "all_feature_layers_epsg_3006")
        self.assertEqual(report["feature_layers"][0]["feature_count"], 1)
        self.assertEqual(report["national_coverage_assessment"],
                         "not_proven_by_extent_or_feed_label_alone")
        self.assertNotIn("features", report)
        self.assertNotIn("object_ids", report)

    def test_non_3006_geopackage_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = self.make_zip(Path(temp), epsg=4326)
            with self.assertRaisesRegex(BackupError, "not_epsg_3006"):
                inspect_geopackage_zip(archive_path)

    def test_zip_without_geopackage_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "empty.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("readme.txt", "not a GeoPackage")
            with self.assertRaisesRegex(BackupError, "exactly_one_geopackage"):
                inspect_geopackage_zip(archive_path)

    def test_zip_path_traversal_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "unsafe.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("../escape.gpkg", b"not a database")
            with self.assertRaisesRegex(BackupError, "unsafe_path"):
                inspect_geopackage_zip(archive_path)

    def test_same_host_relative_redirect_is_allowed(self):
        request = Request("https://geodpags.skogsstyrelsen.se/geodataport/data/source.zip")
        redirected = SameHostRedirectHandler().redirect_request(
            request, None, 302, "Found", {}, "../data/next.zip"
        )
        self.assertEqual(
            redirected.full_url,
            "https://geodpags.skogsstyrelsen.se/geodataport/data/next.zip",
        )

    def test_external_redirect_is_rejected(self):
        request = Request("https://geodpags.skogsstyrelsen.se/geodataport/data/source.zip")
        with self.assertRaisesRegex(BackupError, "redirect_outside_approved_host"):
            SameHostRedirectHandler().redirect_request(
                request, None, 302, "Found", {}, "https://example.com/next.zip"
            )


if __name__ == "__main__":
    unittest.main()
