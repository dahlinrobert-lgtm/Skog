from dataclasses import replace
from itertools import product
import unittest

from scripts.sentinel_fusion_combination_stress_synthetic import (
    SyntheticAcquisitionAlias, review_synthetic_combinations,
)
from test_sentinel_fusion_source_receipts_synthetic import (
    P, C, SLOTS, POLICY, receipt, optical, ortho, laser, mosaic, ref,
)


SOURCES = ("sentinel2_l2a", "ordinary_orthophoto", "laser_tree_height", "satmosaik")
REQUIRED = {"A": (0,), "B": (0, 1), "C": (0, 2), "D": (0, 1, 2)}
STATES = ("qualified_metadata", "missing", "unknown", "candidate_overlap", "unsupported")
# Independent explicit dominance oracle for five fixture states.
RANK = {"unsupported": 0, "missing": 1, "unknown": 2, "candidate_overlap": 3,
        "qualified_metadata": 4}


def fixtures():
    return (optical(), ortho("input","2024-05-01"), laser(), mosaic())


def case_rows(states):
    rows = []
    for source, payload, state in zip(SOURCES, fixtures(), states):
        if state == "missing":
            continue
        if state == "unknown":
            if source == "sentinel2_l2a":
                payload = replace(payload, after=replace(payload.after, footprint="unknown"))
            elif source == "ordinary_orthophoto":
                payload = replace(payload, full_same_area_coverage=False)
            elif source == "laser_tree_height":
                payload = replace(payload, footprint="unknown")
            else:
                payload = replace(payload, geographic_qa_confirmed=False)
        rights = {"candidate_overlap": "documentary", "unsupported": "denied"}.get(state, "fixture_allowed")
        rows.append(receipt(source, payload, rights=rights))
    return tuple(rows)


def review(rows=(), aliases=(), refs=()):
    return review_synthetic_combinations(SLOTS, POLICY, rows, aliases, refs, confirm_synthetic=True)


def valid_aliases():
    return tuple(SyntheticAcquisitionAlias(ns, key, grp) for ns,key,grp in (
        ("s2","b","g1"), ("s2","a","g2"), ("ortho","input","g3"),
        ("laser_scan","scan","g4"), ("laser_delivery","delivery","g4"),
        ("mosaic","mos","g5")))


class CombinationStressTests(unittest.TestCase):
    def test_exhaustive_625_state_cases(self):
        for states in product(STATES, repeat=4):
            with self.subTest(states=states):
                out = review(case_rows(states))
                for model, positions in REQUIRED.items():
                    r = out["models"][model]
                    expected = min((states[i] for i in positions), key=RANK.get)
                    p = next(x for x in r["outcomes"] if x["slot_id"] == P.slot_id)
                    self.assertEqual(p["metadata_status"], expected)
                    self.assertEqual(r["metadata_counts"]["not_selected"], 8)
                    self.assertEqual(sum(r["metadata_counts"].values()), 10)
                    self.assertEqual(sum(r["dependency_counts"].values()), 10)
                    self.assertEqual(p["dependency_status"], "unknown_mapping"
                                     if expected == "qualified_metadata" else "not_assessed")

    def test_benchmark_cannot_qualify_model(self):
        out = review((receipt("satmosaik", mosaic()),))
        self.assertEqual(out["benchmark_only"]["qualified_metadata"], 1)
        for r in out["models"].values():
            self.assertEqual(r["metadata_counts"]["qualified_metadata"], 0)

    def test_mapped_but_not_real_independence(self):
        out = review(case_rows(("qualified_metadata",)*4), valid_aliases())
        for r in out["models"].values():
            self.assertEqual(r["dependency_counts"]["no_known_shared_fixture_group"], 1)
        for key in ("actual_independence_verified", "actual_combination_coverage_verified",
                    "actual_reference_verified", "model_evaluation_authorized", "assets_requested",
                    "customer_publication"):
            self.assertIs(out[key], False)

    def test_cross_source_alias_dependence_only_for_models_using_it(self):
        aliases = tuple(replace(a, group="g2") if a.namespace == "ortho" else a for a in valid_aliases())
        out = review(case_rows(("qualified_metadata",)*4), aliases)
        for name in ("B","D"):
            self.assertEqual(out["models"][name]["dependency_counts"]["shared_fixture_group"], 1)
        for name in ("A","C"):
            self.assertEqual(out["models"][name]["dependency_counts"]["no_known_shared_fixture_group"], 1)

    def test_same_acquisition_across_slots_detected_without_aliases(self):
        out = review((receipt("sentinel2_l2a", optical()), receipt("sentinel2_l2a", optical(), C)))
        self.assertEqual(out["models"]["A"]["metadata_counts"]["qualified_metadata"], 2)
        self.assertEqual(out["models"]["A"]["dependency_counts"]["shared_fixture_group"], 2)

    def test_unknown_alias_not_clear(self):
        aliases = tuple(a for a in valid_aliases() if a.namespace != "laser_delivery")
        out = review(case_rows(("qualified_metadata",)*4), aliases)
        self.assertEqual(out["models"]["D"]["dependency_counts"]["unknown_mapping"], 1)

    def test_reference_reference_shared_and_reference_not_model_input(self):
        refs = (ref(ortho("shared","2024-05-01"), ortho("pafter","2025-01-01")),
                ref(ortho("shared","2024-04-01", C), ortho("cafter","2025-05-28", C), C))
        out = review(refs=refs)
        self.assertEqual(len(out["reference_diagnostics"]), 2)
        self.assertTrue(all(x["dependency_status"] == "shared_fixture_group"
                            for x in out["reference_diagnostics"]))
        self.assertEqual(out["models"]["B"]["metadata_counts"]["qualified_metadata"], 0)

    def test_cross_source_reference_alias_even_unresolved_input(self):
        refs = (ref(ortho("rb","2024-05-01"), ortho("ra","2025-01-01")),)
        rows = (receipt("laser_tree_height", replace(laser(), scan_date_association_confirmed=False)),)
        aliases = (SyntheticAcquisitionAlias("laser_scan","scan","g"),
                   SyntheticAcquisitionAlias("ortho","rb","g"))
        out = review(rows, aliases, refs)
        self.assertEqual(out["reference_diagnostics"][0]["dependency_status"], "shared_fixture_group")
        self.assertEqual(out["reference_diagnostics"][0]["status"], "synthetic_reference_interval_feasible")

    def test_alias_boundaries(self):
        rows = case_rows(("qualified_metadata",)*4)
        for aliases in ((SyntheticAcquisitionAlias("s2","unseen","g"),),
                        (valid_aliases()[0], valid_aliases()[0]),
                        (SyntheticAcquisitionAlias("s2","a","bad group"),)):
            with self.assertRaises(ValueError):
                review(rows, aliases)

    def test_malformed_receipt_and_synthetic_gate(self):
        with self.assertRaises(ValueError):
            review((receipt("laser_tree_height", optical()),))
        with self.assertRaises(ValueError):
            review_synthetic_combinations(SLOTS, POLICY, (), confirm_synthetic=False)

    def test_conflicting_dates_and_partial_footprint_are_separate(self):
        p = optical()
        p = replace(p, after=replace(p.after, first=p.before.first, last=p.before.last,
                                    footprint="partial"))
        out = review((receipt("sentinel2_l2a", p),
                      receipt("ordinary_orthophoto", ortho("in","2024-05-01"))))
        p_row = next(x for x in out["models"]["B"]["outcomes"] if x["slot_id"] == "p1")
        self.assertEqual(p_row["metadata_status"], "unsupported")
        self.assertEqual(p_row["source_statuses"]["ordinary_orthophoto"], "qualified_metadata")

    def test_order_invariant(self):
        a = case_rows(("qualified_metadata",)*4)
        self.assertEqual(review(a,valid_aliases()), review(tuple(reversed(a)),tuple(reversed(valid_aliases()))))
