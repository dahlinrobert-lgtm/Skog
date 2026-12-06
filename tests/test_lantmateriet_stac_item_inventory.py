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
        ), patch("builtins.print") as output:
            self.assertEqual(inventory.main(), 0)
        printed = "\n".join(str(call.args[0]) for call in output.call_args_list)
        self.assertIn("STATUS=complete_read_only_item_inventory", printed)
        self.assertIn('"item_id": "sample-item"', printed)
        self.assertNotIn("https://example.test/asset.zip", printed)
        self.assertIn("ASSET_DOWNLOADS=0", printed)
        self.assertIn("AZURE_WRITES=0", printed)


if __name__ == "__main__":
    unittest.main()
