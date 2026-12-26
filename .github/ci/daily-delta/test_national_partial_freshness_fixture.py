"""Run explicitly with unittest; no provider, actual geometry or customer data."""
import copy
import sqlite3
import unittest
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_custody_fixture import (
    RIGHTS, PRODUCT, LAYER, append, baseline_pin, canonical, digest,
    initialize, make_packet, verify_packet,
)
from national_partial_freshness_fixture import project


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.baseline = {"scope": SCOPE, "observed_at": "2026-01-01T12:00:00Z",
                         "ids": ["FX0001", "FX0002", "FX0004"]}
        self.pin = baseline_pin(self.baseline)
        self.head = initialize(self.conn, self.pin)
        self.roster = ["FX0001", "FX0002", "FX0003", "FX0004", "FX0005", "FX0006"]
        self.args = dict(scope=SCOPE, product=PRODUCT, layer=LAYER, rights=RIGHTS,
                         baseline=self.baseline, pin=self.pin,
                         as_of="2026-01-10T12:00:00Z", recent_window_hours=48,
                         requested_ids=self.roster)
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            guard = patch(name, side_effect=AssertionError("network denied"))
            guard.start()
            self.addCleanup(guard.stop)

    def packet(self, run_id, at, ids, records, *, baseline="default", final_status="observed"):
        baseline = self.baseline if baseline == "default" else baseline
        inputs = dict(scope=SCOPE, observed_at=at, initial_ids=ids,
                      observed_ids=[r["id"] for r in records], integrity_verified=True,
                      final_status=final_status,
                      final_ids=ids if final_status == "observed" else None,
                      baseline=baseline)
        return make_packet(run_id=run_id, rights=RIGHTS, product=PRODUCT, layer=LAYER,
                           decision_inputs=inputs, records=records)

    def put(self, raw):
        self.head = append(self.conn, pin=self.pin, expected_head=self.head,
                           raw=raw, expected_packet_sha=digest(raw))

    def first(self):
        self.put(self.packet("FXRUN0001", "2026-01-03T12:00:00Z",
                             ["FX0001", "FX0002", "FX0003"],
                             [{"id": "FX0001", "value": "fixture-a"},
                              {"id": "FX0003", "value": "fixture-b"}]))

    def second(self):
        self.put(self.packet("FXRUN0002", "2026-01-09T12:00:00Z",
                             ["FX0001", "FX0003", "FX0005"],
                             [{"id": "FX0001", "value": "fixture-c"},
                              {"id": "FX0005", "value": "fixture-b"}],
                             final_status="failed"))

    def view(self, **kw):
        args = {**self.args, "expected_head": self.head, **kw}
        before = copy.deepcopy(args)
        result = project(self.conn, **args)
        self.assertEqual(args, before)
        for flag in ("whole_day_verified", "absence_is_removal", "change_event_allowed",
                     "customer_publication_allowed", "alerts_allowed", "production_authority"):
            self.assertIs(result[flag], False)
        self.assertIsNone(result["geographic_coverage"])
        self.assertIsNone(result["source_event_at"])
        self.assertEqual(result["attempt_status"], "unknown_no_attempt_ledger")
        for r in result["rows"]:
            self.assertIs(r["current_presence_verified"], False)
            self.assertIsNone(r["source_event_at"])
        return result

    @staticmethod
    def rows(result):
        return {r["fixture_id"]: r for r in result["rows"]}

    def test_irregular_observations_keep_separate_ages(self):
        self.first()
        self.second()
        r = self.view()
        rows = self.rows(r)
        self.assertEqual(rows["FX0001"]["availability"], "positive_recent")
        self.assertEqual(rows["FX0001"]["evidence_age_seconds"], 86400)
        self.assertEqual(rows["FX0003"]["availability"], "positive_older")
        self.assertEqual(rows["FX0003"]["evidence_age_seconds"], 7*86400)
        self.assertEqual(rows["FX0002"]["availability"], "baseline_only")
        self.assertEqual(rows["FX0002"]["evidence_age_seconds"], 9*86400)
        self.assertEqual(rows["FX0006"]["availability"], "unknown")
        self.assertIsNone(rows["FX0006"]["evidence_age_seconds"])

    def test_partial_does_not_refresh_complete_baseline(self):
        self.first()
        before = self.view()["last_complete_fixture"]
        self.second()
        self.assertEqual(self.view()["last_complete_fixture"], before)
        self.assertEqual(before["observed_at"], self.baseline["observed_at"])

    def test_omission_in_later_partial_is_not_deletion_or_refresh(self):
        self.first()
        self.second()
        row = self.rows(self.view())["FX0003"]
        self.assertFalse(row["observed_in_latest_retained_partial"])
        self.assertEqual(row["latest_positive_at"], "2026-01-03T12:00:00Z")
        self.assertEqual(row["positive_capture_count"], 1)

    def test_payload_versions_not_change_events(self):
        self.first()
        self.second()
        row = self.rows(self.view())["FX0001"]
        self.assertEqual(row["distinct_observed_payload_count"], 2)
        self.assertEqual(row["positive_capture_count"], 2)
        self.assertEqual(row["latest_positive_sha256"],
                         digest(canonical({"id": "FX0001", "value": "fixture-c"})))

    def test_same_payload_reobserved_counts_separate_capture(self):
        self.first()
        self.put(self.packet("FXRUN0002", "2026-01-09T12:00:00Z",
                             ["FX0001", "FX0003"], [{"id": "FX0001", "value": "fixture-a"}]))
        row = self.rows(self.view())["FX0001"]
        self.assertEqual(row["distinct_observed_payload_count"], 1)
        self.assertEqual(row["positive_capture_count"], 2)
        self.assertEqual(row["latest_positive_at"], "2026-01-09T12:00:00Z")

    def test_historical_cutoff_does_not_expose_future_capture(self):
        self.first()
        before = self.view(as_of="2026-01-05T12:00:00Z")
        self.second()
        self.assertEqual(before, self.view(as_of="2026-01-05T12:00:00Z"))
        self.assertEqual(self.rows(before)["FX0005"]["availability"], "unknown")

    def test_cutoff_before_first_complete_has_unknown_baseline(self):
        self.first()
        r = self.view(as_of="2025-12-31T12:00:00Z")
        self.assertIsNone(r["last_complete_fixture"])
        self.assertIsNone(r["last_retained_partial"])
        self.assertTrue(all(x["availability"] == "unknown" and
                            x["listed_at_complete_fixture"] is None for x in r["rows"]))

    def test_no_partial_keeps_baseline_only_not_fabricated_zero(self):
        r = self.view()
        self.assertIsNone(r["last_retained_partial"])
        self.assertEqual(self.rows(r)["FX0001"]["availability"], "baseline_only")
        self.assertIsNone(self.rows(r)["FX0001"]["observed_in_latest_retained_partial"])
        self.assertEqual(self.rows(r)["FX0006"]["availability"], "unknown")

    def test_complete_nonmembership_does_not_create_presence_claim(self):
        self.first()
        r = self.rows(self.view())
        self.assertFalse(r["FX0003"]["listed_at_complete_fixture"])
        self.assertFalse(r["FX0006"]["listed_at_complete_fixture"])
        self.assertEqual(r["FX0006"]["availability"], "unknown")

    def test_age_window_exact_boundary_and_one_second_later(self):
        self.first()
        self.assertEqual(self.rows(self.view(as_of="2026-01-05T12:00:00Z"))["FX0001"]["availability"],
                         "positive_recent")
        self.assertEqual(self.rows(self.view(as_of="2026-01-05T12:00:01Z"))["FX0001"]["availability"],
                         "positive_older")

    def test_exact_capture_cutoff(self):
        self.first()
        self.assertEqual(self.rows(self.view(as_of="2026-01-03T12:00:00Z"))["FX0001"]["evidence_age_seconds"], 0)

    def test_latest_partial_counts_are_not_area_coverage(self):
        self.first()
        self.second()
        r = self.view()
        self.assertEqual(r["last_retained_partial"]["observed_count"], 2)
        self.assertEqual(r["last_retained_partial"]["initial_count"], 3)
        self.assertEqual(r["last_retained_partial"]["unresolved_count"], 1)
        self.assertEqual(r["requested_fixture_count"], 6)
        self.assertIsNone(r["geographic_coverage"])

    def test_no_baseline_with_first_partial(self):
        other = sqlite3.connect(":memory:")
        self.addCleanup(other.close)
        pin = baseline_pin(None)
        head = initialize(other, pin)
        raw = self.packet("FXRUN0001", "2026-01-03T12:00:00Z",
                          ["FX0001", "FX0002"], [{"id": "FX0001", "value": "fixture-a"}], baseline=None)
        head = append(other, pin=pin, expected_head=head, raw=raw, expected_packet_sha=digest(raw))
        r = project(other, **{**self.args, "baseline": None, "pin": pin, "expected_head": head})
        self.assertIsNone(r["last_complete_fixture"])
        self.assertEqual(self.rows(r)["FX0001"]["availability"], "positive_older")
        self.assertIsNone(self.rows(r)["FX0001"]["listed_at_complete_fixture"])

    def test_roster_order_canonical_and_no_unrequested_rows(self):
        self.first()
        a = self.view(requested_ids=["FX0003", "FX0001"])
        self.assertEqual(a, self.view(requested_ids=["FX0001", "FX0003"]))
        self.assertEqual([r["fixture_id"] for r in a["rows"]], ["FX0001", "FX0003"])

    def test_wrong_scope_rights_layer_or_product_rejected(self):
        for kw in ({"scope": "different"}, {"rights": "customer"},
                   {"layer": "other"}, {"product": "other"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.view(**kw)

    def test_invalid_cutoff_window_or_roster_rejected(self):
        for kw in ({"as_of": "2026-01-31 12:00"}, {"as_of": "2026-02-30T12:00:00Z"},
                   {"recent_window_hours": 0}, {"recent_window_hours": True},
                   {"recent_window_hours": 721}, {"requested_ids": []},
                   {"requested_ids": ["FX0001", "FX0001"]}, {"requested_ids": ["real"]}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.view(**kw)

    def test_bad_baseline_or_stale_head_fails_closed(self):
        old = self.head
        self.first()
        with self.assertRaisesRegex(ValueError, "checkpoint mismatch"):
            self.view(expected_head=old)
        with self.assertRaisesRegex(ValueError, "baseline pin mismatch"):
            self.view(baseline={**self.baseline, "ids": ["FX0001"]})

    def test_corrupted_later_capture_blocks_even_historical_projection(self):
        self.first()
        self.second()
        self.conn.execute("UPDATE fixture_captures SET packet=? WHERE ordinal=2", (b"{}",))
        self.conn.commit()
        with self.assertRaises(ValueError):
            self.view(as_of="2026-01-04T12:00:00Z")

    def test_projection_is_read_only(self):
        self.first()
        self.second()
        before = list(self.conn.iterdump())
        self.view()
        self.view(as_of="2026-01-04T12:00:00Z")
        self.assertEqual(list(self.conn.iterdump()), before)


if __name__ == "__main__":
    unittest.main()
