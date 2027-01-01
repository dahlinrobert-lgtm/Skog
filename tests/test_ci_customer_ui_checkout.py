"""Regression for experimental UI checkout comparison, no external data."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

from scripts import ci_customer_ui_checkout as c


def tap(names):
    n = len(names)
    return "\n".join([*(f"ok {i} - {name}" for i, name in enumerate(names, 1)),
                       f"# tests {n}", f"# pass {n}", "# fail 0", "# cancelled 0",
                       "# skipped 0", "# todo 0"])


class ReportTests(unittest.TestCase):
    def test_node_preserves_identity_and_multiplicity(self):
        self.assertEqual(c.parse_node(tap(["repeat", "repeat", "other"])),
                         [["repeat", "pass"], ["repeat", "pass"], ["other", "pass"]])

    def test_node_rejects_bad_evidence(self):
        good = tap(["a", "b"])
        for bad in (good.replace("ok 2", "not ok 2"), good.replace("ok 2", "ok 3"),
                    good.replace("ok 2 - b\n", ""), good.replace("# skipped 0", "# skipped 1"),
                    good.replace(" - b", " - b # SKIP"), good + "\n# pass 2",
                    "", "ok 1 - a", good.replace("# tests 2", "# tests 3")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse_node(bad)

    def test_python_preserves_reported_identity(self):
        good = "test_a (pkg.C.test_a) ... ok\ntest_b (pkg.C.test_b) ... ok\nRan 2 tests in 0.01s\nOK\n"
        self.assertEqual(c.parse_python(good), [["test_a (pkg.C.test_a)", "pass"],
                                                ["test_b (pkg.C.test_b)", "pass"]])
        for bad in (good.replace("... ok", "... FAIL"), good.replace("Ran 2", "Ran 3"),
                    good.replace("OK\n", "OK (skipped=1)\n"),
                    good.replace("test_b (pkg.C.test_b) ... ok\n", ""),
                    good + "OK\n", ""):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.parse_python(bad)

    def report(self, mode):
        return {"mode": mode, "revision": "rev", "workflow_sha256": c.WORKFLOW_SHA256,
                "negative_control": True, "runtime": {"node": "22"},
                "checkout": {"tracked": 3, "materialized": 3 if mode=="full" else 2,
                             "data_tracked": 1, "data_materialized": int(mode=="full"),
                             "bytes": 100 if mode=="full" else 10},
                "steps": [{"command": "node example", "results": [["test", "pass"]], "seconds": 1}]}

    def test_comparison_success_and_mutations(self):
        full, sparse = self.report("full"), self.report("sparse")
        self.assertEqual(c.compare(full, sparse, ["node example"], "rev")["reported_passes"], 1)
        for key, value in (("revision", "other"), ("negative_control", False), ("mode", "full"),
                           ("runtime", {"node": "24"}), ("workflow_sha256", "wrong"),
                           ("steps", [])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                c.compare(full, dict(sparse, **{key: value}), ["node example"], "rev")
        for mutation in ("identity", "missing", "extra", "failed", "materialization"):
            bad = copy.deepcopy(sparse)
            if mutation == "identity":
                bad["steps"][0]["results"][0][0] = "different"
            elif mutation == "missing":
                bad["steps"][0]["results"] = []
            elif mutation == "extra":
                bad["steps"][0]["results"].append(["test", "pass"])
            elif mutation == "failed":
                bad["steps"][0]["results"][0][1] = "failure"
            else:
                bad["checkout"]["data_materialized"] = 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                c.compare(full, bad, ["node example"], "rev")

    def test_real_git_sparse_checkout_only_excludes_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                subprocess.run(["git", *args], cwd=root, check=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            git("init", "-q")
            for name in ("data/bulk.txt", "docs/evidence.json", ".github/workflows/test.yml",
                         "supabase/functions/test.mjs", "root.txt"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
            git("add", ".")
            git("-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                "commit", "-qm", "fixture")
            revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
            self.assertEqual(c.verify_checkout(root, "full", revision)["data_materialized"], 1)
            for label, mode, rev in (("bad_mode", "bad", revision),
                                     ("wrong_revision", "full", "wrong"),
                                     ("sparse_claim_on_full", "sparse", revision)):
                with self.subTest(case=label), self.assertRaises(ValueError):
                    c.verify_checkout(root, mode, rev)
            git("sparse-checkout", "set", "--no-cone", "/*", "!/data/")
            report = c.verify_checkout(root, "sparse", revision)
            self.assertEqual(report["materialized"], 4)
            self.assertEqual(report["data_materialized"], 0)
            with self.assertRaises(ValueError):
                c.verify_checkout(root, "full", revision)
            git("sparse-checkout", "disable")
            self.assertEqual(c.verify_checkout(root, "full", revision)["materialized"], 5)
            git("sparse-checkout", "set", "--no-cone", "/*", "!/data/")
            (root / "docs/evidence.json").unlink()
            with self.assertRaises(ValueError):
                c.verify_checkout(root, "sparse", revision)

    def paired_reports(self):
        return {(trial, mode): dict(self.report(mode), trial=trial,
                                   checkout_seconds=50 if mode == "full" else 4)
                for trial in (1, 2) for mode in ("full", "sparse")}

    def test_two_trials_require_exact_all_four_outcomes(self):
        reports = self.paired_reports()
        result = c.compare_trials(reports, ["node example"], "rev")
        self.assertTrue(result["reported_parity_all_four"])
        self.assertTrue(result["sparse_faster_in_both"])
        self.assertEqual([x["checkout_saved_seconds"] for x in result["trials"]], [46, 46])
        reports[(2, "sparse")]["checkout_seconds"] = 60
        self.assertFalse(c.compare_trials(reports, ["node example"], "rev")["sparse_faster_in_both"])
        # Timing regression remains visible; it is not falsely marked a parity failure.
        for change in ("missing", "extra", "trial", "timing", "runtime", "outcome", "census", "mode"):
            bad = self.paired_reports()
            if change == "missing":
                del bad[(2, "sparse")]
            elif change == "extra":
                bad[(3, "full")] = self.report("full")
            elif change == "trial":
                bad[(2, "sparse")]["trial"] = 1
            elif change == "timing":
                bad[(2, "sparse")]["checkout_seconds"] = float("nan")
            elif change == "runtime":
                bad[(2, "full")]["runtime"] = {"node": "24"}
                bad[(2, "sparse")]["runtime"] = {"node": "24"}
            elif change == "outcome":
                for mode in ("full", "sparse"):
                    bad[(2, mode)]["steps"][0]["results"][0][0] = "changed"
            elif change == "census":
                bad[(2, "sparse")]["checkout"]["bytes"] = 11
            else:
                bad[(2, "sparse")]["mode"] = "full"
            with self.subTest(change=change), self.assertRaises(ValueError):
                c.compare_trials(bad, ["node example"], "rev")

    def test_invalid_checkout_measurements(self):
        for value in (None, True, 0, -1, "1", float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                c.checkout_measurement(value)

    def test_trial_artifacts_require_exact_set_and_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reports = self.paired_reports()
            for (trial, mode), report in reports.items():
                target = root / f"customer-ui-checkout-{mode}-{trial}"
                target.mkdir()
                (target / "report.json").write_text(json.dumps(report))
            self.assertEqual(c.read_trial_reports(root), reports)
            extra = root / "unexpected"
            extra.mkdir()
            with self.assertRaises(ValueError):
                c.read_trial_reports(root)
            extra.rmdir()
            (root / "customer-ui-checkout-full-1" / "extra.json").write_text("{}")
            with self.assertRaises(ValueError):
                c.read_trial_reports(root)

    def test_current_workflow_preserves_frozen_test_sequence(self):
        root = Path(__file__).resolve().parents[1]
        commands = c.commands(root)
        self.assertEqual(len(commands), 25)
        self.assertEqual(commands[-1], c.Q0_COMMAND)
        self.assertEqual(hashlib.sha256(json.dumps(commands[:-1], separators=(",", ":")).encode()).hexdigest(),
                         "37b309d8cb575b6da607ddc39aaac07c1a47cdde311e959c2438a1ecef247333")
        self.assertEqual(hashlib.sha256(json.dumps(commands, separators=(",", ":")).encode()).hexdigest(),
                         "bb5c2f6d08fdb4c64c87ba560ba9354646fdd7b96d4ea79e44f7e34f5b5d84a1")

    def test_explicit_full_fallback_preserves_frozen_test_sequence(self):
        root = Path(__file__).resolve().parents[1]
        raw = (root / c.WORKFLOW).read_bytes()
        fallback = raw.replace(b"UI_CHECKOUT_MODE: sparse", b"UI_CHECKOUT_MODE: full")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes(fallback)
            self.assertEqual(c.workflow_digest(Path(tmp)), c.Q0_FALLBACK_WORKFLOW_SHA256)
            self.assertEqual(c.commands(Path(tmp)), c.commands(root))

    def test_promotion_binding_does_not_accept_historical_reports(self):
        reports = self.paired_reports()
        with self.assertRaises(ValueError):
            c.compare_trials(reports, ["node example"], "rev", c.PROMOTED_WORKFLOW_SHA256)
        for report in reports.values():
            report["workflow_sha256"] = c.PROMOTED_WORKFLOW_SHA256
        self.assertTrue(c.compare_trials(reports, ["node example"], "rev",
                                         c.PROMOTED_WORKFLOW_SHA256)["reported_parity_all_four"])
        with self.assertRaises(ValueError):
            c.compare_trials(reports, ["node example"], "rev")

    def test_pinned_and_historical_full_sparse_pairs_preserve_commands(self):
        root = Path(__file__).resolve().parents[1]
        raw = (root / c.WORKFLOW).read_bytes()
        q0_block = (b"\n      - name: Check PM-035 static symbol source and recognition contracts (no browser)\n"
                    b"        working-directory: " + c.Q0_DIRECTORY.encode() + b"\n"
                    b"        run: " + c.Q0_COMMAND.encode() + b"\n")
        self.assertTrue(raw.endswith(q0_block))
        sparse = raw[:-len(q0_block)].replace(b"UI_CHECKOUT_MODE: full", b"UI_CHECKOUT_MODE: sparse")
        full = sparse.replace(b"UI_CHECKOUT_MODE: sparse", b"UI_CHECKOUT_MODE: full")
        self.assertEqual(sparse.count(b"uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262"), 2)
        self.assertEqual(sparse.count(b"uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020"), 1)
        legacy_sparse = sparse.replace(
            b"uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262", b"uses: actions/checkout@v4"
        ).replace(
            b"uses: actions/setup-node@49933ea5288caeca8642d1e84afbd3f7d6820020", b"uses: actions/setup-node@v4"
        )
        legacy_full = legacy_sparse.replace(b"UI_CHECKOUT_MODE: sparse", b"UI_CHECKOUT_MODE: full")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for variant, digest in (
                (sparse, c.PINNED_WORKFLOW_SHA256),
                (full, c.PINNED_FALLBACK_WORKFLOW_SHA256),
                (legacy_sparse, c.PROMOTED_WORKFLOW_SHA256),
                (legacy_full, c.FALLBACK_WORKFLOW_SHA256),
            ):
                with self.subTest(digest=digest):
                    p.write_bytes(variant)
                    self.assertEqual(c.workflow_digest(Path(tmp)), digest)
                    self.assertEqual(c.commands(Path(tmp)), c.commands(root)[:-1])

    def test_q0_exact_working_directory_in_benchmark(self):
        root = Path("/fixture-root")
        out = "test_a (pkg.C.test_a) ... ok\nRan 1 test in 0.01s\nOK\n"
        with patch.object(c.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout=out)) as run:
            self.assertEqual(c.execute(c.Q0_COMMAND, root), [["test_a (pkg.C.test_a)", "pass"]])
            self.assertEqual(run.call_args.kwargs["cwd"], root / c.Q0_DIRECTORY)
            self.assertEqual(run.call_args.args[0][-1], c.Q0_COMMAND)
            c.execute("python3 -B -m unittest -v test_other", root)
            self.assertEqual(run.call_args.kwargs["cwd"], root)

    def test_pinned_workflow_rejects_out_of_contract_drift(self):
        root = Path(__file__).resolve().parents[1]
        raw = (root / c.WORKFLOW).read_bytes().replace(
            b"UI_CHECKOUT_MODE: full", b"UI_CHECKOUT_MODE: sparse"
        )
        mutants = (
            raw + b"\n# unrelated drift\n",
            raw.replace(b"uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
                        b"uses: actions/checkout@v4", 1),
            raw.replace(b"persist-credentials: false", b"persist-credentials: true", 1),
            raw.replace(b'node-version: "22"', b'node-version: "20"', 1),
            raw.replace(b"contents: read", b"contents: write", 1),
            raw.replace(b"UI_CHECKOUT_MODE: sparse", b"UI_CHECKOUT_MODE: unknown", 1),
            raw.replace(c.Q0_DIRECTORY.encode(), b"skogskoll/tests", 1),
            raw.replace(c.Q0_COMMAND.encode(), b"python3 -B -m unittest -v test_fixture", 1),
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for i, mutant in enumerate(mutants):
                with self.subTest(mutation=i):
                    self.assertNotEqual(mutant, raw)
                    p.write_bytes(mutant)
                    with self.assertRaises(ValueError):
                        c.commands(Path(tmp))

    def test_pinned_benchmark_binding_rejects_other_digest_reports(self):
        reports = self.paired_reports()
        for digest in (c.PROMOTED_WORKFLOW_SHA256, c.PINNED_WORKFLOW_SHA256, c.Q0_WORKFLOW_SHA256):
            for report in reports.values():
                report["workflow_sha256"] = digest
            if digest == c.Q0_WORKFLOW_SHA256:
                self.assertTrue(c.compare_trials(reports, ["node example"], "rev", digest)["reported_parity_all_four"])
                with self.assertRaises(ValueError):
                    c.compare_trials(reports, ["node example"], "rev", c.PINNED_WORKFLOW_SHA256)
            elif digest == c.PINNED_WORKFLOW_SHA256:
                self.assertTrue(c.compare_trials(
                    reports, ["node example"], "rev", digest
                )["reported_parity_all_four"])
                with self.assertRaises(ValueError):
                    c.compare_trials(reports, ["node example"], "rev", c.PROMOTED_WORKFLOW_SHA256)
            else:
                with self.assertRaises(ValueError):
                    c.compare_trials(reports, ["node example"], "rev", c.PINNED_WORKFLOW_SHA256)

    def test_workflow_drift_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text("changed")
            with self.assertRaises(ValueError):
                c.commands(Path(tmp))


if __name__ == "__main__":
    unittest.main()
