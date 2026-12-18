import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_responsibility import Grant, Review, may_propose, promotion_eligible


class ResponsibilityTests(unittest.TestCase):
    def setUp(self):
        self.grant = Grant("candidate/version-1", "docs", active=True)

    def proposes(self, grant, capability, **kwargs):
        return may_propose(grant, grant.model_id, grant.scope, capability,
                           input_cleared=True, **kwargs)

    def cases(self, grant, count=3):
        return [Review(str(i), grant.model_id, grant.scope, grant.level, True, True)
                for i in range(count)]

    def test_default_candidate_inactive(self):
        self.assertFalse(self.proposes(Grant("candidate/version-1", "docs"), "synthetic_review"))

    def test_level_zero_only_synthetic(self):
        self.assertTrue(self.proposes(self.grant, "synthetic_review"))
        self.assertFalse(self.proposes(self.grant, "sanitized_review"))
        self.assertFalse(self.proposes(self.grant, "patch_draft"))

    def test_cumulative_capabilities_and_ceiling(self):
        for level, capability in enumerate(("synthetic_review", "sanitized_review",
            "patch_draft", "isolated_branch_proposal", "coordinate_approved_work")):
            g = replace(self.grant, level=level)
            self.assertTrue(self.proposes(g, capability))
            self.assertTrue(self.proposes(g, "synthetic_review"))
            for forbidden in ("merge", "main_write", "production", "secrets", "restricted_data",
                              "external_send", "grant_access", "change_primary", "spend", "unknown"):
                self.assertFalse(self.proposes(g, forbidden))

    def test_scope_model_version_and_data_clearance(self):
        g = replace(self.grant, level=4)
        self.assertFalse(may_propose(g, "candidate/version-2", "docs", "patch_draft", input_cleared=True))
        self.assertFalse(may_propose(g, g.model_id, "azure", "patch_draft", input_cleared=True))
        self.assertFalse(may_propose(g, g.model_id, g.scope, "patch_draft"))
        self.assertFalse(may_propose(g, g.model_id, g.scope, "patch_draft", input_cleared=1))

    def test_suspension_denies_all(self):
        g = replace(self.grant, suspended=True)
        self.assertFalse(self.proposes(g, "synthetic_review"))
        self.assertFalse(promotion_eligible(g, 1, self.cases(g), owner_approved=True))

    def test_promotion_requires_owner_and_minimum(self):
        g = self.grant
        self.assertFalse(promotion_eligible(g, 1, self.cases(g)))
        self.assertFalse(promotion_eligible(g, 1, self.cases(g, 2), owner_approved=True))
        self.assertTrue(promotion_eligible(g, 1, self.cases(g), owner_approved=True))
        self.assertEqual(g.level, 0)

    def test_no_skipping_or_automatic_activation(self):
        g = self.grant
        self.assertFalse(promotion_eligible(g, 2, self.cases(g, 20), owner_approved=True))
        self.assertFalse(promotion_eligible(replace(g, active=False), 1, self.cases(g), owner_approved=True))
        top = replace(g, level=4)
        self.assertFalse(promotion_eligible(top, 5, self.cases(top, 20), owner_approved=True))

    def test_all_step_thresholds(self):
        for level, minimum in enumerate((3, 5, 10, 15)):
            g = replace(self.grant, level=level)
            self.assertFalse(promotion_eligible(g, level+1, self.cases(g, minimum-1), owner_approved=True))
            self.assertTrue(promotion_eligible(g, level+1, self.cases(g, minimum), owner_approved=True))

    def test_review_failures_and_duplicates(self):
        g = self.grant
        cases = self.cases(g)
        for override in ({"case_id":"1"}, {"case_id":""}, {"passed":False},
                         {"independent":False}, {"critical_failure":True},
                         {"model_id":"candidate/version-2"}, {"scope":"azure"}, {"level":1},
                         {"passed":1}):
            bad = [replace(cases[0], **override), *cases[1:]]
            self.assertFalse(promotion_eligible(g, 1, bad, owner_approved=True))

    def test_malformed_grants_fail_closed(self):
        for level in (-1, 5, True, "4"):
            g = replace(self.grant, level=level)
            self.assertFalse(self.proposes(g, "synthetic_review"))
            self.assertFalse(promotion_eligible(g, 1, self.cases(g), owner_approved=True))


if __name__ == "__main__":
    unittest.main()
