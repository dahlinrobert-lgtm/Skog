"""Only exact documentary files plus invented journal metadata."""
from dataclasses import replace
from pathlib import Path
import hashlib
import unittest

from scripts import shared_field_privacy_rehearsal as p01
from scripts import shared_privacy_assessment_journal_rehearsal as m
from scripts import lansstyrelsen_production_field_register as p1b

ROOT = Path(__file__).resolve().parents[1]
P0 = ROOT / "docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json"
P02A = ROOT / "docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P02A_20261228.md"


def digest(label):
    return hashlib.sha256(("invented-journal:" + label).encode()).hexdigest()


def key(source=p01.PROFILES[0], view="diary_state", field="status",
        cls="scoped_context", operation="persist", surface=p01.FIXTURE_SURFACE):
    return p01.UseKey(source, p01.FIXTURE_VERSION, view, field, p01.CLASSES[cls][0],
                      operation, surface)


def fixture(*uses):
    findings = tuple(m.Finding(dim, "CLEAR_SUPPORT", "documented_support",
                               "documentary", digest(dim), 2, 20)
                     for dim in m.DIMENSIONS)
    return m.Journal(m.Scope(uses or (key(),), None if len(uses) < 2 else m.COMBINATION_PURPOSE),
                     m.RUBRIC_SHA256, p01.POLICY_SHA256, findings,
                     tuple((name, digest(name)) for name in m.JOURNAL_RECEIPTS),
                     "high", "not_resolved", "moderate", "low", 1, 18)


def finding(j, dimension, **changes):
    rows = tuple(replace(f, **changes) if f.dimension == dimension else f
                 for f in j.findings)
    return replace(j, findings=rows)


class JournalRehearsalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = P0.read_bytes()
        cls.inherited = p1b.REGISTER.read_bytes()
        cls.rubric = P02A.read_bytes()

    def check(self, expected, candidate=None, as_of=10, **inputs):
        r = m.review_journal(inputs.get("policy", self.policy),
                             inputs.get("inherited", self.inherited),
                             inputs.get("rubric", self.rubric),
                             expected, expected if candidate is None else candidate, as_of)
        self.assertEqual(r.gate.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(r.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        self.assertNotIn("invented-journal:", repr(r))
        self.assertNotIn(digest("access_method"), repr(r))
        return r

    def reject(self, expected, candidate=None, reason=None, **kw):
        r = self.check(expected, candidate, **kw)
        self.assertEqual(r.gate.classification, "unverified")
        if reason:
            self.assertEqual(r.gate.reason, reason)
        self.assertEqual(r.findings, ())
        self.assertFalse(any((r.recorded_restriction, r.evidence_gap,
                              r.qualitative_review, r.conditions_open, r.alternative_available)))

    def test_positive_diagnostic_is_not_grant(self):
        r = self.check(fixture())
        self.assertEqual(r.gate.classification, "synthetic_journal_metadata_consistent")
        self.assertEqual(len(r.findings), 6)

    def test_high_benefit_low_risk_cannot_override_restriction(self):
        j = finding(fixture(), "license_contract", status="CLEAR_RESTRICTION",
                    reason="binding_restriction", evidence_kind="binding")
        self.assertTrue(self.check(replace(j, benefit="high", residual_risk="low")).recorded_restriction)

    def test_unknown_not_prohibition(self):
        j = finding(fixture(), "law_privacy", status="INSUFFICIENT_EVIDENCE",
                    reason="missing_evidence", evidence_kind="none", receipt=None)
        r = self.check(j)
        self.assertTrue(r.evidence_gap)
        self.assertFalse(r.recorded_restriction)
        self.assertIn(("license_contract", "CLEAR_SUPPORT", "documented_support"), r.findings)

    def test_conditions_not_fulfilled(self):
        j = finding(fixture(), "license_contract", status="CONDITIONAL_SUPPORT",
                    reason="conditions_open", evidence_kind="binding")
        self.assertTrue(self.check(j).conditions_open)
        j = finding(j, "license_contract", reason="conditions_verified")
        self.assertFalse(self.check(j).conditions_open)

    def test_qualitative_alternatives(self):
        j = finding(fixture(), "law_privacy", status="QUALITATIVE_REVIEW",
                    reason="less_intrusive_alternative", evidence_kind="fact")
        r = self.check(replace(j, alternative_review="less_intrusive_available"))
        self.assertTrue(r.qualitative_review and r.alternative_available)
        self.assertFalse(r.recorded_restriction)

    def test_multiple_dimensions_coexist(self):
        j = finding(fixture(), "license_contract", status="CLEAR_RESTRICTION",
                    reason="binding_restriction", evidence_kind="binding")
        j = finding(j, "law_privacy", status="QUALITATIVE_REVIEW",
                    reason="balancing_needed", evidence_kind="guidance")
        j = finding(j, "recipient", status="INSUFFICIENT_EVIDENCE",
                    reason="missing_evidence", evidence_kind="none", receipt=None)
        r = self.check(j)
        self.assertTrue(r.recorded_restriction and r.qualitative_review and r.evidence_gap)

    def test_nonbinding_guidance_not_restriction(self):
        j = finding(fixture(), "license_contract", status="CLEAR_RESTRICTION",
                    reason="binding_restriction", evidence_kind="guidance")
        self.reject(j, reason="status_evidence_mismatch")

    def test_stale_support_must_be_unknown_not_illegal(self):
        j = finding(fixture(), "access_method", expires_tick=10)
        self.reject(j, reason="stale_requires_evidence_gap")
        j = finding(j, "access_method", status="INSUFFICIENT_EVIDENCE", reason="stale_evidence")
        r = self.check(j)
        self.assertTrue(r.evidence_gap)
        self.assertFalse(r.recorded_restriction)

    def test_conflict_requires_two_distinct_receipts(self):
        j = finding(fixture(), "license_contract", status="INSUFFICIENT_EVIDENCE",
                    reason="conflicting_evidence", conflicting_receipt=digest("conflict"))
        self.assertTrue(self.check(j).evidence_gap)
        self.reject(finding(j, "license_contract", conflicting_receipt=digest("license_contract")),
                    reason="conflicting_receipts")

    def test_missing_receipt_not_fake(self):
        j = finding(fixture(), "law_privacy", status="INSUFFICIENT_EVIDENCE",
                    reason="missing_evidence", evidence_kind="none")
        self.reject(j, reason="missing_evidence_receipt")

    def test_expired_review_and_boolean_clock(self):
        j = fixture()
        self.reject(j, as_of=18, reason="journal_review_time")
        self.reject(j, as_of=True, reason="journal_review_time")
        self.reject(replace(j, revision=True), reason="journal_review_time")

    def test_unsupported_scope_and_product(self):
        for k in (replace(key(), source_id="lantmateriet.fastighetsindelning_direkt"),
                  replace(key(), field_path="invented_field"),
                  replace(key(), view="unknown")):
            with self.subTest(k=k):
                self.reject(fixture(k), reason="unknown_field")

    def test_distinct_profiles_and_separable_uses(self):
        j = fixture(key(p01.PROFILES[1], p01.FIXTURE_GROUP_VIEW,
                        p01.GROUPS[0][2][0]))
        k = fixture(key(p01.PROFILES[2], p01.FIXTURE_GROUP_VIEW,
                        p01.GROUPS[1][1][0], "location_linkage"))
        k = finding(k, "law_privacy", status="INSUFFICIENT_EVIDENCE",
                    reason="missing_evidence", evidence_kind="none", receipt=None)
        self.assertFalse(self.check(j).evidence_gap)
        self.assertTrue(self.check(k).evidence_gap)
        self.assertFalse(self.check(j).evidence_gap)

    def test_review_restricted_field_does_not_authorize(self):
        j = fixture(key(p01.PROFILES[2], p01.FIXTURE_GROUP_VIEW,
                        p01.GROUPS[1][1][0], "location_linkage",
                        operation="customer_display", surface="synthetic_customer_candidate"))
        self.assertEqual(self.check(j).gate.classification, "synthetic_journal_metadata_consistent")

    def test_combination_requires_explicit_scope(self):
        a = key()
        b = key(p01.PROFILES[1], p01.FIXTURE_GROUP_VIEW, p01.GROUPS[0][2][0])
        j = fixture(a, b)
        self.assertEqual(self.check(j).gate.classification, "synthetic_journal_metadata_consistent")
        self.reject(replace(j, scope=replace(j.scope, combination_purpose=None)),
                    reason="combination_scope_required")
        self.reject(j, fixture(b, a), reason="current_context_mismatch")

    def test_combination_duplicates_and_mixed_recipients(self):
        self.reject(fixture(key(), key()), reason="duplicate_use")
        self.reject(fixture(key(), key(p01.PROFILES[1], p01.FIXTURE_GROUP_VIEW,
                                       p01.GROUPS[0][2][0],
                                       surface="synthetic_customer_candidate")),
                    reason="mixed_combination_surface")

    def test_purpose_change_requires_new_review(self):
        j = fixture()
        changed = fixture(replace(key(), purpose_id="other-purpose"))
        self.reject(j, changed, reason="purpose_mismatch")
        self.reject(j, fixture(replace(key(), operation="derive")), reason="current_context_mismatch")
        self.reject(j, fixture(replace(key(), recipient_or_surface="synthetic_customer_candidate")),
                    reason="current_context_mismatch")

    def test_real_context_rejected(self):
        for k in (replace(key(), product_version="production"),
                  replace(key(), recipient_or_surface="customer"),
                  replace(key(), operation="ai_train")):
            self.reject(fixture(k), reason="not_fixture_context")

    def test_dimension_coverage_and_order(self):
        j = fixture()
        for rows in (j.findings[:-1], j.findings[::-1], (*j.findings[:-1], j.findings[0])):
            self.reject(replace(j, findings=rows))

    def test_review_receipts_coverage_and_alias(self):
        j = fixture()
        self.reject(replace(j, review_receipts=j.review_receipts[:-1]), reason="journal_receipt_coverage")
        pairs = ((j.review_receipts[0][0], digest("access_method")), *j.review_receipts[1:])
        self.reject(replace(j, review_receipts=pairs), reason="duplicate_receipt")

    def test_qualitative_risk_no_numeric_score(self):
        j = fixture()
        self.reject(replace(j, risk_before=1), reason="risk_shape")
        self.reject(replace(j, benefit="100"), reason="risk_shape")
        self.reject(replace(j, alternative_review="custom text"), reason="alternative_shape")

    def test_pin_mismatch(self):
        j = fixture()
        self.reject(j, rubric=self.rubric + b" ", reason="rubric_pin")
        self.reject(j, policy=self.policy + b" ", reason="policy_pin")
        self.reject(j, inherited=self.inherited + b" ", reason="inherited_pin")
        self.reject(replace(j, rubric_sha256="0" * 64), reason="journal_pin")

    def test_context_receipt_and_revision_mismatch(self):
        j = fixture()
        self.reject(j, finding(j, "access_method", receipt=digest("different")),
                    reason="current_context_mismatch")
        self.reject(j, replace(j, revision=2), reason="current_context_mismatch")

    def test_malformed_input_and_authority_injection(self):
        j = fixture()
        self.reject({"grant": True}, reason="journal_pin")
        self.reject(j, {"grant": True}, reason="journal_pin")
        self.reject(finding(j, "license_contract", evidence_kind="invented text"),
                    reason="status_evidence_mismatch")
        self.reject(finding(j, "quality_freshness", receipt="raw data"), reason="finding_receipt")

    def test_incomplete_or_unexpected_combination(self):
        j = fixture()
        self.reject(replace(j, scope=m.Scope((), None)), reason="scope_shape")
        self.reject(replace(j, scope=m.Scope((key(),), m.COMBINATION_PURPOSE)),
                    reason="unexpected_combination")


if __name__ == "__main__":
    unittest.main()
