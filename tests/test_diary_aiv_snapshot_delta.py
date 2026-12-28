"""Independent fixture assertions for G2c.2."""
from dataclasses import asdict, replace
import base64
import gzip
import json
import unittest
from unittest.mock import patch

from scripts.diary_aiv_observation_model import assess
from scripts.diary_aiv_snapshot_delta import (
    Archive, Attempt, Expected, Identity, LayerPlan, LAYERS, Page, Plan,
    attempt_pin, classify, compare, graph_members, identity_pin, pack,
    plan_pin, restore, sha,
)


def ref(kind, layer=None):
    return {"kind": kind, "layer": layer or kind, "local_id": "synthetic-shared"}


def node(kind, layer=None, **kw):
    d = {"ref": ref(kind, layer), "evidence_sha256": "a"*64,
         "status": "unknown" if kind == "action" else None,
         "reported_completion_date": None, "crs": "unknown" if kind == "geometry" else None}
    d.update(kw)
    return d


def relation(child, parent):
    return {"child": child, "parent": parent,
            "assertion": "synthetic-explicit-parent", "evidence_sha256": "b"*64}


def fixture():
    # Fixed independent expected graph: six nodes, five relations.
    return {"schema": "synthetic-aiv-observation-v1", "source": "synthetic-aiv",
            "scope": "synthetic-scope", "observation": "synthetic-v1",
            "observed_at": "2026-01-02T00:00:00Z", "complete": True,
            "nodes": [node("project"), node("initiative"), node("action"),
                      node("geometry", "point"), node("geometry", "line", crs="EPSG:3006"),
                      node("geometry", "polygon", crs="EPSG:3006")],
            "relations": [relation(ref("initiative"), ref("project")),
                          relation(ref("action"), ref("initiative"))]
                         + [relation(ref("geometry", layer), ref("action"))
                            for layer in ("point", "line", "polygon")]}


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def specimen(i=1, status="unknown", incomplete=False, failed=False, empty=False):
    obj = fixture()
    obj["observation"] = f"synthetic-v{i}"
    obj["observed_at"] = f"2026-01-{i:02}T00:00:00Z"
    obj["nodes"][2]["status"] = status
    if empty:
        obj["nodes"], obj["relations"] = [], []
    data = raw(obj)
    graph = assess(data, sha(data)).graph
    members = graph_members(graph)
    # Independent expected counts from the six-node/five-relation fixture.
    counts = (1, 2, 2, 2, 2, 2) if not empty else (0,)*6
    assert tuple(map(len, members.values())) == counts
    plan = Plan(obj["scope"], obj["observation"], obj["observed_at"], sha(data),
                tuple(LayerPlan(layer, (n,)) for layer, n in zip(LAYERS, counts)))
    pages = tuple(Page(plan_pin(plan), layer, 1, True, True, members[layer]) for layer in LAYERS)
    if incomplete:
        pages = pages[:-1]
    if failed:
        pages = pages[:-1] + (replace(pages[-1], ok=False, terminal=False, members=()),)
    return Attempt(data, plan, pages)


def pins(*attempts):
    return tuple(Expected(plan_pin(a.plan), attempt_pin(a)) for a in attempts)


def receipt(a, b):
    old = assess(a.raw, a.plan.raw_sha256).graph
    new = assess(b.raw, b.plan.raw_sha256).graph
    k = next(n.key for n in old.nodes if n.key.kind == "action")
    j = next(n.key for n in new.nodes if n.key.kind == "action")
    return Identity(old.pin, new.pin, k, j, "f"*64, "synthetic-explicit-continuity")


class Delta(unittest.TestCase):
    def test_exact_restore_and_dedup(self):
        a, b = specimen(), specimen(2, "reported_complete")
        archive = pack((a, b), pins(a, b))
        replay = restore(archive, pins(a, b))
        self.assertEqual(replay.attempts, (a, b))
        self.assertEqual(replay.dispositions, ("COMPLETE_SYNTHETIC",)*2)
        self.assertEqual(replay.latest_complete, sha(b.raw))
        self.assertLess(sum(len(v) for _, v in archive.blocks), len(a.raw)+len(b.raw))
        self.assertFalse(any((replay.actual_coverage_verified, replay.stable_identity_verified,
                              replay.source_admission_allowed, replay.deletion_allowed,
                              replay.alerts_allowed, replay.publication_allowed)))

    def test_missing_and_failed_pages_never_advance(self):
        a, b, c = specimen(), specimen(2, incomplete=True), specimen(3, failed=True)
        archive = pack((a,b,c), pins(a,b,c))
        replay = restore(archive, pins(a,b,c))
        self.assertEqual(replay.attempts, (a,b,c))
        self.assertEqual(replay.dispositions, ("COMPLETE_SYNTHETIC", "QUARANTINE_COVERAGE", "QUARANTINE_COVERAGE"))
        self.assertEqual(replay.latest_complete, sha(a.raw))
        self.assertEqual(compare(archive, pins(a,b,c)).decision, "BASELINE_OR_UNAVAILABLE")

    def test_empty_complete_retains_predecessor_and_no_deletion(self):
        a,b = specimen(), specimen(2, empty=True)
        replay = restore(pack((a,b), pins(a,b)), pins(a,b))
        self.assertEqual(replay.attempts, (a,b))
        self.assertFalse(replay.deletion_allowed)
        self.assertEqual(compare(pack((a,b), pins(a,b)), pins(a,b)).decision, "ABSTAIN_IDENTITY")

    def test_multi_page_coverage(self):
        a = specimen()
        layers = tuple(replace(x, counts=(1,1)) if x.layer=="action" else x for x in a.plan.layers)
        p = replace(a.plan, layers=layers)
        pages = tuple(replace(x, plan_sha256=plan_pin(p)) for x in a.pages)
        x = pages[2]
        pages = pages[:2]+(replace(x, terminal=False, members=x.members[:1]),
                           replace(x, number=2, members=x.members[1:]))+pages[3:]
        b = Attempt(a.raw,p,pages)
        self.assertEqual(classify(b,pins(b)[0]), "COMPLETE_SYNTHETIC")
        c = replace(b,pages=pages[:3]+pages[4:])
        self.assertEqual(classify(c,pins(c)[0]), "QUARANTINE_COVERAGE")

    def test_layer_coverage_binding_failures(self):
        a = specimen()
        for pages in (a.pages+(a.pages[0],),
                      (replace(a.pages[0], members=("f"*64,)),)+a.pages[1:],
                      (replace(a.pages[0], terminal=False),)+a.pages[1:],
                      (replace(a.pages[0], ok=False),)+a.pages[1:],
                      (replace(a.pages[0], plan_sha256="0"*64),)+a.pages[1:],
                      (replace(a.pages[0], members=()),)+a.pages[1:]):
            b=replace(a,pages=pages)
            with self.assertRaises(ValueError):
                pack((b,),pins(b))

    def test_coverage_union_rejects_self_consistent_undercount(self):
        a = specimen()
        layers = tuple(replace(x, counts=(1,)) if x.layer=="action" else x for x in a.plan.layers)
        p = replace(a.plan, layers=layers)
        pages = tuple(replace(x, plan_sha256=plan_pin(p),
                              members=x.members[:1] if x.layer=="action" else x.members)
                      for x in a.pages)
        b = Attempt(a.raw,p,pages)
        with self.assertRaisesRegex(ValueError, "coverage_union"):
            pack((b,),pins(b))

    def test_independent_plan_and_attempt_pins(self):
        a=specimen()
        for p in (replace(pins(a)[0], plan_sha256="0"*64),
                  replace(pins(a)[0], attempt_sha256="0"*64)):
            with self.assertRaises(ValueError):
                pack((a,),(p,))
        b=replace(a,raw=a.raw+b" ")
        with self.assertRaises(ValueError):
            pack((b,),pins(b))

    def test_model_quarantined_exact_bytes(self):
        a=specimen()
        obj=json.loads(a.raw)
        obj["complete"]=False
        data=raw(obj)
        p=replace(a.plan,raw_sha256=sha(data))
        b=Attempt(data,p,())
        replay=restore(pack((b,),pins(b)),pins(b))
        self.assertEqual(replay.dispositions,("QUARANTINE_MODEL",))
        self.assertEqual(replay.attempts,(b,))
        self.assertIsNone(replay.latest_complete)

    def test_cross_scope_time_and_replay_rejected(self):
        a,b=specimen(),specimen(2)
        for group in ((a,a),(b,a)):
            with self.assertRaises(ValueError):
                pack(group,pins(*group))
        obj=json.loads(b.raw)
        obj["scope"]="synthetic-other"
        data=raw(obj)
        p=replace(b.plan,scope=obj["scope"],raw_sha256=sha(data))
        c=Attempt(data,p,())
        with self.assertRaises(ValueError):
            pack((a,c),pins(a,c))

    def test_corrupted_archive_or_altered_verdict_rejected(self):
        a=specimen()
        archive=pack((a,),pins(a))
        key,chunk=archive.blocks[0]
        bad=(
            replace(archive,blocks=((key,b"x"+chunk[1:]),)+archive.blocks[1:]),
            replace(archive,blocks=archive.blocks+((sha(b"orphan"),b"orphan"),)),
            replace(archive,blocks=archive.blocks+archive.blocks[:1]),
            replace(archive,entries=(replace(archive.entries[0],disposition="QUARANTINE_COVERAGE"),)),
            replace(archive,entries=(replace(archive.entries[0],refs=archive.entries[0].refs[::-1]),)),
        )
        for candidate in bad:
            with self.assertRaises(ValueError):
                restore(candidate,pins(a))

    def test_no_identity_inference_and_explicit_reviewed_comparison(self):
        a,b=specimen(),specimen(2,"reported_complete")
        archive=pack((a,b),pins(a,b))
        self.assertEqual(compare(archive,pins(a,b)).decision,"ABSTAIN_IDENTITY")
        i=receipt(a,b)
        r=compare(archive,pins(a,b),i,identity_pin(i))
        self.assertEqual((r.decision,r.fields),("SYNTHETIC_FIELD_COMPARISON_ONLY",("status",)))
        self.assertFalse(any((r.actual_identity_verified,r.actual_change_verified,r.alerts_allowed,r.publication_allowed)))
        self.assertEqual(compare(archive,pins(a,b),i,"0"*64).decision,"ABSTAIN_IDENTITY")
        j=replace(i,new_key=replace(i.new_key,kind="project",layer="project"))
        self.assertEqual(compare(archive,pins(a,b),j,identity_pin(j)).decision,"ABSTAIN_IDENTITY")

    def test_review_binds_latest_complete_pair_not_partial(self):
        a,b,c=specimen(),specimen(2,incomplete=True),specimen(3,"reported_planned")
        archive=pack((a,b,c),pins(a,b,c))
        bad=receipt(a,b)
        self.assertEqual(compare(archive,pins(a,b,c),bad,identity_pin(bad)).decision,"ABSTAIN_IDENTITY")
        good=receipt(a,c)
        self.assertEqual(compare(archive,pins(a,b,c),good,identity_pin(good)).fields,("status",))

    def test_sixteen_snapshot_storage_comparison(self):
        metrics = benchmark()
        self.assertEqual(metrics["attempts"], 16)
        self.assertLess(metrics["dedup_payload"], metrics["full_payload"])
        self.assertLess(metrics["delta_json"], metrics["full_json"])
        # Gzip can reverse the ranking; never assume a win.
        self.assertGreater(metrics["full_gzip"], 0)
        self.assertGreater(metrics["delta_gzip"], 0)

    def test_byte_exact_whitespace_and_no_io(self):
        a=specimen()
        data=a.raw+b"\n "
        p=replace(a.plan,raw_sha256=sha(data))
        b=Attempt(data,p,tuple(replace(x,plan_sha256=plan_pin(p)) for x in a.pages))
        # Membership hashes bind keys/values, not serialization whitespace;
        # exact raw plan and attempt pins still differ.
        with patch("builtins.open",side_effect=AssertionError("file")), \
             patch("socket.socket",side_effect=AssertionError("network")), \
             patch("socket.getaddrinfo",side_effect=AssertionError("dns")):
            replay=restore(pack((b,),pins(b)),pins(b))
        self.assertEqual(replay.attempts[0].raw,data)


def benchmark():
    attempts = tuple(specimen(i, "reported_complete" if i%4==0 else "unknown")
                     for i in range(1,17))
    expected = pins(*attempts)
    archive = pack(attempts,expected)
    assert restore(archive,expected).attempts == attempts

    def enc(x):
        return json.dumps(x,sort_keys=True,separators=(",",":"),
                          default=lambda b:base64.b64encode(b).decode()).encode()
    full = enc({"attempts":[dict(asdict(s),disposition=e.disposition)
                            for s,e in zip(attempts,archive.entries)],
                "pins":[asdict(x) for x in expected]})
    delta = enc({"archive":asdict(archive),"pins":[asdict(x) for x in expected]})
    fg, dg = gzip.compress(full,mtime=0), gzip.compress(delta,mtime=0)
    assert gzip.decompress(fg) == full and gzip.decompress(dg) == delta
    return dict(attempts=len(attempts), full_payload=sum(len(s.raw) for s in attempts),
                dedup_payload=sum(len(v) for _,v in archive.blocks), full_json=len(full),
                delta_json=len(delta), full_gzip=len(fg), delta_gzip=len(dg),
                unique_blocks=len(archive.blocks), refs=sum(len(e.refs) for e in archive.entries))


if __name__ == "__main__":
    unittest.main()
