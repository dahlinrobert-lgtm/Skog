from dataclasses import replace
from datetime import date
import unittest

from scripts.sentinel_reference_coastal_pilot_scope import SyntheticPilotSlot
from scripts.sentinel_fusion_metadata_match_synthetic import (
    SOURCES, SyntheticMetadataRow, synthetic_scope_digest, review_synthetic_match,
)


def slots():
    p = SyntheticPilotSlot("p1", "potential_positive", "2580", date(2024, 6, 1),
                           "s1", "pg", True, True, True)
    c = replace(p, slot_id="c1", role="potential_control", dependency_group="cg",
                matched_positive="p1")
    return (p, c)


def row(slot, source, roster=None, **changes):
    roster = slots() if roster is None else roster
    base = SyntheticMetadataRow(slot.slot_id, slot.dependency_group,
        synthetic_scope_digest(roster, confirm_synthetic=True), source,
        slot.slot_id + "-" + source, "present", "full", "matched",
        "confirmed_fixture", "fixture_allowed")
    return replace(base, **changes)


class FusionMetadataMatchTests(unittest.TestCase):
    def review(self, *rows, roster=None, confirm=True):
        return review_synthetic_match(slots() if roster is None else roster, rows,
                                      confirm_synthetic=confirm)

    def test_selected_missing_and_unfilled_reconcile(self):
        result = self.review(row(slots()[0], SOURCES[0]))
        self.assertEqual(len(result["outcomes"]), 8)
        for source, counts in result["counts_by_source"].items():
            self.assertEqual(sum(counts.values()), 10)
            self.assertEqual(counts["not_selected"], 8)
            self.assertEqual(counts["missing"], 1 if source == SOURCES[0] else 2)
        self.assertEqual(result["counts_by_source"][SOURCES[0]]["qualified_metadata"], 1)

    def test_all_qualified_is_still_only_fixture(self):
        result = self.review(*(row(s, src) for s in slots() for src in SOURCES))
        self.assertTrue(all(c["qualified_metadata"] == 2 for c in result["counts_by_source"].values()))
        for key in ("actual_selection_verified", "actual_coverage_verified",
                    "actual_acquisition_dates_verified", "actual_rights_verified",
                    "independent_reference_verified", "model_evaluation_authorized",
                    "assets_requested", "customer_publication"):
            self.assertIs(result[key], False)
        self.assertEqual(result["source_requests"], 0)

    def test_coverage_temporal_rights_separate(self):
        p = slots()[0]
        cases = (("candidate_overlap", {"coverage": "partial"}),
                 ("candidate_overlap", {"rights": "documentary"}),
                 ("candidate_overlap", {"temporal": "unknown", "acquisition_semantics": "unknown"}),
                 ("unknown", {"coverage": "unknown"}),
                 ("unsupported", {"coverage": "disjoint"}),
                 ("unsupported", {"temporal": "conflict"}),
                 ("unsupported", {"rights": "denied"}))
        for status, patch in cases:
            with self.subTest(patch=patch):
                result = self.review(row(p, SOURCES[0], **patch))
                self.assertEqual(result["counts_by_source"][SOURCES[0]][status], 1)

    def test_missing_invalid_do_not_claim_quality(self):
        p = slots()[0]
        for state in ("missing", "invalid"):
            result = self.review(row(p, SOURCES[0], metadata=state, coverage="unknown",
                temporal="unknown", acquisition_semantics="unknown", rights="unknown"))
            self.assertEqual(result["counts_by_source"][SOURCES[0]][state],
                             2 if state == "missing" else 1)
            with self.assertRaisesRegex(ValueError, "nonpresent_metadata_has_claims"):
                self.review(row(p, SOURCES[0], metadata=state))

    def test_date_match_needs_semantics(self):
        with self.assertRaisesRegex(ValueError, "unbound_temporal_match"):
            self.review(row(slots()[0], SOURCES[0], acquisition_semantics="unknown"))

    def test_stale_scope_and_wrong_group(self):
        r = row(slots()[0], SOURCES[0])
        with self.assertRaisesRegex(ValueError, "stale_scope"):
            self.review(r, roster=(slots()[0],))
        with self.assertRaisesRegex(ValueError, "group_mismatch"):
            self.review(replace(r, dependency_group="other"))
        with self.assertRaisesRegex(ValueError, "unknown_slot"):
            self.review(replace(r, slot_id="other"))

    def test_duplicate_rows_and_evidence(self):
        r = row(slots()[0], SOURCES[0])
        with self.assertRaisesRegex(ValueError, "duplicate_slot_source"):
            self.review(r, r)
        with self.assertRaisesRegex(ValueError, "duplicate_evidence_id"):
            self.review(r, row(slots()[1], SOURCES[1], evidence_id=r.evidence_id))

    def test_explicit_gate_and_existing_scope(self):
        with self.assertRaises(ValueError):
            self.review(confirm=False)
        with self.assertRaises(ValueError):
            self.review(roster=(replace(slots()[0], municipality="2581"),))
        with self.assertRaises(ValueError):
            self.review(roster=(slots()[1],))

    def test_source_enum_and_types(self):
        r = row(slots()[0], SOURCES[0])
        for patch in ({"source": "true_ortho"}, {"rights": True}, {"coverage": []},
                      {"temporal": "qualified_metadata"}, {"evidence_id": "bad value"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.review(replace(r, **patch))

    def test_order_invariant_identity_and_outcomes(self):
        rs = tuple(row(s, src) for s in slots() for src in SOURCES)
        self.assertEqual(self.review(*rs), self.review(*reversed(rs), roster=tuple(reversed(slots()))))
        self.assertNotEqual(synthetic_scope_digest(slots(), confirm_synthetic=True),
                            synthetic_scope_digest((slots()[0],), confirm_synthetic=True))

    def test_row_budget_and_shape(self):
        r = row(slots()[0], SOURCES[0])
        with self.assertRaisesRegex(ValueError, "invalid_row_budget"):
            self.review(*(r,) * 9)
        with self.assertRaisesRegex(ValueError, "invalid_fixture_row"):
            self.review({})
        with self.assertRaisesRegex(ValueError, "invalid_row_budget"):
            review_synthetic_match(slots(), [], confirm_synthetic=True)
