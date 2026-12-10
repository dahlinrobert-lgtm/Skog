import json
import tempfile
import unittest
from pathlib import Path

from scripts.probe_sentinel_known_item_positive_control import (
    COLLECTION, run_positive_control, select_known_item,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"


class Response:
    def __init__(self, payload, url):
        self.status_code = 200
        self.is_redirect = False
        self.url = url
        self.headers = {"Content-Type": "application/geo+json"}
        self.content = json.dumps(payload).encode()
    def json(self):
        return json.loads(self.content)


class Session:
    def __init__(self, returned_id):
        self.calls = []
        self.returned_id = returned_id
    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if url.endswith("/"):
            return Response({"type":"Catalog","id":"test","stac_version":"1.1.0",
                "links":[{"rel":"search","href":BASE+"/search","method":"GET"},
                         {"rel":"search","href":BASE+"/search","method":"POST"}]}, url)
        if url.endswith("/collections/sentinel-2-l2a"):
            return Response({"id":COLLECTION}, url)
        return Response({"type":"FeatureCollection","features":[{"type":"Feature","id":self.returned_id}],"links":[]}, url)


class PositiveControlTests(unittest.TestCase):
    def fixture(self, path):
        path.write_text(json.dumps({"known-s2-item":{"collection":COLLECTION,"acquired_at":"2026-11-25T10:12:51Z"}}))
    def test_selects_known_item_without_exposing_id(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p)
            item_id, acquired=select_known_item(p)
            self.assertEqual(item_id,"known-s2-item")
            self.assertTrue(acquired.startswith("2026-11-25"))
    def test_get_and_post_confirm_exact_item(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p)
            client=Session("known-s2-item")
            report=run_positive_control(p,client,pace=False)
            self.assertEqual(report["status"],"positive_control_passed")
            self.assertEqual([x["method"] for x in report["diagnostics"]],["GET","POST"])
            self.assertTrue(all(x["expected_item_returned"] for x in report["diagnostics"]))
            self.assertNotIn("known-s2-item",json.dumps(report))
            self.assertEqual(len(client.calls),4)
    def test_wrong_item_does_not_pass_positive_control(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"scene.json"; self.fixture(p)
            report=run_positive_control(p,Session("different-item"),pace=False)
            self.assertEqual(report["status"],"positive_control_not_confirmed")


if __name__ == "__main__":
    unittest.main()
