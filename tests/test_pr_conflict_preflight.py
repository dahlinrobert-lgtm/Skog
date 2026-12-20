import copy
from datetime import timedelta
import unittest

from scripts import pr_conflict_preflight as p

NOW = p.timestamp("2026-12-20T17:00:00Z")
SHA = "a" * 40
OTHER = "b" * 40
HANDOVER = "docs/AI_HANDOVER.md"


def snapshot():
    return dict(repository=p.REPOSITORY, captured_at="2026-12-20T16:59:00Z",
                main_before=SHA, main_after=SHA, base_sha=SHA, base_changed_paths=[],
                candidate_paths=[HANDOVER, "scripts/new.py"], inventory_complete=True,
                open_prs=[])


def pr(number=1, files=None, updated_at="2026-12-20T16:00:00Z"):
    return dict(number=number, state="open", head_sha=OTHER, updated_at=updated_at, files=files)


class PreflightTests(unittest.TestCase):
    def decision(self, s):
        return p.evaluate(s, NOW)

    def test_disjoint_parallel_work_allowed_for_review(self):
        s = snapshot()
        s["open_prs"] = [pr(files=["scripts/other.py"])]
        r = self.decision(s)
        self.assertEqual(r["decision"], "READY_FOR_REVIEW")
        self.assertFalse(r["publication_authorized"])
        self.assertEqual(r["overlaps"], [])

    def test_active_shared_doc_and_workflow_overlap_holds_only_candidate(self):
        s = snapshot()
        s["candidate_paths"].append(".github/workflows/check.yml")
        s["open_prs"] = [pr(files=[HANDOVER, ".github/workflows/check.yml"]),
                         pr(2, ["other.py"])]
        r = self.decision(s)
        self.assertEqual(r["decision"], "HOLD")
        self.assertEqual(r["holds"], ["pr_1_recent_overlap"])
        self.assertEqual(r["overlaps"][0]["shared_paths"], [".github/workflows/check.yml", HANDOVER])
        self.assertEqual(r["confirmed_merge_conflicts"], "not_measured")

    def test_older_same_file_overlap_review_not_safe_or_conflict(self):
        s = snapshot()
        s["open_prs"] = [pr(files=[HANDOVER], updated_at="2026-12-10T00:00:00Z")]
        self.assertEqual(self.decision(s)["decision"], "REVIEW")
        self.assertEqual(self.decision(s)["reviews"], ["pr_1_older_overlap"])

    def test_unrelated_old_pr_does_not_hold(self):
        s = snapshot()
        s["open_prs"] = [pr(files=["old.txt"], updated_at="2026-12-01T00:00:00Z")]
        self.assertEqual(self.decision(s)["decision"], "READY_FOR_REVIEW")

    def test_stale_base_even_disjoint_requires_refresh(self):
        s = snapshot()
        s["base_sha"] = OTHER
        s["base_changed_paths"] = ["other.txt"]
        self.assertEqual(self.decision(s)["holds"], ["candidate_base_not_current"])
        s["base_changed_paths"].append(HANDOVER)
        self.assertEqual(self.decision(s)["base_overlaps"], [HANDOVER])

    def test_main_moved_and_timestamp_expiry(self):
        s = snapshot()
        s["main_before"] = OTHER
        self.assertIn("main_moved_during_inventory", self.decision(s)["holds"])
        s = snapshot()
        self.assertIn("snapshot_not_fresh", p.evaluate(s, NOW + timedelta(minutes=5))["holds"])
        self.assertIn("snapshot_not_fresh", p.evaluate(s, NOW - timedelta(minutes=2))["holds"])

    def test_incomplete_inventory_never_ready_and_missing_file_list_holds(self):
        s = snapshot()
        s["inventory_complete"] = False
        self.assertEqual(self.decision(s)["decision"], "REVIEW")
        s["open_prs"] = [pr()]
        self.assertEqual(self.decision(s)["decision"], "HOLD")

    def test_recent_boundary(self):
        for when, expected in (("2026-12-18T16:59:00Z", "HOLD"),
                               ("2026-12-18T16:58:59Z", "REVIEW")):
            s = snapshot()
            s["open_prs"] = [pr(files=[HANDOVER], updated_at=when)]
            self.assertEqual(self.decision(s)["decision"], expected)

    def test_bad_evidence_is_rejected(self):
        cases = [
            lambda s: s.update(repository="other/repo"),
            lambda s: s.update(main_before="wrong"),
            lambda s: s.update(inventory_complete="true"),
            lambda s: s.update(candidate_paths=[HANDOVER, HANDOVER]),
            lambda s: s.update(candidate_paths=["../escape"]),
            lambda s: s.update(candidate_paths=["/abs"]),
            lambda s: s.update(candidate_paths=["a//b"]),
            lambda s: s.update(candidate_paths=["a\\b"]),
            lambda s: s.update(candidate_paths=[".git/config"]),
            lambda s: s.update(base_changed_paths=[HANDOVER]),
            lambda s: s.update(open_prs=[pr(files=[]), pr(files=[])]),
            lambda s: s.update(open_prs=[dict(pr(files=[]), state="closed")]),
            lambda s: s.update(open_prs=[pr(files=[], updated_at="2026-12-20T17:01:00Z")]),
            lambda s: s.update(open_prs=[dict(pr(files=[]), head_sha="bad")]),
        ]
        for n, mutate in enumerate(cases):
            s = copy.deepcopy(snapshot())
            mutate(s)
            with self.subTest(case=n), self.assertRaises(ValueError):
                self.decision(s)

    def test_shared_nonrecent_does_not_claim_conflict(self):
        s = snapshot()
        s["open_prs"] = [pr(files=[HANDOVER], updated_at="2026-12-10T00:00:00Z")]
        result = self.decision(s)
        self.assertEqual(result["overlaps"][0]["shared_paths"], [HANDOVER])
        self.assertEqual(result["confirmed_merge_conflicts"], "not_measured")


if __name__ == "__main__":
    unittest.main()
