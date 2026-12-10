from __future__ import annotations

import unittest

from scripts.spatial_overlay_parity_pilot import compare_pair_results


class SpatialOverlayParityTests(unittest.TestCase):
    def test_reports_semantic_and_threshold_extras_separately(self):
        events = [{"id": "event-1"}]
        parcels = [
            {"source": {"package_municipality_code": "2580", "fid": 1}, "exclusion_class": None},
            {"source": {"package_municipality_code": "2580", "fid": 2}, "exclusion_class": "outrett"},
            {"source": {"package_municipality_code": "2582", "fid": 3}, "exclusion_class": None},
        ]
        legacy = {
            "min_intersection_area_m2": 0.01,
            "results": [{
                "event_id": "event-1",
                "matches": [{
                    "source": {"package_municipality_code": "2580", "fid": 1},
                    "intersection_area_m2": 5.0,
                }],
            }],
        }
        overlay = {
            "status": "complete",
            "results_layer_2": [{
                "feature_id": "event-1",
                "status": "matched",
                "matches": [
                    {"layer_1_feature_id": "2580:1", "intersection_area_m2": 5.0, "status": "matched"},
                    {"layer_1_feature_id": "2580:2", "intersection_area_m2": 2.0, "status": "matched"},
                    {"layer_1_feature_id": "2582:3", "intersection_area_m2": 0.005, "status": "matched"},
                ],
            }],
        }
        result = compare_pair_results(legacy, overlay, events, parcels, min_intersection_area_m2=0.01)
        self.assertEqual(result["pair_identity_in_both_count"], 1)
        self.assertEqual(result["generic_extra_semantically_excluded_count"], 1)
        self.assertEqual(result["generic_extra_at_or_below_threshold_count"], 1)
        self.assertEqual(result["generic_extra_eligible_above_threshold_count"], 0)
        self.assertTrue(result["pair_identity_parity"])
        self.assertFalse(result["identifiers_or_geometries_in_report"])

    def test_flags_legacy_pair_missing_from_generic(self):
        events = [{"id": "event-1"}]
        parcels = [{"source": {"package_municipality_code": "2580", "fid": 1}, "exclusion_class": None}]
        legacy = {
            "min_intersection_area_m2": 0.01,
            "results": [{
                "event_id": "event-1",
                "matches": [{
                    "source": {"package_municipality_code": "2580", "fid": 1},
                    "intersection_area_m2": 5.0,
                }],
            }],
        }
        overlay = {"status": "complete", "results_layer_2": [{"feature_id": "event-1", "status": "no_overlap", "matches": []}]}
        result = compare_pair_results(legacy, overlay, events, parcels, min_intersection_area_m2=0.01)
        self.assertEqual(result["legacy_pairs_missing_from_generic_count"], 1)
        self.assertFalse(result["pair_identity_parity"])


if __name__ == "__main__":
    unittest.main()
