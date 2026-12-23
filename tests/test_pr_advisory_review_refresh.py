"""Offline v3 approval age/freshness regression tests."""
import copy
import unittest
from scripts import pr_advisory_pilot as pilot
from scripts import pr_advisory_review_refresh as refresh
from scripts import pr_advisory_release_review as terminal
from scripts import pr_scope_reservation as r
from test_pr_advisory_pilot import fixture
from test_pr_advisory_pilot_generation import v2_packet

START = "2026-12-24T17:00:00Z"
FIRST = "2026-12-24T17:04:00Z"
FRESH = "2026-12-24T17:12:00Z"
BASE = "a"*40
HEAD = "b"*40


def shift_dates(x):
    if isinstance(x, dict):
        return {k: shift_dates(v) for k,v in x.items()}
    if isinstance(x, list):
        return [shift_dates(v) for v in x]
    if isinstance(x, str) and x.startswith(("2026-12-20T","2026-12-23T")):
        return "2026-12-24"+x[10:]
    return x


def reservation_packet():
    env = shift_dates(fixture())
    env.update(ref=pilot.REVIEW_REF, pilot=pilot.REVIEW_PILOT, captured_at=FIRST,
               ledger=r.empty(START))
    env["preflight"].update(captured_at=FIRST, inventory_complete=False)
    return dict(kind="reservation", main_before=BASE, main_after=BASE, evidence=env)


def terminal_packet():
    x = shift_dates(v2_packet())
    x["pilot"].update(ref=pilot.REVIEW_REF, pilot=pilot.REVIEW_PILOT)
    x["pilot"]["ledger"]["records"][0]["task"] = pilot.REVIEW_PILOT
    x["binding"]["pilot"] = pilot.REVIEW_PILOT
    return dict(kind="terminal_release", main_before="e"*40, main_after="e"*40, evidence=x)


def renewed(packet, time=FRESH):
    x=copy.deepcopy(packet)
    if x["kind"]=="reservation":
        x["evidence"]["captured_at"]=time
        x["evidence"]["preflight"]["captured_at"]=time
    else:
        x["evidence"]["pilot"]["captured_at"]=time
        x["evidence"]["observation"]["captured_at"]=time
    return x


def cfg(packet):
    e=packet["evidence"]
    return pilot.config_digest(e if packet["kind"]=="reservation" else e["pilot"])


def binding(packet):
    return None if packet["kind"]=="reservation" else terminal.binding_digest(packet["evidence"]["binding"])


def evaluate(old,new=None,now=FRESH,pin=None):
    if new is None:
        return refresh.evaluate(old,now,cfg(old),binding_pin=binding(old))
    return refresh.evaluate(new,now,cfg(old),previous=old,
                            review_pin=pin or pilot.digest(old),binding_pin=binding(old))


class RefreshTests(unittest.TestCase):
    def test_initial_review_binds_all_fields(self):
        p=reservation_packet()
        out=evaluate(p,now=FIRST)
        self.assertEqual(out["decision"],"REVIEW")
        self.assertEqual(out["review_digest"],pilot.digest(p))
        self.assertIsNone(out["plan"])

    def test_refresh_eight_minute_delay(self):
        p=reservation_packet()
        new=renewed(p)
        out=evaluate(p,new)
        self.assertEqual(out["decision"],"PROPOSED_UPDATE")
        self.assertFalse(out["plan"]["force"])
        self.assertFalse(out["mutation_authorized"])
        self.assertEqual(out["plan"]["ledger"]["records"][0]["issued_at"],FRESH)
        self.assertEqual(out["plan"]["ledger"]["records"][0]["expires_at"],"2026-12-24T17:42:00Z")
        self.assertEqual(out["observation_valid_until"],"2026-12-24T17:14:00Z")
        self.assertEqual(out["review_valid_until"],"2026-12-24T17:19:00Z")
        self.assertIsNone(new["evidence"]["review_digest"])

    def test_15_minute_boundary(self):
        p=reservation_packet()
        at="2026-12-24T17:19:00Z"
        self.assertEqual(evaluate(p,renewed(p,at),now=at)["decision"],"PROPOSED_UPDATE")
        at="2026-12-24T17:19:01Z"
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p,at),now=at)

    def test_2_minute_technical_boundary(self):
        p=reservation_packet()
        self.assertEqual(evaluate(p,renewed(p),now="2026-12-24T17:14:00Z")["decision"],"PROPOSED_UPDATE")
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p),now="2026-12-24T17:14:01Z")

    def test_oldest_capture_controls_age(self):
        p=reservation_packet()
        p["evidence"]["preflight"]["captured_at"]="2026-12-24T17:02:00Z"
        at="2026-12-24T17:17:01Z"
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p,at),now=at)

    def test_wrong_approval_pin(self):
        p=reservation_packet()
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p),pin="0"*64)

    def test_main_drift_rejects_even_consistent_new_main(self):
        p=reservation_packet()
        new=renewed(p)
        new["main_before"]=new["main_after"]="d"*40
        new["evidence"]["preflight"].update(main_before="d"*40,main_after="d"*40,base_sha="d"*40)
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_reg_head_drift_rejects(self):
        p=reservation_packet()
        new=renewed(p)
        new["evidence"].update(head_before="c"*40,head_after="c"*40)
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_scope_and_inventory_drift_rejects(self):
        p=reservation_packet()
        for change in (dict(candidate_paths=["docs/AI_HANDOVER.md","other.md"]),
                       dict(inventory_complete=True),
                       dict(open_prs=[dict(number=9,state="open",head_sha=HEAD,
                                   updated_at=START,files=["unrelated.md"])])):
            new=renewed(p)
            new["evidence"]["preflight"].update(change)
            with self.subTest(change=change),self.assertRaises(ValueError):
                evaluate(p,new)

    def test_unchanged_older_overlap_refresh(self):
        p=reservation_packet()
        p["evidence"]["preflight"].update(inventory_complete=True,
            open_prs=[dict(number=9,state="open",head_sha=HEAD,
                           updated_at="2026-12-20T17:00:00Z",files=["docs/AI_HANDOVER.md"])])
        self.assertEqual(evaluate(p,renewed(p))["decision"],"PROPOSED_UPDATE")
        new=renewed(p)
        new["evidence"]["preflight"]["open_prs"][0]["updated_at"]=START
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_freshness_monotonic_and_future(self):
        p=reservation_packet()
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p,"2026-12-24T17:03:00Z"),now=FIRST)
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p,"2026-12-24T17:13:00Z"))

    def test_legacy_reactivation_and_wrong_generation(self):
        p=reservation_packet()
        p["evidence"].update(ref=pilot.NEXT_REF,pilot=pilot.NEXT_PILOT)
        with self.assertRaises(ValueError):
            evaluate(p,now=FIRST)

    def test_terminal_review_refreshed(self):
        p=terminal_packet()
        initial=evaluate(p,now=FIRST)
        self.assertEqual(initial["review_digest"],pilot.digest(p))
        out=evaluate(p,renewed(p))
        self.assertEqual(out["decision"],"PROPOSED_UPDATE")
        self.assertEqual(out["plan"]["ledger"]["records"][0]["status"],"released")
        self.assertFalse(out["merge_authorized"])

    def test_terminal_main_or_updated_time_drift_holds(self):
        p=terminal_packet()
        new=renewed(p)
        new.update(main_before="d"*40,main_after="d"*40)
        with self.assertRaises(ValueError):
            evaluate(p,new)
        new=renewed(p)
        new["evidence"]["observation"]["updated_at"]=FRESH
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_terminal_reopen_cannot_use_pin(self):
        p=terminal_packet()
        new=renewed(p)
        new["evidence"]["observation"].update(state="open",merged=False,
                 merged_at=None,closed_at=None,merge_commit_sha=None)
        with self.assertRaises(ValueError):
            evaluate(p,new)

    def test_terminal_direct_release_rejected(self):
        p=terminal_packet()["evidence"]["pilot"]
        with self.assertRaises(ValueError):
            pilot.evaluate(p,FIRST,pilot.config_digest(p))

    def test_original_no_review_cannot_transfer(self):
        p=reservation_packet()
        p["evidence"]["preflight"]["inventory_complete"]=True
        with self.assertRaises(ValueError):
            evaluate(p,renewed(p))
