"""Frozen synthetic D2.3 evaluation: tests lock observed results, not quality."""
import unittest
from unittest.mock import patch

from scripts import diary_nature_title_holdout_rehearsal as h
from scripts import diary_nature_title_taxonomy_rehearsal as taxonomy
from tests.test_diary_nature_title_taxonomy_rehearsal import CASES


class HoldoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = h.load_frozen()
        cls.r = h.report()

    def test_pins_and_disjoint_development_titles(self):
        self.assertEqual(len(self.rows), 76)
        a = {taxonomy.normalize(t) for _, t, _ in CASES}
        b = {taxonomy.normalize(r["title"]) for r in self.rows}
        self.assertEqual(len(b), 76)
        self.assertFalse(a & b)
        self.assertEqual(h.digest(h.FIXTURE.read_bytes()), h.FIXTURE_SHA256)
        self.assertEqual(taxonomy.VERSION, h.CLASSIFIER_VERSION)

    def test_reject_changed_fixture_and_classifier(self):
        original = h.FIXTURE.read_bytes()
        for blob in (original + b"\n", original[:-1], b"{}", b"", None):
            with self.subTest(blob_type=type(blob).__name__):
                with self.assertRaises(ValueError):
                    h.decode_frozen(blob)
        with patch.object(h, "CLASSIFIER_SHA256", "0" * 64):
            with self.assertRaises(ValueError):
                h.load_frozen()

    def test_confusion_matrix_known_errors_not_quality_gate_pass(self):
        self.assertEqual(self.r["matrix"], {
            "CANDIDATE": {"CANDIDATE": 18, "REVIEW": 2, "NO_SIGNAL": 14},
            "REVIEW": {"CANDIDATE": 7, "REVIEW": 14, "NO_SIGNAL": 3},
            "NO_SIGNAL": {"CANDIDATE": 0, "REVIEW": 2, "NO_SIGNAL": 16}})
        self.assertEqual(self.r["predicted_totals"], {"CANDIDATE": 25, "REVIEW": 18, "NO_SIGNAL": 33})
        self.assertEqual(len(self.r["disagreements"]), 28)
        self.assertFalse(self.r["production_qualified"])

    def test_explicit_metric_denominators(self):
        expected = {"candidate_precision": (18, 25), "candidate_recall": (18, 34),
                    "positive_triage_recall": (20, 34), "positive_no_signal": (14, 34),
                    "review_capture": (14, 24), "review_unsafe_candidate": (7, 24),
                    "review_no_signal": (3, 24), "manual_review_share": (18, 76),
                    "no_signal_capture": (16, 18)}
        for name, (n, d) in expected.items():
            self.assertEqual(self.r["metrics"][name], h.fraction(n, d))
        self.assertEqual(h.fraction(0, 0), {"numerator": 0, "denominator": 0, "ratio": None})

    def test_paraphrases_and_negation_failures_retained(self):
        self.assertEqual(self.r["strata"]["paraphrase"]["predictions"],
                         {"CANDIDATE": 0, "REVIEW": 1, "NO_SIGNAL": 13})
        self.assertEqual(self.r["strata"]["negative"]["predictions"]["CANDIDATE"], 4)
        self.assertEqual(self.r["strata"]["administrative"]["predictions"]["CANDIDATE"], 3)
        unsafe = {r["id"] for r in self.r["disagreements"]
                  if r["gold"] == "REVIEW" and r["predicted"] == "CANDIDATE"}
        self.assertEqual(unsafe, {"H35", "H36", "H38", "H39", "H49", "H50", "H51"})
        self.assertEqual(self.r["strata"]["mixed"]["predictions"]["REVIEW"], 4)
        self.assertEqual(self.r["strata"]["clause"]["predictions"]["REVIEW"], 1)

    def test_positive_topic_and_multitag_metrics(self):
        tags = self.r["positive_topic_metrics"]
        self.assertEqual(tags["micro_precision"], h.fraction(22, 22))
        self.assertEqual(tags["micro_recall"], h.fraction(22, 38))
        self.assertEqual(tags["exact_set"], h.fraction(19, 34))
        self.assertEqual(tags["multitag_exact_set"], h.fraction(3, 4))
        self.assertEqual(len(self.r["tag_disagreements"]), 15)

    def test_nested_fixed_budget_and_pipeline_loss(self):
        expected = {
            "existing_2": (2, 13, 3, 2, 31, 1, 0),
            "existing_plus_direct_10": (10, 36, 11, 10, 23, 1, 2),
            "existing_plus_all_15": (15, 44, 15, 13, 19, 2, 3),
        }
        for name, (n, union, got, passed, missed, classifier_miss, duplicate) in expected.items():
            q = self.r["query_proxy"][name]
            self.assertEqual(q["phrase_count"], n)
            self.assertEqual(q["union"], union)
            self.assertEqual(q["positive_retrieval"], h.fraction(got, 34))
            self.assertEqual(q["positive_candidate_after_retrieval"], h.fraction(passed, 34))
            self.assertEqual(q["positive_missing_query"], missed)
            self.assertEqual(q["positive_retrieved_not_candidate"], classifier_miss)
            self.assertEqual(got, passed + classifier_miss)
            self.assertEqual(34, missed + classifier_miss + passed)
            self.assertEqual(q["duplicate_occurrences"], duplicate)
            self.assertEqual(sum(sum(v.values()) for v in q["per_phrase_gold_counts"].values()),
                             q["literal_match_occurrences"])

    def test_incremental_query_counts(self):
        q = self.r["query_proxy"]
        self.assertEqual(q["existing_plus_direct_10"]["increment_from_previous"],
                         {"CANDIDATE": 8, "REVIEW": 13, "NO_SIGNAL": 2})
        self.assertEqual(q["existing_plus_all_15"]["increment_from_previous"],
                         {"CANDIDATE": 4, "REVIEW": 3, "NO_SIGNAL": 1})

    def test_deterministic_and_no_authority(self):
        self.assertEqual(h.report(), self.r)
        self.assertFalse(self.r["live_query_allowed"])
        self.assertFalse(self.r["notification_allowed"])
        for row in self.rows:
            p = taxonomy.classify(row["title"])
            self.assertEqual(p.evidence_level, "title_only")
            self.assertFalse(any((p.action_confirmed, p.legal_status_confirmed,
                                  p.location_confirmed, p.notification_allowed)))


if __name__ == "__main__":
    unittest.main()
