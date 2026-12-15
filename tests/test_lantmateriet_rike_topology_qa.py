"""Offline synthetic topology tests; no source files, requests or external data."""
import hashlib
import importlib.util
import sqlite3
import struct
import tempfile
import unittest
from pathlib import Path

SHAPELY_AVAILABLE = importlib.util.find_spec("shapely") is not None
if SHAPELY_AVAILABLE:
    from shapely.geometry import MultiPolygon, Polygon
    from shapely.wkb import dumps
    from scripts.lantmateriet_rike_topology_qa import audit_topology


def gpkg_blob(geom):
    return b"GP" + bytes([0, 1]) + struct.pack("<i", 3006) + dumps(geom)


def polygon_with_hole():
    return MultiPolygon([Polygon(
        [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)],
        [[(2, 2), (2, 3), (3, 3), (3, 2), (2, 2)]],
    )])


def make_fixture(path, *, rike_blob=None, mutate=None):
    standard = gpkg_blob(polygon_with_hole())
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT)")
        db.execute("CREATE TABLE gpkg_contents (table_name TEXT, data_type TEXT, srs_id INTEGER)")
        db.execute("CREATE TABLE gpkg_geometry_columns (table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER)")
        for name in ("kommun", "lan", "rike"):
            db.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY, geometri BLOB)')
            db.execute("INSERT INTO gpkg_contents VALUES (?, 'features', 3006)", (name,))
            db.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geometri', 'MULTIPOLYGON', 3006)", (name,))
            db.execute(f'INSERT INTO "{name}" (geometri) VALUES (?)', (
                rike_blob if name == "rike" and rike_blob is not None else standard,
            ))
        if mutate:
            mutate(db)


@unittest.skipUnless(SHAPELY_AVAILABLE, "optional GEOS topology dependency not installed")
class TopologyQATests(unittest.TestCase):
    def run_fixture(self, *, bad=None, mutate=None, expected=None):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path, rike_blob=bad, mutate=mutate)
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            report = audit_topology(
                path, expected_counts=expected if expected is not None else
                {"kommun": 1, "lan": 1, "rike": 1},
            )
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)
            return report

    def test_valid_multipolygons_and_holes(self):
        r = self.run_fixture()
        self.assertEqual(r["status"], "complete_topology_qa")
        self.assertEqual(r["total_features"], 3)
        self.assertEqual(r["topology_anomaly_count"], 0)
        self.assertEqual(r["layers"][-1]["valid_interior_rings"], 1)
        self.assertEqual(r["layers"][-1]["valid_polygon_components"], 1)
        self.assertFalse(r["land_boundary_verified"])
        self.assertFalse(r["cross_layer_coverage_checked"])
        self.assertFalse(r["coordinates_or_feature_ids_exposed"])
        self.assertFalse(r["geometry_repaired"])

    def test_invalid_self_crossing_polygon_is_not_fixed(self):
        crossing = Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
        r = self.run_fixture(bad=gpkg_blob(MultiPolygon([crossing])))
        self.assertEqual(r["status"], "requires_review")
        self.assertEqual(r["layers"][-1]["invalid_topology"], 1)
        self.assertEqual(r["layers"][-1]["valid"], 0)

    def test_corrupt_wkb_is_counted(self):
        r = self.run_fixture(bad=b"GP" + bytes([0, 1]) + struct.pack("<i", 3006) + b"bad")
        self.assertEqual(r["layers"][-1]["invalid_header"], 1)

    def test_header_valid_but_wkb_corrupt(self):
        r = self.run_fixture(bad=b"GP" + bytes([0, 1]) + struct.pack("<i", 3006) +
                             bytes([1, 6, 0, 0, 0, 255]))
        self.assertEqual(r["layers"][-1]["invalid_wkb"], 1)

    def test_unexpected_wkb_geometry_type(self):
        r = self.run_fixture(bad=gpkg_blob(Polygon([(0, 0), (1, 0), (0, 1)])))
        self.assertEqual(r["layers"][-1]["invalid_header"], 1)

    def test_missing_geometry_is_review_required(self):
        r = self.run_fixture(mutate=lambda db: db.execute("UPDATE rike SET geometri=NULL"))
        self.assertEqual(r["layers"][-1]["invalid_header"], 1)

    def test_counts_changed_without_any_topology_error(self):
        r = self.run_fixture(expected={"kommun": 290, "lan": 21, "rike": 1})
        self.assertEqual(r["topology_anomaly_count"], 0)
        self.assertFalse(r["reviewed_feature_counts_match"])
        self.assertEqual(r["status"], "requires_review")

    def test_unreviewed_layer_is_denied(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path)
            with sqlite3.connect(path) as db:
                db.execute("UPDATE gpkg_geometry_columns SET table_name='unreviewed' WHERE table_name='rike'")
            with self.assertRaisesRegex(ValueError, "Unreviewed GeoPackage layers"):
                audit_topology(path)

    def test_invalid_expected_counts_denied(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path)
            with self.assertRaisesRegex(ValueError, "Invalid expected"):
                audit_topology(path, expected_counts={"kommun": True, "lan": 1, "rike": 1})


if __name__ == "__main__":
    unittest.main()
