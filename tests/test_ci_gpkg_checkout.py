"""Fail-closed regressions; real sparse checkout and missing fixture control."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import ci_gpkg_checkout as c

ROOT = Path(__file__).resolve().parents[1]
REV = "a" * 40


def reports():
    digest, counts, commands = c.profile(ROOT)
    result = {}
    for trial in (1, 2):
        for mode in ("full", "sparse"):
            full = mode == "full"
            steps = []
            for i, command in enumerate(commands):
                step = dict(command=command, seconds=0.1)
                if i in (0, 3):
                    step["packages"] = ["fixture==1"]
                else:
                    n = counts[(1, 2, 4).index(i)]
                    step["identities"] = [f"test_{x} (fixture.Case.test_{x})" for x in range(n)]
                steps.append(step)
            result[trial, mode] = dict(revision=REV, workflow_sha256=digest,
                mode=mode, trial=trial, checkout_seconds=10 if full else 1,
                checkout=dict(tracked=5, excluded_tracked=1, materialized=5 if full else 4,
                              excluded_materialized=int(full), bytes=100 if full else 10),
                runtime=dict(python="3.12.16", image_version="fixture"), steps=steps,
                negative_control=True)
    return result


class GeoPackageCheckoutTests(unittest.TestCase):
    def test_exact_reports_and_mutations(self):
        good = reports()
        self.assertTrue(c.compare(good, ROOT, REV)["reported_parity_all_four"])
        for mutation in ("count", "identity", "duplicate", "package", "order", "runtime",
                         "revision", "digest", "trial", "negative", "missing", "route", "time"):
            bad = copy.deepcopy(good)
            r = bad[2, "sparse"]
            if mutation == "count":
                r["steps"][4]["identities"].pop()
            elif mutation == "identity":
                r["steps"][4]["identities"][0] = "test_other (fixture.Case.test_other)"
            elif mutation == "duplicate":
                r["steps"][4]["identities"][0] = r["steps"][4]["identities"][1]
            elif mutation == "package":
                r["steps"][3]["packages"] = ["fixture==2"]
            elif mutation == "order":
                r["steps"][1], r["steps"][2] = r["steps"][2], r["steps"][1]
            elif mutation == "runtime":
                r["runtime"]["python"] = "3.13"
            elif mutation == "revision":
                r["revision"] = "b" * 40
            elif mutation == "digest":
                r["workflow_sha256"] = "wrong"
            elif mutation == "trial":
                r["trial"] = 1
            elif mutation == "negative":
                r["negative_control"] = False
            elif mutation == "missing":
                del bad[2, "sparse"]
            elif mutation == "route":
                r["checkout"]["excluded_materialized"] = 1
            else:
                r["checkout_seconds"] = float("nan")
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                c.compare(bad, ROOT, REV)

    def test_parser_interleaved_diagnostics_and_outcomes(self):
        p = "test_one (fixture.Case.test_one) ... "
        suffix = "\nRan 1 test in 0.001s\n\nOK\n"
        self.assertEqual(c.parse_tests(p + "ok" + suffix), ["test_one (fixture.Case.test_one)"])
        self.assertEqual(c.parse_tests(p + "Incomplete download.\nIncomplete download.\nok" + suffix),
                         ["test_one (fixture.Case.test_one)"])
        for output in (p + "FAIL" + suffix, p + "skipped 'fixture'" + suffix,
                       p + "Incomplete download." + suffix, p + "ok" + suffix + "OK\n",
                       p + "unknown diagnostic\nok" + suffix,
                       p + "ok" + suffix.replace("Ran 1", "Ran 2")):
            with self.subTest(output=output), self.assertRaises(ValueError):
                c.parse_tests(output)

    def test_reviewed_buffered_diagnostics_are_not_verdicts(self):
        prefix = "test_one (fixture.Case.test_one) ... "
        suffix = "\nRan 1 test in 0.001s\nOK\n"
        diagnostics = (
            '{"status": "not_started", "reason": "explicit --confirm-authorized-download is required", "network_requests": 0, "asset_downloads": 0, "azure_writes": 0}',
            "Verified azure-storage-blob SDK version: 12.31.1",
            "offline wire SDK versions: azure-core=1.41.0 azure-storage-blob=12.31.1",
            "stdlib synthetic read: bytes=74293248 requests=72 python_peak=1049825",
            "supervisor fixture block-close: DEADLINE, phase=BLOCKED_CLOSE, exit=-15, elapsed_ms=2016",
            "cohort n=2 blocked=True samples=21 combined_rss=165834752 parent_rss=115240960 worker_peaks=(24084480, 26509312) span_ns=654535 gap_ns=20752299 outcomes=('DEADLINE', 'VERIFIED') exit=(-15, 0)",
            "versioned offline SDK: azure-core=1.41.0 azure-storage-blob=12.31.1 bytes=2097156 calls=4",
            "full-byte blocked: ResourceResult(workers=2, samples=32, observed_combined_rss_bytes=318644224, observed_parent_rss_bytes=120586240, observed_worker_rss_bytes=(25157632, 172900352), max_span_ns=525783, max_gap_ns=20635696) exit=(-15, 0)",
        )
        self.assertEqual(c.parse_tests(prefix + "\n".join(diagnostics) + "\nok" + suffix),
                         ["test_one (fixture.Case.test_one)"])
        for bad in (diagnostics[0].replace('"network_requests": 0', '"network_requests": 1'),
                    diagnostics[4] + " FAIL", diagnostics[5].replace("VERIFIED", "ERROR"),
                    diagnostics[7] + " skipped", "unknown diagnostic"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse_tests(prefix + bad + "\nok" + suffix)
        for tail in ("FAIL", "ERROR", "skipped 'fixture'", ""):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                c.parse_tests(prefix + diagnostics[4] + "\n" + tail + suffix)

    def test_real_subprocess_stdout_cannot_supply_unittest_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "fixture.py").write_text(
                "import unittest\n"
                "class Case(unittest.TestCase):\n"
                "    def test_one(self):\n"
                "        print('test_fake (fake.Case.test_fake) ... ok')\n"
                "        print('Ran 999 tests in 0.01s')\n"
                "        print('OK')\n"
                "        self.assertTrue(True)\n"
            )
            output, _ = c.execute(root, "python -m unittest fixture -v")
            self.assertEqual(c.parse_tests(output), ["test_one (fixture.Case.test_one)"])
            p = root / "fixture.py"
            p.write_text(p.read_text().replace("self.assertTrue(True)", "self.assertTrue(False)"))
            # Change file size to avoid stale pyc; actual command must fail.
            p.write_text(p.read_text() + "# failure\n")
            with self.assertRaises(ValueError):
                c.execute(root, "python -m unittest fixture -v")

    def test_promoted_and_fallback_preserve_all_expanded_commands(self):
        old = ROOT / "tests/fixtures/gpkg_checkout_qualified_workflow.yml"
        expanded = ROOT / "tests/fixtures/gpkg_checkout_expanded_workflow.yml"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / c.WORKFLOW
            dest.parent.mkdir(parents=True)
            dest.write_bytes(old.read_bytes())
            previous = c.profile(root)
            self.assertEqual(previous[:2], (c.HISTORICAL_SHA256, (10, 1, 959)))
            dest.write_bytes(expanded.read_bytes())
            baseline = c.profile(root)
            self.assertEqual(baseline[:2], (c.EXPANDED_SHA256, (10, 1, 972)))
            self.assertEqual(previous[2][:4], baseline[2][:4])
            self.assertEqual(previous[2][4].split()[3:-1] + ["tests.test_lantmateriet_azure_anchor_census_tls"],
                             baseline[2][4].split()[3:-1])
            candidate = (ROOT / "tests/fixtures/gpkg_checkout_custody_workflow.yml").read_bytes()
            challenge_commands = baseline[2][:4] + [baseline[2][4].removesuffix(" -v") +
                " tests.test_lantmateriet_azure_anchor_census_owner -v"]
            retained_commands = challenge_commands[:4] + [challenge_commands[4].removesuffix(" -v") +
                " tests.test_lantmateriet_azure_anchor_census_retained -v"]
            current_commands = retained_commands[:4] + [retained_commands[4].removesuffix(" -v") +
                " tests.test_lantmateriet_azure_anchor_census_custody -v"]
            handoff_commands = current_commands[:4] + [current_commands[4].replace(
                " tests.test_property_first_offline ",
                " tests.test_property_first_offline tests.test_property_snapshot_handoff ")]
            match_commands = handoff_commands[:4] + [handoff_commands[4].replace(
                " tests.test_property_snapshot_handoff ",
                " tests.test_property_snapshot_handoff tests.test_property_snapshot_match ")]
            self.assertEqual(c.profile(ROOT), (c.ROUTE_BODEN_P0A_ZIP_SHA256, (10, 1, 1123), match_commands))
            p0a_raw = (ROOT / c.WORKFLOW).read_bytes().replace(
                b'# Boden P0a ZIP metadata fixture: 82 modules, 1123 main tests (+5).\n', b'')
            dest.write_bytes(p0a_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_BODEN_P0A_SHA256, (10, 1, 1118), match_commands))
            linked_raw = p0a_raw.replace(
                b'# Boden P0a capacity envelope: 82 modules, 1118 main tests (+7).\n', b'')
            dest.write_bytes(linked_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_LINKED_HISTORY_SHA256, (10, 1, 1111), match_commands))
            rebaseline_raw = linked_raw.replace(
                b'# Linked history rotation: 82 modules, 1111 main tests (+10).\n', b'')
            dest.write_bytes(rebaseline_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_REBASELINE_SHA256, (10, 1, 1101), match_commands))
            history_raw = rebaseline_raw.replace(
                b'# History rebaseline rehearsal: 82 modules, 1101 main tests (+10).\n', b'')
            dest.write_bytes(history_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_HISTORY_SHA256, (10, 1, 1091), match_commands))
            integrated_raw = history_raw.replace(
                b'# Snapshot history rehearsal: 82 modules, 1091 main tests (+10).\n', b'')
            dest.write_bytes(integrated_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_INTEGRATED_SHA256, (10, 1, 1081), match_commands))
            rotation_raw = integrated_raw.replace(
                b'# Integrated snapshot rotation: 82 modules, 1081 main tests (+10).\n', b'')
            dest.write_bytes(rotation_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_ROTATION_SHA256, (10, 1, 1071), match_commands))
            coverage_raw = rotation_raw.replace(
                b'# Snapshot rotation rehearsal: 82 modules, 1071 main tests (+11).\n', b'')
            dest.write_bytes(coverage_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_COVERAGE_SHA256, (10, 1, 1060), match_commands))
            neighbor_raw = coverage_raw.replace(
                b'# Snapshot coverage policy: 82 modules, 1060 main tests (+13).\n', b'')
            dest.write_bytes(neighbor_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_NEIGHBOR_SHA256, (10, 1, 1047), match_commands))
            match_raw = neighbor_raw.replace(
                b'# Snapshot neighbor membership: 82 modules, 1047 main tests (+10).\n', b'')
            dest.write_bytes(match_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_MATCH_SHA256, (10, 1, 1037), match_commands))
            handoff_raw = match_raw.replace(
                b'# Snapshot match: 82 modules, 1037 main tests (+11).\n', b'').replace(
                b'      - "scripts/property_snapshot_match.py"\n', b'').replace(
                b'      - "tests/test_property_snapshot_match.py"\n', b'').replace(
                b" tests.test_property_snapshot_match", b"")
            dest.write_bytes(handoff_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_HANDOFF_SHA256, (10, 1, 1026), handoff_commands))
            route_raw = handoff_raw.replace(
                b'# Snapshot handoff: 81 modules, 1026 main tests (+12).\n', b'').replace(
                b'      - "scripts/property_snapshot_handoff.py"\n', b'').replace(
                b'      - "tests/test_property_snapshot_handoff.py"\n', b'').replace(
                b" tests.test_property_snapshot_handoff", b"")
            dest.write_bytes(route_raw)
            self.assertEqual(c.profile(root), (c.ROUTE_WORKFLOW_SHA256, (10, 1, 1014), current_commands))
            previous_route = route_raw.replace(
                b"# Workload-only custody review: 80 modules, 1014 main tests (+7).\n", b"")
            dest.write_bytes(previous_route)
            self.assertEqual(c.profile(root), (c.ROUTE_1007_SHA256, (10, 1, 1007), current_commands))
            dest.write_bytes(candidate)
            self.assertEqual(c.profile(root), (c.WORKFLOW_SHA256, (10, 1, 1007), current_commands))
            dest.write_bytes(candidate.replace(b"inputs.checkout_mode || 'sparse'", b"inputs.checkout_mode || 'full'"))
            self.assertEqual(c.profile(root), (c.FALLBACK_SHA256, (10, 1, 1007), current_commands))
            prior_retained_candidate = candidate.replace(
                b'      - "scripts/lantmateriet_azure_anchor_census_custody.py"\n', b'').replace(
                b'      - "tests/test_lantmateriet_azure_anchor_census_custody.py"\n', b'').replace(
                b" tests.test_lantmateriet_azure_anchor_census_custody", b"")
            dest.write_bytes(prior_retained_candidate)
            self.assertEqual(c.profile(root), (c.RETAINED_SHA256, (10, 1, 999), retained_commands))
            dest.write_bytes(prior_retained_candidate.replace(b"inputs.checkout_mode || 'sparse'", b"inputs.checkout_mode || 'full'"))
            self.assertEqual(c.profile(root), (c.RETAINED_FALLBACK_SHA256, (10, 1, 999), retained_commands))
            prior_challenge_candidate = prior_retained_candidate.replace(
                b'      - "scripts/lantmateriet_azure_anchor_census_retained.py"\n', b'').replace(
                b'      - "tests/test_lantmateriet_azure_anchor_census_retained.py"\n', b'').replace(
                b" tests.test_lantmateriet_azure_anchor_census_retained", b"")
            dest.write_bytes(prior_challenge_candidate)
            self.assertEqual(c.profile(root), (c.CHALLENGE_SHA256, (10, 1, 989), challenge_commands))
            dest.write_bytes(prior_challenge_candidate.replace(b"inputs.checkout_mode || 'sparse'", b"inputs.checkout_mode || 'full'"))
            self.assertEqual(c.profile(root), (c.CHALLENGE_FALLBACK_SHA256, (10, 1, 989), challenge_commands))
            prior_owner_candidate = prior_challenge_candidate.replace(
                b"Run synthetic GeoPackage validator, geometry QA and owner challenge replay tests",
                b"Run synthetic GeoPackage validator and geometry QA tests")
            dest.write_bytes(prior_owner_candidate)
            self.assertEqual(c.profile(root), (c.OWNER_SHA256, (10, 1, 984), challenge_commands))
            dest.write_bytes(prior_owner_candidate.replace(b"inputs.checkout_mode || 'sparse'", b"inputs.checkout_mode || 'full'"))
            self.assertEqual(c.profile(root), (c.OWNER_FALLBACK_SHA256, (10, 1, 984), challenge_commands))
            previous_candidate = prior_owner_candidate.replace(
                b'      - "scripts/lantmateriet_azure_anchor_census_owner.py"\n', b'').replace(
                b'      - "tests/test_lantmateriet_azure_anchor_census_owner.py"\n', b'').replace(
                b" tests.test_lantmateriet_azure_anchor_census_owner", b"")
            dest.write_bytes(previous_candidate)
            self.assertEqual(c.profile(root), (c.PROMOTED_SHA256, baseline[1], baseline[2]))
            dest.write_bytes(previous_candidate.replace(b"inputs.checkout_mode || 'sparse'", b"inputs.checkout_mode || 'full'"))
            self.assertEqual(c.profile(root), (c.PROMOTED_FALLBACK_SHA256, baseline[1], baseline[2]))
            dest.write_bytes(candidate.replace(b" tests.test_lantmateriet_azure_anchor_census_owner", b""))
            with self.assertRaises(ValueError):
                c.profile(root)
            dest.write_bytes(candidate.replace(b"tests.test_lantmateriet_azure_anchor_census_tls ", b""))
            with self.assertRaises(ValueError):
                c.profile(root)

    def test_exact_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for (trial, mode), r in reports().items():
                p = root / f"gpkg-checkout-{mode}-{trial}"
                p.mkdir()
                (p / "report.json").write_text(json.dumps(r))
            self.assertEqual(c.read_reports(root), reports())
            (root / "unexpected").mkdir()
            with self.assertRaises(ValueError):
                c.read_reports(root)

    def test_workflow_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT / c.WORKFLOW).read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                c.commands(Path(tmp))

    def test_real_git_sparse_checkout_and_fixture_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()
            git("init", "-q")
            git("config", "user.email", "fixture@example.test")
            git("config", "user.name", "Fixture")
            for name in (*c.FIXTURES, "scripts/fixture.py", "data/national/a.bin",
                         "data/a.bin", "data/lantmateriet/extra.txt"):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(name)
            git("add", ".")
            git("commit", "-qm", "fixture")
            rev = git("rev-parse", "HEAD")
            full = c.census(root, "full", rev)
            git("sparse-checkout", "set", "--no-cone", "/*", "!/data/*", "/data/lantmateriet/")
            sparse = c.census(root, "sparse", rev)
            self.assertEqual(full["excluded_tracked"], 2)
            self.assertEqual(sparse["materialized"], full["tracked"] - 2)
            output = root / "guard.json"
            subprocess.run(["python", "-m", "scripts.ci_gpkg_checkout", "--root", str(root),
                            "--revision", rev, "--output", str(output),
                            "verify-checkout", "--mode", "sparse"], cwd=ROOT, check=True)
            self.assertEqual(json.loads(output.read_text()),
                             {"revision": rev, "mode": "sparse", "checkout": sparse})
            (root / c.FIXTURES[0]).write_text("wrong")
            with self.assertRaises(ValueError):
                c.census(root, "sparse", rev)

    def test_negative_control_restores_real_fixture_even_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / c.FIXTURES[0]
            p.parent.mkdir(parents=True)
            p.write_bytes(b"fixture")
            for code, output in ((1, f"FileNotFoundError {p.name}\nRan 1 test"),
                                 (1, "unrelated"), (0, "OK")):
                def absent(*args, **kwargs):
                    self.assertFalse(p.exists())
                    return subprocess.CompletedProcess([], code, stdout=output)
                with patch.object(c.subprocess, "run", side_effect=absent), \
                     patch.object(c, "execute", return_value=("test_one (fixture.Case.test_one) ... ok\nRan 1 test in 0.001s\nOK", 0.1)):
                    if "FileNotFoundError" in output:
                        self.assertTrue(c.negative(root))
                    else:
                        with self.assertRaises(ValueError):
                            c.negative(root)
                self.assertEqual(p.read_bytes(), b"fixture")
                self.assertFalse(p.with_name(p.name + ".ci-negative").exists())


if __name__ == "__main__":
    unittest.main()
