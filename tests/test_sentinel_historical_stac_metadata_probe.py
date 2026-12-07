import unittest
from unittest.mock import Mock

import requests

from scripts import probe_sentinel_historical_stac_metadata as probe


class HistoricalStacMetadataProbeTests(unittest.TestCase):
    def test_all_five_reference_names_parse_expected_dates_and_tiles(self):
        expected = {
            "S2AT33VWKL1C160721102059MS": ("2016-07-21", "33VWK"),
            "S2B170701102023T34VDR_S2MSI1C_170701102023": ("2017-07-01", "34VDR"),
            "S2A180624103022T34VDR_S2MSI1C_180624141219": ("2018-06-24", "34VDR"),
            "S2B_MSI_20190721T121512_A012389_T34VDR": ("2019-07-21", "34VDR"),
            "S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR": ("2020-06-25", "34VDR"),
        }
        for raw, (day, tile) in expected.items():
            with self.subTest(raw=raw):
                parsed = probe.parse_reference(raw)
                self.assertEqual(parsed["raw_reference"], raw)
                self.assertEqual(parsed["sensing_date_candidate"], day)
                self.assertEqual(parsed["mgrs_tile_candidate"], tile)
                self.assertEqual(parsed["parse_status"], "date_and_tile_candidate")

    def test_unparseable_identifier_does_not_make_network_request(self):
        session = Mock()
        result = probe.search_reference(
            session,
            probe.parse_reference("unknown-reference"),
        )
        self.assertEqual(result["status"], "unresolved")
        self.assertEqual(result["candidate_count"], 0)
        session.post.assert_not_called()

    def test_search_is_fixed_endpoint_and_metadata_query_only(self):
        session = Mock()
        response = Mock()
        response.status_code = 200
        response.is_redirect = False
        response.json.return_value = {
            "features": [{
                "id": "sample-item",
                "collection": "sentinel-2-l1c",
                "properties": {
                    "datetime": "2017-07-01T10:20:23Z",
                    "platform": "sentinel-2b",
                    "s2:mgrs_tile": "34VDR",
                    "processing:level": "L1C",
                },
                "bbox": [18.0, 63.0, 20.0, 64.0],
                "geometry": {"type": "Polygon", "coordinates": []},
                "assets": {"visual": {"href": "https://example.test/visual.jp2"}},
                "links": [{"rel": "self", "href": "https://example.test/item.json"}],
            }]
        }
        session.post.return_value = response

        result = probe.search_reference(
            session,
            probe.parse_reference("S2B170701102023T34VDR_S2MSI1C_170701102023"),
        )

        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["candidates"][0]["item_id"], "sample-item")
        self.assertNotIn("assets", result["candidates"][0])
        self.assertNotIn("links", result["candidates"][0])
        args, kwargs = session.post.call_args
        self.assertEqual(args[0], probe.STAC_SEARCH)
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(kwargs["json"]["query"]["s2:mgrs_tile"]["eq"], "34VDR")
        self.assertEqual(kwargs["json"]["fields"]["exclude"], ["assets", "links"])
        self.assertEqual(
            kwargs["json"]["datetime"],
            "2017-07-01T00:00:00Z/2017-07-02T00:00:00Z",
        )

    def test_multiple_candidates_are_ambiguous(self):
        session = Mock()
        response = Mock()
        response.status_code = 200
        response.is_redirect = False
        response.json.return_value = {"features": [
            {"id": "one", "properties": {}},
            {"id": "two", "properties": {}},
        ]}
        session.post.return_value = response
        result = probe.search_reference(
            session,
            probe.parse_reference("S2B170701102023T34VDR_S2MSI1C_170701102023"),
        )
        self.assertEqual(result["status"], "ambiguous")
        self.assertEqual(result["candidate_count"], 2)

    def test_redirect_is_rejected_without_following(self):
        session = Mock()
        response = Mock()
        response.status_code = 302
        response.is_redirect = True
        session.post.return_value = response
        result = probe.search_reference(
            session,
            probe.parse_reference("S2B170701102023T34VDR_S2MSI1C_170701102023"),
        )
        self.assertEqual(result["status"], "request_rejected_redirect")
        self.assertEqual(session.post.call_count, 1)
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])

    def test_http_errors_are_sanitized(self):
        session = Mock()
        session.post.side_effect = requests.Timeout("private URL and token")
        result = probe.search_reference(
            session,
            probe.parse_reference("S2B170701102023T34VDR_S2MSI1C_170701102023"),
        )
        self.assertEqual(result["status"], "request_error")
        self.assertEqual(result["error_type"], "Timeout")
        self.assertNotIn("private URL", str(result))

    def test_default_report_contains_all_five_unique_references(self):
        session = Mock()
        response = Mock()
        response.status_code = 200
        response.is_redirect = False
        response.json.return_value = {"features": []}
        session.post.return_value = response

        report = probe.collect_report(session)

        self.assertEqual(report["references_checked"], 5)
        self.assertEqual(
            [item["raw_reference"] for item in report["results"]],
            list(probe.REFERENCE_IDS),
        )
        self.assertTrue(all(item["status"] == "unresolved" for item in report["results"]))
        self.assertEqual(report["asset_get_requests"], 0)
        self.assertEqual(report["raster_requests"], 0)
        self.assertEqual(report["azure_writes"], 0)

    def test_report_declares_no_asset_or_raster_requests(self):
        session = Mock()
        report = probe.collect_report(session, references=("unparseable",))
        self.assertEqual(report["references_checked"], 1)
        self.assertEqual(report["asset_links_followed"], 0)
        self.assertEqual(report["asset_get_requests"], 0)
        self.assertEqual(report["quicklook_requests"], 0)
        self.assertEqual(report["raster_requests"], 0)
        self.assertEqual(report["azure_writes"], 0)


if __name__ == "__main__":
    unittest.main()
