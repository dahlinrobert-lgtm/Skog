from __future__ import annotations
import unittest
from shapely.geometry import Polygon, Point
from scripts.spatial_overlay import overlay_polygon_layers

def square(x1, y1, x2, y2):
    return Polygon([(x1,y1),(x2,y1),(x2,y2),(x1,y2),(x1,y1)])

def feature(identifier, geometry):
    return {"id": identifier, "geometry": geometry}

class SpatialOverlayTests(unittest.TestCase):
    def test_pairwise_area_and_shares_in_both_directions(self):
        result = overlay_polygon_layers([feature("parcel-A", square(0,0,5,10))], [feature("harvest-1", square(0,0,10,10))], layer_1_crs="EPSG:3006", layer_2_crs="EPSG:3006")
        row = result["results_layer_2"][0]
        self.assertEqual(row["status"], "matched")
        self.assertEqual(row["matches"][0]["intersection_area_m2"], 50.0)
        self.assertEqual(row["matches"][0]["share_of_layer_1_pct"], 100.0)
        self.assertEqual(row["matches"][0]["share_of_layer_2_pct"], 50.0)
        self.assertFalse(result["source_geometry_modified"])

    def test_overlapping_layer_1_features_are_not_normalized(self):
        result = overlay_polygon_layers([feature("A", square(0,0,6,10)), feature("B", square(4,0,10,10))], [feature("event", square(0,0,10,10))], layer_1_crs="EPSG:3006", layer_2_crs="EPSG:3006")
        shares = [m["share_of_layer_2_pct"] for m in result["results_layer_2"][0]["matches"]]
        self.assertEqual(shares, [60.0, 60.0])
        self.assertEqual(sum(shares), 120.0)

    def test_invalid_geometry_is_classified_without_aborting_valid_match(self):
        invalid = Polygon([(0,0),(2,2),(0,2),(2,0),(0,0)])
        result = overlay_polygon_layers([feature("invalid", invalid), feature("valid", square(0,0,5,5))], [feature("event", square(1,1,2,2))], layer_1_crs="EPSG:3006", layer_2_crs="EPSG:3006")
        self.assertEqual(result["layer_1_problem_counts"], {"invalid_geometry": 1})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["results_layer_2"][0]["status"], "complicated_geometry")
        self.assertEqual(result["results_layer_2"][0]["problem_class"], "layer_1_contains_unmatchable_features")
        self.assertEqual(result["results_layer_2"][0]["matches"][0]["layer_1_feature_id"], "valid")

    def test_unsupported_geometry_is_classified(self):
        result = overlay_polygon_layers([feature("point", Point(1,1))], [feature("event", square(0,0,2,2))], layer_1_crs="EPSG:3006", layer_2_crs="EPSG:3006")
        self.assertEqual(result["layer_1_problem_counts"], {"unsupported_geometry_type": 1})
        self.assertEqual(result["results_layer_2"][0]["status"], "complicated_geometry")
        self.assertEqual(result["results_layer_2"][0]["problem_class"], "layer_1_contains_unmatchable_features")

    def test_invalid_crs_fails_closed(self):
        result = overlay_polygon_layers([feature("A", square(0,0,1,1))], [feature("B", square(0,0,1,1))], layer_1_crs="not-a-crs", layer_2_crs="EPSG:3006")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_class"], "crs_error")

if __name__ == "__main__":
    unittest.main()
