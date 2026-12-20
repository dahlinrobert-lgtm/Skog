"""Regression for experimental UI checkout comparison, no external data."""
import copy
from pathlib import Path
import tempfile
import subprocess
import unittest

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
            self.assertEqual(c.census(root, "full")["data_materialized"], 1)
            git("sparse-checkout", "set", "--no-cone", "/*", "!/data/")
            report = c.census(root, "sparse")
            self.assertEqual(report["materialized"], 4)
            self.assertEqual(report["data_materialized"], 0)
            (root / "docs/evidence.json").unlink()
            with self.assertRaises(ValueError):
                c.census(root, "sparse")

    def test_workflow_drift_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text("changed")
            with self.assertRaises(ValueError):
                c.commands(Path(tmp))


if __name__ == "__main__":
    unittest.main()
