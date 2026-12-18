import contextlib
import math
from pathlib import Path
import sqlite3
import struct
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_candidate_wkb as w

r, c = w.root, w.prefix
SQUARE = ((0,0),(1,0),(1,1),(0,0))


def polygon(coords=SQUARE, order="<", kind=3):
    return struct.pack(order+"BIII",int(order=="<"),kind,1,len(coords)) + b"".join(struct.pack(order+"dd",*p) for p in coords)


def gpkg(wkb, envelope=True, bounds=(0,1,0,1), order="<"):
    return b"GP\x00" + bytes([int(order=="<")+(2 if envelope else 0)]) + struct.pack(order+"i",3006) + (struct.pack(order+"dddd",*bounds) if envelope else b"") + wkb


def multi(*parts, order="<"):
    return struct.pack(order+"BII",int(order=="<"),6,len(parts)) + b"".join(parts)


class CandidateWKBTests(unittest.TestCase):
    def decode(self, data, category="prior_polygon_prefix_pass"):
        return w._decode(data,category,time.monotonic()+10)

    def test_polygon_both_endian(self):
        for order in ("<",">"):
            self.assertEqual(self.decode(gpkg(polygon(order=order),order=order)),(None,1,1,4))

    def test_multipolygon_mixed_endian(self):
        data=gpkg(multi(polygon(),polygon(order=">"),order=">"))
        self.assertEqual(self.decode(data,"multipolygon_2d"),(None,2,2,8))

    def test_absent_envelope_not_fabricated(self):
        data=gpkg(multi(polygon()),False)
        self.assertEqual(self.decode(data,"multipolygon_2d"),(None,1,1,4))

    def test_ring_closure_and_finiteness(self):
        self.assertEqual(self.decode(gpkg(polygon(SQUARE[:-1]+((0,1),))))[0],"ring_not_closed")
        self.assertEqual(self.decode(gpkg(polygon(SQUARE[:-1]+((math.nan,0),))))[0],"nonfinite_coordinate")

    def test_nested_type_and_counts(self):
        self.assertEqual(self.decode(gpkg(struct.pack("<BII",1,6,0)+polygon()),"multipolygon_2d")[0],"polygon_count_invalid")
        self.assertEqual(self.decode(gpkg(multi(polygon(kind=6))),"multipolygon_2d")[0],"unexpected_wkb_type")
        bad=bytearray(polygon());struct.pack_into("<I",bad,9,999)
        self.assertEqual(self.decode(gpkg(bytes(bad)))[0],"ring_point_count_invalid")

    def test_trailing_and_envelope_disagreement(self):
        self.assertEqual(self.decode(gpkg(polygon()+b"x"))[0],"trailing_wkb_bytes")
        self.assertEqual(self.decode(gpkg(polygon(),bounds=(0,2,0,1)))[0],"envelope_coordinate_mismatch")

    def test_budget_and_deadline(self):
        with self.assertRaisesRegex(w.Error,"budget_denied"):
            self.decode(b"\x00"*(w.MAX_BLOB+1))
        with self.assertRaisesRegex(w.Error,"deadline_denied"):
            w._decode(gpkg(polygon()),"prior_polygon_prefix_pass",0)

    @contextlib.contextmanager
    def pins(self):
        sparse={k:{y:{} for y in c.prior.BUCKETS} for k in c.TARGETS}
        sparse["2580"]["2025"]={"image_analysis":1}
        sparse["2582"]["2024"]={"image_analysis":1}
        sparse["2582"]["before_2022"]={"change_analysis":1}
        observed={"2580":{"rows":1,"issues":{},"envelopes":{"xy":1},"max_blob_bytes":len(gpkg(polygon()))},
                  "2582":{"rows":1,"issues":{"root_not_2d_polygon":1},"envelopes":{},"max_blob_bytes":len(gpkg(multi(polygon()))) }}
        # Root diagnostic historically assumes the pinned nonzero issue count for each target.
        # Use a multi in both fixture groups, matching that invariant.
        observed["2580"]={"rows":1,"issues":{"root_not_2d_polygon":1},"envelopes":{},"max_blob_bytes":len(gpkg(multi(polygon())))}
        types={k:{"multipolygon_2d":1} for k in c.TARGETS}
        with patch.object(c.base,"EXPECTED_ROWS",4),patch.object(c.prior,"OBSERVED",{
            "2580":(1,0,(0,0,0,0,1,0)), "2582":(2,0,(1,0,0,1,0,0))
        }),patch.object(c.written,"OBSERVED_SOURCES",sparse),patch.object(c,"EXPECTED_CANDIDATES",{"2580":1,"2582":1}),patch.object(r,"OBSERVED",observed),patch.object(w,"OBSERVED_TYPES",types):
            yield

    def rows(self, bad=False):
        a=gpkg(multi(polygon(SQUARE[:-1]+((0,1),)) if bad else polygon()))
        b=gpkg(multi(polygon()))
        return [("2580","2025-12-22T23:59:59","Bildanalys",1,"blob",len(a),a),
                ("2582","2024-01-01T00:00:00","Bildanalys",1,"blob",len(b),b),
                ("2582","2021-01-01T00:00:00","Förändringsanalys",None,None,None,None),
                ("2501",None,None,None,None,None,None)]

    def test_reconciled_census_and_issue_retained(self):
        for bad in (False,True):
            with self.pins():
                report=w._records(self.rows(bad),time.monotonic()+10)
            self.assertEqual(report["candidate_rows_read"],2)
            self.assertEqual(report["geometry_structure_issue_rows"],int(bad))
            self.assertEqual(report["geometry_structure_verified"],not bad)
            self.assertEqual(report["candidate_wkb_by_municipality"]["2580"]["rows"],1)

    def test_root_census_mismatch_denied(self):
        with self.pins(),patch.object(w,"OBSERVED_TYPES",{}),self.assertRaisesRegex(w.Error,"root_type_census_mismatch"):
            w._records(self.rows(),time.monotonic()+10)

    def test_outside_and_length_denied(self):
        rows=self.rows(); rows[-1]=("2501",None,None,1,"blob",1,b"x")
        with self.pins(),self.assertRaisesRegex(w.Error,"out_of_scope"):
            w._records(rows,time.monotonic()+10)
        rows=self.rows(); rows[0]=(*rows[0][:5],999,rows[0][-1])
        with self.pins(),self.assertRaisesRegex(w.Error,"full_blob_projection_denied"):
            w._records(rows,time.monotonic()+10)

    def test_sql_readonly_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp).resolve()/"data.gpkg"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, KallaDatum TEXT, geom BLOB)")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?,?)",[
                    (*self.rows()[0][:3],self.rows()[0][-1]),(*self.rows()[1][:3],self.rows()[1][-1]),
                    (*self.rows()[2][:3],b"secret"),("2501","2024-01-01T00:00:00","secret",b"outside")])
            db.close(); original=path.read_bytes()
            with self.pins():
                report=w._scan(path)
            self.assertEqual(report["candidate_rows_read"],2)
            self.assertEqual(report["geometry_structure_issue_rows"],0)
            self.assertNotIn("secret",str(report))
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(list(path.parent.iterdir()),[path])

    def test_full_projection_requires_consumer(self):
        with self.assertRaisesRegex(w.Error,"consumer_required"):
            c._scan(None,full_blob=True)

    def test_confirmation_first(self):
        with patch.object(c.source,"_review",side_effect=AssertionError):
            with self.assertRaisesRegex(w.Error,"confirmation_required"):
                w.review(None)

    def test_member_pin(self):
        with patch.object(w,"_scan",side_effect=AssertionError):
            with self.assertRaisesRegex(w.Error,"member_pin_mismatch"):
                w._inspect(None,{},0,0,"bad")


if __name__=="__main__":
    unittest.main()
