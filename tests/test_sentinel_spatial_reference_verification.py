import unittest

from scripts.sentinel_spatial_reference_verification import (
    SOURCE_OBJECT_IDS,
    STAC_ITEM_IDS,
    build_report,
)


def polygon(coords):
    return {"type": "Polygon", "coordinates": [coords]}


class SentinelSpatialReferenceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.source = {"features": [
            {
                "type": "Feature",
                "id": object_id,
                "properties": {"OBJECTID": object_id, "Forebild": "before", "Efterbild": "after"},
                "geometry": polygon([[19.0, 63.0], [19.01, 63.0], [19.01, 63.01], [19.0, 63.01], [19.0, 63.0]]),
            }
            for object_id in SOURCE_OBJECT_IDS
        ]}
        self.stac = {"features": [
            {
                "type": "Feature",
                "id": item_id,
                "collection": "sentinel-2-l1c",
                "properties": {"datetime": "2020-01-01T10:00:00Z", "grid:code": "MGRS-34VDR"},
                "geometry": polygon([[18.0, 62.0], [20.0, 62.0], [20.0, 64.0], [18.0, 64.0], [18.0, 62.0]]),
            }
            for item_id in STAC_ITEM_IDS
        ]}

    def test_builds_all_polygon_item_combinations(self):
        report = build_report(self.source, self.stac)
        self.assertEqual(len(report["polygons"]), 4)
        self.assertEqual(len(report["stac_items"]), 5)
        self.assertEqual(len(report["comparisons"]), 20)
        self.assertEqual(report["safety"]["raster_requests"], 0)
        self.assertTrue(all(x["comparison_status"] == "computed" for x in report["comparisons"]))
        self.assertTrue(all(x["polygon_coverage_by_scene"] > 0.99 for x in report["comparisons"]))

    def test_invalid_polygon_is_not_repaired_or_measured(self):
        self.source["features"][0]["geometry"] = polygon([
            [19.0, 63.0], [19.01, 63.01], [19.0, 63.01], [19.01, 63.0], [19.0, 63.0]
        ])
        report = build_report(self.source, self.stac)
        first = [x for x in report["comparisons"] if x["objectid"] == SOURCE_OBJECT_IDS[0]]
        self.assertTrue(all(x["comparison_status"] == "invalid_input_geometry" for x in first))
        self.assertTrue(all(x["iou"] is None for x in first))

    def test_preserves_source_geometry_hash_and_original_attributes(self):
        report = build_report(self.source, self.stac)
        row = report["polygons"][str(SOURCE_OBJECT_IDS[0])]
        self.assertEqual(row["source_attributes"]["Forebild"], "before")
        self.assertEqual(row["geometry_type"], "Polygon")
        self.assertEqual(len(row["geometry_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
