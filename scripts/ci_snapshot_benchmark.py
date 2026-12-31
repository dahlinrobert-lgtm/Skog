"""Experimental unittest benchmark; not the production Snapshot storage gate."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
from functools import partial
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest


def leaves(suite):
    if type(suite) is not unittest.TestSuite:
        raise ValueError(f"unsupported suite type: {type(suite).__name__}")
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from leaves(item)
        elif isinstance(item, unittest.TestCase):
            yield item
        else:
            raise ValueError("unsupported test object")


def inventory(suite):
    modules = defaultdict(list)
    for test in leaves(suite):
        modules[type(test).__module__].append(test.id())
    validate_inventory(modules)
    return dict(modules)


def validate_inventory(modules):
    """Preserve every occurrence, but never split one identity across modules."""
    owners = {}
    counts = Counter()
    for module, ids in modules.items():
        for ident in ids:
            if owners.setdefault(ident, module) != module:
                raise ValueError("test identity belongs to multiple modules")
            counts[ident] += 1
    if not counts:
        raise ValueError("empty discovered test inventory")
    return counts


def partition(modules, weights, count):
    if count not in (1, 2, 4) or len(modules) < count:
        raise ValueError("unsupported shard count or insufficient modules")
    if set(weights) != set(modules):
        raise ValueError("profile does not match discovered modules")
    bins = [set() for _ in range(count)]
    totals = [0.0] * count
    for module in sorted(modules, key=lambda m: (-weights[m], m)):
        i = min(range(count), key=lambda i: (totals[i], len(bins[i]), i))
        bins[i].add(module)
        totals[i] += max(weights[module], 0.001)
    return bins


def profile_weights(modules, profile):
    """Estimate timing only; current discovery remains the complete inventory."""
    if (type(profile) is not dict or set(profile) != {
            "schema", "source_revision", "modules"}
            or type(profile["schema"]) is not int or profile["schema"] != 1
            or not isinstance(profile["source_revision"], str)
            or len(profile["source_revision"]) != 40
            or any(c not in "0123456789abcdef" for c in profile["source_revision"])):
        raise ValueError("invalid historical timing profile")
    history = profile["modules"]
    if not isinstance(history, dict) or not history:
        raise ValueError("empty historical timing profile")
    for module, entry in history.items():
        if (not isinstance(module, str) or not module
                or type(entry) is not list or len(entry) != 2
                or any(type(v) is not int or not 1 <= v <= 10**9 for v in entry)):
            raise ValueError("invalid historical timing entry")
    total_count = sum(entry[0] for entry in history.values())
    total_ms = sum(entry[1] for entry in history.values())
    weights = {}
    for module, ids in modules.items():
        count, milliseconds = history.get(module, (total_count, total_ms))
        weights[module] = max(1, (milliseconds * len(ids) + count - 1) // count)
    fingerprint = hashlib.sha256(json.dumps(
        profile, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return weights, fingerprint


def select(suite, modules):
    result = unittest.TestSuite()
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            child = select(item, modules)
            if child.countTestCases():
                result.addTest(child)
        elif type(item).__module__ in modules:
            result.addTest(item)
    return result


# This received PM-036 fixture is byte-pinned by its independent reviewer.
# Its five lambda arguments have process-local repr addresses. Keep the fixture
# unchanged and identify these exact factories by their reviewed source lines.
_PINNED_FACTORY_TEST = (
    "<run_path>.StatusEngineTests.test_67_revision_pin_validerar_typer_generationer_och_statusar"
)
_PINNED_FACTORY_SHA256 = "bbfc82d1a85807e67b84f5f722b095fb19446e74f8ff9368d9e7613aa40f8b37"


def subtest_description(ident, test):
    if ident != _PINNED_FACTORY_TEST:
        return f"{ident} {test._subDescription()}"
    from types import FunctionType
    fixture = Path(__file__).resolve().parents[1] / "tests/fixtures/project_manager_pm036_r4_prototype.py"
    if (set(test.params) != {"factory"}
            or hashlib.sha256(fixture.read_bytes()).hexdigest() != _PINNED_FACTORY_SHA256):
        raise ValueError("unrecognized pinned subtest fixture")
    factory = test.params["factory"]
    if (type(factory) is not FunctionType or factory.__module__ != "<run_path>"
            or factory.__qualname__ !=
            "StatusEngineTests.test_67_revision_pin_validerar_typer_generationer_och_statusar.<locals>.<lambda>"
            or Path(factory.__code__.co_filename).resolve() != fixture.resolve()
            or factory.__code__.co_firstlineno not in (2389, 2390, 2391, 2392, 2393)):
        raise ValueError("unrecognized pinned subtest factory")
    return f"{ident} (factory_source_line={factory.__code__.co_firstlineno})"


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, discovered_ids=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.events = []
        self.module_seconds = defaultdict(float)
        self.occurrences = Counter()
        self.discovered_ids = discovered_ids
        self.active = None
        self.active_ident = None
        self.active_started_at = None

    def record(self, kind, test, extra=""):
        is_subtest = isinstance(test, unittest.case._SubTest)
        parent = test.test_case if is_subtest else test
        if parent is self.active:
            ident = self.active_ident
            ordinal = self.occurrences[ident]
        elif not is_subtest and isinstance(test, unittest.suite._ErrorHolder):
            # A class/module fixture-level result has no started test.
            ident = test.id()
            ordinal = 0
        else:
            raise ValueError("outcome does not belong to active test or fixture")
        if is_subtest:
            # _SubTest.id() calls parent.id() again. A test may replace that
            # method during setUp or execution; use the frozen parent identity.
            description = subtest_description(ident, test)
            ident = "subtest-sha256:" + hashlib.sha256(description.encode()).hexdigest()
        self.events.append([kind, ident, extra, ordinal])

    def startTest(self, test):
        if self.active is not None:
            raise ValueError("overlapping serial test starts")
        if self.discovered_ids is None:
            ident = test.id()
        else:
            # Key by object identity, not TestCase equality/hash: repeated
            # imported test cases can have equal logical identities.
            original, ident = self.discovered_ids[id(test)]
            if original is not test:
                raise ValueError("test object identity changed")
        if not isinstance(ident, str) or not ident:
            raise ValueError("invalid test identity")
        super().startTest(test)
        self.active = test
        self.active_ident = ident
        self.occurrences[ident] += 1
        self.active_started_at = time.monotonic()
        self.record("start", test)

    def stopTest(self, test):
        if test is not self.active:
            raise ValueError("stop does not belong to active test")
        self.module_seconds[type(test).__module__] += (
            time.monotonic() - self.active_started_at)
        super().stopTest(test)
        self.active = None
        self.active_ident = None
        self.active_started_at = None

    def addSuccess(self, test):
        super().addSuccess(test)
        self.record("success", test)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.record("skip", test, hashlib.sha256(reason.encode()).hexdigest())

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.record("expected_failure", test)

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.record("unexpected_success", test)

    def addError(self, test, err):
        super().addError(test, err)
        self.record("error", test)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.record("failure", test)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        self.record("subtest_pass" if err is None else "subtest_fail", subtest)


def environment():
    packages = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze", "--all"], text=True)
    return {"python": sys.version, "packages_sha256": hashlib.sha256(
        "\n".join(sorted(packages.splitlines())).encode()).hexdigest()}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, sort_keys=True, indent=2)
        handle.write("\n")


def run(args):
    started = time.monotonic()
    loader = unittest.TestLoader()
    suite = loader.discover(args.tests)
    if loader.errors:
        raise ValueError("unittest discovery failed")
    modules = inventory(suite)
    env = environment()
    weights, fingerprint = (profile_weights(modules, load(args.profile))
                            if args.profile else (None, None))
    if args.baseline and args.profile:
        raise ValueError("baseline and historical profile are mutually exclusive")
    if args.count == 1:
        if args.index != 0 or args.baseline:
            raise ValueError("invalid baseline arguments")
        selected = suite
        chosen = set(modules)
    else:
        if weights is None:
            if not args.baseline:
                raise ValueError("missing baseline or historical profile")
            baseline = load(args.baseline)
            if (not baseline["successful"] or baseline["count"] != 1
                    or baseline["revision"] != args.revision
                    or baseline["environment"] != env
                    or baseline["inventory"] != modules
                    or "profile_sha256" in baseline):
                raise ValueError("baseline identity, environment or discovery mismatch")
            weights = baseline["module_seconds"]
        if not 0 <= args.index < args.count:
            raise ValueError("invalid shard index")
        chosen = partition(modules, weights, args.count)[args.index]
        selected = select(suite, chosen)
    expected_ids = [ident for m in sorted(chosen) for ident in modules[m]]
    selected_cases = [(test, test.id()) for test in leaves(selected)]
    if sorted(ident for _, ident in selected_cases) != sorted(expected_ids):
        raise ValueError("selected suite does not match exact assignment")
    # Retain exact identities captured before any test/fixture executes. Do not
    # query a mutable TestCase's id() in result callbacks or on repeat starts.
    discovered_ids = {id(test): (test, ident) for test, ident in selected_cases}
    runner_started = time.monotonic()
    result = unittest.TextTestRunner(
        verbosity=2, resultclass=partial(
            RecordingResult, discovered_ids=discovered_ids)).run(selected)
    runner_seconds = time.monotonic() - runner_started
    report = {
        "revision": args.revision, "environment": env,
        "count": args.count, "index": args.index,
        "inventory": modules, "selected": sorted(expected_ids),
        "events": result.events, "tests_run": result.testsRun,
        "successful": result.wasSuccessful() and not result.shouldStop,
        "module_seconds": {m: result.module_seconds[m] for m in chosen},
        "runner_seconds": runner_seconds,
        "elapsed_seconds": time.monotonic() - started,
    }
    if fingerprint is not None:
        report["profile_sha256"] = fingerprint
    write(args.output, report)
    return 0 if report["successful"] else 1


def compare(baseline, reports, profile=None):
    if (baseline["count"] != 1 or baseline["index"] != 0
            or not baseline["successful"]):
        raise ValueError("missing successful baseline")
    modules = baseline["inventory"]
    expected = validate_inventory(modules)
    if profile is not None:
        weights, fingerprint = profile_weights(modules, profile)
        if any(report.get("profile_sha256") != fingerprint
               for report in [baseline, *reports]):
            raise ValueError("historical timing profile fingerprint mismatch")
    else:
        if any("profile_sha256" in report for report in [baseline, *reports]):
            raise ValueError("historical timing profile required")
        weights = baseline["module_seconds"]
    if Counter(baseline["selected"]) != expected:
        raise ValueError("baseline selection mismatch")
    expected_events = Counter(tuple(event) for event in baseline["events"])
    starts = Counter((event[1], event[3]) for event in baseline["events"]
                     if event[0] == "start")
    allowed_starts = Counter((ident, ordinal) for ident, count in expected.items()
                             for ordinal in range(1, count + 1))
    if (sum(starts.values()) != baseline["tests_run"]
            or starts - allowed_starts
            or any((ident, ordinal - 1) not in starts
                   for ident, ordinal in starts if ordinal > 1)):
        raise ValueError("baseline start count or occurrence mismatch")
    summaries = []
    for count in (2, 4):
        cohort = [r for r in reports if r["count"] == count]
        if sorted(r["index"] for r in cohort) != list(range(count)):
            raise ValueError("missing or duplicate shard")
        plan = partition(modules, weights, count)
        selected = Counter()
        events = Counter()
        tests_run = 0
        for r in cohort:
            if (not r["successful"] or r["revision"] != baseline["revision"]
                    or r["environment"] != baseline["environment"]
                    or r["inventory"] != modules):
                raise ValueError("failed shard or provenance mismatch")
            assigned = Counter(ident for m in plan[r["index"]] for ident in modules[m])
            if Counter(r["selected"]) != assigned:
                raise ValueError("incorrect shard assignment")
            selected.update(r["selected"])
            events.update(tuple(e) for e in r["events"])
            tests_run += r["tests_run"]
        if selected != expected or events != expected_events or tests_run != baseline["tests_run"]:
            raise ValueError("test identity or outcome parity failed")
        summaries.append({
            "shards": count,
            "max_runner_seconds": max(r["runner_seconds"] for r in cohort),
            "sum_runner_seconds": sum(r["runner_seconds"] for r in cohort),
            "max_elapsed_seconds": max(r["elapsed_seconds"] for r in cohort),
            "sum_elapsed_seconds": sum(r["elapsed_seconds"] for r in cohort),
        })
    if len(reports) != 6:
        raise ValueError("unexpected report count")
    summary = {"revision": baseline["revision"], "discovered": sum(expected.values()),
            "unique_test_ids": len(expected),
            "repeated_occurrences": sum(expected.values()) - len(expected),
            "tests_run": baseline["tests_run"], "outcomes_equal": True,
            "baseline_runner_seconds": baseline["runner_seconds"],
            "baseline_elapsed_seconds": baseline["elapsed_seconds"],
            "comparisons": summaries}
    if profile is not None:
        summary["profile_sha256"] = fingerprint
        summary["profile_source_revision"] = profile["source_revision"]
    return summary


def sha256_text(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def verify_worker_events(report, assigned):
    """Account for each selected occurrence, including explicit fixture skips."""
    started = Counter()
    fixture_skips = {}
    active = None
    terminal = False
    subtest_skipped = False

    def finish():
        if active is not None and not (terminal or subtest_skipped):
            raise ValueError("started test without terminal outcome")

    for event in report["events"]:
        if (type(event) is not list or len(event) != 4
                or type(event[3]) is not int or event[3] < 0
                or any(not isinstance(v, str) for v in event[:3])):
            raise ValueError("invalid event record")
        kind, ident, detail, ordinal = event
        if kind == "start":
            finish()
            if (detail or ordinal != started[ident] + 1
                    or ordinal > assigned[ident]):
                raise ValueError("unexpected or repeated start")
            started[ident] += 1
            active = (ident, ordinal)
            terminal = subtest_skipped = False
            continue
        if ordinal == 0:
            finish()
            active = None
            if kind != "skip" or not sha256_text(detail):
                raise ValueError("unexpected fixture outcome")
            # unittest reports setup fixture skips without startTest callbacks.
            # Only exact, nonoverlapping selected scopes with no starts qualify.
            if ident.startswith("setUpClass (") and ident.endswith(")"):
                scope = ident[len("setUpClass ("):-1]
                skipped = {i for i in assigned if i.rpartition(".")[0] == scope}
            elif ident.startswith("setUpModule (") and ident.endswith(")"):
                scope = ident[len("setUpModule ("):-1]
                skipped = {i for m, ids in report["inventory"].items()
                           if m == scope for i in ids if i in assigned}
            else:
                raise ValueError("unsupported fixture skip")
            if not skipped or any(i in fixture_skips for i in skipped):
                raise ValueError("unmatched or overlapping fixture skip")
            fixture_skips.update({i: ident for i in skipped})
            continue
        if active is None or ordinal != active[1] or terminal:
            raise ValueError("outcome outside active test")
        subtest = ident.startswith("subtest-sha256:")
        if subtest:
            if not sha256_text(ident[len("subtest-sha256:"):]):
                raise ValueError("invalid subtest identity")
            if kind == "subtest_pass" and not detail:
                continue
            if kind == "skip" and sha256_text(detail):
                subtest_skipped = True
                continue
            raise ValueError("unsuccessful or invalid subtest outcome")
        if ident != active[0]:
            raise ValueError("outcome identity mismatch")
        if kind in ("success", "expected_failure") and not detail and not subtest_skipped:
            terminal = True
        elif kind == "skip" and sha256_text(detail):
            terminal = True
        else:
            raise ValueError("unsuccessful or invalid test outcome")
    finish()
    if any(started[i] for i in fixture_skips):
        raise ValueError("fixture skip also contains started test")
    missing = assigned - started
    if missing != Counter({i: assigned[i] for i in fixture_skips}):
        raise ValueError("unaccounted selected test occurrences")
    if type(report["tests_run"]) is not int or report["tests_run"] != sum(started.values()):
        raise ValueError("reported test start count mismatch")
    return sum(started.values()), sum(missing.values())


def qualify(reports, profile, revision, count):
    """Independent completeness gate; does not assert serial outcome parity."""
    if count not in (2, 4) or len(reports) != count:
        raise ValueError("missing or extra worker reports")
    if any(type(r["count"]) is not int or r["count"] != count
           or type(r["index"]) is not int for r in reports):
        raise ValueError("invalid cohort")
    if sorted(r["index"] for r in reports) != list(range(count)):
        raise ValueError("missing or duplicate worker index")
    modules = reports[0]["inventory"]
    expected = validate_inventory(modules)
    weights, fingerprint = profile_weights(modules, profile)
    plan = partition(modules, weights, count)
    environment = reports[0]["environment"]
    if (not isinstance(environment, dict) or set(environment) != {"python", "packages_sha256"}
            or not isinstance(environment["python"], str) or not environment["python"]
            or not sha256_text(environment["packages_sha256"])):
        raise ValueError("invalid worker environment")
    selected = Counter()
    started = fixture_skipped = 0
    for report in reports:
        if (report["successful"] is not True or report["revision"] != revision
                or report["environment"] != environment or report["inventory"] != modules
                or report.get("profile_sha256") != fingerprint):
            raise ValueError("failed worker or provenance mismatch")
        assigned = Counter(ident for module in plan[report["index"]]
                           for ident in modules[module])
        if Counter(report["selected"]) != assigned:
            raise ValueError("incorrect worker assignment")
        selected.update(assigned)
        runs, skipped = verify_worker_events(report, assigned)
        started += runs
        fixture_skipped += skipped
    if selected != expected or started + fixture_skipped != sum(expected.values()):
        raise ValueError("incomplete cohort")
    return {"revision": revision, "shards": count, "profile_sha256": fingerprint,
            "discovered": sum(expected.values()), "unique_test_ids": len(expected),
            "tests_run": started, "fixture_skipped_occurrences": fixture_skipped,
            "complete": True, "serial_parity_asserted": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    execute = sub.add_parser("run")
    execute.add_argument("--tests", default="tests")
    execute.add_argument("--revision", required=True)
    execute.add_argument("--count", type=int, choices=(1, 2, 4), required=True)
    execute.add_argument("--index", type=int, required=True)
    execute.add_argument("--baseline")
    execute.add_argument("--profile")
    execute.add_argument("--output", required=True)
    check = sub.add_parser("compare")
    check.add_argument("--baseline", required=True)
    check.add_argument("--profile")
    check.add_argument("--reports", nargs=6, required=True)
    check.add_argument("--output", required=True)
    gate = sub.add_parser("qualify")
    gate.add_argument("--profile", required=True)
    gate.add_argument("--revision", required=True)
    gate.add_argument("--count", type=int, choices=(2, 4), required=True)
    gate.add_argument("--reports", nargs="+", required=True)
    gate.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.command == "run":
        return run(args)
    if args.command == "qualify":
        summary = qualify([load(p) for p in args.reports], load(args.profile),
                          args.revision, args.count)
    else:
        summary = compare(load(args.baseline), [load(p) for p in args.reports],
                          load(args.profile) if args.profile else None)
    write(args.output, summary)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
