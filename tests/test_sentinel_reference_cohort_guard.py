from dataclasses import replace
from datetime import date
import unittest

from scripts.sentinel_reference_cohort_guard import (
    MAX_ROWS, SyntheticCohortRow, audit_synthetic_cohort,
)
from scripts.sentinel_reference_eligibility import SyntheticReference


def row(key, split="test", cls="negative_stable", **changes):
    year = {"development": 2018, "calibration": 2019, "test": 2020}[split]
    stable = cls == "negative_stable"
    after_state = {"negative_stable": "unchanged_forest", "positive_harvest": "harvest",
                   "other_change": "other_change", "indeterminate": "uncertain"}[cls]
    ref = SyntheticReference(
        source="independent_aerial", requested_class=cls,
        before=date(year, 5 if stable else 6, 1),
        after=date(year, 9 if stable else 7, 1),
        window_start=date(year, 6, 1), window_end=date(year, 8, 1),
        before_state="unchanged_forest", after_state=after_state,
        independent_verified=True, product_provenance_verified=True, rights_verified=True,
        actual_acquisition_dates_verified=True, same_area_coverage_verified=True,
        temporal_adequacy_reviewed=True, blinded_selection=True, blinded_review=True,
        reviewer_agreement=True, stability_over_window_verified=stable,
    )
    return replace(SyntheticCohortRow(key, split, "unit-"+key, "evidence-"+key,
                                     ("block-"+key,), ("before-"+key, "after-"+key), ref), **changes)


def cohort():
    return (row("dev", "development"), row("cal", "calibration"),
            row("pos", cls="positive_harvest"), row("neg"),
            row("other", cls="other_change"), row("uncertain", cls="indeterminate"))


class CohortGuard(unittest.TestCase):
    def audit(self, *rows):
        result = audit_synthetic_cohort(rows, confirm_synthetic=True)
        self.assertFalse(result["statistical_independence_verified"])
        self.assertFalse(result["real_reference_verified"])
        self.assertFalse(result["model_evaluation_authorized"])
        return result

    def test_denominator_excludes_other_change_and_indeterminate(self):
        result = self.audit(*cohort())
        self.assertEqual(result["test_binary_candidate_group_count"], 2)
        self.assertEqual(result["partitions"]["test"]["rows"], 4)
        self.assertEqual(result["partitions"]["test"]["abstaining_groups"], 1)
        self.assertEqual(result["partitions"]["test"]["candidate_group_classes"]["other_change"], 1)
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["row_count"], 6)
        self.assertEqual(result["dependency_group_count"], 6)

    def test_duplicate_row_id_rejected_even_identical(self):
        with self.assertRaises(ValueError):
            self.audit(row("a"), row("a"))

    def test_same_unit_counts_once_not_twice(self):
        result = self.audit(*cohort(), row("copy", unit_id="unit-pos", cls="positive_harvest"))
        self.assertEqual(result["row_count"], 7)
        self.assertEqual(result["dependency_group_count"], 6)
        self.assertEqual(result["test_binary_candidate_group_count"], 2)

    def test_evidence_block_and_acquisition_each_link_across_splits(self):
        for field, value in (("unit_id", "unit-dev"), ("evidence_id", "evidence-dev"),
                             ("spatial_blocks", ("new", "block-dev")),
                             ("acquisition_ids", ("new", "before-dev"))):
            with self.subTest(field=field):
                result = self.audit(*cohort(), row("link", **{field: value}))
                self.assertEqual(result["cross_split_group_count"], 1)
                self.assertIsNone(result["test_binary_candidate_group_count"])
                self.assertIn("cross_split_group_leakage", result["blockers"])

    def test_transitive_link_with_indeterminate_bridge(self):
        bridge = row("bridge", cls="indeterminate", spatial_blocks=("block-dev",),
                     acquisition_ids=("before-neg", "unique"))
        result = self.audit(*cohort(), bridge)
        leaked = [g for g in result["groups"] if g["status"] == "cross_split_leakage"]
        self.assertEqual(len(leaked), 1)
        self.assertEqual(leaked[0]["rows"], ["bridge", "dev", "neg"])
        self.assertIsNone(result["test_binary_candidate_group_count"])

    def test_mixed_class_component_abstains_as_whole(self):
        result = self.audit(*cohort(), row("conflict", unit_id="unit-pos"))
        self.assertEqual(result["partitions"]["test"]["candidate_group_classes"]["positive_harvest"], 0)
        self.assertEqual(result["partitions"]["test"]["abstaining_groups"], 2)
        self.assertIsNone(result["test_binary_candidate_group_count"])

    def test_failed_eligibility_cannot_promote_group(self):
        bad = row("bad", unit_id="unit-neg")
        bad = replace(bad, reference=replace(bad.reference, rights_verified=False))
        result = self.audit(*cohort(), bad)
        self.assertEqual(result["row_reviews"]["bad"]["fixture_class"], "indeterminate")
        self.assertIn("rights", result["row_reviews"]["bad"]["reason_codes"])
        self.assertIsNone(result["test_binary_candidate_group_count"])

    def test_time_touch_overlap_or_reverse_blocks_even_distinct_groups(self):
        base = row("dev2", "development")
        for year in (2020, 2021):
            ref = replace(base.reference, before=date(year, 4, 1),
                          after=date(year, 5, 1) if year == 2020 else date(year, 9, 1),
                          window_start=date(year, 4, 2), window_end=date(year, 4, 30))
            result = self.audit(replace(base, reference=ref), *cohort()[2:])
            self.assertEqual(result["cross_split_group_count"], 0)
            self.assertIn(["development", "test"], result["temporal_violations"])
            self.assertIsNone(result["test_binary_candidate_group_count"])

    def test_window_extends_beyond_observations(self):
        dev = row("dev2", "development", "positive_harvest")
        dev = replace(dev, reference=replace(dev.reference, window_end=date(2020, 5, 1)))
        result = self.audit(dev, *cohort()[2:])
        self.assertIn(["development", "test"], result["temporal_violations"])

    def test_missing_split_or_binary_class(self):
        self.assertIn("missing_development_or_test", self.audit(row("a"))["blockers"])
        self.assertIn("missing_positive_or_negative_test_group",
                      self.audit(row("dev", "development"), row("a"))["blockers"])

    def test_order_invariant_and_namespaced_keys(self):
        # Same string in different key namespaces must not link.
        rows = cohort() + (row("extra", evidence_id="unit-dev"),)
        self.assertEqual(self.audit(*rows), self.audit(*reversed(rows)))
        self.assertEqual(self.audit(*rows)["cross_split_group_count"], 0)

    def test_every_row_accounted_for(self):
        result = self.audit(*cohort(), row("leak", unit_id="unit-dev"))
        self.assertEqual(sum(p["rows"] for p in result["partitions"].values()), result["row_count"])
        self.assertEqual(sum(len(g["rows"]) for g in result["groups"]), result["row_count"])
        for p in result["partitions"].values():
            self.assertEqual(sum(p["row_classes"].values()), p["rows"])

    def test_malformed_and_bounds_fail_closed(self):
        for changes in ({"row_id": "bad space"}, {"unit_id": ""},
                        {"spatial_blocks": ()}, {"spatial_blocks": ("a", "a")},
                        {"acquisition_ids": ("a",)}, {"acquisition_ids": ["a", "b"]},
                        {"acquisition_ids": tuple(str(i) for i in range(17))},
                        {"split": "training"}, {"reference": {}}, {"evidence_id": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.audit(replace(row("a"), **changes))
        for bad in ((), [row("a")], (row("a"),) * (MAX_ROWS + 1)):
            with self.assertRaises(ValueError):
                audit_synthetic_cohort(bad, confirm_synthetic=True)
        with self.assertRaises(ValueError):
            audit_synthetic_cohort((row("a"),), confirm_synthetic=1)


if __name__ == "__main__":
    unittest.main()
