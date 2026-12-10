import json
import unittest

from scripts.probe_sentinel_item_search_transport import (
    build_get_params,
    run_transport_diagnostics,
)


HOST = "https://stac.opensearch.dataspace.copernicus.eu/v1"


class FakeResponse:
    def __init__(self, payload, url, status=200, content_type=None):
        self.url = url
        self.status_code = status
        self.is_redirect = status in {301, 302, 307, 308}
        if payload is None:
            self.content = b"<html>temporary upstream error</html>"
            self.headers = {"Content-Type": content_type or "text/html; charset=utf-8", "Server": "test-edge", "Via": "test-proxy", "X-Request-Id": "synthetic-request-id"}
        else:
            self.content = json.dumps(payload).encode("utf-8")
            self.headers = {"Content-Type": content_type or "application/geo+json", "Server": "test-edge", "Via": "test-proxy", "X-Request-Id": "synthetic-request-id"}

    def json(self):
        if self.headers["Content-Type"].startswith("text/html"):
            raise ValueError("not JSON")
        return json.loads(self.content.decode("utf-8"))


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        return self.responses.pop(0)


def query():
    return {
        "collections": ["sentinel-2-l2a"],
        "datetime": "2022-03-07T00:00:00Z/2022-09-05T23:59:59Z",
        "intersects": {
            "type": "Polygon",
            "coordinates": [[[18.0, 63.0], [18.1, 63.0], [18.1, 63.1], [18.0, 63.0]]],
        },
        "limit": 100,
        "fields": {"exclude": ["assets", "links"]},
    }


def preflight_responses():
    landing = {
        "type": "Catalog",
        "id": "stac-fastapi",
        "stac_version": "1.1.0",
        "links": [{"rel": "search", "href": f"{HOST}/search", "method": "POST"}],
    }
    collection = {"id": "sentinel-2-l2a", "type": "Collection"}
    return [
        FakeResponse(landing, f"{HOST}/"),
        FakeResponse(collection, f"{HOST}/collections/sentinel-2-l2a"),
    ]


class SentinelTransportDiagnosticTests(unittest.TestCase):
    def test_get_params_preserve_query_semantics_without_raw_url(self):
        source = query()
        params = build_get_params(source)
        self.assertEqual(params["collections"], "sentinel-2-l2a")
        self.assertEqual(params["datetime"], source["datetime"])
        self.assertEqual(json.loads(params["intersects"]), source["intersects"])
        self.assertEqual(params["limit"], "100")
        self.assertEqual(params["fields"], "-assets,-links")
        self.assertNotIn("coordinates", params)

    def test_compares_post_and_get_for_each_of_three_queries(self):
        feature_collection = {"type": "FeatureCollection", "features": [], "links": []}
        responses = preflight_responses() + [
            FakeResponse(feature_collection, f"{HOST}/search") for _ in range(6)
        ]
        client = FakeSession(responses)
        source = query()
        report = run_transport_diagnostics([source, source, source], client)

        self.assertEqual(report["status"], "complete")
        self.assertEqual(len(report["diagnostics"]), 3)
        self.assertEqual(len(client.calls), 8)
        self.assertEqual([call["method"] for call in client.calls[2:]], ["POST", "GET"] * 3)
        self.assertEqual(client.calls[2]["json"], source)
        self.assertIsNone(client.calls[2]["params"])
        self.assertIsNone(client.calls[3]["json"])
        self.assertEqual(json.loads(client.calls[3]["params"]["intersects"]), source["intersects"])
        self.assertEqual(report["diagnostics"][0]["post"]["outcome"], "feature_collection")
        self.assertEqual(report["diagnostics"][0]["get"]["outcome"], "feature_collection")

        serialized = json.dumps(report)
        self.assertNotIn("coordinates", serialized)
        self.assertNotIn("intersects", serialized)
        self.assertNotIn("request_url", serialized)
        self.assertNotIn("response_body", serialized)

    def test_html_responses_are_fingerprinted_without_persisting_body(self):
        responses = preflight_responses() + [
            FakeResponse(None, f"{HOST}/search") for _ in range(6)
        ]
        report = run_transport_diagnostics([query(), query(), query()], FakeSession(responses))
        for row in report["diagnostics"]:
            self.assertEqual(row["post"]["outcome"], "http_200_non_json")
            self.assertEqual(row["get"]["outcome"], "http_200_non_json")
            self.assertEqual(row["post"]["response_bytes"], len(b"<html>temporary upstream error</html>"))
            self.assertNotIn("body", row["post"])
            self.assertNotIn("content", row["post"])
            self.assertEqual(row["post"]["safe_headers"]["server"], "test-edge")
            self.assertEqual(row["post"]["safe_headers"]["via"], "test-proxy")
            self.assertEqual(row["post"]["safe_headers"]["x-request-id"], "synthetic-request-id")

    def test_rejects_missing_advertised_search_link_before_search_requests(self):
        landing = {"type": "Catalog", "id": "catalog", "links": []}
        collection = {"id": "sentinel-2-l2a"}
        client = FakeSession([
            FakeResponse(landing, f"{HOST}/"),
            FakeResponse(collection, f"{HOST}/collections/sentinel-2-l2a"),
        ])
        with self.assertRaisesRegex(RuntimeError, "no usable rel=search"):
            run_transport_diagnostics([query(), query(), query()], client)
        self.assertEqual(len(client.calls), 2)

    def test_report_contains_metadata_only_safety_invariants(self):
        feature_collection = {"type": "FeatureCollection", "features": [], "links": []}
        client = FakeSession(preflight_responses() + [
            FakeResponse(feature_collection, f"{HOST}/search") for _ in range(6)
        ])
        report = run_transport_diagnostics([query(), query(), query()], client)
        self.assertTrue(report["safety"]["metadata_only"])
        self.assertFalse(report["safety"]["request_bodies_persisted"])
        self.assertFalse(report["safety"]["response_bodies_persisted"])
        self.assertFalse(report["safety"]["event_ids_persisted"])
        self.assertFalse(report["safety"]["event_geometries_persisted"])
        self.assertEqual(report["safety"]["azure_writes"], 0)
        self.assertFalse(report["safety"]["customer_publication"])


if __name__ == "__main__":
    unittest.main()
