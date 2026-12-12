import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.probe_sentinel_temporal_positive_control import (
    CONTROL_WINDOW_2024, SEARCH_LIMIT, run_temporal_control,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1/search"
KNOWN = {"geometry": {"type": "Polygon", "coordinates": [
    [[18.0, 63.0], [18.1, 63.0], [18.1, 63.1], [18.0, 63.0]]]},
    "acquired_at": "2026-11-25T10:12:51.024000Z"}


def source():
    return {"collections": ["sentinel-2-l2a"],
            "datetime": "2022-01-01T00:00:00Z/2022-03-31T23:59:59Z",
            "intersects": {"type": "Polygon", "coordinates": [
                [[18, 63], [19, 63], [19, 64], [18, 63]]]}}


class TemporalPositiveControlTests(unittest.TestCase):
    def run_with(self, known=KNOWN, status="matched"):
        with tempfile.TemporaryDirectory() as td:
            scene = Path(td) / "index.json"
            scene.write_text(json.dumps({"private-reference-id": {
                "collection": "sentinel-2-l2a",
                "acquired_at": "2026-11-25T10:12:51.024000Z"}}), encoding="utf-8")
            probes = []

            def probe(client, method, url, query, label, **kwargs):
                probes.append((method, query, label, kwargs))
                row = {"method": method, "outcome": "feature_collection",
                       "feature_count": 1 if label == "known_scene_acquisition_window" else 0,
                       "has_next_link": False}
                if label == "known_scene_acquisition_window":
                    row["positive_control_status"] = status
                return row

            with patch("scripts.probe_sentinel_temporal_positive_control._catalogue_preflight",
                       return_value={"_search_links": [
                           {"method": "GET", "_url": BASE},
                           {"method": "POST", "_url": BASE}]}), \
                 patch("scripts.probe_sentinel_temporal_positive_control._lookup_known_item",
                       return_value=({"stage": "known_item_id_lookup", "outcome": "feature_collection"}, known)), \
                 patch("scripts.probe_sentinel_temporal_positive_control._probe", side_effect=probe):
                report = run_temporal_control(source(), scene, object(), pace=False)
        return report, probes

    def test_hist_2024_and_known_acquisition_windows(self):
        report, calls = self.run_with()
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["temporal_positive_control_status"], "matched")
        self.assertEqual([x["variant"] for x in report["comparison"]], [
            "historical_sample_window", "june_2024_control_window",
            "known_scene_acquisition_window"])
        self.assertEqual(report["safety"]["item_search_requests_attempted"], SEARCH_LIMIT)
        self.assertEqual([c[0] for c in calls], ["GET", "POST"] * 3)
        self.assertEqual(calls[0][1]["datetime"], source()["datetime"])
        self.assertEqual(calls[2][1]["datetime"], CONTROL_WINDOW_2024)
        self.assertEqual(calls[4][1]["limit"], 50)
        for method, query, label, kwargs in calls:
            self.assertEqual(query["collections"], ["sentinel-2-l2a"])
            self.assertEqual(query["fields"], {"exclude": ["assets", "links"]})
            self.assertNotIn("intersects", query)
            self.assertNotIn("bbox", query)
            self.assertNotIn("ids", query)
            if label == "known_scene_acquisition_window":
                self.assertEqual(kwargs["expected_item_id"], "private-reference-id")
            else:
                self.assertIsNone(kwargs["expected_item_id"])
        serialized = json.dumps(report)
        self.assertNotIn("private-reference-id", serialized)
        self.assertNotIn('"coordinates"', serialized)
        self.assertNotIn('"assets"', serialized)

    def test_unavailable_reference_stops_after_one_request(self):
        report, calls = self.run_with(known=None)
        self.assertEqual(report["status"], "positive_reference_unavailable")
        self.assertEqual(report["safety"]["item_search_requests_attempted"], 1)
        self.assertEqual(calls, [])
        self.assertEqual(report["comparison"], [])

    def test_unverified_temporal_positive_is_inconclusive(self):
        report, calls = self.run_with(status="inconclusive_truncated")
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["temporal_positive_control_status"], "inconclusive_or_failed")
        self.assertEqual(len(calls), 6)
        self.assertNotIn("no_imagery", json.dumps(report))

    def test_invalid_queries_rejected_prior_to_network(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "index.json"
            path.write_text(json.dumps({"id": {
                "collection": "sentinel-2-l2a",
                "acquired_at": "2026-11-25T10:12:51Z"}}), encoding="utf-8")
            for mutation in (
                lambda row: row.pop("datetime"),
                lambda row: row.update(collections=["sentinel-1-grd"]),
                lambda row: row.update(ids=["any"]),
                lambda row: row.update(datetime="invalid"),
            ):
                candidate = source()
                mutation(candidate)
                with self.assertRaises((ValueError, TypeError)):
                    run_temporal_control(candidate, path, object(), pace=False)


if __name__ == "__main__":
    unittest.main()
