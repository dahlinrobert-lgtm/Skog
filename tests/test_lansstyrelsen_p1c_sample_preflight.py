"""Metadata-only and synthetic sample budget tests; no data payload access."""
import copy
import unittest

from scripts import lansstyrelsen_p1c_sample_preflight as p


class SamplePreflightTests(unittest.TestCase):
    def setUp(self):
        self.plan = p.read_pinned(p.PLAN)
        self.manifests = {name: p.read_pinned(path) for name, path in p.SOURCES.items()}

    def reject(self, mutate):
        plan = copy.deepcopy(self.plan)
        mutate(plan)
        with self.assertRaises(ValueError):
            p.validate(plan, self.manifests)

    def test_exact_candidates_and_authority(self):
        r = p.report()
        self.assertEqual(r["candidate_metadata_bytes"], {"life2taiga": 360207, "diary": 7990770})
        self.assertEqual(r["actual_raw_bytes"], 0)
        self.assertIsNone(r["actual_frame_counts"])
        self.assertEqual(r["gates_unresolved_per_product"], 10)
        self.assertTrue(all(v is False for k, v in r.items() if k.endswith("_allowed")))

    def test_pin_scope(self):
        with self.assertRaises(ValueError):
            p.decode(b"{}", p.PLAN)
        with self.assertRaises(ValueError):
            p.read_pinned("data/lansstyrelsen-diary/state.json")
        self.reject(lambda b: b["products"]["life2taiga"]["manifest"].update(path=p.DIARY))

    def test_candidate_not_ref_substitution(self):
        self.reject(lambda b: b["products"]["life2taiga"]["candidate"].update(run_id="46804262896"))
        self.reject(lambda b: b["products"]["diary"]["candidate"].update(path="events.jsonl"))
        self.reject(lambda b: b["products"]["diary"]["excluded_siblings"].clear())

    def test_authority_zero_not_false_or_proposed(self):
        self.reject(lambda b: b["common"].update(current_authorization=True))
        self.reject(lambda b: b["common"].update(actual_attempt_budget=False))
        self.reject(lambda b: b["common"].update(actual_raw_byte_budget=360207))
        self.reject(lambda b: b["common"].update(actual_deadline_seconds=60))

    def test_no_scope_increase_or_customer_grant(self):
        self.reject(lambda b: b["products"]["diary"].update(proposed_max_exact_raw_bytes_per_separate_future_grant=34840733))
        self.reject(lambda b: b["products"]["life2taiga"].update(production_decision="PASS"))
        self.reject(lambda b: b["sample"].update(per_stratum_proposed_max=9))

    def test_exact_rank_and_repeat_order(self):
        rows = [(f"SYN-{i:04}", p.STRATA["diary"][i % 4]) for i in range(80)]
        a = p.synthetic_rank("diary", rows, 80, True)
        b = p.synthetic_rank("diary", list(reversed(rows)), 80, True)
        self.assertEqual(a, b)
        self.assertEqual(a["frame_counts"], dict.fromkeys(p.STRATA["diary"], 20))
        self.assertEqual(a["selected_count"], 32)
        self.assertEqual(len({t for values in a["selected"].values() for t in values}), 32)
        self.assertEqual(a["decision"], "HOLD")
        self.assertFalse(a["actual_sample_allowed"])

    def test_sparse_unknown_no_refill(self):
        rows = [(f"SYN-{i:04}", "geometry_object") for i in range(18)]
        rows += [("SYN-0020", "geometry_null_or_missing"), ("SYN-0021", "geometry_indeterminate")]
        a = p.synthetic_rank("life2taiga", rows, 20, True)
        self.assertEqual(a["selected_count"], 10)
        self.assertEqual(a["not_assessable"], ["geometry_nonobject"])
        self.assertEqual(a["selected"]["geometry_null_or_missing"], ["SYN-0020"])
        self.assertEqual(a["selected"]["geometry_indeterminate"], ["SYN-0021"])

    def test_explicit_synthetic_empty_not_authority(self):
        r = p.synthetic_rank("diary", [], 0, True)
        self.assertEqual(r["selected_count"], 0)
        self.assertEqual(len(r["not_assessable"]), 4)
        self.assertEqual(r["decision"], "HOLD")

    def test_bad_frame_holds(self):
        rows = [("SYN-0001", "both")]
        for args in [(rows, 2, True), (rows, 1, False), (rows, True, True),
                     (rows + rows, 2, True), ([("actual-case", "both")], 1, True),
                     ([("SYN-0001", "geometry_object")], 1, True),
                     ([(f"SYN-{i:04}", "both") for i in range(257)], 257, True)]:
            with self.subTest(args=args[:2]):
                with self.assertRaises(ValueError):
                    p.synthetic_rank("diary", *args)

    def test_unknown_counts_and_review_remain_null(self):
        self.reject(lambda b: b["common"].update(actual_expected_frame_rows=0))
        self.reject(lambda b: b["sample"].update(actual_key_commitment="made-up"))
        self.reject(lambda b: b["common"].update(independent_reviewer="same-author"))

    def test_git_document_pin_and_duplicate_key(self):
        with self.assertRaises(ValueError):
            p._pairs([("scope", "metadata"), ("scope", "payload")])
        self.assertEqual(len(self.manifests["life2taiga"]["records"]), 27)
        self.assertEqual(len(self.manifests["diary"]["records"]), 20)


if __name__ == "__main__":
    unittest.main()
