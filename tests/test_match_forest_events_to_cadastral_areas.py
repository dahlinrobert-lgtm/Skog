from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import Polygon

from scripts.match_forest_events_to_cadastral_areas import (
    ParcelArchiveReadError,
    ParcelReadError,
    match_event_features,
    read_parcels_from_archive,
    read_parcels_from_geopackage,
    resolve_package_municipality_code,
    semantic_exclusion,
)


def polygon(x1, y1, x2, y2):
    return Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)])


def parcel(fid, geometry, reference="ref-1", object_type="fastighetsområde", identity=None, **extra):
    item = {
        "geometry": geometry,
        "registerenhetsreferens": reference,
        "objekttyp": object_type,
        "objektidentitet": identity or f"feature-{fid}",
        "source_attributes": {"trakt": "Gräsmyr", "block": "3", "enhet": 22},
        "source": {"package_municipality_code": "2580", "archive_sha256": "A" * 64,
                   "layer": "registerenhetsomradesyta", "fid": fid},
    }
    item.update(extra)
    item["exclusion_class"] = semantic_exclusion(item)
    return item


def event(geometry, event_id="event-1"):
    return {"type": "Feature", "id": event_id, "properties": {}, "geometry": geometry.__geo_interface__}


class ForestEventCadastralMatcherTests(unittest.TestCase):
    def test_archive_validation_failure_reports_safe_subphase(self):
        with patch(
            "scripts.match_forest_events_to_cadastral_areas.validate_archive",
            side_effect=RuntimeError("private validation detail"),
        ):
            with self.assertRaises(ParcelArchiveReadError) as caught:
                read_parcels_from_archive("/tmp/2580.zip", package_code="2580")
        self.assertEqual(caught.exception.stage, "validate_archive")
        self.assertEqual(caught.exception.error_type, "RuntimeError")
        self.assertNotIn("private validation detail", str(caught.exception))

    def test_archive_open_failure_reports_safe_subphase(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            archive = Path(temp_dir) / "2580.zip"
            archive.write_bytes(b"not a zip archive")
            with patch(
                "scripts.match_forest_events_to_cadastral_areas.validate_archive",
                return_value={"status": "complete"},
            ):
                with self.assertRaises(ParcelArchiveReadError) as caught:
                    read_parcels_from_archive(archive, package_code="2580")
        self.assertEqual(caught.exception.stage, "open_zip_archive")
        self.assertEqual(caught.exception.error_type, "BadZipFile")

    def test_archive_without_geopackage_reports_member_selection_failure(self):
        import zipfile
        with tempfile.TemporaryDirectory() as temp_dir:
            archive = Path(temp_dir) / "2580.zip"
            with zipfile.ZipFile(archive, "w") as zipped:
                zipped.writestr("readme.txt", "synthetic fixture")
            with patch(
                "scripts.match_forest_events_to_cadastral_areas.validate_archive",
                return_value={"status": "complete"},
            ):
                with self.assertRaises(ParcelArchiveReadError) as caught:
                    read_parcels_from_archive(archive, package_code="2580")
        self.assertEqual(caught.exception.stage, "select_geopackage_member")
        self.assertEqual(caught.exception.error_type, "ValueError")

    def test_geopackage_reader_reports_geometry_decode_subphase_without_message(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            gpkg = Path(temp_dir) / "fixture.gpkg"
            connection = sqlite3.connect(gpkg)
            connection.executescript("""
                CREATE TABLE outrettomradesinformation (omradesreferens TEXT);
                CREATE TABLE registerenhetsomradesyta (
                    fid INTEGER, geom BLOB, objektidentitet TEXT,
                    registerenhetsreferens TEXT, objekttyp TEXT
                );
                INSERT INTO registerenhetsomradesyta
                    VALUES (1, X'00', 'identity', 'reference', 'fastighetsområde');
            """)
            connection.close()
            with patch(
                "scripts.match_forest_events_to_cadastral_areas.decode_gpkg_geometry",
                side_effect=RuntimeError("must never appear in diagnostics"),
            ):
                with self.assertRaises(ParcelReadError) as caught:
                    read_parcels_from_geopackage(gpkg, "2580", "A" * 64)
            self.assertEqual(caught.exception.stage, "decode_area_geometry")
            self.assertEqual(caught.exception.error_type, "RuntimeError")
            self.assertNotIn("must never appear", str(caught.exception))

    def test_geopackage_reader_reports_outrett_relation_subphase(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            gpkg = Path(temp_dir) / "fixture.gpkg"
            connection = sqlite3.connect(gpkg)
            connection.execute("""
                CREATE TABLE registerenhetsomradesyta (
                    fid INTEGER, geom BLOB, objektidentitet TEXT,
                    registerenhetsreferens TEXT, objekttyp TEXT
                )
            """)
            connection.close()
            with self.assertRaises(ParcelReadError) as caught:
                read_parcels_from_geopackage(gpkg, "2580", "A" * 64)
            self.assertEqual(caught.exception.stage, "read_outrett_relation")
            self.assertEqual(caught.exception.error_type, "OperationalError")

    def test_temporary_download_filename_uses_explicit_stac_municipality(self):
        self.assertEqual(
            resolve_package_municipality_code("/tmp/2580.zip", package_code="2580"),
            "2580",
        )
        self.assertEqual(
            resolve_package_municipality_code("/tmp/fastighetsindelning_kn2582.zip"),
            "2582",
        )

    def test_temporary_download_filename_requires_explicit_municipality(self):
        with self.assertRaisesRegex(ValueError, "explicit four-digit"):
            resolve_package_municipality_code("/tmp/2580.zip")

    def test_canonical_filename_must_match_explicit_municipality(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            resolve_package_municipality_code(
                "/tmp/fastighetsindelning_kn2580.zip",
                package_code="2582",
            )

    def test_single_conventional_parcel_is_matched_with_exact_area_and_provenance(self):
        source = parcel(1, polygon(0, 0, 10, 10))
        original_wkb = source["geometry"].wkb
        report = match_event_features([event(polygon(2, 2, 6, 6))], [source], event_crs="EPSG:3006")
        result = report["results"][0]
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["matches"][0]["intersection_area_m2"], 16.0)
        self.assertEqual(result["matches"][0]["event_overlap_pct"], 100.0)
        self.assertEqual(result["matches"][0]["source"]["fid"], 1)
        self.assertEqual(result["matches"][0]["source_attributes"]["trakt"], "Gräsmyr")
        self.assertEqual(source["geometry"].wkb, original_wkb)
        self.assertTrue(report["read_only"])
        self.assertFalse(report["source_geometry_modified"])

    def test_multiple_area_features_of_same_property_remain_separate_but_one_property_candidate(self):
        parcels = [
            parcel(1, polygon(0, 0, 5, 10), reference="ref-A"),
            parcel(2, polygon(5, 0, 10, 10), reference="ref-A"),
        ]
        result = match_event_features(
            [event(polygon(2, 2, 8, 4))], parcels, event_crs="EPSG:3006"
        )["results"][0]
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["unique_property_reference_count"], 1)
        self.assertEqual(len(result["matches"]), 2)
        self.assertEqual(
            {item["registerenhetsreferens"] for item in result["matches"]},
            {"ref-A"},
        )
        self.assertEqual(
            {item["source"]["fid"] for item in result["matches"]},
            {1, 2},
        )
        self.assertEqual(len(result["property_candidates"]), 1)
        self.assertEqual(result["property_candidates"][0]["registerenhetsreferens"], "ref-A")
        self.assertEqual(result["property_candidates"][0]["area_feature_count"], 2)
        self.assertEqual(
            {item["source"]["fid"] for item in result["property_candidates"][0]["area_features"]},
            {1, 2},
        )

    def test_area_distribution_unions_overlapping_features_within_same_property(self):
        parcels = [
            parcel(1, polygon(0, 0, 6, 10), reference="ref-A"),
            parcel(2, polygon(4, 0, 10, 10), reference="ref-A"),
        ]
        result = match_event_features(
            [event(polygon(0, 0, 10, 10))], parcels, event_crs="EPSG:3006"
        )["results"][0]["area_distribution"]
        self.assertEqual(result["property_shares"][0]["unique_intersection_area_m2"], 100.0)
        self.assertEqual(result["property_shares"][0]["event_area_share_pct"], 100.0)
        self.assertEqual(result["eligible_candidate_union_share_pct"], 100.0)
        self.assertEqual(result["cross_reference_overlap_excess_area_m2"], 0.0)
        self.assertFalse(result["property_shares_may_sum_above_100_pct"])

    def test_area_distribution_reports_overlap_between_different_references_without_normalizing(self):
        parcels = [
            parcel(1, polygon(0, 0, 6, 10), reference="ref-A"),
            parcel(2, polygon(4, 0, 10, 10), reference="ref-B"),
        ]
        result = match_event_features(
            [event(polygon(0, 0, 10, 10))], parcels, event_crs="EPSG:3006"
        )["results"][0]["area_distribution"]
        shares = {row["registerenhetsreferens"]: row["event_area_share_pct"]
                  for row in result["property_shares"]}
        self.assertEqual(shares, {"ref-A": 60.0, "ref-B": 60.0})
        self.assertEqual(result["eligible_candidate_union_share_pct"], 100.0)
        self.assertEqual(result["cross_reference_overlap_excess_area_m2"], 20.0)
        self.assertTrue(result["property_shares_may_sum_above_100_pct"])
        self.assertFalse(result["is_probability_or_legal_allocation"])

    def test_area_distribution_reports_area_outside_eligible_candidates(self):
        parcels = [parcel(1, polygon(0, 0, 4, 10), reference="ref-A")]
        result = match_event_features(
            [event(polygon(0, 0, 10, 10))], parcels, event_crs="EPSG:3006"
        )["results"][0]["area_distribution"]
        self.assertEqual(result["property_shares"][0]["event_area_share_pct"], 40.0)
        self.assertEqual(result["outside_eligible_candidate_union_share_pct"], 60.0)

    def test_area_distribution_excludes_semantic_and_subthreshold_intersections_from_candidate_union(self):
        parcels = [
            parcel(1, polygon(0, 0, 4, 10), reference="ref-A"),
            parcel(2, polygon(4, 0, 7, 10), reference="fish", object_type="fiskelott"),
            parcel(3, polygon(7, 0, 7.0005, 10), reference="ref-B"),
        ]
        result = match_event_features(
            [event(polygon(0, 0, 10, 10))], parcels, event_crs="EPSG:3006",
            min_intersection_area_m2=0.01,
        )["results"][0]
        distribution = result["area_distribution"]
        self.assertEqual(result["status"], "matched")
        self.assertEqual(result["excluded_semantic_intersections"], {"fishery": 1})
        self.assertEqual(result["subthreshold_overlap_count"], 1)
        self.assertEqual(distribution["property_shares"][0]["registerenhetsreferens"], "ref-A")
        self.assertEqual(distribution["property_shares"][0]["event_area_share_pct"], 40.0)
        self.assertEqual(distribution["eligible_candidate_union_share_pct"], 40.0)
        self.assertEqual(distribution["outside_eligible_candidate_union_share_pct"], 60.0)

    def test_multiple_register_references_are_all_retained_for_review(self):
        parcels = [
            parcel(1, polygon(0, 0, 10, 10), reference="ref-A"),
            parcel(2, polygon(5, 0, 15, 10), reference="ref-B"),
        ]
        result = match_event_features(
            [event(polygon(6, 2, 8, 4))], parcels, event_crs="EPSG:3006"
        )["results"][0]
        self.assertEqual(result["status"], "multiple_matches_review")
        self.assertEqual(
            {item["registerenhetsreferens"] for item in result["matches"]},
            {"ref-A", "ref-B"},
        )

    def test_no_intersection_is_unmatched(self):
        result = match_event_features(
            [event(polygon(20, 20, 25, 25))],
            [parcel(1, polygon(0, 0, 10, 10))],
            event_crs="EPSG:3006",
        )["results"][0]
        self.assertEqual(result["status"], "unmatched")
        self.assertEqual(result["matches"], [])

    def test_boundary_touch_is_not_reported_as_positive_area_match(self):
        result = match_event_features(
            [event(polygon(10, 2, 12, 4))],
            [parcel(1, polygon(0, 0, 10, 10))],
            event_crs="EPSG:3006",
        )["results"][0]
        self.assertEqual(result["status"], "boundary_touch_only")
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["boundary_touch_count"], 1)

    def test_special_semantics_are_excluded_not_assigned(self):
        parcels = [
            parcel(1, polygon(0, 0, 10, 10), reference="fish", object_type="fiskelott"),
            parcel(2, polygon(0, 0, 10, 10), reference="shared", object_type="samfällighetsområde"),
            parcel(3, polygon(0, 0, 10, 10), reference=None, object_type="outrett fastighetsområde"),
        ]
        result = match_event_features(
            [event(polygon(2, 2, 4, 4))], parcels, event_crs="EPSG:3006"
        )["results"][0]
        self.assertEqual(result["status"], "unmatched")
        self.assertEqual(result["excluded_semantic_intersections"], {
            "fishery": 1, "outrett": 1, "shared_property": 1
        })

    def test_3d_features_are_excluded(self):
        self.assertEqual(
            semantic_exclusion(parcel(1, polygon(0, 0, 1, 1),
                                     reference="3d", object_type="ägarlägenhet")),
            "3d",
        )

    def test_invalid_event_geometry_fails_closed_without_repair(self):
        invalid = Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
        with self.assertRaisesRegex(ValueError, "invalid"):
            match_event_features(
                [event(invalid)], [parcel(1, polygon(0, 0, 10, 10))],
                event_crs="EPSG:3006",
            )

    def test_invalid_parcel_geometry_fails_closed_without_repair(self):
        invalid = Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
        with self.assertRaisesRegex(ValueError, "invalid"):
            match_event_features(
                [event(polygon(1, 1, 2, 2))], [parcel(1, invalid)],
                event_crs="EPSG:3006",
            )

    def test_area_threshold_is_explicit_and_configurable(self):
        result = match_event_features(
            [event(polygon(9.9, 0, 10.1, 1))],
            [parcel(1, polygon(0, 0, 10, 10))],
            event_crs="EPSG:3006",
            min_intersection_area_m2=0.2,
        )
        self.assertTrue(result["threshold_is_analysis_parameter_not_official_tolerance"])
        self.assertEqual(result["results"][0]["status"], "subthreshold_overlap_only")


    def test_multiple_references_keep_minor_positive_overlap_without_selecting_dominant_candidate(self):
        event_geometry = polygon(0, 0, 100, 100)
        parcels = [
            parcel(1, polygon(0, 0, 99.8, 100), reference="ref-dominant"),
            parcel(2, polygon(99.8, 0, 99.995, 100), reference="ref-secondary"),
            # 0.5 m² is below the proposed 1 m² presentation emphasis,
            # but above the 0.01 m² analysis threshold and must remain a candidate.
            parcel(3, polygon(99.995, 0, 100, 100), reference="ref-minor"),
        ]
        result = match_event_features(
            [event(event_geometry)], parcels, event_crs="EPSG:3006",
            min_intersection_area_m2=0.01,
        )["results"][0]

        self.assertEqual(result["status"], "multiple_matches_review")
        self.assertEqual(result["unique_property_reference_count"], 3)
        self.assertEqual(
            {item["registerenhetsreferens"] for item in result["matches"]},
            {"ref-dominant", "ref-secondary", "ref-minor"},
        )
        minor = next(
            item for item in result["matches"]
            if item["registerenhetsreferens"] == "ref-minor"
        )
        self.assertEqual(minor["intersection_area_m2"], 0.5)
        self.assertEqual(result["subthreshold_overlap_count"], 0)
        self.assertFalse(
            result["area_distribution"]["is_probability_or_legal_allocation"]
        )
        self.assertEqual(
            result["area_distribution"]["eligible_candidate_union_area_m2"],
            10000.0,
        )


if __name__ == "__main__":
    unittest.main()
