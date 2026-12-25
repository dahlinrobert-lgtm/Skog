import copy
import unittest

from samrad_uuid_qualification import normalize_uuid, qualify, canonical, digest, SOURCE

A="12345678-1234-1234-1234-123456789abc"
B="87654321-4321-4321-4321-cba987654321"
S=digest({"fixture":"a"})
T=digest({"fixture":"b"})


def row(n=1,u=A,value="a",geometry=None):
    return {"type":"Feature","id":n,
            "geometry":geometry or {"type":"Point","coordinates":[0,0]},
            "properties":{"UUID":u,"ObjectId":n,"Status":value}}


def snap(day, rows, scope=S, full=True, layer="areas"):
    layers={k:{"status":"success","features":rows if k==layer else []}
            for k in ("points","lines","areas")}
    counts={}
    for k,l in layers.items():
        n=len(l["features"])
        counts[k]={"pages":1,"records_fetched_in_envelope":n,"records_in_scope":n}
        if full:
            counts[k].update(records_outside_scope=0,records_missing_geometry=0,records_geometry_error=0)
    return {"schema_version":1,"source_id":SOURCE,"checked_at":f"2026-12-{day:02}T00:00:00.123Z",
            "scope_hash":scope,"scope":{"fixture":"a" if scope==S else "b"},"status":"success","layers":layers,"counts":counts}


def entry(day,x):
    return f"samrad_202612{day:02}T000000Z.json.gz",canonical(x),0,"synthetic"


def run(*xs):
    return qualify([entry(i+1,x) for i,x in enumerate(xs)])


class IdentityTests(unittest.TestCase):
    def test_normalization_and_nil(self):
        for value in (A,A.upper(),"{"+A.upper()+"}"):
            self.assertEqual(normalize_uuid(value),A)
        for value in (None,"",A.replace("-","")," "+A,"urn:uuid:"+A,
                      "00000000-0000-0000-0000-000000000000"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_uuid(value)

    def test_technical_only_and_content_changes(self):
        rows=[row(),row(2,"{"+A.upper()+"}"),row(3,A,"b"),
              row(3,A,"b",{"type":"Point","coordinates":[1,1]})]
        r=run(*(snap(i+1,[v]) for i,v in enumerate(rows)))
        c=r["historical_diagnostic"]
        self.assertEqual((c["technical_only"],c["oid_changed"],c["content_changed"],
                          c["attributes_changed"],c["geometry_changed"]),(1,2,2,1,1))
        self.assertFalse(r["publication_authorized"])

    def test_format_only(self):
        c=run(snap(1,[row()]),snap(2,[row(1,"{"+A.upper()+"}")]))["historical_diagnostic"]
        self.assertEqual((c["technical_only"],c["oid_changed"],c["content_changed"]),(1,0,0))

    def test_absence_return_no_deletion(self):
        c=run(snap(1,[row()]),snap(2,[]),snap(3,[row(2)]))["strict_counter_diagnostic"]
        self.assertEqual((c["observed_absence"],c["observed_again"],c["first_seen_in_segment"]),(1,1,0))
        self.assertNotIn("deleted",c)

    def test_scope_and_counter_discontinuity(self):
        r=run(snap(1,[row()]),snap(2,[],full=False),snap(3,[row(2)]),snap(4,[],scope=T))
        c=r["strict_counter_diagnostic"]
        self.assertEqual((c["segments"],c["excluded"],c["transitions"],c["observed_absence"]),(3,1,0,0))

    def test_cross_layer_separate(self):
        r=run(snap(1,[row()],layer="lines"),snap(2,[row()],layer="areas"))
        self.assertEqual((r["unique_scope_layer_uuid"],r["cross_layer_uuid"]),(2,1))
        self.assertEqual(r["historical_diagnostic"]["matched"],0)

    def test_same_oid_reassigned_fails(self):
        with self.assertRaisesRegex(ValueError,"historical_oid_reassignment"):
            run(snap(1,[row()]),snap(2,[]),snap(3,[row(1,B)]))

    def test_duplicate_normalized_uuid_fails(self):
        with self.assertRaisesRegex(ValueError,"duplicate_normalized_uuid"):
            run(snap(1,[row(),row(2,"{"+A.upper()+"}")]))

    def test_oid_conflict_and_missing_uuid(self):
        for bad in (row(1,None),row()):
            if bad["properties"]["UUID"] is not None:
                bad["properties"]["ObjectId"]=2
            with self.assertRaises(ValueError):
                run(snap(1,[bad]))

    def test_time_and_source_failure(self):
        for k,v in (("checked_at","2026-12-02T00:00:00Z"),("source_id","other"),
                    ("status","partial"),("scope_hash","")):
            x=snap(1,[row()]);x[k]=v
            with self.assertRaises(ValueError):
                run(x)
        same=entry(1,snap(1,[row()]))
        with self.assertRaisesRegex(ValueError,"non_monotonic_time"):
            qualify([same,same])

    def test_bad_counter_and_row_mismatch(self):
        x=snap(2,[row()])
        x["counts"]["areas"]["records_geometry_error"]=1
        with self.assertRaisesRegex(ValueError,"invalid_complete_counters"):
            run(snap(1,[row()]),x)
        x["counts"]["areas"]["records_in_scope"]=0
        with self.assertRaisesRegex(ValueError,"scope_row_count_mismatch"):
            run(snap(1,[row()]),x)

    def test_partial_counter_shape_and_boolean_rejected(self):
        for v in (None, True):
            x=snap(1,[row()])
            if v is None:
                del x["counts"]["areas"]["records_geometry_error"]
            else:
                x["counts"]["areas"]["pages"]=v
            with self.assertRaisesRegex(ValueError,"invalid_complete_counters"):
                run(x)

    def test_scope_hash_mismatch_and_mixed_generation(self):
        x=snap(1,[row()])
        x["scope"]={"fixture":"tampered"}
        with self.assertRaisesRegex(ValueError,"invalid_scope"):
            run(x)
        x=snap(1,[row()])
        for k in ("records_outside_scope","records_missing_geometry","records_geometry_error"):
            del x["counts"]["points"][k]
        with self.assertRaisesRegex(ValueError,"mixed_counter_generations"):
            run(x)


if __name__=="__main__":
    unittest.main()
