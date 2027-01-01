"""Offline regression for the source-only PM-035 acceptance plan."""
from pathlib import Path
import tempfile
import unittest

import acceptance_plan as p

ROOT = Path(__file__).resolve().parents[4]

class AcceptancePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {name: p.read_local(ROOT, name) for name in p.PINS}

    def plan(self):
        return p.acceptance_plan(lambda rel: self.sources[rel])

    def mock(self):
        return [{"case_id": r["case_id"], "mock_result": "MOCK_PASS"} for r in p.matrix()]

    def test_exact_pins(self):
        self.assertEqual(len(self.plan()["source_pins"]), 13)
        self.assertEqual(set(self.plan()["source_pins"]), set(p.PINS))

    def test_each_modified_source_is_denied(self):
        for name in p.PINS:
            with self.subTest(source=name):
                with self.assertRaises(ValueError):
                    p.acceptance_plan(lambda rel: self.sources[rel] + b" " if rel == name else self.sources[rel])

    def test_each_missing_source_is_denied(self):
        for name in p.PINS:
            def read(rel):
                if rel == name:
                    raise FileNotFoundError(rel)
                return self.sources[rel]
            with self.subTest(source=name):
                with self.assertRaises(FileNotFoundError):
                    p.acceptance_plan(read)

    def test_wrong_type_denied(self):
        with self.assertRaises(ValueError):
            p.acceptance_plan(lambda _: "not bytes")

    def test_unknown_path_denied(self):
        with self.assertRaises(ValueError):
            p.read_local(ROOT, "../other")

    def test_symlink_denied(self):
        rel = next(iter(p.PINS))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = root / rel
            f.parent.mkdir(parents=True)
            f.symlink_to(ROOT / rel)
            with self.assertRaises(ValueError):
                p.read_local(root, rel)

    def test_exact_browser_matrix(self):
        rows = self.plan()["browser_cases"]
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r["case_id"] for r in rows}), 30)
        self.assertEqual({r["profile"] for r in rows}, {x[0] for x in p.PROFILES})
        self.assertTrue(all(r["status"] == "NOT_RUN" for r in rows))
        for name, width, height, text_scale, dpr, layout in p.PROFILES:
            actual = [r for r in rows if r["profile"] == name]
            self.assertEqual({r["check"] for r in actual}, {x[0] for x in p.CHECKS})
            self.assertTrue(all((r["width"], r["height"], r["text_scale"], r["device_scale_factor"], r["expected_layout"])
                                == (width, height, text_scale, dpr, layout) for r in actual))

    def test_exact_human_matrix(self):
        rows = self.plan()["human_stimulus_cells"]
        self.assertEqual(len(rows), 72)
        self.assertEqual(len({r["case_id"] for r in rows}), 72)
        self.assertEqual({r["candidate"] for r in rows}, {x[0] for x in p.MOTIFS})
        self.assertTrue(all(r["status"] == "NOT_RUN" for r in rows))
        for candidate, name, risk in p.MOTIFS:
            actual = [r for r in rows if r["candidate"] == candidate]
            self.assertEqual({(r["scale"], r["bg"]) for r in actual}, {(s, b[0]) for s in (1, 2) for b in p.BACKGROUNDS})
            self.assertTrue(all(r["semantic_risk"] == risk and r["motif"] == name for r in actual))

    def test_plan_never_authorizes_host_release(self):
        plan = self.plan()
        self.assertEqual(plan["actual_browser_runs"], 0)
        self.assertEqual(plan["human_observations"], 0)
        self.assertEqual(plan["release"], "HOLD")
        self.assertEqual(plan["actual_host"], "HOLD")
        self.assertFalse(plan["owner_execution_approval"])
        self.assertFalse(plan["visual_acceptance"])
        self.assertEqual(plan["human_sample_size_and_threshold"], "PENDING_OWNER_REVIEW")
        self.assertEqual(len(plan["external_gate_requirements"]), 6)
        self.assertEqual(plan["existing_matrices"]["browser_cases"], 25)
        self.assertEqual(plan["existing_matrices"]["font_component_units"], 10)

    def test_all_mock_pass_is_still_hold(self):
        r = p.classify_mock(self.mock())
        self.assertEqual((r["mock_pass"], r["mock_fail"]), (30, 0))
        self.assertEqual((r["actual_browser_runs"], r["human_observations"], r["release"]), (0, 0, "HOLD"))
        self.assertFalse(r["visual_acceptance"])

    def test_mock_failure_preserved(self):
        mock = self.mock()
        mock[0]["mock_result"] = "MOCK_FAIL"
        r = p.classify_mock(mock)
        self.assertEqual((r["mock_pass"], r["mock_fail"], r["release"]), (29, 1, "HOLD"))

    def test_incomplete_mock_denied(self):
        with self.assertRaises(ValueError):
            p.classify_mock(self.mock()[:-1])

    def test_duplicate_mock_denied(self):
        mock = self.mock()
        mock[-1] = dict(mock[0])
        with self.assertRaises(ValueError):
            p.classify_mock(mock)

    def test_unknown_mock_denied(self):
        mock = self.mock()
        mock[0]["case_id"] = "unapproved"
        with self.assertRaises(ValueError):
            p.classify_mock(mock)

    def test_actual_or_claimed_evidence_denied(self):
        for result in ("PASS", True, None, "BROWSER_PASS"):
            mock = self.mock()
            mock[0]["mock_result"] = result
            with self.subTest(result=result), self.assertRaises(ValueError):
                p.classify_mock(mock)
        mock = self.mock()
        mock[0]["actual_browser_runs"] = 1
        with self.assertRaises(ValueError):
            p.classify_mock(mock)

if __name__ == "__main__":
    unittest.main()
