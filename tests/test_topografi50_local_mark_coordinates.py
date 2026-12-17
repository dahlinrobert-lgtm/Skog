"""Synthetic class mapping and geometry-prefix-only regression tests."""
import hashlib
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

from scripts import topografi50_local_mark_headers as headers
from scripts import topografi50_local_mark_schema as schema
from scripts import topografi50_local_mark_crc as crc
from scripts import topografi50_local_mark_coordinates as coord


def blob(*, big=False, envelope=True, srs=3006, root=6, parts=1, flags_extra=0):
    endian = ">" if big else "<"
    bo = 0 if big else 1
    ring = [(0.,0.), (1.,0.),(1.,1.),(0.,0.)]
    polygon = bytes([bo]) + struct.pack(endian+"III",3,1,len(ring))
    polygon += b"".join(struct.pack(endian+"dd",*point) for point in ring)
    header = b"GP\x00" + bytes([bo | (2 if envelope else 0) | flags_extra]) + struct.pack(endian+"i",srs)
    if envelope:
        header += struct.pack(endian+"dddd",0,1,0,1)
    return header + bytes([bo]) + struct.pack(endian+"II",root,parts) + polygon


class CoordinateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / "mark_ln25.zip"

    def test_clean_both_byte_orders(self):
        for big in (False, True):
            self.assertEqual(coord._decode(blob(big=big)), (None, 4, 1))

    def test_missing_envelope(self):
        self.assertEqual(coord._decode(blob(envelope=False))[0], "observed_envelope_mismatch")

    def test_nested_type_and_order(self):
        d = bytearray(blob())
        struct.pack_into("<I", d, 50, 6)
        self.assertEqual(coord._decode(bytes(d))[0], "unexpected_nested_type")
        d[49] = 2
        self.assertEqual(coord._decode(bytes(d))[0], "invalid_wkb_byte_order")

    def test_nonfinite_and_envelope(self):
        d = bytearray(blob())
        struct.pack_into("<d", d, 62, float("nan"))
        self.assertEqual(coord._decode(bytes(d))[0], "nonfinite_coordinate")
        d = bytearray(blob())
        struct.pack_into("<d", d, 16, 2.)
        self.assertEqual(coord._decode(bytes(d))[0], "envelope_coordinate_mismatch")

    def test_open_ring(self):
        d = bytearray(blob())
        struct.pack_into("<d", d, len(d)-16, 0.5)
        self.assertEqual(coord._decode(bytes(d))[0], "ring_not_closed")

    def test_trailing_and_truncated(self):
        self.assertEqual(coord._decode(blob()+b"x")[0], "trailing_wkb_bytes")
        self.assertIsNotNone(coord._decode(blob()[:-1])[0])

    def test_topology_is_not_claimed(self):
        d = bytearray(blob())
        # Closed degenerate ring is structurally valid but not a valid polygon.
        for offset in range(62, len(d), 16):
            struct.pack_into("<dd", d, offset, 0., 0.)
        struct.pack_into("<dddd", d, 8, 0., 0., 0., 0.)
        self.assertEqual(coord._decode(bytes(d)), (None, 4, 1))

    def fixture(self, g=None):
        db = self.root / "fixture.gpkg"
        con = sqlite3.connect(db)
        try:
            con.executescript("""
              PRAGMA application_id=1196444487;
              PRAGMA user_version=10200;
              CREATE TABLE gpkg_contents(table_name TEXT,data_type TEXT,srs_id INTEGER);
              CREATE TABLE gpkg_geometry_columns(table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER,z INTEGER,m INTEGER);
              CREATE TABLE gpkg_spatial_ref_sys(srs_id INTEGER,organization TEXT,organization_coordsys_id INTEGER);
              CREATE TABLE mark(fid INTEGER PRIMARY KEY,geom MULTIPOLYGON,objekttypnr MEDIUMINT,objekttyp TEXT(255),objektidentitet TEXT);
              INSERT INTO gpkg_contents VALUES('mark','features',3006);
              INSERT INTO gpkg_geometry_columns VALUES('mark','geom','MULTIPOLYGON',3006,0,0);
              INSERT INTO gpkg_spatial_ref_sys VALUES(3006,'EPSG',3006);
            """)
            con.execute("INSERT INTO mark VALUES(1,?,2631,'Hav','not exported')",(blob() if g is None else g,))
            con.execute("INSERT INTO mark VALUES(2,?,2635,'Glaciär','not exported')",(blob(),))
            con.commit()
        finally:
            con.close()
        data = db.read_bytes()
        db.unlink()
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("fixture.gpkg", data)
        return data

    def execute(self, data, **kw):
        raw = self.path.read_bytes()
        args = dict(EXPECTED_MEMBER_SHA256=hashlib.sha256(data).hexdigest(),
                    MAX_BLOB=len(blob()), CLASSES={2631:("Hav","sea",1),2635:("Glaciär","glacier",1)})
        args.update(kw)
        with patch.multiple(crc, EXPECTED_BYTES=len(raw), EXPECTED_SHA256=hashlib.sha256(raw).hexdigest(),
                            EXPECTED_EXPANDED=len(data)), patch.multiple(schema, EXPECTED_CRC32=zlib.crc32(data), RESERVE=0), patch.multiple(coord, **args):
            return coord.review(self.path, confirmed=True)


    def test_full_census_and_cleanup(self):
        data = self.fixture()
        raw = self.path.read_bytes()
        out = self.execute(data)
        self.assertTrue(out["geometry_structure_verified"])
        self.assertTrue(out["full_wkb_decoded"])
        self.assertEqual(out["coordinate_pairs_in_clean_rows"], 8)
        self.assertEqual(out["rings_in_clean_rows"], 2)
        self.assertFalse(out["topology_verified"])
        self.assertFalse(out["geometry_verified"])
        self.assertFalse(out["accepted_reference"])
        self.assertEqual(self.path.read_bytes(), raw)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_anomaly_aggregate(self):
        d = bytearray(blob())
        struct.pack_into("<d", d, len(d)-16, 0.5)
        out = self.execute(self.fixture(bytes(d)))
        self.assertFalse(out["geometry_structure_verified"])
        self.assertEqual(out["geometry_structure_issue_counts"], {"ring_not_closed":1})
        self.assertEqual(out["geometry_issue_category_counts"], {"sea":1})
        self.assertFalse(out["full_wkb_decoded"])
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_deadline_and_member_pin(self):
        data = self.fixture()
        with self.assertRaisesRegex(coord.Error, "coordinate_deadline_denied"):
            self.execute(data, MAX_SECONDS=-1)
        with self.assertRaisesRegex(coord.Error, "member_sha256_pin_mismatch"):
            self.execute(data, EXPECTED_MEMBER_SHA256="0"*64)
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_confirmation(self):
        with self.assertRaisesRegex(coord.Error, "confirmation_required"):
            coord.review(self.path)

