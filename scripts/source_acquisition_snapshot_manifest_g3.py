"""G3 synthetic runtime closure; no real package manager or version resolver.

Finite fictional comparison observations only. Do not extrapolate to actual
package versions or source/build closure. All inputs are caller-supplied bytes.
"""
import json

from scripts import source_acquisition_snapshot_manifest_g0 as g0
from scripts import source_acquisition_snapshot_manifest_g1 as g1
from scripts import source_acquisition_snapshot_manifest_g2 as g2

ROOTS = ("fixture-entry",)
SEMANTICS = "fixture-finite-comparison-table-v1"
RESOLVER_ACTOR = "fixture-graph-resolver"
REVIEW_ACTOR = "fixture-independent-graph-reviewer"
# A finite set of predeclared fictional comparison outcomes, not a comparator.
COMPARISONS = {
    (0, "1.0", "1", "1.0"): 0,
    (0, "1.0", "1", "2.0"): -1,
    (0, "2.0", "1", "1.0"): 1,
    (0, "2.0", "1", "2.0"): 0,
}
RELATIONS = {"=": (0,), "<": (-1,), ">": (1,), "<=": (-1, 0), ">=": (0, 1)}


def _exact(a, b):
    # JSON serialization distinguishes booleans from integers in nested rows.
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def _candidate(q, dep):
    direct = q["name"] == dep["target_name"]
    kind = "direct" if direct else "provider"
    if dep["relation"] == "any":
        outcome, qualifies = "not-required", True
    else:
        # G0 provides only names, never a capability version. Do not borrow the
        # package version for a versioned virtual capability.
        g0._need(direct, "HOLD_VERSION")
        key = (q["epoch"], q["upstream_version"], q["pkgrel"], dep["version_constraint"])
        g0._need(key in COMPARISONS, "HOLD_VERSION")
        outcome = COMPARISONS[key]
        qualifies = outcome in RELATIONS[dep["relation"]]
    return dict(entry_id=q["entry_id"], kind=kind, epoch=q["epoch"],
                upstream_version=q["upstream_version"], pkgrel=q["pkgrel"],
                comparison=outcome, qualifies=qualifies)


def _check(claims, graph, witness, predecessors, graph_bytes):
    need = g0._need
    g1._keys(graph, ("schema", "fixture_scope", "snapshot_id", "roots",
                    "resolved_edges", "excluded_edge_ids"), "HOLD_GRAPH")
    need(graph["schema"] == "fixture-g3-runtime-graph-v1" and graph["fixture_scope"] == g0.SCOPE
         and graph["snapshot_id"] == claims["snapshot"]["snapshot_id"], "HOLD_GRAPH")
    roots = list(ROOTS)
    need(claims["roots"] == graph["roots"] == roots, "HOLD_GRAPH")
    packages = claims["package_claims"]
    by_id = {p["entry_id"]: p for p in packages}
    need(all(r in by_id for r in roots), "HOLD_GRAPH")
    # Selected packages may not contain duplicate concrete names. Reject
    # replacement claims conservatively; this profile has no replacement solver.
    need(len({p["name"] for p in packages}) == len(packages), "HOLD_PROVIDER")
    for p in packages:
        need(not p["replaces"], "HOLD_PROVIDER")
        for q in packages:
            if p is not q:
                need(not set(p["conflicts"]).intersection([q["name"], *q["provides"]]),
                     "HOLD_PROVIDER")
    all_deps = [d for p in packages for d in p["dependency_specs"]]
    required = [d for d in all_deps if d["dependency_kind"] == "runtime"]
    excluded = [d["edge_id"] for d in all_deps if d["dependency_kind"] != "runtime"]
    need(graph["excluded_edge_ids"] == excluded, "HOLD_POLICY")
    edges = graph["resolved_edges"]
    need(type(edges) is list and len(edges) <= g0.MAX_EDGES, "HOLD_GRAPH")
    for edge in edges:
        g0._keys(edge, "resolved_edge")
        g0._fixture(edge["edge_id"])
        need(edge["edge_id"] not in excluded, "HOLD_POLICY")
    need([e["edge_id"] for e in edges] == [d["edge_id"] for d in required], "HOLD_GRAPH")

    g1._keys(witness, ("schema", "fixture_scope", "predecessor_sha256", "graph_sha256",
                      "resolver_actor", "review_actor", "version_semantics_reference",
                      "root_roster", "observations"), "HOLD_EVIDENCE")
    need(witness["schema"] == "fixture-g3-resolution-witness-v1"
         and witness["fixture_scope"] == g0.SCOPE
         and witness["predecessor_sha256"] == [g1._digest(b) for b in predecessors]
         and witness["graph_sha256"] == g1._digest(graph_bytes), "HOLD_EVIDENCE")
    need(witness["resolver_actor"] == RESOLVER_ACTOR and witness["review_actor"] == REVIEW_ACTOR,
         "HOLD_INDEPENDENCE")
    need(witness["version_semantics_reference"] == SEMANTICS, "HOLD_VERSION")
    need(witness["root_roster"] == roots, "HOLD_GRAPH")
    observations = witness["observations"]
    need(type(observations) is list and len(observations) == len(required), "HOLD_EVIDENCE")

    adjacency = {p["entry_id"]: [] for p in packages}
    for dep, edge, obs in zip(required, edges, observations):
        # Exhaustive roster enumeration: caller cannot omit a competitor.
        candidates = [_candidate(q, dep) for q in packages
                      if q["name"] == dep["target_name"] or dep["target_name"] in q["provides"]]
        need(bool(candidates), "HOLD_PROVIDER")
        eligible = [q for q in candidates if q["qualifies"]]
        need(bool(eligible), "HOLD_VERSION")
        need(len(eligible) == 1, "HOLD_PROVIDER")
        sole = eligible[0]
        expected = dict(edge_id=dep["edge_id"], from_entry_id=dep["from_entry_id"],
                        target_entry_id=sole["entry_id"], resolution_kind=sole["kind"],
                        raw_spec=dep["raw_spec"],
                        selected_provider=sole["entry_id"] if sole["kind"] == "provider" else None,
                        rejected_candidates=[q["entry_id"] for q in candidates if not q["qualifies"]],
                        version_semantics_reference=SEMANTICS, resolution_witness_id=dep["edge_id"])
        need(_exact(edge, expected), "HOLD_GRAPH")
        expected_obs = dict(witness_id=dep["edge_id"], raw_spec=dep["raw_spec"],
                            candidates=candidates, selected_entry_id=sole["entry_id"],
                            semantics_reference=SEMANTICS)
        need(_exact(obs, expected_obs), "HOLD_VERSION")
        adjacency[dep["from_entry_id"]].append(sole["entry_id"])

    # Iterative visited set: finite cycles are valid if all required edges close.
    seen, pending = set(), roots[:]
    while pending:
        entry = pending.pop()
        if entry not in seen:
            seen.add(entry)
            pending.extend(adjacency[entry])
    need(seen == set(by_id), "HOLD_GRAPH")


def inspect_graph(claims_bytes, index_bytes, index_signature_bytes,
                  index_witness_bytes, package_pairs, package_witness_bytes,
                  graph_bytes, graph_witness_bytes):
    """Revalidate G2 and bind an independently labelled fictional graph witness."""
    try:
        g0._need(type(package_pairs) is tuple)
        g0._need(0 < len(package_pairs) <= g0.MAX_PACKAGES, "HOLD_LIMIT")
        g0._need(all(type(p) is tuple and len(p) == 2 for p in package_pairs))
        predecessors = (claims_bytes, index_bytes, index_signature_bytes, index_witness_bytes,
                        package_witness_bytes) + tuple(b for p in package_pairs for b in p)
        blobs = predecessors + (graph_bytes, graph_witness_bytes)
        g0._need(all(type(b) is bytes for b in blobs))
        g0._need(sum(map(len, blobs)) <= g0.MAX_BYTES, "HOLD_LIMIT")
        prior = g2.inspect_packages(claims_bytes, index_bytes, index_signature_bytes,
                                    index_witness_bytes, package_pairs, package_witness_bytes)
        g0._need(prior.classification == "SYNTHETIC_G2_PASS", prior.reason)
        parsed = [g1._parse(b) for b in blobs]
        g0._bounded(parsed)
        _check(parsed[0], parsed[-2], parsed[-1], predecessors, graph_bytes)
    except g0._Reject as e:
        return g0.Result("REJECTED", str(e))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        return g0.Result("REJECTED", "HOLD_SCHEMA")
    return g0.Result("SYNTHETIC_G3_PASS", "FIXTURE_RUNTIME_CLOSURE_ONLY")
