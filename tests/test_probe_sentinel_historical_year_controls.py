import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.probe_sentinel_historical_year_controls import (
    SEARCH_BUDGET, historical_year, main, run_historical_year_controls, year_window,
)

BASE = "https://stac.opensearch.dataspace.copernicus.eu/v1/search"
KNOWN = {
    "geometry": {"type": "Polygon", "coordinates": [
        [[18.0, 63.0], [18.1, 63.0], [18.1, 63.1], [18.0, 63.0]]
    ]}, "acquired_at": "2026-11-25T10:12:51.024000Z"
}


def source():
    return {
        "collections": ["sentinel-2-l2a"],
        "datetime": "2021-12-01T00:00:00Z/2022-05-30T23:59:59Z",
        "intersects": {"type": "Polygon", "coordinates": [
            [[18, 63], [19, 63], [19, 64], [18, 63]]
        ]},
    }


class HistoricalYearControlTests(unittest.TestCase):
    def run_with(self, known=KNOWN, status="matched"):
        with tempfile.TemporaryDirectory() as td:
            scene = Path(td) / "scene.json"
            scene.write_text(json.dumps({"private-item-id": {
                "collection": "sentinel-2-l2a",
                "acquired_at": KNOWN["acquired_at"]}}), encoding="utf-8")
            calls = []

            def probe(client, method, url, query, label, **kwargs):
                calls.append((method, url, query, label, kwargs))
                row = {"method": method, "outcome": "feature_collection",
                       "feature_count": 1 if label == "known_acquisition_positive" else 0,
                       "has_next_link": False}
                if label == "known_acquisition_positive":
                    row["positive_control_status"] = status
                return row

            with patch("scripts.probe_sentinel_historical_year_controls._catalogue_preflight",
                       return_value={"_search_links": [
                           {"method": "GET", "_url": BASE},
                           {"method": "POST", "_url": BASE}
                       ]}), \
                 patch("scripts.probe_sentinel_historical_year_controls._lookup_known_item",
                       return_value=({"stage": "known_item_id_lookup", "outcome": "feature_collection"}, known)), \
                 patch("scripts.probe_sentinel_historical_year_controls._probe", side_effect=probe):
                report = run_historical_year_controls(source(), scene, object(), pace=False)
        return report, calls

    def test_six_windows_get_post_limit_and_sanitized_output(self):
        report, calls = self.run_with()
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["historical_anchor_year"], 2022)
        self.assertEqual(report["temporal_positive_control_status"], "matched")
        self.assertEqual([x["variant"] for x in report["comparison"]], [
            "historical_original_window", "previous_calendar_year",
            "anchor_calendar_year", "following_calendar_year",
            "june_2024_control", "known_acquisition_positive",
        ])
        self.assertEqual([row[0] for row in calls], ["GET", "POST"] * 6)
        self.assertEqual(len(calls), 12)
        self.assertEqual(report["safety"]["item_search_requests_attempted"], SEARCH_BUDGET)
        self.assertEqual(calls[0][2]["datetime"], source()["datetime"])
        self.assertEqual(calls[2][2]["datetime"], year_window(2021))
        self.assertEqual(calls[4][2]["datetime"], year_window(2022))
        self.assertEqual(calls[6][2]["datetime"], year_window(2023))
        self.assertEqual(calls[8][2]["datetime"],
                         "2024-06-01T00:00:00Z/2024-06-30T23:59:59Z")
        for method, url, query, label, kwargs in calls:
            self.assertEqual(url, BASE)
            self.assertEqual(query["collections"], ["sentinel-2-l2a"])
            self.assertEqual(query["fields"], {"exclude": ["assets", "links"]})
            self.assertNotIn("intersects", query)
            self.assertNotIn("bbox", query)
            self.assertNotIn("ids", query)
            self.assertEqual(query["limit"], 50 if label == "known_acquisition_positive" else 1)
            if label == "known_acquisition_positive":
                self.assertEqual(kwargs["expected_item_id"], "private-item-id")
        serialized = json.dumps(report)
        for forbidden in ("private-item-id", '"coordinates"', '"bbox"', '"assets"', '"ids"'):
            self.assertNotIn(forbidden, serialized)

    def test_missing_known_reference_fails_closed_before_calendar_queries(self):
        report, calls = self.run_with(known=None)
        self.assertEqual(report["status"], "positive_reference_unavailable")
        self.assertEqual(report["safety"]["item_search_requests_attempted"], 1)
        self.assertEqual(report["comparison"], [])
        self.assertEqual(calls, [])

    def test_unmatched_reference_is_not_a_valid_positive_control(self):
        report, _ = self.run_with(status="inconclusive_truncated")
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["temporal_positive_control_status"], "inconclusive_or_failed")
        self.assertNotIn("no_change", json.dumps(report))

    def test_invalid_date_windows_are_rejected_before_io(self):
        for window in (
            "bad/interval",
            "2022-01-01/2022-06-01",
            "2022-08-01T00:00:00Z/2022-01-01T00:00:00Z",
            "2014-12-01T00:00:00Z/2015-03-01T00:00:00Z",
            "2022-01-01T00:00:00+02:00/2022-06-01T00:00:00+02:00",
        ):
            with self.assertRaises((ValueError, TypeError)):
                historical_year(window)
        self.assertEqual(historical_year(source()["datetime"]), 2022)
        with self.assertRaises(ValueError):
            year_window(2014)

    def test_invalid_collection_and_extra_filters_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            scene = Path(td) / "scene.json"
            scene.write_text("{}", encoding="utf-8")
            for mutation in (
                lambda row: row.update(collections=["sentinel-1-grd"]),
                lambda row: row.update(ids=["private-id"]),
                lambda row: row.pop("datetime"),
            ):
                candidate = source()
                mutation(candidate)
                with self.assertRaises((TypeError, ValueError)):
                    run_historical_year_controls(candidate, scene, object(), pace=False)



    def test_prelaunch_2013_sample_is_rejected_before_any_stac_preflight(self):
        candidate = source()
        candidate["datetime"] = "2013-05-07T00:00:00Z/2013-11-03T23:59:59Z"
        with patch("scripts.probe_sentinel_historical_year_controls._catalogue_preflight") as preflight:
            with self.assertRaisesRegex(ValueError, "historical window outside catalogue observation period"):
                run_historical_year_controls(candidate, Path("does-not-exist"), object(), pace=False)
        preflight.assert_not_called()

    def test_cli_defaults_to_later_sample_and_reports_fail_closed_without_claiming_zero_calls(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "safe-report.json"
            selected = []
            def samples(data_dir, indices):
                selected.extend(indices)
                # Reproduce prelaunch failure without involving network.
                candidate = source()
                candidate["datetime"] = "2013-05-07T00:00:00Z/2013-11-03T23:59:59Z"
                return [candidate]
            with patch("scripts.probe_sentinel_historical_year_controls.build_target_queries",
                       side_effect=samples), \
                 patch("scripts.probe_sentinel_historical_year_controls._catalogue_preflight") as preflight:
                result = main(["--output", str(out)])
            self.assertEqual(selected, [9])
            self.assertEqual(result, 2)
            preflight.assert_not_called()
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "failed_closed")
            self.assertEqual(report["error_type"], "ValueError")
            self.assertIsNone(report["safety"]["item_search_requests_attempted"])
            self.assertEqual(report["comparison"], [])
            self.assertNotIn('"coordinates"', json.dumps(report))

if __name__ == "__main__":
    unittest.main()
