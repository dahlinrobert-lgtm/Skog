from __future__ import annotations

import unittest

from shapely.geometry import LineString, Polygon
from shapely import to_wkb

from scripts.audit_lantmateriet_fastighetsindelning_geometry import (
    classify_polygon_pair,
    decode_gpkg_geometry,
)


def gpkg_blob(geometry, envelope_code=0):
    """Build a minimal GeoPackage geometry header plus WKB for tests."""
    flags = (envelope_code << 1)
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


if __name__ == "__main__":
    unittest.main()
