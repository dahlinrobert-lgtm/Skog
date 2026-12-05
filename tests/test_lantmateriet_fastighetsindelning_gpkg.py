from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.validate_lantmateriet_fastighetsindelning_gpkg import (
    DEFAULT_SCHEMA,
    validate_archive,
)


class LantmaterietGeoPackageValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.schema = json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def build_archive(self, *, orphan_relation=False, schema_drift=False, extra_gpkg=False, fishery_without_relation=False):
        gpkg = self.root / "sample.gpkg"
        connection = sqlite3.connect(gpkg)
        connection.executescript(
            """
            CREATE TABLE gpkg_contents (
              table_name TEXT PRIMARY KEY, data_type TEXT NOT NULL, srs_id INTEGER
            );
            CREATE TABLE gpkg_geometry_columns (
              table_name TEXT NOT NULL, column_name TEXT NOT NULL,
              geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL,
              z TINYINT NOT NULL, m TINYINT NOT NULL
            );
            """
        )
        for name, layer in self.schema["expected_layers"].items():
            columns = []
            for column_name, sqlite_type in layer["columns"]:
                if column_name == "fid":
                    columns.append('"fid" INTEGER PRIMARY KEY')
                else:
                    columns.append(f'"{column_name}" {sqlite_type}')
            if schema_drift and name == "granspunkt":
                columns.append('"unexpected_column" TEXT')
            connection.execute(
                f'CREATE TABLE "{name}" ({", ".join(columns)})'
            )
            connection.execute(
                "INSERT INTO gpkg_contents(table_name,data_type,srs_id) VALUES(?,?,?)",
                (name, layer["data_type"], layer["srs_id"]),
            )
            if layer["geometry_type"]:
                connection.execute(
                    """
                    INSERT INTO gpkg_geometry_columns
                    (table_name,column_name,geometry_type_name,srs_id,z,m)
                    VALUES(?,?,?,?,0,0)
                    """,
                    (name, "geom", layer["geometry_type"], layer["srs_id"]),
                )

        # A synthetic polygon and its explicit outrett metadata relation.
        connection.execute(
            """
            INSERT INTO registerenhetsomradesyta
            (fid, geom, objektidentitet, registerenhetsreferens, objekttyp)
            VALUES (1, ?, 'synthetic-feature', NULL, 'outrett fastighetsområde')
            """,
            (sqlite3.Binary(b"synthetic-geometry"),),
        )
        if fishery_without_relation:
            connection.execute(
                """
                INSERT INTO registerenhetsomradesyta
                (fid, geom, objektidentitet, registerenhetsreferens, objekttyp)
                VALUES (2, ?, 'synthetic-fishery', NULL, 'fiskesamfällighet')
                """,
                (sqlite3.Binary(b"synthetic-fishery-geometry"),),
            )
        connection.execute(
            """
            INSERT INTO outrettomradesinformation
            (fid, omradesreferens, lanskod, kommunkod, trakt, lopnummer, typ,
             registerenhetsomradesytaid)
            VALUES (1, 'synthetic-area', '25', '2580', 'TEST', 1,
                    'outrett område', ?)
            """,
            (999 if orphan_relation else 1,),
        )
        connection.commit()
        connection.close()

        archive = self.root / "delivery.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
            zipped.write(gpkg, "delivery.gpkg")
            if extra_gpkg:
                zipped.writestr("second.gpkg", b"not-a-real-geopackage")
        return archive

    def test_valid_package_passes_and_empty_layers_are_allowed(self):
        archive = self.build_archive()
        result = validate_archive(archive)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["layer_count"], 7)
        self.assertEqual(result["total_layer_rows"], 2)
        self.assertEqual(result["outrett_relation"]["info_count"], 1)
        self.assertEqual(result["outrett_relation"]["outrett_polygon_count"], 1)
        self.assertEqual(result["outrett_relation"]["null_reference_polygon_count"], 1)
        self.assertFalse(result["geometry_validity_checked"])
        self.assertFalse(result["import_performed"])
        self.assertFalse(result["publication_performed"])
        self.assertEqual(result["layers"]["granspunkt"]["feature_count"], 0)

    def test_unlinked_outrett_polygon_fails_closed(self):
        archive = self.build_archive(orphan_relation=False)
        # Add an unlinked outrett polygon to the synthetic GeoPackage.
        with zipfile.ZipFile(archive, "r") as source:
            gpkg_bytes = source.read("delivery.gpkg")
        gpkg = self.root / "unlinked.gpkg"
        gpkg.write_bytes(gpkg_bytes)
        connection = sqlite3.connect(gpkg)
        connection.execute(
            """
            INSERT INTO registerenhetsomradesyta
            (fid, geom, objektidentitet, registerenhetsreferens, objekttyp)
            VALUES (2, ?, 'unlinked-outrett', NULL, 'outrett samfällighetsområde')
            """,
            (sqlite3.Binary(b"unlinked-geometry"),),
        )
        connection.commit()
        connection.close()
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as target:
            target.write(gpkg, "delivery.gpkg")
        with self.assertRaisesRegex(ValueError, "outrett polygon"):
            validate_archive(archive)

    def test_orphan_outrett_relation_fails_closed(self):
        archive = self.build_archive(orphan_relation=True)
        with self.assertRaisesRegex(ValueError, "orphan polygon"):
            validate_archive(archive)

    def test_non_outrett_null_reference_polygon_does_not_require_outrett_relation(self):
        archive = self.build_archive(fishery_without_relation=True)
        result = validate_archive(archive)
        self.assertEqual(result["status"], "complete")
        relation = result["outrett_relation"]
        self.assertEqual(relation["outrett_polygon_count"], 1)
        self.assertEqual(relation["null_reference_polygon_count"], 2)
        self.assertEqual(relation["unlinked_outrett_polygon_count"], 0)

    def test_schema_drift_fails_closed(self):
        archive = self.build_archive(schema_drift=True)
        with self.assertRaisesRegex(ValueError, "column names/order/types"):
            validate_archive(archive)

    def test_multiple_geopackage_members_fail_closed(self):
        archive = self.build_archive(extra_gpkg=True)
        with self.assertRaisesRegex(ValueError, "exactly one GeoPackage"):
            validate_archive(archive)

    def test_invalid_zip_fails_closed(self):
        archive = self.root / "broken.zip"
        archive.write_bytes(b"not a zip")
        with self.assertRaisesRegex(ValueError, "invalid ZIP"):
            validate_archive(archive)


if __name__ == "__main__":
    unittest.main()
