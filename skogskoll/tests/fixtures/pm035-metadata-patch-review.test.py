"""Offline cross-version rehearsal; no live provider calls or workflow launch."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

ROOT = Path(__file__).parent
M = runpy.run_path(str(ROOT / "pm035-metadata-patch-review.py"))


def load(root, key):
    return runpy.run_path(str(root / M[key]))


class PatchReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = {n: (ROOT / n).read_bytes() for n in M["PINS"]}
        cls.temp = M["temporary_candidate"]()
        cls.new = cls.temp.__enter__()
        cls.addClassCleanup(cls.temp.__exit__, None, None, None)
        cls.old_runner = load(ROOT, "ADAPTER")
        cls.new_runner = load(cls.new, "ADAPTER")
        cls.old_transport = load(ROOT, "TRANSPORT")
        cls.new_transport = load(cls.new, "TRANSPORT")
        cls.old_custody = load(ROOT, "CUSTODY")
        cls.new_custody = load(cls.new, "CUSTODY")

    def test_exact_derivation_and_inert_yaml(self):
        changed = M["derive"](self.baseline)
        self.assertEqual(M["derive"](self.baseline), changed)
        for name, raw in changed.items():
            self.assertEqual((self.new / name).read_bytes(), raw)
        self.assertEqual((self.new / M["OLD_YAML"]).read_bytes(),
                         (ROOT / M["REVIEW_YAML"]).read_bytes())
        self.assertNotEqual((self.new / M["OLD_YAML"]).read_bytes(),
                            self.baseline[M["OLD_YAML"]])
        self.assertTrue(all((ROOT / n).read_bytes() == raw
                            for n, raw in self.baseline.items()))

    def test_each_baseline_pin_fail_closed(self):
        for name, raw in self.baseline.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                M["derive"]({**self.baseline, name: raw + b" "})
        bad = dict(self.baseline)
        bad.pop(M["OLD_YAML"])
        with self.assertRaises(ValueError):
            M["derive"](bad)
        with self.assertRaises(ValueError):
            M["derive"]({**self.baseline, "extra.yml": b"x"})

    def test_both_runners_reject_other_source_pins(self):
        old = {n: self.baseline[n] for n in M["SOURCES"]}
        new = {n: (self.new / n).read_bytes() for n in M["SOURCES"]}
        self.old_runner["validate_sources"](old)
        self.new_runner["validate_sources"](new)
        for runner, other in ((self.old_runner, new), (self.new_runner, old)):
            with self.assertRaises(ValueError):
                runner["validate_sources"](other)
        for name in old:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.new_runner["validate_sources"]({**new, name: old[name]})

    def test_routes_exact_version_both_directions(self):
        for this, other in ((self.old_transport, self.new_transport),
                            (self.new_transport, self.old_transport)):
            self.assertTrue(this["route"]("mcr.microsoft.com", this["TAG"], this["INDEX_TYPES"]))
            self.assertFalse(this["route"]("mcr.microsoft.com", other["TAG"], this["INDEX_TYPES"]))
            for name in ("playwright", "playwright-core"):
                self.assertTrue(this["route"]("registry.npmjs.org", "/" + name + "/" + this["VERSION"], this["JSON_TYPES"]))
                self.assertFalse(this["route"]("registry.npmjs.org", "/" + name + "/" + other["VERSION"], this["JSON_TYPES"]))
            self.assertTrue(this["route"]("api.github.com", this["RELEASE"], this["JSON_TYPES"]))
            self.assertFalse(this["route"]("api.github.com", other["RELEASE"], this["JSON_TYPES"]))

    def test_workflow_ref_and_challenge_separation(self):
        self.assertNotEqual(self.old_runner["WORKFLOW"], self.new_runner["WORKFLOW"])
        sha = "a" * 40
        for this, other in ((self.old_runner, self.new_runner), (self.new_runner, self.old_runner)):
            env = {**this["SCOPE_ENV"], "PM_HEAD": sha,
                   "PM_WORKFLOW_SHA": sha, "PM_CONFIRM": "RUN-METADATA-ONLY:" + sha}
            self.assertEqual(this["validate_context"](env), sha)
            with self.assertRaises(ValueError):
                other["validate_context"](env)

    def test_summary_scope_and_archive_separation(self):
        old_tests = load(ROOT, "ADAPTER_TEST")
        new_tests = load(self.new, "ADAPTER_TEST")
        for this, other, fixture in (
            (self.old_runner, self.new_runner, old_tests),
            (self.new_runner, self.old_runner, new_tests)):
            data = fixture["full"]()
            self.assertEqual(this["transport_state"](data, 0), "CONSISTENT_METADATA_ONLY")
            self.assertEqual(other["transport_state"](data, 0), "HOLD")
            _, state = other["pack"](data, 0)
            self.assertEqual(state, "HOLD")
        self.assertNotEqual(self.old_runner["ARCHIVE"], self.new_runner["ARCHIVE"])
        self.assertNotEqual(self.old_custody["SCHEMA"], self.new_custody["SCHEMA"])
        self.assertNotEqual(load(ROOT, "ARCHIVE")["SCHEMA"], load(self.new, "ARCHIVE")["SCHEMA"])

    def test_budgets_and_authority_unchanged(self):
        for key in ("MAX_BYTES", "MAX_REQUESTS", "TOTAL_SECONDS", "REQUEST_SECONDS"):
            self.assertEqual(self.old_transport[key], self.new_transport[key])
        for key in ("TARGET", "OWNER", "REF", "UPLOAD_PIN", "TRANSPORT_TIMEOUT",
                    "MAX_TOTAL", "MAX_MANIFEST", "MAX_ZIP", "PREFIX", "LIMITS"):
            self.assertEqual(self.old_runner[key], self.new_runner[key])
        self.assertEqual(self.old_custody["hold"](), self.new_custody["hold"]())
        p = self.new_custody["plan"]({n: (self.new / n).read_bytes() for n in M["SOURCES"]})
        self.assertEqual(p["decision"], "HOLD")
        for k, v in p.items():
            if k.endswith("_authorized"):
                self.assertIs(v, False)

    def test_repin_and_derived_regression(self):
        counts = {M["GATE_TEST"]: 15, M["TRANSPORT_TEST"]: 19,
                  M["CUSTODY_TEST"]: 12, M["ARCHIVE_TEST"]: 13, M["ADAPTER_TEST"]: 16}
        for name, count in counts.items():
            with self.subTest(name=name):
                r = subprocess.run([sys.executable, "-I", "-S", "-B", str(self.new / name)],
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr[-2000:])
                self.assertIn("Ran " + str(count) + " tests", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
