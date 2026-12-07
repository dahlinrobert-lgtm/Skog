import unittest
from unittest.mock import Mock, patch

import requests

from scripts import probe_sentinel_grid_code_metadata as probe


class GridCodeMetadataProbeTests(unittest.TestCase):
    def test_all_reference_tiles_map_to_stac_grid_code_format(self):
        expected = {
            "S2AT33VWKL1C160721102059MS": ("2016-07-21", "33VWK", "MGRS-33VWK"),
            "S2B170701102023T34VDR_S2MSI1C_170701102023": ("2017-07-01", "34VDR", "MGRS-34VDR"),
            "S2A180624103022T34VDR_S2MSI1C_180624141219": ("2018-06-24", "34VDR", "MGRS-34VDR"),
            "S2B_MSI_20190721T121512_A012389_T34VDR": ("2019-07-21", "34VDR", "MGRS-34VDR"),
            "S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR": ("2020-06-25", "34VDR", "MGRS-34VDR"),
        }
        for raw, values in expected.items():
            parsed = probe.parse_reference(raw)
            self.assertEqual(
                (parsed["sensing_date_candidate"], parsed["mgrs_tile_candidate"], parsed["grid_code_candidate"]),
                values,
            )
            self.assertEqual(parsed["raw_reference"], raw)

    def test_date_only_query_has_no_grid_filter_and_grid_query_uses_mapped_code(self):
        broad = probe._query_body("sentinel-2-l1c", "2017-07-01", None)
        filtered = probe._query_body("sentinel-2-l2a", "2017-07-01", "MGRS-34VDR")
        self.assertNotIn("query", broad)
        self.assertEqual(filtered["query"], {"grid:code": {"eq": "MGRS-34VDR"}})
        self.assertEqual(broad["collections"], ["sentinel-2-l1c"])
        self.assertEqual(broad["limit"], 100)
        self.assertEqual(broad["fields"]["exclude"], ["assets", "links"])

    def test_each_collection_runs_date_wide_then_grid_filtered_query(self):
        session = Mock()
        item = {
            "id": "candidate-1",
            "collection": "sentinel-2-l1c",
            "properties": {
                "datetime": "2017-07-01T10:20:23Z",
                "platform": "sentinel-2b",
                "product:type": "S2MSI1C",
                "grid:code": "MGRS-34VDR",
                "s2:mgrs_tile": "34VDR",
            },
            "bbox": [18.0, 63.0, 20.0, 64.0],
            "geometry": {"type": "Polygon", "coordinates": []},
            "assets": {"visual": {"href": "https://example.test/a.jp2"}},
            "links": [{"rel": "self", "href": "https://example.test/item.json"}],
        }
        def response():
            r = Mock()
            r.status_code = 200
            r.is_redirect = False
            r.headers = {}
            r.json.return_value = {"features": [item]}
            return r
        session.post.side_effect = [response(), response(), response(), response()]

        result = probe.probe_reference(
            session,
            probe.parse_reference("S2B170701102023T34VDR_S2MSI1C_170701102023"),
        )

        self.assertEqual(result["status"], "complete")
        self.assertEqual(session.post.call_count, 4)
        self.assertEqual(result["collection_results"]["sentinel-2-l1c"]["filtered_ids_present_in_date_only"], ["candidate-1"])
        candidate = result["collection_results"]["sentinel-2-l1c"]["grid_code_filter"]["candidates"][0]
        self.assertEqual(candidate["grid_code"], "MGRS-34VDR")
        self.assertNotIn("assets", candidate)
        self.assertNotIn("links", candidate)
        first_body = session.post.call_args_list[0].kwargs["json"]
        second_body = session.post.call_args_list[1].kwargs["json"]
        self.assertNotIn("query", first_body)
        self.assertEqual(second_body["query"]["grid:code"]["eq"], "MGRS-34VDR")
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])

    def test_exact_limit_is_marked_as_possibly_truncated(self):
        session = Mock()
        r = Mock()
        r.status_code = 200
        r.is_redirect = False
        r.headers = {}
        r.json.return_value = {"features": [{"id": str(i), "properties": {}} for i in range(probe.LIMIT)]}
        session.post.return_value = r
        result = probe._post_search(session, probe._query_body("sentinel-2-l1c", "2017-07-01", None))
        self.assertTrue(result["possibly_truncated"])
        self.assertEqual(result["candidate_count"], probe.LIMIT)

    @patch("scripts.probe_sentinel_grid_code_metadata.time.sleep")
    def test_429_retries_are_bounded_and_honor_retry_after(self, sleep):
        session = Mock()
        limited = Mock()
        limited.status_code = 429
        limited.is_redirect = False
        limited.headers = {"Retry-After": "0"}
        success = Mock()
        success.status_code = 200
        success.is_redirect = False
        success.headers = {}
        success.json.return_value = {"features": []}
        session.post.side_effect = [limited, success]
        result = probe._post_search(session, probe._query_body("sentinel-2-l1c", "2017-07-01", None))
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["attempts"], 2)
        sleep.assert_called_once_with(0.0)

    def test_redirect_is_rejected_without_following(self):
        session = Mock()
        r = Mock()
        r.status_code = 302
        r.is_redirect = True
        r.headers = {}
        session.post.return_value = r
        result = probe._post_search(session, probe._query_body("sentinel-2-l1c", "2017-07-01", None))
        self.assertEqual(result["status"], "redirect_rejected")
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])

    def test_unparseable_reference_does_not_make_requests(self):
        session = Mock()
        result = probe.probe_reference(session, probe.parse_reference("unknown-reference"))
        self.assertEqual(result["status"], "unresolved")
        session.post.assert_not_called()

    def test_report_safety_counters_are_zero_and_partial_is_explicit(self):
        session = Mock()
        session.post.side_effect = requests.Timeout("private URL")
        report = probe.collect_report(session, references=("S2B170701102023T34VDR_S2MSI1C_170701102023",))
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["references_checked"], 1)
        self.assertEqual(report["safety"]["asset_get_requests"], 0)
        self.assertEqual(report["safety"]["raster_requests"], 0)
        self.assertEqual(report["safety"]["azure_writes"], 0)
        self.assertEqual(report["safety"]["redirects_followed"], 0)
        self.assertEqual(report["logical_item_queries"], 4)


if __name__ == "__main__":
    unittest.main()
