from __future__ import annotations

import unittest

from scripts.lantmateriet_stac_discovery import StacDiscoveryError, discover_collection_inventory

ROOT = "https://api.lantmateriet.se/stac-vektor/v1"


class StacDiscoveryTests(unittest.TestCase):
    def make_requester(self, documents):
        calls = []

        def request(url):
            calls.append(url)
            if url not in documents:
                raise AssertionError(f"Unexpected URL: {url}")
            return documents[url]

        request.calls = calls
        return request

    def base_documents(self):
        return {
            ROOT: {
                "type": "Catalog",
                "links": [{"rel": "data", "href": "/stac-vektor/v1/collections"}],
            },
            ROOT + "/collections": {
                "collections": [{
                    "id": "fastighetsindelning-2026.12",
                    "title": "Fastighetsindelning Nedladdning, vektor",
                    "links": [{"rel": "items", "href": "/stac-vektor/v1/collections/fastighetsindelning-2026.12/items"}],
                }],
                "links": [],
            },
            ROOT + "/collections/fastighetsindelning-2026.12/items": {
                "features": [{
                    "type": "Feature",
                    "id": "municipality-package-a",
                    "collection": "fastighetsindelning-2026.12",
                    "properties": {"updated": "2026-12-06T00:00:00Z"},
                    "assets": {
                        "data": {
                            "href": "https://download.example.test/package-a.zip",
                            "type": "application/zip",
                            "roles": ["data"],
                            "file:size": 123,
                        }
                    },
                }],
                "links": [],
            },
        }

    def discover(self, docs, **kwargs):
        return discover_collection_inventory(
            catalog_url=ROOT,
            collection_title="Fastighetsindelning Nedladdning, vektor",
            request_json=self.make_requester(docs),
            **kwargs,
        )

    def test_explicit_collection_id_selects_collection_with_different_title(self):
        docs = self.base_documents()
        docs[ROOT + "/collections"]["collections"][0]["title"] = "Fastighetsindelning"
        result = discover_collection_inventory(
            catalog_url=ROOT,
            collection_title="Fastighetsindelning Nedladdning, vektor",
            collection_id="fastighetsindelning-2026.12",
            request_json=self.make_requester(docs),
        )
        self.assertEqual(result["collection_id"], "fastighetsindelning-2026.12")
        self.assertEqual(result["item_count"], 1)

    def test_exact_collection_and_complete_item_inventory(self):
        result = self.discover(self.base_documents())
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["collection_id"], "fastighetsindelning-2026.12")
        self.assertEqual(result["item_count"], 1)
        self.assertEqual(result["items"][0]["updated"], "2026-12-06T00:00:00Z")
        self.assertEqual(result["items"][0]["assets"][0]["file_size"], 123)

    def test_follows_all_next_pages(self):
        docs = self.base_documents()
        url = ROOT + "/collections/fastighetsindelning-2026.12/items"
        docs[url]["links"] = [{"rel": "next", "href": "?page=2"}]
        docs[url + "?page=2"] = {
            "features": [{
                "type": "Feature",
                "id": "municipality-package-b",
                "collection": "fastighetsindelning-2026.12",
                "properties": {"updated": "2026-12-06T01:00:00Z"},
                "assets": {"data": {"href": "https://download.example.test/b.zip"}},
            }],
            "links": [],
        }
        result = self.discover(docs)
        self.assertEqual(result["item_count"], 2)
        self.assertEqual(result["item_pages"], 2)

    def test_duplicate_matching_collection_fails(self):
        docs = self.base_documents()
        docs[ROOT + "/collections"]["collections"].append(
            dict(docs[ROOT + "/collections"]["collections"][0])
        )
        with self.assertRaisesRegex(StacDiscoveryError, "exactly one collection"):
            self.discover(docs)

    def test_empty_collection_fails_closed(self):
        docs = self.base_documents()
        docs[ROOT + "/collections/fastighetsindelning-2026.12/items"]["features"] = []
        with self.assertRaisesRegex(StacDiscoveryError, "no items"):
            self.discover(docs)

    def test_pagination_loop_fails(self):
        docs = self.base_documents()
        url = ROOT + "/collections/fastighetsindelning-2026.12/items"
        docs[url]["links"] = [{"rel": "next", "href": url}]
        with self.assertRaisesRegex(StacDiscoveryError, "loop"):
            self.discover(docs)

    def test_cross_origin_pagination_fails(self):
        docs = self.base_documents()
        url = ROOT + "/collections/fastighetsindelning-2026.12/items"
        docs[url]["links"] = [{"rel": "next", "href": "https://other.example.test/page"}]
        with self.assertRaisesRegex(StacDiscoveryError, "another origin"):
            self.discover(docs)

    def test_duplicate_item_id_fails(self):
        docs = self.base_documents()
        url = ROOT + "/collections/fastighetsindelning-2026.12/items"
        docs[url]["features"].append(dict(docs[url]["features"][0]))
        with self.assertRaisesRegex(StacDiscoveryError, "Duplicate STAC item id"):
            self.discover(docs)

    def test_wrong_item_collection_fails(self):
        docs = self.base_documents()
        url = ROOT + "/collections/fastighetsindelning-2026.12/items"
        docs[url]["features"][0]["collection"] = "another-collection"
        with self.assertRaisesRegex(StacDiscoveryError, "declares collection"):
            self.discover(docs)


if __name__ == "__main__":
    unittest.main()
