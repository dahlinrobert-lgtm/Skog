from __future__ import annotations

import unittest

from shapely.geometry import LineString

from scripts.inspect_lantmateriet_non_simple_lines import find_self_contact_points


class LantmaterietNonSimpleLineContactTests(unittest.TestCase):
    def test_bow_tie_line_has_one_unique_contact_point(self):
        line = LineString([(0, 0), (2, 2), (0, 2), (2, 0)])
        result = find_self_contact_points(line)
        self.assertEqual(result["unique_self_contact_point_count"], 1)
        self.assertEqual(result["unique_self_contact_points_xy"], [[1.0, 1.0]])
        self.assertEqual(result["intersecting_non_adjacent_segment_pairs"], 1)

    def test_closed_simple_ring_has_no_self_contact(self):
        line = LineString([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
        result = find_self_contact_points(line)
        self.assertEqual(result["unique_self_contact_point_count"], 0)
        self.assertEqual(result["intersecting_non_adjacent_segment_pairs"], 0)

    def test_contact_count_is_unique_when_closed_line_revisits_crossing(self):
        line = LineString([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
        result = find_self_contact_points(line)
        self.assertEqual(result["unique_self_contact_point_count"], 1)
        self.assertEqual(result["unique_self_contact_points_xy"], [[1.0, 1.0]])


if __name__ == "__main__":
    unittest.main()
