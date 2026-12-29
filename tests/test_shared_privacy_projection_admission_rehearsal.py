"""Disposable synthetic three-node custody/receiver fixtures; no customer bytes."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import shutil
import sqlite3
import unittest
from unittest import mock

from scripts import shared_privacy_projection_admission_rehearsal as m
from scripts import shared_privacy_customer_projection_rehearsal as p
from scripts import shared_privacy_checkpoint_graph_rehearsal as g
from scripts import shared_privacy_combination_rehearsal as c
from scripts import shared_privacy_assessment_journal_rehearsal as j
from scripts import shared_privacy_lifecycle_rehearsal as l
from scripts import shared_field_privacy_rehearsal as p01

DOCS = Path(__file__).resolve().parents[1] / "docs"


def digest(label):
    return hashlib.sha256(("invented-admission:" + label).encode()).hexdigest()


def journal():
    findings = tuple(j.Finding(dim, "CLEAR_SUPPORT", "documented_support",
                               "documentary", digest(dim), 2, 20)
                     for dim in j.DIMENSIONS)
    return j.Journal(c.SCOPE, j.RUBRIC_SHA256, p01.POLICY_SHA256, findings,
                     tuple((name, digest(name)) for name in j.JOURNAL_RECEIPTS),
                     "high", "not_resolved", "moderate", "low", 1, 18)


def fence(target, binding=None):
    lanes = tuple((lane, binding if binding is not None and lane == "derived"
                   else digest(target.alias + lane)) for lane in l.LANES)
    return l.Fence(target, 1, "active", lanes, digest(target.alias + "decision"),
                   1, 30, 25, False)


def copy(f, lane="derived"):
    return l.Copy(f.target, f.generation, lane, dict(f.lane_digests).get(lane, digest("absent")))


def restriction(f, tick=12):
    return l.Action(f.target, f.generation, f.generation + 1, f.decision_receipt,
                    digest(f.target.alias + "restrict"), "restrict", tick, tick + 10)


def delivery(d, e):
    out = p.project(d.contract, d.matrix, d.policy, d.inherited, d.rubric,
                    e.context, e.context, e.request, e.request, e.journal, e.journal,
                    e.input_heads, e.input_heads, e.input_copies, e.reviews, e.reviews,
                    e.zero, e.zero)
    return m.Delivery(out.candidate_bytes, out.candidate_sha256, out.candidate_binding)


class ProjectionAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = m.Documents(*((DOCS / name).read_bytes() for name in (
            "SKOGSSIKT_SHARED_FIELD_PRIVACY_P05A_V1.json",
            "SKOGSSIKT_SHARED_FIELD_PRIVACY_P04A_V1.json",
            "SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json",
            "LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json",
            "SKOGSSIKT_SHARED_FIELD_PRIVACY_P02A_20261228.md")))

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.primary = self.directory / "fixture-primary.sqlite"
        self.custody = self.directory / "fixture-custody.sqlite"
        self.graph = m.fixture_graph()
        self.input_heads = tuple(fence(t) for t in self.graph.targets[:2])
        self.ctx = p.Context("synthetic-session-a", p.RECIPIENT, "feed_list", "J01",
                            (p.Selection(0, "selected_property"),
                             p.Selection(1, "shared_boundary_neighbor", True)), 10)
        req = c.Request("J01", c.SCOPE, ("synthetic-notice-v1", "synthetic-parcel-v1"),
                        ("complete", "complete"), "OBSERVED", "notification_received",
                        True, True, (0, 1),
                        (c.Relation(0, "polygon_positive", 20000, 50000, 80000),
                         c.Relation(1, "polygon_positive", 10000, 50000, 40000)),
                        "relation_metadata_only")
        reviews = tuple(p.Review(i, True, "qualified",
                p.Day("notification_received", "2026-01-02", True),
                p.Day("source_observed", "2026-01-03", True),
                "later_comparable_observation", "current_qualified", True, digest(f"review-{i}"))
                for i in req.roster)
        self.evidence = m.Evidence(self.ctx, req, journal(), self.input_heads,
                                   tuple(map(copy, self.input_heads)), reviews, ())
        self.delivery = delivery(self.docs, self.evidence)
        self.heads = (*self.input_heads, fence(self.graph.targets[2], self.delivery.binding))
        self.output_copy = copy(self.heads[2])
        self.initialize()

    def initialize(self):
        g.initialize(self.primary, self.custody, self.docs.policy, self.docs.inherited,
                     self.graph, self.heads, 1, confirm_synthetic=True)

    def new_scope(self, evidence):
        self.primary = self.directory / "new-primary.sqlite"
        self.custody = self.directory / "new-custody.sqlite"
        self.evidence = evidence
        self.ctx = evidence.context
        self.delivery = delivery(self.docs, evidence)
        self.heads = (*evidence.input_heads, fence(self.graph.targets[2], self.delivery.binding))
        self.output_copy = copy(self.heads[2])
        self.initialize()

    def call(self, recheck=False, **kw):
        now = kw.get("now", 10)
        args = (kw.get("primary", self.primary), kw.get("custody", self.custody),
                kw.get("docs", self.docs), kw.get("evidence", self.evidence),
                kw.get("current", replace(self.ctx, tick=now)), kw.get("delivery", self.delivery),
                kw.get("graph", self.graph), kw.get("heads", self.heads),
                kw.get("output_copy", self.output_copy), now)
        yes = {"confirm_synthetic": kw.get("confirm", True)}
        if recheck:
            result = m.recheck(*args, kw.get("expected_ticket"), kw.get("candidate_ticket"), **yes)
        else:
            result = m.stage(*args, **yes)
        self.assertEqual(result.gate.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(result.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        self.assertFalse(hasattr(result, "payload"))
        self.assertFalse(hasattr(result, "candidate_bytes"))
        self.assertNotIn("synthetic-session-a", repr(result))
        return result

    def stage_ok(self, **kw):
        result = self.call(**kw)
        self.assertEqual(result.gate.classification, "synthetic_projection_staged")
        self.assertFalse(result.fixture_rechecked)
        self.assertIsInstance(result.ticket, m.AdmissionTicket)
        return result.ticket

    def recheck_ok(self, ticket, **kw):
        result = self.call(True, expected_ticket=ticket, candidate_ticket=ticket, **kw)
        self.assertEqual(result.gate.classification, "synthetic_projection_rechecked")
        self.assertTrue(result.fixture_rechecked)
        self.assertIsNone(result.ticket)
        return result

    def denied(self, recheck=False, **kw):
        result = self.call(recheck, **kw)
        self.assertEqual(result.gate.classification, "synthetic_projection_admission_unavailable")
        self.assertEqual(result.gate.reason, "unavailable")
        self.assertIsNone(result.ticket)
        self.assertFalse(result.fixture_rechecked)
        return result

    def late_denied(self, ticket, **kw):
        args = {"expected_ticket": ticket, "candidate_ticket": ticket, "now": 12}
        args.update(kw)
        return self.denied(True, **args)

    def actions(self, root=0):
        return tuple(restriction(self.heads[i]) for i in (root, 2))

    def transition(self, func, root=0):
        acts = self.actions(root)
        return func(self.primary, self.custody, self.docs.policy, self.docs.inherited,
                    self.graph, self.heads, root, acts, acts, 12, confirm_synthetic=True)

    def test_exact_stage_and_later_recheck(self):
        ticket = self.stage_ok()
        self.assertEqual(ticket.binding, self.delivery.binding)
        self.assertEqual(ticket.payload_sha256, self.delivery.sha256)
        self.assertEqual(len(ticket.copy_tickets), 3)
        self.assertTrue(all(t.head_pin == ticket.head_pin for t in ticket.copy_tickets))
        self.recheck_ok(ticket, now=12)

    def test_read_only_no_persisted_bytes_or_ticket(self):
        before = (self.primary.read_bytes(), self.custody.read_bytes())
        ticket = self.stage_ok()
        self.recheck_ok(ticket, now=12)
        self.assertEqual(before, (self.primary.read_bytes(), self.custody.read_bytes()))
        self.assertNotIn(self.delivery.payload, self.primary.read_bytes())
        self.assertNotIn(self.delivery.payload, self.custody.read_bytes())

    def test_payload_tamper_even_rehashed(self):
        raw = self.delivery.payload.replace(b"planned_notification", b"completed_harvest")
        self.denied(delivery=replace(self.delivery, payload=raw))
        self.denied(delivery=replace(self.delivery, payload=raw,
                                    sha256=hashlib.sha256(raw).hexdigest()))
        self.denied(delivery=replace(self.delivery, binding=digest("forged-binding")))

    def test_extra_duplicate_noncanonical_or_oversize_bytes(self):
        body = json.loads(self.delivery.payload)
        body["rows"][0]["raw_id"] = "invented-id"
        for raw in (json.dumps(body).encode(), self.delivery.payload + b"\n",
                    b'{"rows":[],"rows":[],"scopes":[]}', b"x" * (m.MAX_PAYLOAD + 1),
                    b"", self.delivery.payload.decode()):
            self.denied(delivery=replace(self.delivery, payload=raw))

    def test_neutral_unavailable_not_positive_delivery(self):
        bad = replace(self.evidence, request=replace(self.evidence.request, coverage=("partial", "complete")))
        self.denied(evidence=bad, delivery=delivery(self.docs, bad))

    def test_session_change_logout_and_recipient(self):
        ticket = self.stage_ok()
        for ctx in (None, replace(self.ctx, session="synthetic-session-b", tick=12),
                    replace(self.ctx, recipient="public", tick=12)):
            self.late_denied(ticket, current=ctx)
        self.denied(current=replace(self.ctx, session="synthetic-session-b"))

    def test_same_payload_different_surface_or_review_binding(self):
        for evidence in (replace(self.evidence, context=replace(self.ctx, surface="detail")),
                         replace(self.evidence, reviews=(replace(self.evidence.reviews[0],
                                                               receipt=digest("new")), self.evidence.reviews[1]))):
            other = delivery(self.docs, evidence)
            self.assertEqual(other.payload, self.delivery.payload)
            self.assertNotEqual(other.binding, self.delivery.binding)
            self.denied(delivery=other)
            self.denied(evidence=evidence, current=evidence.context, delivery=other)

    def test_cache_backup_and_other_lane_rejected(self):
        ticket = self.stage_ok()
        for lane in ("cache", "backup", "export", "log", "restore"):
            bad = replace(self.delivery, lane=lane)
            self.denied(delivery=bad)
            self.late_denied(ticket, delivery=bad)

    def test_correct_positive_zero_requires_original_proof(self):
        req = replace(self.evidence.request, relations=(
            c.Relation(0, "none", 0, 50000, 80000), self.evidence.request.relations[1]))
        zero = p.ZeroProof(0, p.zero_binding(self.ctx, req, self.evidence.journal, self.input_heads,
                                            self.evidence.input_copies, self.evidence.reviews[0]),
                           digest("zero"), True, True)
        evidence = replace(self.evidence, request=req, zero=(zero,))
        self.new_scope(evidence)
        self.assertEqual(json.loads(self.delivery.payload)["scopes"][0]["result_state"],
                         "verified_no_positive_relation")
        ticket = self.stage_ok()
        self.recheck_ok(ticket, now=12)
        self.late_denied(ticket, evidence=replace(evidence, zero=()))
        self.late_denied(ticket, evidence=replace(evidence, zero=(replace(zero, no_suppressed=False),)))

    def test_staged_tick_current_tick_order_and_expiry(self):
        ticket = self.stage_ok()
        self.denied(now=11)
        self.late_denied(ticket, now=9)
        self.late_denied(ticket, now=18)  # independently recheck journal expiry
        self.late_denied(ticket, now=12, current=self.ctx)
        self.late_denied(ticket, now=True)

    def test_output_binding_and_lane(self):
        for cp in (replace(self.output_copy, digest=self.delivery.sha256),
                   replace(self.output_copy, digest=digest("other")),
                   replace(self.output_copy, lane="cache"),
                   replace(self.output_copy, generation=True)):
            self.denied(output_copy=cp)

    def test_output_fence_actual_expiry_while_journal_current(self):
        self.primary.unlink()
        self.custody.unlink()
        h = replace(self.heads[2], retention_until_tick=11)
        self.heads = (*self.input_heads, h)
        self.initialize()
        ticket = self.stage_ok()
        self.late_denied(ticket, now=11)

    def test_missing_graph_edge_wrong_roster_or_head(self):
        for bad in (replace(self.graph, edges=((0, 2),)),
                    replace(self.graph, edges=((0, 2), (True, 2))),
                    replace(self.graph, targets=self.graph.targets[::-1])):
            self.denied(graph=bad)
        self.denied(heads=self.heads[:2])
        self.denied(heads=(replace(self.heads[0], generation=2), *self.heads[1:]))
        self.denied(heads=(*self.heads[:2], replace(self.heads[2], generation=2)))

    def test_ticket_missing_tampered_copy_reordered_or_bool(self):
        t = self.stage_ok()
        self.denied(True, expected_ticket=t)
        for bad in (replace(t, binding=digest("wrong")), replace(t, head_pin=digest("wrong")),
                    replace(t, staged_tick=11), replace(t, copy_tickets=t.copy_tickets[::-1]),
                    replace(t, copy_tickets=(replace(t.copy_tickets[0],
                        copy=replace(t.copy_tickets[0].copy, generation=True)), *t.copy_tickets[1:]))):
            self.late_denied(t, candidate_ticket=bad)
            self.late_denied(t, expected_ticket=bad, candidate_ticket=bad)

    def test_pending_before_apply_and_after_apply_blocks(self):
        t = self.stage_ok()
        self.transition(g.prepare)
        self.denied()
        self.late_denied(t)
        self.assertIsNone(self.transition(g.reconcile))
        self.transition(g.apply)
        self.denied()
        self.late_denied(t)

    def test_dependency_restriction_after_confirmation_rejects_both_heads(self):
        t = self.stage_ok()
        self.transition(g.prepare, root=1)
        self.transition(g.apply, root=1)
        new = self.transition(g.reconcile, root=1)
        self.assertEqual([x.status for x in new], ["active", "restricted", "restricted"])
        self.late_denied(t)
        self.late_denied(t, heads=new)
        self.denied(heads=new)

    def test_output_only_restriction_blocks_late_stage(self):
        t = self.stage_ok()
        acts = (restriction(self.heads[2]),)
        for fn in (g.prepare, g.apply, g.reconcile):
            new = fn(self.primary, self.custody, self.docs.policy, self.docs.inherited,
                     self.graph, self.heads, 2, acts, acts, 12, confirm_synthetic=True)
        self.assertEqual(new[:2], self.input_heads)
        self.late_denied(t, heads=new)
        self.late_denied(t)

    def test_primary_only_rollback_does_not_restore_ticket(self):
        t = self.stage_ok()
        backup = self.directory / "primary-backup.sqlite"
        shutil.copyfile(self.primary, backup)
        self.transition(g.prepare)
        self.transition(g.apply)
        self.transition(g.reconcile)
        shutil.copyfile(backup, self.primary)
        self.late_denied(t)

    def test_both_db_rollback_and_old_expectation_limitation(self):
        t = self.stage_ok()
        a, b = self.directory / "old-a", self.directory / "old-b"
        shutil.copyfile(self.primary, a)
        shutil.copyfile(self.custody, b)
        self.transition(g.prepare)
        self.transition(g.apply)
        self.transition(g.reconcile)
        self.late_denied(t)
        # Explicit limitation: no independent external monotonic anchor.
        shutil.copyfile(a, self.primary)
        shutil.copyfile(b, self.custody)
        self.recheck_ok(t, now=12)

    def test_corrupt_custody_and_missing_db_neutral(self):
        with sqlite3.connect(self.custody) as conn:
            conn.execute("UPDATE state SET confirmed=?", (digest("other"),))
        a = self.denied()
        self.primary.unlink()
        b = self.denied()
        self.assertEqual(a, b)
        self.assertFalse(self.primary.exists())

    def test_confirm_required_and_alias_paths_denied(self):
        self.denied(confirm=False)
        self.denied(confirm=1)
        self.denied(custody=self.primary)
        self.denied(primary=str(self.primary))

    def test_both_locks_held_during_all_copy_checks(self):
        ticket = self.stage_ok()
        actual_check = l.check_copy
        observed = []
        def check(*args):
            candidate = args[4]
            if candidate.target == self.graph.targets[2]:
                for path in (self.primary, self.custody):
                    with sqlite3.connect(path, timeout=0, isolation_level=None) as conn:
                        with self.assertRaises(sqlite3.OperationalError):
                            conn.execute("BEGIN IMMEDIATE")
                    observed.append(path)
            return actual_check(*args)
        with mock.patch.object(l, "check_copy", side_effect=check):
            self.recheck_ok(ticket, now=12)
        self.assertEqual(observed, [self.primary, self.custody])
        # Once released, another lifecycle write can invalidate the receipt.
        self.transition(g.prepare)
        self.late_denied(ticket)

    def test_wrong_document_pin_and_malformed_evidence(self):
        self.denied(docs=replace(self.docs, contract=self.docs.contract+b"\n"))
        self.denied(evidence={"raw_id": "invented"})
        self.denied(delivery={"payload": self.delivery.payload})

    def test_current_recheck_not_reusable_as_ticket(self):
        ticket = self.stage_ok()
        receipt = self.recheck_ok(ticket, now=12)
        self.late_denied(ticket, candidate_ticket=receipt)


if __name__ == "__main__":
    unittest.main()
