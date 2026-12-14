"""Synthetic no-network tests of Kommun, län och rike metadata inventory."""
import unittest
from scripts.lantmateriet_kommun_lan_rike_inventory import audit, CATALOG_URL
from scripts.lantmateriet_stac_discovery import StacDiscoveryError

ROOT = CATALOG_URL
COL = ROOT + "/collections"
DETAIL = COL + "/kommun-lan-rike"
ITEMS = DETAIL + "/items"


def fixture():
    return {
        ROOT: {"type": "Catalog", "links": [{"rel": "data", "href": COL}]},
        COL: {"collections": [{"id": "kommun-lan-rike", "title": "Kommun, län och rike"}], "links": []},
        DETAIL: {"type": "Collection", "id": "kommun-lan-rike",
                 "title": "Kommun, län och rike", "license": "CC-BY-4.0",
                 "links": [{"rel": "items", "href": ITEMS}]},
        ITEMS: {"features": [{"id": "national-a", "collection": "kommun-lan-rike",
                             "properties": {"updated": "2026-12-14T00:00:00Z"},
                             "assets": {"data": {"href": "https://dl1.lantmateriet.se/file.zip",
                                                 "type": "application/zip", "roles": ["data"],
                                                 "file:size": 120}}}], "links": []},
    }


def requester(docs):
    def get(url):
        if url not in docs:
            raise AssertionError("Unexpected network path " + url)
        return docs[url]
    return get


class KommunLanRikeMetadataTests(unittest.TestCase):
    def test_exact_identity_and_zero_download(self):
        report = audit(requester(fixture()))
        self.assertEqual(report["collection_id"], "kommun-lan-rike")
        self.assertEqual(report["item_count"], 1)
        self.assertEqual(report["asset_downloads"], 0)
        self.assertFalse(report["land_boundary_verified"])

    def test_descriptions_are_opt_in_and_exclude_urls(self):
        docs = fixture()
        item = docs[ITEMS]["features"][0]
        item["properties"]["title"] = "Rike candidate"
        item["assets"]["data"]["title"] = "https://example.test/secret"
        self.assertNotIn("item_descriptions", audit(requester(docs)))
        report = audit(requester(docs), describe=True)
        row = report["item_descriptions"][0]
        self.assertEqual(row["item_title"], "Rike candidate")
        self.assertIsNone(row["asset_title"])
        self.assertEqual(row["declared_bytes"], 120)
        self.assertFalse(report["national_rike_asset_selected"])
        self.assertNotIn("https://", str(report))

    def test_missing_license_fail_closed(self):
        docs = fixture()
        docs[DETAIL].pop("license")
        with self.assertRaisesRegex(StacDiscoveryError, "license"):
            audit(requester(docs))

    def test_mismatched_collection_fail_closed(self):
        docs = fixture()
        docs[ITEMS]["features"][0]["collection"] = "other"
        with self.assertRaisesRegex(StacDiscoveryError, "collection mismatch"):
            audit(requester(docs))

    def test_invalid_asset_url_fail_closed(self):
        docs = fixture()
        docs[ITEMS]["features"][0]["assets"]["data"]["href"] = "http://example.test/asset.zip"
        with self.assertRaisesRegex(StacDiscoveryError, "safe HTTPS"):
            audit(requester(docs))

    def test_empty_items_fail_closed(self):
        docs = fixture()
        docs[ITEMS]["features"] = []
        with self.assertRaisesRegex(StacDiscoveryError, "Empty"):
            audit(requester(docs))

    def test_paginated_items(self):
        docs = fixture()
        docs[ITEMS]["links"] = [{"rel": "next", "href": "?page=2"}]
        docs[ITEMS + "?page=2"] = {
            "features": [{"id": "national-b", "collection": "kommun-lan-rike",
                          "properties": {}, "assets": {"data": {
                              "href": "https://dl1.lantmateriet.se/b.zip"}}}],
            "links": [],
        }
        report = audit(requester(docs))
        self.assertEqual(report["item_pages"], 2)
        self.assertEqual(report["assets_missing_size"], 1)

    def test_pagination_loop_fails(self):
        docs = fixture()
        docs[ITEMS]["links"] = [{"rel": "next", "href": ITEMS}]
        with self.assertRaisesRegex(StacDiscoveryError, "loop"):
            audit(requester(docs))

    def test_collection_title_mismatch_fails(self):
        docs = fixture()
        docs[COL]["collections"][0]["title"] = "Other"
        with self.assertRaisesRegex(StacDiscoveryError, "title mismatch"):
            audit(requester(docs))


if __name__ == "__main__":
    unittest.main()
