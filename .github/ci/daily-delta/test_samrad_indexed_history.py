import copy
from pathlib import Path
import sqlite3
import tempfile
import unittest

from samrad_delta_benchmark import dump, sha
from samrad_uuid_qualification import digest, SOURCE
from samrad_indexed_history import create_index, Reader, measure, PERIOD

A="12345678-1234-1234-1234-123456789abc"
B="87654321-4321-4321-4321-cba987654321"
S={"fixture":"a"}
T={"fixture":"b"}


def row(n=1,u=A,value="a",coord=0):
    return {"type":"Feature","id":n,"geometry":{"type":"Point","coordinates":[coord,coord]},
            "properties":{"UUID":u,"ObjectId":n,"Status":value}}


def entry(day,rows,*,scope=S,strict=True,hour=0):
    layers={k:{"status":"success","features":rows if k=="areas" else []}
            for k in ("points","lines","areas")}
    counts={}
    for k,l in layers.items():
        n=len(l["features"])
        counts[k]={"pages":1,"records_fetched_in_envelope":n,"records_in_scope":n}
        if strict:
            counts[k].update(records_outside_scope=0,records_missing_geometry=0,records_geometry_error=0)
    x={"schema_version":1,"source_id":SOURCE,"checked_at":f"2026-12-{day:02}T{hour:02}:00:00.123Z",
       "scope_hash":digest(scope),"scope":scope,"status":"success","layers":layers,"counts":counts}
    raw=dump(x)
    return f"samrad_202612{day:02}T{hour:02}0000Z.json.gz",raw,len(raw),sha(raw)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"test.sqlite"

    def test_exact_random_restore_across_checkpoints(self):
        xs=[entry(i,[row(i)]) for i in range(1,19)]
        create_index(self.path,xs)
        with Reader(self.path) as r:
            for i in (17,0,14,15,2):
                raw,stats=r.snapshot(i)
                self.assertEqual(raw,xs[i][1])
                self.assertLessEqual(stats["frames"],PERIOD)
                self.assertEqual(stats["geometry_lookups"],1)
            hist=r.object_history(digest(S),"areas",A.upper())
            self.assertEqual([(x[0],x[1]) for x in hist],[(0,17)])

    def test_date_no_gap_fill_and_multiple_observations(self):
        xs=[entry(1,[row()]),entry(1,[row(2)],hour=5),entry(3,[row(2)])]
        create_index(self.path,xs)
        with Reader(self.path) as r:
            self.assertEqual([x[0] for x in r.observations_on_day("2026-12-01")],[0,1])
            self.assertEqual(r.observations_on_day("2026-12-02"),[])
            with self.assertRaises(ValueError):
                r.snapshot(99)

    def test_intervals_split_absence_semantics_and_eligibility(self):
        xs=[entry(1,[row()]),entry(2,[row(2)]),entry(3,[]),
            entry(4,[row(2)]),entry(5,[row(2,value="b")]),
            entry(6,[row(2,value="b")],strict=False),entry(7,[row(2,value="b")])]
        create_index(self.path,xs)
        with Reader(self.path) as r:
            self.assertEqual([(a,b,c) for a,b,c,_ in r.object_history(digest(S),"areas",A)],
                             [(0,1,1),(3,3,1),(4,4,1),(5,5,0),(6,6,1)])
            self.assertEqual(r.compare(0,1)["technical_only"],1)
            self.assertEqual(r.compare(0,4)["semantic_changed"],1)
            self.assertEqual(r.compare(1,2)["observed_only_first"],1)
            self.assertFalse(r.compare(4,5)["strict_endpoints"])
            self.assertFalse(r.compare(0,4)["publication_authorized"])

    def test_scope_transition_checkpoint_and_comparison_hold(self):
        xs=[entry(1,[row()]),entry(2,[row()],scope=T),entry(3,[row()])]
        create_index(self.path,xs)
        with Reader(self.path) as r:
            self.assertEqual(r.snapshot(1)[1]["frames"],1)
            self.assertEqual(r.snapshot(2)[1]["frames"],1)
            self.assertEqual([(x[0],x[1]) for x in r.object_history(digest(S),"areas",A)],[(0,0),(2,2)])
            with self.assertRaisesRegex(ValueError,"incomparable"):
                r.compare(0,1)

    def test_no_overwrite_and_read_only(self):
        create_index(self.path,[entry(1,[row()])])
        with self.assertRaises(FileExistsError):
            create_index(self.path,[entry(1,[])])
        with Reader(self.path) as r:
            with self.assertRaises(sqlite3.OperationalError):
                r.db.execute("DELETE FROM observation")

    def test_frame_tampering(self):
        create_index(self.path,[entry(1,[row()])])
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE observation SET frame=?",(b"bad",))
        with Reader(self.path) as r,self.assertRaisesRegex(ValueError,"compressed_digest_or_size"):
            r.snapshot(0)

    def test_geometry_tampering(self):
        create_index(self.path,[entry(1,[row()])])
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE geometry SET payload=?",(b"bad",))
        with Reader(self.path) as r,self.assertRaisesRegex(ValueError,"compressed_digest_or_size"):
            r.snapshot(0)

    def test_checkpoint_gap_or_metadata_tampering(self):
        create_index(self.path,[entry(1,[row()]),entry(2,[row(2)])])
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE observation SET checkpoint=1 WHERE seq=1")
        with Reader(self.path) as r,self.assertRaisesRegex(ValueError,"frame_chain"):
            r.snapshot(1)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE observation SET checkpoint=0, strict=0 WHERE seq=1")
        with Reader(self.path) as r,self.assertRaisesRegex(ValueError,"observation_metadata"):
            r.snapshot(1)

    def test_measure_independent_crosscheck(self):
        result=measure(self.path,[entry(1,[row(),row(2,B)]),entry(3,[row(3),row(2,B)])])
        self.assertEqual(result["exact_random_restores"],2)
        self.assertEqual(result["object_histories_verified"],2)
        self.assertEqual(result["verified_object_observations"],4)
        self.assertEqual(result["utc_day_index_verified"],2)

    def test_identity_conflict(self):
        with self.assertRaisesRegex(ValueError,"historical_oid_reassignment"):
            create_index(self.path,[entry(1,[row()]),entry(2,[row(1,B)])])


if __name__=="__main__":
    unittest.main()
