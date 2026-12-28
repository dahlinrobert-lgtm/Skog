from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import source_acquisition_transport_rehearsal as t


@unittest.skipUnless(t.os.name == "posix", "POSIX pipe fixture")
class SharedTransportTests(unittest.TestCase):
    def run_fixture(self, profile, scenarios, seconds=10):
        with tempfile.TemporaryDirectory() as root:
            outcome = t.run(Path(root), "fixture", profile, tuple(scenarios),
                            session_seconds=seconds)
            self.assertEqual(sorted(p.name for p in Path(root).iterdir()),
                             ["aiv2-session.lock", "aiv2-used-shared-fixture"])
        self.assertEqual(outcome.decision, "HOLD")
        self.assertFalse(outcome.live_acquisition_allowed)
        self.assertFalse(outcome.custody_verified)
        self.assertFalse(outcome.publication_allowed)
        self.assertEqual(outcome.attempts, outcome.reaped_workers)
        return outcome

    def test_same_supervisor_and_policy_both_profiles(self):
        for profile, n in (("github", 4), ("stac", 3)):
            with self.subTest(profile=profile), patch.object(
                    t.pipe, "_exchange_frame", wraps=t.pipe._exchange_frame) as supervisor, patch.object(
                    t.m.core, "review_pin", wraps=t.m.core.review_pin) as policy:
                out = self.run_fixture(profile, ["fragment"] + ["ok"]*(n-1))
                self.assertEqual(out.classification, "synthetic_pin_consistent")
                self.assertEqual(supervisor.call_count, n)
                self.assertEqual(policy.call_count, 1)
                self.assertGreater(out.body_bytes, 0)

    def test_schema_failure_stops_at_each_phase(self):
        for profile, n in (("github", 4), ("stac", 3)):
            for idx in range(n):
                with self.subTest(profile=profile, idx=idx):
                    scenarios = ["ok"]*n
                    scenarios[idx] = "wrong_schema"
                    out = self.run_fixture(profile, scenarios)
                    self.assertEqual(out.classification, "unverified")
                    self.assertEqual(out.attempts, idx+1)

    def test_reject_headers_before_any_body(self):
        for scenario in ("wrong_url", "redirect", "status", "auth_header",
                         "compressed", "duplicate_header", "malformed",
                         "declared_oversize", "oversize_body", "oversize_header"):
            for profile, n in (("github", 4), ("stac", 3)):
                with self.subTest(profile=profile, scenario=scenario):
                    out = self.run_fixture(profile, [scenario]+["ok"]*(n-1))
                    self.assertEqual(out.classification, "unverified")
                    self.assertEqual(out.attempts, 1)
                    self.assertEqual(out.body_bytes, 0)
                    self.assertLessEqual(out.header_bytes, t.pipe.HEADER_CAP+1)

    def test_short_extra_and_nonzero_never_advance(self):
        for scenario in ("short", "extra_body", "nonzero"):
            for profile,n in (("github", 4), ("stac", 3)):
                with self.subTest(profile=profile, scenario=scenario):
                    out = self.run_fixture(profile, [scenario]+["ok"]*(n-1))
                    self.assertEqual(out.classification, "unverified")
                    self.assertEqual(out.attempts, 1)
                    self.assertGreater(out.body_bytes, 0)

    def test_actual_maximum_per_response_and_total(self):
        for profile,n in (("github", 4), ("stac", 3)):
            out = self.run_fixture(profile, ["max"]*n)
            self.assertEqual(out.classification, "synthetic_pin_consistent")
            self.assertEqual(out.body_bytes, 262144*n)

    def test_actual_cap_plus_single_reject_sentinel(self):
        for profile,n in (("github", 4), ("stac", 3)):
            out = self.run_fixture(profile, ["max"]*(n-1)+["max_extra"])
            self.assertEqual(out.reason, "body_cap")
            self.assertEqual(out.classification, "unverified")
            self.assertEqual(out.body_bytes, 262144*n+1)

    def test_parent_deadline_and_reap(self):
        for scenario in ("stall_header", "stall_body", "stall_exit"):
            for profile,n in (("github", 4), ("stac", 3)):
                with self.subTest(profile=profile, scenario=scenario):
                    out = self.run_fixture(profile, [scenario]+["ok"]*(n-1), .6)
                    self.assertEqual(out.reason, "deadline")
                    self.assertEqual(out.attempts, 1)
                    self.assertLess(out.elapsed_ms, 2600)

    def test_total_deadline_not_reset_at_phase(self):
        out = self.run_fixture("github", ["paced"]*4, .95)
        self.assertEqual(out.reason, "deadline")
        self.assertEqual(out.attempts, 2)

    def test_one_shot_after_failure_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)
            a = t.run(path, "fixture", "github", ("redirect", "ok", "ok", "ok"))
            b = t.run(path, "fixture", "stac", ("ok",)*3)
            self.assertEqual(a.attempts, 1)
            self.assertEqual(b.reason, "grant_consumed")
            self.assertEqual(b.attempts, 0)
            for grant, profile, scenarios in (("../bad", "stac", ("ok",)*3),
                    ("new", "real", ("ok",)*3), ("new", "stac", ("ok",)*4),
                    ("new", "stac", ("unknown",)*3)):
                self.assertEqual(t.run(path, grant, profile, scenarios).reason, "invalid_envelope")


if __name__ == "__main__":
    unittest.main()
