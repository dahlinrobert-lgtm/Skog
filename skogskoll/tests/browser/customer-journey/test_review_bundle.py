"""Pure local synthetic checks; no Playwright, runtime acquisition or browser launch."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from review_bundle import HERE, PATHS, review_bundle, validate_manifest

ROOT = HERE.parents[3]
MANIFEST = json.loads((HERE / "reviewed_asset_manifest.json").read_text())


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name)
        for rel in PATHS:
            dest = self.stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dest)

    def verify(self, manifest=MANIFEST):
        report = review_bundle(self.stage, manifest)
        self.assertEqual(report["status"], "hold")
        self.assertIs(report["execution_authorized"], False)
        return report

    def test_exact_fifteen_files(self):
        report = self.verify()
        self.assertEqual(report["asset_status"], "verified")
        self.assertEqual(report["verified_files"], 15)

    def test_missing_and_extra(self):
        extra = self.stage / "extra"
        extra.mkdir()
        self.assertEqual(self.verify()["reason"], "bundle_scope_mismatch")
        extra.rmdir()
        (self.stage / PATHS[0]).unlink()
        self.assertEqual(self.verify()["reason"], "bundle_scope_mismatch")

    def test_modified_same_size_and_truncated(self):
        p = self.stage / PATHS[0]
        original = p.read_bytes()
        p.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        self.assertEqual(self.verify()["reason"], "file_digest_mismatch")
        p.write_bytes(original[:-1])
        self.assertEqual(self.verify()["reason"], "file_type_or_size_mismatch")

    def test_symlink_and_hardlink_rejected(self):
        p = self.stage / PATHS[0]
        p.unlink()
        p.symlink_to(ROOT / PATHS[0])
        self.assertEqual(self.verify()["reason"], "bundle_scope_mismatch")
        p.unlink()
        p.hardlink_to(self.stage / PATHS[1])
        self.assertEqual(self.verify()["reason"], "file_type_or_size_mismatch")

    def test_manifest_mutations(self):
        for change in (
            lambda m: m.update(source_revision="0" * 40),
            lambda m: m["entries"].pop(),
            lambda m: m["entries"].append(copy.deepcopy(m["entries"][0])),
            lambda m: m["entries"][0].update(path="../escape"),
            lambda m: m["entries"][0].update(bytes=True),
            lambda m: m["entries"][0].update(bytes=65537),
            lambda m: m["entries"][0].update(sha256="invalid"),
            lambda m: m.update(execution_authorized=True),
        ):
            with self.subTest(change=change):
                mutated = copy.deepcopy(MANIFEST)
                change(mutated)
                self.assertFalse(validate_manifest(mutated))
                self.assertEqual(self.verify(mutated)["reason"], "invalid_manifest")

    def test_wrong_expected_hash(self):
        bad = copy.deepcopy(MANIFEST)
        bad["entries"][0]["sha256"] = "0" * 64
        self.assertEqual(self.verify(bad)["reason"], "file_digest_mismatch")

    def test_harness_allowlist_matches_manifest(self):
        import runpy
        harness = runpy.run_path(str(ROOT / PATHS[-1]))
        self.assertEqual(list(harness['ASSETS']), list(PATHS[:-1]))

    def test_plan_is_inert(self):
        plan = json.loads((HERE / "runtime_review_plan.json").read_text())
        import hashlib
        self.assertEqual(plan["asset_manifest_sha256"], hashlib.sha256((HERE / "reviewed_asset_manifest.json").read_bytes()).hexdigest())
        self.assertIs(plan["execution_authorized"], False)
        self.assertIs(plan["acquisition_authorized"], False)
        self.assertEqual((plan["cases"], plan["max_runs"], plan["max_execution_seconds"]), (8, 1, 600))
        self.assertIs(plan["chromium_sandbox_required"], True)
        self.assertIs(plan["automatic_retry"], False)
        self.assertIs(plan["automatic_fallback"], False)
        self.assertEqual(plan["asset_source_revision"], MANIFEST["source_revision"])
        for key in ("image_manifest_digest", "python_distribution_lock", "browser_binary_digest",
                    "runner_image_identity", "system_dependency_manifest_digest",
                    "seccomp_profile_digest", "provenance_review", "isolation_evidence",
                    "cost_review", "execution_approval"):
            self.assertIsNone(plan[key])


if __name__ == "__main__":
    unittest.main()
