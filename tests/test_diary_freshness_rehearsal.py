"""D2.2f fixture-clock oracle with independently retained D2.2b receipt pins."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import diary_freshness_rehearsal as f
from scripts import diary_incremental_cursor_rehearsal as d


def scope(query="synthetic-nature", mode="modified"):
    return {"source": d.DIARY, "county": "synthetic-county", "query": query,
            "mode": mode, "contract": "synthetic-v1"}


A = {"case": "synthetic-ca", "version": 1, "registration": 1,
     "modified": 1, "value": "synthetic-a"}
B = {"case": "synthetic-cb", "version": 1, "registration": 5,
     "modified": 5, "value": "synthetic-b"}
A2 = {"case": "synthetic-ca", "version": 2, "registration": 1,
      "modified": 5, "value": "synthetic-aa"}


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.scope = scope()
        self.db = d.create(Path(self.tmp.name), self.scope)

    def attempt(self, tick, kind, low, high, slots, *, missing=False, failed=False):
        """Actual D2.2b disposable fixture commit; pin retained before projection."""
        state, old_pins = d.check(self.db)
        n = state["seq"] + 1
        p = {"scope": self.scope, "run": f"synthetic-r{n}", "observed": f.timestamp(tick),
             "seq": state["seq"], "revision": state["revision"], "kind": kind,
             "clock": "synthetic-integer-tick-v1", "lower": low, "upper": high,
             "snapshot": f"synthetic-s{n}", "slots": [[d.sha(d.raw(r)) for r in page] for page in slots]}
        raw = d.raw(p)
        pin = d.sha(raw)
        pages = tuple(d.raw({"plan": pin, "snapshot": p["snapshot"], "index": i,
                             "ok": not failed, "terminal": i == len(slots) and not failed,
                             "rows": [] if failed else rows})
                      for i, rows in enumerate(slots, 1)
                      if not missing or i != len(slots))
        code, receipt = d.append(self.db, raw, pin, pages, expected_prefix=old_pins)
        self.assertIn(code, f.COMPLETE + f.QUARANTINE)
        self.assertEqual(d.check(self.db)[1], old_pins + (receipt,))
        return f.Attempt(tick, raw, pin, pages, receipt)

    def baseline(self, tick=0):
        return self.attempt(tick, "baseline", 0, 5, [[A]])

    def window(self, tick, *, slots=None, **kw):
        return self.attempt(tick, "window", 3, 8, slots if slots is not None else [[B]], **kw)

    def reconcile(self, tick, high=8, rows=(A, B)):
        return self.attempt(tick, "reconcile", 0, high, [list(rows)])

    def evaluate(self, events, as_of, pins=None, s=None):
        s = self.scope if s is None else s
        events = tuple(events)
        if pins is None:
            pins = tuple(f.event_pin(s, e) for e in events)
        out = f.evaluate(s, events, pins, as_of)
        self.assertFalse(out.acquisition_allowed)
        self.assertFalse(out.notification_allowed)
        self.assertFalse(out.deletion_allowed)
        self.assertFalse(out.customer_release_allowed)
        return out

    def test_no_baseline_and_derived_only(self):
        out = self.evaluate([], 4)
        self.assertEqual(out.status, "NO_BASELINE")
        self.assertIsNone(out.age_ticks)
        derived = self.evaluate([f.Marker(3, "derived")], 4)
        self.assertEqual(derived.status, "NO_BASELINE")
        self.assertEqual(derived.last_derived_tick, 3)
        self.assertEqual(derived.case_history_sha256, out.case_history_sha256)

    def test_baseline_age_boundary_and_no_historical_alerts(self):
        a = self.baseline()
        for tick, label in ((0, "RECENT_SCOPE_ONLY"), (2, "RECENT_SCOPE_ONLY"), (3, "STALE")):
            out = self.evaluate([a], tick)
            self.assertEqual((out.status, out.age_ticks), (label, tick))
            self.assertEqual(out.last_complete_receipt, a.receipt_pin)
            self.assertEqual((out.observed_cases, out.observed_versions, out.candidate_count), (1, 1, 0))

    def test_pause_resume_and_derived_do_not_refresh(self):
        a = self.baseline()
        before = self.evaluate([a], 0)
        paused = self.evaluate([a, f.Marker(1, "pause"), f.Marker(2, "derived")], 2)
        self.assertEqual((paused.status, paused.last_complete_tick, paused.last_derived_tick),
                         ("PAUSED", 0, 2))
        self.assertTrue(paused.gap_unresolved)
        self.assertEqual(paused.case_history_sha256, before.case_history_sha256)
        resumed = self.evaluate([a, f.Marker(1, "pause"), f.Marker(2, "resume")], 2)
        self.assertEqual(resumed.status, "RECOVERY_PENDING")
        self.assertFalse(resumed.paused)
        self.assertEqual(resumed.last_complete_receipt, a.receipt_pin)

    def test_pause_without_baseline_does_not_invent_observation(self):
        out = self.evaluate([f.Marker(0, "pause")], 4)
        self.assertEqual(out.status, "PAUSED")
        self.assertIsNone(out.last_complete_receipt)
        self.assertEqual(out.observed_cases, 0)

    def test_implicit_gap_and_recent_window_is_not_reconciled(self):
        a = self.baseline()
        w = self.window(4)
        out = self.evaluate([a, w], 4)
        self.assertEqual((out.status, out.last_complete_tick, out.age_ticks),
                         ("RECOVERY_PENDING", 4, 0))
        self.assertTrue(out.gap_unresolved)
        self.assertEqual(out.modification_cursor, 8)
        self.assertEqual(out.observed_cases, 2)

    def test_explicit_miss_and_empty_window_preserve_case_history(self):
        a = self.baseline()
        w = self.window(2, slots=[[]])
        old = self.evaluate([a], 0)
        out = self.evaluate([a, f.Marker(1, "missed"), w], 2)
        self.assertEqual(out.status, "RECOVERY_PENDING")
        self.assertEqual(out.case_history_sha256, old.case_history_sha256)
        self.assertEqual(out.last_complete_receipt, w.receipt_pin)
        self.assertEqual((out.observed_cases, out.candidate_count, out.modification_cursor), (1, 0, 8))

    def test_missing_page_does_not_advance_last_complete_cursor_or_cases(self):
        a = self.baseline()
        w = self.window(1, slots=[[A2], [B]], missing=True)
        old = self.evaluate([a], 0)
        out = self.evaluate([a, w], 1)
        self.assertEqual(out.status, "INCOMPLETE")
        self.assertIn(out.last_attempt_code, f.QUARANTINE)
        self.assertEqual(out.last_attempt_tick, 1)
        self.assertEqual(out.last_complete_receipt, a.receipt_pin)
        self.assertEqual(out.case_history_sha256, old.case_history_sha256)
        self.assertEqual((out.sequence, out.revision, out.modification_cursor), (2, 1, 5))

    def test_failed_attempt_not_zero_and_stale_takes_precedence(self):
        a = self.baseline()
        w = self.window(1, failed=True)
        out = self.evaluate([a, w], 3)
        self.assertEqual(out.status, "STALE")
        self.assertIn(out.last_attempt_code, f.QUARANTINE)
        self.assertEqual(out.observed_cases, 1)
        self.assertEqual(out.last_complete_tick, 0)

    def test_reconcile_alone_does_not_refresh_or_clear_gap(self):
        a = self.baseline()
        r = self.reconcile(3, high=5, rows=(A,))
        out = self.evaluate([a, f.Marker(1, "missed"), r], 3)
        self.assertEqual(out.status, "STALE")
        self.assertTrue(out.gap_unresolved)
        self.assertEqual(out.last_complete_tick, 0)
        self.assertEqual(out.last_reconcile_receipt, r.receipt_pin)
        self.assertEqual(out.reconciled_fence, 5)

    def test_post_gap_window_then_recent_bound_reconcile_closes_fixture_gap(self):
        a = self.baseline()
        w = self.window(4)
        r = self.reconcile(5)
        events = [a, f.Marker(1, "pause"), f.Marker(3, "resume"), w, r]
        out = self.evaluate(events, 5)
        self.assertEqual(out.status, "RECENT_SCOPE_ONLY")
        self.assertFalse(out.gap_unresolved)
        self.assertEqual((out.last_complete_tick, out.last_reconcile_tick, out.reconciled_fence), (4, 5, 8))
        state, _ = d.check(self.db)
        self.assertEqual(out.case_history_sha256, d.sha(d.raw({k: state[k] for k in ("versions", "latest", "candidates")})))
        self.assertEqual(out.candidate_count, 1)
        self.assertTrue(self.evaluate(events, 7).gap_unresolved)

    def test_reconcile_after_window_too_late_does_not_close_gap(self):
        a = self.baseline()
        w = self.window(4)
        r = self.reconcile(7)
        out = self.evaluate([a, w, r], 7)
        self.assertEqual(out.status, "STALE")
        self.assertTrue(out.gap_unresolved)

    def test_new_miss_between_window_and_reconcile_blocks_closure(self):
        a = self.baseline()
        w = self.window(4)
        r = self.reconcile(6)
        out = self.evaluate([a, w, f.Marker(5, "missed"), r], 6)
        self.assertEqual(out.status, "RECOVERY_PENDING")
        self.assertTrue(out.gap_unresolved)

    def test_baseline_after_earlier_missing_is_not_historical_backfill(self):
        a = self.baseline(2)
        out = self.evaluate([f.Marker(1, "missed"), a], 2)
        self.assertTrue(out.gap_unresolved)
        self.assertEqual(out.candidate_count, 0)

    def test_distinct_scope_and_marker_pins(self):
        marker = f.Marker(1, "pause")
        pin = f.event_pin(self.scope, marker)
        other = scope("synthetic-water")
        with self.assertRaises(d.Hold):
            self.evaluate([marker], 1, (pin,), s=other)
        self.assertEqual(self.evaluate([], 3, s=other).status, "NO_BASELINE")

    def test_scope_and_time_tampering_rejected_even_when_outer_rehashed(self):
        a = self.baseline()
        with self.assertRaises(d.Hold):
            self.evaluate([a], 0, s=scope("synthetic-water"))
        with self.assertRaises(d.Hold):
            self.evaluate([replace(a, tick=1)], 1)
        with self.assertRaises(d.Hold):
            self.evaluate([replace(a, receipt_pin="0" * 64)], 0)

    def test_marker_mutation_and_event_order_rejected(self):
        a = self.baseline()
        m = f.Marker(1, "missed")
        pins = (f.event_pin(self.scope, a), f.event_pin(self.scope, m))
        with self.assertRaises(d.Hold):
            self.evaluate([a, replace(m, kind="derived")], 1, pins)
        for events, as_of in (([m, a], 1), ([a, a], 0), ([a, m], 0)):
            with self.subTest(events=events, as_of=as_of), self.assertRaises(d.Hold):
                self.evaluate(events, as_of)

    def test_attempt_during_pause_and_invalid_control_hold(self):
        a = self.baseline()
        w = self.window(2)
        for events in ([a, f.Marker(1, "pause"), w],
                       [f.Marker(0, "resume")],
                       [f.Marker(0, "pause"), f.Marker(1, "pause")]):
            with self.subTest(events=events), self.assertRaises(d.Hold):
                self.evaluate(events, 2)

    def test_envelope_and_numeric_types_hold(self):
        for events, pins, as_of in (([], (), 0), ((), [], 0), ((), (), True),
                                    ((), (), -1), ((f.Marker(True, "pause"),), ("0"*64,), 1),
                                    ((f.Marker(1, "unrecognized"),), ("0"*64,), 1),
                                    (tuple(f.Marker(i, "derived") for i in range(49)), ("0"*64,)*49, 50)):
            with self.subTest(events=events, as_of=as_of), self.assertRaises(d.Hold):
                f.evaluate(self.scope, events, pins, as_of)

    def test_exact_pins_required_and_duplicate_run_after_changed_tick_holds(self):
        a = self.baseline()
        with self.assertRaises(d.Hold):
            self.evaluate([a], 0, ())
        with self.assertRaises(d.Hold):
            self.evaluate([a, replace(a, tick=1)], 1)

    def test_registration_scope_only_uses_registration_cursor(self):
        self.scope = scope(mode="registration")
        with tempfile.TemporaryDirectory() as t:
            self.db = d.create(Path(t), self.scope)
            a = self.baseline()
            out = self.evaluate([a], 1)
            self.assertEqual((out.registration_cursor, out.modification_cursor), (5, None))
            self.assertEqual(out.status, "RECENT_SCOPE_ONLY")

    def test_projection_scope_stream_and_as_of_are_separate(self):
        a = self.baseline()
        first = self.evaluate([a], 0)
        later = self.evaluate([a], 2)
        other = self.evaluate([], 2, s=scope("synthetic-water"))
        self.assertEqual(first.scope_sha256, d.sha(d.raw(self.scope)))
        self.assertEqual(first.stream_sha256, later.stream_sha256)
        self.assertEqual((first.as_of_tick, later.as_of_tick), (0, 2))
        self.assertNotEqual(first.scope_sha256, other.scope_sha256)

    def test_projection_is_read_only_without_socket_or_sqlite_access(self):
        a = self.baseline()
        w = self.window(1)
        before = d.check(self.db)
        events = (a, w)
        pins = tuple(f.event_pin(self.scope, e) for e in events)
        with patch("socket.socket", side_effect=AssertionError("network")), \
                patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
                patch("sqlite3.connect", side_effect=AssertionError("database")), \
                patch("subprocess.Popen", side_effect=AssertionError("subprocess")):
            out = self.evaluate(events, 1, pins)
        self.assertEqual(d.check(self.db), before)
        self.assertEqual(out.observed_cases, 2)

    def test_rehashed_page_substitution_does_not_admit(self):
        a = self.baseline()
        page = d.parse(a.pages[0])
        page["rows"][0]["value"] = "synthetic-other"
        with self.assertRaises(d.Hold):
            self.evaluate([replace(a, pages=(d.raw(page),))], 0)

    def test_explicit_zero_baseline_not_missing(self):
        a = self.attempt(0, "baseline", 0, 5, [[]])
        out = self.evaluate([a], 0)
        self.assertEqual(out.status, "RECENT_SCOPE_ONLY")
        self.assertEqual((out.observed_cases, out.candidate_count, out.revision), (0, 0, 1))
