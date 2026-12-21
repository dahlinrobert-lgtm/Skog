"""Regression fixtures for the experimental comparator (no network)."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import ci_project_manager_benchmark as c

ROOT = Path(__file__).resolve().parents[1]


def steps():
    result = []
    for cmd in c.JS:
        result.append(dict(command=cmd, exit_code=0, log=""))
    for cmd, count in zip(c.baseline.COMMANDS, c.baseline.COUNTS):
        log = "".join(f"test_{i} (fixture.Case.test_{i}) ... ok\n" for i in range(count))
        log += f"\n{'-'*70}\nRan {count} tests in 0.001s\n\nOK\n"
        result.append(dict(command=cmd, exit_code=0, log=log))
    return result


def reports():
    runtime = dict(python="3.12.16", system="Linux", machine="x86_64", image_os="fixture",
                   image_version="fixture", git="git version fixture", node="v24.0.0", sqlite="3.0")
    return {(t, m): dict(trial=t, mode=m, revision="fixture", workflow_sha256=c.verify_workflow(ROOT),
                        negative_control=True, steps=steps(), runtime=runtime.copy(),
                        checkout_seconds=10 if m == "full" else 2,
                        checkout=dict(tracked=3, data_tracked=1, materialized=3 if m=="full" else 2,
                                      data_materialized=1 if m=="full" else 0, bytes=100 if m=="full" else 10))
            for t, m in c.KEYS}


def fixture_digest():
    suites = tuple(c.baseline.parse_transcript(s["log"], (n,))[0]
                   for s, n in zip(steps()[2:], c.baseline.COUNTS))
    return c.baseline.identity_digest(suites)


class EvidenceTests(unittest.TestCase):
    def test_pinned_workflow(self):
        self.assertEqual(c.verify_workflow(ROOT), c.PROMOTED_WORKFLOW_SHA256)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT/c.WORKFLOW).read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                c.verify_workflow(Path(d))

    def test_manual_full_and_versioned_rollback(self):
        raw = (ROOT/c.WORKFLOW).read_text()
        self.assertIn("github.event_name == 'workflow_dispatch' && 'full' || 'sparse'", raw)
        self.assertIn("!/data/", raw)
        self.assertIn("verify-checkout --mode", raw)
        self.assertEqual(raw.count("persist-credentials: false"), 2)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text(raw.replace("&& 'full' || 'sparse'", "&& 'full' || 'full'"))
            self.assertEqual(c.verify_workflow(Path(d)), c.FALLBACK_WORKFLOW_SHA256)

    def test_real_baseline_rejects_replaced_identities(self):
        with self.assertRaisesRegex(ValueError, "exact ordered identities"):
            c.verify_steps(steps())

    def test_strict_step_evidence(self):
        with patch.object(c.baseline, "BASELINE_SHA256", fixture_digest()):
            c.verify_steps(steps())
            for index, field, value in ((0,"log","unexpected"), (1,"exit_code",True),
                                         (2,"exit_code",1), (3,"command","other"),
                                         (2,"log",steps()[2]["log"].replace("test_1","test_z"))):
                bad = steps()
                bad[index][field] = value
                with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                    c.verify_steps(bad)
            with self.assertRaises(ValueError):
                c.verify_steps(steps()[:-1])

    def test_comparator_and_provenance(self):
        with patch.object(c.baseline, "BASELINE_SHA256", fixture_digest()):
            out = c.compare(reports(), ROOT, "fixture")
            self.assertTrue(out["ordered_parity"])
            self.assertTrue(out["sparse_faster_in_both"])
            self.assertEqual(out["reported_passes"], 220)
            for field, value in (("revision","other"), ("trial",True), ("mode","full"),
                                 ("negative_control",False), ("workflow_sha256","other"),
                                 ("checkout_seconds",float("nan")), ("runtime",{}),
                                 ("steps",steps()[:-1])):
                r = reports()
                r[(2,"sparse")][field] = value
                with self.subTest(field=field), self.assertRaises(ValueError):
                    c.compare(r,ROOT,"fixture")

    def test_census_and_missing_cohort(self):
        with patch.object(c.baseline, "BASELINE_SHA256", fixture_digest()):
            for trial in (1, 2):
                r = reports()
                r[(trial,"sparse")]["checkout"]["data_materialized"] = 1
                with self.assertRaises(ValueError):
                    c.compare(r, ROOT, "fixture")
            r = reports()
            del r[(1,"full")]
            with self.assertRaises(ValueError):
                c.compare(r, ROOT, "fixture")

    def test_speed_is_observation_not_parity(self):
        with patch.object(c.baseline, "BASELINE_SHA256", fixture_digest()):
            r = reports()
            r[(2,"sparse")]["checkout_seconds"] = 12
            out = c.compare(r, ROOT, "fixture")
            self.assertTrue(out["ordered_parity"])
            self.assertFalse(out["sparse_faster_in_both"])

    def test_artifact_exact_set(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for (t,m), r in reports().items():
                q = p/f"project-manager-checkout-{m}-{t}"
                q.mkdir()
                (q/"report.json").write_text(json.dumps(r))
            self.assertEqual(len(c.read_reports(p)), 4)
            (p/"extra").mkdir()
            with self.assertRaises(ValueError):
                c.read_reports(p)
