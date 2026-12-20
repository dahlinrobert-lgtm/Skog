"""Experimental Windows whole-command parity benchmark (no ordinary CI changes)."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

WORKFLOW = ".github/workflows/sentinel-reference-eligibility.yml"
WORKFLOW_SHA256 = "2eb1bef7236875315462e6ad51a149390fc4fd73ede0c4d94fbe86757913d991"
# Advisory weights in ms: successful Windows job 156248219653, not acceptance thresholds.
PROFILE = (
    ('test_sentinel_reference_laser_composed.py', 13, 13947),
    ('test_sentinel_reference_laser_activation_candidate.py', 13, 1826),
    ('test_sentinel_reference_laser_http_status_contract.py', 10, 73),
    ('test_sentinel_reference_laser_http_status_rehearsal.py', 10, 2932),
    ('test_sentinel_reference_laser_http_status_probe_candidate.py', 12, 2672),
    ('test_sentinel_reference_laser_http_status_gate_rehearsal.py', 13, 1270),
    ('test_sentinel_reference_laser_first_root_owner_candidate.py', 14, 230),
    ('test_sentinel_reference_laser_first_root_owner_rehearsal.py', 12, 4428),
    ('test_sentinel_reference_laser_first_root_owner_activation.py', 12, 412),
    ('test_sentinel_reference_laser_first_root_auth_rehearsal.py', 12, 695),
    ('test_sentinel_reference_laser_first_root_challenge_rehearsal.py', 12, 1300),
    ('test_sentinel_reference_laser_first_root_challenge_activation.py', 12, 304),
    ('test_sentinel_reference_laser_ftps_inventory_contract.py', 12, 30),
    ('test_sentinel_reference_laser_first_root_authenticated_gate_rehearsal.py', 12, 3076),
    ('test_sentinel_reference_laser_windows_console_rehearsal.py', 12, 1434),
    ('test_sentinel_reference_laser_windows_console_owner_candidate.py', 12, 322),
    ('test_sentinel_reference_laser_console_preflight_contract.py', 14, 1),
    ('test_sentinel_reference_laser_console_metadata_rehearsal.py', 20, 30),
    ('test_sentinel_reference_laser_console_metadata_owner_candidate.py', 20, 511),
    ('test_sentinel_reference_laser_ftps_transport_rehearsal.py', 21, 18),
    ('test_sentinel_reference_laser_ftps_mlsd_rehearsal.py', 22, 21),
    ('test_sentinel_reference_laser_private_archive_contract.py', 30, 23),
    ('test_sentinel_reference_laser_archive_selection_contract.py', 30, 24),
    ('test_sentinel_reference_laser_archive_capacity_observation.py', 37, 25),
    ('test_sentinel_reference_laser_archive_capacity_readonly_rehearsal.py', 30, 29),
    ('test_sentinel_reference_laser_archive_capacity_owner_candidate.py', 30, 1604),
    ('test_sentinel_reference_laser_archive_owner_capacity_receipt.py', 23, 16),
    ('test_sentinel_reference_laser_ftps_directory_discovery.py', 17, 16),
    ('test_sentinel_reference_laser_ftps_control_candidate.py', 20, 16),
    ('test_sentinel_reference_laser_ftps_control_reader.py', 32, 27),
    ('test_sentinel_reference_laser_ftps_tls_peer.py', 24, 34),
    ('test_sentinel_reference_laser_ftps_connected_rehearsal.py', 32, 6),
    ('test_sentinel_reference_laser_ftps_supervisor_rehearsal.py', 18, 6599),
    ('test_sentinel_reference_laser_ftps_native_tls_rehearsal.py', 18, 1020),
    ('test_sentinel_reference_laser_ftps_loopback_rehearsal.py', 16, 5603),
    ('test_sentinel_reference_laser_ftps_supervised_loopback.py', 20, 57711),
    ('test_sentinel_reference_laser_ftps_documentary_gate.py', 17, 30),
    ('test_sentinel_reference_laser_ftps_native_candidate.py', 24, 10750),
)
ROUTES = tuple((n, i) for n in (1, 2, 4) for i in range(n))
TEMPLATE = ("import sys, unittest; sys.path.insert(0, '.'); suite = "
            "unittest.defaultTestLoader.discover('tests', pattern='{pattern}'); "
            "assert suite.countTestCases() == {count}; result = "
            "unittest.TextTestRunner(verbosity=2).run(suite); "
            "sys.exit(not result.wasSuccessful())")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_workflow(raw):
    require(hashlib.sha256(raw).hexdigest() == WORKFLOW_SHA256,
            "Ordinary workflow changed; review and requalify exact commands")
    # Pin all steps and validate the actual Windows run strings against PROFILE.
    part = raw.decode("utf-8").split("  laser-windows-synthetic:\n", 1)[1]
    expected = [f'python -I -S -B -c "{TEMPLATE.format(pattern=p, count=n)}"'
                for p, n, _ in PROFILE]
    actual = re.findall(r"^        run: (python .+)$", part, re.M)
    require(actual == expected, "Windows command mismatch")


def assignments(n):
    require(n in (1, 2, 4), "Unknown shard count")
    shards = [[] for _ in range(n)]
    loads = [0] * n
    for i in sorted(range(len(PROFILE)), key=lambda i: (-PROFILE[i][2], i)):
        j = min(range(n), key=lambda j: (loads[j], j))
        shards[j].append(i)
        loads[j] += PROFILE[i][2]
    return [sorted(s) for s in shards]


def parse_output(output, count):
    lines = output.splitlines()
    identities = [m.group(1) for line in lines if
                  (m := re.fullmatch(r"(test\S+ \([^()]+\)) \.\.\. ok", line))]
    summaries = [line for line in lines if re.fullmatch(r"Ran \d+ tests? in [0-9.]+s", line)]
    require(len(summaries) == 1 and summaries[0].split()[1] == str(count),
            "Wrong unittest reported count")
    require(len(identities) == count and len(set(identities)) == count,
            "Missing/duplicate/non-passing reported identity")
    require([line for line in lines if line == "OK"] == ["OK"], "Missing final success")
    return identities


def execute(pattern, count, cwd=None):
    start = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c",
         TEMPLATE.format(pattern=pattern, count=count)],
        cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        check=False)
    print(proc.stdout, flush=True)
    require(proc.returncode == 0, f"Original subprocess failed: {pattern}")
    return {"identities": parse_output(proc.stdout, count),
            "seconds": time.monotonic() - start}


def runtime():
    require(sys.platform == "win32" and sys.version_info[:2] == (3, 12),
            "Expected Windows Python 3.12")
    image = [os.environ.get(k, "") for k in ("ImageOS", "ImageVersion")]
    require(all(image), "Missing hosted runner image identity")
    return [sys.version, platform.machine(), *image]


def exact_revision(revision):
    require(re.fullmatch(r"[0-9a-f]{40}", revision), "Invalid revision")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
            == revision, "Unexpected checkout")
    verify_workflow(subprocess.check_output(["git", "show", f"HEAD:{WORKFLOW}"]))


def run(revision, n, i):
    require((n, i) in ROUTES, "Unexpected route")
    env = runtime()
    start = time.monotonic()
    results = {}
    for idx in assignments(n)[i]:
        pattern, count, _ = PROFILE[idx]
        print(f"Command {idx}: {pattern}", flush=True)
        results[str(idx)] = execute(pattern, count)
    return {"revision": revision, "workflow_sha256": WORKFLOW_SHA256,
            "runtime": env, "n": n, "i": i, "results": results,
            "elapsed": time.monotonic() - start}


def positive(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def compare(revision, reports):
    require(set(reports) == set(ROUTES), "Missing or unexpected reports")
    ref = reports[(1, 0)]["runtime"]
    require(isinstance(ref, list) and len(ref) == 4 and
            all(isinstance(s, str) and s for s in ref), "Invalid runtime")
    groups = {}
    for n in (1, 2, 4):
        merged, elapsed = {}, []
        for i in range(n):
            r = reports[n, i]
            require(set(r) == {"revision", "workflow_sha256", "runtime", "n", "i",
                               "results", "elapsed"}, "Unexpected report fields")
            require((r["n"], r["i"]) == (n, i) and r["revision"] == revision and
                    r["workflow_sha256"] == WORKFLOW_SHA256 and r["runtime"] == ref,
                    "Report provenance mismatch")
            expected = {str(j) for j in assignments(n)[i]}
            require(set(r["results"]) == expected, "Wrong shard assignment")
            require(positive(r["elapsed"]), "Invalid elapsed time")
            elapsed.append(r["elapsed"])
            for key, result in r["results"].items():
                require(key not in merged and set(result) == {"identities", "seconds"},
                        "Duplicate command or invalid result")
                ids = result["identities"]
                require(isinstance(ids, list) and len(ids) == PROFILE[int(key)][1] and
                        all(isinstance(x, str) and re.fullmatch(r"test\S+ \([^()]+\)", x)
                            for x in ids) and len(set(ids)) == len(ids),
                        "Invalid identities")
                require(positive(result["seconds"]), "Invalid command time")
                merged[key] = ids
            require(sum(r["results"][k]["seconds"] for k in expected) <= r["elapsed"] + 0.001,
                    "Command time exceeds shard elapsed")
        require(set(merged) == {str(j) for j in range(len(PROFILE))}, "Incomplete route")
        if n == 1:
            baseline = merged
        else:
            require(merged == baseline, "Exact ordered test identity/outcome parity failed")
        groups[str(n)] = {"max_command_phase_seconds": max(elapsed),
                          "summed_command_phase_seconds": sum(elapsed)}
    return {"revision": revision, "workflow_sha256": WORKFLOW_SHA256,
            "runtime": ref, "commands": len(PROFILE),
            "reported_passes": sum(p[1] for p in PROFILE), "routes": groups}


def load_reports(directory):
    expected = {f"sentinel-win-{n}-{i}/report.json": (n, i) for n, i in ROUTES}
    files = {p.relative_to(directory).as_posix(): p for p in directory.rglob("*")
             if p.is_file()}
    require(set(files) == set(expected), "Wrong artifact file set")
    return {route: json.loads(files[name].read_text(encoding="utf-8"))
            for name, route in expected.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--shards", type=int, required=True)
    worker.add_argument("--index", type=int, required=True)
    gate = sub.add_parser("compare")
    gate.add_argument("--reports-dir", type=Path, required=True)
    args = parser.parse_args()
    exact_revision(args.revision)
    value = (run(args.revision, args.shards, args.index) if args.action == "run"
             else compare(args.revision, load_reports(args.reports_dir)))
    args.output.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")
    print(json.dumps(value if args.action == "compare" else
                     {"route": [args.shards, args.index], "elapsed": value["elapsed"]},
                     indent=2))


if __name__ == "__main__":
    main()
