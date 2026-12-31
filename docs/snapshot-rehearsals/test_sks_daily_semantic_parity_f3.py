from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

import sks_daily_semantic_parity_f3 as p
from test_sks_daily_route_policy_f1 import CTX

IDS = ("11111111-1111-1111-1111-111111111111",
       "22222222-2222-2222-2222-222222222222",
       "33333333-3333-3333-3333-333333333333")
POINT = [500000, 7000000]
LINE = [POINT, [500001,7000001]]
RING = [POINT,[500001,7000000],[500001,7000001],POINT]


def pair(context=CTX):
    a,b=[],[]
    for i,layer in enumerate(context.layers):
        family=p.FAMILIES[layer]
        ident=IDS[i] if context.product=="samrad" else "fixture-001"
        coords=deepcopy(POINT if family=="Point" else LINE if family=="LineString" else [RING])
        a.append({"layer":layer,"stable_id":ident,"object_id":i+1,
                  "attrs":{"case":"fixture-case","status":"open","area_m2":None},
                  "geometry":{"type":family,"coordinates":coords,"crs":3006}})
        geom=({"x":POINT[0],"y":POINT[1]} if family=="Point" else
              {"paths":deepcopy([LINE])} if family=="LineString" else {"rings":deepcopy([RING])})
        geom["spatialReference"]={"wkid":3006}
        b.append({"layer":layer,"attributes":{"StableId":"{"+ident.upper()+"}" if context.product=="samrad" else ident,
                   "OBJECTID":100+i,"Case":"fixture-case","Status":"open","AreaM2":None},"geometry":geom})
    counts=(1,)*len(context.layers)
    return p.Delivery("ZIP",context,counts,True,tuple(a)),p.Delivery("REST",context,counts,True,tuple(b))


class Parity(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect","socket.create_connection","socket.getaddrinfo"):
            guard=patch(target,side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def verify(self,a,b,reason="exact_fixture_match"):
        r=p.compare(a,b)
        self.assertEqual(r.reason,reason)
        self.assertFalse(r.production_authorized)
        self.assertFalse(r.snapshot_written)
        self.assertFalse(r.real_parity_proven)
        self.assertEqual(r.status,"PASS_SYNTHETIC_PARITY_ONLY" if reason=="exact_fixture_match" else "HOLD")
        if r.status=="HOLD":
            self.assertIsNone(r.canonical_sha256)
            self.assertEqual(r.counts,())
        return r

    def test_exact_parity_uuid_normalized_and_oid_ignored(self):
        a,b=pair()
        r=self.verify(a,b)
        self.assertEqual(r.counts,(1,1,1))
        self.assertEqual(len(r.canonical_sha256),64)
        self.assertNotIn(IDS[0],repr(r))

    def test_row_order_and_alt_file(self):
        a,b=pair()
        r=self.verify(a,b)
        self.assertEqual(r,self.verify(a,replace(b,rows=b.rows[::-1])))
        self.assertEqual(r,self.verify(a,replace(a,route="FILE",rows=a.rows[::-1])))

    def test_harvest_profiles_independent(self):
        for product in ("planned_harvest","completed_harvest"):
            with self.subTest(product=product):
                a,b=pair(replace(CTX,product=product,layers=("fixture_features",)))
                self.verify(a,b)

    def test_same_count_different_identity(self):
        a,b=pair()
        b.rows[0]["attributes"]["StableId"]="44444444-4444-4444-4444-444444444444"
        self.verify(a,b,"identity_mismatch")

    def test_duplicate_normalized_id(self):
        a,b=pair()
        duplicate=deepcopy(b.rows[0]); duplicate["attributes"]["StableId"]=IDS[0]
        self.verify(a,replace(b,rows=b.rows+(duplicate,),expected_counts=(2,1,1)),"duplicate_identity")

    def test_missing_and_invalid_identity(self):
        for value in (None,"bad","00000000-0000-0000-0000-000000000000"):
            with self.subTest(value=value):
                a,b=pair()
                b.rows[0]["attributes"]["StableId"]=value
                self.verify(a,b,"identity")

    def test_attribute_changes_and_null_not_zero(self):
        for field,value in (("Status","closed"),("Case","other"),("AreaM2",0)):
            with self.subTest(field=field):
                a,b=pair()
                b.rows[0]["attributes"][field]=value
                self.verify(a,b,"attribute_mismatch")

    def test_geometry_point_line_polygon_mutation(self):
        a,b=pair(); b.rows[0]["geometry"]["x"]+=1
        self.verify(a,b,"geometry_mismatch")
        a,b=pair(); b.rows[1]["geometry"]["paths"][0].reverse()
        self.verify(a,b,"geometry_mismatch")
        a,b=pair(); b.rows[2]["geometry"]["rings"][0][1][0]+=2
        self.verify(a,b,"geometry_mismatch")

    def test_wrong_crs_and_unsupported_geometry(self):
        a,b=pair(); b.rows[0]["geometry"]["spatialReference"]["wkid"]=4326
        self.verify(a,b,"crs")
        a,b=pair(); b.rows[1]["geometry"]["paths"].append(deepcopy(LINE))
        self.verify(a,b,"geometry")
        a,b=pair(); b.rows[2]["geometry"]["rings"][0].pop()
        self.verify(a,b,"geometry")
        a,b=pair(); b.rows[0]["geometry"]["x"]=True
        self.verify(a,b,"geometry")

    def test_schema_drift_and_missing_fields(self):
        a,b=pair(); b.rows[0]["attributes"]["Extra"]="unknown"
        self.verify(a,b,"schema")
        a,b=pair(); del b.rows[0]["attributes"]["AreaM2"]
        self.verify(a,b,"schema")
        a,b=pair(); b.rows[0]["attributes"]["AreaM2"]=False
        self.verify(a,b,"attributes")

    def test_context_mismatch(self):
        for key,value in (("scope","local"),("version","next"),("delivery_day","2026-12-30"),
                          ("profile","other"),("product","planned_harvest")):
            with self.subTest(key=key):
                a,b=pair()
                self.verify(a,replace(b,context=replace(CTX,**{key:value})),"context")

    def test_incomplete_count_and_boolean_denied(self):
        a,b=pair()
        self.verify(a,replace(b,rows=b.rows[:-1]),"completeness")
        self.verify(a,replace(b,completeness_attested=False),"completeness")
        self.verify(a,replace(b,expected_counts=(True,1,1)),"completeness")
        self.verify(a,replace(b,expected_counts=(0,2,1)),"completeness")

    def test_empty_layer_only_with_matching_fixture_assertion(self):
        a,b=pair()
        self.verify(replace(a,rows=a.rows[1:],expected_counts=(0,1,1)),
                    replace(b,rows=b.rows[1:],expected_counts=(0,1,1)))

    def test_incorrect_route_and_layer(self):
        a,b=pair()
        self.verify(b,a,"context")
        b.rows[0]["layer"]="wrong"
        self.verify(a,b,"layer")

    def test_digest_binds_version_and_data(self):
        a,b=pair()
        old=self.verify(a,b).canonical_sha256
        c=replace(CTX,version="new")
        self.assertNotEqual(old,self.verify(replace(a,context=c),replace(b,context=c)).canonical_sha256)
        a.rows[0]["attrs"]["status"]="closed"; b.rows[0]["attributes"]["Status"]="closed"
        self.assertNotEqual(old,self.verify(a,b).canonical_sha256)


if __name__=="__main__":
    unittest.main()
