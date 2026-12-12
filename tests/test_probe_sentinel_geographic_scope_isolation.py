import json
import unittest
from unittest.mock import patch

import requests
from shapely.geometry import mapping, Polygon

from scripts.probe_sentinel_geographic_scope_isolation import (
    _get_params, _scoped_queries, run_isolation,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"


def source():
    return {"collections": ["sentinel-2-l2a"],
            "datetime": "2022-01-01T00:00:00Z/2022-03-31T23:59:59Z",
            "intersects": mapping(Polygon([(18.0, 63.0), (18.01, 63.0),
                                            (18.01, 63.01), (18.0, 63.01)]))}


class Response:
    def __init__(self, value=None, html=False):
        self.status_code = 200
        self.headers = {"Content-Type": "text/html" if html else "application/geo+json"}
        self.content = (b"not json" if html else json.dumps(value).encode())
        self.is_redirect = False

    def json(self):
        return json.loads(self.content)


class ScopeIsolationTest(unittest.TestCase):
    def test_scopes_and_get_post_semantics(self):
        rows = _scoped_queries(source())
        self.assertEqual([x[0] for x in rows],
                         ["datetime_only", "bbox_datetime", "simplified_2m_datetime"])
        self.assertEqual([set(x[1]) for x in rows],
                         [set(("collections", "datetime", "fields", "limit")),
                          set(("collections", "datetime", "fields", "limit", "bbox")),
                          set(("collections", "datetime", "fields", "limit", "intersects"))])
        for _, query in rows:
            get = _get_params(query)
            self.assertEqual(get["datetime"], query["datetime"])
            self.assertEqual(get["collections"], query["collections"][0])
            self.assertEqual(get["limit"], "1")
            self.assertEqual(get["fields"], "-assets,-links")
            if "bbox" in query:
                self.assertEqual([float(v) for v in get["bbox"].split(",")], query["bbox"])
            if "intersects" in query:
                self.assertEqual(json.loads(get["intersects"]), json.loads(json.dumps(query["intersects"])))

    def test_bounded_sanitized_read_only_report(self):
        calls = []
        def request(session, method, url, **kwargs):
            calls.append((method, url, kwargs))
            return Response({"type": "FeatureCollection", "features": [], "links": []})
        with patch("scripts.probe_sentinel_geographic_scope_isolation._catalogue_preflight",
                   return_value={"_search_links": [
                       {"method": "GET", "_url": BASE + "/search"},
                       {"method": "POST", "_url": BASE + "/search"}]}), \
             patch("scripts.probe_sentinel_geographic_scope_isolation._request", side_effect=request):
            report = run_isolation(source(), object(), pace=False)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(len(calls), 6)
        self.assertEqual([c[0] for c in calls], ["GET", "POST"] * 3)
        self.assertTrue(all(c[1] == BASE + "/search" for c in calls))
        self.assertTrue(all(row["comparable_feature_counts"] for row in report["comparison"]))
        self.assertEqual(report["safety"]["item_search_requests_attempted"], 6)
        self.assertEqual(report["safety"]["asset_requests"], 0)
        self.assertFalse(report["safety"]["event_geometries_persisted"])
        serialized = json.dumps(report)
        for forbidden in ('"coordinates"', '"bbox"', '"assets"', '"ids"', '"response_url"'):
            self.assertNotIn(forbidden, serialized)

    def test_mixed_html_and_transport_are_inconclusive(self):
        counter = [0]
        def request(session, method, url, **kwargs):
            counter[0] += 1
            if counter[0] == 2:
                return Response(html=True)
            if counter[0] == 3:
                raise requests.ConnectionError("example secret? never persist")
            return Response({"type": "FeatureCollection", "features": [], "links": []})
        with patch("scripts.probe_sentinel_geographic_scope_isolation._catalogue_preflight",
                   return_value={"_search_links": [
                       {"method": "GET", "_url": BASE + "/search"},
                       {"method": "POST", "_url": BASE + "/search"}]}), \
             patch("scripts.probe_sentinel_geographic_scope_isolation._request", side_effect=request):
            report = run_isolation(source(), object(), pace=False)
        self.assertEqual(report["comparison"][0]["post"]["outcome"], "http_200_non_json")
        self.assertEqual(report["comparison"][1]["get"]["outcome"], "transport_error")
        self.assertIsNone(report["comparison"][0]["comparable_feature_counts"])
        self.assertNotIn("example secret", json.dumps(report))

    def test_invalid_queries_rejected_before_io(self):
        for mutate in (
            lambda s: s.pop("datetime"),
            lambda s: s.update(collections=["sentinel-1-grd"]),
            lambda s: s.update(ids=["x"]),
            lambda s: s.update(intersects={"type": "Point", "coordinates": [18, 63]}),
        ):
            q = source()
            mutate(q)
            with self.assertRaises((ValueError, TypeError)):
                run_isolation(q, object(), pace=False)


if __name__ == "__main__":
    unittest.main()
