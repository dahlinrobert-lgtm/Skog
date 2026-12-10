import json
import unittest

import requests

from scripts.probe_sentinel_transport_contract import (
    _request_shape,
    run_contract_diagnostics,
    transport_error_summary,
)

NEW = "https://stac.opensearch.dataspace.copernicus.eu/v1"
OLD = "https://stac.dataspace.copernicus.eu/v1"


class FakeResponse:
    def __init__(self, payload, url, status=200, headers=None):
        self.url = url
        self.status_code = status
        self.is_redirect = status in {301, 302, 307, 308}
        self.headers = {"Content-Type": "application/geo+json", "Server": "test"}
        self.headers.update(headers or {})
        self.content = json.dumps(payload).encode("utf-8")
        self._payload = payload

    def json(self):
        return self._payload


def sample_query():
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


def landing(base):
    return {
        "type": "Catalog",
        "id": "stac-fastapi-opensearch",
        "stac_version": "1.1.0",
        "links": [
            {"rel": "search", "href": f"{base}/search", "method": "GET", "type": "application/geo+json"},
            {"rel": "search", "href": f"{base}/search", "method": "POST", "type": "application/geo+json"},
            {"rel": "service-desc", "href": f"{base}/api"},
        ],
    }


class FakeSession:
    def __init__(self):
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        if url.endswith("/api"):
            spec = {
                "openapi": "3.0.2",
                "paths": {
                    "/search": {
                        "get": {"parameters": [
                            {"name": "collections", "in": "query"},
                            {"name": "intersects", "in": "query"},
                            {"name": "datetime", "in": "query"},
                            {"name": "fields", "in": "query"},
                        ]},
                        "post": {"requestBody": {"content": {"application/json": {}}}},
                    }
                },
            }
            return FakeResponse(spec, url, headers={"Content-Type": "application/vnd.oai.openapi+json"})
        if url.endswith("/collections/sentinel-2-l2a"):
            return FakeResponse({"id": "sentinel-2-l2a", "type": "Collection"}, url)
        if url.endswith("/"):
            base = NEW if "opensearch" in url else OLD
            return FakeResponse(landing(base), url, headers={"Content-Type": "application/json"})
        if url.endswith("/search"):
            return FakeResponse({"type": "FeatureCollection", "features": [], "links": []}, url)
        raise AssertionError(f"unexpected request path: {url}")


class SentinelTransportContractTests(unittest.TestCase):
    def test_reads_advertised_methods_and_openapi_then_runs_bounded_probes(self):
        client = FakeSession()
        query = sample_query()
        report = run_contract_diagnostics(
            [query, query, query],
            client,
            new_api_base=NEW,
            legacy_api_base=OLD,
            sample_indices=(6, 9, 11),
        )

        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["contract_comparison"]["advertised_search_methods"], ["GET", "POST"])
        self.assertEqual(report["contract_comparison"]["openapi_search_methods"], ["GET", "POST"])
        self.assertEqual(report["contract_comparison"]["advertised_methods_missing_from_openapi"], [])
        self.assertEqual(len(report["new_endpoint_diagnostics"]), 3)
        self.assertEqual(report["new_endpoint_diagnostics"][0]["post"]["outcome"], "feature_collection")
        self.assertEqual(report["new_endpoint_diagnostics"][0]["get"]["outcome"], "feature_collection")
        self.assertEqual(report["legacy_control"]["status"], "probed")
        self.assertEqual(len(client.calls), 12)
        self.assertEqual(report["safety"]["asset_requests"], 0)
        self.assertFalse(report["safety"]["raw_request_urls_persisted"])

        serialized = json.dumps(report)
        for forbidden in ('"coordinates"', '"intersects"', '"request_url"', '"response_body"', '"asset_href"'):
            self.assertNotIn(forbidden, serialized)

    def test_request_shape_records_sizes_and_parameter_names_not_values(self):
        query = sample_query()
        post = _request_shape("POST", f"{NEW}/search", query)
        get = _request_shape("GET", f"{NEW}/search", query)
        self.assertGreater(post["json_body_bytes"], 0)
        self.assertEqual(post["query_parameter_names"], [])
        self.assertEqual(get["json_body_bytes"], 0)
        self.assertGreater(get["encoded_url_bytes"], len(f"{NEW}/search"))
        self.assertEqual(
            get["query_parameter_names"],
            ["collections", "datetime", "fields", "intersects", "limit"],
        )
        self.assertNotIn("coordinates", json.dumps({"post": post, "get": get}))

    def test_classifies_nested_connection_error_without_persisting_message(self):
        from urllib3.exceptions import ProtocolError
        exc = requests.ConnectionError(ProtocolError("private URL or transport details"))
        summary = transport_error_summary(exc)
        self.assertEqual(summary["category"], "connection_reset_or_remote_close")
        self.assertIn("ProtocolError", summary["exception_chain"])
        self.assertNotIn("private URL", json.dumps(summary))

    def test_unadvertised_method_is_not_probed(self):
        class GetOnlySession(FakeSession):
            def request(self, method, url, **kwargs):
                if url.endswith("/"):
                    base = NEW if "opensearch" in url else OLD
                    payload = landing(base)
                    payload["links"] = [row for row in payload["links"] if row.get("method") != "POST"]
                    self.calls.append({"method": method, "url": url, **kwargs})
                    return FakeResponse(payload, url, headers={"Content-Type": "application/json"})
                return super().request(method, url, **kwargs)

        client = GetOnlySession()
        query = sample_query()
        report = run_contract_diagnostics(
            [query, query, query], client, new_api_base=NEW, legacy_api_base=OLD
        )
        self.assertEqual(report["new_endpoint_diagnostics"][0]["post"]["status"], "not_advertised")
        self.assertEqual(report["new_endpoint_diagnostics"][0]["get"]["outcome"], "feature_collection")
        self.assertNotIn("POST", report["contract_comparison"]["advertised_search_methods"])


if __name__ == "__main__":
    unittest.main()
