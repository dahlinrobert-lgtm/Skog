"""Fabricated national records only; no order IDs or geometry from suppliers."""
import copy
import json
import unittest

from scripts import topografi50_national_delivery_metadata as meta


def fixture():
    return {"type": "FeatureCollection", "crs": copy.deepcopy(meta.CRS),
            "features": [
                {"type": "Feature", "properties": {
                    "orderidentitet": "synthetic-private-order",
                    "filnamn": name,
                    "statistik": [{"tabellnamn": table, "antalObjekt": 3}
                                  for table in sorted(tables)],
                }, "geometry": {"type": "Polygon", "coordinates": [
                    [[1, 2], [3, 2], [3, 4], [1, 4], [1, 2]]]},
                } for name, tables in meta.NATIONAL_TABLES.items()]}


def inspect(d):
    return meta.inspect_national_metadata(json.dumps(d).encode())


class MetadataTests(unittest.TestCase):
    def test_inventory_no_identifiers_or_coordinates_or_authorization(self):
        report = inspect(fixture())
        self.assertEqual(report["archive_count"], 13)
        self.assertEqual(report["mark_total_objects_declared"], 12)
        self.assertEqual(report["declared_epsg"], 3006)
        self.assertTrue(report["identical_delivery_rectangles"])
        self.assertNotIn("synthetic-private-order", json.dumps(report))
        self.assertNotIn("coordinates", json.dumps(report))
        for flag in ("county_pilot_verified", "archive_bytes_verified", "archive_contents_verified",
                     "coordinate_order_verified", "land_boundary_verified",
                     "download_authorized", "customer_publication"):
            self.assertIs(report[flag], False)

    def test_missing_duplicate_unreviewed_archive(self):
        for mutation in ("missing", "duplicate", "other", "path"):
            d = fixture()
            f = d["features"]
            if mutation == "missing":
                f.pop()
            elif mutation == "duplicate":
                f[1] = f[0]
            else:
                f[0]["properties"]["filnamn"] = "mark_25.zip" if mutation == "other" else "../mark_sverige.zip"
            with self.subTest(mutation=mutation), self.assertRaisesRegex(meta.MetadataError, "^national_inventory_mismatch$"):
                inspect(d)

    def test_order_mismatch_never_echoed(self):
        d = fixture()
        d["features"][1]["properties"]["orderidentitet"] = "different-private-id"
        with self.assertRaisesRegex(meta.MetadataError, "^order_identity_mismatch$"):
            inspect(d)

    def test_table_missing_extra_duplicate(self):
        for mutation in ("missing", "extra", "duplicate"):
            d = fixture()
            s = d["features"][0]["properties"]["statistik"]
            if mutation == "missing":
                s.pop()
            elif mutation == "extra":
                s[0]["tabellnamn"] = "unreviewed"
            else:
                s[1] = s[0]
            with self.subTest(mutation=mutation), self.assertRaisesRegex(meta.MetadataError, "^table_inventory_mismatch$"):
                inspect(d)

    def test_invalid_count(self):
        for count in (True, -1, 1.0, "1", None, 2**63):
            d = fixture()
            d["features"][0]["properties"]["statistik"][0]["antalObjekt"] = count
            with self.subTest(count=count), self.assertRaisesRegex(meta.MetadataError, "^table_count_invalid$"):
                inspect(d)

    def test_zero_allowed(self):
        d = fixture()
        d["features"][0]["properties"]["statistik"][0]["antalObjekt"] = 0
        self.assertEqual(inspect(d)["mark_total_objects_declared"], 9)

    def test_rectangle_mismatch(self):
        d = fixture()
        d["features"][1]["geometry"]["coordinates"] = [[[2, 2], [3, 2], [3, 4], [2, 4], [2, 2]]]
        with self.assertRaisesRegex(meta.MetadataError, "^delivery_rectangle_mismatch$"):
            inspect(d)

    def test_invalid_rectangle(self):
        for ring in ([[1, 2], [3, 4], [3, 2], [1, 4], [1, 2]],
                     [[1, 2], [3, 2], [3, 4], [1, 4], [2, 2]],
                     [[True, 2], [3, 2], [3, 4], [1, 4], [True, 2]],
                     [[10**100, 2], [3, 2], [3, 4], [1, 4], [10**100, 2]]):
            d = fixture()
            d["features"][0]["geometry"]["coordinates"] = [ring]
            with self.subTest(ring=ring), self.assertRaisesRegex(meta.MetadataError, "^delivery_rectangle_invalid$"):
                inspect(d)

    def test_wrong_crs_and_unknown_field(self):
        d = fixture()
        d["crs"]["properties"]["name"] = "EPSG:4326"
        with self.assertRaisesRegex(meta.MetadataError, "^metadata_crs$"):
            inspect(d)
        d = fixture()
        d["features"][0]["properties"]["url"] = "synthetic-token"
        with self.assertRaisesRegex(meta.MetadataError, "^metadata_schema$"):
            inspect(d)

    def test_malformed_duplicate_nonfinite_and_limits(self):
        for raw in (b'{', b'{"a":1,"a":2}', b'{"a":NaN}', b'\xff'):
            with self.assertRaisesRegex(meta.MetadataError, "^metadata_invalid$"):
                meta.inspect_national_metadata(raw)
        for raw in (b"", b"x" * (meta.MAX_METADATA_BYTES + 1)):
            with self.assertRaisesRegex(meta.MetadataError, "^metadata_size$"):
                meta.inspect_national_metadata(raw)
