from __future__ import annotations

import unittest
from urllib.request import Request

from scripts.lantmateriet_stac_auth_smoke import (
    CATALOG_URL,
    SameOriginRedirectHandler,
    origin,
)


class StacAuthSmokeSafetyTests(unittest.TestCase):
    def test_collection_inventory_exposes_only_bounded_identity_fields(self):
        from scripts.lantmateriet_stac_auth_smoke import collection_inventory_rows

        rows = collection_inventory_rows([{
            "id": "ortnamn",
            "title": "Ortnamn Nedladdning, vektor",
            "description": "must not be emitted",
            "links": [{"href": "https://example.invalid/secret"}],
        }])
        self.assertEqual(rows, [{"id": "ortnamn", "title": "Ortnamn Nedladdning, vektor"}])
        self.assertNotIn("description", rows[0])
        self.assertNotIn("links", rows[0])

    def test_collection_inventory_is_bounded(self):
        from scripts.lantmateriet_stac_auth_smoke import collection_inventory_rows

        rows = collection_inventory_rows([{"id": str(index), "title": "x"} for index in range(105)])
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[0]["id"], "0")
        self.assertEqual(rows[-1]["id"], "99")

    def test_collection_inventory_bounds_text_fields(self):
        from scripts.lantmateriet_stac_auth_smoke import collection_inventory_rows

        rows = collection_inventory_rows([{"id": "i" * 250, "title": "t" * 250}])
        self.assertEqual(len(rows[0]["id"]), 200)
        self.assertEqual(len(rows[0]["title"]), 200)

    def test_collection_metadata_candidate_url_stays_on_catalog_origin(self):
        from scripts.lantmateriet_stac_auth_smoke import CATALOG_URL, origin
        from urllib.parse import urljoin

        target = urljoin(CATALOG_URL.rstrip("/") + "/", "collections/fastighetsindelning")
        self.assertEqual(origin(target), origin(CATALOG_URL))

    def test_collection_identity_inventory_has_no_asset_metadata(self):
        from scripts.lantmateriet_stac_auth_smoke import collection_inventory_rows

        rows = collection_inventory_rows([{
            "id": "fastighetsindelning",
            "title": "Fastighetsindelning",
            "assets": {"package": {"href": "https://example.invalid/package.zip"}},
        }])
        self.assertEqual(rows, [{"id": "fastighetsindelning", "title": "Fastighetsindelning"}])
        self.assertNotIn("assets", rows[0])

    def test_catalog_origin_is_https(self):
        self.assertEqual(origin(CATALOG_URL), ("https", "api.lantmateriet.se", None))

    def test_rejects_non_https_url(self):
        with self.assertRaisesRegex(RuntimeError, "HTTPS"):
            origin("http://api.lantmateriet.se/stac-vektor/v1")

    def test_rejects_cross_origin_redirect(self):
        request = Request(CATALOG_URL)
        handler = SameOriginRedirectHandler()
        with self.assertRaisesRegex(RuntimeError, "cross-origin"):
            handler.redirect_request(
                request, None, 302, "Found", {}, "https://attacker.example/collect"
            )

    def test_allows_same_origin_redirect(self):
        request = Request(CATALOG_URL)
        handler = SameOriginRedirectHandler()
        redirected = handler.redirect_request(
            request, None, 302, "Found", {}, CATALOG_URL + "/collections"
        )
        self.assertIsNotNone(redirected)
        self.assertEqual(redirected.full_url, CATALOG_URL + "/collections")


if __name__ == "__main__":
    unittest.main()
