"""Terminal-PR scoped release tests; no real reservation or GitHub writes."""
import copy
import unittest
from scripts import pr_advisory_release_review as gate
from scripts import pr_advisory_pilot as pilot
from scripts import pr_conflict_preflight as p
from test_pr_advisory_pilot import acquired, START, NOW, BASE, HEAD, SCOPE

CREATED = "2026-12-20T17:02:00Z"
CLOSED = "2026-12-20T17:03:00Z"
CAPTURED = "2026-12-20T17:04:00Z"
PRHEAD = "d"*40
MERGE = "e"*40


def packet():
    env = acquired()
    env.update(operation="release", preflight=None, review_digest=None,
               captured_at=CAPTURED)
    binding = dict(repository=p.REPOSITORY, pilot=pilot.PILOT, actor="pilot-a",
                   lease_id="pilot-a-lease", issued_at=NOW, base_sha=BASE,
                   number=2180, head_sha=PRHEAD, created_at=CREATED,
                   candidate_paths=SCOPE+["scripts/new.py"])
    obs = dict(repository=p.REPOSITORY, number=2180, head_sha=PRHEAD,
               created_at=CREATED, files=binding["candidate_paths"], state="closed",
               merged=True, merged_at=CLOSED, closed_at=CLOSED,
               merge_commit_sha=MERGE, captured_at=CAPTURED, updated_at=CLOSED)
    return dict(pilot=env, binding=binding, observation=obs)


def eval_(x, review=None, now=CAPTURED, binding_pin=None):
    return gate.evaluate(x, now, pilot.config_digest(x["pilot"]),
                         binding_pin or gate.binding_digest(x["binding"]), review)


class TerminalReleaseTests(unittest.TestCase):
    def safe(self, r):
        for k in ("mutation_authorized","publication_authorized","merge_authorized"):
            self.assertIs(r[k], False)

    def test_open_pr_holds_reservation(self):
        x=packet()
        x["observation"].update(state="open", merged=False, merged_at=None,
                                closed_at=None, merge_commit_sha=None)
        r=eval_(x, pilot.digest(x))
        self.assertEqual(r["decision"], "HOLD")
        self.assertIsNone(r["plan"])
        self.safe(r)

    def test_merged_requires_exact_review(self):
        x=packet()
        r=eval_(x)
        self.assertEqual(r["decision"], "REVIEW")
        self.assertIsNone(r["plan"])
        self.safe(r)
        before=copy.deepcopy(x)
        result=eval_(x,r["review_digest"])
        self.assertEqual(result["decision"], "PROPOSED_UPDATE")
        self.assertEqual(result["plan"]["ledger"]["records"][0]["status"],"released")
        self.assertIs(result["plan"]["force"],False)
        self.assertEqual(result["plan"]["expected_sha"], HEAD)
        self.assertEqual(x,before)
        self.safe(result)

    def test_closed_unmerged_needs_review(self):
        x=packet()
        x["observation"].update(merged=False, merged_at=None,merge_commit_sha=None)
        self.assertEqual(eval_(x)["decision"],"REVIEW")
        self.assertEqual(eval_(x,pilot.digest(x))["decision"],"PROPOSED_UPDATE")

    def test_wrong_pr_identity_rejected(self):
        for change in (dict(number=2181),dict(head_sha=MERGE),dict(files=SCOPE),
                       dict(created_at=START),dict(repository="other/repo")):
            x=packet()
            x["observation"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                eval_(x)

    def test_independent_binding_pin_prevents_rebinding(self):
        x=packet()
        pin=gate.binding_digest(x["binding"])
        x["binding"]["head_sha"]=MERGE
        x["observation"]["head_sha"]=MERGE
        with self.assertRaises(ValueError):
            eval_(x,binding_pin=pin)

    def test_binding_wrong_actor_rejected(self):
        x=packet()
        x["binding"]["actor"]="pilot-b"
        with self.assertRaises(ValueError):
            eval_(x)

    def test_binding_wrong_reservation_base_or_scope(self):
        for change in (dict(base_sha=MERGE),dict(candidate_paths=["other.txt"]),
                       dict(issued_at=START)):
            x=packet()
            x["binding"].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                eval_(x)

    def test_publication_must_be_within_lease(self):
        x=packet()
        x["binding"]["created_at"]="2026-12-20T17:31:00Z"
        with self.assertRaises(ValueError):
            eval_(x)

    def test_stale_observation_rejected(self):
        x=packet()
        x["observation"]["captured_at"]=NOW
        with self.assertRaises(ValueError):
            eval_(x)

    def test_reopened_or_inconsistent_pr_rejected(self):
        for change in (dict(state="open"),dict(merged=False),dict(merged_at=None),
                       dict(closed_at=START),dict(merged=1),dict(state="unknown")):
            x=packet()
            x["observation"].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                eval_(x)

    def test_review_bound_to_new_observation(self):
        x=packet()
        review=eval_(x)["review_digest"]
        x["observation"]["updated_at"]=CAPTURED
        self.assertEqual(eval_(x,review)["decision"],"REVIEW")

    def test_ledger_head_or_window_drift_holds(self):
        x=packet()
        x["pilot"]["head_after"]=MERGE
        with self.assertRaises(ValueError):
            eval_(x)
        x=packet()
        with self.assertRaises(ValueError):
            eval_(x,now="2026-12-20T18:00:00Z")

    def test_second_actor_cannot_acquire_while_open(self):
        x=packet()
        e=copy.deepcopy(x["pilot"])
        e.update(actor="pilot-b",operation="acquire",
                 preflight=dict(repository=p.REPOSITORY,captured_at=CAPTURED,
                     main_before=BASE,main_after=BASE,base_sha=BASE,
                     base_changed_paths=[],candidate_paths=SCOPE,
                     inventory_complete=True,open_prs=[]))
        with self.assertRaises(ValueError):
            pilot.evaluate(e,CAPTURED,pilot.config_digest(e))

    def test_second_actor_can_plan_after_explicit_terminal_release(self):
        x=packet()
        r=eval_(x,pilot.digest(x))
        e=copy.deepcopy(x["pilot"])
        e.update(ledger=r["plan"]["ledger"],actor="pilot-b",operation="acquire",
                 preflight=dict(repository=p.REPOSITORY,captured_at=CAPTURED,
                     main_before=BASE,main_after=BASE,base_sha=BASE,
                     base_changed_paths=[],candidate_paths=SCOPE,
                     inventory_complete=True,open_prs=[]))
        next_=pilot.evaluate(e,CAPTURED,pilot.config_digest(e))
        self.assertEqual(next_["decision"],"PROPOSED_UPDATE")
        self.assertFalse(next_["mutation_authorized"])
