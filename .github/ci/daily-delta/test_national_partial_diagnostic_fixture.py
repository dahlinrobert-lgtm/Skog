"""Run explicitly: no real source calls, provider identity or runtime authority."""
import copy
import unittest
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_diagnostic_fixture import DiagnosticSession


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket","socket.getaddrinfo","socket.create_connection"):
            p=patch(name,side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.args=dict(run_id="FXRUN0001",scope=SCOPE,
                       observed_at="2026-01-03T12:00:00Z",
                       terminal_at="2026-01-03T12:05:00Z",
                       initial_ids=["FX0001","FX0002","FX0003","FX0004"],
                       observed_ids=["FX0001","FX0003"],
                       integrity_verified=True,phase="unresolved_after_retries",
                       prior_final_attempts=0,safety_stop=False,
                       unresolved_retry_receipts={"FX0002":["empty"]*3,
                                                  "FX0004":["empty"]*3},
                       baseline={"scope":SCOPE,"observed_at":"2026-01-01T12:00:00Z",
                                 "ids":["FX0001","FX0002","FX0004"]})

    def session(self, **kw):
        args={**self.args,**kw}
        before=copy.deepcopy(args)
        result=DiagnosticSession(**args)
        self.assertEqual(args,before)
        return result

    def reserve(self, s, now="2026-01-03T12:05:01Z"):
        req=s.reserve(now=now)
        self.assertFalse(req["dispatch_allowed"])
        self.assertEqual(req["max_fixture_logical_attempts"],1)
        self.assertEqual(req["query_shape"],{"where":"1=1","returnIdsOnly":"true",
                                             "returnGeometry":"false","f":"json"})
        self.assertEqual(s.report["additional_metadata_reservations"],1)
        return req

    def finish(self,s,req,**kw):
        args=dict(reservation_sha256=req["reservation_sha256"],
                  run_id=req["fixture_run_id"],scope=req["scope"],
                  received_at="2026-01-03T12:05:02Z",outcome="observed",
                  final_ids=self.args["initial_ids"])
        args.update(kw)
        result=s.finish(**args)
        self.assert_report(result)
        return result

    def assert_report(self,r):
        for flag in ("production_authority","runtime_permission","snapshot_written",
                     "manifest_written","archive_changed","change_event_allowed"):
            self.assertIs(r[flag],False)
        self.assertEqual(r["actual_source_requests"],0)
        self.assertEqual(r["actual_attempt_status"],"unknown_no_attempt_ledger")
        p=r["positive_observation"]
        for flag in ("baseline_replaced","whole_day_verified","absence_is_removal",
                     "customer_publication_allowed","alerts_allowed","production_authority"):
            self.assertIs(p[flag],False)
        self.assertEqual(p["actual_source_requests"],0)

    def test_clean_partial_one_reservation_not_dispatch(self):
        s=self.session()
        self.assertEqual(s.report["diagnostic_state"],"ready_fixture")
        self.assertEqual(s.report["remaining_fixture_reservations"],1)
        self.assert_report(s.report)
        req=self.reserve(s)
        self.assertEqual(req["deadline_utc"],"2026-01-03T12:06:00Z")
        self.assertEqual(s.report["remaining_fixture_reservations"],0)
        with self.assertRaises(ValueError):
            self.reserve(s)
        self.finish(s,req)

    def test_stable_final_does_not_upgrade_partial(self):
        s=self.session()
        p=self.finish(s,self.reserve(s))["positive_observation"]
        self.assertEqual(p["status"],"partial")
        self.assertEqual(p["diagnostic"]["missing_still_listed_count"],2)
        self.assertEqual(p["diagnostic"]["missing_no_longer_listed_count"],0)
        self.assertTrue(p["diagnostic"]["inventory_stable"])
        self.assertEqual(p["positive_fixture_ids"],["FX0001","FX0003"])
        self.assertEqual(p["last_complete_baseline"],self.args["baseline"])

    def test_changed_equal_sized_inventory_separates_missing(self):
        s=self.session()
        p=self.finish(s,self.reserve(s),
                      final_ids=["FX0001","FX0003","FX0004","FX0005"])["positive_observation"]
        d=p["diagnostic"]
        self.assertFalse(d["inventory_stable"])
        self.assertEqual(d["missing_still_listed_count"],1)
        self.assertEqual(d["missing_no_longer_listed_count"],1)
        self.assertEqual(d["newly_listed_count"],1)
        self.assertEqual(d["unresolved_count"],2)
        self.assertEqual(p["positive_fixture_ids"],["FX0001","FX0003"])
        self.assertEqual(p["status"],"partial")

    def test_all_missing_no_longer_listed_still_partial(self):
        s=self.session()
        p=self.finish(s,self.reserve(s),
                      final_ids=["FX0001","FX0003"])["positive_observation"]
        self.assertEqual(p["status"],"partial")
        self.assertEqual(p["diagnostic"]["missing_no_longer_listed_count"],2)
        self.assertEqual(p["diagnostic"]["unresolved_count"],2)

    def test_failed_inventory_unknown_no_retry(self):
        s=self.session()
        r=self.finish(s,self.reserve(s),outcome="failed",final_ids=None)
        self.assertEqual(r["reason"],"diagnostic_failed")
        self.assertIsNone(r["positive_observation"]["diagnostic"]["inventory_stable"])
        with self.assertRaises(ValueError):
            self.reserve(s)

    def test_lost_response_consumes_slot(self):
        s=self.session()
        req=self.reserve(s)
        r=s.close_unknown()
        self.assertEqual(r["additional_metadata_reservations"],1)
        self.assertEqual(r["reason"],"outcome_unknown")
        self.assertIsNone(r["positive_observation"]["diagnostic"]["missing_no_longer_listed_count"])
        with self.assertRaises(ValueError):
            self.finish(s,req)
        with self.assertRaises(ValueError):
            s.close_unknown()

    def test_duplicate_result_rejected(self):
        s=self.session()
        req=self.reserve(s)
        self.finish(s,req)
        before=s.report
        with self.assertRaises(ValueError):
            self.finish(s,req)
        self.assertEqual(s.report,before)

    def test_no_positive_observation_not_eligible(self):
        s=self.session(observed_ids=[],
                       unresolved_retry_receipts={k:["empty"]*3 for k in self.args["initial_ids"]})
        self.assertEqual(s.report["reason"],"no_positive_observation")
        self.assertEqual(s.report["positive_observation"]["status"],"unavailable")
        with self.assertRaises(ValueError):
            self.reserve(s)

    def test_complete_retrieval_uses_existing_ordinary_path(self):
        s=self.session(observed_ids=self.args["initial_ids"],unresolved_retry_receipts={},
                       phase="ordinary_final_path")
        self.assertEqual(s.report["remaining_fixture_reservations"],0)
        self.assertEqual(s.report["positive_observation"]["status"],"inventory_unverified")
        with self.assertRaises(ValueError):
            self.reserve(s)

    def test_prior_final_attempt_blocks_extra(self):
        s=self.session(prior_final_attempts=1)
        self.assertEqual(s.report["reason"],"ordinary_or_already_attempted_final")
        with self.assertRaises(ValueError):
            self.reserve(s)

    def test_safety_stop_and_aborted_block(self):
        for args in (dict(safety_stop=True),dict(phase="aborted")):
            s=self.session(**args)
            self.assertEqual(s.report["reason"],"safety_stop")
            with self.assertRaises(ValueError):
                self.reserve(s)

    def test_retry_evidence_last_error_not_sufficient(self):
        for outcomes in (["empty"],["unknown","unknown","empty"],
                         ["transport_error","empty","empty"],
                         ["invalid_response","empty","empty"]):
            s=self.session(unresolved_retry_receipts={"FX0002":outcomes,"FX0004":["empty"]*3})
            self.assertEqual(s.report["reason"],"retry_evidence_incomplete_or_unsafe")
            self.assertEqual(s.report["additional_metadata_reservations"],0)
            with self.assertRaises(ValueError):
                self.reserve(s)

    def test_retry_receipt_roster_exact(self):
        for receipts in ({},{"FX0002":["empty"]*3},
                         {**self.args["unresolved_retry_receipts"],"FX0005":["empty"]*3}):
            with self.assertRaises(ValueError):
                self.session(unresolved_retry_receipts=receipts)

    def test_invalid_input_rejected(self):
        for args in (dict(integrity_verified=False),dict(scope="real"),
                     dict(run_id="real"),dict(prior_final_attempts=True),
                     dict(safety_stop=1),dict(phase="other"),
                     dict(terminal_at="2026-01-03T11:00:00Z"),
                     dict(initial_ids=["FX0001","FX0001"]),
                     dict(observed_ids=["FX0005"])):
            with self.subTest(args=args),self.assertRaises(ValueError):
                self.session(**args)

    def test_reservation_expiry_and_backdated_time(self):
        for now in ("2026-01-03T12:04:59Z","2026-01-03T12:06:00Z"):
            s=self.session()
            with self.assertRaises(ValueError):
                self.reserve(s,now)
            self.assertEqual(s.report["additional_metadata_reservations"],0)
            with self.assertRaises(ValueError):
                self.reserve(s)

    def test_receipt_window_boundary(self):
        s=self.session()
        req=self.reserve(s,now="2026-01-03T12:05:59Z")
        self.finish(s,req,received_at="2026-01-03T12:06:00Z")
        self.assertEqual(s.report["reason"],"diagnostic_observed")

    def test_late_or_backdated_receipt_consumes_slot(self):
        for at in ("2026-01-03T12:05:00Z","2026-01-03T12:06:01Z"):
            s=self.session()
            req=self.reserve(s)
            with self.assertRaises(ValueError):
                self.finish(s,req,received_at=at)
            self.assertEqual(s.report["diagnostic_state"],"closed")
            self.assertEqual(s.report["additional_metadata_reservations"],1)
            with self.assertRaises(ValueError):
                self.reserve(s)

    def test_receipt_scope_run_or_pin_mismatch(self):
        for kw in (dict(scope="other"),dict(run_id="FXRUN0002"),
                   dict(reservation_sha256="0"*64)):
            s=self.session()
            req=self.reserve(s)
            with self.assertRaises(ValueError):
                self.finish(s,req,**kw)
            self.assertEqual(s.report["reason"],"invalid_or_unverified_receipt")
            self.assertEqual(s.report["positive_observation"]["diagnostic"]["final_status"],"failed")

    def test_empty_duplicate_invalid_or_oversize_final_rejected(self):
        for ids in ([],["FX0001","FX0001"],["real"],["FX0001"]*1001):
            s=self.session()
            req=self.reserve(s)
            with self.assertRaises(ValueError):
                self.finish(s,req,final_ids=ids)
            self.assertEqual(s.report["positive_observation"]["diagnostic"]["final_status"],"failed")
            self.assertEqual(s.report["additional_metadata_reservations"],1)

    def test_failed_outcome_cannot_supply_inventory(self):
        s=self.session()
        req=self.reserve(s)
        with self.assertRaises(ValueError):
            self.finish(s,req,outcome="failed")
        self.assertEqual(s.report["positive_observation"]["diagnostic"]["final_status"],"failed")

    def test_input_and_returned_report_mutations_isolated(self):
        s=self.session()
        before=s.report
        self.args["observed_ids"].clear()
        self.args["baseline"]["ids"].clear()
        r=s.report
        r["positive_observation"]["positive_fixture_ids"].clear()
        self.assertEqual(s.report,before)
        req=self.reserve(s)
        req["query_shape"]["returnGeometry"]="true"
        self.assertEqual(s.report["additional_metadata_reservations"],1)

    def test_distinct_plan_bound_to_run(self):
        a,b=self.session(),self.session(run_id="FXRUN0002")
        ar,br=self.reserve(a),self.reserve(b)
        self.assertNotEqual(ar["reservation_sha256"],br["reservation_sha256"])
        with self.assertRaises(ValueError):
            self.finish(b,ar)
        self.assertEqual(b.report["additional_metadata_reservations"],1)

    def test_first_partial_no_baseline(self):
        s=self.session(baseline=None)
        p=self.finish(s,self.reserve(s))["positive_observation"]
        self.assertIsNone(p["last_complete_baseline"])
        self.assertEqual(p["status"],"partial")
