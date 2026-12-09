from __future__ import annotations

import json
import unittest

from scripts.cadastre_spatial_matching_pilot import (
    EXPECTED_EVENT_COUNT,
    EXPECTED_MUNICIPALITY_COUNTS,
    EXPECTED_SNAPSHOT_ID,
    EXPECTED_STATE_SHA256,
    SpatialPilotDiagnostic,
    build_aggregate_report,
    build_review_report,
    safe_failure_payload,
    validate_baseline,
    main,
)


def feature(code: str, event_id: str) -> dict:
    return {"type": "Feature", "id": event_id, "properties": {"Kommunnr": code}}


class CadastreSpatialMatchingPilotTests(unittest.TestCase):
    def test_cli_accepts_review_report_output_argument(self):
        # Missing confirmations must stop before any network/data processing.
        self.assertEqual(
            main(["--review-report-output", "artifacts/cadastre-review-report.json"]),
            0,
        )

    def baseline(self):
        features = (
            [feature("2580", f"l-{i}") for i in range(692)]
            + [feature("2582", f"b-{i}") for i in range(939)]
        )
        return {
            "status": "complete",
            "read_only": True,
            "source_snapshot_id": EXPECTED_SNAPSHOT_ID,
            "source_state_sha256": EXPECTED_STATE_SHA256,
            "selected_polygon_counts": EXPECTED_MUNICIPALITY_COUNTS,
            "event_count": EXPECTED_EVENT_COUNT,
            "geojson": {"features": features},
        }

    def test_exact_documented_baseline_is_accepted(self):
        self.assertEqual(len(validate_baseline(self.baseline())), 1631)

    def test_changed_snapshot_fails_closed(self):
        value = self.baseline()
        value["source_snapshot_id"] = "different"
        with self.assertRaisesRegex(RuntimeError, "snapshot"):
            validate_baseline(value)

    def test_incomplete_or_changed_event_counts_fail_closed(self):
        value = self.baseline()
        value["selected_polygon_counts"] = {"2580": 691, "2582": 939}
        with self.assertRaisesRegex(RuntimeError, "counts"):
            validate_baseline(value)

    def test_failure_diagnostic_reports_phase_without_exception_message(self):
        exc = SpatialPilotDiagnostic(
            phase="spatial_intersection_and_candidate_classification",
            error_type="ValueError",
            municipality_code=None,
        )
        payload = safe_failure_payload(exc)
        self.assertEqual(payload["phase"], "spatial_intersection_and_candidate_classification")
        self.assertEqual(payload["error_type"], "ValueError")
        self.assertEqual(payload["azure_writes"], 0)
        self.assertFalse(payload["customer_publication"])
        self.assertNotIn("SECRET", str(payload))
        self.assertNotIn("registerenhetsreferens", str(payload))

    def test_package_failure_diagnostic_includes_only_municipality_scope(self):
        exc = SpatialPilotDiagnostic(
            phase="read_validated_package_features",
            error_type="ValueError",
            municipality_code="2580",
        )
        payload = safe_failure_payload(exc)
        self.assertEqual(payload["municipality_code"], "2580")
        self.assertNotIn("archive_sha256", str(payload))
        self.assertNotIn("asset_url", str(payload))

    def test_aggregate_metrics_do_not_expose_event_or_property_identifiers(self):
        events = [
            {"properties": {"Kommunnr": "2580"}},
            {"properties": {"Kommunnr": "2582"}},
            {"properties": {"Kommunnr": "2582"}},
        ]
        match_report = {
            "min_intersection_area_m2": 0.01,
            "results": [
                {"status": "matched", "property_candidates": [{"registerenhetsreferens": "SECRET"}],
                 "matches": [{"source": {"fid": 99}}],
                 "excluded_semantic_intersections": {"3d": 2}},
                {"status": "multiple_matches_review", "property_candidates": [{}, {}],
                 "matches": [{}, {}], "excluded_semantic_intersections": {"shared_property": 1}},
                {"status": "unmatched", "property_candidates": [], "matches": [],
                 "excluded_semantic_intersections": {"outrett": 1}},
            ],
        }
        result = build_aggregate_report(match_report, events)
        self.assertEqual(result["events_with_at_least_one_property_candidate"], 2)
        self.assertEqual(result["events_with_multiple_property_candidates"], 1)
        self.assertEqual(result["unmatched_events"], 1)
        self.assertEqual(result["special_semantic_intersections"]["intersection_counts"],
                         {"3d": 2, "outrett": 1, "shared_property": 1})
        rendered = str(result)
        self.assertNotIn("SECRET", rendered)
        self.assertNotIn("fid", rendered)
        self.assertNotIn("event_id", rendered)


    def test_review_report_pseudonymizes_ids_and_preserves_feature_level_metrics(self):
        events = [
            {"id": "PRIVATE-EVENT-123", "properties": {"Kommunnr": "2580", "Beteckn": "PRIVATE-CASE"}},
            {"id": "PRIVATE-EVENT-456", "properties": {"Kommunnr": "2582"}},
            {"id": "PRIVATE-EVENT-789", "properties": {"Kommunnr": "2582"}},
        ]
        match_report = {
            "analysis_crs": "EPSG:3006",
            "min_intersection_area_m2": 0.01,
            "results": [
                {
                    "status": "multiple_matches_review",
                    "property_candidates": [{
                        "registerenhetsreferens": "PRIVATE-PROPERTY-A",
                        "area_feature_count": 2,
                        "area_features": [
                            {"intersection_area_m2": 12.5, "event_overlap_pct": 5.0,
                             "parcel_overlap_pct": 1.0, "objekttyp": "fastighetsområde"},
                            {"intersection_area_m2": 7.5, "event_overlap_pct": 3.0,
                             "parcel_overlap_pct": 0.5, "objekttyp": "fastighetsområde"},
                        ],
                    }, {
                        "registerenhetsreferens": "PRIVATE-PROPERTY-B",
                        "area_feature_count": 1,
                        "area_features": [
                            {"intersection_area_m2": 20.0, "event_overlap_pct": 8.0,
                             "parcel_overlap_pct": 2.0, "objekttyp": "fastighetsområde"},
                        ],
                    }],
                    "excluded_semantic_intersections": {"outrett": 1},
                },
                {
                    "status": "unmatched",
                    "property_candidates": [],
                    "matches": [],
                    "excluded_semantic_intersections": {"shared_property": 2},
                    "boundary_touch_count": 1,
                    "subthreshold_overlap_count": 0,
                },
                {
                    "status": "matched",
                    "property_candidates": [{"registerenhetsreferens": "NOT-IN-REVIEW"}],
                },
            ],
        }
        report = build_review_report(match_report, events, pseudonym_key=b"test-only-key")
        self.assertEqual(report["event_count"], 2)
        self.assertEqual(report["included_status_counts"], {
            "multiple_matches_review": 1, "unmatched": 1
        })
        first = next(row for row in report["events"] if row["match_status"] == "multiple_matches_review")
        self.assertEqual(first["candidate_count"], 2)
        self.assertEqual(first["candidates"][0]["source_area_feature_count"], 2)
        self.assertEqual(first["candidates"][0]["feature_intersection_area_sum_m2_not_union"], 20.0)
        rendered = json.dumps(report, ensure_ascii=False)
        for private_value in (
            "PRIVATE-EVENT-123", "PRIVATE-EVENT-456", "PRIVATE-EVENT-789",
            "PRIVATE-CASE", "PRIVATE-PROPERTY-A", "PRIVATE-PROPERTY-B",
        ):
            self.assertNotIn(private_value, rendered)
        self.assertNotIn("NOT-IN-REVIEW", rendered)
        self.assertIn("run-scoped HMAC pseudonyms", rendered)



    def test_empty_package_feature_list_has_specific_safe_diagnostic(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        with self.assertRaises(SpatialPilotDiagnostic) as caught:
            validate_package_feature_records(
                [], municipality_code="2580", archive_sha256="A" * 64
            )
        self.assertEqual(
            caught.exception.phase,
            "read_validated_package_features:empty_feature_set",
        )
        self.assertEqual(caught.exception.error_type, "EmptyPackageFeatures")
        payload = safe_failure_payload(caught.exception)
        self.assertEqual(payload["municipality_code"], "2580")
        self.assertNotIn("archive_sha256", str(payload))
        self.assertNotIn("registerenhetsreferens", str(payload))

    def test_invalid_feature_collection_has_specific_safe_diagnostic(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        with self.assertRaises(SpatialPilotDiagnostic) as caught:
            validate_package_feature_records(
                None, municipality_code="2580", archive_sha256="A" * 64
            )
        self.assertEqual(
            caught.exception.phase,
            "read_validated_package_features:invalid_feature_collection",
        )
        self.assertEqual(caught.exception.error_type, "InvalidFeatureCollection")

    def test_feature_provenance_mismatch_has_specific_safe_diagnostic(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        records = [{
            "source": {
                "package_municipality_code": "2582",
                "archive_sha256": "B" * 64,
            }
        }]
        with self.assertRaises(SpatialPilotDiagnostic) as caught:
            validate_package_feature_records(
                records, municipality_code="2580", archive_sha256="A" * 64
            )
        self.assertEqual(
            caught.exception.phase,
            "read_validated_package_features:feature_provenance_mismatch",
        )
        self.assertEqual(caught.exception.error_type, "FeatureProvenanceMismatch")
        rendered = str(safe_failure_payload(caught.exception))
        self.assertNotIn("B" * 64, rendered)
        self.assertNotIn("A" * 64, rendered)
        self.assertNotIn("2582", rendered)

    def test_valid_package_feature_provenance_is_accepted(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        records = [{
            "source": {
                "package_municipality_code": "2580",
                "archive_sha256": "A" * 64,
            }
        }]
        self.assertIs(
            validate_package_feature_records(
                records, municipality_code="2580", archive_sha256="A" * 64
            ),
            records,
        )

    def test_valid_package_feature_provenance_accepts_sha256_hex_case_difference(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        records = [{
            "source": {
                "package_municipality_code": "2580",
                "archive_sha256": "A" * 64,
            }
        }]
        self.assertIs(
            validate_package_feature_records(
                records, municipality_code="2580", archive_sha256="a" * 64
            ),
            records,
        )

    def test_feature_provenance_rejects_sha256_mismatch_with_matching_municipality(self):
        from scripts.cadastre_spatial_matching_pilot import validate_package_feature_records

        records = [{
            "source": {
                "package_municipality_code": "2580",
                "archive_sha256": "B" * 64,
            }
        }]
        with self.assertRaises(SpatialPilotDiagnostic) as caught:
            validate_package_feature_records(
                records, municipality_code="2580", archive_sha256="A" * 64
            )
        self.assertEqual(caught.exception.error_type, "FeatureProvenanceMismatch")

if __name__ == "__main__":
    unittest.main()
