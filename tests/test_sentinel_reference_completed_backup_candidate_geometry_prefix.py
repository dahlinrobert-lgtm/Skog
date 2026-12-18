import contextlib
from pathlib import Path
import sqlite3
import struct
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_candidate_geometry_prefix as c


def polygon(envelope=True, root=3, srs=3006):
    header = b"GP\x00" + bytes([3 if envelope else 1]) + struct.pack("<i", srs)
    if envelope:
        header += struct.pack("<dddd", 0, 1, 0, 1)
    return header + struct.pack("<BIII", 1, root, 1, 4) + struct.pack("<8d", 0, 0, 1, 0, 1, 1, 0, 0)


class CandidatePrefixTests(unittest.TestCase):
    @contextlib.contextmanager
    def pins(self):
        sparse = {k: {y: {} for y in c.prior.BUCKETS} for k in c.TARGETS}
        sparse["2580"]["2025"] = {"image_analysis": 1}
        sparse["2582"]["2024"] = {"image_analysis": 1}
        sparse["2582"]["before_2022"] = {"change_analysis": 1}
        with patch.object(c.base, "EXPECTED_ROWS", 4), patch.object(c.prior, "OBSERVED", {
            "2580": (1, 0, (0, 0, 0, 0, 1, 0)),
            "2582": (2, 0, (1, 0, 0, 1, 0, 0)),
        }), patch.object(c.written, "OBSERVED_SOURCES", sparse), patch.object(c, "EXPECTED_CANDIDATES", {"2580": 1, "2582": 1}):
            yield

    def rows(self):
        a,b = polygon(),polygon(False)
        return [("2580","2025-12-22T23:59:59","Bildanalys",1,"blob",len(a),a[:49]),
                ("2582","2024-01-01T00:00:00","Bildanalys",1,"blob",len(b),b[:49]),
                ("2582","2021-01-01T00:00:00","Förändringsanalys",None,None,None,None),
                ("2501",None,None,None,None,None,None)]

    def test_header_variants(self):
        for env in (True,False):
            p = polygon(env)
            self.assertEqual(c._prefix("blob",len(p),p[:49]), (None,"xy" if env else "absent"))

    def test_invalid_type_and_srs(self):
        for p, err in [(polygon(root=6),"root_not_2d_polygon"),(polygon(srs=4326),"header_srs_mismatch")]:
            self.assertEqual(c._prefix("blob",len(p),p[:49])[0],err)

    def test_empty_truncated_budget(self):
        p = polygon()
        self.assertEqual(c._prefix("blob",len(p),p[:4])[0],"short_prefix")
        self.assertEqual(c._prefix("blob",len(p),p[:3]+bytes([19])+p[4:49])[0],"empty_flag")
        with self.assertRaisesRegex(c.Error,"budget_denied"):
            c._prefix("blob",c.MAX_BLOB+1,p[:49])

    def test_counts(self):
        with self.pins():
            r=c._records(self.rows(),time.monotonic()+10)
        self.assertEqual(r["candidate_rows_read"],2)
        self.assertEqual(r["geometry_header_issue_rows"],0)
        self.assertEqual(r["candidate_geometry_by_municipality"]["2580"]["envelopes"]["xy"],1)

    def test_outside_projection(self):
        rows=self.rows()
        rows[-1]=("2501",None,None,1,"blob",99,b"secret")
        with self.pins(), self.assertRaisesRegex(c.Error,"out_of_scope_geometry_projection_denied"):
            c._records(rows,time.monotonic()+10)

    def test_missing_projection(self):
        rows=self.rows()
        rows[0]=(*rows[0][:3],None,None,None,None)
        with self.pins(), self.assertRaisesRegex(c.Error,"candidate_geometry_projection_mismatch"):
            c._records(rows,time.monotonic()+10)

    def test_sql_readonly_exact_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp).resolve()/"data.gpkg"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE UtfordAvverkningYta(Kommunnr TEXT COLLATE RTRIM, Avvdatum DATETIME, KallaDatum TEXT, geom BLOB)")
                db.executemany("INSERT INTO UtfordAvverkningYta VALUES(?,?,?,?)",[
                    (*self.rows()[0][:3],polygon()),(*self.rows()[1][:3],polygon(False)),
                    (*self.rows()[2][:3],b"no geometry output"),("2501","2024-01-01T00:00:00","secret",b"outside")])
            db.close()
            before=path.read_bytes()
            with self.pins():
                r=c._scan(path)
            self.assertEqual(r["candidate_rows_read"],2)
            self.assertNotIn("secret",str(r))
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(list(path.parent.iterdir()),[path])

    def test_confirmation_first(self):
        with patch.object(c.source,"_review",side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error,"confirmation_required"):
                c.review(None)

    def test_member_pin(self):
        with patch.object(c,"_scan",side_effect=AssertionError):
            with self.assertRaisesRegex(c.Error,"member_pin_mismatch"):
                c._inspect(None,{},0,0,"bad")


if __name__ == "__main__":
    unittest.main()
