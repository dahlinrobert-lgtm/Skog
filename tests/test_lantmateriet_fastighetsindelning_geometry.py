from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import LineString, Polygon
from shapely import to_wkb

from scripts.validate_lantmateriet_fastighetsindelning_gpkg import DEFAULT_SCHEMA

from scripts.audit_lantmateriet_fastighetsindelning_geometry import (
    audit_geopackage,
    classify_polygon_pair,
    decode_gpkg_geometry,
)


def gpkg_blob(geometry, envelope_code=0):
    """Build a minimal GeoPackage geometry header plus WKB for tests."""
    flags = 1 | (envelope_code << 1)
    envelope = b"\x00" * (8 * {0: 0, 1: 4, 2: 6, 3: 6, 4: 8}[envelope_code])
    return b"GP" + bytes((0, flags)) + (3006).to_bytes(4, "little", signed=True) + envelope + to_wkb(geometry)


class LantmaterietGeometryQaTests(unittest.TestCase):
    def test_decodes_polygon_without_envelope(self):
        polygon = Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
        decoded = decode_gpkg_geometry(gpkg_blob(polygon))
        self.assertEqual(decoded.geom_type, "Polygon")
        self.assertTrue(decoded.equals(polygon))

    def test_decodes_polygon_with_xy_envelope(self):
        polygon = Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
        decoded = decode_gpkg_geometry(gpkg_blob(polygon, envelope_code=1))
        self.assertTrue(decoded.equals(polygon))

    def test_rejects_bad_header(self):
        with self.assertRaisesRegex(ValueError, "header"):
            decode_gpkg_geometry(b"not gpkg")

    def test_rejects_empty_flag(self):
        blob = bytearray(gpkg_blob(LineString([(0, 0), (1, 1)])))
        blob[3] |= 0x10
        with self.assertRaisesRegex(ValueError, "marked empty"):
            decode_gpkg_geometry(blob)

    def test_fishery_overlap_is_not_conventional_parcel_overlap(self):
        self.assertEqual(
            classify_polygon_pair("fiskelott", "fastighetsområde"),
            "fishery_involved",
        )

    def test_3d_overlap_is_separated(self):
        self.assertEqual(
            classify_polygon_pair("ägarlägenhet", "fastighetsområde"),
            "3d_involved",
        )

    def test_outrett_relation_takes_precedence(self):
        self.assertEqual(
            classify_polygon_pair("fiskesamfällighet", "fastighetsområde", True, False),
            "outrett_involved",
        )

    def test_conventional_2d_pair_is_diagnostic_group(self):
        self.assertEqual(
            classify_polygon_pair("fastighetsområde", "samfällighetsområde"),
            "conventional_2d_only",
        )


    def test_full_geopackage_audit_reports_semantic_groups_and_line_simplicity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            gpkg = Path(temp_dir) / "sample.gpkg"
            schema = json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))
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
            for name, layer in schema["expected_layers"].items():
                columns = []
                for column_name, sqlite_type in layer["columns"]:
                    if column_name == "fid":
                        columns.append('"fid" INTEGER PRIMARY KEY')
                    else:
                        columns.append(f'"{column_name}" {sqlite_type}')
                connection.execute(f'CREATE TABLE "{name}" ({", ".join(columns)})')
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

            polygons = [
                (1, "A", "fastighetsområde", "r-A",
                 Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])),
                (2, "B", "fastighetsområde", "r-B",
                 Polygon([(1, 1), (3, 1), (3, 3), (1, 3), (1, 1)])),
                (3, "C", "fiskelott", "r-C",
                 Polygon([(0.5, 0.5), (1.5, 0.5), (1.5, 1.5), (0.5, 1.5), (0.5, 0.5)])),
                (4, "OUT", "fastighetsområde", None,
                 Polygon([(4, 0), (5, 0), (5, 1), (4, 1), (4, 0)])),
            ]
            for fid, identity, object_type, reference, geometry in polygons:
                connection.execute(
                    """
                    INSERT INTO registerenhetsomradesyta
                    (fid, geom, objektidentitet, registerenhetsreferens, objekttyp)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (fid, sqlite3.Binary(gpkg_blob(geometry)), identity, reference, object_type),
                )
            connection.execute(
                """
                INSERT INTO outrettomradesinformation
                (fid, omradesreferens, lanskod, kommunkod, trakt, lopnummer, typ,
                 registerenhetsomradesytaid)
                VALUES (1, 'OUT', '25', '2580', 'TEST', 1, 'outrett område', 4)
                """
            )
            crossed_line = LineString([(0, 0), (2, 2), (0, 2), (2, 0)])
            connection.execute(
                """
                INSERT INTO registerenhetsomradeslinje
                (fid, geom, objektidentitet, registerenhetsreferens, objekttyp)
                VALUES (1, ?, 'LINE-1', 'REF-1', 'samfällighetsområde')
                """,
                (sqlite3.Binary(gpkg_blob(crossed_line)),),
            )
            connection.commit()
            connection.close()

            report = audit_geopackage(gpkg)

        self.assertTrue(report["geometry_audit_read_only"])
        self.assertFalse(report["source_geometry_modified"])
        self.assertEqual(report["layers"]["registerenhetsomradeslinje"]["non_simple_line_count"], 1)
        self.assertEqual(report["outrett_semantic_relation"]["orphan_omradesreferens"], 0)
        groups = report["polygon_overlaps"]["registerenhetsomradesyta"]["by_semantic_group"]
        self.assertEqual(groups["conventional_2d_only"], 1)
        self.assertEqual(groups["fishery_involved"], 2)
        overlap_report = report["polygon_overlaps"]["registerenhetsomradesyta"]
        self.assertEqual(overlap_report["candidate_pairs"], 3)
        self.assertEqual(overlap_report["positive_area_pairs"], 3)
        self.assertEqual(overlap_report["equal_geometry_pairs"], 0)


if __name__ == "__main__":
    unittest.main()
