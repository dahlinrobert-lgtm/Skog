"""Synthetic real-Shapely/PyProj tests on the existing Snapshot storage CI route.

No archive/source/network access. Deliberately fails rather than skips if the
existing geospatial test dependencies are missing.
"""
from copy import deepcopy
import math
import unittest

from scripts import build_harvest_event_bundle as builder
from scripts.samrad_history_links import compare_spatial_links
from test_samrad_history_parity import feature, payload
from test_samrad_history_links import planned


def at(oid, case, lon=15.0, lat=63.0):
    row = feature(oid, Beteckn=case, Kommun="TEST", Inkomdatum="2000-01-01T00:00:00Z")
    row["geometry"]["coordinates"] = [lon, lat]
    return row


def inputs():
    latest = planned()
    latest["cutting_notifications"]["features"][0]["geometry"]["coordinates"] = [15.0, 63.0]
    return latest


class SpatialBuilderTests(unittest.TestCase):
    def build(self, *rows):
        return builder.build_bundle(inputs(), {}, samrad_snapshots=[
            (f"synthetic-{i}", row) for i, row in enumerate(rows)])

    def test_projected_point_and_line_buffers_use_metric_geometry(self):
        point = builder.projected_area_geometry({"type": "Point", "coordinates": [15, 63]})
        self.assertIsNotNone(point)
        self.assertAlmostEqual(point.centroid.x, 500000, delta=0.1)
        self.assertAlmostEqual(point.area, math.pi * 25**2, delta=10)
        line = builder.projected_area_geometry({"type": "LineString", "coordinates": [[15, 63], [15.002, 63]]})
        self.assertIsNotNone(line)
        self.assertGreater(line.area, 3000)
        self.assertIsNone(builder.projected_area_geometry(None))

    def test_supported_overlap_and_chain_membership(self):
        bundle = self.build(payload(1, [at(9, "Different")]))
        self.assertEqual(len(bundle["relationships"]), 1)
        link = bundle["relationships"][0]
        self.assertEqual(link["match_method"], "geometry_intersection_epsg3006")
        self.assertEqual(link["confidence_class"], "supported")
        self.assertEqual(link["review_status"], "needs_review")
        self.assertEqual(link["relationship_type"], "possible_follow_up")
        self.assertEqual(len(bundle["chains"][0]["event_ids"]), 2)
        self.assertEqual(compare_spatial_links(bundle, deepcopy(bundle))["status"], "PASS_SCOPED_LINK_SUPPORT_ONLY")

    def test_distance_only_indicative_not_added_to_chain(self):
        bundle = self.build(payload(1, [at(9, "Different", 15.0014)]))
        self.assertEqual(len(bundle["relationships"]), 1)
        self.assertEqual(bundle["relationships"][0]["match_method"], "geometry_distance_epsg3006")
        self.assertEqual(bundle["relationships"][0]["confidence_class"], "indicative")
        self.assertEqual(len(bundle["chains"][0]["event_ids"]), 1)

    def test_far_rejected_but_exact_case_reference_distinct(self):
        far = self.build(payload(1, [at(9, "Different", 15.1)]))
        self.assertEqual(far["relationships"], [])
        exact = self.build(payload(1, [at(9, "Case A", 15.1)]))
        self.assertEqual(exact["relationships"][0]["match_method"], "exact_case_reference")
        self.assertEqual(exact["relationships"][0]["confidence_class"], "verified")

    def test_current_geometry_not_obsolete_geometry_and_old_version_retained(self):
        bundle = self.build(payload(1, [at(9, "Different")]),
                            payload(2, [at(9, "Different", 15.1)]))
        self.assertEqual(bundle["relationships"], [])
        self.assertEqual(sum(r["source_id"] == builder.SAMRAD_SOURCE for r in bundle["observations"]), 2)

    def test_candidate_limit_and_deterministic_tie_order(self):
        bundle = self.build(payload(1, [at(n, f"Case-{n}") for n in range(10, 14)]))
        candidates = sorted(e["event_id"] for e in bundle["events"]
                            if e["event_type"] == "forest_consultation")
        self.assertEqual([r["to_event_id"] for r in bundle["relationships"]], candidates[:3])
        self.assertEqual(bundle["chains"][0]["event_ids"][1:], candidates[:3])

    def test_union_of_current_same_case_parts(self):
        rows = [at(9, "Different"), at(10, "Different", 15.01)]
        _, _, _, _, index = builder.build_samrad_history([("synthetic", payload(1, rows))])
        self.assertEqual(len(index), 1)
        self.assertAlmostEqual(index[0]["geometry"].area, 2 * math.pi * 25**2, delta=20)
        self.assertEqual(len(index[0]["observation_ids"]), 2)


if __name__ == "__main__":
    unittest.main()
