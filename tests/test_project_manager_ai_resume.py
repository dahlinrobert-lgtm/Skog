import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_consultant import (
    ConsultantFixture, Mandate, OwnerConsent, mandate_sha256,
)
from project_manager_ai_resume import Checkpoint, assess_resume, checkpoint_sha256
from project_manager_ai_routing import Task
from project_manager_ai_evidence import LedgerError
from test_project_manager_ai_comparison import digest


class ResumeTests(unittest.TestCase):
    def setUp(self):
        self.now = 200000
        self.c = Checkpoint("fixture/work-001", "prior-task", "fixture/owner",
                            "docs", "analysis_draft", "a"*40, digest("evidence"),
                            digest("next-step"), "stopped", True)
        self.pin = checkpoint_sha256(self.c)
        task = Task("resume-task", "docs", "analysis_draft", "synthetic",
                    self.pin, "a"*40, "fixture/reviewer", True, 1000, 100, "SEK")
        self.m = Mandate(task, "fixture/other-provider", "fixture/other-model",
                         "fixture/owner", digest("rubric"), digest("release"),
                         digest("terms"), self.now-10, self.now+1000)

    def assess(self, c=None, m=None, main=None, conflicts=True):
        c = self.c if c is None else c
        m = self.m if m is None else m
        return assess_resume(c, checkpoint_sha256(c), main or c.source_commit,
                             conflicts, m)

    def assert_inert(self, offer):
        self.assertFalse(offer.execution_allowed)
        self.assertFalse(offer.grant_allowed)
        self.assertFalse(offer.promotion_evidence)

    def test_resume_only_offers_fresh_owner_review(self):
        o = self.assess()
        self.assertEqual(o.status, "fresh_owner_required")
        self.assertEqual(o.mandate_sha256, mandate_sha256(self.m))
        self.assert_inert(o)
        # Separate existing fixture requires exact fresh owner consent.
        f = ConsultantFixture(self.m, o.mandate_sha256)
        self.assertEqual(f.reserve(self.now).status, "owner_hold")
        self.assertEqual(f.snapshot(self.now).held_tokens, 0)
        consent = OwnerConsent(self.m.owner_id, o.mandate_sha256, True)
        r = f.reserve(self.now, consent)
        self.assertEqual(r.status, "synthetic_consultant_reserved")
        self.assertFalse(r.execution_allowed)

    def test_prior_provider_consent_cannot_be_reused(self):
        prior = replace(self.m, provider_id="fixture/old-provider",
                        model_version="fixture/old-model")
        o = self.assess()
        f = ConsultantFixture(self.m, o.mandate_sha256)
        self.assertEqual(f.reserve(self.now, OwnerConsent(
            prior.owner_id, mandate_sha256(prior), True)).status, "owner_hold")

    def test_tampered_checkpoint_pin(self):
        for changed in (replace(self.c, next_step_sha256=digest("new")),
                        replace(self.c, work_evidence_sha256=digest("new")),
                        replace(self.c, work_id="fixture/other")):
            with self.assertRaises(LedgerError):
                assess_resume(changed, self.pin, "a"*40, True, self.m)

    def test_stale_main_and_conflict_hold(self):
        for o, expected in ((self.assess(main="b"*40), "stale_main_hold"),
                            (self.assess(conflicts=False), "conflict_hold")):
            self.assertEqual(o.status, expected)
            self.assertIsNone(o.mandate_sha256)
            self.assert_inert(o)

    def test_prior_activity_hold(self):
        for state in ("active", "unknown", "finished"):
            c = replace(self.c, prior_activity=state)
            o = self.assess(c=c)
            self.assertEqual(o.status, "prior_activity_hold")
            self.assert_inert(o)

    def test_unknown_prior_usage_hold(self):
        o = self.assess(c=replace(self.c, prior_usage_reconciled=False))
        self.assertEqual(o.status, "prior_usage_hold")
        self.assert_inert(o)

    def test_new_mandate_scope_and_input_bindings(self):
        for changes in ({"task_id": self.c.prior_task_id}, {"scope": "other"},
                        {"capability": "patch_draft"}, {"source_commit": "b"*40},
                        {"data_class": "public"}, {"input_sha256": digest("other")}):
            o = self.assess(m=replace(self.m, task=replace(self.m.task, **changes)))
            self.assertEqual(o.status, "binding_hold")
            self.assert_inert(o)
        self.assertEqual(self.assess(m=replace(self.m, owner_id="fixture/new-owner")).status,
                         "binding_hold")

    def test_new_mandate_needs_current_data_clearance(self):
        with self.assertRaises(LedgerError):
            self.assess(m=replace(self.m, task=replace(self.m.task, input_cleared=False)))

    def test_strict_checkpoint_and_observation_schema(self):
        for c in (replace(self.c, work_id="raw-chat-id"),
                  replace(self.c, prior_usage_reconciled=1),
                  replace(self.c, prior_activity="paused"),
                  replace(self.c, capability="shell"),
                  replace(self.c, source_commit="0"*40),
                  replace(self.c, work_evidence_sha256="bad")):
            with self.assertRaises(LedgerError):
                checkpoint_sha256(c)
        with self.assertRaises(LedgerError):
            assess_resume(self.c, self.pin, "a"*40, 1, self.m)

    def test_repeated_assessment_does_not_reserve_or_dispatch(self):
        first = self.assess()
        self.assertEqual(first, self.assess())
        self.assert_inert(first)
        self.assertIsNotNone(first.mandate_sha256)


if __name__ == "__main__":
    unittest.main()
