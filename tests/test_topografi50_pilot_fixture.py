"""Only generated, tiny synthetic fixtures. No download or private source data."""
import hashlib
import io
import json
import sqlite3
import struct
import unittest
import warnings
import zipfile
from contextlib import closing
from unittest.mock import patch

from scripts import topografi50_pilot_fixture as pilot

try:
    from shapely.geometry import Polygon, box
    HAS_GEOS = True
except ImportError:
    HAS_GEOS = False


def wkb_box(x0=0, y0=0, x1=1, y1=1):
    points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return struct.pack("<BIII", 1, 3, 1, len(points)) + b"".join(
        struct.pack("<dd", *p) for p in points)


def blob(wkb=None, srs=3006):
    return b"GP\x00\x01" + struct.pack("<i", srs) + (wkb_box() if wkb is None else wkb)


def sqlite_fixture(rows, srs=3006, kind="GEOMETRY", app_id=0x47504B47):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(f"PRAGMA application_id={app_id}")
        db.execute("CREATE TABLE gpkg_geometry_columns (table_name, column_name, geometry_type_name, srs_id, z, m)")
        db.execute("INSERT INTO gpkg_geometry_columns VALUES ('mark','geom',?,?,0,0)", (kind, srs))
        db.execute("CREATE TABLE mark (objekttypnr, objekttyp, geom)")
        db.executemany("INSERT INTO mark VALUES (?,?,?)", rows)
        db.commit()
        return db.serialize()


def delivery(rows=None, manifest=None, extra=None, **db_kwargs):
    db_bytes = sqlite_fixture([(2631, "Hav", blob())] if rows is None else rows, **db_kwargs)
    with io.BytesIO() as stream:
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
            value = json.dumps(pilot.SCOPE if manifest is None else manifest).encode()
            archive.writestr("synthetic_manifest.json", value)
            archive.writestr("synthetic_mark.gpkg", db_bytes)
            if extra is not None:
                archive.writestr(extra, b"unexpected")
        return stream.getvalue()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def inspect(raw):
    return pilot.inspect_fixture(raw, digest(raw))


class CustodyTests(unittest.TestCase):
    def test_exact_classes(self):
        for code, (name, category) in pilot.CLASSES.items():
            with self.subTest(code=code):
                self.assertEqual(pilot.classify(code, name), category)
        self.assertEqual(pilot.classify(2648, "Ej karterat område"), "mapped_unknown")
        self.assertEqual(pilot.classify(2635, "Glaciär"), "glacier")

    def test_unknown_wrong_name_and_wrong_type_rejected(self):
        for code, name in [(2641, "unknown"), (2631, "Sjö"), ("2631", "Hav"),
                           (2631, None), (True, "Hav"), (2631, "hav")]:
            with self.subTest(code=code, name=name), self.assertRaisesRegex(pilot.PilotError, "^unreviewed_class$"):
                pilot.classify(code, name)

    def test_header_census_is_not_geometry_verification(self):
        raw = delivery([(2631, "Hav", blob()), (2645, "Barr- och blandskog", blob()),
                        (2648, "Ej karterat område", blob())])
        report = inspect(raw)
        self.assertEqual(report["feature_count"], 3)
        self.assertEqual(report["class_counts"]["land"], 1)
        self.assertEqual(report["class_counts"]["sea"], 1)
        self.assertEqual(report["class_counts"]["mapped_unknown"], 1)
        self.assertFalse(report["geometry_validity_checked"])
        self.assertFalse(report["real_delivery_verified"])
        self.assertFalse(report["land_boundary_verified"])

    def test_digest_mutation(self):
        raw = delivery()
        with self.assertRaisesRegex(pilot.PilotError, "^archive_digest$"):
            pilot.inspect_fixture(raw + b"!", digest(raw))

    def test_scope_and_type_denied(self):
        for change in [{"county_code": "01"}, {"fixture_only": False}, {"crs": 4326},
                       {"fixture_only": 1}, {"license_declared": "CC-BY-4.0"},
                       {"unexpected": True}]:
            with self.subTest(change=change), self.assertRaisesRegex(pilot.PilotError, "^manifest_invalid$"):
                inspect(delivery(manifest={**pilot.SCOPE, **change}))

    def test_unexpected_and_traversal_member(self):
        for extra in ("../escape", "/absolute", "another.gpkg", "synthetic_mark.gpkg"):
            with self.subTest(extra=extra), warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with self.assertRaisesRegex(pilot.PilotError, "^archive_members$"):
                    inspect(delivery(extra=extra))

    def test_crc_failure_even_with_new_digest(self):
        raw = bytearray(delivery())
        offset = raw.index(b'"fixture_only"')
        raw[offset] ^= 1
        with self.assertRaisesRegex(pilot.PilotError, "^archive_invalid$"):
            inspect(bytes(raw))

    def test_archive_limit(self):
        with patch.object(pilot, "MAX_ARCHIVE_BYTES", 10):
            with self.assertRaisesRegex(pilot.PilotError, "^archive_size$"):
                inspect(delivery())

    def test_declared_crs_and_type(self):
        for kwargs in ({"srs": 4326}, {"kind": "LINESTRING"}, {"app_id": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(pilot.PilotError, "^fixture_schema$"):
                inspect(delivery(**kwargs))

    def test_bad_geometry_header(self):
        for geometry in (None, b"garbage", blob(srs=4326), blob(b"\x01" + struct.pack("<I", 2) + b"\x00"*32)):
            with self.subTest(geometry=geometry), self.assertRaisesRegex(pilot.PilotError, "^fixture_geometry_header$"):
                inspect(delivery([(2631, "Hav", geometry)]))

    def test_feature_cap_and_empty(self):
        for rows in ([], [(2631, "Hav", blob())] * (pilot.MAX_FEATURES + 1)):
            with self.assertRaisesRegex(pilot.PilotError, "^fixture_feature_limit$"):
                inspect(delivery(rows))

    def test_invalid_archive_sanitized(self):
        with self.assertRaisesRegex(pilot.PilotError, "^archive_invalid$"):
            inspect(b"not an archive")


@unittest.skipUnless(HAS_GEOS, "Shapely not installed; dedicated CI requires it")
class PartitionTests(unittest.TestCase):
    def audit(self, entries, ref=None):
        raw = delivery([(code, name, blob(g.wkb)) for code, name, g in entries])
        return pilot.audit_partition_fixture(raw, digest(raw), (box(0, 0, 10, 10) if ref is None else ref).wkb)

    def test_coast_island_lake_outside_and_holes(self):
        ref = box(0, 0, 10, 10)
        island, lake = box(1, 1, 2, 2), box(6, 6, 7, 7)
        sea = box(-2, 0, 5, 10).difference(island)
        mainland = box(5, 0, 10, 10).difference(lake)
        report = self.audit([(2631, "Hav", sea), (2640, "Öppen mark", island),
                             (2645, "Barr- och blandskog", mainland), (2632, "Sjö", lake)], ref)
        self.assertEqual(report["status"], "synthetic_partition_complete")
        self.assertEqual(report["classified_m2"]["sea"], 49)
        self.assertEqual(report["classified_m2"]["land"], 50)
        self.assertEqual(report["classified_m2"]["lake"], 1)
        self.assertEqual(report["outside_reference_m2"], 20)
        self.assertEqual(report["uncovered_unknown_m2"], 0)
        self.assertFalse(report["land_boundary_verified"])

    def test_glacier_and_unknown_separate(self):
        report = self.audit([(2635, "Glaciär", box(0, 0, 5, 10)),
                             (2648, "Ej karterat område", box(5, 0, 8, 10))])
        self.assertEqual(report["status"], "requires_review")
        self.assertEqual(report["classified_m2"]["glacier"], 50)
        self.assertEqual(report["classified_m2"]["mapped_unknown"], 30)
        self.assertEqual(report["uncovered_unknown_m2"], 20)
        self.assertEqual(report["classified_m2"]["land"], 0)

    def test_overlap_duplicate_and_touch(self):
        for right in (box(0, 0, 5, 10), box(4.99, 0, 10, 10)):
            with self.assertRaisesRegex(pilot.PilotError, "^positive_overlap$"):
                self.audit([(2640, "Öppen mark", box(0, 0, 5, 10)),
                            (2631, "Hav", right)])
        report = self.audit([(2640, "Öppen mark", box(0, 0, 5, 10)),
                             (2631, "Hav", box(5, 0, 10, 10))])
        self.assertEqual(report["status"], "synthetic_partition_complete")

    def test_invalid_polygon(self):
        bowtie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
        with self.assertRaisesRegex(pilot.PilotError, "^invalid_polygon$"):
            self.audit([(2631, "Hav", bowtie)])

    def test_outside_land_not_counted(self):
        report = self.audit([(2640, "Öppen mark", box(12, 0, 15, 10))])
        self.assertEqual(report["classified_m2"]["land"], 0)
        self.assertEqual(report["outside_reference_m2"], 30)
        self.assertEqual(report["uncovered_unknown_m2"], 100)
        self.assertEqual(report["status"], "requires_review")


@unittest.skipUnless(HAS_GEOS, "Shapely not installed; dedicated CI requires it")
class FootprintTests(unittest.TestCase):
    def compare(self, entries, footprint, ref=None):
        raw = delivery([(code, name, blob(g.wkb)) for code, name, g in entries])
        return pilot.audit_footprint_fixture(
            raw, digest(raw), (box(0, 0, 10, 10) if ref is None else ref).wkb,
            footprint.wkb)

    def test_coastal_footprint_outside_is_not_water(self):
        report = self.compare([
            (2631, "Hav", box(-2, 0, 5, 10)),
            (2645, "Barr- och blandskog", box(5, 0, 10, 10)),
        ], box(-2, 0, 8, 10))
        self.assertEqual(report["footprint_m2"], 100)
        self.assertEqual(report["inside_administrative_m2"], 80)
        self.assertEqual(report["outside_administrative_m2"], 20)
        self.assertEqual(report["classified_m2"]["sea"], 50)
        self.assertEqual(report["classified_m2"]["land"], 30)
        self.assertEqual(report["uncovered_unknown_m2"], 0)
        self.assertFalse(report["reference_partition_requires_review"])
        for flag in ("hypothesis_selected", "real_delivery_verified",
                     "land_boundary_verified", "pixel_content_verified",
                     "customer_publication"):
            self.assertFalse(report[flag])

    def test_disjoint_and_boundary_only_are_not_water(self):
        entries = [(2631, "Hav", box(0, 0, 10, 10))]
        for footprint in (box(10, 0, 12, 10), box(20, 0, 22, 10)):
            with self.subTest(footprint=footprint.bounds):
                report = self.compare(entries, footprint)
                self.assertEqual(report["inside_administrative_m2"], 0)
                self.assertEqual(report["outside_administrative_m2"], 20)
                self.assertEqual(sum(report["classified_m2"].values()), 0)
                self.assertEqual(report["uncovered_unknown_m2"], 0)

    def test_unknown_glacier_and_inland_water_are_distinct(self):
        report = self.compare([
            (2632, "Sjö", box(0, 0, 2, 10)),
            (2633, "Vattendragsyta", box(2, 0, 3, 10)),
            (2634, "Anlagt vatten", box(3, 0, 4, 10)),
            (2635, "Glaciär", box(4, 0, 5, 10)),
            (2648, "Ej karterat område", box(5, 0, 7, 10)),
        ], box(1, 0, 9, 10))
        self.assertEqual(report["classified_m2"], {
            "artificial_water": 10, "glacier": 10, "lake": 10,
            "land": 0, "mapped_unknown": 20, "river": 10, "sea": 0})
        self.assertEqual(report["uncovered_unknown_m2"], 20)
        self.assertTrue(report["reference_partition_requires_review"])

    def test_two_hypotheses_remain_unselected(self):
        entries = [(2640, "Öppen mark", box(0, 0, 5, 10)),
                   (2631, "Hav", box(5, 0, 10, 10))]
        land = self.compare(entries, box(0, 0, 5, 10))
        water = self.compare(entries, box(5, 0, 10, 10))
        self.assertEqual(land["classified_m2"]["land"], 50)
        self.assertEqual(water["classified_m2"]["sea"], 50)
        for report in (land, water):
            self.assertFalse(report["hypothesis_selected"])

    def test_overlap_even_outside_footprint_fails_closed(self):
        with self.assertRaisesRegex(pilot.PilotError, "^positive_overlap$"):
            self.compare([(2640, "Öppen mark", box(0, 0, 5, 10)),
                          (2631, "Hav", box(4, 0, 7, 10))], box(8, 0, 9, 10))

    def test_invalid_footprint_and_changed_archive_fail_closed(self):
        raw = delivery()
        for bad in (None, b"garbage", Polygon([(0, 0), (1, 1),
                                             (1, 0), (0, 1)]).wkb):
            with self.subTest(bad_type=type(bad)):
                with self.assertRaisesRegex(pilot.PilotError, "^(invalid_polygon|overlay_incomplete)$"):
                    pilot.audit_footprint_fixture(raw, digest(raw), box(0, 0, 10, 10).wkb, bad)
        with self.assertRaisesRegex(pilot.PilotError, "^archive_digest$"):
            pilot.audit_footprint_fixture(
                raw + b"!", digest(raw), box(0, 0, 10, 10).wkb, box(0, 0, 1, 1).wkb)


if __name__ == "__main__":
    unittest.main()
