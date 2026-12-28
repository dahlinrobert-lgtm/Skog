import copy
import json
import unittest
from unittest.mock import patch

from scripts.diary_aiv_geometry_quality import evaluate, sha, MAX_BYTES, MAX_VERTICES


def ref(kind, layer=None):
    return {"kind":kind,"layer":layer or kind,"local_id":"synthetic-shared"}


def specimen(layer="point", crs="EPSG:3006"):
    node=lambda kind, layer=None, **kw: dict(
        {"ref":ref(kind,layer),"evidence_sha256":"a"*64,"status":None,
         "reported_completion_date":None,"crs":None}, **kw)
    obj={"schema":"synthetic-aiv-observation-v1","source":"synthetic-aiv",
         "scope":"synthetic-scope","observation":"synthetic-v1",
         "observed_at":"2026-01-02T00:00:00Z","complete":True,
         "nodes":[node("action",status="unknown"),node("geometry",layer,crs=crs)],
         "relations":[{"child":ref("geometry",layer),"parent":ref("action"),
                       "assertion":"synthetic-explicit-parent","evidence_sha256":"b"*64}]}
    geom={
        "point":{"type":"Point","coordinates":[100,200]},
        "line":{"type":"LineString","coordinates":[[0,0],[1000,0],[1000,1000]]},
        "polygon":{"type":"Polygon","coordinates":[[[0,0],[1000,0],[1000,1000],[0,1000],[0,0]]]},
    }
    packet={"schema":"synthetic-aiv-geometry-quality-v1","observation_sha256":sha(raw(obj)),
            "scope":obj["scope"],"observation":obj["observation"],"ref":ref("geometry",layer),
            "node_evidence_sha256":"a"*64,"semantics":"synthetic-site-asserted",
            "semantics_evidence_sha256":"c"*64,"crs":crs,"frame":"synthetic-local-origin",
            "coordinate_order":"xy","unit":"millimetre","grid_mm":100,
            "uncertainty_mm":5000,"geometry":geom[layer]}
    if crs=="unknown":
        packet.update(frame="synthetic-unknown",coordinate_order="unknown",unit="unknown",
                      grid_mm=None,uncertainty_mm=None,geometry=None)
    if crs=="EPSG:4326":
        packet.update(frame="synthetic-geographic",coordinate_order="lon_lat",unit="microdegree",
                      grid_mm=None,uncertainty_mm=None)
    return obj,packet


def raw(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


class GeometryQuality(unittest.TestCase):
    def assert_flags(self,r):
        self.assertFalse(any((r.actual_crs_verified,r.actual_geometry_verified,r.actual_accuracy_verified,
                              r.actual_site_verified,r.diary_link_verified,r.spatial_analysis_allowed,
                              r.publication_allowed)))

    def check(self,obj,p,decision="SYNTHETIC_QUALITY_ONLY",reason=None):
        data,packet=raw(obj),raw(p)
        r=evaluate(data,sha(data),packet,sha(packet))
        self.assertEqual(r.decision,decision)
        if reason is not None:
            self.assertEqual(r.reason,reason)
        self.assert_flags(r)
        if decision=="HOLD":
            self.assertFalse(r.shape_valid_in_fixture)
            self.assertEqual(r.vertex_count,0)
        return r

    def hold(self,obj,p,reason=None):
        return self.check(obj,p,"HOLD",reason)

    def test_point_line_polygon_fixture_shapes(self):
        for layer,n in (("point",1),("line",3),("polygon",5)):
            o,p=specimen(layer)
            r=self.check(o,p)
            self.assertTrue(r.shape_valid_in_fixture)
            self.assertEqual(r.vertex_count,n)

    def test_unknown_crs_no_coordinate_claim(self):
        o,p=specimen(crs="unknown")
        self.check(o,p,"ABSTAIN","unknown_crs")
        p["geometry"]={"type":"Point","coordinates":[0,0]}
        self.hold(o,p,"unknown_crs_claim")

    def test_geographic_label_range_only_and_no_transform(self):
        o,p=specimen(crs="EPSG:4326")
        p["geometry"]["coordinates"]=[180000000,90000000]
        r=self.check(o,p,"ABSTAIN","geographic_transform_unverified")
        self.assertFalse(r.shape_valid_in_fixture)
        p["geometry"]["coordinates"].reverse()
        self.hold(o,p,"coordinate")

    def test_axes_units_frame_crs_bound(self):
        for k,v in (("coordinate_order","yx"),("unit","metre"),("frame","EPSG:3006"),
                    ("crs","EPSG:4326")):
            o,p=specimen()
            p[k]=v
            self.hold(o,p)

    def test_wrong_dimension_type_and_coordinate_limits(self):
        for coords in ([1,2,3],[True,100],[100.0,100],[1000001,0],["100",0],[]):
            o,p=specimen()
            p["geometry"]["coordinates"]=coords
            self.hold(o,p,"coordinate")
        o,p=specimen()
        p["geometry"]["type"]="LineString"
        self.hold(o,p,"geometry_type")

    def test_invalid_line_topology(self):
        for positions in ([[0,0],[0,0]],[[0,0],[1000,0],[500,0]],
                          [[0,0],[1000,1000],[0,1000],[1000,0]],
                          [[0,0],[1000,0],[1000,1000],[500,0]]):
            o,p=specimen("line")
            p["geometry"]["coordinates"]=positions
            self.hold(o,p)

    def test_straight_line_continuation_valid(self):
        o,p=specimen("line")
        p["geometry"]["coordinates"]=[[0,0],[100,0],[200,0]]
        self.check(o,p)

    def test_polygon_not_closed_self_cross_touch_or_zero_area(self):
        for ring in ([[0,0],[100,0],[100,100],[0,100]],
                     [[0,0],[100,100],[0,100],[100,0],[0,0]],
                     [[0,0],[200,0],[200,200],[100,0],[0,200],[0,0]],
                     [[0,0],[100,0],[200,0],[0,0]],
                     [[0,0],[100,0],[100,100],[100,0],[0,0]]):
            o,p=specimen("polygon")
            p["geometry"]["coordinates"]=[ring]
            self.hold(o,p)

    def test_both_windings_and_concave_shell(self):
        o,p=specimen("polygon")
        ring=[[0,0],[400,0],[400,400],[200,200],[0,400],[0,0]]
        for coords in (ring,ring[::-1]):
            p["geometry"]["coordinates"]=[coords]
            self.check(o,p)

    def test_holes_multipart_no_repair(self):
        o,p=specimen("polygon")
        p["geometry"]["coordinates"].append([[100,100],[200,100],[200,200],[100,100]])
        self.hold(o,p,"unsupported_polygon")
        o,p=specimen("polygon")
        p["geometry"]["type"]="MultiPolygon"
        self.hold(o,p,"geometry_type")

    def test_grid_and_uncertainty_independent(self):
        for k,v in (("grid_mm",None),("uncertainty_mm",None),
                    ("uncertainty_mm",10001)):
            o,p=specimen()
            p[k]=v
            r=self.check(o,p,"ABSTAIN")
            self.assertTrue(r.shape_valid_in_fixture)
        o,p=specimen()
        p["geometry"]["coordinates"]=[2000,3000]
        p["grid_mm"]=2000
        self.hold(o,p,"grid_mismatch")
        p["geometry"]["coordinates"]=[2000,4000]
        self.check(o,p,"ABSTAIN","precision_or_uncertainty_limit")
        for k,v in (("grid_mm",0),("uncertainty_mm",-1),("uncertainty_mm",True)):
            o,p=specimen()
            p[k]=v
            self.hold(o,p)

    def test_reference_uncertain_and_unlinked_never_site(self):
        for semantic in ("synthetic-reference-only","synthetic-uncertain"):
            o,p=specimen()
            p["semantics"]=semantic
            self.check(o,p,"ABSTAIN","reference_or_uncertain")
        o,p=specimen()
        o["relations"]=[]
        p["observation_sha256"]=sha(raw(o))
        self.check(o,p,"ABSTAIN","unlinked_action")

    def test_binding_and_provenance(self):
        for key,value in (("observation_sha256","0"*64),("observation","synthetic-v2"),
                          ("scope","synthetic-other"),("node_evidence_sha256","0"*64),
                          ("semantics_evidence_sha256","unknown")):
            o,p=specimen()
            p[key]=value
            self.hold(o,p)
        o,p=specimen()
        p["ref"]["layer"]="polygon"
        self.hold(o,p,"node_or_crs_binding")
        o,p=specimen()
        p["ref"]["local_id"]="synthetic-other"
        self.hold(o,p,"node_or_crs_binding")

    def test_pin_and_caps_and_malformed(self):
        o,p=specimen()
        data=raw(o)
        for packet,pin in ((raw(p),"0"*64),(b"x"*(MAX_BYTES+1),sha(b"x"*(MAX_BYTES+1))),
                           (b'{"x":1,"x":2}',sha(b'{"x":1,"x":2}')),
                           (b'{"x":NaN}',sha(b'{"x":NaN}'))):
            r=evaluate(data,sha(data),packet,pin)
            self.assertEqual(r.decision,"HOLD")
            self.assert_flags(r)
        o,p=specimen("line")
        p["geometry"]["coordinates"]=[[i*100,0] for i in range(MAX_VERTICES+1)]
        self.hold(o,p,"vertex_cap_or_count")

    def test_no_actual_graph_with_partial_or_stale_raw(self):
        o,p=specimen()
        o["complete"]=False
        p["observation_sha256"]=sha(raw(o))
        self.hold(o,p,"observation")
        o,p=specimen()
        r=evaluate(raw(o),"0"*64,raw(p),sha(raw(p)))
        self.assertEqual(r.decision,"HOLD")

    def test_no_io_no_mutation(self):
        o,p=specimen()
        before=copy.deepcopy((o,p))
        with patch("builtins.open",side_effect=AssertionError("file")), \
             patch("socket.socket",side_effect=AssertionError("net")), \
             patch("socket.getaddrinfo",side_effect=AssertionError("dns")):
            self.check(o,p)
        self.assertEqual((o,p),before)


if __name__=="__main__":
    unittest.main()
