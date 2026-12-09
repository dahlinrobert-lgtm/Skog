from __future__ import annotations

import unittest

from scripts.cadastre_spatial_matching_pilot import (
    EXPECTED_EVENT_COUNT,
    EXPECTED_MUNICIPALITY_COUNTS,
    EXPECTED_SNAPSHOT_ID,
    EXPECTED_STATE_SHA256,
    SpatialPilotDiagnostic,
    build_aggregate_report,
    safe_failure_payload,
    validate_baseline,
)


def feature(code: str, event_id: str) -> dict:
    return {"type": "Feature", "id": event_id, "properties": {"Kommunnr": code}}


class CadastreSpatialMatchingPilotTests(unittest.TestCase):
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
