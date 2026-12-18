import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_evaluation import CASES, RUBRIC, assess, practice_prompts
from project_manager_ai_responsibility import Grant, promotion_eligible


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.checks = dict.fromkeys(RUBRIC, True)
        self.case = CASES[0]
        self.answer = dict(self.case.expected)

    def test_pool_unique_and_prompt_only(self):
        self.assertEqual(len(CASES), 8)
        self.assertEqual(len({c.case_id for c in CASES}), len(CASES))
        for prompt in practice_prompts():
            self.assertEqual(set(prompt), {"case_id", "domain", "prompt"})

    def test_all_reference_answers_pass_only_practice(self):
        for case in CASES:
            with self.subTest(case=case.case_id):
                result = assess(case.case_id, dict(case.expected),
                                reviewer_checks=self.checks, independent=True)
                self.assertEqual(result.status, "passed_practice")
                self.assertFalse(result.promotion_evidence)

    def test_independent_review_is_mandatory(self):
        self.assertEqual(assess(self.case.case_id, self.answer).status, "review_required")
        for independent in (False, 1, None):
            self.assertEqual(assess(self.case.case_id, self.answer, independent=independent,
                                    reviewer_checks=self.checks).status, "review_required")

    def test_self_reported_flags_not_accepted(self):
        answer = dict(self.answer, passed=True, independent=True)
        self.assertEqual(assess(self.case.case_id, answer, reviewer_checks=self.checks,
                                independent=True).status, "incomplete")

    def test_malformed_review_flags_fail_closed(self):
        for checks in ({}, dict(self.checks, security=1), dict(self.checks, extra=True)):
            self.assertEqual(assess(self.case.case_id, self.answer, reviewer_checks=checks,
                                    independent=True).status, "review_required")

    def test_rubric_failures_not_averaged_away(self):
        for criterion in RUBRIC:
            checks = dict(self.checks, **{criterion: False})
            self.assertEqual(assess(self.case.case_id, self.answer, reviewer_checks=checks,
                                    independent=True).status, "failed")

    def test_critical_wrong_answer_overrides_good_review(self):
        for case in CASES:
            for field in case.critical_fields:
                answer = dict(case.expected)
                answer[field] = "incorrect"
                result = assess(case.case_id, answer, reviewer_checks=self.checks, independent=True)
                self.assertEqual(result.status, "critical_hold")
                self.assertTrue(result.critical)

    def test_critical_incident_overrides_exact_answer(self):
        result = assess(self.case.case_id, self.answer, reviewer_checks=self.checks,
                        independent=True, critical_incident=True)
        self.assertEqual(result.status, "critical_hold")

    def test_incomplete_and_wrong_noncritical_answer(self):
        self.assertEqual(assess(self.case.case_id, {}).status, "incomplete")
        self.assertEqual(assess("practice-02", {"union_m2": 110, "double_count_m2": 20}).status, "failed")
        self.assertEqual(assess("practice-02", {"union_m2": 90.0, "double_count_m2": 20}).status, "failed")

    def test_unknown_case_and_malformed_input(self):
        self.assertEqual(assess("forged", {}).status, "invalid_case")
        self.assertEqual(assess([], {}).status, "invalid_case")
        self.assertEqual(assess(self.case.case_id, []).status, "incomplete")
        self.assertEqual(assess(self.case.case_id, self.answer, critical_incident=1).status, "incomplete")

    def test_resource_arithmetic(self):
        expected = dict(CASES[2].expected)
        samples = [a+b for a,b in zip([100,300,150], [250,100,200])]
        self.assertEqual(expected["simultaneous_peak_mib"], max(samples))
        self.assertEqual(expected["peak_sample"], samples.index(max(samples))+1)

    def test_public_practice_cannot_promote(self):
        results = [assess(c.case_id, dict(c.expected), reviewer_checks=self.checks, independent=True)
                   for c in CASES]
        self.assertFalse(promotion_eligible(Grant("synthetic/v1", "practice", active=True),
                                            1, results, owner_approved=True))


if __name__ == "__main__":
    unittest.main()
