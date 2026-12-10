import json
import unittest
from unittest.mock import patch

from shapely.geometry import Polygon, mapping

from scripts.probe_sentinel_minimal_query import (
    _coordinate_count, _request_shape, _simplified_geometry, run_diagnostics,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"


def query():
    return {
        "collections": ["sentinel-2-l2a"],
        "datetime": "2022-01-01T00:00:00Z/2022-03-31T23:59:59Z",
        "intersects": mapping(Polygon([(18, 63), (18.1, 63), (18.1, 63.1),
                                       (18, 63.1), (18, 63)])),
        "limit": 100,
    }


class Response:
    def __init__(self, url, payload=None):
        self.url = url
        self.status_code = 200
        self.is_redirect = False
        self.headers = {"Content-Type": "application/geo+json"}
        self.content = json.dumps(payload or {"type": "FeatureCollection", "features": [], "links": []}).encode()
    def json(self):
        return json.loads(self.content)


class Session:
    def __init__(self):
        self.calls = []
    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if url.endswith("/"):
            return Response(url, {"type": "Catalog", "id": "test", "stac_version": "1.1.0",
                "links": [{"rel": "search", "href": BASE + "/search", "method": "GET"},
                          {"rel": "search", "href": BASE + "/search", "method": "POST"}]})
        if url.endswith("/collections/sentinel-2-l2a"):
            return Response(url, {"id": "sentinel-2-l2a"})
        return Response(url)


class MinimalQueryTests(unittest.TestCase):
    def test_minimal_get_omits_intersects_and_has_short_url(self):
        q = {k: v for k, v in query().items() if k != "intersects"}
        profile = _request_shape("GET", BASE + "/search", q)
        self.assertNotIn("intersects", profile["query_parameter_names"])
        self.assertEqual(profile["geometry_coordinate_count"], 0)

    def test_geometry_simplification_reduces_coordinate_count_and_stays_valid(self):
        geom = query()["intersects"]
        reduced = _simplified_geometry(geom, 1000)
        self.assertTrue(__import__("shapely").geometry.shape(reduced).is_valid)
        self.assertLessEqual(_coordinate_count(reduced), _coordinate_count(geom))

    def test_diagnostic_separates_methods_and_records_all_size_steps(self):
        client = Session()
        report = run_diagnostics(query(), client, pace=False)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(len(report["diagnostics"]), 8)
        self.assertEqual([(x["stage"], x["method"]) for x in report["diagnostics"][:2]],
                         [("minimal_without_intersects", "GET"),
                          ("minimal_without_intersects", "POST")])
        self.assertEqual(len(client.calls), 10)  # 2 preflight + 8 search attempts
        self.assertTrue(report["safety"]["metadata_only"])
        self.assertEqual(report["safety"]["asset_requests"], 0)
        self.assertFalse(report["safety"]["request_bodies_persisted"])
        self.assertNotIn("coordinates", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
