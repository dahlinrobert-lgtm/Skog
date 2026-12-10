import unittest
from datetime import date

from shapely.geometry import Polygon, mapping

from scripts.probe_sentinel_retrospective_l2a import (
    COLLECTION,
    _coverage,
    _event_date_window,
    catalogue_preflight,
    search_event,
    select_representative_sample,
    stac_query_body,
)


def _record(record_id, day, area):
    return {
        "source_record_id": str(record_id),
        "reported_date_local": day.isoformat(),
        "reported_date_utc": f"{day.isoformat()}T00:00:00Z",
        "area_ha": area,
        "reference_tier": "source_unspecified",
        "method_regime": "2022_plus_automated_detection",
        "geometry_sha256": f"geometry-{record_id}",
    }


class FakeResponse:
    def __init__(self, payload, url="https://stac.dataspace.copernicus.eu/v1/search"):
        self._payload = payload
        self.url = url
        self.is_redirect = False
        self.status_code = 200
        self.headers = {"Content-Type": "application/geo+json"}
        self.content = b'{"type":"FeatureCollection","features":[]}'

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class InvalidJsonResponse(FakeResponse):
    def __init__(self, url="https://stac.dataspace.copernicus.eu/v1/search"):
        super().__init__(None, url)
        self.headers = {"Content-Type": "text/html; charset=utf-8"}
        self.content = b"<html>temporary upstream error</html>"

    def json(self):
        import json
        raise json.JSONDecodeError("Expecting value", self.content.decode("utf-8"), 0)


class FakeSession:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.headers = {}
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return FakeResponse(self.payloads.pop(0), url)


class RetrospectiveSentinelMetadataTests(unittest.TestCase):
    def test_new_opensearch_catalogue_preflight_reads_landing_and_collection_only(self):
        class PreflightSession:
            headers = {}
            def __init__(self): self.calls = []
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                payload = {"id": "sentinel-2-l2a", "type": "Collection"} if url.endswith("/collections/sentinel-2-l2a") else {"id": "stac-fastapi-opensearch", "stac_version": "1.1.0", "links": []}
                return FakeResponse(payload, url)
        client = PreflightSession()
        result = catalogue_preflight(client)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["collection_id"], COLLECTION)
        self.assertEqual(len(client.calls), 2)
        self.assertTrue(all(call[0] == "GET" for call in client.calls))

    def test_sample_is_deterministic_unique_and_spans_time_and_area(self):
        rows = []
        start = date(2018, 1, 1)
        for index in range(120):
            rows.append(_record(index, date.fromordinal(start.toordinal() + index * 20), (index % 17) + 0.5))
        first = select_representative_sample(rows)
        second = select_representative_sample(rows)
        self.assertEqual([row["source_record_id"] for row in first],
                         [row["source_record_id"] for row in second])
        self.assertEqual(len(first), 12)
        self.assertEqual(len({row["source_record_id"] for row in first}), 12)
        self.assertEqual(len({row["reported_date_local"] for row in first}), 12)
        self.assertGreater(len({row["area_ha"] for row in first}), 1)

    def test_sample_rejects_insufficient_population(self):
        with self.assertRaisesRegex(RuntimeError, "fewer than 12"):
            select_representative_sample([_record(i, date(2020, 1, 1), 1.0) for i in range(11)])

    def test_query_is_l2a_only_and_excludes_assets_and_links(self):
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))
        body = stac_query_body(polygon, date(2020, 6, 1))
        self.assertEqual(body["collections"], [COLLECTION])
        self.assertEqual(COLLECTION, "sentinel-2-l2a")
        self.assertEqual(body["fields"]["exclude"], ["assets", "links"])
        self.assertEqual(body["intersects"], polygon)
        self.assertIn("2020-03-03T00:00:00Z", body["datetime"])
        self.assertIn("2020-08-30T23:59:59Z", body["datetime"])

    def test_search_records_metadata_and_never_retains_assets_or_geometry(self):
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))
        item = {
            "type": "Feature",
            "id": "S2A_TEST_ITEM",
            "collection": COLLECTION,
            "geometry": polygon,
            "assets": {"B04": {"href": "https://example.invalid/raster.tif"}},
            "properties": {
                "datetime": "2020-06-01T10:20:30Z",
                "platform": "sentinel-2a",
                "eo:cloud_cover": 12.5,
                "s2:mgrs_tile": "34VDR",
                "processing:level": "L2A",
                "processing:version": "05.00",
            },
        }
        session = FakeSession([{"type": "FeatureCollection", "features": [item], "links": []}])
        result = search_event(session, polygon, date(2020, 6, 1))
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["item_count"], 1)
        self.assertEqual(result["unique_acquisition_date_count"], 1)
        self.assertEqual(result["items"][0]["item_id"], "S2A_TEST_ITEM")
        self.assertEqual(result["items"][0]["cloud_cover_scene_percent"], 12.5)
        self.assertEqual(result["items"][0]["processing_level"], "L2A")
        self.assertNotIn("assets", result["items"][0])
        self.assertNotIn("geometry", result["items"][0])
        self.assertEqual(result["items"][0]["status"], "measured")
        self.assertEqual(result["items"][0]["event_polygon_coverage_percent"], 100.0)
        self.assertEqual(session.calls[0][0], "POST")
        self.assertEqual(session.calls[0][2]["allow_redirects"], False)
        self.assertEqual(session.calls[0][2]["json"]["fields"]["exclude"], ["assets", "links"])
        self.assertEqual(session.calls[0][2]["headers"]["Accept"], "application/geo+json, application/json")
        self.assertEqual(session.calls[0][2]["headers"]["Content-Type"], "application/json")
        self.assertEqual(session.calls[0][2]["headers"]["User-Agent"], "Skog-Sentinel-Retrospective-L2A-Metadata-Pilot/1.0")

    def test_invalid_stac_json_retries_and_has_safe_response_diagnostics(self):
        from unittest.mock import patch
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))

        class InvalidJsonSession:
            headers = {}
            def __init__(self):
                self.calls = []
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                return InvalidJsonResponse(url)

        client = InvalidJsonSession()
        with patch("scripts.probe_sentinel_retrospective_l2a.sleep"):
            with self.assertRaisesRegex(
                RuntimeError,
                r"STAC Item Search page 1 JSON decode failed \(HTTP 200, content_type=text/html; charset=utf-8, response_bytes=37, body_sha256=[0-9a-f]{64}\)",
            ):
                search_event(client, polygon, date(2020, 6, 1))
        self.assertEqual(len(client.calls), 4)
        self.assertTrue(all(call[2]["allow_redirects"] is False for call in client.calls))

    def test_transient_html_response_retries_then_accepts_stac_json(self):
        from unittest.mock import patch
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))

        class SequenceSession:
            headers = {}
            def __init__(self):
                self.responses = [
                    InvalidJsonResponse(),
                    FakeResponse({"type": "FeatureCollection", "features": [], "links": []}),
                ]
                self.calls = []
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                return self.responses.pop(0)

        client = SequenceSession()
        with patch("scripts.probe_sentinel_retrospective_l2a.sleep"):
            result = search_event(client, polygon, date(2020, 6, 1))
        self.assertEqual(result["status"], "no_items")
        self.assertEqual(result["item_count"], 0)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(client.calls[0][0], "POST")
        self.assertEqual(client.calls[1][0], "POST")

    def test_search_pagination_uses_response_url_after_json_retry(self):
        from unittest.mock import patch
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))

        class PaginationSession:
            headers = {}
            def __init__(self):
                self.calls = []
                self.responses = [
                    InvalidJsonResponse("https://stac.opensearch.dataspace.copernicus.eu/v1/search"),
                    FakeResponse({
                        "type": "FeatureCollection",
                        "features": [],
                        "links": [{"rel": "next", "href": "/v1/search?page=2", "method": "GET"}],
                    }, "https://stac.opensearch.dataspace.copernicus.eu/v1/search"),
                    FakeResponse({"type": "FeatureCollection", "features": [], "links": []},
                                 "https://stac.opensearch.dataspace.copernicus.eu/v1/search?page=2"),
                ]
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                return self.responses.pop(0)

        client = PaginationSession()
        with patch("scripts.probe_sentinel_retrospective_l2a.sleep"):
            result = search_event(client, polygon, date(2020, 6, 1))
        self.assertEqual(result["status"], "no_items")
        self.assertEqual(len(client.calls), 3)
        self.assertEqual(client.calls[0][1], "https://stac.opensearch.dataspace.copernicus.eu/v1/search")
        self.assertEqual(client.calls[1][1], "https://stac.opensearch.dataspace.copernicus.eu/v1/search")
        self.assertEqual(client.calls[2][1], "https://stac.opensearch.dataspace.copernicus.eu/v1/search?page=2")

    def test_build_pilot_report_preserves_failed_event_and_returns_partial_status(self):
        from unittest.mock import patch
        from pathlib import Path
        from scripts import probe_sentinel_retrospective_l2a as pilot

        records = [
            _record(index, date(2020, 1, 1).replace(day=index), float(index))
            for index in range(1, 13)
        ]
        fake_features = [
            {"type": "Feature", "id": str(row["source_record_id"]), "geometry": mapping(
                Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)])
            )}
            for row in records
        ]
        fake_archive = ("snapshot.json.gz", {"type": "FeatureCollection", "features": fake_features})
        fake_base = {
            "status": "candidate_inventory_complete",
            "candidate_records": records,
            "source": {"reconstructed_archive_sha256": "archive-sha", "checked_at": "2026-12-01",
                       "query_scope_sha256": "scope-sha"},
            "summary": {"records_with_reported_date_and_valid_polygon": 12, "valid_polygon_count": 12},
        }
        def fake_search(session, geometry, anchor):
            if anchor.day == 1:
                raise RuntimeError("STAC Item Search page 1 JSON decode failed (HTTP 200, content_type=text/html)")
            return {"status": "no_items", "collection": COLLECTION, "pages": 1, "item_count": 0, "items": []}

        with patch.object(pilot, "catalogue_preflight", return_value={"status": "ok"}), \
             patch.object(pilot, "read_latest_completed_archive", return_value=fake_archive), \
             patch.object(pilot, "build_report", return_value=fake_base), \
             patch.object(Path, "read_text", return_value="{}"), \
             patch.object(Path, "read_bytes", return_value=b"archive"), \
             patch.object(pilot, "search_event", side_effect=fake_search):
            report = pilot.build_pilot_report(Path("unused-data"))

        self.assertEqual(report["status"], "partial")
        self.assertEqual(len(report["events"]), 12)
        failed = [row for row in report["events"] if row["inventory"]["status"] == "query_failed"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["inventory"]["error_type"], "RuntimeError")
        self.assertIn("response_diagnostics", failed[0]["inventory"])
        self.assertEqual(report["safety"]["asset_requests"], 0)
        self.assertFalse(report["safety"]["archive_modified"])

    def test_build_pilot_report_is_complete_when_all_event_searches_succeed(self):
        from unittest.mock import patch
        from pathlib import Path
        from scripts import probe_sentinel_retrospective_l2a as pilot

        records = [
            _record(index, date(2020, 1, 1).replace(day=index), float(index))
            for index in range(1, 13)
        ]
        fake_features = [
            {"type": "Feature", "id": str(row["source_record_id"]), "geometry": mapping(
                Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)])
            )}
            for row in records
        ]
        fake_archive = ("snapshot.json.gz", {"type": "FeatureCollection", "features": fake_features})
        fake_base = {
            "status": "candidate_inventory_complete",
            "candidate_records": records,
            "source": {"reconstructed_archive_sha256": "archive-sha", "checked_at": "2026-12-01",
                       "query_scope_sha256": "scope-sha"},
            "summary": {"records_with_reported_date_and_valid_polygon": 12, "valid_polygon_count": 12},
        }
        with patch.object(pilot, "catalogue_preflight", return_value={"status": "ok"}), \
             patch.object(pilot, "read_latest_completed_archive", return_value=fake_archive), \
             patch.object(pilot, "build_report", return_value=fake_base), \
             patch.object(Path, "read_text", return_value="{}"), \
             patch.object(Path, "read_bytes", return_value=b"archive"), \
             patch.object(pilot, "search_event", return_value={"status": "no_items", "collection": COLLECTION, "pages": 1, "item_count": 0, "items": []}):
            report = pilot.build_pilot_report(Path("unused-data"))

        self.assertEqual(report["status"], "complete")
        self.assertEqual(len(report["events"]), 12)
        self.assertTrue(all(row["inventory"]["status"] == "no_items" for row in report["events"]))

    def test_footprint_geometry_unavailable_is_not_zero_coverage(self):
        polygon = mapping(Polygon([(19, 63), (19.01, 63), (19.01, 63.01), (19, 63.01), (19, 63)]))
        result = _coverage(polygon, None)
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["event_polygon_coverage_percent"])


if __name__ == "__main__":
    unittest.main()
