"""Incident regression and strict own-PR exclusion; no GitHub calls."""
import copy
import unittest
from scripts import pr_conflict_preflight as preflight
from scripts import pr_post_publication_review as post

BASE = "332598fea65ad0e659713c60ff97c96d2c06a2c2"
NEW = "f4f1cebaa6126070bee0d55fe5dade690c9afc4c"
OWN_HEAD = "f6583f14375765377a0ba277fe6895e215261d2e"
OTHER_HEAD = "45478e364344d223408758391058d0643c935d95"
HANDOVER = "docs/AI_HANDOVER.md"
OWN_SCOPE = [HANDOVER, "docs/ai-reviews/COMMUNICATION_PILOT.md",
             "scripts/project_manager_ai_message_inbox_projection.py",
             "tests/test_project_manager_ai_message_inbox_projection.py"]
OTHER_SCOPE = [HANDOVER, "docs/SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md",
               "docs/SKOGSSIKT_OFFLINE_BROWSER_FIXTURE_2026-12-18.md"]
CREATED = "2026-12-23T21:14:29Z"
NOW = preflight.timestamp("2026-12-23T21:14:30Z")


def packet():
    # Minimal partial census reconstruction from actual public PR metadata,
    # NOT a complete preserved historical GitHub response.
    own = dict(number=2180, state="open", head_sha=OWN_HEAD,
               updated_at=CREATED, files=list(OWN_SCOPE))
    return dict(expected=dict(number=2180, head_sha=OWN_HEAD, base_sha=BASE,
                              candidate_paths=list(OWN_SCOPE), created_at=CREATED),
                snapshot=dict(repository=preflight.REPOSITORY,
                              captured_at="2026-12-23T21:14:30Z",
                              main_before=BASE, main_after=BASE, base_sha=BASE,
                              base_changed_paths=[], candidate_paths=list(OWN_SCOPE),
                              inventory_complete=False, open_prs=[own]))


def concurrent():
    return dict(number=2179, state="open", head_sha=OTHER_HEAD,
                updated_at="2026-12-23T21:14:15Z", files=list(OTHER_SCOPE))


class PostPublicationTests(unittest.TestCase):
    def safe(self, result):
        self.assertIs(result["publication_authorized"], False)
        self.assertIs(result["merge_authorized"], False)
        self.assertEqual(result["confirmed_merge_conflicts"], "not_measured")

    def test_incident_original_partial_snapshot_review(self):
        s = packet()["snapshot"]
        s.update(captured_at="2026-12-23T21:13:21Z", open_prs=[])
        r = preflight.evaluate(s, preflight.timestamp(s["captured_at"]))
        self.assertEqual(r["decision"], "REVIEW")
        self.assertIn("inventory_completeness_unverified", r["reviews"])

    def test_incident_new_overlapping_pr_holds_after_opening(self):
        p = packet()
        p["snapshot"]["open_prs"].append(concurrent())
        r = post.evaluate(p, NOW)
        self.assertEqual(r["decision"], "HOLD")
        self.assertIn("pr_2179_recent_overlap", r["holds"])
        self.assertTrue(r["own_pr_excluded"])
        self.assertEqual([x["pr"] for x in r["overlaps"]], [2179])
        self.safe(r)

    def test_incident_new_main_holds_after_merge(self):
        p = packet()
        p["snapshot"].update(captured_at="2026-12-23T21:15:09Z",
                             main_before=NEW, main_after=NEW,
                             base_changed_paths=OTHER_SCOPE)
        r = post.evaluate(p, preflight.timestamp("2026-12-23T21:15:09Z"))
        self.assertIn("candidate_base_not_current", r["holds"])
        self.assertEqual(r["base_overlaps"], [HANDOVER])
        self.safe(r)

    def test_own_excluded_but_partial_remains_review(self):
        p = packet()
        old = copy.deepcopy(p)
        r = post.evaluate(p, NOW)
        self.assertTrue(r["own_pr_excluded"])
        self.assertEqual(r["decision"], "REVIEW")
        self.assertEqual(p, old)
        self.safe(r)

    def test_missing_own_hold_even_if_complete(self):
        p = packet()
        p["snapshot"].update(open_prs=[], inventory_complete=True)
        r = post.evaluate(p, NOW)
        self.assertEqual(r["decision"], "HOLD")
        self.assertIn("own_pr_not_observed", r["holds"])
        self.assertFalse(r["own_pr_excluded"])

    def test_own_head_mismatch_holds(self):
        p = packet()
        p["snapshot"]["open_prs"][0]["head_sha"] = OTHER_HEAD
        self.assertIn("own_pr_receipt_mismatch", post.evaluate(p, NOW)["holds"])

    def test_own_scope_mismatch_holds(self):
        for files in (None, [], [HANDOVER], OWN_SCOPE + ["extra.txt"]):
            p = packet()
            p["snapshot"]["open_prs"][0]["files"] = files
            with self.subTest(files=files):
                self.assertIn("own_pr_receipt_mismatch", post.evaluate(p, NOW)["holds"])

    def test_receipt_base_and_candidate_scope_bound(self):
        p = packet()
        p["expected"]["base_sha"] = NEW
        p["expected"]["candidate_paths"] = [HANDOVER]
        r = post.evaluate(p, NOW)
        self.assertIn("receipt_base_mismatch", r["holds"])
        self.assertIn("receipt_scope_mismatch", r["holds"])

    def test_observation_predates_publication(self):
        p = packet()
        p["expected"]["created_at"] = "2026-12-23T21:14:31Z"
        self.assertIn("snapshot_predates_publication", post.evaluate(p, NOW)["holds"])

    def test_own_only_full_census_is_advisory(self):
        p = packet()
        p["snapshot"]["inventory_complete"] = True
        r = post.evaluate(p, NOW)
        self.assertEqual(r["decision"], "READY_FOR_REVIEW")
        self.safe(r)

    def test_disjoint_pr_not_blocked(self):
        p = packet()
        other = concurrent()
        other["files"] = ["other.txt"]
        p["snapshot"].update(inventory_complete=True, open_prs=p["snapshot"]["open_prs"]+[other])
        self.assertEqual(post.evaluate(p, NOW)["decision"], "READY_FOR_REVIEW")

    def test_duplicate_own_pr_rejected_before_exclusion(self):
        p = packet()
        p["snapshot"]["open_prs"] *= 2
        with self.assertRaises(ValueError):
            post.evaluate(p, NOW)

    def test_freshness_still_applies(self):
        p = packet()
        r = post.evaluate(p, preflight.timestamp("2026-12-23T21:20:00Z"))
        self.assertIn("snapshot_not_fresh", r["holds"])

    def test_owner_bool_number_rejected(self):
        p = packet()
        p["expected"]["number"] = True
        with self.assertRaises(ValueError):
            post.evaluate(p, NOW)

    def test_json_duplicate_keys_rejected(self):
        with self.assertRaises(ValueError):
            post._unique_pairs([("expected", 1), ("expected", 2)])
