"""Fail-closed checkout guard and comparison of offline Source probe outcomes."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import time

WORKFLOW = ".github/workflows/skogskoll-source-probe.yml"
WORKFLOW_SHA256 = "55a63d695ba05c9124a1dbbc5175445ddc2d69674a64befbdaf6251a851ee64d"


PROMOTED_WORKFLOW_SHA256 = "890a8bb0326c4b1cf952b2a582f60c19308509be6b56d8bc0f57c1dc4646ab7c"
FALLBACK_WORKFLOW_SHA256 = "b5e7a0f08c576ab01ce6e967fb0c930b298266442b2a92681d9a34df29010dee"

PINNED_WORKFLOW_SHA256 = "798346f3fde4f274965fb2b48f8d1d017ecae45cc1552d516bb14acf15af18ea"
PINNED_FALLBACK_WORKFLOW_SHA256 = "2544ac27b5660a2dd26d847e81b2203dce8ac7e40bdc03c860fed4b4541dda3b"


def workflow_digest(root):
    digest = hashlib.sha256((root / WORKFLOW).read_bytes()).hexdigest()
    if digest not in (WORKFLOW_SHA256, PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256,
                      PINNED_WORKFLOW_SHA256, PINNED_FALLBACK_WORKFLOW_SHA256):
        raise ValueError("ordinary workflow changed; review and rebind experiment")
    return digest


def commands(root):
    digest = workflow_digest(root)
    raw = (root / WORKFLOW).read_bytes()
    # This pinned workflow has precisely seven named unconditional commands
    # before the two event-gated live probes. Never execute either live probe.
    blocks = re.split(r"^      - name: ", raw.decode("utf-8"), flags=re.M)[1:]
    if digest in (PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256,
                  PINNED_WORKFLOW_SHA256, PINNED_FALLBACK_WORKFLOW_SHA256):
        if [b.splitlines()[0] for b in blocks[:4]] != [
                "Select validated checkout route", "Checkout full repository (live or explicit fallback)",
                "Checkout repository excluding only root data directory",
                "Verify exact revision and checkout coverage"]:
            raise ValueError("unexpected checkout guard structure")
        blocks = blocks[4:]
    result = []
    for block in blocks[:7]:
        name, _, body = block.partition("\n")
        match = re.fullmatch(r"        run: ([^\n]+)\n((?:          [^\n]*\n)*)", body)
        if not match:
            # Final offline block has an explanatory YAML comment after it.
            body = body.split("      # Live reachability", 1)[0]
            match = re.fullmatch(r"        run: ([^\n]+)\n((?:          [^\n]*\n)*)", body)
        if not match:
            raise ValueError("unexpected offline step")
        command = match[1]
        if command == "|":
            command = "\n".join(line[10:] for line in match[2].splitlines()) + "\n"
        elif match[2]:
            raise ValueError("unexpected multiline step")
        result.append(command)
    if len(result) != 7 or len(blocks) != 10 or not blocks[7].startswith("Probe public ArcGIS source") or not blocks[8].startswith("Probe worker ArcGIS snapshot metadata"):
        raise ValueError("unexpected offline/live command contract")
    return result


def parse_node(output):
    lines = output.splitlines()
    results = []
    summaries = {}
    for line in lines:
        if re.match(r"^\s*(?:not )?ok \d+\b", line):
            m = re.fullmatch(r"ok (\d+) - (.+)", line)
            if not m or int(m[1]) != len(results) + 1 or re.search(r" # (?:SKIP|TODO)\b", m[2], re.I):
                raise ValueError("unexpected TAP event")
            results.append([m[2], "pass"])
        m = re.fullmatch(r"# (tests|pass|fail|cancelled|skipped|todo) (\d+)", line)
        if m:
            if m[1] in summaries:
                raise ValueError("repeated TAP summary")
            summaries[m[1]] = int(m[2])
    if not results or summaries != dict(tests=len(results), **{"pass":len(results), "fail":0,
            "cancelled":0, "skipped":0, "todo":0}):
        raise ValueError("incomplete or unsuccessful TAP report")
    return results


def parse_outcomes(command, output):
    if command.startswith("node --test "):
        return parse_node(output)
    if command == "node scripts/benchmark-map-radius-filter.mjs":
        data = json.loads(output)
        if (set(data) != {"benchmark", "dataset", "featureCount", "results"}
                or data["benchmark"] != "map-radius-filter"
                or data["dataset"] != "deterministic synthetic point features; not a live ArcGIS response"
                or data["featureCount"] != 5000 or len(data["results"]) != 3):
            raise ValueError("invalid synthetic benchmark report")
        events = []
        for radius, row in zip((2000, 10000, 50000), data["results"]):
            if (set(row) != {"radiusMeters", "inputFeatures", "outputFeatures", "filteredOutside", "durationMs"}
                    or any(type(row[k]) is not int for k in ("radiusMeters", "inputFeatures", "outputFeatures", "filteredOutside"))
                    or row["radiusMeters"] != radius or row["inputFeatures"] != 5000
                    or not 0 <= row["outputFeatures"] <= 5000
                    or row["outputFeatures"] + row["filteredOutside"] != 5000
                    or type(row["durationMs"]) not in (int, float)
                    or not math.isfinite(row["durationMs"]) or row["durationMs"] < 0):
                raise ValueError("invalid benchmark radius/counts")
            events.append([f"radius={radius};input=5000;output={row['outputFeatures']};outside={row['filteredOutside']}", "pass"])
        return events
    if "Migration structure guardrails present:" in command:
        match = re.fullmatch(r"Migration structure guardrails present: 7 and (\d+) closed function bodies", output.strip())
        if not match or int(match[1]) < 5:
            raise ValueError("missing SQL guardrail report")
        return [[match[0], "pass"]]
    if "node --check " in command:
        if output.strip():
            raise ValueError("unexpected syntax-check output")
        return [[line.strip(), "pass"] for line in command.splitlines() if line.strip().startswith("node --check ")]
    raise ValueError("unexpected test command")


def execute(command, root):
    proc = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", command],
                          cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=180, check=False)
    print(proc.stdout, flush=True)
    if proc.returncode:
        raise ValueError(f"test command returned {proc.returncode}: {command}")
    return parse_outcomes(command, proc.stdout)


def census(root, mode):
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode("utf-8").split("\0")
    paths = [p for p in paths if p]
    counts = {"tracked": len(paths), "materialized": 0, "bytes": 0, "data_tracked": 0, "data_materialized": 0}
    for path in paths:
        in_data = path.startswith("data/")
        if in_data:
            counts["data_tracked"] += 1
        exists = (root / path).is_file()
        if exists != (mode == "full" or not in_data):
            raise ValueError(f"unexpected checkout materialization: {path}")
        if exists:
            counts["materialized"] += 1
            counts["bytes"] += (root / path).stat().st_size
            counts["data_materialized"] += int(in_data)
    if not counts["data_tracked"]:
        raise ValueError("missing data inventory")
    return counts


def negative_control(root):
    fixture = root / "docs/skogskoll/index.html"
    raw = fixture.read_bytes()
    if not raw:
        raise ValueError("empty fixture")
    # Temporarily omit one real fixture on the ephemeral runner. Never change git.
    displaced = fixture.with_name("index.html.ci-negative")
    if displaced.exists():
        raise ValueError("negative-control destination already exists")
    fixture.rename(displaced)
    try:
        proc = subprocess.run(["node", "--test", "skogskoll/tests/customer-ui.test.mjs"],
                              cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, timeout=60, check=False)
        if proc.returncode == 0 or "ENOENT" not in proc.stdout or "docs/skogskoll/index.html" not in proc.stdout:
            raise ValueError("missing actual fixture did not fail as expected")
    finally:
        displaced.rename(fixture)
    if fixture.read_bytes() != raw:
        raise ValueError("fixture restoration mismatch")
    return True


def verify_checkout(root, mode, revision):
    if mode not in ("full", "sparse"):
        raise ValueError("invalid checkout mode")
    workflow_digest(root)
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if actual != revision:
        raise ValueError("wrong checkout revision")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)
    return census(root, mode)


def run(root, mode, revision):
    tracked = verify_checkout(root, mode, revision)
    node = subprocess.check_output(["node", "--version"], text=True).strip()
    if not re.fullmatch(r"v20\.\d+\.\d+", node):
        raise ValueError("expected ordinary Node 20 runtime")
    steps = []
    for command in commands(root):
        start = time.monotonic()
        results = execute(command, root)
        steps.append({"command": command, "results": results, "seconds": time.monotonic() - start})
    proof = negative_control(root)
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)
    if census(root, mode) != tracked:
        raise ValueError("tracked checkout changed during tests")
    return {"mode": mode, "revision": revision, "workflow_sha256": workflow_digest(root),
            "runtime": {"node": subprocess.check_output(["node", "--version"], text=True).strip(),
                        "python": platform.python_version(), "system": platform.system(),
                        "machine": platform.machine(), "image_os": os.environ.get("ImageOS", ""),
                        "image_version": os.environ.get("ImageVersion", "")},
            "checkout": tracked, "steps": steps, "negative_control": proof}


def validate_step(step):
    command, results = step["command"], step["results"]
    if not results or any(type(event) is not list or len(event) != 2
                          or not isinstance(event[0], str) or not event[0]
                          or event[1] != "pass" for event in results):
        raise ValueError("invalid outcome evidence")
    checkout_measurement(step["seconds"])
    if command.startswith("node --test "):
        return
    if command == "node scripts/benchmark-map-radius-filter.mjs":
        if len(results) != 3:
            raise ValueError("missing benchmark radii")
        for radius, event in zip((2000, 10000, 50000), results):
            m = re.fullmatch(rf"radius={radius};input=5000;output=(\d+);outside=(\d+)", event[0])
            if not m or int(m[1]) + int(m[2]) != 5000:
                raise ValueError("incorrect benchmark count evidence")
    elif "Migration structure guardrails present:" in command:
        if len(results) != 1 or parse_outcomes(command, results[0][0]) != results:
            raise ValueError("incorrect SQL evidence")
    elif "node --check " in command:
        if parse_outcomes(command, "") != results:
            raise ValueError("incorrect syntax-check evidence")
    else:
        raise ValueError("unexpected test command")


def compare(full, sparse, expected, revision, workflow_sha256=WORKFLOW_SHA256):
    for report, mode in ((full, "full"), (sparse, "sparse")):
        if (report.get("mode") != mode or report.get("revision") != revision or
                report.get("workflow_sha256") != workflow_sha256 or report.get("negative_control") is not True):
            raise ValueError("invalid experiment provenance")
        steps = report["steps"]
        if [step["command"] for step in steps] != expected:
            raise ValueError("incorrect test command sequence")
        for step in steps:
            validate_step(step)
    if not re.fullmatch(r"v20\.\d+\.\d+", full["runtime"].get("node", "")) or full["runtime"] != sparse["runtime"]:
        raise ValueError("runtime mismatch")
    a, b = full["checkout"], sparse["checkout"]
    if (a["tracked"] != b["tracked"] or a["data_tracked"] != b["data_tracked"] or
            a["data_tracked"] <= 0 or a["materialized"] != a["tracked"] or
            a["data_materialized"] != a["data_tracked"] or b["data_materialized"] != 0 or
            b["materialized"] != b["tracked"] - b["data_tracked"] or not 0 < b["bytes"] < a["bytes"]):
        raise ValueError("checkout census mismatch")
    if [x["results"] for x in full["steps"]] != [x["results"] for x in sparse["steps"]]:
        raise ValueError("reported test identity/outcome parity failed")
    return {"revision": revision, "commands": len(expected),
            "reported_test_passes": sum(len(x["results"]) for x in full["steps"] if x["command"].startswith("node --test ")),
            "reported_outcomes": sum(len(x["results"]) for x in full["steps"]),
            "full": a, "sparse": b, "negative_control": True, "reported_parity": True,
            "full_test_seconds": sum(x["seconds"] for x in full["steps"]),
            "sparse_test_seconds": sum(x["seconds"] for x in sparse["steps"])}



def checkout_measurement(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError("invalid checkout duration")
    return value


def compare_trials(reports, expected, revision, workflow_sha256=WORKFLOW_SHA256):
    """Two independent paired trials; compare every command and event across all four."""
    if set(reports) != {(trial, mode) for trial in (1, 2) for mode in ("full", "sparse")}:
        raise ValueError("missing or unexpected paired cohort")
    trial_summaries = []
    reference = reports[(1, "full")]
    for trial in (1, 2):
        full, sparse = reports[(trial, "full")], reports[(trial, "sparse")]
        for mode, report in (("full", full), ("sparse", sparse)):
            if report.get("mode") != mode:
                raise ValueError("trial mode mismatch")
            if type(report.get("trial")) is not int or report["trial"] != trial:
                raise ValueError("trial provenance mismatch")
            checkout_measurement(report.get("checkout_seconds"))
            if report["checkout"] != reports[(1, mode)]["checkout"]:
                raise ValueError("cross-trial checkout census mismatch")
            if report["runtime"] != reference["runtime"]:
                raise ValueError("cross-trial runtime mismatch")
            if [x["results"] for x in report["steps"]] != [x["results"] for x in reference["steps"]]:
                raise ValueError("cross-trial reported test identity/outcome mismatch")
        summary = compare(full, sparse, expected, revision, workflow_sha256)
        full_seconds, sparse_seconds = full["checkout_seconds"], sparse["checkout_seconds"]
        summary.update(trial=trial, full_checkout_seconds=full_seconds,
                       sparse_checkout_seconds=sparse_seconds,
                       checkout_saved_seconds=full_seconds-sparse_seconds)
        trial_summaries.append(summary)
    return {"revision": revision, "trials": trial_summaries,
            "reported_parity_all_four": True,
            "sparse_faster_in_both": all(x["checkout_saved_seconds"] > 0 for x in trial_summaries)}


def read_trial_reports(root):
    expected = {f"source-probe-checkout-{mode}-{trial}": (trial, mode)
                for trial in (1, 2) for mode in ("full", "sparse")}
    entries = {p.name: p for p in root.iterdir()}
    if set(entries) != set(expected):
        raise ValueError("incorrect report artifact set")
    reports = {}
    for name, key in expected.items():
        path = entries[name]
        if not path.is_dir() or {p.name for p in path.iterdir()} != {"report.json"}:
            raise ValueError("incorrect report artifact contents")
        reports[key] = json.loads((path / "report.json").read_text())
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    guard = sub.add_parser("verify-checkout")
    guard.add_argument("--mode", choices=("full", "sparse"), required=True)
    r = sub.add_parser("run")
    r.add_argument("--mode", choices=("full", "sparse"), required=True)
    r.add_argument("--trial", type=int, choices=(1, 2))
    r.add_argument("--checkout-seconds", type=float)
    c = sub.add_parser("compare")
    c.add_argument("--full", type=Path, required=True)
    c.add_argument("--sparse", type=Path, required=True)
    repeat = sub.add_parser("compare-trials")
    repeat.add_argument("--reports-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.action == "run":
        if (args.trial is None) != (args.checkout_seconds is None):
            parser.error("trial and checkout-seconds must be supplied together")
        if args.trial is not None:
            checkout_measurement(args.checkout_seconds)
        result = run(root, args.mode, args.revision)
        if args.trial is not None:
            result.update(trial=args.trial, checkout_seconds=args.checkout_seconds)
    elif args.action == "verify-checkout":
        result = {"mode": args.mode, "revision": args.revision, "checkout": verify_checkout(root, args.mode, args.revision)}
    elif args.action == "compare-trials":
        result = compare_trials(read_trial_reports(args.reports_dir), commands(root), args.revision, workflow_digest(root))
    else:
        result = compare(json.loads(args.full.read_text()), json.loads(args.sparse.read_text()),
                         commands(root), args.revision, workflow_digest(root))
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if args.action != "run":
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
