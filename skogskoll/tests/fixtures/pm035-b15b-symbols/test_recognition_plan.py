"""Offline B15c.3 synthetic allocation and refusal-case tests."""
from collections import Counter
from pathlib import Path
import unittest

import recognition_plan as r
import acceptance_plan as p

ROOT = Path(__file__).resolve().parents[4]

class RecognitionPlanTests(unittest.TestCase):
    def make_mock(self):
        return [{"slot_id": x["slot_id"], "cell_id": x["cell_id"], "mock_category_choice": f"MOCK_{x['candidate']}",
                 "mock_interpretation": "MOCK_SAFE", "mock_readability": "MOCK_READABLE"}
                for x in r.schedule()]

    def test_exact_parent_identity_and_sources(self):
        r.verify_parent((ROOT / "skogskoll/tests/fixtures/pm035-b15b-symbols/acceptance_plan.py").read_bytes())
        q = r.plan(lambda rel: p.read_local(ROOT, rel))
        self.assertEqual(len(q["upstream_source_pins"]), 13)
        self.assertEqual((q["planned_slots"], q["planned_stimulus_cells"], q["planned_assignments"]), (16, 72, 144))

    def test_changed_parent_denied(self):
        with self.assertRaises(ValueError):
            r.verify_parent(b"not the approved parent")

    def test_changed_upstream_denied(self):
        for name in p.PINS:
            with self.subTest(source=name), self.assertRaises(ValueError):
                r.plan(lambda rel: p.read_local(ROOT, rel) + (b" " if rel == name else b""))

    def test_exact_cells_twice_and_once_per_block(self):
        rows = r.schedule()
        self.assertEqual(set(Counter(x["cell_id"] for x in rows)), {c["case_id"] for c in p.human_matrix()})
        self.assertEqual(set(Counter(x["cell_id"] for x in rows).values()), {2})
        for block in (1, 2):
            self.assertEqual(len({x["cell_id"] for x in rows if x["block"] == block}), 72)

    def test_slot_has_nine_unique_motifs_and_balanced_conditions(self):
        rows = r.schedule()
        slots = {x["slot_id"] for x in rows}
        self.assertEqual(len(slots), 16)
        for slot in slots:
            x = [v for v in rows if v["slot_id"] == slot]
            self.assertEqual({v["candidate"] for v in x}, set(r.MOTIF_IDS))
            self.assertEqual([v["uncued_position"] for v in x], list(range(1, 10)))
            self.assertEqual(sorted(Counter(v["scale"] for v in x).values()), [4, 5])
            self.assertEqual(sorted(Counter(v["background"] for v in x).values()), [2, 2, 2, 3])
            self.assertEqual(len({(v["scale"], v["background"]) for v in x}), 8)

    def test_each_motif_position_balanced(self):
        rows = r.schedule()
        for id in r.MOTIF_IDS:
            counts = Counter(v["uncued_position"] for v in rows if v["candidate"] == id)
            self.assertEqual(set(counts), set(range(1, 10)))
            self.assertEqual(sorted(counts.values()), [1, 1, 2, 2, 2, 2, 2, 2, 2])

    def test_not_run_and_two_phase(self):
        q = r.plan(lambda rel: p.read_local(ROOT, rel))
        self.assertTrue(all(x["status"] == "NOT_RUN" for x in q["assignments"]))
        self.assertEqual(q["phase_order"], ["all-nine-uncued", "all-nine-labelled-status"])
        self.assertEqual((q["participant_count"], q["human_observations"], q["actual_browser_runs"]), (0, 0, 0))
        self.assertFalse(q["owner_protocol_approved"])
        self.assertEqual(q["release"], "HOLD")

    def test_perfect_mock_still_hold(self):
        q = r.score_mock(self.make_mock())
        self.assertEqual(q["mock_assignments"], 144)
        self.assertTrue(all(v["correct"] == 16 and v["correct_1x"] == v["correct_2x"] == 8
                            and v["screening"] == "MOCK_MEETS_PROPOSAL" for v in q["by_motif"].values()))
        self.assertEqual((q["participant_count"], q["human_observations"], q["actual_browser_runs"]), (0, 0, 0))
        self.assertFalse(q["visual_acceptance"])
        self.assertEqual(q["release"], "HOLD")

    def test_critical_confusion_not_hidden_by_perfect_recognition(self):
        rows = self.make_mock()
        rows[0]["mock_interpretation"] = "MOCK_CRITICAL_CONFUSION"
        id = r.schedule()[0]["candidate"]
        q = r.score_mock(rows)["by_motif"][id]
        self.assertEqual(q["correct"], 16)
        self.assertEqual(q["labelled_critical"], 1)
        self.assertEqual(q["screening"], "MOCK_REWORK")

    def test_wrong_category_and_unreadability_distinct(self):
        rows = self.make_mock()
        candidate = r.schedule()[0]["candidate"]
        rows[0]["mock_category_choice"] = "MOCK_B1" if candidate != "B1" else "MOCK_A3"
        rows[0]["mock_readability"] = "MOCK_UNREADABLE"
        q = r.score_mock(rows)["by_motif"][candidate]
        self.assertEqual((q["correct"], q["wrong_category"], q["unreadable"], q["uncued_unsure"]), (15, 1, 1, 0))
        self.assertEqual(q["mock_confusion_counts"][rows[0]["mock_category_choice"]], 1)

    def test_small_size_failure_not_hidden_by_total(self):
        rows = self.make_mock()
        candidate = r.MOTIF_IDS[0]
        changed = 0
        for row, a in zip(rows, r.schedule()):
            if a["candidate"] == candidate and a["scale"] == 1 and changed < 3:
                row["mock_category_choice"] = "MOCK_UNSURE"
                changed += 1
        q = r.score_mock(rows)["by_motif"][candidate]
        self.assertEqual((q["correct"], q["correct_1x"], q["correct_2x"]), (13, 5, 8))
        self.assertEqual(q["screening"], "MOCK_REWORK")

    def test_incomplete_duplicate_and_unassigned_denied(self):
        rows = self.make_mock()
        with self.assertRaises(ValueError):
            r.score_mock(rows[:-1])
        rows[-1] = dict(rows[0])
        with self.assertRaises(ValueError):
            r.score_mock(rows)
        rows = self.make_mock()
        rows[0]["slot_id"] = "REAL-PERSON"
        with self.assertRaises(ValueError):
            r.score_mock(rows)

    def test_extra_personal_or_actual_fields_denied(self):
        for field in ("participant_name", "email", "actual_result", "notes"):
            rows = self.make_mock()
            rows[0][field] = "synthetic"
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.score_mock(rows)

    def test_real_or_malformed_enums_denied(self):
        for field, value in [("mock_category_choice", "A3"), ("mock_interpretation", "SAFE"),
                             ("mock_readability", True), ("mock_interpretation", "ACTUAL_CRITICAL")]:
            rows = self.make_mock()
            rows[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                r.score_mock(rows)

if __name__ == "__main__":
    unittest.main()
