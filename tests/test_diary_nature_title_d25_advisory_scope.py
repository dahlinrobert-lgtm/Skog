"""Invented cases for the advisory-only scope; no classifier inference."""
import copy
import json
import unittest
from unittest.mock import patch

from scripts import diary_nature_title_d25_advisory_scope as s
from scripts import diary_nature_title_d25_review_intake as i


class AdvisoryScopeTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["T1", "T2", "T3", "T4"]
        self.packet = {"cases": [{"id": x, "title": "Synthetic " + x} for x in self.ids]}
        self.p, self.r = "a"*64, "b"*64
        self.draft = [{"id": x, "gold": "NO_SIGNAL", "stratum": "unrelated", "topics": []}
                      for x in self.ids]
        def receipt(alias):
            return {"schema": 1, "packet_sha256": self.p, "rubric_sha256": self.r,
                    "reviewer": {"alias": alias, "role": "synthetic"},
                    "attestation": dict(i.ATTEST),
                    "rows": [{"id": x, "disposition": "NO_SIGNAL", "stratum": "unrelated",
                              "topics": [], "uncertain": False, "rationale": "Invented"}
                             for x in self.ids]}
        self.a, self.b = receipt("a"), receipt("b")

    def raw(self, x):
        return json.dumps(x).encode()

    def run_scope(self):
        return s._derive(self.raw(self.a), self.raw(self.b), self.packet,
                         self.p, self.r, self.draft)

    def test_partition_and_no_label_leak(self):
        self.a["rows"][0].update(disposition="REVIEW", stratum="ambiguous", uncertain=True)
        self.b["rows"][1].update(disposition="CANDIDATE", stratum="explicit", topics=["burn"])
        self.a["rows"][2].update(disposition="REVIEW", stratum="mixed")
        self.b["rows"][2].update(disposition="REVIEW", stratum="mixed")
        self.draft[2].update(gold="REVIEW", stratum="mixed")
        owner, raw = self.run_scope()
        self.assertEqual(owner["primary_required_ids"], ["T1"])
        self.assertEqual(owner["supplemental_ids"], ["T2", "T3"])
        self.assertEqual(owner["advisory_subset_ids"], self.ids[:3])
        self.assertEqual(owner["subset_sha256"], i.sha(raw))
        self.assertEqual(json.loads(raw)["cases"], self.packet["cases"][:3])
        self.assertEqual(owner["full_independent_coverage_required"], 4)
        self.assertEqual(owner["independent_accepted"], 0)
        for key in ("dispatch_allowed", "gold_frozen", "scoring_allowed", "production_allowed"):
            self.assertFalse(owner[key])

    def test_no_disagreement_still_hold(self):
        owner, raw = self.run_scope()
        self.assertEqual(json.loads(raw)["cases"], [])
        self.assertEqual(owner["decision"], "HOLD")
        self.assertEqual(owner["full_independent_coverage_required"], 4)

    def test_same_receipt_rejected(self):
        self.b = copy.deepcopy(self.a)
        with self.assertRaises(ValueError):
            self.run_scope()

    def test_invalid_second_receipt_stops_before_draft(self):
        with patch.object(i, "_packet", return_value=(b"packet", self.packet)), \
             patch.object(i.pre, "read_pinned") as draft_read:
            self.a["packet_sha256"] = i.sha(b"packet")
            self.a["rubric_sha256"] = i.RUBRIC_SHA
            with self.assertRaises(ValueError):
                s.prepare_advisory_scope(self.raw(self.a), self.raw(self.b))
            draft_read.assert_not_called()

    def test_reordered_or_missing_rows_rejected(self):
        original = self.b["rows"]
        for rows in (original[::-1], original[:-1]):
            self.b["rows"] = rows
            with self.assertRaises(ValueError):
                self.run_scope()

    def test_deterministic_binding(self):
        self.a["rows"][0].update(disposition="REVIEW", stratum="ambiguous")
        one = self.run_scope()
        self.assertEqual(one, self.run_scope())
        self.a["rows"][0]["rationale"] = "Another invented reason"
        two = self.run_scope()
        self.assertEqual(one[1], two[1])
        self.assertNotEqual(one[0]["primary_receipt_sha256"], two[0]["primary_receipt_sha256"])


if __name__ == "__main__":
    unittest.main()
