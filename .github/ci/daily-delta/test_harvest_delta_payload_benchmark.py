import copy
import unittest
from harvest_delta_payload_benchmark import PLANNED,COMPLETED,digest,dump,validate,measure_group


def archive(kind,number=1,scope=0):
    k=str(number)
    row={"type":"Feature","id":number,"geometry":{"type":"Point","coordinates":[0,0]},"properties":{"OBJECTID":number,"Status":"a"}}
    r={"snapshot_format":kind,"base_snapshot":("completed_20261208T200000Z.geojson.gz" if kind==COMPLETED else "20261208T200000Z.json"),
       "feature_delta":{"added":[k],"updated":[],"removed":[],"geometry_unchanged":[],
                        "features":{k:row},"feature_hashes":{k:{"attributes_sha256":digest(row["properties"]),"geometry_sha256":digest(row["geometry"])}},
                        "feature_count_before":0,"feature_count_after":1}}
    if kind==PLANNED:
        r.update(area={"latitude":scope,"longitude":0,"radius_km":1},cutting_notifications={"url":"synthetic.invalid","status":"ok","count":1})
    else:
        r.update(source="synthetic.invalid",query_scope_sha256="a"*64,query_scope={"latitude":scope},feature_count=1)
    return r


def entry(i,r):
    raw=dump(r)
    return str(i),raw,len(raw)


class Tests(unittest.TestCase):
    def test_roundtrip_and_reuse(self):
        for kind in (PLANNED,COMPLETED):
            r=measure_group([entry(1,archive(kind,1)),entry(2,archive(kind,2))],kind)
            self.assertEqual(r["exact_expanded_archive_files"],2)
            self.assertEqual(r["unique_geometries"],1)
            self.assertEqual(r["payload_overlap"]["content_multiset_overlap"],1)
            self.assertFalse(r["full_snapshot_reconstruction_verified"])

    def test_scope_mismatch(self):
        with self.assertRaisesRegex(ValueError,"scope mismatch"):
            measure_group([entry(1,archive(PLANNED,1)),entry(2,archive(PLANNED,2,scope=1))],PLANNED)

    def test_hash_mismatch(self):
        r=archive(PLANNED)
        r["feature_delta"]["features"]["1"]["geometry"]["coordinates"]=[1,1]
        with self.assertRaisesRegex(ValueError,"declared hash"):
            validate(r,PLANNED)

    def test_invalid_operation_sets(self):
        for k,v in (("added",["1","1"]),("removed",["1"]),("updated",["1"])):
            r=archive(COMPLETED)
            r["feature_delta"][k]=v
            with self.assertRaises(ValueError):
                validate(r,COMPLETED)

    def test_geometry_inheritance_not_supported(self):
        r=archive(PLANNED);r["feature_delta"]["geometry_unchanged"]=["1"]
        with self.assertRaisesRegex(ValueError,"reference-only"):
            validate(r,PLANNED)

    def test_count_reconciliation(self):
        r=archive(COMPLETED);r["feature_count"]=2
        with self.assertRaisesRegex(ValueError,"header count"):
            validate(r,COMPLETED)


if __name__=="__main__":
    unittest.main()
