from __future__ import annotations

import unittest

from scripts.lantmateriet_stac_coverage_audit import (
    audit_inventory_coverage,
    load_expected_municipality_codes,
)


class LantmaterietStacCoverageAuditTests(unittest.TestCase):
    def test_loads_four_digit_codes_as_strings_and_rejects_duplicates(self):
        csv_text = "municipality_code,municipality_name\n0114,Upplands Väsby\n2580,Luleå\n"
        self.assertEqual(load_expected_municipality_codes(csv_text), ["0114", "2580"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            load_expected_municipality_codes("municipality_code\n0114\n0114\n")

    def test_exact_coverage_and_asset_size_summary(self):
        items = [
            {"item_id": "0114", "assets": [{"key": "data", "roles": ["data"], "file_size": 100}]},
            {"item_id": "2580", "assets": [{"key": "data", "roles": ["data"], "file_size": 200}]},
        ]
        result = audit_inventory_coverage(items, ["0114", "2580"])
        self.assertTrue(result["coverage_exact"])
        self.assertEqual(result["known_asset_size_bytes"], 300)
        self.assertEqual(result["asset_count"], 2)
        self.assertEqual(result["missing_codes"], [])
        self.assertEqual(result["duplicate_codes"], [])

    def test_reports_missing_unknown_duplicate_and_invalid_ids(self):
        items = [
            {"item_id": "0114", "assets": []},
            {"item_id": "0114", "assets": []},
            {"item_id": "9999", "assets": []},
            {"item_id": "bad", "assets": []},
        ]
        result = audit_inventory_coverage(items, ["0114", "2580"])
        self.assertFalse(result["coverage_exact"])
        self.assertEqual(result["duplicate_codes"], ["0114"])
        self.assertEqual(result["missing_codes"], ["2580"])
        self.assertEqual(result["unknown_codes"], ["9999"])
        self.assertEqual(result["invalid_item_ids"], ["bad"])
        self.assertEqual(result["items_without_exactly_one_data_asset"], ["0114", "0114", "9999", "bad"])

    def test_refuses_empty_inventory(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            audit_inventory_coverage([], ["0114"])


if __name__ == "__main__":
    unittest.main()
