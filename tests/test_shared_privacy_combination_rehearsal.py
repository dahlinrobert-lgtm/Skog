"""Invented fixtures only; no source rows, geometry coordinates or customer I/O."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import unittest

from scripts import shared_privacy_combination_rehearsal as m
from scripts import shared_field_privacy_rehearsal as p01
from scripts import shared_privacy_assessment_journal_rehearsal as j
from scripts import shared_privacy_lifecycle_rehearsal as l
from scripts import nature_snapshot_continuity_rehearsal as continuity

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def digest(label):
    return hashlib.sha256(("invented-combination:" + label).encode()).hexdigest()


def fixture(*uses):
    findings = tuple(j.Finding(dim, "CLEAR_SUPPORT", "documented_support",
                               "documentary", digest(dim), 2, 20)
                     for dim in j.DIMENSIONS)
    return j.Journal(j.Scope(uses, j.COMBINATION_PURPOSE if len(uses) > 1 else None),
                     j.RUBRIC_SHA256, p01.POLICY_SHA256, findings,
                     tuple((name, digest(name)) for name in j.JOURNAL_RECEIPTS),
                     "high", "not_resolved", "moderate", "low", 1, 18)


def finding(review, dimension, **changes):
    return replace(review, findings=tuple(replace(f, **changes) if f.dimension == dimension
                                          else f for f in review.findings))


PROJECT = "synthetic-project-layer"


def apply(ledger, number, records, *, complete=True):
    stamp = f"2026-01-{number:02d}T12:00:00Z"
    run = f"synthetic-run-{number}"
    body = {"schema": 1, "source": ledger.source, "run_id": run, "observed_at": stamp,
            "complete": complete, "expected_count": len(records),
            "records": [{"id": f"synthetic-{k}", "value": f"synthetic-{v}"} for k, v in records]}
    raw = json.dumps(body, sort_keys=True).encode()
    return continuity.propose(ledger, continuity.Intent(ledger.source, run, stamp,
                              hashlib.sha256(raw).hexdigest(), ledger.revision), raw)


def fence(use, alias):
    return l.Fence(l.Target(replace(use, operation="persist"), alias), 1, "active",
                   tuple((lane, digest(alias + lane)) for lane in l.LANES),
                   digest(alias + "receipt"), 1, 30, 25, False)


def copy(f):
    return l.Copy(f.target, f.generation, "derived", dict(f.lane_digests)["derived"])


class CombinationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P04A_V1.json").read_bytes()
        cls.policy = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json").read_bytes()
        cls.inherited = (DOCS / "LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json").read_bytes()
        cls.rubric = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P02A_20261228.md").read_bytes()

    def setUp(self):
        self.r = m.Request("J01", m.SCOPE, ("synthetic-notice-v1", "synthetic-parcel-v1"),
                           ("complete", "complete"), "OBSERVED", "notification_received",
                           True, True, (0, 1),
                           (m.Relation(0, "polygon_positive", 1, 100, 50),
                            m.Relation(1, "polygon_positive", 20, 100, 80)),
                           "relation_metadata_only")
        self.j = fixture(*m.USES)
        self.heads = tuple(fence(use, alias) for use, alias in zip(m.USES, m.ALIASES))
        self.copies = tuple(map(copy, self.heads))

    def all_hold(self, result):
        self.assertEqual(result.gate.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(result.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        return result

    def inspect(self, expected=None, candidate=None, **kw):
        expected = self.r if expected is None else expected
        result = m.inspect(kw.get("matrix", self.matrix), kw.get("policy", self.policy),
                           self.inherited, self.rubric, expected,
                           expected if candidate is None else candidate,
                           kw.get("journal", self.j), kw.get("candidate_journal", kw.get("journal", self.j)),
                           kw.get("expected_heads", self.heads), kw.get("actual_heads", self.heads),
                           kw.get("copies", self.copies), kw.get("tick", 10))
        self.all_hold(result)
        self.assertFalse(any((result.historical_owner_inferred, result.action_inferred,
                              result.absence_inferred, result.alert_inferred)))
        for v in ("synthetic-notice", "synthetic-parcel", self.copies[0].digest):
            self.assertNotIn(v, repr(result))
        return result

    def reject(self, expected=None, candidate=None, reason=None, **kw):
        result = self.inspect(expected, candidate, **kw)
        self.assertEqual(result.gate.classification, "unverified")
        self.assertEqual(result.relation_kinds, ())
        if reason:
            self.assertEqual(result.gate.reason, reason)

    def test_multiple_positive_relations_and_small_sliver(self):
        r = self.inspect()
        self.assertEqual(r.gate.classification, "synthetic_relation_metadata_consistent")
        self.assertEqual(r.relation_kinds, ("polygon_positive", "polygon_positive"))

    def test_distinct_relation_semantics(self):
        for kind in ("point", "line", "boundary", "near", "none"):
            with self.subTest(kind=kind):
                r = replace(self.r, relations=(m.Relation(0, kind, 0, 100, 50), self.r.relations[1]))
                self.assertEqual(self.inspect(r).relation_kinds, (kind, "polygon_positive"))

    def test_unknown_relation_abstains(self):
        r = replace(self.r, relations=(m.Relation(0, "unknown", 0, 0, 0), self.r.relations[1]))
        self.assertEqual(self.inspect(r).gate.classification, "synthetic_relation_abstained")

    def test_invalid_area_and_false_positive(self):
        for rel in (m.Relation(0, "polygon_positive", 0, 100, 50),
                    m.Relation(0, "polygon_positive", 51, 100, 50),
                    m.Relation(0, "polygon_positive", True, 100, 50),
                    m.Relation(0, "near", 1, 100, 50),
                    m.Relation(0, "polygon_positive", -1, 100, 50)):
            self.reject(replace(self.r, relations=(rel, self.r.relations[1])))

    def test_roster_missing_duplicate_reordered(self):
        for r in (replace(self.r, relations=self.r.relations[:1]),
                  replace(self.r, roster=(0, 0)),
                  replace(self.r, relations=self.r.relations[::-1]),
                  replace(self.r, roster=(False, 1))):
            self.reject(r)

    def test_unknown_crs_and_bad_geometry(self):
        for r in (replace(self.r, crs_verified=False), replace(self.r, geometry_valid=False)):
            self.assertEqual(self.inspect(r).gate.classification, "synthetic_relation_abstained")

    def test_quality_shape_rejects_nonbool(self):
        self.reject(replace(self.r, crs_verified=1))

    def test_incomplete_coverage_on_either_source(self):
        for status in ("partial", "failed", "stale", "unknown"):
            for cov in ((status, "complete"), ("complete", status)):
                r = self.inspect(replace(self.r, coverage=cov))
                self.assertEqual(r.gate.classification, "synthetic_relation_abstained")
                self.assertEqual(r.relation_kinds, ())

    def test_historical_current_geometry_not_historical_owner(self):
        r = replace(self.r, case="J02", date_role="historical_observed_current_geometry")
        self.assertEqual(self.inspect(r).gate.classification, "synthetic_relation_metadata_consistent")
        self.reject(replace(r, date_role="historic_owner"))
        self.reject(replace(self.r, date_role="harvest_completed"))

    def test_continuity_baseline_and_incomplete_no_deletion(self):
        base = apply(continuity.new_ledger(PROJECT), 1, [("a", "old"), ("b", "same")])
        self.assertEqual(base.new_transitions, ())
        self.assertEqual(self.inspect(replace(self.r, observation=base.code)).relation_kinds,
                         ("polygon_positive", "polygon_positive"))
        partial = apply(base.ledger, 2, [("a", "old")], complete=False)
        self.assertEqual(partial.new_transitions, ())
        self.assertEqual(partial.ledger.state, base.ledger.state)
        self.assertEqual(partial.ledger.transitions, base.ledger.transitions)
        self.assertEqual(self.inspect(replace(self.r, observation=partial.code)).gate.classification,
                         "synthetic_relation_abstained")

    def test_no_scope_upgrade_for_diary_or_event_join(self):
        for case in ("J03", "J04", "J06"):
            self.reject(replace(self.r, case=case), reason=m.BLOCKED[case])
        # Separate qualified synthetic relation still works.
        self.assertEqual(self.inspect().gate.reason, "ok")

    def test_diary_identity_or_wrong_product_cannot_substitute(self):
        for use in (replace(m.USES[0], source_id=p01.PROFILES[0],
                            view="diary_snapshot", field_path="diary_number"),
                    replace(m.USES[1], product_version="fixture-other"),
                    replace(m.USES[1], recipient_or_surface="synthetic_customer_candidate"),
                    replace(m.USES[0], purpose_id="identity_reconciliation")):
            self.reject(replace(self.r, scope=j.Scope((use, m.USES[1]), j.COMBINATION_PURPOSE)))

    def test_no_raw_projection_or_export(self):
        for proj in ("raw_geometry", "parcel_id", "owner", "export"):
            self.reject(replace(self.r, projection=proj))
        self.reject(replace(self.r, case="J07"), reason="raw_property_export_restricted")

    def test_generic_signal_no_pixels_or_actual_change(self):
        for kind in ("unknown", "invented_signal"):
            r = self.all_hold(m.generic_signal(self.matrix, kind, False))
            self.assertEqual(r.gate.classification, "synthetic_signal_abstained")
            self.assertFalse(r.action_inferred or r.absence_inferred)
        self.assertEqual(m.generic_signal(self.matrix, "invented_signal", True).gate.classification, "unverified")
        self.reject(replace(self.r, case="J05"))

    def test_exact_request_and_version_comparison(self):
        self.reject(candidate=replace(self.r, versions=("synthetic-notice-v2", self.r.versions[1])),
                    reason="current_request_mismatch")
        self.reject(replace(self.r, versions=("actual-v1", "synthetic-v1")))

    def test_journal_restriction_overrides_high_benefit(self):
        restricted = finding(self.j, "license_contract", status="CLEAR_RESTRICTION",
                             reason="binding_restriction", evidence_kind="binding")
        self.reject(journal=replace(restricted, benefit="high", residual_risk="low"),
                    reason="recorded_binding_restriction")

    def test_qualitative_gray_scale_not_legal_grant(self):
        review = finding(self.j, "law_privacy", status="QUALITATIVE_REVIEW",
                         reason="balancing_needed", evidence_kind="guidance")
        self.assertEqual(self.inspect(journal=review).gate.reason, "ok")

    def test_journal_mismatch_or_expired(self):
        self.reject(candidate_journal=replace(self.j, revision=2))
        self.reject(tick=19)
        other = fixture(m.USES[0])
        self.reject(journal=other, reason="journal_scope")

    def test_matrix_or_policy_tamper(self):
        self.reject(matrix=self.matrix + b"\n")
        self.reject(policy=self.policy + b"\n")

    def test_stale_copy_and_relabeled_digest(self):
        c = self.copies[0]
        self.reject(copies=(replace(c, generation=0), self.copies[1]))
        self.reject(copies=(replace(c, digest=self.copies[1].digest), self.copies[1]))
        self.reject(copies=self.copies[::-1])
        self.reject(copies=(replace(c, lane="raw"), self.copies[1]))

    def test_current_restriction_and_old_expected_head(self):
        old = self.heads[0]
        new = replace(old, generation=2, status="restricted", lane_digests=(),
                      effective_tick=9, decision_receipt=digest("restriction"))
        heads = (new, self.heads[1])
        self.reject(actual_heads=heads)
        self.reject(actual_heads=heads, expected_heads=heads)

    def test_copy_expiry_even_if_journal_current(self):
        h = replace(self.heads[0], retention_until_tick=9)
        self.reject(expected_heads=(h, self.heads[1]), actual_heads=(h, self.heads[1]))

    def comp(self, q, h=None, **kw):
        h = m.History() if h is None else h
        return self.all_hold(m.composition(kw.get("matrix", self.matrix),
            kw.get("expected_history", h), h, kw.get("expected_query", q), q,
            kw.get("expected_head", q.head)))

    def test_composition_exact_replay(self):
        q = m.Cohort(0b00001111, digest("head"))
        r = self.comp(q)
        self.assertEqual(r.gate.classification, "synthetic_composition_shape_consistent")
        replay = self.comp(q, r.history)
        self.assertTrue(replay.replay)
        self.assertEqual(replay.history, r.history)

    def test_small_group_or_complement(self):
        for mask in (1, 3, 0b11111100, 0b11111110, 0, 255, -1, 256, True):
            r = self.comp(m.Cohort(mask, digest("head")))
            self.assertEqual(r.gate.classification, "unverified")
            self.assertIsNone(r.history)

    def test_differencing_overlapping_complement_and_disjoint(self):
        q = m.Cohort(0b00001111, digest("head"))
        h = self.comp(q).history
        for mask in (0b00011111, 0b00000111, 0b00111100, 0b11110000, 0b01110000):
            r = self.comp(replace(q, mask=mask), h)
            self.assertEqual(r.gate.classification, "unverified")
            self.assertIsNone(r.history)

    def test_no_reset_by_relabel_or_revision(self):
        q = m.Cohort(0b00001111, digest("head"))
        h = self.comp(q).history
        for candidate in (replace(q, head=digest("new")), replace(q, compartment="synthetic-other"),
                          replace(q, surface="synthetic_customer_candidate")):
            self.assertIsNone(self.comp(candidate, h).history)
        self.assertIsNone(self.comp(q, h, expected_history=m.History()).history)
        self.assertIsNone(self.comp(q, expected_head=digest("different")).history)
        self.assertIsNone(self.comp(q, expected_query=replace(q, mask=0b11110000)).history)

    def test_synchronous_history_rollback_limitation(self):
        q = m.Cohort(0b00001111, digest("head"))
        h = self.comp(q).history
        other = replace(q, mask=0b11110000)
        self.assertIsNone(self.comp(other, h).history)
        # Both supplied histories lost together: equality cannot discover it.
        self.assertIsNotNone(self.comp(other, m.History()).history)


if __name__ == "__main__":
    unittest.main()
