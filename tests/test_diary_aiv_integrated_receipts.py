import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from scripts import diary_geocoding_g2b_rehearsal as c
from scripts.diary_aiv_observation_model import assess
from scripts.diary_aiv_snapshot_delta import (
    Attempt, Expected, LayerPlan, LAYERS, Page, Plan,
    attempt_pin, graph_members, pack, plan_pin, restore, sha,
)
from scripts.diary_aiv_integrated_receipts import Bridge, GeometryBinding, Packet, bridge_pin, integrate


def raw(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def ref(kind,layer=None,local_id="synthetic-id"):
    return {"kind":kind,"layer":layer or kind,"local_id":local_id}


def node(kind,layer=None,**kw):
    return dict({"ref":ref(kind,layer),"evidence_sha256":"a"*64,"status":None,
                 "reported_completion_date":None,"crs":None},**kw)


def observation(version=1,partial=False,second=True):
    obj={"schema":"synthetic-aiv-observation-v1","source":"synthetic-aiv",
         "scope":"synthetic-scope","observation":f"synthetic-v{version}",
         "observed_at":f"2026-01-{version:02}T00:00:00Z","complete":True,
         "nodes":[node("action",status="unknown"),node("geometry","point",crs="EPSG:3006")],
         "relations":[{"child":ref("geometry","point"),"parent":ref("action"),
                       "assertion":"synthetic-explicit-parent","evidence_sha256":"b"*64}]}
    if second:
        obj["nodes"].append(node("geometry","line",crs="EPSG:3006"))
        obj["relations"].append({"child":ref("geometry","line"),"parent":ref("action"),
                                 "assertion":"synthetic-explicit-parent","evidence_sha256":"b"*64})
    data=raw(obj)
    graph=assess(data,sha(data)).graph
    members=graph_members(graph)
    assert tuple(map(len,members.values())) == (0,0,1,2,2 if second else 0,0)
    plan=Plan(graph.scope,graph.observation,graph.observed_at,graph.pin,
              tuple(LayerPlan(layer,(len(members[layer]),)) for layer in LAYERS))
    pages=tuple(Page(plan_pin(plan),layer,1,True,True,members[layer]) for layer in LAYERS)
    return Attempt(data,plan,pages[:-1] if partial else pages)


def each_pin(*aa):
    return tuple(Expected(plan_pin(a.plan),attempt_pin(a)) for a in aa)


def batch(version="synthetic-other-v1",second=True,reference=False,linked=True):
    k=c.Key("synthetic-diary","synthetic-case-v1","case","case-1")
    a=c.Key("synthetic-aiv-other-view",version,"action","unrelated-action-name")
    number=c.CaseNumber("synthetic-authority",2026,"001")
    g=[c.Geometry(c.Key(a.source,a.version,layer,"different-id"),a,"action_"+layer,"EPSG:3006")
       for layer in (("point","line") if second else ("point",))]
    if reference:
        g.append(c.Geometry(c.Key(a.source,a.version,"reference","reference-id"),a,
                            "named_area_reference","unknown"))
    r=c.Receipt("assertion-1",k,a,number,"explicit_case_relation")
    review=c.Review("review-1",c.digest(r),"agree")
    b=c.Batch("synthetic-scope",1,"",True,(c.Case(k,number,"hint"),),
              (c.Action(a,"hint","unknown"),),tuple(g),(r,) if linked else (), (review,) if linked else ())
    return b


def packet(graph,n,semantics="synthetic-site-asserted"):
    shape={"point":{"type":"Point","coordinates":[100,200]},
           "line":{"type":"LineString","coordinates":[[0,0],[1000,0]]}}
    p={"schema":"synthetic-aiv-geometry-quality-v1","observation_sha256":graph.pin,
       "scope":graph.scope,"observation":graph.observation,
       "ref":ref("geometry",n.key.layer,n.key.local_id),"node_evidence_sha256":n.evidence_sha256,
       "semantics":semantics,"semantics_evidence_sha256":"c"*64,"crs":n.crs,
       "frame":"synthetic-local-origin","coordinate_order":"xy","unit":"millimetre",
       "grid_mm":100,"uncertainty_mm":5000,"geometry":shape[n.key.layer]}
    return Packet(n.key,raw(p))


def mapped(a,b,semantics="synthetic-site-asserted"):
    graph=assess(a.raw,a.plan.raw_sha256).graph
    aiv_action=next(n.key for n in graph.nodes if n.key.kind=="action")
    pp=tuple(packet(graph,n,semantics) for n in graph.nodes if n.key.kind=="geometry")
    bindings=tuple(GeometryBinding(g.key,p.geometry,sha(p.raw)) for g in b.geometries
                   for p in pp if p.geometry.layer==g.key.layer)
    m=Bridge(attempt_pin(a),graph.pin,c.digest(b),b.actions[0].key,aiv_action,bindings,
             "d"*64,"synthetic-explicit-action-geometry-map")
    return m,pp


class Integration(unittest.TestCase):
    def flags(self,r):
        self.assertFalse(any((r.actual_coverage_verified,r.actual_identity_verified,
                              r.actual_case_link_verified,r.actual_geometry_verified,r.actual_site_verified,
                              r.actual_work_verified,r.spatial_analysis_allowed,r.deletion_allowed,
                              r.alerts_allowed,r.publication_allowed)))

    def check(self,a,b,m=(),p=(),decision="SYNTHETIC_RECEIPTS_ONLY",reason=None):
        expected=each_pin(a)
        r=integrate(pack((a,),expected),expected,(b,),(c.digest(b),),m,
                    tuple(bridge_pin(x) for x in m),p)
        self.assertEqual(r.decision,decision)
        if reason is not None:
            self.assertEqual(r.pairs[0].reason,reason)
        self.flags(r)
        if decision=="HOLD":
            self.assertEqual(r.pairs,())
        return r

    def test_exact_complete_multisite_candidate_and_no_coordinates(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        r=self.check(a,b,(m,),p)
        self.assertEqual(len(r.pairs),1)
        self.assertEqual((r.pairs[0].disposition,r.pairs[0].geometry_count),
                         ("SYNTHETIC_CANDIDATE_ONLY",2))
        self.assertNotIn("coordinates",repr(r))

    def test_case_link_does_not_infer_aiv_id(self):
        a,b=observation(),batch()
        r=self.check(a,b,reason="no_explicit_mapping")
        self.assertIsNone(r.pairs[0].aiv_action)
        self.assertEqual(r.pairs[0].geometry_count,0)

    def test_no_case_relation_even_with_same_hint(self):
        a,b=observation(),batch(linked=False)
        r=self.check(a,b,decision="UNLOCATED")
        self.assertEqual(r.unlinked_cases,(b.cases[0].key,))
        m,p=mapped(a,b)
        self.check(a,b,(m,),p,decision="HOLD")

    def test_incomplete_latest_attempt_does_not_use_previous_complete(self):
        a,z=observation(),observation(2,partial=True)
        b=batch()
        m,p=mapped(a,b)
        expected=each_pin(a,z)
        ar=pack((a,z),expected)
        r=integrate(ar,expected,(b,),(c.digest(b),),(m,),(bridge_pin(m),),p)
        self.assertEqual((r.decision,r.reason,r.pairs),("ABSTAIN","latest_aiv_incomplete",()))
        self.assertEqual(restore(ar,expected).latest_complete,a.plan.raw_sha256)
        self.flags(r)

    def test_stale_bridge_against_new_complete_observation(self):
        a,z=observation(),observation(2)
        b=batch()
        m,p=mapped(a,b)
        expected=each_pin(a,z)
        r=integrate(pack((a,z),expected),expected,(b,),(c.digest(b),),(m,),(bridge_pin(m),),p)
        self.assertEqual(r.decision,"HOLD")
        self.flags(r)

    def test_missing_one_packet_abstains_whole_multisite(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        r=self.check(a,b,(m,),p[:-1],reason="missing_quality_packet")
        self.assertEqual(r.pairs[0].disposition,"UNLOCATED")
        self.assertEqual(r.pairs[0].geometry_count,0)

    def test_unmapped_geometry_and_mixed_reference_context(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        m=replace(m,geometries=m.geometries[:1])
        pp=tuple(x for x in p if x.geometry==m.geometries[0].aiv_geometry)
        self.check(a,b,(m,),pp,reason="incomplete_or_reference_context")
        a,b=observation(),batch(reference=True)
        m,p=mapped(a,b)
        self.check(a,b,(m,),p,reason="incomplete_or_reference_context")

    def test_quality_abstention_preserves_relation_not_site(self):
        a,b=observation(),batch()
        m,p=mapped(a,b,"synthetic-reference-only")
        self.check(a,b,(m,),p,reason="geometry_abstention")

    def test_wrong_packet_even_if_reviewed_sha_recomputed(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        x,y=p
        corrupt=Packet(x.geometry,y.raw)
        bindings=tuple(replace(g,packet_sha256=sha(y.raw)) if g.aiv_geometry==x.geometry else g
                       for g in m.geometries)
        self.check(a,b,(replace(m,geometries=bindings),),(corrupt,y),decision="HOLD")

    def test_duplicate_bridge_packet_or_geometry_mapping(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        self.check(a,b,(m,m),p,decision="HOLD")
        self.check(a,b,(m,),p+p[:1],decision="HOLD")
        self.check(a,b,(replace(m,geometries=m.geometries+m.geometries[:1]),),p,decision="HOLD")

    def test_mapping_requires_exact_attempt_case_scope_and_review_pin(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        for field in ("attempt_sha256","observation_sha256","case_batch_sha256","evidence_sha256"):
            self.check(a,b,(replace(m,**{field:"bad"}),),p,decision="HOLD")
        expected=each_pin(a)
        r=integrate(pack((a,),expected),expected,(b,),(c.digest(b),),(m,),("0"*64,),p)
        self.assertEqual(r.decision,"HOLD")
        self.flags(r)
        b=replace(b,scope="synthetic-other")
        self.check(a,b,decision="HOLD")

    def test_case_history_pin_and_stale_review_gate(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        expected=each_pin(a)
        ar=pack((a,),expected)
        z=replace(b,sequence=2,previous_pin=c.digest(b))
        fresh,pp=mapped(a,z)
        r=integrate(ar,expected,(b,z),(c.digest(b),c.digest(z)),(fresh,),(bridge_pin(fresh),),pp)
        self.assertEqual(r.pairs[0].disposition,"SYNTHETIC_CANDIDATE_ONLY")
        r=integrate(ar,expected,(b,z),(c.digest(b),c.digest(z)),(m,),(bridge_pin(m),),p)
        self.assertEqual(r.decision,"HOLD")
        r=integrate(ar,expected,(z,),(c.digest(z),),(fresh,),(bridge_pin(fresh),),pp)
        self.assertEqual(r.decision,"HOLD")
        self.flags(r)

    def test_corrupt_case_receipt_or_unreviewed(self):
        a,b=observation(),batch()
        self.check(a,replace(b,reviews=()),decision="HOLD")
        self.check(a,replace(b,complete=False),decision="HOLD")

    def test_wrong_crs_or_layer_in_map(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        a,b=observation(),replace(b,geometries=tuple(replace(g,crs="EPSG:4326") for g in b.geometries))
        m,p=mapped(a,b)
        self.check(a,b,(m,),p,decision="HOLD")

    def test_graph_coverage_or_case_pin_failure(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        expected=each_pin(a)
        ar=pack((a,),expected)
        for xp,cp in (((replace(expected[0],attempt_sha256="0"*64),),(c.digest(b),)),
                      (expected,("0"*64,))):
            r=integrate(ar,xp,(b,),cp,(m,),(bridge_pin(m),),p)
            self.assertEqual(r.decision,"HOLD")
            self.flags(r)

    def test_multiple_cases_share_one_action_but_unlinked_case_remains(self):
        a,b=observation(),batch()
        second=c.Case(replace(b.cases[0].key,object_id="case-2"),
                      replace(b.cases[0].number,authority="synthetic-other-authority"),"hint")
        third=c.Case(replace(b.cases[0].key,object_id="case-3"),
                     replace(b.cases[0].number,number="003"),"hint")
        receipt=c.Receipt("assertion-2",second.key,b.actions[0].key,second.number,"explicit_case_relation")
        review=c.Review("review-2",c.digest(receipt),"agree")
        b=replace(b,cases=b.cases+(second,third),receipts=b.receipts+(receipt,),reviews=b.reviews+(review,))
        m,p=mapped(a,b)
        r=self.check(a,b,(m,),p)
        self.assertEqual({x.case for x in r.pairs},{b.cases[0].key,second.key})
        self.assertEqual({x.geometry_count for x in r.pairs},{2})
        self.assertEqual(r.unlinked_cases,(third.key,))

    def test_guarded_no_io_and_input_unchanged(self):
        a,b=observation(),batch()
        m,p=mapped(a,b)
        expected=each_pin(a)
        ar=pack((a,),expected)
        with patch("builtins.open",side_effect=AssertionError("file")), \
             patch("socket.socket",side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo",side_effect=AssertionError("dns")):
            r=integrate(ar,expected,(b,),(c.digest(b),),(m,),(bridge_pin(m),),p)
        self.assertEqual(r.pairs[0].disposition,"SYNTHETIC_CANDIDATE_ONLY")
        self.assertEqual(restore(ar,expected).attempts,(a,))
        self.flags(r)


if __name__=="__main__":
    unittest.main()
