import unittest

from scripts.analyze_sentinel_metadata_inventory import analyze_report


def make_report():
    return {
        "status": "complete",
        "metadata_only": True,
        "asset_requests": 0,
        "raster_downloads": 0,
        "archive_modified": False,
        "azure_writes": 0,
        "customer_publication": False,
        "collections": ["sentinel-1-grd", "sentinel-2-l2a"],
        "event_count": 1,
        "source_snapshot_id": "snapshot-1",
        "source_state_sha256": "abc",
        "events": [{
            "event_id": "event-1",
            "municipality": "2580",
            "area_m2": 10000,
            "incoming_date": "2026-01-01T00:00:00Z",
            "provisional_anchor": "2026-02-12",
            "search_window": {"start": "2026-01-29", "end": "2026-03-26"},
            "status": "metadata_inventory_complete",
            "sentinel": {
                "sentinel-1-grd": {
                    "status": "complete", "pages": 1, "item_count": 2,
                    "items": [
                        {"item_id": "s1-a", "acquired_at": "2026-02-01T10:00:00Z", "platform": "sentinel-1a"},
                        {"item_id": "s1-b", "acquired_at": "2026-02-03T10:00:00Z", "platform": "sentinel-1a"},
                    ],
                },
                "sentinel-2-l2a": {
                    "status": "complete", "pages": 1, "item_count": 2,
                    "items": [
                        {"item_id": "s2-a", "acquired_at": "2026-02-01T10:00:00Z", "platform": "sentinel-2a", "cloud_cover_percent": 10},
                        {"item_id": "s2-b", "acquired_at": "2026-02-03T10:00:00Z", "platform": "sentinel-2b", "cloud_cover_percent": 80},
                    ],
                },
            },
        }],
    }


class SentinelMetadataAnalysisTests(unittest.TestCase):
    def test_summarizes_temporal_cadence_and_scene_cloud_metadata(self):
        result = analyze_report(make_report())
        event = result["events"][0]
        self.assertEqual(event["area_hectares"], 1.0)
        s1 = event["collections"]["sentinel-1-grd"]
        self.assertEqual(s1["unique_acquisition_dates"], 2)
        self.assertEqual(s1["median_gap_between_unique_dates_days"], 2)
        s2 = event["collections"]["sentinel-2-l2a"]["scene_cloud_cover"]
        self.assertEqual(s2["metadata_count"], 2)
        self.assertEqual(s2["count_at_or_below_20_percent"], 1)
        self.assertEqual(s2["median_percent"], 45)
        self.assertIn("scene_level_only", s2["interpretation"])
        self.assertIn("not_assessed", event["spatial_coverage_assessment"])


    def test_summarizes_spatial_coverage_when_new_report_metrics_exist(self):
        report = make_report()
        items = report["events"][0]["sentinel"]["sentinel-1-grd"]["items"]
        items[0].update({
            "spatial_coverage_status": "measured",
            "event_polygon_coverage_percent": 100.0,
        })
        items[1].update({
            "spatial_coverage_status": "unavailable",
            "event_polygon_coverage_percent": None,
        })
        result = analyze_report(report)
        coverage = result["events"][0]["collections"]["sentinel-1-grd"]["spatial_coverage"]
        self.assertEqual(coverage["measured_count"], 1)
        self.assertEqual(coverage["unavailable_count"], 1)
        self.assertEqual(coverage["not_reported_count"], 0)
        self.assertEqual(coverage["median_event_polygon_coverage_percent"], 100.0)
        self.assertEqual(
            result["events"][0]["spatial_coverage_assessment"],
            "measured_from_item_footprints",
        )

    def test_legacy_report_marks_spatial_coverage_not_reported(self):
        result = analyze_report(make_report())
        coverage = result["events"][0]["collections"]["sentinel-1-grd"]["spatial_coverage"]
        self.assertEqual(coverage["not_reported_count"], 2)
        self.assertEqual(coverage["measured_count"], 0)
        self.assertEqual(
            result["events"][0]["spatial_coverage_assessment"],
            "not_assessed_source_report_has_no_coverage_metrics",
        )

    def test_summarizes_union_coverage_by_acquisition_group(self):
        report = make_report()
        collection = report["events"][0]["sentinel"]["sentinel-1-grd"]
        collection["acquisition_group_count"] = 2
        collection["acquisition_groups"] = [
            {"union_coverage_status": "measured", "union_event_polygon_coverage_percent": 100.0},
            {"union_coverage_status": "unavailable", "union_event_polygon_coverage_percent": None},
        ]
        result = analyze_report(report)
        summary = result["events"][0]["collections"]["sentinel-1-grd"]["acquisition_group_coverage"]
        self.assertEqual(summary["group_count"], 2)
        self.assertEqual(summary["measured_count"], 1)
        self.assertEqual(summary["unavailable_count"], 1)
        self.assertEqual(summary["median_union_event_polygon_coverage_percent"], 100.0)

    def test_rejects_acquisition_group_count_mismatch(self):
        report = make_report()
        collection = report["events"][0]["sentinel"]["sentinel-1-grd"]
        collection["acquisition_group_count"] = 2
        collection["acquisition_groups"] = []
        with self.assertRaises(ValueError):
            analyze_report(report)

    def test_rejects_partial_event_or_collection(self):
        report = make_report()
        report["events"][0]["sentinel"]["sentinel-1-grd"]["status"] = "partial"
        with self.assertRaises(ValueError):
            analyze_report(report)

    def test_rejects_item_count_mismatch(self):
        report = make_report()
        report["events"][0]["sentinel"]["sentinel-2-l2a"]["item_count"] = 3
        with self.assertRaises(ValueError):
            analyze_report(report)

    def test_rejects_nonzero_safety_counter(self):
        report = make_report()
        report["azure_writes"] = 1
        with self.assertRaises(ValueError):
            analyze_report(report)

    def test_rejects_duplicate_item_ids(self):
        report = make_report()
        report["events"][0]["sentinel"]["sentinel-1-grd"]["items"][1]["item_id"] = "s1-a"
        with self.assertRaises(ValueError):
            analyze_report(report)


if __name__ == "__main__":
    unittest.main()
