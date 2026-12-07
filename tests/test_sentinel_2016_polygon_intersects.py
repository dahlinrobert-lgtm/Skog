import unittest
from unittest.mock import Mock

from scripts import probe_sentinel_2016_polygon_intersects as probe


def polygon(coords):
    return {"type": "Polygon", "coordinates": [coords]}


class Sentinel2016PolygonIntersectsTests(unittest.TestCase):
    def setUp(self):
        self.geometry = polygon([
            [19.0, 63.0], [19.01, 63.0], [19.01, 63.01],
            [19.0, 63.01], [19.0, 63.0],
        ])

    def test_query_uses_date_and_original_polygon_without_mgrs_filter(self):
        body = probe.query_body("sentinel-2-l1c", self.geometry)
        self.assertEqual(body["collections"], ["sentinel-2-l1c"])
        self.assertEqual(body["datetime"], "2016-07-21T00:00:00Z/2016-07-22T00:00:00Z")
        self.assertEqual(body["intersects"], self.geometry)
        self.assertNotIn("query", body)
        self.assertEqual(body["fields"]["exclude"], ["assets"])

    def test_safe_item_reports_spatial_intersection_and_keeps_metadata_only(self):
        item = {
            "id": "candidate",
            "collection": "sentinel-2-l1c",
            "properties": {"datetime": "2016-07-21T10:20:32Z", "grid:code": "MGRS-34VDR"},
            "geometry": polygon([
                [18.0, 62.0], [20.0, 62.0], [20.0, 64.0],
                [18.0, 64.0], [18.0, 62.0],
            ]),
            "assets": {"visual": {"href": "https://example.invalid/image.jp2"}},
        }
        result = probe.safe_item(item, __import__("shapely.geometry", fromlist=["shape"]).shape(self.geometry))
        self.assertTrue(result["intersects_source_polygon"])
        self.assertGreater(result["polygon_coverage_by_scene"], 0.99)
        self.assertNotIn("assets", result)
        self.assertEqual(result["grid_code"], "MGRS-34VDR")

    def test_disjoint_item_is_not_spatial_candidate(self):
        item = {
            "id": "elsewhere",
            "collection": "sentinel-2-l1c",
            "properties": {},
            "geometry": polygon([
                [15.0, 62.0], [16.0, 62.0], [16.0, 63.0],
                [15.0, 63.0], [15.0, 62.0],
            ]),
        }
        from shapely.geometry import shape
        result = probe.safe_item(item, shape(self.geometry))
        self.assertFalse(result["intersects_source_polygon"])
        self.assertEqual(result["intersection_area_m2"], 0)

    def test_limit_is_marked_as_potential_truncation(self):
        session = Mock()
        response = Mock()
        response.is_redirect = False
        response.status_code = 200
        response.json.return_value = {"features": [{"id": str(i), "geometry": self.geometry, "properties": {}} for i in range(probe.LIMIT)]}
        session.post.return_value = response
        result = probe._search_collection(session, "sentinel-2-l1c", self.geometry, __import__("shapely.geometry", fromlist=["shape"]).shape(self.geometry))
        self.assertEqual(result["status"], "possibly_truncated")
        self.assertTrue(result["possibly_truncated"])

    def test_redirect_is_rejected(self):
        session = Mock()
        response = Mock()
        response.is_redirect = True
        response.status_code = 302
        session.post.return_value = response
        result = probe._search_collection(session, "sentinel-2-l1c", self.geometry, __import__("shapely.geometry", fromlist=["shape"]).shape(self.geometry))
        self.assertEqual(result["status"], "redirect_rejected")


if __name__ == "__main__":
    unittest.main()
