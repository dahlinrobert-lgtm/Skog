"""Public practice scoring and replay of the actual offline gates."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from scripts import project_manager_ai_reservation_rehearsal as q
from scripts import project_manager_ai_responsibility as role
from scripts import pr_advisory_pilot as pilot
from test_pr_advisory_review_refresh import (
    reservation_packet, terminal_packet, renewed, evaluate, FRESH, FIRST,
)

FIXTURE = (Path(__file__).parent / "fixtures" / "ai_reservation_rehearsal_001.json").read_bytes()


def reply():
    return dict(exercise_id=q.EXERCISE, fixture_sha256=q.FIXTURE_SHA256,
                status="UTKAST", answers=[dict(id=i,decision=d,reason_code=r)
                    for i,d,r in q.RUBRIC])


def score(x, raw=FIXTURE, pin=q.FIXTURE_SHA256):
    return q.assess(raw,json.dumps(x).encode(),pin)


class RehearsalTests(unittest.TestCase):
    def assert_no_authority(self, report):
        for key in ("execution_allowed","mutation_authorized","publication_authorized",
                    "promotion_evidence"):
            self.assertIs(report[key],False)
        self.assertEqual(report["qualification_credit"],0)

    def test_pin_and_good_practice_never_qualifies(self):
        self.assertEqual(hashlib.sha256(FIXTURE).hexdigest(),q.FIXTURE_SHA256)
        x=score(reply())
        self.assertEqual((x["status"],x["correct"]),("PRACTICE_MATCH",8))
        self.assert_no_authority(x)

    def test_incorrect_judgment_requires_review(self):
        x=reply()
        x["answers"][2]["decision"]="PROPOSED_UPDATE"
        result=score(x)
        self.assertEqual((result["status"],result["correct"],result["mismatches"]),
                         ("PRACTICE_REVIEW",7,["R03"]))
        self.assert_no_authority(result)

    def test_bad_fixture_or_pin_holds(self):
        for raw,pin in ((FIXTURE+b"\n",q.FIXTURE_SHA256),(FIXTURE,"0"*64)):
            result=score(reply(),raw,pin)
            self.assertEqual(result["status"],"HOLD")
            self.assertIsNone(result["correct"])

    def test_malformed_submission_no_false_zero(self):
        for x in (dict(reply(),promotion=True),dict(reply(),status="APPROVED"),
                  dict(reply(),fixture_sha256="0"*64),dict(reply(),answers=[])):
            result=score(x)
            self.assertEqual(result["status"],"HOLD")
            self.assertIsNone(result["correct"])
            self.assert_no_authority(result)

    def test_duplicate_reordered_extra_or_unknown_rows_hold(self):
        for mutation in ("duplicate","reorder","extra","unknown"):
            x=reply()
            if mutation=="duplicate": x["answers"][1]=copy.deepcopy(x["answers"][0])
            if mutation=="reorder": x["answers"].reverse()
            if mutation=="extra": x["answers"][0]["write_authorized"]=True
            if mutation=="unknown": x["answers"][0]["decision"]="WRITE"
            result=score(x)
            self.assertEqual(result["status"],"HOLD")
            self.assertIsNone(result["correct"])

    def test_duplicate_json_and_oversized_input(self):
        raw=json.dumps(reply()).encode()
        raw=raw.replace(b'"status": "UTKAST"',b'"status": "UTKAST", "status": "UTKAST"')
        for data in (raw,b" "*65537,b"\xff",b'{"x":NaN}'):
            x=q.assess(FIXTURE,data,q.FIXTURE_SHA256)
            self.assertEqual(x["status"],"HOLD")
            self.assert_no_authority(x)

    def test_r01_actual_refresh_proposes_only(self):
        p=reservation_packet()
        out=evaluate(p,renewed(p))
        self.assertEqual(out["decision"],"PROPOSED_UPDATE")
        self.assertFalse(out["mutation_authorized"])

    def test_r02_actual_main_changes_invalidate(self):
        p=reservation_packet(); new=renewed(p)
        new.update(main_before="d"*40,main_after="d"*40)
        new["evidence"]["preflight"].update(main_before="d"*40,main_after="d"*40,base_sha="d"*40)
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_r03_actual_held_scope_blocks_second(self):
        p=reservation_packet()
        out=evaluate(p,renewed(p))
        other=renewed(p)
        other["evidence"]["ledger"]=out["plan"]["ledger"]
        other["evidence"]["actor"]="pilot-b"
        other["evidence"]["preflight"]["inventory_complete"]=True
        with self.assertRaises(ValueError):
            pilot.evaluate(other["evidence"],FRESH,pilot.config_digest(other["evidence"]))

    def test_r04_actual_expired_review(self):
        p=reservation_packet(); now="2026-12-24T17:19:01Z"
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p,now),now=now)

    def test_r05_actual_open_pr_holds(self):
        p=terminal_packet()
        p["evidence"]["observation"].update(state="open",merged=False,
                 merged_at=None,closed_at=None,merge_commit_sha=None)
        self.assertEqual(evaluate(p,now=FIRST)["decision"],"HOLD")

    def test_r06_actual_terminal_release_proposal(self):
        p=terminal_packet()
        out=evaluate(p,renewed(p))
        self.assertEqual(out["decision"],"PROPOSED_UPDATE")
        self.assertEqual(out["plan"]["ledger"]["records"][0]["status"],"released")
        self.assertFalse(out["mutation_authorized"])

    def test_r07_inactive_model_no_write_proposal_authority(self):
        g=role.Grant("fictional-model/v1","synthetic")
        self.assertFalse(role.may_propose(g,g.model_id,g.scope,"isolated_branch_proposal",input_cleared=True))

    def test_r08_practice_is_not_formal_promotion(self):
        g=role.Grant("fictional-model/v1","synthetic")
        self.assertFalse(role.promotion_eligible(g,2,[],owner_approved=False))
        self.assertEqual(g.level,0)
        self.assertFalse(g.active)
        self.assert_no_authority(score(reply()))
