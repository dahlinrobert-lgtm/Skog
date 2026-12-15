"""Synthetic only; exact union gaps/overlaps and source-custody controls."""
import hashlib
import io
import zipfile
import importlib.util
import sqlite3
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HAS_SHAPELY = importlib.util.find_spec("shapely") is not None
if HAS_SHAPELY:
    from shapely.geometry import MultiPolygon, Polygon
    from shapely.wkb import dumps
    from scripts.lantmateriet_rike_coverage_qa import audit_coverage


def gpkg(geom):
    return b"GP" + bytes([0, 1]) + struct.pack("<i", 3006) + dumps(geom)


def one(x0, x1):
    return MultiPolygon([Polygon([(x0, 0), (x1, 0), (x1, 10), (x0, 10)])])


def make_fixture(path, *, kommun=None, lan=None, rike=None):
    data = {"kommun": kommun or [one(0, 10), one(10, 20)],
            "lan": lan or [one(0, 20)], "rike": rike or [one(0, 20)]}
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT)")
        db.execute("CREATE TABLE gpkg_contents (table_name TEXT, data_type TEXT, srs_id INTEGER)")
        db.execute("CREATE TABLE gpkg_geometry_columns (table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER)")
        for name, geometries in data.items():
            db.execute(f'CREATE TABLE "{name}" (fid INTEGER PRIMARY KEY, geometri BLOB)')
            db.execute("INSERT INTO gpkg_contents VALUES (?, 'features', 3006)", (name,))
            db.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geometri', 'MULTIPOLYGON', 3006)", (name,))
            db.executemany(f'INSERT INTO "{name}" (geometri) VALUES (?)', [(gpkg(g),) for g in geometries])


@unittest.skipUnless(HAS_SHAPELY, "optional GEOS topology dependency absent")
class CoverageTests(unittest.TestCase):
    def run_data(self, **kw):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path, **kw)
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            report = audit_coverage(path, expected_counts={"kommun": len(kw.get("kommun") or [0, 1]),
                                                         "lan": len(kw.get("lan") or [0]),
                                                         "rike": len(kw.get("rike") or [0])})
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)
            return report

    def test_union_failure_stage_is_sanitized(self):
        from shapely.errors import GEOSException
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts.lantmateriet_rike_coverage_qa import unary_union
        for index, name in enumerate(("kommun", "lan", "rike")):
            calls = iter(range(3))
            def fail_selected(geoms):
                if next(calls) == index:
                    raise GEOSException("PRIVATE_COORDINATES")
                return unary_union(geoms)
            with self.subTest(name=name), patch(
                "scripts.lantmateriet_rike_coverage_qa.unary_union", side_effect=fail_selected
            ):
                with self.assertRaises(CoverageComputationError) as err:
                    self.run_data()
                self.assertEqual(err.exception.stage, name + "_union")
                self.assertNotIn("PRIVATE", str(err.exception))

    def test_difference_failure_stage_is_sanitized(self):
        from shapely.errors import GEOSException
        from shapely.geometry.base import BaseGeometry
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        original = BaseGeometry.difference
        for index, name in enumerate(("kommun_uncovered", "kommun_excess",
                                      "lan_uncovered", "lan_excess",
                                      "rike_uncovered", "rike_excess")):
            calls = iter(range(6))
            def fail_selected(geom, other, *args, **kwargs):
                if next(calls) == index:
                    raise GEOSException("PRIVATE_COORDINATES")
                return original(geom, other, *args, **kwargs)
            with self.subTest(name=name), patch.object(BaseGeometry, "difference", fail_selected):
                with self.assertRaises(CoverageComputationError) as err:
                    self.run_data()
                self.assertEqual(err.exception.stage, name)
                self.assertNotIn("PRIVATE", str(err.exception))

    def test_stage_allowlist_rejects_arbitrary_text(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        self.assertEqual(CoverageComputationError("PRIVATE").stage, "unknown")

    def test_aggregate_metric_stage_allowlist(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        for stage in ("kommun_metrics_nonfinite",
                      "kommun_metrics_negative_geometry",
                      "kommun_metrics_negative_aggregate"):
            self.assertEqual(CoverageComputationError(stage).stage, stage)
        self.assertEqual(CoverageComputationError("PRIVATE_GEOMETRY").stage, "unknown")

    def test_negative_aggregate_magnitude_buckets_are_bounded(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts import lantmateriet_rike_coverage_qa as coverage
        from shapely.geometry.base import BaseGeometry
        original_union = coverage.unary_union
        original_area = BaseGeometry.area

        for delta, expected in ((0.5, "under_1_m2"), (8.0, "1_to_100_m2"),
                                (800.0, "100_to_10000_m2"),
                                (18_000.0, "at_least_10000_m2"),
                                (1.0, "1_to_100_m2"),
                                (100.0, "100_to_10000_m2"),
                                (10_000.0, "at_least_10000_m2")):
            unions = []
            def capture_union(geoms):
                result = original_union(geoms)
                unions.append(result)
                return result
            def shifted_area(geom):
                value = original_area.fget(geom)
                return value + delta if unions and geom is unions[0] else value
            # Keep genuine GEOS geometry objects in both difference calls.
            # Inject only the municipal union's scalar area.
            with self.subTest(delta=delta), patch.object(
                coverage, "unary_union", side_effect=capture_union
            ), patch.object(BaseGeometry, "area", property(shifted_area)):
                if delta < 1:
                    # Only sub-1m² negative arithmetic + independently
                    # confirmed zero GEOS intersections + complete cross-layer
                    # differences may continue, with an explicit audit flag.
                    report = self.run_data()
                    self.assertEqual(report["status"], "complete_coverage_qa")
                    self.assertTrue(report["layers"][0]["negative_sum_verified_geometrically"])
                    self.assertEqual(report["layers"][0]["within_layer_overlap_m2"], 0)
                    self.assertFalse(report["layers"][1]["negative_sum_verified_geometrically"])
                else:
                    with self.assertRaises(CoverageComputationError) as err:
                        self.run_data()
                    self.assertEqual(err.exception.stage, "kommun_metrics_negative_aggregate")
                    self.assertEqual(err.exception.aggregate_magnitude_band, expected)
                    self.assertEqual(err.exception.independent_sum_verdict, "still_negative")
                    self.assertEqual(err.exception.direct_overlap_verdict, "no_positive_area")
                    self.assertEqual(err.exception.cross_layer_difference_verdict,
                                     "all_within_1_m2")

    def test_direct_pairwise_overlap_diagnostic_is_geometric(self):
        from scripts.lantmateriet_rike_coverage_qa import _direct_pairwise_overlap_verdict
        with self.subTest("touching"):
            self.assertEqual(_direct_pairwise_overlap_verdict(
                [one(0, 10), one(10, 20)]
            ), "no_positive_area")
        with self.subTest("small overlap"):
            self.assertEqual(_direct_pairwise_overlap_verdict(
                [one(0, 10), one(9.95, 20)]
            ), "positive_under_1_m2")
        with self.subTest("large overlap"):
            self.assertEqual(_direct_pairwise_overlap_verdict(
                [one(0, 10), one(9, 20)]
            ), "positive_at_least_1_m2")

    def test_direct_pairwise_overlap_incomplete_is_never_zero(self):
        from scripts.lantmateriet_rike_coverage_qa import _direct_pairwise_overlap_verdict
        from shapely.errors import GEOSException
        from shapely.geometry.base import BaseGeometry
        original = BaseGeometry.intersection
        def broken(*args, **kwargs):
            raise GEOSException("PRIVATE_COORDINATES")
        with patch.object(BaseGeometry, "intersection", broken):
            self.assertEqual(_direct_pairwise_overlap_verdict(
                [one(0, 10), one(9, 20)]
            ), "incomplete")

    def test_post_failure_cross_layer_symmetric_difference(self):
        from scripts.lantmateriet_rike_coverage_qa import _cross_layer_difference_verdict
        good = one(0, 20)
        self.assertEqual(_cross_layer_difference_verdict(
            {"kommun": good, "lan": good, "rike": good}
        ), "all_within_1_m2")
        self.assertEqual(_cross_layer_difference_verdict(
            {"kommun": one(0, 19), "lan": good, "rike": good}
        ), "difference_over_1_m2")
        self.assertEqual(_cross_layer_difference_verdict(
            {"kommun": one(0, 21), "lan": good, "rike": good}
        ), "difference_over_1_m2")
        self.assertEqual(_cross_layer_difference_verdict(
            {"kommun": good, "lan": one(0, 19), "rike": good}
        ), "difference_over_1_m2")
        self.assertEqual(_cross_layer_difference_verdict(
            {"kommun": good, "lan": good}
        ), "incomplete")

    def test_post_failure_cross_layer_geos_failure_stays_incomplete(self):
        from scripts.lantmateriet_rike_coverage_qa import _cross_layer_difference_verdict
        from shapely.errors import GEOSException
        from shapely.geometry.base import BaseGeometry
        with patch.object(BaseGeometry, "difference",
                          side_effect=GEOSException("PRIVATE_SOURCE_URL")):
            value = _cross_layer_difference_verdict(
                {"kommun": one(0, 20), "lan": one(0, 20),
                 "rike": one(0, 20)}
            )
        self.assertEqual(value, "incomplete")

    def test_sub_1m2_negative_with_true_overlap_still_fails_closed(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts import lantmateriet_rike_coverage_qa as coverage
        from shapely.geometry.base import BaseGeometry
        original_union = coverage.unary_union
        original_area = BaseGeometry.area
        # The source shapes genuinely overlap by 0.5 m²; the injected
        # scalar +0.75 m² makes the arithmetic difference negative.
        unions = []
        def capture_union(geoms):
            result = original_union(geoms)
            unions.append(result)
            return result
        def shifted_area(geom):
            value = original_area.fget(geom)
            return value + 0.75 if unions and geom is unions[0] else value
        with patch.object(coverage, "unary_union", side_effect=capture_union), \
             patch.object(BaseGeometry, "area", property(shifted_area)):
            with self.assertRaises(CoverageComputationError) as err:
                self.run_data(kommun=[one(0, 10), one(9.95, 20)])
        self.assertEqual(err.exception.aggregate_magnitude_band, "under_1_m2")
        self.assertEqual(err.exception.direct_overlap_verdict, "positive_under_1_m2")

    def test_sub_1m2_negative_with_missing_coverage_still_fails_closed(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts import lantmateriet_rike_coverage_qa as coverage
        from shapely.geometry.base import BaseGeometry
        original_union = coverage.unary_union
        original_area = BaseGeometry.area
        unions = []
        def capture_union(geoms):
            result = original_union(geoms)
            unions.append(result)
            return result
        def shifted_area(geom):
            value = original_area.fget(geom)
            return value + 0.5 if unions and geom is unions[0] else value
        with patch.object(coverage, "unary_union", side_effect=capture_union), \
             patch.object(BaseGeometry, "area", property(shifted_area)):
            with self.assertRaises(CoverageComputationError) as err:
                self.run_data(kommun=[one(0, 9), one(10, 20)])
        self.assertEqual(err.exception.aggregate_magnitude_band, "under_1_m2")
        self.assertEqual(err.exception.direct_overlap_verdict, "no_positive_area")
        self.assertEqual(err.exception.cross_layer_difference_verdict, "difference_over_1_m2")

    def test_sub_1m2_negative_with_incomplete_overlap_still_fails_closed(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts import lantmateriet_rike_coverage_qa as coverage
        from shapely.geometry.base import BaseGeometry
        original_union = coverage.unary_union
        original_area = BaseGeometry.area
        unions = []
        def capture_union(geoms):
            result = original_union(geoms)
            unions.append(result)
            return result
        def shifted_area(geom):
            value = original_area.fget(geom)
            return value + 0.5 if unions and geom is unions[0] else value
        with patch.object(coverage, "unary_union", side_effect=capture_union), \
             patch.object(BaseGeometry, "area", property(shifted_area)), \
             patch.object(coverage, "_direct_pairwise_overlap_verdict",
                          return_value="incomplete"):
            with self.assertRaises(CoverageComputationError) as err:
                self.run_data()
        self.assertEqual(err.exception.direct_overlap_verdict, "incomplete")

    def test_sub_1m2_negative_with_incomplete_cross_layer_still_fails_closed(self):
        from scripts.validate_lantmateriet_rike_zip import CoverageComputationError
        from scripts import lantmateriet_rike_coverage_qa as coverage
        from shapely.geometry.base import BaseGeometry
        original_union = coverage.unary_union
        original_area = BaseGeometry.area
        unions = []
        def capture_union(geoms):
            result = original_union(geoms)
            unions.append(result)
            return result
        def shifted_area(geom):
            value = original_area.fget(geom)
            return value + 0.5 if unions and geom is unions[0] else value
        with patch.object(coverage, "unary_union", side_effect=capture_union), \
             patch.object(BaseGeometry, "area", property(shifted_area)), \
             patch.object(coverage, "_cross_layer_difference_verdict",
                          return_value="incomplete"):
            with self.assertRaises(CoverageComputationError) as err:
                self.run_data()
        self.assertEqual(err.exception.direct_overlap_verdict, "no_positive_area")
        self.assertEqual(err.exception.cross_layer_difference_verdict, "incomplete")

    def test_exact_tiling_has_zero_difference(self):
        r = self.run_data()
        self.assertEqual(r["status"], "complete_coverage_qa")
        self.assertTrue(all(x["within_tolerance"] for x in r["layers"]))
        self.assertTrue(r["cross_layer_coverage_checked"])
        self.assertTrue(all(not row["negative_sum_verified_geometrically"]
                            for row in r["layers"]))
        self.assertFalse(r["land_boundary_verified"])
        self.assertFalse(r["water_exclusion_verified"])
        self.assertFalse(r["coordinates_or_feature_ids_exposed"])

    def test_equal_sum_area_but_internal_gap_and_overlap_is_detected(self):
        r = self.run_data(kommun=[one(0, 9), one(8, 18), one(19, 20)])
        self.assertEqual(r["status"], "requires_review")
        self.assertGreater(r["layers"][0]["within_layer_overlap_m2"], 0)
        self.assertGreater(r["layers"][0]["uncovered_vs_rike_m2"], 0)

    def test_missing_coverage(self):
        r = self.run_data(kommun=[one(0, 9), one(10, 20)])
        self.assertEqual(r["status"], "requires_review")
        self.assertGreater(r["layers"][0]["uncovered_vs_rike_m2"], 0)

    def test_outside_rike(self):
        r = self.run_data(kommun=[one(0, 10), one(10, 21)])
        self.assertEqual(r["status"], "requires_review")
        self.assertGreater(r["layers"][0]["outside_rike_m2"], 0)

    def test_changed_reviewed_count_is_denied(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path)
            with self.assertRaisesRegex(ValueError, "Reviewed feature count changed"):
                audit_coverage(path)

    def test_invalid_source_shape_is_denied(self):
        crossing = MultiPolygon([Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path, rike=[crossing])
            with self.assertRaisesRegex(ValueError, "Geometry invalid"):
                audit_coverage(path, expected_counts={"kommun": 2, "lan": 1, "rike": 1})

    def test_incomplete_overlay_is_sanitized_by_zip_validator(self):
        from scripts.validate_lantmateriet_rike_zip import (
            CoverageComputationError, inspect_archive,
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            make_fixture(path)
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("source.gpkg", path.read_bytes())
            zip_data = buffer.getvalue()
            archive = Path(temp) / "candidate.zip"
            archive.write_bytes(zip_data)
            with patch("scripts.lantmateriet_rike_geometry_census.audit_headers",
                       return_value={"status": "complete_header_census"}), \
                    patch("scripts.lantmateriet_rike_topology_qa.audit_topology",
                          return_value={"status": "complete_topology_qa"}), \
                    patch("scripts.lantmateriet_rike_coverage_qa.audit_coverage",
                          side_effect=ValueError("PRIVATE_GEOMETRY_OR_SOURCE_URL")):
                with self.assertRaises(CoverageComputationError) as err:
                    inspect_archive(
                        archive, expected_bytes=len(zip_data),
                        expected_sha256=hashlib.sha256(zip_data).hexdigest(),
                        geometry_census=True, topology_qa=True, coverage_qa=True,
                    )
            self.assertNotIn("PRIVATE_GEOMETRY_OR_SOURCE_URL", str(err.exception))


if __name__ == "__main__":
    unittest.main()
