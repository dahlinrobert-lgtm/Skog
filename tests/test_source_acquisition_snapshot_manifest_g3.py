"""Pure G3 closure fixtures. Fictional comparison outcomes only."""
from dataclasses import asdict
import json
import unittest

from scripts import source_acquisition_snapshot_manifest_g3 as m
from test_source_acquisition_snapshot_manifest_g2 import setup, pack, digest, wire

SEM = "fixture-finite-comparison-table-v1"


def dep(eid, source, target, relation="=", constraint="1.0", kind="runtime"):
    return dict(edge_id=eid, from_entry_id=source, target_name=target,
                dependency_kind=kind, relation=relation, version_constraint=constraint,
                raw_spec=target if relation=="any" else target+relation+constraint)


def model(count=2, provider=False, cycle=False):
    p,i,s,w,pairs=setup(count)
    root=p["package_claims"][0]
    root["dependency_specs"]=[]
    if count>1:
        target=p["package_claims"][1]
        root["dependency_specs"].append(dep("fixture-edge",root["entry_id"],target["name"]))
        if provider:
            target["provides"]=["fixture-capability"]
            root["dependency_specs"].append(dep("fixture-provider-edge",root["entry_id"],
                "fixture-capability","any",None))
        if cycle:
            target["dependency_specs"]=[dep("fixture-return-edge",target["entry_id"],root["name"])]
    return p,i,s,w,pairs


def version(model, idx, epoch=0, upstream="1.0", pkgrel="1"):
    p,_,_,_,pairs=model
    fields=dict(epoch=epoch,upstream_version=upstream,pkgrel=pkgrel)
    p["package_claims"][idx].update(fields)
    pairs[idx][0]["package_identity"].update(fields)


def assemble(model, selections=None):
    """Independent expected fixtures; never call implementation helpers."""
    p,i,s,w,pairs=model
    prev=pack(p,i,s,w,pairs)
    packages=p["package_claims"]
    required=[d for q in packages for d in q["dependency_specs"] if d["dependency_kind"]=="runtime"]
    excluded=[d["edge_id"] for q in packages for d in q["dependency_specs"] if d["dependency_kind"]!="runtime"]
    edges, obs=[],[]
    # This fixture generator only supplies the small known positive cases;
    # invalid cases may carry placeholders and must be rejected by the verifier.
    for d in required:
        opts=[]
        for q in packages:
            if q["name"]!=d["target_name"] and d["target_name"] not in q["provides"]:
                continue
            kind="direct" if q["name"]==d["target_name"] else "provider"
            comp="not-required" if d["relation"]=="any" else 0
            if comp==0 and q["upstream_version"]=="2.0" and d["version_constraint"]=="1.0":
                comp=1
            if comp==0 and q["upstream_version"]=="1.0" and d["version_constraint"]=="2.0":
                comp=-1
            qualifies=(d["relation"]=="any" or
                       (d["relation"]=="=" and comp==0) or
                       (d["relation"]==">" and comp==1) or
                       (d["relation"]=="<" and comp==-1) or
                       (d["relation"]==">=" and comp in (0,1)) or
                       (d["relation"]=="<=" and comp in (-1,0)))
            opts.append(dict(entry_id=q["entry_id"],kind=kind,epoch=q["epoch"],
                        upstream_version=q["upstream_version"],pkgrel=q["pkgrel"],
                        comparison=comp,qualifies=qualifies))
        ok=[q for q in opts if q["qualifies"]]
        chosen=next(iter(ok),dict(entry_id="fixture-missing",kind="direct"))
        eid=chosen["entry_id"]
        edges.append(dict(edge_id=d["edge_id"],from_entry_id=d["from_entry_id"],
            target_entry_id=eid,resolution_kind=chosen["kind"],raw_spec=d["raw_spec"],
            selected_provider=eid if chosen["kind"]=="provider" else None,
            rejected_candidates=[q["entry_id"] for q in opts if not q["qualifies"]],
            version_semantics_reference=SEM,resolution_witness_id=d["edge_id"]))
        obs.append(dict(witness_id=d["edge_id"],raw_spec=d["raw_spec"],candidates=opts,
                        selected_entry_id=eid,semantics_reference=SEM))
    graph=dict(schema="fixture-g3-runtime-graph-v1",fixture_scope="synthetic_only.invalid",
               snapshot_id=p["snapshot"]["snapshot_id"],roots=p["roots"],
               resolved_edges=edges,excluded_edge_ids=excluded)
    gb=wire(graph)
    predecessors=prev[:4]+(prev[5],)+tuple(b for pair in prev[4] for b in pair)
    witness=dict(schema="fixture-g3-resolution-witness-v1",fixture_scope="synthetic_only.invalid",
        predecessor_sha256=[digest(b) for b in predecessors],graph_sha256=digest(gb),
        resolver_actor="fixture-graph-resolver",review_actor="fixture-independent-graph-reviewer",
        version_semantics_reference=SEM,root_roster=p["roots"],observations=obs)
    return (*prev,gb,wire(witness))


def mutate(args, change_graph=None, change_witness=None):
    a=list(args)
    graph,witness=json.loads(a[6]),json.loads(a[7])
    if change_graph:
        change_graph(graph)
        a[6]=wire(graph)
        witness["graph_sha256"]=digest(a[6])
    if change_witness:
        change_witness(witness)
    a[7]=wire(witness)
    return a


class G3Tests(unittest.TestCase):
    def check(self, args, reason=None, ok=False):
        result=m.inspect_graph(*args)
        self.assertEqual(result.classification,"SYNTHETIC_G3_PASS" if ok else "REJECTED")
        self.assertEqual(result.decision,"HOLD")
        if reason:
            self.assertEqual(result.reason,reason)
        for k,v in asdict(result).items():
            if k not in ("classification","decision","reason"):
                self.assertIs(v,False,k)

    def test_p01_direct_graph_and_root_only(self):
        for count in (1,2):
            self.check(assemble(model(count)),"FIXTURE_RUNTIME_CLOSURE_ONLY",True)

    def test_p02_unique_provider_and_direct_version_witness(self):
        self.check(assemble(model(provider=True)),ok=True)

    def test_p03_cycle_terminates(self):
        self.check(assemble(model(cycle=True)),ok=True)

    def test_version_table_inclusive_and_strict(self):
        for relation,constraint,upstream in ((">", "1.0","2.0"),("<","2.0","1.0"),
                                             (">=","1.0","1.0"),("<=","2.0","2.0")):
            fixture=model()
            version(fixture,1,upstream=upstream)
            fixture[0]["package_claims"][0]["dependency_specs"][0]=dep(
                "fixture-edge","fixture-entry","fixture-package-1",relation,constraint)
            self.check(assemble(fixture),ok=True)

    def test_n07_unknown_provider(self):
        f=model()
        f[0]["package_claims"][0]["dependency_specs"]=[dep("fixture-edge","fixture-entry",
            "fixture-cc-libs","any",None)]
        self.check(assemble(f),"HOLD_PROVIDER")

    def test_n08_two_providers_even_if_witness_picks_one(self):
        f=model(provider=True)
        f[0]["package_claims"][0]["provides"]=["fixture-capability"]
        self.check(assemble(f),"HOLD_PROVIDER")

    def test_direct_and_virtual_competitor(self):
        f=model()
        f[0]["package_claims"][0]["dependency_specs"]=[dep("fixture-edge","fixture-entry",
            "fixture-package-1","any",None)]
        f[0]["package_claims"][0]["provides"]=["fixture-package-1"]
        self.check(assemble(f),"HOLD_PROVIDER")

    def test_n09_missing_duplicate_or_wrong_edge(self):
        a=assemble(model())
        for fn in (lambda g:g["resolved_edges"].clear(),
                   lambda g:g["resolved_edges"].append(g["resolved_edges"][0]),
                   lambda g:g["resolved_edges"][0].update(target_entry_id="fixture-entry")):
            self.check(mutate(a,fn),"HOLD_GRAPH")

    def test_dangling_or_extra_roots(self):
        for roots in ([],["fixture-missing"],["fixture-entry","fixture-entry-1"]):
            f=model()
            f[0]["roots"]=roots
            self.check(assemble(f),"HOLD_GRAPH")

    def test_unreachable_extra_package_even_if_verified_g2(self):
        f=model(count=3)
        self.check(assemble(f),"HOLD_GRAPH")

    def test_n10_version_unsatisfied(self):
        f=model()
        version(f,1,upstream="2.0")
        self.check(assemble(f),"HOLD_VERSION")

    def test_n10_unknown_epoch_pkgrel_and_version_no_fallback(self):
        for fields in (dict(epoch=1),dict(pkgrel="2"),dict(upstream="10.0")):
            f=model()
            version(f,1,**fields)
            self.check(assemble(f),"HOLD_VERSION")

    def test_versioned_virtual_capability_no_package_version_substitution(self):
        f=model(provider=True)
        f[0]["package_claims"][0]["dependency_specs"][1]=dep("fixture-provider-edge",
            "fixture-entry","fixture-capability")
        self.check(assemble(f),"HOLD_VERSION")

    def test_n10_forged_compare_and_omitted_candidate(self):
        a=assemble(model())
        for fn in (lambda w:w["observations"][0]["candidates"][0].update(comparison=True),
                   lambda w:w["observations"][0]["candidates"].clear(),
                   lambda w:w["observations"][0]["candidates"][0].update(epoch=1),
                   lambda w:w.update(version_semantics_reference="fixture-other")):
            self.check(mutate(a,change_witness=fn),"HOLD_VERSION")

    def test_n12_conflicts_and_replaces(self):
        for key in ("conflicts","replaces"):
            f=model(provider=True)
            f[0]["package_claims"][0][key]=["fixture-capability"]
            self.check(assemble(f),"HOLD_PROVIDER")

    def test_n13_excluded_edge_categories_explicit(self):
        f=model()
        for kind in ("optional","build","source"):
            f[0]["package_claims"][0]["dependency_specs"].append(dep("fixture-"+kind,
                "fixture-entry","fixture-unknown","any",None,kind))
        a=assemble(f)
        self.check(a,ok=True)
        self.check(mutate(a,lambda g:g["excluded_edge_ids"].pop()),"HOLD_POLICY")
        self.check(mutate(a,lambda g:g["resolved_edges"][0].update(edge_id="fixture-build")),
                   "HOLD_POLICY")

    def test_g2_predecessor_cannot_be_substituted(self):
        a=list(assemble(model()))
        a[4]=((a[4][0][0]+b" ",a[4][0][1]),a[4][1])
        self.check(a,"HOLD_PACKAGE")

    def test_exact_graph_and_predecessor_bytes_binding(self):
        a=list(assemble(model()))
        a[6]+=b" "
        self.check(a,"HOLD_EVIDENCE")
        a=assemble(model())
        self.check(mutate(a,change_witness=lambda w:w["predecessor_sha256"].pop()),"HOLD_EVIDENCE")

    def test_same_actor_or_assertion_of_actual_authority(self):
        a=assemble(model())
        self.check(mutate(a,change_witness=lambda w:w.update(review_actor=w["resolver_actor"])),
                   "HOLD_INDEPENDENCE")
        self.check(mutate(a,change_witness=lambda w:w.update(actual_graph_resolved=True)),
                   "HOLD_EVIDENCE")

    def test_witness_missing_or_wrong_root(self):
        a=assemble(model())
        self.check(mutate(a,change_witness=lambda w:w["observations"].clear()),"HOLD_EVIDENCE")
        self.check(mutate(a,change_witness=lambda w:w.update(root_roster=[])),"HOLD_GRAPH")

    def test_raw_dependency_and_provider_field_bound(self):
        a=assemble(model(provider=True))
        self.check(mutate(a,lambda g:g["resolved_edges"][0].update(raw_spec="fixture-other")),
                   "HOLD_GRAPH")
        self.check(mutate(a,lambda g:g["resolved_edges"][1].update(selected_provider=None)),
                   "HOLD_GRAPH")

    def test_schema_and_aggregate_caps(self):
        a=list(assemble(model()))
        for v,reason in ((b'{"x":1,"x":2}',"HOLD_SCHEMA"),(b'NaN',"HOLD_SCHEMA"),
                         (b" "*65537,"HOLD_LIMIT"),(b"["*13+b"0"+b"]"*13,"HOLD_LIMIT"),
                         (wire({"x":"x"*513}),"HOLD_LIMIT"),(None,"HOLD_SCHEMA")):
            a[7]=v
            self.check(a,reason)

    def test_source_identity_claim_not_provenance(self):
        f=model()
        f[0]["package_claims"][0]["source_identity"]="fixture-other-source"
        self.check(assemble(f),ok=True)


if __name__=="__main__":
    unittest.main()
