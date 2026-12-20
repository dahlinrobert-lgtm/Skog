import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import ci_sentinel_windows_benchmark as b

REV = "a" * 40


def reports():
    return {(n, i): {"revision": REV, "workflow_sha256": b.WORKFLOW_SHA256,
                     "runtime": ["3.12 fixture", "AMD64", "win", "fixture"],
                     "n": n, "i": i, "elapsed": 99.0,
                     "results": {str(j): {"identities": [
                         f"test_{k} (module{j}.Suite.test_{k})"
                         for k in range(b.PROFILE[j][1])], "seconds": 1.0}
                         for j in b.assignments(n)[i]}}
            for n, i in b.ROUTES}


class BenchmarkTests(unittest.TestCase):
    def test_exact_commands_and_assignments(self):
        raw = (Path(__file__).parent / "fixtures/sentinel_windows_promoted_workflow.yml").read_bytes()
        b.verify_workflow(raw)
        with self.assertRaises(ValueError):
            b.verify_workflow(raw + b"\n")
        for n in (1, 2, 4):
            groups = b.assignments(n)
            self.assertTrue(all(groups))
            self.assertEqual(sorted(j for g in groups for j in g), list(range(38)))
            self.assertTrue(all(g == sorted(g) for g in groups))
        self.assertEqual(sum(p[1] for p in b.PROFILE), 708)
        self.assertEqual(b.PROFILE[-1][:2], ("test_sentinel_reference_laser_ftps_native_candidate.py", 24))

    def test_repin_alone_cannot_drop_new_command(self):
        raw = (Path(__file__).parent / "fixtures/sentinel_windows_promoted_workflow.yml").read_bytes()
        command = f'        run: python -I -S -B -c "{b.TEMPLATE.format(pattern=b.PROFILE[-1][0], count=24)}"\n'.encode()
        self.assertEqual(raw.count(command), 1)
        changed = raw.replace(command, b"")
        with patch.object(b, "WORKFLOW_SHA256", hashlib.sha256(changed).hexdigest()):
            with self.assertRaisesRegex(ValueError, "Windows command mismatch"):
                b.verify_workflow(changed)

    def test_old_profile_report_missing_new_command_rejected(self):
        original = reports()
        last = str(len(b.PROFILE) - 1)
        for (n, i), report in original.items():
            report["results"].pop(last, None)
        with self.assertRaisesRegex(ValueError, "Wrong shard assignment"):
            b.compare(REV, original)

    def test_comparison_mutations(self):
        original = reports()
        self.assertEqual(b.compare(REV, original)["reported_passes"], 708)
        for key in ("revision", "workflow_sha256", "runtime", "elapsed", "n"):
            with self.subTest(key=key):
                r = copy.deepcopy(original)
                r[2, 0][key] = None
                with self.assertRaises(ValueError):
                    b.compare(REV, r)
        for mutation in ("missing", "extra", "identity", "duplicate", "count", "time"):
            with self.subTest(mutation=mutation):
                r = copy.deepcopy(original)
                g = r[2, 0]["results"]
                k = next(iter(g))
                if mutation == "missing":
                    del r[4, 3]
                elif mutation == "extra":
                    g["999"] = g[k]
                elif mutation == "identity":
                    g[k]["identities"][0] = "test_fake (fake.C.test_fake)"
                elif mutation == "duplicate":
                    g[k]["identities"][0] = g[k]["identities"][1]
                elif mutation == "count":
                    g[k]["identities"].pop()
                else:
                    g[k]["seconds"] = float("nan")
                with self.assertRaises(ValueError):
                    b.compare(REV, r)

    def test_real_subprocess_negative_control(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "tests"
            p.mkdir()
            t = p / "test_fixture.py"
            t.write_text("import sys, unittest\nclass Case(unittest.TestCase):\n"
                         " def test_flags(self):\n"
                         "  self.assertTrue(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode)\n",
                         encoding="utf-8")
            self.assertEqual(len(b.execute(t.name, 1, root)["identities"]), 1)
            with self.assertRaises(ValueError):
                b.execute(t.name, 2, root)
            t.write_text("import unittest\nclass Case(unittest.TestCase):\n"
                         " def test_failure(self): self.fail('fixture')\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                b.execute(t.name, 1, root)

    def test_artifact_file_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for (n, i), r in reports().items():
                p = root / f"sentinel-win-{n}-{i}" / "report.json"
                p.parent.mkdir()
                p.write_text(json.dumps(r), encoding="utf-8")
            self.assertEqual(b.load_reports(root), reports())
            (root / "unexpected.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                b.load_reports(root)

    def test_report_output_rejection(self):
        good = "test_a (m.C.test_a) ... ok\nRan 1 test in 0.001s\nOK\n"
        self.assertEqual(b.parse_output(good, 1), ["test_a (m.C.test_a)"])
        for bad in (good.replace("ok", "skipped"), good.replace("OK", "FAILED"),
                    good.replace("Ran 1", "Ran 2"), good + good):
            with self.assertRaises(ValueError):
                b.parse_output(bad, 1)


if __name__ == "__main__":
    unittest.main()
