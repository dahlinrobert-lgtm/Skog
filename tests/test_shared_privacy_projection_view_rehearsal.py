"""Detached view-model acceptance with actual inherited fixture admission checks."""
from dataclasses import replace
import hashlib
import unittest
from unittest import mock
import shutil

import test_shared_privacy_projection_admission_rehearsal as fx
from scripts import shared_privacy_projection_view_rehearsal as v
from scripts import shared_privacy_projection_admission_rehearsal as a
from scripts import shared_privacy_customer_projection_rehearsal as p
from scripts import shared_privacy_combination_rehearsal as c
from scripts import shared_privacy_checkpoint_graph_rehearsal as g


class ViewAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.f = fx.ProjectionAdmissionTests("test_exact_stage_and_later_recheck")
        self.f.setUpClass()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.ticket = self.f.stage_ok()
        self.serial = 0

    def scope(self, evidence):
        self.serial += 1
        self.f.directory = self.f.directory / f"case-{self.serial}"
        self.f.directory.mkdir()
        self.f.new_scope(evidence)
        self.ticket = self.f.stage_ok()

    def view(self, **kw):
        f = self.f
        now = kw.get("now", 12)
        out = v.rehearse(kw.get("primary", f.primary), kw.get("custody", f.custody),
                         kw.get("docs", f.docs), kw.get("evidence", f.evidence),
                         kw.get("current", replace(f.ctx, tick=now)),
                         kw.get("delivery", f.delivery), kw.get("graph", f.graph),
                         kw.get("heads", f.heads), kw.get("output_copy", f.output_copy),
                         now, kw.get("expected_ticket", self.ticket),
                         kw.get("candidate_ticket", self.ticket),
                         confirm_synthetic=kw.get("confirm", True))
        self.assertEqual(out.gate.decision, "HOLD")
        self.assertTrue(all(x is False for k, x in vars(out.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        return out

    def good(self, **kw):
        out = self.view(**kw)
        self.assertEqual(out.gate.classification, "synthetic_view_model_consistent")
        return out

    def blocked(self, **kw):
        self.assertEqual(self.view(**kw), v.unavailable())

    def historic(self, surface):
        e = self.f.evidence
        return replace(e, context=replace(e.context, case="J02", surface=surface),
                       request=replace(e.request, case="J02",
                                       date_role="historical_observed_current_geometry"),
                       reviews=tuple(replace(r, observation_kind="historical_observation",
                                             freshness="historical_qualified") for r in e.reviews))

    def test_j01_feed_detail_exact_parity_separate_stage(self):
        before = self.good()
        e = self.f.evidence
        self.scope(replace(e, context=replace(e.context, surface="detail")))
        self.assertEqual(before, self.good())

    def test_j02_three_surface_parity_with_distinct_tickets(self):
        models, bindings = [], set()
        for surface in p.SURFACES:
            self.scope(self.historic(surface))
            models.append(self.good())
            bindings.add(self.ticket.binding)
        self.assertEqual(models[0], models[1])
        self.assertEqual(models[1], models[2])
        self.assertEqual(len(bindings), 3)
        self.assertEqual(dict(models[0].sections[0].fields)["Observation"], "Historisk observation")

    def test_j01_history_denied_even_with_valid_admission(self):
        e = self.f.evidence
        self.scope(replace(e, context=replace(e.context, surface="watch_history")))
        self.f.recheck_ok(self.ticket, now=12)
        self.blocked()

    def test_scope_and_two_denominators_no_totals(self):
        out = self.good()
        self.assertEqual([s.selection for s in out.sections],
                         ["Vald fastighet (1)", "Granne med gemensam gräns (2)"])
        first, second = [dict(s.fields) for s in out.sections]
        self.assertEqual((first["Berörd yta"], first["Andel av fastighetsgeometrin"],
                          first["Andel av källpolygonen"]), ("2,00 ha", "25,00 %", "40,00 %"))
        self.assertEqual((second["Berörd yta"], second["Andel av fastighetsgeometrin"],
                          second["Andel av källpolygonen"]), ("1,00 ha", "25,00 %", "20,00 %"))
        self.assertNotIn("total", repr(out).lower())

    def test_distinct_date_roles_and_no_fallback(self):
        e = self.f.evidence
        before = dict(self.good().sections[0].fields)
        self.assertEqual(before["Anmälan inkom"], "2026-01-02")
        self.assertEqual(before["Källversion observerad"], "2026-01-03")
        for field in ("received", "observed"):
            r = e.reviews[0]
            r = replace(r, **{field: replace(getattr(r, field), qualified=False)})
            self.scope(replace(e, reviews=(r, e.reviews[1])))
            fields = dict(self.good().sections[0].fields)
            self.assertEqual(fields["Anmälan inkom" if field == "received" else
                                    "Källversion observerad"], "Uppgift visas inte")
            self.assertEqual(fields["Källversion observerad" if field == "received" else
                                    "Anmälan inkom"], "2026-01-03" if field == "received" else "2026-01-02")

    def test_baseline_no_new_event_or_alert(self):
        e = self.f.evidence
        self.scope(replace(e, request=replace(e.request, observation="BASELINE"),
                           reviews=tuple(replace(r, observation_kind="baseline") for r in e.reviews)))
        row = dict(self.good().sections[0].fields)
        self.assertEqual(row["Observation"], "Baslinje – inte en ny händelse")
        self.assertIn("inte utförd", row["Typ"])
        self.assertNotIn("alert", repr(row).lower())

    def test_withheld_and_unknown_denominators_no_numeric_leak(self):
        e = self.f.evidence
        for state in ("withheld", "denominator_unknown"):
            self.scope(replace(e, reviews=(replace(e.reviews[0], area_evidence=state), e.reviews[1])))
            fields = dict(self.good().sections[0].fields)
            for key in ("Berörd yta", "Andel av fastighetsgeometrin", "Andel av källpolygonen"):
                self.assertEqual(fields[key], "Uppgift visas inte")

    def test_tiny_positive_not_false_zero(self):
        e = self.f.evidence
        req = replace(e.request, relations=(c.Relation(0, "polygon_positive", 1, 50000, 80000),
                                            e.request.relations[1]))
        self.scope(replace(e, request=req))
        fields = dict(self.good().sections[0].fields)
        self.assertEqual(fields["Relation"], "Positiv ytskärning")
        for key in ("Berörd yta", "Andel av fastighetsgeometrin", "Andel av källpolygonen"):
            self.assertEqual(fields[key], "Positivt värde under visningsprecision")

    def test_boundary_distinct_from_zero(self):
        e = self.f.evidence
        req = replace(e.request, relations=(c.Relation(0, "boundary", 0, 50000, 80000),
                                            e.request.relations[1]))
        self.scope(replace(e, request=req))
        row = dict(self.good().sections[0].fields)
        self.assertIn("Gränskontakt", row["Relation"])
        self.assertEqual(row["Berörd yta"], "Ej tillämpligt")
        self.assertEqual(row["Andel av fastighetsgeometrin"], "Ej tillämpligt")

    def zero_scope(self):
        e = self.f.evidence
        req = replace(e.request, relations=(c.Relation(0, "none", 0, 50000, 80000),
                                            e.request.relations[1]))
        z = p.ZeroProof(0, p.zero_binding(e.context, req, e.journal, e.input_heads,
                                        e.input_copies, e.reviews[0]), fx.digest("view-zero"), True, True)
        self.scope(replace(e, request=req, zero=(z,)))

    def test_exact_zero_distinct_from_suppression(self):
        self.zero_scope()
        zero = self.good().sections[0]
        self.assertEqual(zero.status, "Ingen positiv relation i den prövade omfattningen.")
        self.assertEqual(tuple(k for k, _ in zero.fields), ("Källobservation",))
        self.blocked(evidence=replace(self.f.evidence, zero=()))
        self.blocked(evidence=replace(self.f.evidence, zero=(replace(self.f.evidence.zero[0],
                                                                    no_suppressed=False),)))

    def test_no_internal_fields_or_receipts(self):
        out = repr(self.good())
        f = self.f
        for internal in (f.ctx.session, f.delivery.binding, f.delivery.sha256,
                         self.ticket.graph_pin, self.ticket.head_pin,
                         f.evidence.reviews[0].receipt, "synthetic-notice-v1",
                         "synthetic-parcel-v1", "scope_slot", "receipt", "coordinates"):
            self.assertNotIn(internal, out)
        self.assertIn("Syntetiskt visningsprov", out)

    def test_stage_only_ticket_wrong_surface_and_session(self):
        self.blocked(expected_ticket=None)
        self.blocked(candidate_ticket=None)
        self.blocked(current=replace(self.f.ctx, tick=12, surface="detail"))
        self.blocked(current=replace(self.f.ctx, tick=12, session="synthetic-session-b"))
        self.blocked(current=None)

    def test_unqualified_forbidden_surfaces_and_cache(self):
        for surface in ("map", "export_download", "notification", "cache_restore", "log_analytics"):
            self.blocked(current=replace(self.f.ctx, tick=12, surface=surface))
        for lane in ("cache", "backup", "restore"):
            self.blocked(delivery=replace(self.f.delivery, lane=lane))

    def test_rehashed_extra_is_neutral_no_parser_called(self):
        f = self.f
        raw = f.delivery.payload.replace(b'"rows":', b'"secret":"hidden","rows":')
        bad = replace(f.delivery, payload=raw, sha256=hashlib.sha256(raw).hexdigest())
        with mock.patch.object(v, "_sections", wraps=v._sections) as render:
            self.blocked(delivery=bad)
            render.assert_not_called()

    def test_repeat_view_rechecks_and_restriction_removes_model(self):
        with mock.patch.object(a, "recheck", wraps=a.recheck) as check:
            self.good()
            self.good()
            self.assertEqual(check.call_count, 2)
            self.f.transition(g.prepare)
            self.blocked()
            self.assertEqual(check.call_count, 3)

    def test_expiry_false_confirmation_and_missing_store_are_same_neutral(self):
        self.blocked(now=18)
        self.blocked(confirm=False)
        self.blocked(custody=self.f.custody.with_suffix(".missing"))

    def test_incomplete_scope_no_partial_and_independent_singleton(self):
        e = self.f.evidence
        self.blocked(evidence=replace(e, request=replace(e.request, coverage=("partial", "complete"))))
        req = replace(e.request, roster=(0,), relations=(e.request.relations[0],))
        self.scope(replace(e, context=replace(e.context, selection=(e.context.selection[0],)),
                           request=req, reviews=(e.reviews[0],)))
        self.assertEqual(len(self.good().sections), 1)

    def test_primary_only_rollback_neutral(self):
        f = self.f
        saved = f.primary.with_suffix(".saved")
        shutil.copyfile(f.primary, saved)
        f.transition(g.prepare)
        f.transition(g.apply)
        f.transition(g.reconcile)
        shutil.copyfile(saved, f.primary)
        self.blocked()

    def test_synchronized_rollback_with_stale_expectation_known_limitation(self):
        f = self.f
        before = self.good()
        first, second = f.primary.with_suffix(".old"), f.custody.with_suffix(".old")
        shutil.copyfile(f.primary, first)
        shutil.copyfile(f.custody, second)
        for step in (g.prepare, g.apply, g.reconcile):
            f.transition(step)
        self.blocked()
        # This is intentionally a regression of the limitation, not a pass
        # of an external monotonic custody or stale-display security control.
        shutil.copyfile(first, f.primary)
        shutil.copyfile(second, f.custody)
        self.assertEqual(self.good(), before)

    def test_old_ticket_never_crosses_surface(self):
        old = self.ticket
        e = self.f.evidence
        self.scope(replace(e, context=replace(e.context, surface="detail")))
        self.good()
        self.blocked(expected_ticket=old, candidate_ticket=old)
