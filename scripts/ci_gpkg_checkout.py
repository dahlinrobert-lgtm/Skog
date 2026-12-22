"""Experimental full/sparse GeoPackage test parity, no production data access."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import time

WORKFLOW = ".github/workflows/lantmateriet-gpkg-tests.yml"
HISTORICAL_SHA256 = "bb675b7df50af6eaf5f26dbc9b88a097cc66a48b072f81c5d5d8849b8be7eff8"
EXPANDED_SHA256 = "009185fb5b51cb3fcd6d46c8c1e722b52c6761bd613cf5b564aac0c28d96e1e8"
PROMOTED_SHA256 = "cd6f26d8b534ceb06a350e9d745d0409f7013a311fd6312b0091b37ffd4b7073"
PROMOTED_FALLBACK_SHA256 = "f9306e6a53221430a0a8c1db67532dc36ce3a1df79cbc9f4472df0abab15b2a4"
OWNER_SHA256 = "dadf03e7b68d8c9a57836932f0cc0b92d95e2e7d5cbf30b137f39198b4f803eb"
OWNER_FALLBACK_SHA256 = "bc792295f875aa83c4ef809b17e35c7de0508fe94b035b2d83e2d22ba7e5f3b0"
CHALLENGE_SHA256 = "07e9f518b88a2df7ca2faa8adbc7d60e3b9dd062a6b4174e932bfe2c1dac3b01"
CHALLENGE_FALLBACK_SHA256 = "063f1bc4d312d51844d7c4513dd57f692afeacbb628f8f5400701595a9a745e0"
RETAINED_SHA256 = "4a6068c85386ad0b910b98a8217bd76cd681579c00ef78becb765647d601da82"
RETAINED_FALLBACK_SHA256 = "c5d35a2ff49015368c3e01b61c0747b436669d899cf243369b8ae4cabb52342f"
WORKFLOW_SHA256 = "a78b01e8ff0e694b9646b842182d4532d2cd31cb0045745e87d9225847166b60"
FALLBACK_SHA256 = "82e5bb7a6448f151dcd1c787dd1404c58d0e0d5daae970efe4b91185bbff0b4e"
ROUTE_1007_SHA256 = "1171d64e4474e60c08d1a5577789c029b10ce29f64c01e9496f5f95b55f6eab9"
ROUTE_WORKFLOW_SHA256 = "c1273cb9751768e19faa2305477c5ba78f98a03428ecbf360405d9625d2d1c75"
ROUTE_HANDOFF_SHA256 = "e45152d783d3cd2c51695963a55d5d56aacda6acdb353cd0546cb257657b298f"
ROUTE_MATCH_SHA256 = "670239ff4748bc21a6a1e70af741d33fc0eaffa7da79e24a0af4708bd9ee3b90"
ROUTE_NEIGHBOR_SHA256 = "775cf6ed8b46c3a4a63d1e44c08138194e0f9468fa55acdf638faac77859657f"
ROUTE_COVERAGE_SHA256 = "75227d8150c99ab4baf6ee8095439b0f97cc40ad001a9b9140b23fda6be720ca"
ROUTE_ROTATION_SHA256 = "5d5a89f80d460610c6f393517945f8908c73e234f6de0c18c6ec81cf8926f187"
ROUTE_INTEGRATED_SHA256 = "4d6cd22dbaabd8efc8a7b691ea13227d7b504589c7d80a960cdf2cf44c4f1a1b"
ROUTE_HISTORY_SHA256 = "a5aefe540dab46e1318535c967ccd5b381f363c2b373fd87134fc5be4a3c117e"
ROUTE_REBASELINE_SHA256 = "df16f30719a76387a054b59e685da02d1cb006e5531fbda5bd01c62829c0e518"
ROUTE_LINKED_HISTORY_SHA256 = "36ebd1375390be37e79fe81d5b93690695400726f75f6bc5e583ad23d166c3a9"
ROUTE_BODEN_P0A_SHA256 = "4e729cc420fcb7e619babc114a8b2a0f31e522719702b46e42205fc868a68537"
ROUTE_BODEN_P0A_ZIP_SHA256 = "7e26963bf389af095c4190106213d24975cbd3806dbc78a279d05090235aee66"
COUNTS = (10, 1, 1123)
PROFILES = {HISTORICAL_SHA256: (76, (10, 1, 959)),
            EXPANDED_SHA256: (77, (10, 1, 972)),
            PROMOTED_SHA256: (77, (10, 1, 972)),
            PROMOTED_FALLBACK_SHA256: (77, (10, 1, 972)),
            OWNER_SHA256: (78, (10, 1, 984)), OWNER_FALLBACK_SHA256: (78, (10, 1, 984)),
            CHALLENGE_SHA256: (78, (10, 1, 989)), CHALLENGE_FALLBACK_SHA256: (78, (10, 1, 989)),
            RETAINED_SHA256: (79, (10, 1, 999)), RETAINED_FALLBACK_SHA256: (79, (10, 1, 999)),
            WORKFLOW_SHA256: (80, (10, 1, 1007)), FALLBACK_SHA256: (80, (10, 1, 1007)),
            ROUTE_1007_SHA256: (80, (10, 1, 1007)),
            ROUTE_WORKFLOW_SHA256: (80, (10, 1, 1014)),
            ROUTE_HANDOFF_SHA256: (81, (10, 1, 1026)),
            ROUTE_MATCH_SHA256: (82, (10, 1, 1037)),
            ROUTE_NEIGHBOR_SHA256: (82, (10, 1, 1047)),
            ROUTE_COVERAGE_SHA256: (82, (10, 1, 1060)),
            ROUTE_ROTATION_SHA256: (82, (10, 1, 1071)),
            ROUTE_INTEGRATED_SHA256: (82, (10, 1, 1081)),
            ROUTE_HISTORY_SHA256: (82, (10, 1, 1091)),
            ROUTE_REBASELINE_SHA256: (82, (10, 1, 1101)),
            ROUTE_LINKED_HISTORY_SHA256: (82, (10, 1, 1111)),
            ROUTE_BODEN_P0A_SHA256: (82, (10, 1, 1118)),
            ROUTE_BODEN_P0A_ZIP_SHA256: (82, COUNTS)}
FIXTURES = ("data/lantmateriet/fastighetsindelning_schema_v1.json",
            "data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv",
            "data-platform/reference/municipality_codes_scb_2026.csv")
PREFIX = ("python -m pip install -r requirements-lantmateriet-qa.txt",
          "python -B -m unittest discover -s tests -p test_national_archive_topology.py -v",
          "python -B -m unittest discover -s tests -p test_national_archive_resource_topology.py -v",
          "python -m pip install -r requirements-lantmateriet-azure.txt")
NEGATIVE = ("python -m unittest tests.test_lantmateriet_fastighetsindelning_gpkg."
            "LantmaterietGeoPackageValidatorTests.test_valid_package_passes_and_empty_layers_are_allowed -v")
IDENTITY = r"test\w+ \([A-Za-z0-9_.]+\)"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def profile(root):
    raw = (root / WORKFLOW).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    require(digest in PROFILES, "ordinary workflow changed; review and rebind experiment")
    modules, counts = PROFILES[digest]
    found = re.findall(r"^        run: (.+)$", raw.decode(), re.M)
    if digest in (ROUTE_1007_SHA256, ROUTE_WORKFLOW_SHA256, ROUTE_HANDOFF_SHA256, ROUTE_MATCH_SHA256, ROUTE_NEIGHBOR_SHA256, ROUTE_COVERAGE_SHA256, ROUTE_ROTATION_SHA256, ROUTE_INTEGRATED_SHA256, ROUTE_HISTORY_SHA256, ROUTE_REBASELINE_SHA256, ROUTE_LINKED_HISTORY_SHA256, ROUTE_BODEN_P0A_SHA256, ROUTE_BODEN_P0A_ZIP_SHA256):
        block = re.findall(r"^  GPKG_ORIGINAL_COMMANDS: \|\n((?:    [^\n]+\n){5})", raw.decode(), re.M)
        require(len(block) == 1, "missing or duplicated canonical route commands")
        found = [line[4:] for line in block[0].splitlines()]
    elif digest in (PROMOTED_SHA256, PROMOTED_FALLBACK_SHA256, OWNER_SHA256, OWNER_FALLBACK_SHA256,
                  CHALLENGE_SHA256, CHALLENGE_FALLBACK_SHA256, RETAINED_SHA256, RETAINED_FALLBACK_SHA256,
                  WORKFLOW_SHA256, FALLBACK_SHA256):
        require(found[:2] == [
            'test "$GPKG_CHECKOUT_MODE" = sparse || test "$GPKG_CHECKOUT_MODE" = full',
            'python -m scripts.ci_gpkg_checkout --revision "$GITHUB_SHA" --output "$RUNNER_TEMP/gpkg-checkout-guard.json" verify-checkout --mode "$GPKG_CHECKOUT_MODE"'],
            "unexpected candidate guard")
        found = found[2:]
    require(len(found) == 5 and tuple(found[:4]) == PREFIX and
            re.fullmatch(r"python -m unittest(?: tests\.test_\w+){" + str(modules) + r"} -v", found[4]),
            "unexpected ordinary command sequence")
    require(len(set(found[4].split()[3:-1])) == modules, "duplicate module")
    return digest, counts, found


def commands(root):
    return profile(root)[2]


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def excluded(path):
    return path.startswith("data/") and not path.startswith("data/lantmateriet/")


def census(root, mode, revision):
    require(mode in ("full", "sparse") and re.fullmatch(r"[a-f0-9]{40}", revision),
            "invalid route/revision")
    require(git(root, "rev-parse", "HEAD").decode().strip() == revision, "wrong revision")
    paths = [p for p in git(root, "ls-files", "-z").decode().split("\0") if p]
    require(len(paths) == len(set(paths)) and all(p in paths for p in FIXTURES),
            "missing tracked fixture or duplicate file")
    counts = dict(tracked=len(paths), materialized=0, excluded_tracked=0,
                  excluded_materialized=0, bytes=0)
    for p in paths:
        omit = excluded(p)
        actual = (root / p).is_file()
        require(actual == (mode == "full" or not omit), "unexpected materialization: " + p)
        counts["excluded_tracked"] += int(omit)
        if actual:
            counts["materialized"] += 1
            counts["excluded_materialized"] += int(omit)
            counts["bytes"] += (root / p).stat().st_size
    require(counts["excluded_tracked"] > 0, "empty exclusion inventory")
    for p in FIXTURES:
        require((root / p).read_bytes() == git(root, "show", "HEAD:" + p),
                "fixture bytes differ from revision: " + p)
    require(subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root).returncode == 0,
            "tracked checkout changed")
    return counts


def parse_tests(output):
    """Allow observed diagnostics between identity and its separate 'ok' line."""
    events, pending, counts, terminal = [], None, [], []
    for line in output.splitlines():
        m = re.fullmatch(r"(" + IDENTITY + r") \.\.\. (.*)", line)
        if m:
            require(pending is None and not counts, "unterminated or late unittest event")
            identity, tail = m.groups()
            if tail == "ok":
                events.append(identity)
            else:
                require(diagnostic(tail), "unsuccessful or unknown unittest outcome")
                pending = identity
            continue
        if pending is not None:
            if line == "ok":
                events.append(pending)
                pending = None
            else:
                require(diagnostic(line), "unexpected diagnostic or unfinished test")
            continue
        if re.match(r"^(?:test\w*|setUpClass|tearDownClass|setUpModule|tearDownModule)\b.* \.\.\. ", line):
            raise ValueError("unexpected unittest event")
        if m := re.fullmatch(r"Ran (\d+) tests? in [0-9.]+s", line):
            counts.append(int(m[1]))
        if re.match(r"^(?:OK|FAILED)(?:\b|$)", line):
            terminal.append(line)
    require(pending is None and events and len(set(events)) == len(events)
            and counts == [len(events)] and terminal == ["OK"], "incomplete unittest evidence")
    return events


def diagnostic(line):
    """Recognize only reviewed diagnostic shapes, never an outcome."""
    if line in ("Incomplete download.",
                "Unexpected return type <class 'str'> from ContentDecodePolicy.deserialize_from_http_generics."):
        return True
    if line.strip() == "projected = transform(transformer.transform, geometry)":
        return True
    if line.startswith("{"):
        try:
            value = json.loads(line)
        except (ValueError, TypeError):
            return False
        return isinstance(value, dict) and set(value) == {
            "status", "reason", "network_requests", "asset_downloads", "azure_writes"
        } and value["status"] == "not_started" and value["reason"] in (
            "explicit --confirm-authorized-download is required",
            "both explicit spatial-match and one-time-download confirmations are required",
        ) and all(type(value[k]) is int and value[k] == 0
                  for k in ("network_requests", "asset_downloads", "azure_writes"))
    # These are observed synthetic fixture diagnostics, not test verdicts.
    patterns = (
        r".*/scripts/match_forest_events_to_cadastral_areas\.py:\d+: DeprecationWarning: .*",
        r"Verified azure-storage-blob SDK version: \d+\.\d+\.\d+",
        r"offline wire SDK versions: azure-core=\d+\.\d+\.\d+ azure-storage-blob=\d+\.\d+\.\d+",
        r"(?:stdlib|actual SDK) synthetic read: bytes=\d+ requests=\d+ python_peak=\d+",
        r"supervisor fixture (?:block-close|block-read|block-after-result|ok|ignore-terminate|partial-result|missing-result|wrong-result|short-body|crash-after-result): (?:DEADLINE|VERIFIED|REJECTED), phase=(?:BLOCKED_CLOSE|BLOCKED_READ|BLOCKED_EXIT|VERIFYING|RESULT), exit=-?\d+, elapsed_ms=\d+",
        r"cohort n=[124] blocked=(?:True|False) samples=\d+ combined_rss=\d+ parent_rss=\d+ worker_peaks=\(\d+(?:, \d+)*,?\) span_ns=\d+ gap_ns=\d+ outcomes=\('(?:DEADLINE|VERIFIED)'(?:, '(?:DEADLINE|VERIFIED)')*,?\) exit=\(-?\d+(?:, -?\d+)*,?\)",
        r"versioned offline SDK: azure-core=\d+\.\d+\.\d+ azure-storage-blob=\d+\.\d+\.\d+ bytes=\d+ calls=\d+",
        r"full-byte (?:blocked|n=[124]): ResourceResult\(workers=[124], samples=\d+, observed_combined_rss_bytes=\d+, observed_parent_rss_bytes=\d+, observed_worker_rss_bytes=\(\d+(?:, \d+)*,?\), max_span_ns=\d+, max_gap_ns=\d+\)(?: exit=\(-?\d+(?:, -?\d+)*,?\))?",
    )
    return any(re.fullmatch(pattern, line) for pattern in patterns)


def execute(root, command, timeout=300):
    start = time.monotonic()
    # unittest's verbose runner writes identities/verdicts to stderr.
    # Keep independently buffered stdout out of that protocol; retain both
    # streams in the job log and always require the actual process exit code.
    proc = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", command],
                          cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=timeout)
    print(proc.stdout, flush=True)
    print(proc.stderr, flush=True)
    require(proc.returncode == 0, "original command failed: " + command)
    return proc.stderr, time.monotonic() - start


def freeze(root):
    return sorted(subprocess.check_output(["python", "-m", "pip", "freeze", "--all"],
                                          cwd=root, text=True).splitlines())


def negative(root):
    p = root / FIXTURES[0]
    moved = p.with_name(p.name + ".ci-negative")
    raw = p.read_bytes()
    require(raw and not moved.exists(), "invalid fixture control")
    p.rename(moved)
    try:
        proc = subprocess.run(NEGATIVE.split(), cwd=root, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=60)
        require(proc.returncode != 0 and "FileNotFoundError" in proc.stdout
                and p.name in proc.stdout and "Ran 1 test" in proc.stdout,
                "missing actual fixture did not fail as expected")
    finally:
        moved.rename(p)
    require(p.read_bytes() == raw and not moved.exists(), "fixture restoration mismatch")
    # Prove the same selected test succeeds after restoration.
    out, _ = execute(root, NEGATIVE, 60)
    require(len(parse_tests(out)) == 1, "restored fixture test did not pass")
    return True


def positive(x):
    return type(x) in (float, int) and math.isfinite(x) and x > 0


def run(root, revision, mode, trial, checkout_seconds):
    require(positive(checkout_seconds), "invalid checkout duration")
    digest, expected_counts, original = profile(root)
    tracked = census(root, mode, revision)
    runtime = dict(python=platform.python_version(), system=platform.system(),
                   machine=platform.machine(), image_os=os.environ.get("ImageOS", ""),
                   image_version=os.environ.get("ImageVersion", ""), sqlite=sqlite3.sqlite_version)
    steps = []
    counts = iter(expected_counts)
    for i, command in enumerate(original):
        out, seconds = execute(root, command)
        step = dict(command=command, seconds=seconds)
        if i in (0, 3):
            step["packages"] = freeze(root)
        else:
            ids = parse_tests(out)
            require(len(ids) == next(counts), "unexpected reported test count; requalify")
            step["identities"] = ids
        steps.append(step)
    proof = negative(root)
    require(census(root, mode, revision) == tracked, "checkout changed")
    return dict(revision=revision, workflow_sha256=digest, mode=mode, trial=trial,
                checkout_seconds=checkout_seconds, checkout=tracked, runtime=runtime,
                steps=steps, negative_control=proof)


def compare(reports, root, revision):
    digest, expected_counts, expected = profile(root)
    require(set(reports) == {(t, m) for t in (1, 2) for m in ("full", "sparse")},
            "wrong cohort set")
    ref = reports[1, "full"]
    ref_steps = ref["steps"]
    summaries = []
    for (trial, mode), r in sorted(reports.items()):
        require((r["revision"], r["workflow_sha256"], r["trial"], r["mode"]) ==
                (revision, digest, trial, mode) and r["negative_control"] is True,
                "provenance/negative control mismatch")
        require(positive(r["checkout_seconds"]) and r["runtime"] == ref["runtime"]
                and all(r["runtime"].values()), "invalid checkout time or runtime")
        require([s["command"] for s in r["steps"]] == expected, "wrong original commands")
        require(r["checkout"] == reports[1, mode]["checkout"], "different checkout census")
        for i, (s, other) in enumerate(zip(r["steps"], ref_steps, strict=True)):
            key = "packages" if i in (0, 3) else "identities"
            require(set(s) == {"command", "seconds", key} and positive(s["seconds"])
                    and isinstance(s[key], list) and s[key] and s[key] == other[key]
                    and len(s[key]) == len(set(s[key])), "dependency or identity mismatch")
            if key == "identities":
                require(len(s[key]) == expected_counts[(1, 2, 4).index(i)]
                        and all(re.fullmatch(IDENTITY, name) for name in s[key]),
                        "unreviewed or incomplete test identities")
    a, b = ref["checkout"], reports[1, "sparse"]["checkout"]
    require(all(type(v) is int and v >= 0 for k in (a, b) for v in k.values())
            and set(a) == set(b) == {"tracked", "materialized", "excluded_tracked",
                                    "excluded_materialized", "bytes"}
            and a["tracked"] == b["tracked"] and 0 < a["excluded_tracked"] == b["excluded_tracked"]
            and a["tracked"] == a["materialized"] and a["excluded_tracked"] == a["excluded_materialized"]
            and b["excluded_materialized"] == 0 and b["materialized"] == a["tracked"] - a["excluded_tracked"]
            and 0 < b["bytes"] < a["bytes"], "incorrect checkout census")
    for trial in (1, 2):
        full, sparse = reports[trial, "full"], reports[trial, "sparse"]
        summaries.append(dict(trial=trial, full_checkout_seconds=full["checkout_seconds"],
                              sparse_checkout_seconds=sparse["checkout_seconds"],
                              full_original_seconds=sum(s["seconds"] for s in full["steps"]),
                              sparse_original_seconds=sum(s["seconds"] for s in sparse["steps"])))
    return dict(revision=revision, workflow_sha256=digest, full=a, sparse=b,
                reported_parity_all_four=True, counts=list(expected_counts), trials=summaries)


def read_reports(root):
    expected = {f"gpkg-checkout-{mode}-{trial}": (trial, mode)
                for trial in (1, 2) for mode in ("full", "sparse")}
    require({p.name for p in root.iterdir()} == set(expected), "wrong artifact set")
    result = {}
    for name, key in expected.items():
        directory = root / name
        require(directory.is_dir() and {p.name for p in directory.iterdir()} == {"report.json"},
                "wrong artifact contents")
        result[key] = json.loads((directory / "report.json").read_text())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--mode", choices=("full", "sparse"), required=True)
    worker.add_argument("--trial", type=int, choices=(1, 2), required=True)
    worker.add_argument("--checkout-seconds", type=float, required=True)
    guard = sub.add_parser("verify-checkout")
    guard.add_argument("--mode", choices=("full", "sparse"), required=True)
    comp = sub.add_parser("compare")
    comp.add_argument("--reports-dir", type=Path, required=True)
    a = parser.parse_args()
    root = a.root.resolve()
    if a.action == "verify-checkout":
        result = dict(revision=a.revision, mode=a.mode, checkout=census(root, a.mode, a.revision))
    elif a.action == "run":
        result = run(root, a.revision, a.mode, a.trial, a.checkout_seconds)
    else:
        result = compare(read_reports(a.reports_dir), root, a.revision)
    a.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if a.action == "compare":
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
