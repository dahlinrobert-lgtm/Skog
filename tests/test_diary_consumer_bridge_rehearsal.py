"""Generate and verify cross-language vectors from actual synthetic receipts."""
import unittest
from pathlib import Path
from scripts import diary_consumer_bridge_rehearsal as b
from scripts import diary_freshness_consumer_rehearsal as c
from scripts import diary_freshness_rehearsal as f
from scripts import diary_incremental_cursor_rehearsal as d
from scripts import diary_multiscope_freshness_rehearsal as m
from tests import test_diary_multiscope_freshness_rehearsal as fixture

N, V, W, R = fixture.N, fixture.V, fixture.W, fixture.R
ALIAS = {m.scope_pin(s): name for s, name in [(N,"synthetic-north"), (V,"synthetic-west"),
                                             (W,"synthetic-water"), (R,"synthetic-registration")]}
VECTOR_PATH = Path(__file__).parent / "fixtures" / "synthetic-diary-consumer-bridge-v1.json"


class BridgeTests(unittest.TestCase):
    setUp = fixture.MultiScopeTests.setUp
    attempt = fixture.MultiScopeTests.attempt
    inputs = fixture.MultiScopeTests.inputs
    packet = fixture.MultiScopeTests.packet

    def manifest(self, args):
        rows = d.parse(args[0])["scopes"]
        return d.raw({"schema":b.ALIAS_SCHEMA,"roster":args[1],
                      "aliases":[{"scope":m.scope_pin(s),"alias":ALIAS[m.scope_pin(s)]} for s in rows]})

    def prepared(self, pairs, now, packet=None):
        args=self.inputs(pairs)
        raw=c.build(*args,now,packet)
        alias=self.manifest(args)
        return args,raw,alias

    def adapt(self, args, raw, alias, scope, tick, packet=None):
        return b.adapt(raw,d.sha(raw),alias,d.sha(alias),m.scope_pin(scope),*args,tick,packet)

    def vector(self, name, args, raw, alias, scope, tick, packet=None):
        out=self.adapt(args,raw,alias,scope,tick,packet)
        return {"name":name,"view":raw.decode("ascii"),"view_pin":d.sha(raw),
                "aliases":alias.decode("ascii"),"alias_pin":d.sha(alias),
                "scope":m.scope_pin(scope),"context":out.decode("ascii")}

    def vectors(self):
        # Actual SQLite synthetic receipt generation via previous fixture.
        zero=self.attempt(W,1,rows=())
        recent=self.attempt(N,1)
        pairs=[(N,(recent,)),(V,None),(W,(zero,)),(R,())]
        args,raw,a=self.prepared(pairs,1)
        rows=[self.vector(name,args,raw,a,s,1) for name,s in
              [("recent",N),("missing",V),("complete-zero-unknown-count",W),("no-baseline",R)]]
        single=[(N,(recent,))]
        args=self.inputs(single)
        pkt=self.packet(args,single,1,1)
        raw=c.build(*args,1,pkt); alias=self.manifest(args)
        rows.append(self.vector("bound-map",args,raw,alias,N,1,pkt))
        raw=c.build(*args,4,pkt)
        rows.append(self.vector("stale-map",args,raw,alias,N,4,pkt))
        bad=self.attempt(N,2,"window",3,6,rows=(),missing=True)
        args,raw,a=self.prepared([(N,(recent,bad))],2)
        rows.append(self.vector("incomplete",args,raw,a,N,2))
        return {"schema":"synthetic-diary-bridge-vectors-v1","vectors":rows}

    def test_exact_frozen_vectors_from_replay(self):
        self.assertEqual(d.raw(self.vectors())+b"\n", VECTOR_PATH.read_bytes())

    def test_unknown_no_baseline_complete_zero_without_count(self):
        pairs=[(N,None),(V,()),(W,(self.attempt(W,0,rows=()),))]
        args,raw,a=self.prepared(pairs,0)
        views=[d.parse(self.adapt(args,raw,a,s,0)) for s in (N,V,W)]
        self.assertEqual([x["status"] for x in views],["MISSING_SCOPE","NO_BASELINE","RECENT_SCOPE_ONLY"])
        self.assertEqual([x["lastCompleteTick"] for x in views],[None,None,0])
        self.assertTrue(all(x["result"]=="NOT_PROJECTED" for x in views))
        self.assertTrue(all("coverage" not in x for x in views))

    def test_other_scope_evidence_changes_selected_context_even_if_same_diagnostic(self):
        n=self.attempt(N,0)
        args,raw,a=self.prepared([(N,(n,)),(V,None)],0)
        old=d.parse(self.adapt(args,raw,a,N,0))
        args,raw,a=self.prepared([(N,(n,)),(V,())],0)
        new=d.parse(self.adapt(args,raw,a,N,0))
        self.assertNotEqual(old.pop("context"),new.pop("context"))
        self.assertEqual(old,new)

    def test_rehashed_altered_full_projection_rejected(self):
        args,raw,a=self.prepared([(N,None),(V,())],0)
        edited=d.parse(raw);edited["coverage"]["recent"]=2
        with self.assertRaises(d.Hold): self.adapt(args,d.raw(edited),a,N,0)

    def test_stale_projection_rejected_even_same_status(self):
        n=self.attempt(N,0)
        args,raw,a=self.prepared([(N,(n,))],0)
        with self.assertRaises(d.Hold): self.adapt(args,raw,a,N,1)

    def test_alias_collision_omission_swap_wrong_roster_and_selection(self):
        args,raw,a=self.prepared([(N,None),(V,())],0)
        for edit in [lambda x:x["aliases"][1].update(alias=x["aliases"][0]["alias"]),
                     lambda x:x["aliases"].pop(),lambda x:x["aliases"].reverse(),
                     lambda x:x.update(roster="a"*64)]:
            v=d.parse(a);edit(v)
            with self.assertRaises(d.Hold): self.adapt(args,raw,d.raw(v),N,0)
        with self.assertRaises(d.Hold): self.adapt(args,raw,a,W,0)

    def test_alias_pin_mismatch(self):
        args,raw,a=self.prepared([(N,())],0)
        with self.assertRaises(d.Hold): b.adapt(raw,d.sha(raw),a,"e"*64,m.scope_pin(N),*args,0)

    def test_same_county_mode_and_query_have_full_identity(self):
        args,raw,a=self.prepared([(N,()),(W,()),(R,())],0)
        rows=[d.parse(self.adapt(args,raw,a,s,0)) for s in (N,W,R)]
        self.assertEqual(len({x["scope"] for x in rows}),3)
        self.assertEqual(len({x["context"] for x in rows}),3)

    def test_derived_map_build_does_not_replace_observation(self):
        n=self.attempt(N,1);pairs=[(N,(n,))];args=self.inputs(pairs)
        pkt=self.packet(args,pairs,2,2)
        raw=c.build(*args,2,pkt);a=self.manifest(args)
        x=d.parse(self.adapt(args,raw,a,N,2,pkt))
        self.assertEqual((x["lastCompleteTick"],x["attemptTick"],x["mapBuildTick"]),(1,1,2))
        self.assertEqual(x["mapStatus"],"SYNTHETIC_BOUND_ONLY")


if __name__=="__main__":
    unittest.main()
