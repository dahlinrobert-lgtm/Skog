import unittest
from datetime import date
from unittest.mock import Mock, patch

from scripts.probe_sentinel_planned_harvest_stac import (
    ProbeHttpError,
    compact_item,
    spatial_coverage_metrics,
    parse_incoming_date,
    run_probe,
    request_with_retry,
    search_collection,
    select_representative_events,
    stac_query_body,
    summarize_acquisition_group_coverage,
)


def polygon(x0, y0, x1, y1):
    return {
        "type": "Polygon",
        "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]],
    }


class SentinelPlannedHarvestProbeTests(unittest.TestCase):
    def make_features(self):
        features = []
        for municipality, count, offset in (("2580", 8, 18.0), ("2582", 6, 20.0)):
            for index in range(count):
                features.append({
                    "type": "Feature",
                    "id": f"{municipality}-{index}",
                    "properties": {
                        "Kommunnr": municipality,
                        "Inkomdatum": 1790000000000 + index * 86400000,
                    },
                    "geometry": polygon(offset + index * 0.001, 63.0, offset + index * 0.0015, 63.0005),
                })
        return features

    def test_selects_five_deterministic_events_across_both_municipalities(self):
        features = self.make_features()
        first = select_representative_events(features)
        second = select_representative_events(list(reversed(features)))
        self.assertEqual(len(first), 5)
        self.assertEqual([x["event_id"] for x in first], [x["event_id"] for x in second])
        self.assertEqual({x["municipality"] for x in first}, {"2580", "2582"})
        self.assertEqual(sum(x["municipality"] == "2580" for x in first), 3)
        self.assertEqual(sum(x["municipality"] == "2582" for x in first), 2)
        self.assertTrue(all(x["time_anchor_kind"] == "provisional_incoming_plus_42_days" for x in first))

    def test_missing_incoming_date_is_not_replaced_with_an_assumed_date(self):
        self.assertIsNone(parse_incoming_date(None))
        features = self.make_features()
        initially_selected = select_representative_events(features)
        selected_event_id = initially_selected[0]["event_id"]
        feature_by_id = {feature["id"]: feature for feature in features}
        feature_by_id[selected_event_id]["properties"]["Inkomdatum"] = None

        selected = select_representative_events(features)
        first_event = next(x for x in selected if x["event_id"] == selected_event_id)
        self.assertIsNone(first_event["incoming_date"])
        self.assertEqual(first_event["time_anchor_kind"], "unavailable")
        self.assertIsNone(first_event["provisional_anchor"])

    def test_query_uses_polygon_and_explicit_provisional_window(self):
        body = stac_query_body("sentinel-2-l2a", polygon(18, 63, 18.1, 63.1), date(2026, 6, 1))
        self.assertEqual(body["collections"], ["sentinel-2-l2a"])
        self.assertEqual(body["datetime"], "2026-05-18T00:00:00Z/2026-07-14T00:00:00Z")
        self.assertIn("intersects", body)
        self.assertEqual(body["fields"]["exclude"], ["assets", "links"])

    def test_stac_inventory_never_requests_assets_and_rejects_redirect(self):
        session = Mock()
        response = Mock()
        response.is_redirect = False
        response.url = "https://stac.dataspace.copernicus.eu/v1/search"
        response.json.return_value = {
            "features": [{
                "id": "scene-1",
                "collection": "sentinel-2-l2a",
                "properties": {"datetime": "2026-06-02T10:00:00Z", "eo:cloud_cover": 12.5},
                "bbox": [18, 63, 18.1, 63.1],
                "geometry": polygon(18, 63, 18.1, 63.1),
                "assets": {"visual": {"href": "https://example.invalid/asset"}},
            }],
            "links": [],
        }
        session.request.return_value = response
        result = search_collection(session, "sentinel-2-l2a", polygon(18, 63, 18.1, 63.1), date(2026, 6, 1))
        self.assertEqual(result["item_count"], 1)
        self.assertNotIn("assets", result["items"][0])
        self.assertEqual(session.request.call_args.kwargs["allow_redirects"], False)
        self.assertEqual(session.request.call_args.kwargs["json"]["fields"]["exclude"], ["assets", "links"])



    def test_spatial_coverage_measures_full_partial_and_zero_overlap(self):
        event = polygon(18.0, 63.0, 18.02, 63.02)
        full = spatial_coverage_metrics(event, polygon(17.99, 62.99, 18.03, 63.03))
        partial = spatial_coverage_metrics(event, polygon(18.0, 63.0, 18.01, 63.02))
        none = spatial_coverage_metrics(event, polygon(18.03, 63.03, 18.04, 63.04))

        self.assertEqual(full["spatial_coverage_status"], "measured")
        self.assertAlmostEqual(full["event_polygon_coverage_percent"], 100.0, places=3)
        self.assertGreater(full["event_polygon_area_m2"], 0)
        self.assertGreater(full["intersection_area_m2"], 0)
        self.assertAlmostEqual(partial["event_polygon_coverage_percent"], 50.0, delta=0.1)
        self.assertEqual(none["spatial_coverage_status"], "measured")
        self.assertEqual(none["intersection_area_m2"], 0.0)
        self.assertEqual(none["event_polygon_coverage_percent"], 0.0)

    def test_spatial_coverage_marks_missing_or_invalid_geometry_unavailable(self):
        event = polygon(18.0, 63.0, 18.02, 63.02)
        missing = spatial_coverage_metrics(event, None)
        invalid = spatial_coverage_metrics(event, {
            "type": "Polygon",
            "coordinates": [[[18, 63], [18.02, 63.02], [18, 63.02], [18.02, 63], [18, 63]]],
        })

        self.assertEqual(missing["spatial_coverage_status"], "unavailable")
        self.assertEqual(missing["spatial_coverage_reason"], "missing_item_geometry")
        self.assertIsNone(missing["event_polygon_coverage_percent"])
        self.assertEqual(invalid["spatial_coverage_status"], "unavailable")
        self.assertEqual(invalid["spatial_coverage_reason"], "invalid_item_geometry")
        self.assertIsNone(invalid["intersection_area_m2"])

    def test_compact_item_keeps_only_hash_and_derived_coverage_not_geometry(self):
        event = polygon(18.0, 63.0, 18.02, 63.02)
        footprint = polygon(18.0, 63.0, 18.01, 63.02)
        compact = compact_item({
            "id": "scene-coverage",
            "properties": {"datetime": "2026-06-02T10:00:00Z"},
            "geometry": footprint,
        }, "sentinel-2-l2a", event)

        self.assertEqual(compact["spatial_coverage_status"], "measured")
        self.assertIsNotNone(compact["geometry_sha256"])
        self.assertNotIn("geometry", compact)
        self.assertNotIn("coordinates", compact)

    def test_sentinel1_adjacent_slices_union_to_full_event_coverage(self):
        event = polygon(18.0, 63.0, 18.02, 63.02)
        common = {
            "collection": "sentinel-1-grd",
            "properties": {
                "platform": "sentinel-1a",
                "sat:orbit_state": "ascending",
                "sat:relative_orbit": 123,
                "sar:instrument_mode": "IW",
                "sar:polarizations": ["VV", "VH"],
            },
        }
        left = {
            **common,
            "id": "s1-left",
            "properties": {**common["properties"], "datetime": "2025-04-29T10:00:00Z"},
            "geometry": polygon(18.0, 63.0, 18.01, 63.02),
        }
        right = {
            **common,
            "id": "s1-right",
            "properties": {**common["properties"], "datetime": "2025-04-29T10:00:25Z"},
            "geometry": polygon(18.01, 63.0, 18.02, 63.02),
        }

        groups = summarize_acquisition_group_coverage([left, right], "sentinel-1-grd", event)

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["item_count"], 2)
        self.assertEqual(groups[0]["union_coverage_status"], "measured")
        self.assertAlmostEqual(groups[0]["union_event_polygon_coverage_percent"], 100.0, delta=0.1)
        self.assertEqual(groups[0]["relative_orbit"], 123)
        self.assertNotIn("geometry", groups[0])
        self.assertNotIn("coordinates", groups[0])

    def test_sentinel1_scenes_with_different_orbits_are_not_union_grouped(self):
        event = polygon(18.0, 63.0, 18.02, 63.02)
        items = []
        for item_id, orbit in (("s1-orbit-a", 123), ("s1-orbit-b", 124)):
            items.append({
                "id": item_id,
                "properties": {
                    "datetime": "2025-04-29T10:00:00Z",
                    "platform": "sentinel-1a",
                    "sat:orbit_state": "ascending",
                    "sat:relative_orbit": orbit,
                    "sar:instrument_mode": "IW",
                    "sar:polarizations": ["VV", "VH"],
                },
                "geometry": polygon(18.0, 63.0, 18.01, 63.02),
            })

        groups = summarize_acquisition_group_coverage(items, "sentinel-1-grd", event)

        self.assertEqual(len(groups), 2)
        self.assertEqual({group["relative_orbit"] for group in groups}, {123, 124})
        self.assertTrue(all(group["item_count"] == 1 for group in groups))

    @patch("scripts.probe_sentinel_planned_harvest_stac.sleep")
    def test_http_errors_expose_safe_status_and_request_context(self, mocked_sleep):
        from requests import HTTPError

        for status_code in (400, 429, 503):
            with self.subTest(status_code=status_code):
                session = Mock()
                response = Mock()
                response.is_redirect = False
                response.status_code = status_code
                response.raise_for_status.side_effect = HTTPError(
                    "private response details", response=response
                )
                session.request.return_value = response

                with self.assertRaises(ProbeHttpError) as raised:
                    search_collection(
                        session, "sentinel-2-l2a",
                        polygon(18, 63, 18.1, 63.1), date(2026, 6, 1)
                    )

                diagnostic = raised.exception.diagnostic()
                self.assertEqual(diagnostic["phase"], "stac_search")
                self.assertEqual(diagnostic["collection"], "sentinel-2-l2a")
                self.assertEqual(diagnostic["page"], 1)
                self.assertEqual(diagnostic["method"], "POST")
                self.assertEqual(diagnostic["http_status"], status_code)
                self.assertNotIn("private response details", str(raised.exception))
                self.assertNotIn("url", diagnostic)
                self.assertNotIn("response", diagnostic)
                self.assertEqual(
                    session.request.call_count,
                    4 if status_code in (429, 503) else 1,
                )

    @patch("scripts.probe_sentinel_planned_harvest_stac.sleep")
    def test_http_failure_does_not_continue_to_later_pages(self, mocked_sleep):
        from requests import HTTPError

        session = Mock()
        response = Mock()
        response.is_redirect = False
        response.status_code = 429
        response.raise_for_status.side_effect = HTTPError("rate limited", response=response)
        session.request.return_value = response

        with self.assertRaises(ProbeHttpError):
            search_collection(
                session, "sentinel-1-grd",
                polygon(18, 63, 18.1, 63.1), date(2026, 6, 1)
            )
        self.assertEqual(session.request.call_count, 4)
        self.assertEqual(mocked_sleep.call_count, 3)

    def test_probe_records_provisional_anchor_and_safety_counters(self):
        prepared = {
            "source_snapshot_id": "test-snapshot",
            "source_captured_at_utc": "2026-12-02T18:07:27Z",
            "source_state_sha256": "abc",
            "geojson": {"features": self.make_features()},
        }
        fake_session = Mock()
        fake_session.headers = {}
        with patch("scripts.probe_sentinel_planned_harvest_stac.prepare_events", return_value=prepared), patch(
            "scripts.probe_sentinel_planned_harvest_stac.search_collection",
            return_value={"status": "complete", "item_count": 0, "items": [], "pages": 1},
        ):
            report = run_probe("unused", session=fake_session)
        self.assertEqual(report["event_count"], 5)
        self.assertEqual(report["asset_requests"], 0)
        self.assertEqual(report["raster_downloads"], 0)
        self.assertEqual(report["azure_writes"], 0)
        self.assertEqual(report["customer_publication"], False)
        self.assertTrue(all(event["time_anchor_kind"] == "provisional_incoming_plus_42_days" for event in report["events"]))


    @patch("scripts.probe_sentinel_planned_harvest_stac.sleep")
    @patch("scripts.probe_sentinel_planned_harvest_stac.random.uniform", return_value=0.25)
    def test_retries_429_then_succeeds(self, _jitter, mocked_sleep):
        session = Mock()
        limited = Mock()
        limited.status_code = 429
        limited.headers = {"Retry-After": "3"}
        limited.raise_for_status.side_effect = __import__("requests").HTTPError(
            "rate limited", response=limited
        )
        success = Mock()
        success.status_code = 200
        success.headers = {}
        success.raise_for_status.return_value = None
        session.request.side_effect = [limited, success]

        result = request_with_retry(session, "POST", "https://stac.example/search", json_body={"limit": 1})
        self.assertIs(result, success)
        self.assertEqual(session.request.call_count, 2)
        mocked_sleep.assert_called_once_with(3.0)

    @patch("scripts.probe_sentinel_planned_harvest_stac.sleep")
    @patch("scripts.probe_sentinel_planned_harvest_stac.random.uniform", return_value=0.5)
    def test_retries_transient_503_with_bounded_exponential_backoff(self, _jitter, mocked_sleep):
        from requests import HTTPError

        session = Mock()
        failures = []
        for _ in range(4):
            response = Mock()
            response.status_code = 503
            response.headers = {}
            response.raise_for_status.side_effect = HTTPError("temporary", response=response)
            failures.append(response)
        session.request.side_effect = failures

        with self.assertRaises(HTTPError):
            request_with_retry(session, "GET", "https://stac.example/search", json_body=None)
        self.assertEqual(session.request.call_count, 4)
        self.assertEqual([call.args[0] for call in mocked_sleep.call_args_list], [1.5, 2.5, 4.5])

    @patch("scripts.probe_sentinel_planned_harvest_stac.sleep")
    def test_does_not_retry_permanent_400(self, mocked_sleep):
        from requests import HTTPError

        session = Mock()
        response = Mock()
        response.status_code = 400
        response.headers = {}
        response.raise_for_status.side_effect = HTTPError("bad request", response=response)
        session.request.return_value = response

        with self.assertRaises(HTTPError):
            request_with_retry(session, "POST", "https://stac.example/search", json_body={})
        session.request.assert_called_once()
        mocked_sleep.assert_not_called()

    def test_retry_after_is_capped(self):
        from scripts.probe_sentinel_planned_harvest_stac import retry_delay_seconds

        response = Mock()
        response.headers = {"Retry-After": "9999"}
        self.assertEqual(retry_delay_seconds(response, 0), 120)


if __name__ == "__main__":
    unittest.main()
