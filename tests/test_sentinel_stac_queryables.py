import unittest
from unittest.mock import Mock

from scripts.probe_sentinel_stac_queryables import (
    COLLECTIONS,
    ROOT,
    allowed_url,
    collect,
    schema_properties,
)


class QueryablesDiagnosticTests(unittest.TestCase):
    def test_only_fixed_metadata_endpoints_are_allowed(self):
        self.assertTrue(allowed_url(f"{ROOT}"))
        for collection in COLLECTIONS:
            self.assertTrue(allowed_url(f"{ROOT}/collections/{collection}"))
            self.assertTrue(allowed_url(f"{ROOT}/collections/{collection}/queryables"))
        self.assertFalse(allowed_url(f"{ROOT}/search"))
        self.assertFalse(allowed_url(f"{ROOT}/collections/sentinel-2-l2a/items"))
        self.assertFalse(allowed_url("https://example.com/v1"))
        self.assertFalse(allowed_url(f"{ROOT}/collections/sentinel-2-l2a/queryables?x=1"))

    def test_schema_properties_supports_standard_and_defs_shapes(self):
        self.assertEqual(schema_properties({"properties": {"grid:code": {"type": "string"}}}), {"grid:code": {"type": "string"}})
        wrapped = {"$defs": {"queryables": {"properties": {"datetime": {"type": "string"}}}}}
        self.assertIn("datetime", schema_properties(wrapped))

    def test_collection_fields_are_reported_independently(self):
        session = Mock()
        payloads = {
            f"{ROOT}": {"conformsTo": []},
            f"{ROOT}/collections/sentinel-2-l1c": {"id": "sentinel-2-l1c"},
            f"{ROOT}/collections/sentinel-2-l1c/queryables": {"properties": {"grid:code": {"type": "string"}, "datetime": {"type": "string"}}},
            f"{ROOT}/collections/sentinel-2-l2a": {"id": "sentinel-2-l2a"},
            f"{ROOT}/collections/sentinel-2-l2a/queryables": {"properties": {"s2:mgrs_tile": {"type": "string"}}},
        }
        def get(url, **kwargs):
            response = Mock()
            response.status_code = 200
            response.is_redirect = False
            response.json.return_value = payloads[url]
            response.raise_for_status.return_value = None
            return response
        session.get.side_effect = get
        report, raw = collect(session)
        self.assertEqual(report["status"], "complete")
        self.assertTrue(report["collections"]["sentinel-2-l1c"]["fields_of_interest"]["grid:code"])
        self.assertFalse(report["collections"]["sentinel-2-l1c"]["fields_of_interest"]["s2:mgrs_tile"])
        self.assertTrue(report["collections"]["sentinel-2-l2a"]["fields_of_interest"]["s2:mgrs_tile"])
        self.assertFalse(report["collections"]["sentinel-2-l2a"]["fields_of_interest"]["grid:code"])
        self.assertEqual(report["safety"]["item_search_requests"], 0)
        self.assertEqual(session.get.call_count, 5)
        for call in session.get.call_args_list:
            self.assertFalse(call.kwargs["allow_redirects"])


if __name__ == "__main__":
    unittest.main()
