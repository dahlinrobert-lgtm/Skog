import contextlib
from pathlib import Path
import sqlite3
import struct
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_candidate_root_types as r
from scripts import sentinel_reference_completed_backup_candidate_geometry_prefix as c


def blob(root=3, *, envelope=True, order="<", srs=3006):
    header = b"GP\x00" + bytes([3 if envelope else 1]) + struct.pack("<i", srs)
    if envelope:
        header += struct.pack("<dddd", 0, 1, 0, 1)
    return header + struct.pack(order + "BIII", int(order == "<"), root, 1, 4) + struct.pack(order + "8d", 0, 0, 1, 0, 1, 1, 0, 0)


class CandidateRootTypeTests(unittest.TestCase):
    def categories(self, data):
        return r._category("blob", len(data), data[:49])

    def test_fixed_type_buckets(self):
        for root, name in [(3,"prior_polygon_prefix_pass"),(6,"multipolygon_2d"),
                           (1003,"polygon_z"),(1006,"multipolygon_z"),
                           (2003,"polygon_m"),(2006,"multipolygon_m"),
                           (3003,"polygon_zm"),(3006,"multipolygon_zm"),
                           (7,"other_root_type"),(0x80000003,"other_root_type")]:
            for env in (True, False):
                for order in ("<", ">"):
                    self.assertEqual(self.categories(blob(root,envelope=env,order=order)), name)

    def test_bad_header_not_reclassified(self):
        self.assertEqual(self.categories(blob(6,srs=4326)), "other_prefix_issue")
        self.assertEqual(r._category("blob", 4, b"GP\x00\x01"), "other_prefix_issue")
        self.assertEqual(r._category("null", None, None), "other_prefix_issue")

    def test_root_only_not_structural_validation(self):
        data = bytearray(blob(6))
        data[45:49] = b"\x00"*4
        self.assertEqual(self.categories(bytes(data)), "multipolygon_2d")

    @contextlib.contextmanager
    def pins(self):
        sparse = {k: {y: {} for y in c.prior.BUCKETS} for k in c.TARGETS}
        sparse["2580"]["2025"] = {"image_analysis": 1}
        sparse["2582"]["2024"] = {"image_analysis": 1}
        sparse["2582"]["before_2022"] = {"change_analysis": 1}
        observed = {
            "2580":{"rows":1,"issues":{"root_not_2d_polygon":1},"envelopes":{},"max_blob_bytes":len(blob(6))},
            "2582":{"rows":1,"issues":{"root_not_2d_polygon":1},"envelopes":{},"max_blob_bytes":len(blob(1003, envelope=False))},
        }
        with patch.object(c.base,"EXPECTED_ROWS",4), patch.object(c.prior,"OBSERVED",{
            "2580":(1,0,(0,0,0,0,1,0)), "2582":(2,0,(1,0,0,1,0,0))
        }), patch.object(c.written,"OBSERVED_SOURCES",sparse), patch.object(c,"EXPECTED_CANDIDATES",{"2580":1,"2582":1}), patch.object(r,"OBSERVED",observed):
            yield

    def rows(self):
        a,b = blob(6),blob(1003,envelope=False)
        return [("2580","2025-12-22T23:59:59","Bildanalys",1,"blob",len(a),a[:49]),
                ("2582","2024-01-01T00:00:00","Bildanalys",1,"blob",len(b),b[:49]),
                ("2582","2021-01-01T00:00:00","Förändringsanalys",None,None,None,None),
                ("2501",None,None,None,None,None,None)]

    def test_reconciled_census(self):
        with self.pins():
            result = r._records(self.rows(),time.monotonic()+10)
        self.assertEqual(result["geometry_header_issue_rows"],2)
        self.assertEqual(result["root_type_categories_by_municipality"],{"2580":{"multipolygon_2d":1},"2582":{"polygon_z":1}})

    def test_previous_census_mismatch_denied(self):
        rows = self.rows()
        data = blob()
        rows[0] = (*rows[0][:5],len(data),data[:49])
        with self.pins(), self.assertRaisesRegex(r.Error,"observed_candidate_prefix_census_mismatch"):
            r._records(rows,time.monotonic()+10)

    def test_outside_projection_denied(self):
        rows = self.rows()
        rows[-1] = ("2501",None,None,1,"blob",100,b"secret")
        with self.pins(), self.assertRaisesRegex(r.Error,"out_of_scope_geometry_projection_denied"):
            r._records(rows,time.monotonic()+10)

    def test_readonly_sql_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp).resolve()/"data.gpkg"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, KallaDatum TEXT, geom BLOB)")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?,?)", [
                    (*self.rows()[0][:3],blob(6)),(*self.rows()[1][:3],blob(1003,envelope=False)),
                    (*self.rows()[2][:3],b"secret"),("2501","2024-01-01T00:00:00","secret",b"outside")])
            db.close()
            before = path.read_bytes()
            with self.pins():
                result = r._scan(path)
            self.assertEqual(result["geometry_header_issue_rows"],2)
            self.assertNotIn("secret",str(result))
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(list(path.parent.iterdir()),[path])

    def test_requires_confirmation(self):
        with patch.object(c.source,"_review",side_effect=AssertionError):
            with self.assertRaisesRegex(r.Error,"confirmation_required"):
                r.review(None)

    def test_member_pin_preserved(self):
        with patch.object(r,"_scan",side_effect=AssertionError):
            with self.assertRaisesRegex(r.Error,"member_pin_mismatch"):
                r._inspect(None,{},0,0,"bad")


if __name__ == "__main__":
    unittest.main()
