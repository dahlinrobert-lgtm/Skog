from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import lantmateriet_stac_item_inventory as inventory


class ItemInventoryEntrypointTests(unittest.TestCase):
    def test_main_reports_read_only_inventory_status(self):
        result = {
            "collection_id": "fastighetsindelning",
            "collection_pages": 1,
            "item_pages": 2,
            "item_count": 1,
            "items": [{
                "item_id": "sample-item",
                "collection_id": "fastighetsindelning",
                "updated": "2026-12-06T00:00:00Z",
                "assets": [{
                    "key": "data",
                    "type": "application/zip",
                    "title": "GeoPackage",
                    "roles": ["data"],
                    "file_size": 123,
                    "checksum": "abc",
                    "href": "https://example.test/asset.zip",
                }],
            }],
        }
        with patch.object(inventory, "make_requester", return_value=lambda _url: {}), patch.object(
            inventory, "discover_collection_inventory", return_value=result
        ), patch.object(inventory, "load_expected_municipality_codes", return_value=["sample-item"]), patch.object(
            inventory, "audit_inventory_coverage", return_value={
                "expected_count": 1, "observed_item_count": 1, "distinct_valid_code_count": 0,
                "coverage_exact": False, "duplicate_codes": [], "invalid_item_ids": ["sample-item"],
                "missing_codes": ["sample-item"], "unknown_codes": [], "asset_count": 1,
                "known_asset_size_bytes": 123, "assets_missing_size": 0,
                "items_without_exactly_one_data_asset": [],
            }
        ), patch("builtins.print") as output:
            self.assertEqual(inventory.main([]), 0)
        printed = "\n".join(str(call.args[0]) for call in output.call_args_list)
        self.assertIn("STATUS=complete_read_only_item_inventory", printed)
        self.assertIn('"item_id": "sample-item"', printed)
        self.assertNotIn("https://example.test/asset.zip", printed)
        self.assertIn('"asset_host": "example.test"', printed)
        self.assertIn('ASSET_HTTPS_HOSTS=["example.test"]', printed)
        self.assertIn("ASSETS_WITHOUT_VALID_HTTPS_HOST=0", printed)
        self.assertIn("ASSET_DOWNLOADS=0", printed)
        self.assertIn("AZURE_WRITES=0", printed)
        self.assertIn("COVERAGE_EXACT=false", printed)

    def test_main_builds_sanitized_plan_only_from_live_inventory(self):
        result = {
            "collection_id": "fastighetsindelning",
            "collection_pages": 1,
            "item_pages": 29,
            "item_count": 2,
            "items": [
                {
                    "item_id": code,
                    "collection_id": "fastighetsindelning",
                    "updated": "2026-12-06T00:00:00Z",
                    "assets": [{
                        "key": "data",
                        "type": "application/zip",
                        "title": f"fastighetsindelning_kn{code}",
                        "roles": ["data"],
                        "file_size": size,
                        "checksum": None,
                        "href": f"https://example.test/private/{code}.zip?token=secret",
                    }],
                }
                for code, size in (("2580", 100), ("2582", 200))
            ],
        }
        exact_coverage = {
            "expected_count": 2, "observed_item_count": 2, "distinct_valid_code_count": 2,
            "coverage_exact": True, "duplicate_codes": [], "invalid_item_ids": [],
            "missing_codes": [], "unknown_codes": [], "asset_count": 2,
            "known_asset_size_bytes": 300, "assets_missing_size": 0,
            "items_without_exactly_one_data_asset": [],
        }
        with patch.object(inventory, "make_requester", return_value=lambda _url: {}), patch.object(
            inventory, "discover_collection_inventory", return_value=result
        ), patch.object(inventory, "load_expected_municipality_codes", return_value=["2580", "2582"]), patch.object(
            inventory, "audit_inventory_coverage", return_value=exact_coverage
        ), patch("builtins.print") as output:
            self.assertEqual(inventory.main([
                "--plan-only-municipality-code", "2580",
                "--plan-only-municipality-code", "2582",
                "--plan-allowed-host", "example.test",
            ]), 0)
        printed = "\\n".join(str(call.args[0]) for call in output.call_args_list)
        self.assertIn('"status": "plan_only"', printed)
        self.assertIn('"network_requests": 0', printed)
        self.assertIn('"persistent_files": 0', printed)
        self.assertIn('"planned_bytes": 300', printed)
        self.assertIn('"municipality_code": "2580"', printed)
        self.assertIn('"municipality_code": "2582"', printed)
        self.assertIn('"expected_sha256": null', printed)
        self.assertNotIn("https://example.test", printed)
        self.assertNotIn("token=secret", printed)

    def test_plan_only_fails_closed_when_host_is_not_allowlisted(self):
        result = {
            "collection_id": "fastighetsindelning",
            "collection_pages": 1,
            "item_pages": 1,
            "item_count": 1,
            "items": [{
                "item_id": "2580",
                "collection_id": "fastighetsindelning",
                "updated": "2026-12-06T00:00:00Z",
                "assets": [{
                    "key": "data", "type": "application/zip", "roles": ["data"],
                    "file_size": 100, "checksum": None,
                    "href": "https://unexpected.example/2580.zip",
                }],
            }],
        }
        exact_coverage = {
            "expected_count": 1, "observed_item_count": 1, "distinct_valid_code_count": 1,
            "coverage_exact": True, "duplicate_codes": [], "invalid_item_ids": [],
            "missing_codes": [], "unknown_codes": [], "asset_count": 1,
            "known_asset_size_bytes": 100, "assets_missing_size": 0,
            "items_without_exactly_one_data_asset": [],
        }
        with patch.object(inventory, "make_requester", return_value=lambda _url: {}), patch.object(
            inventory, "discover_collection_inventory", return_value=result
        ), patch.object(inventory, "load_expected_municipality_codes", return_value=["2580"]), patch.object(
            inventory, "audit_inventory_coverage", return_value=exact_coverage
        ), patch("builtins.print") as output:
            self.assertEqual(inventory.main([
                "--plan-only-municipality-code", "2580",
                "--plan-allowed-host", "dl1.lantmateriet.se",
            ]), 1)
        printed = "\\n".join(str(call.args[0]) for call in output.call_args_list)
        self.assertNotIn('"status": "plan_only"', printed)



if __name__ == "__main__":
    unittest.main()
