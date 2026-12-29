"""Invented noncontiguous subset, no actual reviewer rows or inference."""
import copy
import json
import unittest
from unittest.mock import patch

from scripts import diary_nature_title_d25_advisory_intake as a
from scripts import diary_nature_title_d25_review_intake as i


class AdvisoryIntakeTests(unittest.TestCase):
    def setUp(self):
        self.packet = {"schema": 1, "id": "synthetic-d25-advisory-subset-v1",
                       "cases": [{"id": x, "title": "Synthetic " + x}
                                 for x in ("J002", "J011", "J092")]}
        self.subset = self.raw(self.packet)
        self.pin = i.sha(self.subset)
        self.rubric = "b"*64
        self.review = {"schema": 1, "packet_sha256": self.pin, "rubric_sha256": self.rubric,
                       "reviewer": {"alias": "test", "role": "synthetic"},
                       "attestation": dict(i.ATTEST),
                       "rows": [{"id": x["id"], "disposition": "NO_SIGNAL",
                                 "stratum": "unrelated", "topics": [], "uncertain": False,
                                 "rationale": "Invented"} for x in self.packet["cases"]]}

    def raw(self, x):
        return json.dumps(x).encode()

    def check(self, raw=None):
        return a.validate_subset_receipt(self.raw(self.review) if raw is None else raw,
                                         self.subset, self.pin, self.rubric)

    def test_exact_noncontiguous_pass_only_advisory(self):
        r = self.check()
        self.assertTrue(r["structural_pass"])
        self.assertEqual(r["rows"], 3)
        self.assertEqual(r["independent_accepted"], 0)
        self.assertEqual(r["decision"], "HOLD")
        self.assertFalse(r["scoring_allowed"])

    def test_sequential_ids_even_with_matching_count_and_pin_reject(self):
        for j, r in enumerate(self.review["rows"], 1):
            r["id"] = f"J{j:03}"
        with self.assertRaisesRegex(ValueError, "ordered review identity"):
            self.check()

    def test_missing_uncertain_reject(self):
        self.review["rows"][0].pop("uncertain")
        with self.assertRaisesRegex(ValueError, "exact keys"):
            self.check()

    def test_duplicate_uncertain_reject(self):
        raw = self.raw(self.review).replace(b'"uncertain": false', b'"uncertain": false, "uncertain": false', 1)
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.check(raw)

    def test_wrong_owner_pin_or_mutation_reject(self):
        with self.assertRaisesRegex(ValueError, "owner subset pin"):
            a.validate_subset_receipt(self.raw(self.review), self.subset+b" ", self.pin, self.rubric)

    def test_missing_extra_reordered_rows_reject(self):
        old = copy.deepcopy(self.review["rows"])
        for rows in (old[:-1], old[::-1], old+[old[0]], [old[0]]*3):
            self.review["rows"] = rows
            with self.assertRaises(ValueError):
                self.check()

    def test_unrecreated_owner_subset_reject(self):
        with patch.object(a.scope, "prepare_advisory_scope",
                          return_value=({"subset_sha256": self.pin}, self.subset)):
            with self.assertRaisesRegex(ValueError, "owner subset differs"):
                a.stage_advisory_receipt(self.raw(self.review), b"one", b"two", self.subset+b" ")


if __name__ == "__main__":
    unittest.main()
