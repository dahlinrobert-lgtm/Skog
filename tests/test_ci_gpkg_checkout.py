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
    commands = c.commands(ROOT)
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
                    n = c.COUNTS[(1, 2, 4).index(i)]
                    step["identities"] = [f"test_{x} (fixture.Case.test_{x})" for x in range(n)]
                steps.append(step)
            result[trial, mode] = dict(revision=REV, workflow_sha256=c.WORKFLOW_SHA256,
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
