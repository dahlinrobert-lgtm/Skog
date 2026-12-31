"""Offline regression for experimental module partition and parity."""
import copy
import io
import json
import shutil
import subprocess
import sys
import tempfile
import shlex
import unittest
from collections import Counter
from pathlib import Path

from scripts import ci_snapshot_benchmark as benchmark


class DependencyManifestTests(unittest.TestCase):
    def test_manifest_preserves_legacy_constraints_for_both_routes(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/snapshot-store-tests.yml").read_text(encoding="utf-8")
        prefix = "run: python -m pip install "
        commands = [line.strip()[len(prefix):] for line in workflow.splitlines()
                    if line.strip().startswith(prefix)]
        self.assertEqual(commands, ["-r .github/ci/snapshot-requirements.txt"] * 2)
        manifest = (root / ".github/ci/snapshot-requirements.txt").read_text(encoding="utf-8")
        # Preserve every legacy direct requirement; the new constraint must not
        # turn attrs from a transitive dependency into an explicit request.
        legacy = ("playwright numpy rasterio shapely pyproj geopandas pyogrio requests "
                  "tifffile jsonschema mapbox-vector-tile "
                  "'azure-identity>=1.17,<2' 'azure-storage-blob>=12.20,<13'")
        self.assertEqual(manifest.splitlines(),
                         shlex.split(legacy) + ["-c snapshot-constraints.txt"])
        constraints = (root / ".github/ci/snapshot-constraints.txt").read_text(encoding="utf-8")
        self.assertEqual(constraints.splitlines(), ["attrs==26.1.0"])
        from scripts.samrad_combined_runtime import PACKAGES
        self.assertEqual(constraints.splitlines(), ["attrs==" + PACKAGES["attrs"]])
        benchmark_workflow = (root / ".github/workflows/snapshot-store-benchmark.yml").read_text(encoding="utf-8")
        benchmark_commands = [line.strip()[len(prefix):] for line in benchmark_workflow.splitlines()
                              if line.strip().startswith(prefix)]
        self.assertEqual(benchmark_commands, ["-r .github/ci/snapshot-requirements.txt"] * 2)
        self.assertEqual(workflow.count('      - ".github/ci/snapshot-constraints.txt"'), 2)
        self.assertEqual(benchmark_workflow.count('      - ".github/ci/snapshot-constraints.txt"'), 1)



class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.modules = {f"test_m{i}": [f"test_m{i}.C.test_a"] for i in range(5)}
        self.weights = dict(zip(self.modules, (5, 4, 3, 2, 1)))
        self.events = [["start", ids[0], "", 1] for ids in self.modules.values()]
        self.events += [["success", ids[0], "", 1] for ids in self.modules.values()]
        self.baseline = {
            "count": 1, "index": 0, "inventory": self.modules,
            "module_seconds": self.weights, "successful": True,
            "revision": "fixture", "environment": {"python": "fixture"},
            "selected": [v[0] for v in self.modules.values()],
            "events": self.events, "tests_run": 5,
            "runner_seconds": 10, "elapsed_seconds": 11,
        }
        self.reports = []
        for count in (2, 4):
            for i, group in enumerate(benchmark.partition(self.modules, self.weights, count)):
                ids = [self.modules[m][0] for m in group]
                self.reports.append({
                    **self.baseline, "count": count, "index": i,
                    "selected": ids, "events": [e for e in self.events if e[1] in ids],
                    "tests_run": len(ids), "runner_seconds": 3, "elapsed_seconds": 4,
                })

    def test_partition_is_deterministic_exact_and_nonempty(self):
        for count in (1, 2, 4):
            groups = benchmark.partition(self.modules, self.weights, count)
            self.assertTrue(all(groups))
            self.assertEqual(Counter(m for g in groups for m in g),
                             Counter(self.modules.keys()))
            self.assertEqual(groups, benchmark.partition(
                dict(reversed(list(self.modules.items()))), self.weights, count))

    def test_partition_rejects_profile_mismatch(self):
        with self.assertRaises(ValueError):
            benchmark.partition(self.modules, {}, 2)

    def historical_profile(self):
        return {"schema": 1, "source_revision": "a" * 40,
                "modules": {m: [1, w * 1000] for m, w in self.weights.items()}}

    def test_historical_profile_is_advisory_for_new_removed_and_grown_modules(self):
        profile = self.historical_profile()
        modules = copy.deepcopy(self.modules)
        removed = next(iter(modules))
        del modules[removed]
        grown = next(iter(modules))
        modules[grown].append(modules[grown][0])
        modules["new"] = ["new.C.test_a", "new.C.test_b"]
        weights, fingerprint = benchmark.profile_weights(modules, profile)
        self.assertEqual(set(weights), set(modules))
        self.assertEqual(weights[grown], profile["modules"][grown][1] * 2)
        self.assertEqual(weights["new"], 6000)
        self.assertEqual((weights, fingerprint), benchmark.profile_weights(
            dict(reversed(list(modules.items()))), profile))
        for count in (2, 4):
            groups = benchmark.partition(modules, weights, count)
            self.assertEqual(Counter(m for group in groups for m in group),
                             Counter(modules.keys()))

    def test_historical_profile_rejects_malformed_timing_entries(self):
        for entry in ([0, 1], [1, 0], [1, -3], [1, float("nan")],
                      [True, 1], [1, 1.5], [1], "bad"):
            with self.subTest(case=repr(entry)), self.assertRaises(ValueError):
                profile = self.historical_profile()
                profile["modules"]["bad"] = entry
                benchmark.profile_weights(self.modules, profile)

    def test_historical_compare_requires_same_profile_and_exact_outcomes(self):
        profile = self.historical_profile()
        _, fingerprint = benchmark.profile_weights(self.modules, profile)
        baseline = copy.deepcopy(self.baseline)
        reports = copy.deepcopy(self.reports)
        for report in [baseline, *reports]:
            report["profile_sha256"] = fingerprint
        # The current serial timing need not equal the prior profile.
        baseline["module_seconds"] = dict.fromkeys(self.modules, 999)
        summary = benchmark.compare(baseline, reports, profile)
        self.assertTrue(summary["outcomes_equal"])
        self.assertEqual(summary["profile_sha256"], fingerprint)
        self.assertEqual(summary["profile_source_revision"], profile["source_revision"])
        with self.assertRaises(ValueError):
            benchmark.compare(baseline, reports)
        changed = copy.deepcopy(profile)
        changed["source_revision"] = "b" * 40
        with self.assertRaises(ValueError):
            benchmark.compare(baseline, reports, changed)
        for field, value in (("profile_sha256", "bad"), ("revision", "other"),
                             ("environment", {}), ("selected", []), ("events", [])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                broken = copy.deepcopy(reports)
                broken[0][field] = value
                benchmark.compare(baseline, broken, profile)
        with self.assertRaises(ValueError):
            benchmark.compare(baseline, reports[:-1], profile)

    def qualification_fixture(self, count):
        profile = self.historical_profile()
        weights, fingerprint = benchmark.profile_weights(self.modules, profile)
        reports = []
        for index, group in enumerate(benchmark.partition(self.modules, weights, count)):
            ids = [ident for m in group for ident in self.modules[m]]
            events = []
            for ident in ids:
                events.extend([["start", ident, "", 1], ["success", ident, "", 1]])
            reports.append({**self.baseline, "count": count, "index": index,
                            "profile_sha256": fingerprint,
                            "environment": {"python": "fixture", "packages_sha256": "a" * 64},
                            "selected": ids, "events": events, "tests_run": len(ids)})
        return profile, reports

    def test_standalone_gate_accounts_for_all_workers(self):
        for count in (2, 4):
            profile, reports = self.qualification_fixture(count)
            summary = benchmark.qualify(reports, profile, "fixture", count)
            self.assertTrue(summary["complete"])
            self.assertFalse(summary["serial_parity_asserted"])
            self.assertEqual(summary["tests_run"], 5)
            self.assertEqual(summary["fixture_skipped_occurrences"], 0)

    def test_standalone_gate_rejects_bad_cohort_and_provenance(self):
        profile, reports = self.qualification_fixture(4)
        for broken in (reports[:-1], reports + reports[:1],
                       reports[:-1] + reports[:1]):
            with self.assertRaises(ValueError):
                benchmark.qualify(broken, profile, "fixture", 4)
        for field, value in (("successful", False), ("revision", "other"),
                             ("profile_sha256", "bad"), ("environment", {}),
                             ("inventory", {}), ("selected", []),
                             ("tests_run", 0), ("count", 2), ("index", True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                broken = copy.deepcopy(reports)
                broken[0][field] = value
                benchmark.qualify(broken, profile, "fixture", 4)

    def test_standalone_gate_rejects_missing_or_unsuccessful_events(self):
        profile, reports = self.qualification_fixture(4)
        for mode in ("missing_start", "missing_terminal", "duplicate_start",
                     "failure", "skip_without_reason", "wrong_outcome",
                     "unmatched_fixture", "duplicate_terminal"):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                broken = copy.deepcopy(reports)
                events = broken[0]["events"]
                if mode == "missing_start":
                    del events[0]
                elif mode == "missing_terminal":
                    del events[1]
                elif mode == "duplicate_start":
                    events.insert(1, events[0].copy())
                elif mode == "failure":
                    events[1][0] = "failure"
                elif mode == "skip_without_reason":
                    events[1][0] = "skip"
                elif mode == "wrong_outcome":
                    events[1][1] = "elsewhere"
                elif mode == "unmatched_fixture":
                    events[:2] = [["skip", "setUpClass (unknown)", "a"*64, 0]]
                    broken[0]["tests_run"] -= 1
                else:
                    events.insert(2, events[1].copy())
                benchmark.qualify(broken, profile, "fixture", 4)

    def test_standalone_gate_explicit_fixture_skip_and_subtest_skip(self):
        profile, reports = self.qualification_fixture(4)
        for fixture in ("setUpClass", "setUpModule"):
            broken = copy.deepcopy(reports)
            worker = broken[0]
            ident = worker["events"][0][1]
            scope = ident.rpartition(".")[0] if fixture == "setUpClass" else ident.split(".")[0]
            worker["events"][:2] = [["skip", f"{fixture} ({scope})", "b"*64, 0]]
            worker["tests_run"] -= 1
            result = benchmark.qualify(broken, profile, "fixture", 4)
            self.assertEqual(result["fixture_skipped_occurrences"], 1)
            self.assertEqual(result["tests_run"], 4)
            worker["events"].insert(1, ["start", ident, "", 1])
            worker["events"].insert(2, ["success", ident, "", 1])
            worker["tests_run"] += 1
            with self.assertRaises(ValueError):
                benchmark.qualify(broken, profile, "fixture", 4)
        reports[0]["events"][1] = ["skip", "subtest-sha256:" + "c"*64, "d"*64, 1]
        self.assertTrue(benchmark.qualify(reports, profile, "fixture", 4)["complete"])

    def test_standalone_gate_repeated_occurrences_never_deduplicated(self):
        module = "test_repeat"
        ident = module + ".C.test_a"
        assigned = Counter({ident: 2})
        report = {"inventory": {module: [ident, ident]}, "tests_run": 2,
                  "events": [["start", ident, "", 1], ["success", ident, "", 1],
                             ["start", ident, "", 2], ["success", ident, "", 2]]}
        self.assertEqual(benchmark.verify_worker_events(report, assigned), (2, 0))
        report["events"] = report["events"][:2]
        report["tests_run"] = 1
        with self.assertRaises(ValueError):
            benchmark.verify_worker_events(report, assigned)

    def test_compare_success(self):
        report = benchmark.compare(self.baseline, self.reports)
        self.assertTrue(report["outcomes_equal"])
        self.assertEqual(report["tests_run"], 5)

    def test_standalone_compare_without_repository_fixtures(self):
        # The compare job checks out only this script; no package imports,
        # test fixtures, repo data, or network access should be needed.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / "scripts" / "ci_snapshot_benchmark.py"
            script.parent.mkdir()
            shutil.copyfile(benchmark.__file__, script)
            baseline = root / "baseline.json"
            baseline.write_text(json.dumps(self.baseline), encoding="utf-8")
            reports = []
            for index, report in enumerate(self.reports):
                path = root / f"report-{index}.json"
                path.write_text(json.dumps(report), encoding="utf-8")
                reports.append(str(path))
            output = root / "summary.json"
            command = [sys.executable, "-I", str(script), "compare",
                       "--baseline", str(baseline), "--reports", *reports,
                       "--output", str(output)]
            result = subprocess.run(command, cwd=root, capture_output=True,
                                    text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")),
                             benchmark.compare(self.baseline, self.reports))
            output.unlink()
            reports_path = Path(reports[-1])
            broken = json.loads(reports_path.read_text(encoding="utf-8"))
            broken["events"] = []
            reports_path.write_text(json.dumps(broken), encoding="utf-8")
            result = subprocess.run(command, cwd=root, capture_output=True,
                                    text=True, timeout=30)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())

    def test_missing_duplicate_or_extra_shards_block(self):
        for reports in (self.reports[:-1], self.reports + self.reports[:1],
                        self.reports[:-1] + self.reports[:1]):
            with self.subTest(count=len(reports)), self.assertRaises(ValueError):
                benchmark.compare(self.baseline, reports)

    def test_changed_provenance_failure_assignment_or_outcome_blocks(self):
        for field, value in (("revision", "other"), ("environment", {}),
                             ("successful", False), ("inventory", {}),
                             ("selected", []), ("tests_run", 0), ("events", [])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                reports = copy.deepcopy(self.reports)
                reports[0][field] = value
                benchmark.compare(self.baseline, reports)

    def test_same_count_different_outcome_blocks(self):
        reports = copy.deepcopy(self.reports)
        reports[0]["events"][-1][0] = "skip"
        with self.assertRaises(ValueError):
            benchmark.compare(self.baseline, reports)

    def test_repeated_discovery_preserves_occurrences(self):
        first = BenchmarkTests("test_compare_success")
        second = BenchmarkTests("test_compare_success")
        suite = unittest.TestSuite([unittest.TestSuite([first]),
                                    unittest.TestSuite([second])])
        modules = benchmark.inventory(suite)
        self.assertEqual(list(modules.values()), [[first.id(), first.id()]])
        result = unittest.TextTestRunner(
            stream=io.StringIO(), resultclass=benchmark.RecordingResult).run(suite)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(result.testsRun, 2)
        self.assertEqual([e[3] for e in result.events if e[0] == "start"], [1, 2])
        self.assertEqual([e[3] for e in result.events if e[0] == "success"], [1, 2])

    def test_pinned_factory_subtests_have_distinct_stable_ids(self):
        import runpy
        root = Path(__file__).resolve().parents[1]
        fixture = root / "tests/fixtures/project_manager_pm036_r4_prototype.py"
        cls = runpy.run_path(str(fixture))["StatusEngineTests"]
        method = "test_67_revision_pin_validerar_typer_generationer_och_statusar"
        receipts = []
        for _ in range(2):
            result = unittest.TextTestRunner(
                stream=io.StringIO(), resultclass=benchmark.RecordingResult).run(
                    unittest.TestSuite([cls(method)]))
            self.assertTrue(result.wasSuccessful())
            ids = [e[1] for e in result.events if e[0] == "subtest_pass"]
            self.assertEqual(len(ids), 5)
            self.assertEqual(len(set(ids)), 5)
            receipts.append(ids)
        self.assertEqual(*receipts)

    def test_mutated_id_during_setup_and_subtest_uses_frozen_identity(self):
        class MutatesId(unittest.TestCase):
            def setUp(self):
                self.id = "synthetic ledger ID"
            def test_run(self):
                with self.subTest(case="stable"):
                    self.assertTrue(True)
                with self.subTest(case="skip"):
                    self.skipTest("known subtest skip")

        test = MutatesId("test_run")
        identity = test.id()
        suite = unittest.TestSuite([test, test])
        result = unittest.TextTestRunner(
            stream=io.StringIO(),
            resultclass=lambda *args: benchmark.RecordingResult(
                *args, discovered_ids={id(test): (test, identity)})).run(suite)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(result.testsRun, 2)
        self.assertEqual([e[1:] for e in result.events if e[0] == "start"],
                         [[identity, "", 1], [identity, "", 2]])
        subtests = [e for e in result.events if e[0] in ("subtest_pass", "skip")]
        self.assertEqual(len(subtests), 4)
        self.assertEqual([e[3] for e in subtests], [1, 1, 2, 2])
        self.assertEqual(subtests[0][1], subtests[2][1])
        self.assertEqual(subtests[1][1], subtests[3][1])
        self.assertNotEqual(subtests[0][1], subtests[1][1])
        self.assertTrue(all(e[1].startswith("subtest-sha256:") for e in subtests))
        self.assertNotIn("synthetic ledger ID", str(result.events))

    def test_mutated_id_counts_success_failure_error_and_expected_failure(self):
        class MutatesId(unittest.TestCase):
            def setUp(self):
                self.id = "ledger-id"
            def test_pass(self):
                pass
            def test_failure(self):
                self.fail("expected regression fixture")
            def test_error(self):
                raise RuntimeError("expected regression fixture")
            @unittest.expectedFailure
            def test_expected(self):
                self.fail("expected failure")
            def test_skip(self):
                self.skipTest("known skip")

        suite = unittest.defaultTestLoader.loadTestsFromTestCase(MutatesId)
        original = {t.id(): t._testMethodName for t in benchmark.leaves(suite)}
        result = unittest.TextTestRunner(
            stream=io.StringIO(), resultclass=benchmark.RecordingResult).run(suite)
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(result.testsRun, 5)
        outcomes = {original[e[1]]: e[0] for e in result.events if e[0] != "start"}
        self.assertEqual(outcomes, {"test_pass": "success", "test_failure": "failure",
                                    "test_error": "error", "test_expected": "expected_failure",
                                    "test_skip": "skip"})
        self.assertNotIn("ledger-id", str(result.events))

    def test_cross_module_identity_rejected(self):
        with self.assertRaises(ValueError):
            benchmark.validate_inventory({"one": ["same"], "two": ["same"]})

    def test_repeated_outcomes_counted_and_occurrence_mismatch_blocks(self):
        baseline = copy.deepcopy(self.baseline)
        ident = baseline["selected"][0]
        module = next(m for m, ids in baseline["inventory"].items() if ident in ids)
        baseline["inventory"][module].append(ident)
        baseline["selected"].append(ident)
        baseline["events"].extend([["start", ident, "", 2], ["success", ident, "", 2]])
        baseline["tests_run"] += 1
        reports = copy.deepcopy(self.reports)
        for report in reports:
            report["inventory"] = baseline["inventory"]
            if ident in report["selected"]:
                report["selected"].append(ident)
                report["events"].extend([["start", ident, "", 2], ["success", ident, "", 2]])
                report["tests_run"] += 1
        summary = benchmark.compare(baseline, reports)
        self.assertEqual(summary["discovered"], 6)
        self.assertEqual(summary["unique_test_ids"], 5)
        self.assertEqual(summary["repeated_occurrences"], 1)
        broken = copy.deepcopy(reports)
        shard = next(r for r in broken if ident in r["selected"])
        shard["events"][-1][3] = 1
        with self.assertRaises(ValueError):
            benchmark.compare(baseline, broken)
        broken = copy.deepcopy(reports)
        shard = next(r for r in broken if ident in r["selected"])
        shard["selected"].remove(ident)
        with self.assertRaises(ValueError):
            benchmark.compare(baseline, broken)

    def test_custom_suite_rejected(self):
        class Custom(unittest.TestSuite):
            pass
        with self.assertRaises(ValueError):
            benchmark.inventory(Custom())

    def test_fixture_skip_and_subtest_recorded_and_suite_shape_preserved(self):
        class Normal(unittest.TestCase):
            def test_sub(self):
                with self.subTest(n=7):
                    self.assertTrue(True)

        @unittest.skip("fixture skip")
        class Skipped(unittest.TestCase):
            def test_skip(self):
                pass

        class FixtureSkipped(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise unittest.SkipTest("class fixture")
            def test_never_started(self):
                pass

        suite = unittest.TestSuite([unittest.TestSuite([Normal("test_sub")]),
                                    Skipped("test_skip"),
                                    FixtureSkipped("test_never_started")])
        modules = benchmark.inventory(suite)
        selected = benchmark.select(suite, set(modules))
        self.assertEqual(benchmark.inventory(selected), modules)
        result = unittest.TextTestRunner(
            stream=io.StringIO(), resultclass=benchmark.RecordingResult).run(selected)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(result.testsRun, 2)
        kinds = Counter(e[0] for e in result.events)
        self.assertEqual(kinds["start"], 2)
        self.assertEqual(kinds["skip"], 2)
        self.assertEqual(kinds["subtest_pass"], 1)
        self.assertTrue(next(e[1] for e in result.events if e[0] == "subtest_pass").startswith(
            "subtest-sha256:"))


if __name__ == "__main__":
    unittest.main()
