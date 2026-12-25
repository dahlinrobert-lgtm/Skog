import copy
import unittest
from unittest.mock import patch
import host_evidence_rehearsal as h


def packet(profile="identity_repo", generation=3):
    f = h.fixture_floor(profile, generation)
    common = dict(scope=f.scope, generation=generation, observed=1040)
    return f, dict(scope=f.scope, stop=False,
                   observations={name: dict(common, status="match", source=source)
                                 for name, source in h.GATES},
                   witness=dict(common, head=f.head, state="unused",
                                source="mock-separate-custody-domain"),
                   revocation=dict(common, state="not_revoked",
                                   source="mock-separate-identity-domain"))


class TestHostEvidence(unittest.TestCase):
    def check(self, p, f, reason, profile="identity_repo", now=1050):
        r = h.assess(p, profile=profile, retained_floor=f, now=now)
        self.assertEqual(r.reason, reason)
        self.assertEqual(r.status, "HOLD")
        for key, value in vars(r).items():
            if key.endswith(("_authorized", "_verified")):
                self.assertIs(value, False)
        return r

    def test_both_fixture_profiles(self):
        for profile in h.PROFILES:
            f, p = packet(profile)
            self.assertTrue(self.check(p, f, "synthetic_consistency_only", profile).synthetic_evidence_consistent)

    def test_cross_profile(self):
        f, p = packet()
        self.check(p, f, "scope_mismatch", "owner_local")

    def test_cross_profile_row(self):
        f, p = packet()
        _, other = packet("owner_local")
        p["observations"]["host_context"] = other["observations"]["host_context"]
        self.check(p, f, "observation_binding_or_freshness")

    def test_missing_extra_fields(self):
        for key in h.FIELDS:
            f, p = packet()
            del p[key]
            self.check(p, f, "invalid_schema")
        f, p = packet()
        p["credential"] = "mock forbidden payload"
        self.check(p, f, "invalid_schema")

    def test_stop_unknown(self):
        for stop in (True, None, 0, "false"):
            f, p = packet()
            p["stop"] = stop
            self.check(p, f, "stop_or_unknown")

    def test_no_floor(self):
        f, p = packet()
        self.check(p, None, "retained_floor_unknown")

    def test_floor_bad_hash(self):
        f, p = packet()
        self.check(p, h.Floor(f.scope, f.generation, "wrong"), "retained_floor_unknown")

    def test_rollback_against_current_floor(self):
        _, old = packet(generation=2)
        f, _ = packet(generation=3)
        self.check(old, f, "witness_stale_spent_or_mismatch")

    def test_total_rollback_limit(self):
        f, old = packet(generation=2)
        self.assertTrue(self.check(old, f, "synthetic_consistency_only").synthetic_evidence_consistent)
        self.assertTrue(self.check(copy.deepcopy(old), f, "synthetic_consistency_only").synthetic_evidence_consistent)

    def test_witness_unavailable(self):
        f, p = packet()
        p["witness"] = None
        self.check(p, f, "witness_invalid")

    def test_witness_spent_unknown(self):
        for state in ("spent", "unknown"):
            f, p = packet()
            p["witness"]["state"] = state
            self.check(p, f, "witness_stale_spent_or_mismatch")

    def test_witness_self_report(self):
        f, p = packet()
        p["witness"]["source"] = "runner_self_report"
        self.check(p, f, "witness_stale_spent_or_mismatch")

    def test_revocation_unknown_or_revoked(self):
        for state in ("unknown", "revoked"):
            f, p = packet()
            p["revocation"]["state"] = state
            self.check(p, f, "revocation_stale_unknown_or_effective")

    def test_revocation_before_witness(self):
        f, p = packet()
        p["revocation"]["observed"] = 1039
        self.check(p, f, "revocation_stale_unknown_or_effective")

    def test_stale_future_witness(self):
        for observed in (1019, 1051, True):
            f, p = packet()
            p["witness"]["observed"] = observed
            self.check(p, f, "witness_stale_spent_or_mismatch")

    def test_stale_future_revocation(self):
        for observed in (1019, 1051, True):
            f, p = packet()
            p["revocation"]["observed"] = observed
            self.check(p, f, "revocation_stale_unknown_or_effective")

    def test_every_gate_mandatory(self):
        for name in h.NAMES:
            f, p = packet()
            del p["observations"][name]
            self.check(p, f, "observations_invalid")

    def test_every_gate_unknown(self):
        for name in h.NAMES:
            f, p = packet()
            p["observations"][name].update(status="unknown", source="none")
            self.assertEqual(self.check(p, f, "evidence_incomplete").missing, (name,))

    def test_every_gate_mismatch(self):
        for name in h.NAMES:
            f, p = packet()
            p["observations"][name]["status"] = "mismatch"
            self.assertEqual(self.check(p, f, "evidence_incomplete").missing, (name,))

    def test_ui_docs_self_report_not_evidence(self):
        for source in ("owner_ui", "vendor_docs", "runner_self_report"):
            for name in h.NAMES:
                f, p = packet()
                p["observations"][name]["source"] = source
                self.assertEqual(self.check(p, f, "evidence_incomplete").missing, (name,))

    def test_stale_or_future_each_observation(self):
        for name in h.NAMES:
            for observed in (1019, 1051, True):
                f, p = packet()
                p["observations"][name]["observed"] = observed
                self.check(p, f, "observation_binding_or_freshness")

    def test_wrong_generation_each_observation(self):
        for name in h.NAMES:
            f, p = packet()
            p["observations"][name]["generation"] = 2
            self.check(p, f, "observation_binding_or_freshness")

    def test_invalid_clock(self):
        f, p = packet()
        for now in (True, None, 999, 1201):
            self.check(p, f, "invalid_clock", now=now)

    def test_no_io(self):
        f, p = packet()
        with patch("socket.socket", side_effect=AssertionError), patch("subprocess.Popen", side_effect=AssertionError), patch("builtins.open", side_effect=AssertionError):
            self.check(p, f, "synthetic_consistency_only")


if __name__ == "__main__":
    unittest.main()
