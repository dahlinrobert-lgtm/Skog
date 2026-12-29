"""Invented inputs only; no source rows, coordinates or actual customer I/O."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import unittest

from scripts import shared_privacy_customer_projection_rehearsal as m
from scripts import shared_privacy_combination_rehearsal as c
from scripts import shared_privacy_assessment_journal_rehearsal as j
from scripts import shared_privacy_lifecycle_rehearsal as l
from scripts import shared_field_privacy_rehearsal as p01

DOCS = Path(__file__).resolve().parents[1] / "docs"


def digest(label):
    return hashlib.sha256(("invented-projection:" + label).encode()).hexdigest()


def fixture_journal():
    findings = tuple(j.Finding(dim, "CLEAR_SUPPORT", "documented_support",
                               "documentary", digest(dim), 2, 20)
                     for dim in j.DIMENSIONS)
    return j.Journal(c.SCOPE, j.RUBRIC_SHA256, p01.POLICY_SHA256, findings,
                     tuple((name, digest(name)) for name in j.JOURNAL_RECEIPTS),
                     "high", "not_resolved", "moderate", "low", 1, 18)


def finding(review, dimension, **changes):
    return replace(review, findings=tuple(replace(f, **changes) if f.dimension == dimension
                                          else f for f in review.findings))


def fence(use, alias):
    return l.Fence(l.Target(replace(use, operation="persist"), alias), 1, "active",
                   tuple((lane, digest(alias + lane)) for lane in l.LANES),
                   digest(alias + "receipt"), 1, 30, 25, False)


def copy(f):
    return l.Copy(f.target, f.generation, "derived", dict(f.lane_digests)["derived"])


class CustomerProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P05A_V1.json").read_bytes()
        cls.matrix = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P04A_V1.json").read_bytes()
        cls.policy = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json").read_bytes()
        cls.inherited = (DOCS / "LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json").read_bytes()
        cls.rubric = (DOCS / "SKOGSSIKT_SHARED_FIELD_PRIVACY_P02A_20261228.md").read_bytes()

    def setUp(self):
        self.ctx = m.Context("synthetic-session-a", m.RECIPIENT, "feed_list", "J01",
                             (m.Selection(0, "selected_property"),
                              m.Selection(1, "shared_boundary_neighbor", True)), 10)
        self.req = c.Request("J01", c.SCOPE, ("synthetic-notice-v1", "synthetic-parcel-v1"),
                             ("complete", "complete"), "OBSERVED", "notification_received",
                             True, True, (0, 1),
                             (c.Relation(0, "polygon_positive", 20000, 50000, 80000),
                              c.Relation(1, "polygon_positive", 10000, 50000, 40000)),
                             "relation_metadata_only")
        self.journal = fixture_journal()
        self.heads = tuple(fence(use, alias) for use, alias in zip(c.USES, c.ALIASES))
        self.copies = tuple(map(copy, self.heads))
        self.reviews = tuple(m.Review(i, True, "qualified",
                m.Day("notification_received", "2026-01-02", True),
                m.Day("source_observed", "2026-01-03", True),
                "later_comparable_observation", "current_qualified", True, digest(f"review-{i}"))
                for i in self.req.roster)

    def call(self, **kw):
        ctx = kw.get("ctx", self.ctx)
        req = kw.get("req", self.req)
        journal = kw.get("journal", self.journal)
        heads = kw.get("heads", self.heads)
        copies = kw.get("copies", self.copies)
        reviews = kw.get("reviews", self.reviews)
        zero = kw.get("zero", ())
        result = m.project(kw.get("contract", self.contract), kw.get("matrix", self.matrix),
                    kw.get("policy", self.policy), self.inherited, self.rubric,
                    kw.get("expected_ctx", ctx), ctx,
                    kw.get("expected_req", req), req,
                    kw.get("expected_journal", journal), journal,
                    kw.get("expected_heads", heads), heads, copies,
                    kw.get("expected_reviews", reviews), reviews,
                    kw.get("expected_zero", zero), zero)
        self.assertEqual(result.gate.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(result.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        self.assertEqual(result.candidate_sha256, hashlib.sha256(result.candidate_bytes).hexdigest())
        decoded = json.loads(result.candidate_bytes)
        self.assertEqual(set(decoded), {"scopes", "rows"})
        self.assertEqual(result.candidate_bytes, json.dumps(decoded, ensure_ascii=True,
                         sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii"))
        for row in decoded["rows"]:
            self.assertEqual(set(row), set(m.ROW_FIELDS))
        for scope in decoded["scopes"]:
            self.assertEqual(set(scope), set(m.SCOPE_FIELDS))
        for forbidden in ("synthetic-session-a", "synthetic-notice-v1", "synthetic-parcel-v1",
                          "event_id", "case_reference", "coordinates", "diary_number",
                          self.copies[0].digest, self.reviews[0].receipt):
            self.assertNotIn(forbidden, result.candidate_bytes.decode())
        return result, decoded

    def reject(self, **kw):
        result, body = self.call(**kw)
        self.assertEqual(result.gate.classification, "synthetic_projection_unavailable")
        self.assertEqual(result.gate.reason, "unavailable")
        self.assertIsNone(result.candidate_binding)
        self.assertEqual(body, {"rows": [], "scopes": [{
            "source_label": None, "scope_slot": None, "selection_role": None,
            "coverage_status": "unknown", "freshness_status": "unknown",
            "result_state": "unavailable"}]})
        return result.candidate_bytes

    def positive(self, **kw):
        result, body = self.call(**kw)
        self.assertEqual(result.gate.classification, "synthetic_projection_candidate")
        self.assertTrue(p01._digest(result.candidate_binding))
        self.assertNotIn(result.candidate_binding, result.candidate_bytes.decode())
        return body

    def test_exact_contract_rosters(self):
        doc = json.loads(self.contract)
        self.assertEqual([x["name"] for x in doc["row_fields"]], list(m.ROW_FIELDS))
        self.assertEqual(doc["envelope"]["scope_fields"], list(m.SCOPE_FIELDS))
        self.assertEqual([x["id"] for x in doc["scenarios"] if x["row_fields"]], ["J01", "J02"])

    def test_two_denominators_multiple_relations_no_total(self):
        rows = self.positive()["rows"]
        self.assertEqual([r["scope_slot"] for r in rows], [0, 1])
        self.assertEqual([r["selection_role"] for r in rows],
                         ["selected_property", "shared_boundary_neighbor"])
        self.assertEqual([(r["intersection_area_ha"], r["share_property_pct"],
                           r["share_source_pct"]) for r in rows], [(2, 25, 40), (1, 25, 20)])
        self.assertTrue(all(r["area_display_state"] == "quantified" for r in rows))

    def test_tiny_positive_rounds_without_false_absence(self):
        req = replace(self.req, relations=(c.Relation(0, "polygon_positive", 1, 1000000, 1000000),
                                          self.req.relations[1]))
        r = self.positive(req=req)["rows"][0]
        self.assertEqual(r["relation_kind"], "polygon_positive")
        self.assertEqual(r["intersection_area_ha"], 0)
        self.assertEqual(r["area_display_state"], "below_precision")

    def test_half_up_rounding_only_fixture(self):
        req = replace(self.req, relations=(c.Relation(0, "polygon_positive", 50, 20000, 10000),
                                          self.req.relations[1]))
        r = self.positive(req=req)["rows"][0]
        self.assertEqual(r["intersection_area_ha"], .01)
        self.assertEqual(r["share_property_pct"], .5)
        self.assertEqual(r["share_source_pct"], .25)

    def test_area_withheld_or_denominator_unknown(self):
        for state in ("withheld", "denominator_unknown"):
            reviews = (replace(self.reviews[0], area_evidence=state), self.reviews[1])
            r = self.positive(reviews=reviews)["rows"][0]
            self.assertEqual([r[k] for k in ("intersection_area_ha", "share_property_pct",
                                            "share_source_pct")], [None, None, None])
            self.assertEqual(r["area_display_state"], "withheld")

    def test_impossible_denominators_or_positive_area(self):
        for rel in (c.Relation(0, "polygon_positive", 1, 0, 50000),
                    c.Relation(0, "polygon_positive", 50001, 50000, 80000),
                    c.Relation(0, "polygon_positive", 0, 50000, 80000)):
            self.reject(req=replace(self.req, relations=(rel, self.req.relations[1])))

    def test_boundary_row_not_zero_and_area_null(self):
        req = replace(self.req, relations=(c.Relation(0, "boundary", 0, 50000, 80000),
                                          self.req.relations[1]))
        b = self.positive(req=req)
        r = b["rows"][0]
        self.assertEqual(r["relation_kind"], "boundary_contact")
        self.assertEqual(r["area_display_state"], "not_applicable")
        self.assertEqual([r[k] for k in ("intersection_area_ha", "share_property_pct",
                                        "share_source_pct")], [None, None, None])
        self.assertEqual(b["scopes"][0]["result_state"], "candidate_rows")

    def test_unsupported_point_line_near_unknown(self):
        for kind in ("point", "line", "near", "unknown"):
            self.reject(req=replace(self.req, relations=(c.Relation(0, kind, 0, 50000, 80000),
                                                       self.req.relations[1])))

    def zero_case(self):
        req = replace(self.req, relations=(c.Relation(0, "none", 0, 50000, 80000),
                                          self.req.relations[1]))
        proof = m.ZeroProof(0, m.zero_binding(self.ctx, req, self.journal, self.heads,
                                             self.copies, self.reviews[0]),
                            digest("zero"), True, True)
        return req, proof

    def test_exact_independently_expected_zero_per_scope(self):
        req, proof = self.zero_case()
        b = self.positive(req=req, zero=(proof,))
        self.assertEqual([s["result_state"] for s in b["scopes"]],
                         ["verified_no_positive_relation", "candidate_rows"])
        self.assertEqual([r["scope_slot"] for r in b["rows"]], [1])

    def test_all_zero_separate_proofs(self):
        req = replace(self.req, relations=tuple(c.Relation(i, "none", 0, 50000, 80000)
                                                for i in self.req.roster))
        zero = tuple(m.ZeroProof(i, m.zero_binding(self.ctx, req, self.journal, self.heads,
                              self.copies, self.reviews[i]), digest(f"zero-{i}"), True, True)
                     for i in self.req.roster)
        b = self.positive(req=req, zero=zero)
        self.assertEqual(b["rows"], [])
        self.assertTrue(all(s["result_state"] == "verified_no_positive_relation" for s in b["scopes"]))

    def test_zero_missing_wrong_scope_or_relabel(self):
        req, proof = self.zero_case()
        self.reject(req=req)
        for z in (replace(proof, binding=digest("wrong")), replace(proof, slot=1),
                  replace(proof, complete_scope=False), replace(proof, no_suppressed=False),
                  replace(proof, receipt=self.reviews[0].receipt)):
            self.reject(req=req, zero=(z,))
        self.reject(req=req, zero=(replace(proof, receipt=digest("other")),),
                    expected_zero=(proof,))
        self.reject(req=req, zero=(proof,), ctx=replace(self.ctx, surface="detail"))

    def test_zero_never_from_boundary_or_partial(self):
        req, proof = self.zero_case()
        self.reject(zero=(proof,))
        self.reject(req=replace(req, coverage=("partial", "complete")), zero=(proof,))

    def test_incomplete_scope_neutral_and_independent_scope_still_works(self):
        failures = []
        for st in ("partial", "failed", "stale", "unknown"):
            for cov in ((st, "complete"), ("complete", st)):
                failures.append(self.reject(req=replace(self.req, coverage=cov)))
        self.assertEqual(len(set(failures)), 1)
        ctx = replace(self.ctx, selection=self.ctx.selection[:1])
        req = replace(self.req, roster=(0,), relations=self.req.relations[:1])
        self.assertEqual(len(self.positive(ctx=ctx, req=req, reviews=self.reviews[:1])["rows"]), 1)

    def test_invalid_crs_invalid_geometry_and_unknown_observation(self):
        for req in (replace(self.req, crs_verified=False), replace(self.req, geometry_valid=False),
                    replace(self.req, observation="QUARANTINED_INCOMPLETE")):
            self.reject(req=req)

    def test_null_or_unqualified_dates_no_fallback(self):
        rv = replace(self.reviews[0], received=m.Day("notification_received", None, True),
                     observed=m.Day("source_observed", "2026-01-03", False))
        r = self.positive(reviews=(rv, self.reviews[1]))["rows"][0]
        self.assertIsNone(r["source_received_day"])
        self.assertIsNone(r["observed_day"])
        rv = replace(rv, observed=m.Day("source_observed", "2026-01-03", True))
        r = self.positive(reviews=(rv, self.reviews[1]))["rows"][0]
        self.assertIsNone(r["source_received_day"])
        self.assertEqual(r["observed_day"], "2026-01-03")

    def test_wrong_date_roles_invalid_date_future_order(self):
        for received in (m.Day("source_observed", "2026-01-02", True),
                         m.Day("notification_received", "2026-02-30", True),
                         m.Day("notification_received", "20260102", True),
                         m.Day("notification_received", "2026-01-04", True)):
            self.reject(reviews=(replace(self.reviews[0], received=received), self.reviews[1]))

    def test_historical_current_geometry(self):
        ctx = replace(self.ctx, case="J02", surface="watch_history")
        req = replace(self.req, case="J02", date_role="historical_observed_current_geometry")
        reviews = tuple(replace(x, observation_kind="historical_observation",
                               freshness="historical_qualified") for x in self.reviews)
        row = self.positive(ctx=ctx, req=req, reviews=reviews)["rows"][0]
        self.assertEqual(row["geometry_basis"], "current_property_geometry")
        self.assertEqual(row["event_kind"], "planned_notification")
        self.assertEqual(row["observation_kind"], "historical_observation")
        self.reject(ctx=ctx, req=req)  # Cannot relabel later/current assertion as history.

    def test_baseline_and_replay_no_implicit_activity(self):
        req = replace(self.req, observation="BASELINE")
        reviews = tuple(replace(x, observation_kind="baseline") for x in self.reviews)
        self.assertEqual(self.positive(req=req, reviews=reviews)["rows"][0]["observation_kind"], "baseline")
        self.reject(req=req)
        self.reject(req=replace(self.req, observation="REPLAY"))

    def test_selection_roles_no_implicit_neighbor(self):
        for bad in (m.Selection(1, "shared_boundary_neighbor", False),
                    m.Selection(1, "corner_touch", True), m.Selection(1, "nearby", True),
                    m.Selection(1, "selected_property", True), m.Selection(True, "selected_property")):
            self.reject(ctx=replace(self.ctx, selection=(self.ctx.selection[0], bad)))
        self.reject(ctx=replace(self.ctx, selection=self.ctx.selection[::-1]))

    def test_scope_and_product_mismatch(self):
        self.reject(ctx=replace(self.ctx, selection=self.ctx.selection[:1]))
        self.reject(req=replace(self.req, versions=("synthetic-other", self.req.versions[1])),
                    expected_req=self.req)
        self.reject(req=replace(self.req, scope=replace(c.SCOPE, uses=(c.USES[0],
                   replace(c.USES[1], product_version="fixture-other")))))

    def test_exact_recipient_session_and_surface(self):
        for bad in (replace(self.ctx, recipient="public"), replace(self.ctx, session="real-account"),
                    replace(self.ctx, surface="map"), replace(self.ctx, surface="export_download"),
                    replace(self.ctx, surface="notification"), replace(self.ctx, surface="cache_restore")):
            self.reject(ctx=bad)
        self.reject(ctx=replace(self.ctx, session="synthetic-session-b"), expected_ctx=self.ctx)
        self.reject(ctx=replace(self.ctx, surface="detail"), expected_ctx=self.ctx)

    def test_feed_detail_history_same_schema_no_enrichment(self):
        base, _ = self.call()
        for surface in m.SURFACES:
            result, _ = self.call(ctx=replace(self.ctx, surface=surface))
            self.assertEqual(base.candidate_bytes, result.candidate_bytes)
            self.assertEqual(base.candidate_binding == result.candidate_binding,
                             surface == self.ctx.surface)

    def test_same_bytes_different_scope_version_or_session_binding(self):
        base, _ = self.call()
        for changes in ({"ctx": replace(self.ctx, session="synthetic-session-b")},
                        {"req": replace(self.req, versions=("synthetic-notice-v2",
                                                           self.req.versions[1]))},
                        {"reviews": (replace(self.reviews[0], receipt=digest("new-review")),
                                     self.reviews[1])}):
            result, _ = self.call(**changes)
            self.assertEqual(base.candidate_bytes, result.candidate_bytes)
            self.assertNotEqual(base.candidate_binding, result.candidate_binding)

    def test_other_scenarios_neutral_no_case_rows(self):
        for case in ("J03", "J04", "J05", "J06", "J07"):
            self.reject(ctx=replace(self.ctx, case=case), req=replace(self.req, case=case))

    def test_review_unqualified_or_scope_mismatch_no_leak(self):
        a = self.reject(reviews=(replace(self.reviews[0], row_qualified=False), self.reviews[1]))
        b = self.reject(reviews=(replace(self.reviews[0], attribution_qualified=False), self.reviews[1]))
        self.assertEqual(a, b)
        self.reject(reviews=(replace(self.reviews[0], area_evidence="raw"), self.reviews[1]))
        self.reject(reviews=self.reviews[::-1])
        self.reject(reviews=(replace(self.reviews[0], receipt=self.reviews[1].receipt), self.reviews[1]))
        self.reject(reviews=(replace(self.reviews[0], area_evidence="withheld"), self.reviews[1]),
                    expected_reviews=self.reviews)

    def test_restriction_high_benefit_and_missing_evidence(self):
        restriction = finding(self.journal, "license_contract", status="CLEAR_RESTRICTION",
                              reason="binding_restriction", evidence_kind="binding")
        self.reject(journal=replace(restriction, benefit="high", residual_risk="low"))
        missing = finding(self.journal, "law_privacy", status="INSUFFICIENT_EVIDENCE",
                          reason="missing_evidence", evidence_kind="none", receipt=None)
        self.reject(journal=missing)
        opened = finding(self.journal, "license_contract", status="CONDITIONAL_SUPPORT",
                         reason="conditions_open", evidence_kind="documentary")
        self.reject(journal=opened)

    def test_qualitative_review_not_automatic_legal_restriction(self):
        qualitative = finding(self.journal, "law_privacy", status="QUALITATIVE_REVIEW",
                              reason="balancing_needed", evidence_kind="guidance")
        self.assertEqual(len(self.positive(journal=qualitative)["rows"]), 2)

    def test_stale_copy_journal_or_head(self):
        self.reject(copies=(replace(self.copies[0], generation=0), self.copies[1]))
        self.reject(copies=(replace(self.copies[0], digest=self.copies[1].digest), self.copies[1]))
        self.reject(ctx=replace(self.ctx, tick=19))
        self.reject(journal=replace(self.journal, revision=2), expected_journal=self.journal)
        h = replace(self.heads[0], status="restricted", lane_digests=(), generation=2,
                    effective_tick=9, decision_receipt=digest("restriction"))
        self.reject(heads=(h, self.heads[1]), expected_heads=self.heads)
        self.reject(heads=(h, self.heads[1]))

    def test_pin_tamper(self):
        self.reject(contract=self.contract + b"\n")
        self.reject(matrix=self.matrix + b"\n")
        self.reject(policy=self.policy + b"\n")

    def test_raw_dict_and_extra_nested_field_not_admitted(self):
        self.reject(ctx={"raw_id": "invented-id"})
        self.reject(req={"geometry": {"type":"Polygon"}})
        self.reject(reviews=({"raw_id": "invented-id"}, self.reviews[1]))


if __name__ == "__main__":
    unittest.main()
