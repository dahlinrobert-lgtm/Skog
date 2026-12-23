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
        self.assertIn(c.verify_workflow(ROOT), (c.INVENTORY_PINNED_WORKFLOW_SHA256, c.INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_bytes((ROOT/c.WORKFLOW).read_bytes()+b"\n")
            with self.assertRaises(ValueError):
                c.verify_workflow(Path(d))

    def test_manual_full_and_versioned_rollback(self):
        raw = (ROOT/c.WORKFLOW).read_text()
        self.assertTrue(any(f"github.event_name == 'workflow_dispatch' && 'full' || '{mode}'" in raw
                            for mode in ('sparse', 'full')))
        self.assertIn("!/data/", raw)
        self.assertIn("verify-checkout --mode", raw)
        self.assertEqual(raw.count("persist-credentials: false"), 3)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/c.WORKFLOW
            p.parent.mkdir(parents=True)
            p.write_text(raw.replace("&& 'full' || 'sparse'", "&& 'full' || 'full'"))
            self.assertEqual(c.verify_workflow(Path(d)), c.INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256)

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

    def test_pinned_and_historical_digest_pairs_keep_inventory_contract(self):
        raw = (ROOT / c.WORKFLOW).read_bytes()
        sparse = raw.replace(b"&& 'full' || 'full'", b"&& 'full' || 'sparse'")
        full = sparse.replace(b"&& 'full' || 'sparse'", b"&& 'full' || 'full'")
        tests, separator, inventory = sparse.partition(b"  inventory:")
        self.assertTrue(separator)
        checkout = b"actions/checkout@11d5960a326750d5838078e36cf38b85af677262"
        setup = b"actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065"
        upload = b"actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
        for pin in (checkout, setup, upload):
            self.assertEqual(inventory.count(pin), 1)
        self.assertEqual(inventory.count(b"persist-credentials: false"), 1)
        old_inventory = inventory.replace(
            checkout + b"\n        with:\n          persist-credentials: false", b"actions/checkout@v4"
        ).replace(setup, b"actions/setup-python@v5").replace(upload, b"actions/upload-artifact@v4")
        pinned_sparse = tests + separator + old_inventory
        pinned_full = pinned_sparse.replace(b"&& 'full' || 'sparse'", b"&& 'full' || 'full'")
        pairs = (
            (b"actions/checkout@11d5960a326750d5838078e36cf38b85af677262", b"actions/checkout@v4", 2),
            (b"actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065", b"actions/setup-python@v5", 1),
        )
        for pinned, original, count in pairs:
            self.assertEqual(tests.count(b"uses: " + pinned), count)
            self.assertNotIn(pinned, old_inventory)
            tests = tests.replace(b"uses: " + pinned, b"uses: " + original)
        legacy_sparse = tests + separator + old_inventory
        legacy_full = legacy_sparse.replace(b"&& 'full' || 'sparse'", b"&& 'full' || 'full'")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for variant, digest in (
                (sparse, c.INVENTORY_PINNED_WORKFLOW_SHA256),
                (full, c.INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256),
                (pinned_sparse, c.PINNED_WORKFLOW_SHA256),
                (pinned_full, c.PINNED_FALLBACK_WORKFLOW_SHA256),
                (legacy_sparse, c.PROMOTED_WORKFLOW_SHA256),
                (legacy_full, c.FALLBACK_WORKFLOW_SHA256),
            ):
                with self.subTest(digest=digest):
                    self.assertEqual(variant.partition(separator)[2],
                                     inventory if variant in (sparse, full) else old_inventory)
                    p.write_bytes(variant)
                    self.assertEqual(c.verify_workflow(Path(d)), digest)

    def test_pinned_workflow_rejects_out_of_contract_drift(self):
        raw = (ROOT / c.WORKFLOW).read_bytes().replace(
            b"&& 'full' || 'full'", b"&& 'full' || 'sparse'"
        )
        tests, marker, inventory = raw.partition(b"  inventory:")
        self.assertTrue(marker)
        mutants = (
            raw + b"\n# unrelated drift\n",
            raw.replace(b"uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
                        b"uses: actions/checkout@v4", 1),
            raw.replace(b"persist-credentials: false", b"persist-credentials: true", 1),
            raw.replace(b'python-version: "3.12"', b'python-version: "3.13"', 1),
            raw.replace(b"contents: read", b"contents: write", 1),
            raw.replace(b"&& 'full' || 'sparse'", b"&& 'full' || 'unexpected'", 1),
            raw.replace(b"if: github.event_name == 'workflow_dispatch'",
                        b"if: github.event_name == 'push'", 1),
            raw.replace(b"retention-days: 14", b"retention-days: 15", 1),
            tests + marker + inventory.replace(b"persist-credentials: false", b"persist-credentials: true", 1),
            tests + marker + inventory.replace(b"actions/checkout@11d5960a326750d5838078e36cf38b85af677262",
                                                 b"actions/checkout@v4", 1),
            tests + marker + inventory.replace(b"actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065",
                                                 b"actions/setup-python@v5", 1),
            raw.replace(b"actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
                        b"actions/upload-artifact@v4", 1),
            raw.replace(b"GITHUB_TOKEN: ${{ github.token }}", b"GITHUB_TOKEN: unexpected", 1),
            raw.replace(b"needs: tests", b"needs: unexpected", 1),
            raw.replace(b"path: project-manager-output/", b"path: unexpected/", 1),
        )
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / c.WORKFLOW
            p.parent.mkdir(parents=True)
            for i, mutant in enumerate(mutants):
                with self.subTest(mutation=i):
                    self.assertNotEqual(mutant, raw)
                    p.write_bytes(mutant)
                    with self.assertRaises(ValueError):
                        c.verify_workflow(Path(d))

    def test_reports_require_exact_pinned_workflow_digest(self):
        current = c.verify_workflow(ROOT)
        other = (c.INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256
                 if current == c.INVENTORY_PINNED_WORKFLOW_SHA256
                 else c.INVENTORY_PINNED_WORKFLOW_SHA256)
        with patch.object(c.baseline, "BASELINE_SHA256", fixture_digest()):
            self.assertTrue(c.compare(reports(), ROOT, "fixture")["ordered_parity"])
            for digest in (c.WORKFLOW_SHA256, c.PROMOTED_WORKFLOW_SHA256, c.FALLBACK_WORKFLOW_SHA256,
                           c.PINNED_WORKFLOW_SHA256, c.PINNED_FALLBACK_WORKFLOW_SHA256, other):
                with self.subTest(digest=digest):
                    r = reports()
                    for report in r.values():
                        report["workflow_sha256"] = digest
                    with self.assertRaises(ValueError):
                        c.compare(r, ROOT, "fixture")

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
