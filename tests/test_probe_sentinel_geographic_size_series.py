import json
import math
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import mapping
from shapely.geometry import Polygon

from scripts.probe_sentinel_geographic_size_series import (
    CALIBRATION_TOLERANCES_M, COLLECTION, PRECISION_GRID_SIZES_M, REQUEST_BUDGET, run_size_series,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1"
KNOWN_ID = "known-s2-item"
KNOWN_GEOMETRY = {"type": "Polygon", "coordinates": [[[10.0, 60.0], [10.1, 60.0],
    [10.1, 60.1], [10.0, 60.1], [10.0, 60.0]]]}


def dense_event_geometry():
    points = []
    for index in range(96):
        angle = 2 * math.pi * index / 96
        points.append((18.0 + 0.08 * math.cos(angle), 63.0 + 0.05 * math.sin(angle)))
    points.append(points[0])
    return mapping(Polygon(points))


EVENT_GEOMETRY = dense_event_geometry()


class Response:
    def __init__(self, payload, url):
        self.status_code = 200
        self.is_redirect = False
        self.url = url
        self.headers = {"Content-Type": "application/geo+json"}
        self.content = json.dumps(payload, sort_keys=True).encode()

    def json(self):
        return json.loads(self.content)


class Session:
    def __init__(self, lookup_id=KNOWN_ID, positive_ids_match=True, positive_has_next=False,
                 positive_datetime="2026-11-25T10:12:51.024000Z"):
        self.calls = []
        self.lookup_id = lookup_id
        self.positive_ids_match = positive_ids_match
        self.positive_has_next = positive_has_next
        self.positive_datetime = positive_datetime

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if url.endswith("/"):
            return Response({"type": "Catalog", "id": "test", "stac_version": "1.1.0",
                "links": [{"rel": "search", "href": BASE + "/search", "method": "GET"},
                          {"rel": "search", "href": BASE + "/search", "method": "POST"}]}, url)
        if url.endswith("/collections/sentinel-2-l2a"):
            return Response({"id": COLLECTION}, url)
        params = kwargs.get("params") or {}
        body = kwargs.get("json") or kwargs.get("body") or {}
        ids = params.get("ids") or body.get("ids")
        intersects = params.get("intersects") or body.get("intersects")
        if isinstance(intersects, str):
            intersects = json.loads(intersects)
        if not ids and intersects == KNOWN_GEOMETRY:
            features = ([{"type": "Feature", "id": KNOWN_ID, "geometry": KNOWN_GEOMETRY,
                          "properties": {"datetime": self.positive_datetime}}]
                       if self.positive_ids_match else
                       [{"type": "Feature", "id": "unrelated-item", "geometry": KNOWN_GEOMETRY,
                         "properties": {"datetime": self.positive_datetime}}])
            links = ([{"rel": "next", "href": "https://example.invalid/next"}]
                     if self.positive_has_next else [])
            return Response({"type": "FeatureCollection", "features": features, "links": links}, url)
        if ids:
            id_values = ids.split(",") if isinstance(ids, str) else ids
            has_spatial_filter = intersects is not None
            is_exact_id_lookup = not has_spatial_filter
            if is_exact_id_lookup and self.lookup_id != KNOWN_ID:
                features = [{"type": "Feature", "id": self.lookup_id, "geometry": KNOWN_GEOMETRY,
                             "properties": {"datetime": "2026-11-25T10:12:51.024000Z"}}]
            elif KNOWN_ID not in id_values:
                features = []
            elif has_spatial_filter and not self.positive_ids_match:
                features = [{"type": "Feature", "id": "unrelated-item", "geometry": KNOWN_GEOMETRY,
                             "properties": {"datetime": "2026-11-25T10:12:51.024000Z"}}]
            elif has_spatial_filter and isinstance(intersects, dict) and intersects != KNOWN_GEOMETRY:
                features = []
            else:
                features = [{"type": "Feature", "id": KNOWN_ID, "geometry": KNOWN_GEOMETRY,
                             "properties": {"datetime": "2026-11-25T10:12:51.024000Z"}}]
            return Response({"type": "FeatureCollection", "features": features, "links": []}, url)
        if intersects is None:
            intersects = body.get("intersects")
        return Response({"type": "FeatureCollection", "features": [], "links": []}, url)


class GeographicSizeSeriesTests(unittest.TestCase):
    def write_index(self, path):
        path.write_text(json.dumps({KNOWN_ID: {
            "collection": COLLECTION, "acquired_at": "2026-11-25T10:12:51.024000Z"
        }}), encoding="utf-8")

    def query(self):
        return {
            "collections": [COLLECTION],
            "datetime": "2022-01-01T00:00:00Z/2022-03-31T23:59:59Z",
            "intersects": EVENT_GEOMETRY,
            "limit": 100,
            "fields": {"exclude": ["assets", "links"]},
        }

    def run_with(self, session):
        with tempfile.TemporaryDirectory() as td:
            index = Path(td) / "scene.json"
            self.write_index(index)
            return run_size_series(index, self.query(), session, pace=False)

    def test_exact_id_and_footprint_positive_control_matches_for_get_and_post(self):
        client = Session()
        report = self.run_with(client)
        self.assertEqual(report["status"], "complete")
        positive = report["positive_control_comparison"]
        self.assertEqual(positive["get_feature_count"], 1)
        self.assertEqual(positive["post_feature_count"], 1)
        self.assertTrue(positive["get_expected_item_returned"])
        self.assertTrue(positive["post_expected_item_returned"])
        self.assertEqual(positive["get_positive_control_status"], "matched")
        self.assertEqual(positive["post_positive_control_status"], "matched")
        self.assertTrue(positive["get_expected_item_datetime_matches"])
        self.assertTrue(positive["post_expected_item_datetime_matches"])
        self.assertTrue(positive["get_expected_item_geometry_matches"])
        self.assertTrue(positive["post_expected_item_geometry_matches"])
        self.assertFalse(positive["get_has_next_link"])
        self.assertFalse(positive["post_has_next_link"])
        get_call, post_call = client.calls[3], client.calls[4]
        self.assertNotIn("ids", get_call[2]["params"])
        self.assertNotIn("ids", post_call[2]["json"])
        self.assertEqual(get_call[2]["params"]["limit"], str(50))
        self.assertEqual(post_call[2]["json"]["limit"], 50)
        self.assertEqual(json.loads(get_call[2]["params"]["intersects"]), json.loads(json.dumps(post_call[2]["json"]["intersects"])))
        self.assertEqual(get_call[2]["params"]["datetime"], post_call[2]["json"]["datetime"])

    def test_original_and_candidate_geometry_pairs_share_same_query_scope(self):
        client = Session()
        report = self.run_with(client)
        self.assertEqual([row["variant"] for row in report["size_series"]],
                         ["original", "simplified_100m", "simplified_500m", "simplified_2000m",
                          "simplified_2m", "precision_grid_1m"])
        self.assertEqual(len(report["size_series"]), 6)
        for row in report["size_series"]:
            metrics = row["area_preservation"]
            self.assertGreater(metrics["original_area_m2"], 0)
            self.assertGreater(metrics["candidate_area_m2"], 0)
            self.assertGreater(metrics["area_ratio"], 0)
            self.assertGreaterEqual(metrics["symmetric_difference_percent"], 0)
        self.assertAlmostEqual(report["size_series"][0]["area_preservation"]["area_ratio"], 1.0, places=7)
        coordinate_counts = [row["geometry_coordinate_count"] for row in report["size_series"]]
        self.assertEqual(coordinate_counts[0], 97)
        self.assertTrue(all(left >= right for left, right in zip(coordinate_counts[:4], coordinate_counts[1:4])))
        self.assertTrue(all(0 < count < coordinate_counts[0] for count in coordinate_counts[1:]))
        self.assertEqual(report["size_series"][-2]["geometry_method"], "douglas_peucker")
        self.assertEqual(report["size_series"][-2]["simplification_tolerance_m"], 2.0)
        self.assertEqual(report["size_series"][-1]["geometry_method"], "precision_grid")
        self.assertEqual(report["size_series"][-1]["precision_grid_size_m"], 1.0)
        self.assertEqual(report["safety"]["item_search_requests_attempted"], REQUEST_BUDGET)
        self.assertEqual(len(report["simplification_calibration"]), len(CALIBRATION_TOLERANCES_M))
        self.assertEqual([row["tolerance_m"] for row in report["simplification_calibration"]],
                         list(CALIBRATION_TOLERANCES_M))
        self.assertTrue(all(row["valid_polygon"] for row in report["simplification_calibration"]))
        self.assertTrue(all(row["area_preservation"]["candidate_area_m2"] > 0
                            for row in report["simplification_calibration"]))
        self.assertEqual(len(report["precision_grid_calibration"]), len(PRECISION_GRID_SIZES_M))
        self.assertEqual([row["grid_size_m"] for row in report["precision_grid_calibration"]],
                         list(PRECISION_GRID_SIZES_M))
        self.assertTrue(all(row["valid_polygon"] for row in report["precision_grid_calibration"]))
        self.assertTrue(all(row["area_preservation"]["candidate_area_m2"] > 0
                            for row in report["precision_grid_calibration"]))
        self.assertEqual(len(client.calls), 17)  # 2 preflight + 1 ID lookup + 14 paired searches
        search_calls = client.calls[5:]
        for offset in range(0, len(search_calls), 2):
            get_call, post_call = search_calls[offset], search_calls[offset + 1]
            self.assertEqual((get_call[0], post_call[0]), ("GET", "POST"))
            get_params = get_call[2]["params"]
            post_body = post_call[2]["json"]
            self.assertEqual(get_params["collections"], ",".join(post_body["collections"]))
            self.assertEqual(get_params["datetime"], post_body["datetime"])
            self.assertEqual(json.loads(get_params["intersects"]), json.loads(json.dumps(post_body["intersects"])))
            self.assertEqual(get_params["limit"], str(post_body["limit"]))
        self.assertNotIn(KNOWN_ID, json.dumps(report))
        self.assertNotIn('"coordinates"', json.dumps(report))
        self.assertFalse(report["safety"]["request_bodies_persisted"])
        self.assertFalse(report["safety"]["response_bodies_persisted"])

    def test_positive_control_rejects_unrelated_feature_with_same_feature_count(self):
        client = Session(positive_ids_match=False)
        report = self.run_with(client)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["positive_control_comparison"]["get_feature_count"], 1)
        self.assertEqual(report["positive_control_comparison"]["post_feature_count"], 1)
        self.assertFalse(report["positive_control_comparison"]["get_expected_item_returned"])
        self.assertFalse(report["positive_control_comparison"]["post_expected_item_returned"])
        self.assertEqual(report["positive_control_comparison"]["get_positive_control_status"], "not_found_complete")
        self.assertEqual(report["positive_control_comparison"]["post_positive_control_status"], "not_found_complete")

    def test_missing_reference_on_truncated_first_page_is_inconclusive(self):
        client = Session(positive_ids_match=False, positive_has_next=True)
        report = self.run_with(client)
        positive = report["positive_control_comparison"]
        self.assertFalse(positive["get_expected_item_returned"])
        self.assertTrue(positive["get_has_next_link"])
        self.assertEqual(positive["get_positive_control_status"], "inconclusive_truncated")
        self.assertEqual(positive["post_positive_control_status"], "inconclusive_truncated")

    def test_returned_reference_with_datetime_mismatch_is_not_accepted(self):
        client = Session(positive_datetime="2026-11-25T10:13:10.000000Z")
        report = self.run_with(client)
        positive = report["positive_control_comparison"]
        self.assertTrue(positive["get_expected_item_returned"])
        self.assertFalse(positive["get_expected_item_datetime_matches"])
        self.assertEqual(positive["get_positive_control_status"], "item_returned_metadata_mismatch")

    def test_positive_reference_mismatch_fails_closed_before_geographic_series(self):
        client = Session(lookup_id="different-item")
        report = self.run_with(client)
        self.assertEqual(report["status"], "positive_reference_unavailable")
        self.assertEqual(len(report["diagnostics"]), 1)
        self.assertEqual(len(client.calls), 3)

    def test_request_size_is_reported_separately_for_get_and_post(self):
        client = Session()
        report = self.run_with(client)
        first = report["diagnostics"][3]["request_shape"]
        second = report["diagnostics"][4]["request_shape"]
        self.assertGreater(first["encoded_url_bytes"], 0)
        self.assertEqual(first["json_body_bytes"], 0)
        self.assertGreater(second["json_body_bytes"], 0)
        self.assertEqual(second["encoded_url_bytes"], len((BASE + "/search").encode()))

if __name__ == "__main__":
    unittest.main()
