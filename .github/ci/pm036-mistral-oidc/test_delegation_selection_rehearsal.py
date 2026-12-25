"""Offline synthetic candidate-selection tests; no dispatch or real task data."""
import unittest
from unittest.mock import patch

from delegation_selection_rehearsal import (
    classify, classify_batch, ENUMS, FIELDS, MAX_BATCH, MAX_AGE,
)


def task(**overrides):
    v = dict(pm="PM-036", kind="second_opinion", signal="review_needed",
             risk="low", data="synthetic", main_available="yes",
             dependencies_ready="yes", no_active_overlap="yes",
             independent_task="yes", input_cleared="yes", reviewer_independent="yes",
             reviewer_available="yes", cost_known="yes", candidate_fit="yes",
             candidate_available="yes", scope_known="yes",
             stop_clear="yes", benefit="plausible", lead="available",
             owner="not_requested", reviewer="mock-chatgpt",
             work_id="mock-work-001", input_sha256="b"*64,
             source_commit="a"*40, main_commit="a"*40, observed_at=1000)
    v.update(overrides)
    return v


class SelectorTests(unittest.TestCase):
    def assert_advice(self, r, disposition, reason):
        self.assertEqual((r.disposition, r.reason), (disposition, reason))
        self.assertIs(r.owner_review_required, True)
        for name in ("dispatch_allowed", "execution_allowed", "budget_reserved",
                     "grant_allowed", "promotion_evidence", "transport_qualified"):
            self.assertIs(getattr(r, name), False)

    def check(self, disposition, reason, now=1050, **overrides):
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")):
            r = classify(task(**overrides), now=now)
        self.assert_advice(r, disposition, reason)

    def test_candidate_signals_and_pm_areas(self):
        for pm in ENUMS["pm"]:
            for signal in ("review_needed", "parallel_low_risk", "bounded_blocker_analysis"):
                self.check("PROPOSE_MISTRAL", signal, pm=pm, signal=signal)

    def test_resource_benefit(self):
        self.check("PROPOSE_MISTRAL", "resource_pressure",
                   signal="resource_pressure", benefit="measured_positive")
        self.check("AWAIT_OWNER", "benefit_measurement_needed", signal="resource_pressure")
        self.check("KEEP_CHATGPT", "no_delegation_signal", benefit="nonpositive")

    def test_ordinary_and_primary_tasks(self):
        self.check("KEEP_CHATGPT", "no_delegation_signal", signal="ordinary")
        for kind in ("decision", "implementation", "deterministic_compute"):
            self.check("KEEP_CHATGPT", "retain_primary_or_existing_compute", kind=kind)

    def test_manual_continuity_not_failover(self):
        self.check("MANUAL_RESERVE_REVIEW", "owner_continuity_only",
                   lead="unavailable", reviewer="mock-owner")
        self.check("HOLD", "reviewer_unavailable", lead="unavailable")

    def test_owner_states(self):
        self.check("AWAIT_OWNER", "owner_decision_pending", owner="pending")
        self.check("HOLD", "owner_status_unknown", owner="unknown")
        self.check("PROPOSE_MISTRAL", "review_needed", owner="fixture_approved")
        self.check("HOLD", "stop_or_revocation", owner="denied")

    def test_all_coordination_conditions(self):
        for key in ("dependencies_ready", "no_active_overlap", "scope_known"):
            for value in ("no", "unknown"):
                self.check("HOLD", "coordination_or_scope", **{key: value})

    def test_stop_overrides_benefit_and_owner(self):
        for value in ("no", "unknown"):
            self.check("HOLD", "stop_or_revocation", stop_clear=value,
                       owner="fixture_approved", benefit="measured_positive")

    def test_revision_and_clock(self):
        self.check("HOLD", "revision_or_freshness", main_commit="c"*40)
        self.check("HOLD", "revision_or_freshness", main_available="unknown")
        self.check("PROPOSE_MISTRAL", "review_needed", now=1000+MAX_AGE)
        self.check("HOLD", "revision_or_freshness", now=1001+MAX_AGE)
        self.check("HOLD", "invalid_fixture", now=999)

    def test_clearance_restricted_and_manual(self):
        for data in ("restricted", "unknown"):
            self.check("HOLD", "data_not_cleared", data=data)
        self.check("HOLD", "data_not_cleared", input_cleared="unknown")
        for data in ("public_cleared", "sanitized_cleared"):
            self.check("AWAIT_OWNER", "manual_non_synthetic_scope", data=data)

    def test_no_operational_delegation(self):
        for kind in ("live_operation", "permission_change"):
            self.check("HOLD", "separate_operational_gate", kind=kind)
        self.check("KEEP_CHATGPT", "retain_primary_or_existing_compute", risk="high")
        self.check("HOLD", "risk_or_lead_unknown", risk="unknown")

    def test_independent_task_review(self):
        self.check("HOLD", "not_independently_bounded", independent_task="unknown")
        for key in ("reviewer_independent", "reviewer_available"):
            self.check("HOLD", "reviewer_unavailable", **{key: "no"})
        self.check("HOLD", "reviewer_unavailable", reviewer="mock-mistral")

    def test_candidate_fit_and_availability(self):
        for k in ("candidate_fit", "candidate_available"):
            for value in ("no", "unknown"):
                self.check("HOLD", "candidate_fit_or_availability", **{k: value})

    def test_unknown_cost_or_benefit(self):
        self.check("HOLD", "cost_or_usage_unknown", cost_known="unknown")
        self.check("AWAIT_OWNER", "benefit_measurement_needed", benefit="unknown")

    def test_closed_schema_and_types(self):
        for k in FIELDS:
            v = task()
            del v[k]
            self.assert_advice(classify(v, now=1050), "HOLD", "invalid_fixture")
        for key in ENUMS:
            self.check("HOLD", "invalid_fixture", **{key: True})
        self.check("HOLD", "invalid_fixture", extra="mock")
        self.check("HOLD", "invalid_fixture", now=True)
        self.check("HOLD", "invalid_fixture", work_id="real-looking-id")
        self.check("HOLD", "invalid_fixture", input_sha256="0"*64)

    def test_batch_keeps_input_order(self):
        tasks = [task(work_id="mock-work-003"), task(work_id="mock-work-001",
                 input_sha256="c"*64, signal="ordinary")]
        output = classify_batch(tasks, now=1050)
        self.assertEqual([r.work_id for r in output],
                         ["mock-work-003", "mock-work-001"])
        self.assert_advice(output[0], "PROPOSE_MISTRAL", "review_needed")
        self.assert_advice(output[1], "KEEP_CHATGPT", "no_delegation_signal")

    def test_batch_duplicate_id_or_pin(self):
        for second in (task(input_sha256="c"*64), task(work_id="mock-work-002")):
            for r in classify_batch([task(), second], now=1050):
                self.assert_advice(r, "HOLD", "duplicate_fixture")

    def test_malformed_batch_stops_even_valid_candidate(self):
        for r in classify_batch([task(), {"work_id": "mock-work-001"}], now=1050):
            self.assert_advice(r, "HOLD", "invalid_batch_member")
            self.assertIsNone(r.work_id)

    def test_batch_bounds(self):
        for v in ([], [task()]*(MAX_BATCH+1), "not-list"):
            self.assert_advice(classify_batch(v, now=1050)[0], "HOLD", "invalid_batch")


if __name__ == "__main__":
    unittest.main()
