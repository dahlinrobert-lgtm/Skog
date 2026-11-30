import csv
import gzip
import json
import tempfile
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point

from scripts.build_ortnamn_search_index import build_index, read_crosswalk


class OrtnamnSearchIndexBuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.crosswalk_path = self.root / "municipalities.csv"
        with self.crosswalk_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["municipality_code", "municipality_name"])
            writer.writeheader()
            writer.writerows([
                {"municipality_code": "2580", "municipality_name": "Luleå"},
                {"municipality_code": "2480", "municipality_name": "Umeå"},
            ])
        self.frame = gpd.GeoDataFrame([
            {"kommunkod": "2580", "ortnamn": "Sunderbyn", "detaljtyp": "TRAKTTX", "geometry": Point(800000, 7300000)},
            {"kommunkod": "2580", "ortnamn": "Södra Sunderbyn", "detaljtyp": "BEBTÄTTX", "geometry": Point(801000, 7301000)},
            {"kommunkod": "2480", "ortnamn": "Sunderbyn", "detaljtyp": "TRAKTTX", "geometry": Point(700000, 7100000)},
        ], geometry="geometry", crs="EPSG:3006")

    def tearDown(self):
        self.temp.cleanup()

    def test_reads_four_digit_municipality_codes_as_strings(self):
        result = read_crosswalk(self.crosswalk_path)
        self.assertEqual(result, {"2580": "Luleå", "2480": "Umeå"})

    def test_builds_municipality_partitions_and_transforms_coordinates(self):
        output = self.root / "index"
        manifest = build_index(self.frame, read_crosswalk(self.crosswalk_path), output, "sourcehash", "crosswalkhash")
        self.assertEqual(manifest["municipalityCount"], 2)
        self.assertEqual(manifest["featureCount"], 3)
        self.assertEqual({m["code"] for m in manifest["municipalities"]}, {"2580", "2480"})
        with gzip.open(output / "places" / "2580.json.gz", "rt", encoding="utf-8") as stream:
            records = json.load(stream)
        self.assertEqual(len(records), 2)
        sunderbyn = next(record for record in records if record["name"] == "Sunderbyn")
        self.assertEqual(sunderbyn["municipalityCode"], "2580")
        self.assertEqual(sunderbyn["municipalityName"], "Luleå")
        self.assertGreater(sunderbyn["longitude"], 10)
        self.assertLess(sunderbyn["longitude"], 30)
        self.assertGreater(sunderbyn["latitude"], 50)
        self.assertLess(sunderbyn["latitude"], 70)
        self.assertEqual(manifest["source"]["coordinateSemantics"], "cartographic_label_position")

    def test_fails_closed_when_crosswalk_does_not_cover_source_codes(self):
        with self.assertRaisesRegex(ValueError, "match source codes exactly"):
            build_index(self.frame, {"2580": "Luleå"}, self.root / "bad", "s", "c")

    def test_rejects_wrong_source_crs(self):
        wrong = self.frame.set_crs("EPSG:4326", allow_override=True)
        with self.assertRaisesRegex(ValueError, "Expected source CRS EPSG:3006"):
            build_index(wrong, read_crosswalk(self.crosswalk_path), self.root / "bad", "s", "c")

    def test_rejects_duplicate_or_conflicting_crosswalk_rows(self):
        with self.crosswalk_path.open("a", encoding="utf-8") as stream:
            stream.write("2580,Wrong municipality\n")
        with self.assertRaisesRegex(ValueError, "Conflicting municipality names"):
            read_crosswalk(self.crosswalk_path)


if __name__ == "__main__":
    unittest.main()
