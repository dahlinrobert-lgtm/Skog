"""Pre-inference integrity tests only; never classify the new title packet."""
import copy
import unittest

from scripts import diary_nature_title_d25_preregistration as plan


class PreregistrationTests(unittest.TestCase):
    def setUp(self):
        self.packet = plan.decode(plan.read_pinned(plan.PACKET), plan.PACKET)
        self.labels = plan.decode(plan.read_pinned(plan.LABELS), plan.LABELS)

    def rejected(self, edit_packet=lambda b: None, edit_labels=lambda b: None):
        p, l = copy.deepcopy(self.packet), copy.deepcopy(self.labels)
        edit_packet(p)
        edit_labels(l)
        with self.assertRaises(ValueError):
            plan.validate_packet(p, l)

    def test_pins_and_counts_no_inference(self):
        r = plan.report()
        self.assertEqual(r["cases"], 96)
        self.assertEqual(r["provisional_class_counts"], {"CANDIDATE": 36, "REVIEW": 36, "NO_SIGNAL": 24})
        self.assertEqual(r["exact_normalized_development_overlap"], 0)
        self.assertEqual(r["pinned_files"], 8)
        self.assertEqual(r["new_fixture_inference_count"], 0)
        self.assertFalse(r["independent_review"])
        self.assertEqual(r["quality_result"], "HOLD")
        self.assertTrue(all(v is False for k, v in r.items() if k.endswith("_allowed")))

    def test_title_only_packet(self):
        self.rejected(edit_packet=lambda b: b["cases"][0].update(gold="REVIEW"))
        self.rejected(edit_packet=lambda b: b["cases"][0].update(prediction="CANDIDATE"))

    def test_duplicate_title_and_order(self):
        self.rejected(edit_packet=lambda b: b["cases"][1].update(title=b["cases"][0]["title"].upper()))
        self.rejected(edit_labels=lambda b: b["cases"].reverse())

    def test_invalid_title(self):
        for title in ("", "x" * 513, "åter\u200bvåtning", None):
            self.rejected(edit_packet=lambda b: b["cases"][0].update(title=title))

    def test_independent_status_cannot_be_forged(self):
        self.rejected(edit_labels=lambda b: b.update(review_status="independent"))
        self.rejected(edit_labels=lambda b: b.update(title_packet_sha256="0" * 64))

    def test_label_misbound_and_unknown_topic(self):
        self.rejected(edit_labels=lambda b: b["cases"][0].update(id="J999"))
        self.rejected(edit_labels=lambda b: b["cases"][0].update(topics=["other"]))

    def test_label_drop_and_schema(self):
        self.rejected(edit_labels=lambda b: b["cases"].pop())
        self.rejected(edit_packet=lambda b: b.update(schema=True))

    def test_raw_pin_and_size(self):
        raw = plan.read_pinned(plan.PACKET)
        for changed in (raw + b"\n", b"", b"a" * (plan.MAX_BYTES + 1), raw.decode()):
            with self.assertRaises(ValueError):
                plan.decode(changed, plan.PACKET)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            plan._pairs([("title", "a"), ("title", "b")])

    def test_thresholds_are_not_scores(self):
        self.assertEqual(plan.MIN_PERCENT["candidate_precision"], 90)
        self.assertEqual(plan.MIN_PERCENT["candidate_recall"], 80)
        self.assertEqual(plan.MAX_COUNTS["negative_or_admin_or_mixed_to_candidate"], 0)
        self.assertNotIn("precision", plan.report())


if __name__ == "__main__":
    unittest.main()
