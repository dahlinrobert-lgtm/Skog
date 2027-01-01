"""Offline regression for B15c.3a-R; no real user evidence."""
from collections import Counter
from pathlib import Path
import unittest
import recognition_plan_r as r
import recognition_plan as old

ROOT = Path(__file__).resolve().parents[4]

class RevisedRecognitionTests(unittest.TestCase):
    def mock(self):
        return [{"slot_id": x["slot_id"], "cell_id": x["cell_id"],
                 "mock_category_choice": "MOCK_" + x["candidate"],
                 "mock_interpretation": "MOCK_SAFE", "mock_readability": "MOCK_READABLE"}
                for x in r.schedule()]

    def test_exact_legacy_and_parent(self):
        r.verify_legacy(Path(old.__file__).read_bytes())
        q = r.plan(lambda p: old.parent.read_local(ROOT, p))
        self.assertEqual(len(q["upstream_source_pins"]), 13)
        self.assertEqual(q["planned_assignments"], 144)

    def test_legacy_mutation_denied(self):
        with self.assertRaises(ValueError):
            r.verify_legacy(Path(old.__file__).read_bytes() + b" ")

    def test_assignment_unchanged_except_position(self):
        normalize = lambda rows: sorted(tuple(sorted((k,v) for k,v in x.items() if k != "uncued_position")) for x in rows)
        self.assertEqual(normalize(r.schedule()), normalize(old.schedule()))

    def test_joint_cell_position_balance(self):
        counts = Counter((x["block"],x["uncued_position"],x["scale"],x["background"]) for x in r.schedule())
        self.assertEqual(len(counts),144)
        self.assertEqual(set(counts.values()),{1})
        self.assertEqual(r.diagnostics(r.schedule())["position_sizes"],[[8,8]]*9)

    def test_motif_position_tradeoff(self):
        d = r.diagnostics(r.schedule())
        self.assertEqual((d["motif_positions_covered"],d["motif_position_max"],d["motif_positions_at_three"]), (81,3,2))
        self.assertEqual(d["same_position_cell_repeats"],1)
        self.assertEqual(r.diagnostics(old.schedule())["same_position_cell_repeats"],18)

    def test_historical_size_imbalance(self):
        d = r.diagnostics(old.schedule())
        self.assertEqual(d["position_sizes"][0],[4,12])
        self.assertEqual(d["position_sizes"][-1],[13,3])

    def test_bad_order_and_old_order_denied(self):
        old_order=tuple(tuple(tuple((s+b+p)%9 for p in range(9)) for s in range(8)) for b in range(2))
        with self.assertRaises(ValueError):
            r.schedule(old_order)
        for invalid in ((), ((0,),), (((0,)*9,)*8,)*2, (((False,1,2,3,4,5,6,7,8),)*8,)*2):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                r.schedule(invalid)

    def test_neutral_questions_and_scenario_coverage(self):
        q = r.plan(lambda p: old.parent.read_local(ROOT,p))
        self.assertEqual(q["neutral_uncued"], "Vad tror du att symbolen betyder?")
        self.assertEqual(len(q["proposed_scenarios"]),8)
        self.assertEqual({m for x in q["proposed_scenarios"] for m in x["motifs"]},set(old.MOTIF_IDS))
        self.assertTrue(all(x["status"]=="NOT_RUN" and x["question"]!=x["reviewer_only_target"] for x in q["proposed_scenarios"]))
        self.assertEqual(q["phase_order"],["all-nine-uncued","all-nine-labelled-status"])
        self.assertFalse(q["free_text_collection_allowed"])

    def test_perfect_mock_stays_hold(self):
        q=r.score_mock(self.mock(),r.REVISION)
        self.assertEqual(q["release"],"HOLD")
        self.assertEqual(q["actual_host"],"HOLD")
        self.assertEqual(q["threshold_role"],"PROPOSED_TRIAGE_ONLY")
        self.assertEqual(q["human_observations"],0)
        self.assertFalse(q["owner_protocol_approved"])

    def test_critical_and_unknown_data(self):
        rows=self.mock()
        rows[0]["mock_interpretation"]="MOCK_CRITICAL_CONFUSION"
        key=r.schedule()[0]["candidate"]
        self.assertEqual(r.score_mock(rows,r.REVISION)["by_motif"][key]["screening"],"MOCK_REWORK")
        for rev in ("B15c.3a",None):
            with self.assertRaises(ValueError):
                r.score_mock(rows,rev)
        with self.assertRaises(ValueError):
            r.score_mock(rows[:-1],r.REVISION)
        rows[0]["free_text"]="synthetic"
        with self.assertRaises(ValueError):
            r.score_mock(rows,r.REVISION)

if __name__=="__main__":
    unittest.main()
