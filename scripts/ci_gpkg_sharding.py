"""Experimental whole-module GeoPackage sharding; no production access."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import sqlite3

from scripts import ci_gpkg_checkout as gate

# Advisory milliseconds from hosted ordinary run 50647421661, job 156281066461.
# Timing observations are not proof of test completeness.
WEIGHTS = {
    "tests.test_lantmateriet_fastighetsindelning_gpkg": 43,
    "tests.test_lantmateriet_fastighetsindelning_geometry": 8,
    "tests.test_lantmateriet_municipal_publication": 17,
    "tests.test_lantmateriet_national_release": 37,
    "tests.test_lantmateriet_bounded_readonly_download": 6,
    "tests.test_lantmateriet_confirmed_pilot_download": 9,
    "tests.test_lantmateriet_group1_dry_run": 4,
    "tests.test_cadastre_spatial_matching_pilot": 5,
    "tests.test_cadastre_private_review_export": 1,
    "tests.test_diagnose_lantmateriet_local_archive": 1,
    "tests.test_lantmateriet_azure_blob_import": 26,
    "tests.test_lantmateriet_azure_municipal_pointer": 1,
    "tests.test_lantmateriet_stac_discovery": 1,
    "tests.test_lantmateriet_stac_auth_smoke": 1,
    "tests.test_lantmateriet_stac_item_inventory": 2,
    "tests.test_lantmateriet_stac_coverage_audit": 1,
    "tests.test_lantmateriet_cross_package": 1,
    "tests.test_lantmateriet_non_simple_lines": 1,
    "tests.test_lantmateriet_attribute_semantics": 8,
    "tests.test_lantmateriet_attribute_semantics_batch": 9,
    "tests.test_resolve_lantmateriet_property": 18,
    "tests.test_resolve_lantmateriet_properties": 3,
    "tests.test_match_forest_events_to_cadastral_areas": 15,
    "tests.test_property_first_offline": 58,
    "tests.test_property_boden_capacity_fixture": 50,
    "tests.test_lantmateriet_rotation_plan": 40,
    "tests.test_lantmateriet_municipal_qa_candidate": 24,
    "tests.test_lantmateriet_qa_publication_chain": 157,
    "tests.test_lantmateriet_pinned_activation": 20,
    "tests.test_lantmateriet_pinned_sdk_candidate": 73,
    "tests.test_lantmateriet_pinned_sdk_wire": 26,
    "tests.test_lantmateriet_pinned_read_budget": 79,
    "tests.test_lantmateriet_pinned_read_budget_wire": 174,
    "tests.test_lantmateriet_pinned_response_guard": 3,
    "tests.test_lantmateriet_pinned_response_guard_wire": 2021,
    "tests.test_lantmateriet_pinned_worker_supervisor": 6902,
    "tests.test_lantmateriet_pinned_cohort_resource": 5601,
    "tests.test_lantmateriet_pinned_version_custody": 19,
    "tests.test_lantmateriet_pinned_version_custody_geometry": 33,
    "tests.test_lantmateriet_pinned_version_sdk": 5,
    "tests.test_lantmateriet_pinned_version_sdk_wire": 24,
    "tests.test_lantmateriet_active_version_reader": 172,
    "tests.test_lantmateriet_signed_activation": 119,
    "tests.test_lantmateriet_activation_reconciliation": 121,
    "tests.test_lantmateriet_activation_resolution": 435,
    "tests.test_lantmateriet_version_retention_plan": 4143,
    "tests.test_lantmateriet_full_byte_cohort_resource": 2811,
    "tests.test_lantmateriet_local_retention_fence": 177,
    "tests.test_lantmateriet_durable_reader_fence": 719,
    "tests.test_lantmateriet_reader_orphan_resolution": 1226,
    "tests.test_lantmateriet_reader_head_witness": 831,
    "tests.test_lantmateriet_reader_head_recovery": 3618,
    "tests.test_lantmateriet_reader_head_anchor": 966,
    "tests.test_lantmateriet_remote_head_anchor": 200,
    "tests.test_lantmateriet_durable_remote_anchor": 610,
    "tests.test_lantmateriet_remote_anchor_observation": 1511,
    "tests.test_lantmateriet_remote_anchor_reconciliation": 4310,
    "tests.test_lantmateriet_remote_anchor_worker": 13895,
    "tests.test_lantmateriet_remote_anchor_supervisor_journal": 6118,
    "tests.test_lantmateriet_remote_anchor_supervisor_witness": 1589,
    "tests.test_lantmateriet_remote_anchor_generation_fence": 901,
    "tests.test_lantmateriet_remote_anchor_writer_rotation": 757,
    "tests.test_lantmateriet_remote_anchor_generation_supervisor": 638,
    "tests.test_lantmateriet_remote_anchor_generation_deadline": 9054,
    "tests.test_lantmateriet_remote_anchor_provider_witness": 2481,
    "tests.test_lantmateriet_remote_anchor_integrated_witness": 7439,
    "tests.test_lantmateriet_azure_anchor_capability_fixture": 9,
    "tests.test_lantmateriet_azure_anchor_sdk_wire": 27,
    "tests.test_lantmateriet_azure_anchor_sdk_journal": 1792,
    "tests.test_lantmateriet_azure_anchor_sdk_generation": 1907,
    "tests.test_lantmateriet_azure_anchor_sdk_scope": 2466,
    "tests.test_lantmateriet_azure_anchor_sdk_deadline": 12570,
    "tests.test_lantmateriet_azure_anchor_sdk_retained": 2787,
    "tests.test_lantmateriet_azure_anchor_census_plan": 67,
    "tests.test_lantmateriet_azure_anchor_census_execution": 4174,
    "tests.test_lantmateriet_azure_anchor_census_wire": 8655,
    "tests.test_lantmateriet_azure_anchor_census_tls": 7029,
    "tests.test_lantmateriet_azure_anchor_census_owner": 907
}
COHORTS = {(n, i) for n in (1, 2, 4) for i in range(n)}


def assignments(modules, n):
    gate.require(n in (1, 2, 4) and len(modules) >= n and len(set(modules)) == len(modules),
                 "invalid shard plan")
    groups = [[] for _ in range(n)]
    loads = [0] * n
    for module in sorted(modules, key=lambda m: -WEIGHTS.get(m, 14000)):
        i = min(range(n), key=lambda k: (loads[k], k))
        groups[i].append(module)
        loads[i] += WEIGHTS.get(module, 14000)
    return [[m for m in modules if m in g] for g in groups]


def plan(root, n, i):
    digest, counts, commands = gate.profile(root)
    modules = commands[4].split()[3:-1]
    gate.require((n, i) in COHORTS, "invalid cohort")
    selected = assignments(modules, n)[i]
    steps = [(0, commands[0])]
    if i == 0:
        steps.extend([(1, commands[1]), (2, commands[2])])
    steps.extend([(3, commands[3]), (4, " ".join(["python", "-m", "unittest", *selected, "-v"]))])
    return digest, counts, modules, selected, steps


def group_ids(ids, modules):
    groups = {m: [] for m in modules}
    seen = []
    gate.require(isinstance(ids, list) and ids and len(ids) == len(set(ids)), "duplicate/missing test identities")
    for identity in ids:
        gate.require(re.fullmatch(gate.IDENTITY, identity), "invalid identity")
        matches = [m for m in modules if identity.split(" (", 1)[1].startswith(m + ".")]
        gate.require(len(matches) == 1, "identity outside assigned module")
        m = matches[0]
        if not seen or seen[-1] != m:
            seen.append(m)
        groups[m].append(identity)
    gate.require(seen == modules, "missing or reordered module")
    return groups


def run(root, revision, n, i):
    digest, counts, _, selected, steps = plan(root, n, i)
    tracked = gate.census(root, "sparse", revision)
    runtime = dict(python=platform.python_version(), system=platform.system(),
                   machine=platform.machine(), image_os=os.environ.get("ImageOS", ""),
                   image_version=os.environ.get("ImageVersion", ""), sqlite=sqlite3.sqlite_version)
    evidence = []
    for index, command in steps:
        output, seconds = gate.execute(root, command)
        step = dict(index=index, command=command, seconds=seconds)
        if index in (0, 3):
            step["packages"] = gate.freeze(root)
        else:
            ids = gate.parse_tests(output)
            if index in (1, 2):
                gate.require(len(ids) == counts[index - 1], "wrong topology test count")
            else:
                group_ids(ids, selected)
                if n == 1:
                    gate.require(len(ids) == counts[2], "wrong baseline test count")
            step["identities"] = ids
        evidence.append(step)
    gate.require(gate.census(root, "sparse", revision) == tracked, "checkout changed")
    return dict(revision=revision, workflow_sha256=digest, n=n, i=i, checkout=tracked,
                runtime=runtime, steps=evidence)


def compare(reports, root, revision):
    gate.require(set(reports) == COHORTS, "wrong cohort set")
    digest, counts, modules, _, _ = plan(root, 1, 0)
    ref = reports[1, 0]
    reference = {s["index"]: s for s in ref["steps"]}
    by_route = {n: {} for n in (1, 2, 4)}
    timings = {n: [] for n in by_route}
    for (n, i), r in sorted(reports.items()):
        gate.require((r["revision"], r["workflow_sha256"], r["n"], r["i"]) ==
                     (revision, digest, n, i), "cohort provenance mismatch")
        gate.require(r["checkout"] == ref["checkout"] and r["checkout"]["excluded_materialized"] == 0
                     and r["checkout"]["excluded_tracked"] > 0, "checkout mismatch")
        gate.require(set(r["runtime"]) == {"python", "system", "machine", "image_os", "image_version", "sqlite"}
                     and all(r["runtime"].values()) and r["runtime"] == ref["runtime"], "runtime mismatch")
        _, _, _, selected, expected = plan(root, n, i)
        gate.require([(s["index"], s["command"]) for s in r["steps"]] == expected, "wrong command sequence")
        for s in r["steps"]:
            k = s["index"]
            key = "packages" if k in (0, 3) else "identities"
            gate.require(set(s) == {"index", "command", "seconds", key} and gate.positive(s["seconds"])
                         and isinstance(s[key], list) and s[key] and len(s[key]) == len(set(s[key])),
                         "invalid step evidence")
            if k in (0, 3):
                gate.require(s[key] == reference[k][key], "dependency mismatch")
            elif k in (1, 2):
                gate.require(len(s[key]) == counts[k-1] and s[key] == reference[k][key]
                             and all(re.fullmatch(gate.IDENTITY, x) for x in s[key]), "topology mismatch")
            else:
                groups = group_ids(s[key], selected)
                gate.require(not set(groups) & set(by_route[n]), "module duplicated across shards")
                by_route[n].update(groups)
        timings[n].append((sum(s["seconds"] for s in r["steps"]), r["steps"][-1]["seconds"]))
    baseline = reference[4]["identities"]
    gate.require(len(baseline) == counts[2], "wrong reference count")
    complete = []
    for n, groups in by_route.items():
        gate.require(set(groups) == set(modules), "incomplete module coverage")
        ids = [x for m in modules for x in groups[m]]
        gate.require(ids == baseline and len(set(ids)) == counts[2], "test identity or outcome parity failed")
        phase, main = zip(*timings[n])
        complete.append(dict(shards=n, tests=sum(counts), modules=len(modules),
                             max_command_phase_seconds=max(phase), sum_command_phase_seconds=sum(phase),
                             max_main_seconds=max(main), sum_main_seconds=sum(main)))
    return dict(revision=revision, workflow_sha256=digest, exact_parity=True, routes=complete)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--n", type=int, required=True)
    run_parser.add_argument("--i", type=int, required=True)
    compare_parser = sub.add_parser("compare")
    compare_parser.add_argument("--reports", type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    gate.require(gate.git(root, "rev-parse", "HEAD").decode().strip() == args.revision, "wrong revision")
    if args.action == "run":
        result = run(root, args.revision, args.n, args.i)
    else:
        expected = {args.reports / f"gpkg-shard-{n}-{i}" / "report.json": (n, i) for n, i in COHORTS}
        gate.require({p for p in args.reports.rglob("*") if p.is_file()} == set(expected), "wrong report files")
        result = compare({key: json.loads(path.read_text()) for path, key in expected.items()}, root, args.revision)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    if args.action == "compare":
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
