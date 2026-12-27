"""No inference on frozen D2.5 titles. Invented receipt rows are not D2.5 gold."""
import copy
import json
import unittest

from scripts import diary_nature_title_d25_review_intake as m

PACKET = "a"*64
RUBRIC = "b"*64
IDS = ["TEST-1", "TEST-2", "TEST-3"]


def raw(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()


def row(i, disposition, stratum, topics=(), uncertain=False):
    return {"id": i, "disposition": disposition, "stratum": stratum, "topics": list(topics),
            "uncertain": uncertain, "rationale": "Invented contract-test rationale."}


class ReviewIntakeTests(unittest.TestCase):
    def setUp(self):
        self.review = {"schema": 1, "packet_sha256": PACKET, "rubric_sha256": RUBRIC,
                       "reviewer": {"alias": "test-reviewer", "role": "synthetic test"},
                       "attestation": dict(m.ATTEST),
                       "rows": [row(IDS[0], "CANDIDATE", "explicit", ["burn"]),
                                row(IDS[1], "REVIEW", "ambiguous", uncertain=True),
                                row(IDS[2], "NO_SIGNAL", "unrelated")]}
        self.draft = [{"id": IDS[0], "gold": "CANDIDATE", "stratum": "explicit", "topics": ["burn"]},
                      {"id": IDS[1], "gold": "REVIEW", "stratum": "ambiguous", "topics": []},
                      {"id": IDS[2], "gold": "REVIEW", "stratum": "mixed", "topics": []}]

    def evaluate(self, adj=None):
        return m.reconcile(raw(self.review), raw(self.draft), PACKET, IDS, RUBRIC,
                           raw(adj) if adj is not None else None)

    def adjudication(self):
        return {"schema": 1, "packet_sha256": PACKET, "rubric_sha256": RUBRIC,
                "review_sha256": m.sha(raw(self.review)), "draft_sha256": m.sha(raw(self.draft)),
                "adjudicator": {"alias": "test-other", "role": "synthetic test"},
                "attestation": dict(m.ADJ_ATTEST),
                "rows": [row(IDS[1], "REVIEW", "ambiguous"),
                         row(IDS[2], "NO_SIGNAL", "unrelated")]}

    def test_title_packet_pin_no_review_or_inference(self):
        r = m.packet_info()
        self.assertEqual(r["cases"], 96)
        self.assertEqual(r["packet_sha256"], m.pre.PINS[m.pre.PACKET])
        self.assertEqual(r["rubric_sha256"], m.RUBRIC_SHA)
        self.assertFalse(r["review_received"])
        self.assertEqual(r["inference_count"], 0)

    def test_disagreements_and_uncertainty_hold(self):
        r = self.evaluate()
        self.assertEqual(r["disputed_ids"], IDS[1:])
        self.assertEqual(r["unresolved_ids"], IDS[1:])
        self.assertIsNone(r["proposed_gold_sha256"])
        self.assertFalse(r["scoring_allowed"])

    def test_adjudication_exact_bindings_never_grants_authority(self):
        r = self.evaluate(self.adjudication())
        self.assertEqual(r["unresolved_ids"], [])
        self.assertEqual(len(r["proposed_gold_sha256"]), 64)
        self.assertFalse(r["denominators_structurally_complete"])
        self.assertFalse(r["independence_verified"])
        self.assertFalse(r["gold_frozen"])
        self.assertFalse(r["scoring_allowed"])
        self.assertEqual(r["inference_count"], 0)

    def test_missing_duplicate_reordered_extra_rows(self):
        original = self.review["rows"]
        for rows in (original[:-1], [original[0]]*3, original[::-1], original+[original[0]]):
            self.review["rows"] = rows
            with self.assertRaises(ValueError):
                self.evaluate()

    def test_wrong_packet_rubric_and_attestation(self):
        original = copy.deepcopy(self.review)
        for key in ("packet_sha256", "rubric_sha256", "attestation"):
            self.review = copy.deepcopy(original)
            self.review[key] = {} if key == "attestation" else "0"*64
            with self.assertRaises(ValueError):
                self.evaluate()
        self.review = original
        self.review["attestation"]["no_provisional_labels"] = 1
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_bad_labels_or_extra_fields(self):
        original = copy.deepcopy(self.review)
        for changes in ({"topics": ["burn", "burn"]}, {"topics": ["unknown"]},
                        {"uncertain": True}, {"stratum": "multitag"}, {"rationale": ""},
                        {"authority": True}, {"topics": []}):
            self.review = copy.deepcopy(original)
            self.review["rows"][0].update(changes)
            with self.assertRaises(ValueError):
                self.evaluate()

    def test_adjudication_wrong_hash_identity_or_missing_dispute(self):
        for key, value in (("review_sha256", "0"*64), ("draft_sha256", "0"*64),
                           ("rubric_sha256", "0"*64), ("adjudicator", self.review["reviewer"]),
                           ("rows", [])):
            a = self.adjudication()
            a[key] = value
            with self.assertRaises(ValueError):
                self.evaluate(a)

    def test_uncertain_adjudication_refuses(self):
        a = self.adjudication()
        a["rows"][0]["uncertain"] = True
        with self.assertRaises(ValueError):
            self.evaluate(a)

    def test_fake_receipt_cannot_bind_actual_packet(self):
        with self.assertRaises(ValueError):
            m.stage_pinned_receipt(raw(self.review))

    def test_complete_denominators_still_hold(self):
        rows = [row("X1", "CANDIDATE", "explicit", ["burn"]),
                row("X2", "CANDIDATE", "paraphrase", ["wetland"]),
                row("X3", "CANDIDATE", "multitag", ["watercourse", "forest_care", "habitat_care", "area_protection"])]
        for i, stratum in enumerate(("negative", "administrative", "mixed", "ambiguous",
                                     "conventional", "lexical", "unrelated"), 4):
            rows.append(row(f"X{i}", "REVIEW" if i < 8 else "NO_SIGNAL", stratum))
        self.review["rows"] = rows
        draft = [{"id": r["id"], "gold": r["disposition"], "stratum": r["stratum"],
                  "topics": r["topics"]} for r in rows]
        r = m.reconcile(raw(self.review), raw(draft), PACKET, [r["id"] for r in rows], RUBRIC)
        self.assertTrue(r["denominators_structurally_complete"])
        self.assertFalse(r["scoring_allowed"])
        self.assertFalse(r["gold_frozen"])

    def test_json_duplicate_nonfinite_or_bound(self):
        for bad in (b'{"schema":1,"schema":1}', b'{"a":NaN}', b" "* (m.MAX_RECEIPT+1), b"\xff"):
            with self.assertRaises(ValueError):
                m.decode(bad)

    def test_draft_topic_order_does_not_create_dispute(self):
        self.review["rows"][0] = row(IDS[0], "CANDIDATE", "multitag", ["burn", "wetland"])
        self.draft[0].update(stratum="multitag", topics=["wetland", "burn"])
        self.assertEqual(self.evaluate()["disputed_ids"], IDS[1:])


if __name__ == "__main__":
    unittest.main()
