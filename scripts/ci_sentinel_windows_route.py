"""Rehearse exclusive serial/parallel routing from the ordinary Windows commands."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from scripts import ci_sentinel_windows_benchmark as b

PREFIX = """    runs-on: windows-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
          fetch-depth: 1
          sparse-checkout: |
            scripts
            tests
      - name: Require exact PR merge commit
        shell: pwsh
        run: |
          if ((git rev-parse HEAD) -ne $env:GITHUB_SHA) { throw 'Unexpected checkout' }
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
"""
KNOWN = {p: (n, w) for p, n, w in b.PROFILE}


def plan(raw):
    """Recognize only the reviewed ordinary job layout, no general YAML evaluator."""
    text = raw.decode("utf-8")
    b.require(re.findall(r"^([a-z][a-z-]*):", text, re.M) ==
              ["name", "on", "permissions", "jobs"], "Unreviewed workflow globals")
    promoted = "  laser-windows-serial:\n"
    legacy = "  laser-windows-synthetic:\n"
    header = promoted if promoted in text else legacy
    b.require(text.count(header) == 1, "Missing/duplicate Windows job")
    body = text.split(header, 1)[1]
    if header == promoted:
        route_prefix = ("    needs: windows-route-plan\n"
                        "    if: needs.windows-route-plan.outputs.route == 'serial'\n")
        b.require(text.count(legacy) == 1 and body.startswith(route_prefix),
                  "Unreviewed promoted serial route")
        body = body[len(route_prefix):]
    b.require(body.startswith(PREFIX), "Unreviewed Windows setup")
    lines = body[len(PREFIX):].splitlines()
    b.require(lines and len(lines) % 2 == 0, "Unexpected Windows step format")
    commands = []
    for name, run in zip(lines[::2], lines[1::2]):
        b.require(re.fullmatch(r"      - name: [A-Za-z0-9 /().-]+", name),
                  "Unexpected step name")
        m = re.fullmatch(r'        run: python -I -S -B -c "(.+)"', run)
        b.require(m is not None, "Unexpected Windows command")
        code = m.group(1)
        p = re.search(r"pattern='(test_sentinel_reference_[a-z0-9_]+\.py)'", code)
        n = re.search(r"countTestCases\(\) == ([1-9][0-9]*)", code)
        b.require(p is not None and n is not None, "Unexpected discovery/count")
        pattern, count = p.group(1), int(n.group(1))
        b.require(code == b.TEMPLATE.format(pattern=pattern, count=count),
                  "Unreviewed test command")
        b.require(count <= 10000 and pattern not in [x[0] for x in commands],
                  "Invalid or duplicate discovery pattern")
        commands.append((pattern, count))
    # Never silently remove, reorder, or shrink any previously qualified command.
    b.require([p for p, _ in commands if p in KNOWN] == list(KNOWN),
              "Previously qualified command missing/reordered")
    b.require(all(n >= KNOWN[p][0] for p, n in commands if p in KNOWN),
              "Previously qualified count decreased")
    return commands


def split(commands, n):
    b.require(n in (1, 2), "Unknown route")
    groups = [[] for _ in range(n)]
    loads = [0] * n
    def weight(i):
        p, count = commands[i]
        # Unknown commands get conservative advisory weight, not a quality threshold.
        return KNOWN.get(p, (count, max(1000, count * 500)))[1]
    for i in sorted(range(len(commands)), key=lambda i: (-weight(i), i)):
        j = min(range(n), key=lambda j: (loads[j], j))
        groups[j].append(i)
        loads[j] += weight(i)
    return [sorted(g) for g in groups]


def source(revision):
    b.require(re.fullmatch(r"[a-f0-9]{40}", revision), "Invalid revision")
    b.require(subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
              == revision, "Unexpected checkout")
    raw = subprocess.check_output(["git", "show", f"HEAD:{b.WORKFLOW}"])
    return plan(raw), hashlib.sha256(raw).hexdigest()


def run(revision, commands, digest, n, i):
    b.require(n in (1, 2) and 0 <= i < n, "Unexpected route")
    runtime = b.runtime()
    start = time.monotonic()
    results = {}
    for j in split(commands, n)[i]:
        pattern, count = commands[j]
        print(f"Command {j}: {pattern}", flush=True)
        results[str(j)] = b.execute(pattern, count)
    return dict(revision=revision, workflow_sha256=digest, runtime=runtime,
                n=n, i=i, results=results, elapsed=time.monotonic()-start)


def route_size(route, serial, parallel):
    expected = {"serial": ("success", "skipped", 1),
                "parallel": ("skipped", "success", 2)}
    b.require(route in expected, "Unknown route")
    s, p, n = expected[route]
    b.require((serial, parallel) == (s, p), "Selected route not exclusively successful")
    return n


def validate(revision, commands, digest, n, reports):
    b.require(n in (1, 2) and set(reports) == set(range(n)), "Wrong cohort set")
    ref = reports[0]["runtime"]
    b.require(isinstance(ref, list) and len(ref) == 4 and
              all(isinstance(v, str) and v for v in ref), "Invalid runtime")
    seen, elapsed = {}, []
    for i in range(n):
        r = reports[i]
        b.require(set(r) == {"revision", "workflow_sha256", "runtime", "n", "i",
                             "results", "elapsed"}, "Unexpected report fields")
        b.require((r["revision"], r["workflow_sha256"], r["runtime"], r["n"], r["i"]) ==
                  (revision, digest, ref, n, i), "Wrong report provenance")
        expected = {str(j) for j in split(commands, n)[i]}
        b.require(set(r["results"]) == expected, "Wrong command assignment")
        b.require(b.positive(r["elapsed"]), "Invalid elapsed")
        elapsed.append(r["elapsed"])
        for key, result in r["results"].items():
            b.require(key not in seen and set(result) == {"identities", "seconds"},
                      "Duplicate command or invalid result")
            ids = result["identities"]
            b.require(isinstance(ids, list) and len(ids) == commands[int(key)][1] and
                      all(isinstance(x, str) and re.fullmatch(r"test\S+ \([^()]+\)", x)
                          for x in ids) and len(set(ids)) == len(ids), "Invalid test identities")
            b.require(b.positive(result["seconds"]), "Invalid command time")
            seen[key] = ids
        b.require(sum(x["seconds"] for x in r["results"].values()) <= r["elapsed"] + .001,
                  "Command time exceeds phase")
    b.require(set(seen) == {str(j) for j in range(len(commands))}, "Incomplete route")
    return dict(revision=revision, workflow_sha256=digest, runtime=ref, n=n,
                commands=len(commands), reported_passes=sum(c for _, c in commands),
                identities={commands[int(k)][0]: ids for k, ids in seen.items()},
                max_command_phase_seconds=max(elapsed),
                summed_command_phase_seconds=sum(elapsed))


def verify_direct_serial(revision, commands, digest, route, serial, parallel):
    # The canonical original steps run directly in the Windows job. Its success
    # proves all commands exited successfully; this gate does not claim parsed identities.
    b.require(route_size(route, serial, parallel) == 1, "Expected direct serial")
    return dict(revision=revision, workflow_sha256=digest, n=1,
                commands=len(commands), expected_test_count=sum(c for _, c in commands),
                result="original-direct-serial-job-success")


def load_reports(directory, n):
    expected = {f"sentinel-route-{n}-{i}/report.json": i for i in range(n)}
    files = {p.relative_to(directory).as_posix(): p for p in directory.rglob("*")
             if p.is_file()}
    b.require(set(files) == set(expected), "Wrong artifact set")
    return {i: json.loads(files[name].read_text(encoding="utf-8"))
            for name, i in expected.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--shards", type=int, required=True)
    worker.add_argument("--index", type=int, required=True)
    gate = sub.add_parser("gate")
    gate.add_argument("--route", required=True)
    gate.add_argument("--serial-result", required=True)
    gate.add_argument("--parallel-result", required=True)
    gate.add_argument("--reports-dir", type=Path, required=True)
    direct = sub.add_parser("verify-direct-serial")
    direct.add_argument("--route", required=True)
    direct.add_argument("--serial-result", required=True)
    direct.add_argument("--parallel-result", required=True)
    args = parser.parse_args()
    commands, digest = source(args.revision)
    if args.action == "run":
        result = run(args.revision, commands, digest, args.shards, args.index)
    elif args.action == "verify-direct-serial":
        result = verify_direct_serial(args.revision, commands, digest, args.route,
                                      args.serial_result, args.parallel_result)
    else:
        n = route_size(args.route, args.serial_result, args.parallel_result)
        result = validate(args.revision, commands, digest, n, load_reports(args.reports_dir, n))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")
    print({k: v for k, v in result.items() if k not in ("results", "identities")})


if __name__ == "__main__":
    main()
