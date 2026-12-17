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
from scripts import topografi50_pilot_fixture as prior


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


class HeaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / "mark_ln25.zip"

    def test_exact_prior_mapping_and_counts(self):
        self.assertEqual({k:v[:2] for k,v in headers.CLASSES.items()}, prior.CLASSES)
        self.assertEqual(sum(v[2] for v in headers.CLASSES.values()), 418949)
        self.assertEqual(headers._classify(2635,"Glaciär"),"glacier")
        self.assertEqual(headers._classify(2648,"Ej karterat område"),"mapped_unknown")
        for code, label in [(2641,"Torg"), (2631,"Sjön"), (None,"Hav"), (True,"Hav")]:
            with self.assertRaisesRegex(headers.Error,"unreviewed_class"):
                headers._classify(code,label)

    def test_valid_prefixes(self):
        for big in (False,True):
            for envelope in (False,True):
                data = blob(big=big,envelope=envelope)
                self.assertEqual(headers._prefix("blob",len(data),data[:49]),(None,"xy" if envelope else "absent"))

    def test_prefix_anomalies(self):
        for kwargs, expected in [({"srs":4326},"header_srs_mismatch"),({"root":3},"root_not_2d_multipolygon"),({"parts":0},"root_part_count_invalid"),({"flags_extra":16},"empty_flag"),({"flags_extra":32},"unsupported_header_flags")]:
            data = blob(**kwargs)
            self.assertEqual(headers._prefix("blob",len(data),data[:49])[0],expected)
        self.assertEqual(headers._prefix("null",None,None)[0],"missing_or_nonblob")
        self.assertEqual(headers._prefix("blob",2,b"GP")[0],"short_prefix")
        data = bytearray(blob())
        struct.pack_into("<d",data,8,float("nan"))
        self.assertEqual(headers._prefix("blob",len(data),bytes(data[:49]))[0],"invalid_envelope")

    def test_blob_budget(self):
        with self.assertRaisesRegex(headers.Error,"geometry_blob_budget_denied"):
            headers._prefix("blob",headers.MAX_BLOB+1,b"GP")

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
            con.execute("INSERT INTO mark VALUES(2,?,2635,'Glaciär','not exported')",(blob(envelope=False),))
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
                    CLASSES={2631:("Hav","sea",1),2635:("Glaciär","glacier",1)})
        args.update(kw)
        with patch.multiple(crc, EXPECTED_BYTES=len(raw), EXPECTED_SHA256=hashlib.sha256(raw).hexdigest(),
                            EXPECTED_EXPANDED=len(data)), patch.multiple(schema, EXPECTED_CRC32=zlib.crc32(data), RESERVE=0), patch.multiple(headers, **args):
            return headers.review(self.path, confirmed=True)

    def test_clean_census_and_cleanup(self):
        data = self.fixture()
        raw = self.path.read_bytes()
        out = self.execute(data)
        self.assertTrue(out["geometry_header_verified"])
        self.assertEqual(out["feature_rows_read"],2)
        self.assertEqual(out["water_object_count"],1)
        self.assertEqual(out["class_category_counts"],{"sea":1,"glacier":1})
        self.assertEqual(out["geometry_envelope_header_counts"],{"absent":1,"xy":1})
        self.assertFalse(out["geometry_verified"])
        self.assertFalse(out["full_wkb_decoded"])
        self.assertFalse(out["accepted_reference"])
        self.assertNotIn("not exported",str(out))
        self.assertEqual(list(self.root.iterdir()),[self.path])
        self.assertEqual(self.path.read_bytes(),raw)

    def test_anomaly_aggregate_not_accepted(self):
        out = self.execute(self.fixture(blob(srs=4326)))
        self.assertFalse(out["geometry_header_verified"])
        self.assertEqual(out["status"],"local_norrbotten_mark_header_anomalies")
        self.assertEqual(out["geometry_header_issue_counts"],{"header_srs_mismatch":1})
        self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_count_mismatch(self):
        data = self.fixture()
        with self.assertRaisesRegex(headers.Error,"observed_class_count_mismatch"):
            self.execute(data, CLASSES={2631:("Hav","sea",2),2635:("Glaciär","glacier",1)})

    def test_deadline_cleanup(self):
        data = self.fixture()
        with self.assertRaisesRegex(headers.Error,"header_deadline_denied"):
            self.execute(data, MAX_SECONDS=-1)
        self.assertEqual(list(self.root.iterdir()),[self.path])

    def test_member_pin(self):
        data = self.fixture()
        with self.assertRaisesRegex(headers.Error,"member_sha256_pin_mismatch"):
            self.execute(data, EXPECTED_MEMBER_SHA256="0"*64)

    def test_confirmation(self):
        with self.assertRaisesRegex(headers.Error,"confirmation_required"):
            headers.review(self.path)
