import json
import tempfile
import unittest
from pathlib import Path

from scripts.benchmark_national_harvest_serving import (
    build_grid, census_and_benchmark, query_grid
)


class NationalHarvestServingBenchmarkTests(unittest.TestCase):
    def test_grid_candidates_include_intersections_across_cell_boundaries(self):
        from shapely.geometry import box
        geoms = [box(9990, 9990, 10010, 10010), box(50000, 50000, 50100, 50100)]
        cells, global_ids, _ = build_grid(geoms, 10000)
        query = box(10000, 10000, 10005, 10005)
        candidates = set(query_grid(query, cells, global_ids, 10000))
        self.assertIn(0, candidates)

    def test_census_blocks_benchmark_for_invalid_geometry_without_leaking_values(self):
        payload = {"cutting_notifications": {"features": [
            {"id": "internal-secret-id", "properties": {"OBJECTID": 1, "SecretValue": "do-not-export"},
             "geometry": {"type": "Polygon", "coordinates": [[[0,0],[1,1],[1,0],[0,1],[0,0]]]}}
        ]}}
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            output = Path(tmp) / "report.json"
            source.write_text(json.dumps(payload), encoding="utf-8")
            report = census_and_benchmark(source, expected_records=1, expected_hash="unused")
            output.write_text(json.dumps(report), encoding="utf-8")
            serialized = output.read_text(encoding="utf-8")
        self.assertEqual(report["status"], "census_complete_benchmark_blocked")
        self.assertEqual(report["schema_census"]["invalid_geometry_count"], 1)
        self.assertNotIn("do-not-export", serialized)
        self.assertNotIn("internal-secret-id", serialized)


if __name__ == "__main__":
    unittest.main()
