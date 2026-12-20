"""Regression tests for the isolated transport checkout experiment."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

from scripts import ci_property_checkout as c


def reports():
    result = {}
    for trial in (1, 2):
        for mode in ("full", "sparse"):
            result[trial, mode] = {
                "trial": trial, "mode": mode, "revision": "rev",
                "workflow_sha256": c.WORKFLOW_SHA256, "negative_control": True,
                "runtime": {"python": "3.12.16"}, "checkout_seconds": 10 if mode == "full" else 1,
                "checkout": {"tracked": 3, "materialized": 3 if mode == "full" else 2,
                             "data_tracked": 1, "data_materialized": int(mode == "full"),
                             "bytes": 100 if mode == "full" else 10},
                "steps": [{"command": command, "results": [[f"test_{i}", "pass"] for i in range(count)],
                           "seconds": 0.1} for command, count in zip(c.COMMANDS, c.EXPECTED_COUNTS)],
            }
    return result


class PropertyCheckoutTests(unittest.TestCase):
    def test_comparison_and_failure_mutations(self):
        with patch.object(c, "commands", return_value=list(c.COMMANDS)), \
                patch.object(c, "workflow_digest", return_value=c.WORKFLOW_SHA256):
            good = reports()
            result = c.compare(good, Path("."), "rev")
            self.assertTrue(result["reported_parity_all_four"])
            self.assertEqual([x["reported_passes"] for x in result["trials"]], [53, 53])
            for mutation in ("count", "identity", "revision", "runtime", "negative", "missing", "route", "hash"):
                bad = copy.deepcopy(good)
                report = bad[2, "sparse"]
                if mutation == "count":
                    report["steps"][0]["results"].pop()
                elif mutation == "identity":
                    report["steps"][0]["results"][0][0] = "different"
                elif mutation == "revision":
                    report["revision"] = "wrong"
                elif mutation == "runtime":
                    report["runtime"] = {"python": "3.13"}
                elif mutation == "negative":
                    report["negative_control"] = False
                elif mutation == "missing":
                    del bad[2, "sparse"]
                elif mutation == "route":
                    report["checkout"]["data_materialized"] = 1
                else:
                    report["workflow_sha256"] = "wrong"
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    c.compare(bad, Path("."), "rev")

    def test_promoted_and_explicit_full_workflows_preserve_commands(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(c.commands(root), list(c.COMMANDS))
        raw = (root / c.WORKFLOW).read_bytes()
        fallback = raw.replace(b"PROPERTY_CHECKOUT_MODE: sparse", b"PROPERTY_CHECKOUT_MODE: full")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes(fallback)
            self.assertEqual(c.workflow_digest(Path(tmp)), c.FALLBACK_WORKFLOW_SHA256)
            self.assertEqual(c.commands(Path(tmp)), list(c.COMMANDS))

    def test_report_workflow_binding(self):
        with patch.object(c, "commands", return_value=list(c.COMMANDS)), \
                patch.object(c, "workflow_digest", return_value=c.PROMOTED_WORKFLOW_SHA256):
            old = reports()
            with self.assertRaises(ValueError):
                c.compare(old, Path("."), "rev")
            for report in old.values():
                report["workflow_sha256"] = c.PROMOTED_WORKFLOW_SHA256
            self.assertTrue(c.compare(old, Path("."), "rev")["reported_parity_all_four"])

    def test_artifacts_exact_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for (trial, mode), report in reports().items():
                directory = root / f"property-checkout-{mode}-{trial}"
                directory.mkdir()
                (directory / "report.json").write_text(json.dumps(report))
            self.assertEqual(c.read_reports(root), reports())
            (root / "unexpected").mkdir()
            with self.assertRaises(ValueError):
                c.read_reports(root)

    def test_workflow_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text("changed")
            with self.assertRaises(ValueError):
                c.commands(Path(tmp))

    def test_negative_control_restoration_on_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "scripts/private_property_synthetic_transport.py"
            p.parent.mkdir()
            p.write_bytes(b"fixture")
            for status, output in (
                (1, "ModuleNotFoundError: No module named 'scripts.private_property_synthetic_transport'"),
                (0, "OK"),
                (1, "unrelated failure"),
            ):
                def absent(*args, **kwargs):
                    self.assertFalse(p.exists())
                    return CompletedProcess([], status, stdout=output)
                with patch.object(c.subprocess, "run", side_effect=absent):
                    if status == 1 and output.startswith("ModuleNotFoundError"):
                        self.assertTrue(c.negative_control(root))
                    else:
                        with self.assertRaises(ValueError):
                            c.negative_control(root)
                self.assertEqual(p.read_bytes(), b"fixture")
                self.assertFalse(p.with_suffix(".py.ci-negative").exists())


if __name__ == "__main__":
    unittest.main()
