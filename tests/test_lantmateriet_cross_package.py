from __future__ import annotations

import unittest

from shapely.geometry import LineString, Point, Polygon

from scripts.audit_lantmateriet_cross_package import compare_identity_records


def feature(package: str, layer: str, fid: int, identity: str, geometry):
    return {
        "package": package,
        "layer": layer,
        "fid": fid,
        "identity": identity,
        "geometry": geometry,
    }


class LantmaterietCrossPackageTests(unittest.TestCase):
    def test_equal_boundary_identity_preserves_both_package_observations(self):
        line = LineString([(0, 0), (1, 1)])
        report = compare_identity_records({
            "2580": {"registerenhetsomradesgrans": [
                feature("2580", "registerenhetsomradesgrans", 1, "shared", line)
            ]},
            "2582": {"registerenhetsomradesgrans": [
                feature("2582", "registerenhetsomradesgrans", 9, "shared", LineString([(0, 0), (1, 1)]))
            ]},
        })
        result = report["identity_layers"]["registerenhetsomradesgrans"]
        self.assertEqual(result["shared_identity_count"], 1)
        self.assertEqual(result["cross_package_comparison_count"], 1)
        group = result["shared_identity_groups"][0]
        self.assertEqual(group["comparison_results"]["equal_geometry_intersects"], 1)
        self.assertEqual(
            group["observations"],
            [{"package": "2580", "fid": 1}, {"package": "2582", "fid": 9}],
        )
        self.assertFalse(report["deduplication_performed"])

    def test_same_trakt_identity_with_different_disjoint_geometry_is_not_equal(self):
        report = compare_identity_records({
            "2580": {"traktyta": [
                feature("2580", "traktyta", 1, "tract-shared", Polygon(
                    [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
                ))
            ]},
            "2582": {"traktyta": [
                feature("2582", "traktyta", 2, "tract-shared", Polygon(
                    [(3, 3), (4, 3), (4, 4), (3, 4), (3, 3)]
                ))
            ]},
        })
        group = report["identity_layers"]["traktyta"]["shared_identity_groups"][0]
        self.assertEqual(group["comparison_results"]["different_geometry_disjoint"], 1)

    def test_same_identity_is_compared_only_within_the_same_layer(self):
        point = Point(0, 0)
        report = compare_identity_records({
            "2580": {"granspunkt": [
                feature("2580", "granspunkt", 1, "same-id", point)
            ]},
            "2582": {"registerenhetsomradespunkt": [
                feature("2582", "registerenhetsomradespunkt", 2, "same-id", point)
            ]},
        })
        self.assertEqual(report["identity_layers"]["granspunkt"]["shared_identity_count"], 0)
        self.assertEqual(report["identity_layers"]["registerenhetsomradespunkt"]["shared_identity_count"], 0)


if __name__ == "__main__":
    unittest.main()
