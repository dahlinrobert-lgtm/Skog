"""Experimental exclusive GeoPackage route with independent discovery evidence."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import sys
import time
import unittest

from scripts import ci_gpkg_checkout as gate
from scripts import ci_gpkg_sharding as shard

TOPOLOGY = {1: "test_national_archive_topology.py",
            2: "test_national_archive_resource_topology.py"}


def route_size(route, serial, parallel):
    expected = {"serial": ("success", "skipped", 1),
                "parallel": ("skipped", "success", 4)}
    gate.require(route in expected, "unknown route")
    s, p, n = expected[route]
    gate.require((serial, parallel) == (s, p), "selected route not exclusively successful")
    return n


def flatten(suite):
    if isinstance(suite, unittest.TestSuite):
        return [v for item in suite for v in flatten(item)]
    gate.require(isinstance(suite, unittest.TestCase), "unexpected discovered object")
    return [str(suite)]


def discover(root, index):
    _, counts, commands = gate.profile(root)
    loader = unittest.TestLoader()
    with contextlib.redirect_stdout(sys.stderr):
        if index in TOPOLOGY:
            suite = loader.discover("tests", pattern=TOPOLOGY[index])
        else:
            gate.require(index == 4, "invalid discovery index")
            suite = loader.loadTestsFromNames(commands[4].split()[3:-1])
        ids = flatten(suite)
    gate.require(not loader.errors and len(ids) == counts[(1, 2, 4).index(index)]
                 and len(set(ids)) == len(ids) and all(re.fullmatch(gate.IDENTITY, x) for x in ids),
                 "incomplete independent unittest discovery")
    return ids


def independent(root, revision, index):
    result = subprocess.run([sys.executable, "-B", "-m", "scripts.ci_gpkg_route",
                             "--revision", revision, "discover", "--index", str(index)],
                            cwd=root, stdout=subprocess.PIPE, text=True, timeout=90, check=True)
    return json.loads(result.stdout)


def run(root, revision, mode, n, i):
    gate.require(n in (1, 4) and mode in ("full", "sparse"), "unknown cohort or checkout")
    digest, _, modules, selected, steps = shard.plan(root, n, i)
    tracked = gate.census(root, mode, revision)
    runtime = dict(python=platform.python_version(), system=platform.system(),
                   machine=platform.machine(), image_os=os.environ.get("ImageOS", ""),
                   image_version=os.environ.get("ImageVersion", ""), sqlite=sqlite3.sqlite_version)
    evidence = []
    start = time.monotonic()
    for index, command in steps:
        if index in (1, 2, 4):
            discovered = independent(root, revision, index)
            if index == 4:
                by_module = shard.group_ids(discovered, modules)
                expected = [x for module in selected for x in by_module[module]]
            else:
                expected = discovered
        output, seconds = gate.execute(root, command)
        step = dict(index=index, command=command, seconds=seconds)
        if index in (0, 3):
            step["packages"] = gate.freeze(root)
        else:
            ids = gate.parse_tests(output)
            gate.require(ids == expected, "execution differs from independent discovery")
            step.update(identities=ids, discovered=discovered)
        evidence.append(step)
    gate.require(gate.census(root, mode, revision) == tracked, "checkout changed")
    return dict(revision=revision, workflow_sha256=digest, n=n, i=i, mode=mode,
                checkout=tracked, runtime=runtime, steps=evidence, elapsed=time.monotonic()-start)


def validate(reports, root, revision, mode, n):
    gate.require(n in (1, 4) and mode in ("sparse", "full") and set(reports) == set(range(n)),
                 "wrong cohort set or checkout")
    digest, counts, modules, _, _ = shard.plan(root, 1, 0)
    ref = reports[0]
    reference = {s["index"]: s for s in ref["steps"]}
    by_module = {}
    topology = {}
    runtime_keys = {"python", "system", "machine", "image_os", "image_version", "sqlite"}
    census_keys = {"tracked", "materialized", "excluded_tracked", "excluded_materialized", "bytes"}
    elapsed = []
    for i, r in sorted(reports.items()):
        gate.require(set(r) == {"revision", "workflow_sha256", "n", "i", "mode", "checkout", "runtime",
                               "steps", "elapsed"} and
                     (r["revision"], r["workflow_sha256"], r["n"], r["i"], r["mode"]) ==
                     (revision, digest, n, i, mode), "wrong provenance")
        c = r["checkout"]
        gate.require(set(c) == census_keys and all(type(v) is int and v >= 0 for v in c.values())
                     and c["tracked"] > c["excluded_tracked"] > 0 and c["bytes"] > 0
                     and c["excluded_materialized"] == (0 if mode == "sparse" else c["excluded_tracked"])
                     and c["materialized"] == c["tracked"]-c["excluded_tracked"]+c["excluded_materialized"]
                     and c == ref["checkout"], "wrong checkout census")
        gate.require(set(r["runtime"]) == runtime_keys and all(isinstance(v, str) and v for v in r["runtime"].values())
                     and r["runtime"] == ref["runtime"], "runtime mismatch")
        _, _, _, selected, expected = shard.plan(root, n, i)
        gate.require([(s["index"], s["command"]) for s in r["steps"]] == expected, "wrong command sequence")
        for s in r["steps"]:
            k = s["index"]
            gate.require(gate.positive(s["seconds"]), "invalid command duration")
            if k in (0, 3):
                gate.require(set(s) == {"index", "command", "seconds", "packages"}
                             and isinstance(s["packages"], list) and s["packages"]
                             and all(isinstance(p, str) and p for p in s["packages"])
                             and len(set(s["packages"])) == len(s["packages"])
                             and s["packages"] == reference[k]["packages"], "dependency mismatch")
                continue
            gate.require(set(s) == {"index", "command", "seconds", "identities", "discovered"},
                         "wrong execution evidence")
            ids, found = s["identities"], s["discovered"]
            gate.require(isinstance(found, list) and len(found) == counts[(1, 2, 4).index(k)]
                         and len(set(found)) == len(found) and all(re.fullmatch(gate.IDENTITY, x) for x in found),
                         "invalid discovery evidence")
            if k in (1, 2):
                gate.require(i == 0 and ids == found and k not in topology, "topology execution mismatch")
                topology[k] = ids
            else:
                gate.require(found == reference[4]["discovered"], "different full discovery")
                groups = shard.group_ids(found, modules)
                gate.require(ids == [x for m in selected for x in groups[m]], "assigned execution mismatch")
                gate.require(not set(selected) & set(by_module), "duplicate assignment")
                by_module.update({m: groups[m] for m in selected})
        gate.require(gate.positive(r["elapsed"]) and sum(s["seconds"] for s in r["steps"]) <= r["elapsed"]+.001,
                     "invalid phase duration")
        elapsed.append(r["elapsed"])
    gate.require(set(topology) == {1, 2} and set(by_module) == set(modules), "incomplete route")
    main_ids = [x for m in modules for x in by_module[m]]
    gate.require(main_ids == reference[4]["discovered"], "incomplete union")
    return dict(revision=revision, workflow_sha256=digest, mode=mode, n=n, runtime=ref["runtime"],
                checkout=ref["checkout"], packages={str(k): reference[k]["packages"] for k in (0, 3)},
                complete=True, counts=list(counts), identities={"1": topology[1], "2": topology[2], "4": main_ids},
                max_phase_seconds=max(elapsed), sum_phase_seconds=sum(elapsed))


def read_reports(directory, n):
    expected = {f"gpkg-route-{n}-{i}/report.json": i for i in range(n)}
    files = {p.relative_to(directory).as_posix(): p for p in directory.rglob("*") if p.is_file()}
    gate.require(set(files) == set(expected), "wrong artifact set")
    return {i: json.loads(files[name].read_text()) for name, i in expected.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--n", type=int, required=True)
    worker.add_argument("--i", type=int, required=True)
    worker.add_argument("--mode", required=True)
    check = sub.add_parser("gate")
    check.add_argument("--route", required=True)
    check.add_argument("--serial-result", required=True)
    check.add_argument("--parallel-result", required=True)
    check.add_argument("--mode", required=True)
    check.add_argument("--reports", type=Path, required=True)
    disc = sub.add_parser("discover")
    disc.add_argument("--index", type=int, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    gate.require(gate.git(root, "rev-parse", "HEAD").decode().strip() == args.revision, "wrong revision")
    if args.action == "discover":
        print(json.dumps(discover(root, args.index)))
        return 0
    gate.require(args.output is not None, "missing output path")
    if args.action == "run":
        result = run(root, args.revision, args.mode, args.n, args.i)
    else:
        n = route_size(args.route, args.serial_result, args.parallel_result)
        result = validate(read_reports(args.reports, n), root, args.revision, args.mode, n)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
