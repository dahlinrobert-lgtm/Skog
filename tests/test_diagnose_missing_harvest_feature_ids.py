import unittest

from scripts.diagnose_missing_harvest_feature_ids import (
    response_summary,
    parse_ids,
    select_neighbour_controls,
)


class MissingHarvestFeatureDiagnosticsTests(unittest.TestCase):
    def test_parse_ids_deduplicates_and_sorts(self):
        self.assertEqual(parse_ids("3,1,3,2"), [1, 2, 3])

    def test_parse_ids_rejects_empty_input(self):
        with self.assertRaises(Exception):
            parse_ids(" , ")

    def test_response_summary_identifies_matching_feature(self):
        payload = {
            "features": [
                {"type": "Feature", "id": "123", "properties": {"OBJECTID": 123}},
            ],
            "exceededTransferLimit": False,
        }
        summary = response_summary(payload, 123)
        self.assertTrue(summary["feature_list_present"])
        self.assertEqual(summary["returned_count"], 1)
        self.assertEqual(summary["matching_id_count"], 1)
        self.assertFalse(summary["exceeded_transfer_limit"])

    def test_response_summary_handles_empty_feature_list(self):
        summary = response_summary({"features": []}, 123)
        self.assertTrue(summary["feature_list_present"])
        self.assertEqual(summary["returned_count"], 0)
        self.assertEqual(summary["matching_id_count"], 0)

    def test_response_summary_detects_transfer_limit(self):
        summary = response_summary({"features": [], "exceededTransferLimit": True}, 123)
        self.assertTrue(summary["exceeded_transfer_limit"])

    def test_response_summary_handles_missing_feature_list(self):
        summary = response_summary({}, 123)
        self.assertFalse(summary["feature_list_present"])
        self.assertEqual(summary["error"], "missing_or_invalid_feature_list")

    def test_select_neighbour_controls_uses_existing_ids_around_clusters(self):
        inventory = [99, 100, 101, 102, 199, 200, 201, 202, 999, 1000]
        failed = [101, 102, 200]
        self.assertEqual(select_neighbour_controls(inventory, failed), [100, 199, 201, 202])

    def test_select_neighbour_controls_never_returns_failed_ids(self):
        inventory = [1, 2, 3, 4, 5]
        failed = [2, 3, 4]
        self.assertEqual(select_neighbour_controls(inventory, failed), [1, 5])


if __name__ == "__main__":
    unittest.main()
