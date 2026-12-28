"""D2.2f.1: independent enumerated scope and map-binding fixtures."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import diary_freshness_rehearsal as f
from scripts import diary_incremental_cursor_rehearsal as d
from scripts import diary_multiscope_freshness_rehearsal as m


def scope(county="synthetic-north", query="synthetic-nature", mode="modified"):
    return {"source": d.DIARY, "county": county, "query": query, "mode": mode,
            "contract": "synthetic-v1"}


N = scope()
V = scope("synthetic-west")
W = scope(query="synthetic-water")
R = scope(mode="registration")
A = {"case": "synthetic-ca", "version": 1, "registration": 1,
     "modified": 1, "value": "synthetic-a"}
B = {"case": "synthetic-cb", "version": 1, "registration": 5,
     "modified": 5, "value": "synthetic-b"}


class MultiScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dbs = {}

    def attempt(self, s, tick, kind="baseline", low=0, high=5, rows=(A,), missing=False):
        key = m.scope_pin(s)
        if key not in self.dbs:
            directory = Path(self.tmp.name) / key
            directory.mkdir()
            self.dbs[key] = d.create(directory, s)
        db = self.dbs[key]
        state, old = d.check(db)
        n = state["seq"] + 1
        plan = d.raw({"scope": s, "run": f"synthetic-r{n}", "observed": f.timestamp(tick),
                      "seq": state["seq"], "revision": state["revision"], "kind": kind,
                      "clock": "synthetic-integer-tick-v1", "lower": low, "upper": high,
                      "snapshot": f"synthetic-s{n}", "slots": [[d.sha(d.raw(r)) for r in rows]]})
        pin = d.sha(plan)
        pages = () if missing else (d.raw({"plan": pin, "snapshot": f"synthetic-s{n}",
                                           "index": 1, "ok": True, "terminal": True,
                                           "rows": list(rows)}),)
        _, receipt = d.append(db, plan, pin, pages, expected_prefix=old)
        self.assertEqual(d.check(db)[1], old + (receipt,))
        return f.Attempt(tick, plan, pin, pages, receipt)

    def inputs(self, pairs):
        """Independent ordered roster and manifest, null stream is unavailable."""
        ordered = sorted(pairs, key=lambda x: m.scope_pin(x[0]))
        roster = d.raw({"schema": "synthetic-roster-v1", "scopes": [s for s, _ in ordered]})
        rp = d.sha(roster)
        streams, entries = [], []
        for s, events in ordered:
            key = m.scope_pin(s)
            pins = None if events is None else [f.event_pin(s, e) for e in events]
            entries.append({"scope": key, "pins": pins})
            if events is not None:
                streams.append(m.Stream(key, tuple(events)))
        evidence = d.raw({"schema": "synthetic-evidence-v1", "roster": rp, "streams": entries})
        return roster, rp, evidence, d.sha(evidence), tuple(streams)

    def packet(self, args, pairs, built, geo_tick, include=None):
        """Create fixture lineage at build time, before later observations."""
        geo = d.raw({"schema": "synthetic-geography-v1", "source": "synthetic-geography",
                     "observed_tick": geo_tick, "payload_sha256": "a" * 64})
        gp = d.sha(geo)
        bindings = []
        for s, events in sorted(pairs, key=lambda x: m.scope_pin(x[0])):
            if events is None or (include is not None and m.scope_pin(s) not in include):
                continue
            prefix = tuple(e for e in events if e.tick <= built)
            p = f.evaluate(s, prefix, tuple(f.event_pin(s, e) for e in prefix), built)
            bindings.append(m.binding(m.scope_pin(s), p))
        raw = d.raw({"schema": "synthetic-map-v1", "roster": args[1], "built_tick": built,
                     "geography": gp, "bindings": bindings})
        return m.MapPacket(raw, d.sha(raw), geo, gp)

    def result(self, args, now, packet=None):
        out = m.evaluate(*args, now, packet)
        self.assertFalse(out.acquisition_allowed)
        self.assertFalse(out.notification_allowed)
        self.assertFalse(out.deletion_allowed)
        self.assertFalse(out.customer_release_allowed)
        return out

    def by_scope(self, out, s):
        return next(x for x in out.scopes if x.scope_sha256 == m.scope_pin(s))

    def test_counties_do_not_borrow_freshness(self):
        n = self.attempt(N, 0)
        v = self.attempt(V, 4)
        args = self.inputs([(N, (n,)), (V, (v,))])
        out = self.result(args, 4)
        self.assertEqual((out.coverage, out.recent_count, out.planned_count), ("MIXED_COVERAGE", 1, 2))
        self.assertEqual(self.by_scope(out, N).status, "STALE")
        self.assertEqual(self.by_scope(out, V).status, m.RECENT)
        self.assertEqual(self.by_scope(out, N).projection.last_complete_receipt, n.receipt_pin)
        self.assertEqual(self.by_scope(out, V).projection.last_complete_receipt, v.receipt_pin)

    def test_same_county_different_queries_and_modes_are_distinct(self):
        n = self.attempt(N, 0)
        w = self.attempt(W, 3)
        r = self.attempt(R, 3)
        out = self.result(self.inputs([(N, (n,)), (W, (w,)), (R, (r,))]), 3)
        self.assertEqual((out.planned_count, out.recent_count), (3, 2))
        self.assertEqual(self.by_scope(out, N).status, "STALE")
        self.assertEqual(self.by_scope(out, R).projection.registration_cursor, 5)
        self.assertIsNone(self.by_scope(out, R).projection.modification_cursor)
        self.assertEqual(len({s.scope_sha256 for s in out.scopes}), 3)

    def test_missing_empty_zero_are_three_different_states(self):
        z = self.attempt(N, 0, rows=())
        out = self.result(self.inputs([(N, (z,)), (V, None), (W, ())]), 0)
        self.assertEqual((out.recent_count, out.missing_count), (1, 1))
        self.assertEqual(self.by_scope(out, N).projection.observed_cases, 0)
        self.assertEqual(self.by_scope(out, N).status, m.RECENT)
        self.assertEqual(self.by_scope(out, V).status, "MISSING_SCOPE")
        self.assertIsNone(self.by_scope(out, V).projection)
        self.assertEqual(self.by_scope(out, W).status, "NO_BASELINE")

    def test_missing_manifest_entry_and_stream_omission_hold(self):
        n = self.attempt(N, 0)
        a = self.inputs([(N, (n,)), (V, None)])
        doc = d.parse(a[2])
        doc["streams"].pop()
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result((a[0], a[1], raw, d.sha(raw), a[4]), 0)
        with self.assertRaises(d.Hold):
            self.result((*a[:4], ()), 0)

    def test_duplicate_roster_and_wrong_order_hold(self):
        a = self.inputs([(N, ()), (V, ())])
        doc = d.parse(a[0])
        doc["scopes"].reverse()
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result((raw, d.sha(raw), *a[2:]), 0)
        dup = self.inputs([(N, ()), (N, ())])
        with self.assertRaises(d.Hold):
            self.result(dup, 0)
        with self.assertRaises(d.Hold):
            self.result((*a[:4], tuple(reversed(a[4]))), 0)

    def test_roster_and_evidence_independent_pin_checks(self):
        a = self.inputs([(N, ()), (V, None)])
        doc = d.parse(a[2])
        doc["roster"] = "0" * 64
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result((a[0], a[1], raw, d.sha(raw), a[4]), 0)
        with self.assertRaises(d.Hold):
            self.result((a[0], "0" * 64, *a[2:]), 0)
        with self.assertRaises(d.Hold):
            self.result((*a[:3], "0" * 64, a[4]), 0)

    def test_rehashed_manifest_cannot_transplant_source_events(self):
        n = self.attempt(N, 0)
        a = self.inputs([(N, (n,)), (V, ())])
        swapped = self.inputs([(N, ()), (V, (n,))])
        with self.assertRaises(d.Hold):
            self.result(swapped, 0)
        self.assertEqual(self.result(a, 0).recent_count, 1)

    def test_aggregate_event_bound(self):
        events = tuple(f.Marker(i, "derived") for i in range(33))
        a = self.inputs([(N, events), (V, events), (W, events)])
        with self.assertRaises(d.Hold):
            self.result(a, 33)

    def test_complete_scope_map_lineage_still_no_release(self):
        n, v = self.attempt(N, 1), self.attempt(V, 1)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        p = self.packet(a, pairs, 2, 1)
        out = self.result(a, 2, p)
        self.assertEqual(out.coverage, "ALL_PLANNED_RECENT_ONLY")
        self.assertEqual(out.derived_map.status, "SYNTHETIC_BOUND_ONLY")
        self.assertEqual((out.derived_map.declared_bindings, out.derived_map.verified_bindings), (2, 2))
        self.assertEqual(out.derived_map.geography_age_ticks, 1)

    def test_fresh_map_and_geography_cannot_refresh_stale_county(self):
        n, v = self.attempt(N, 0), self.attempt(V, 4)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        out = self.result(a, 4, self.packet(a, pairs, 4, 4))
        self.assertEqual(out.derived_map.status, "QUARANTINE")
        self.assertIn("DIARY_NOT_RECENT_AT_BUILD", out.derived_map.reasons)
        self.assertIn("DIARY_NOT_RECENT_NOW", out.derived_map.reasons)
        self.assertEqual(self.by_scope(out, N).projection.last_complete_tick, 0)

    def test_geography_old_independent_of_recent_diary(self):
        n = self.attempt(N, 4)
        pairs = [(N, (n,))]
        a = self.inputs(pairs)
        out = self.result(a, 4, self.packet(a, pairs, 4, 0))
        self.assertEqual(out.coverage, "ALL_PLANNED_RECENT_ONLY")
        self.assertIn("GEOGRAPHY_OLD_AT_BUILD", out.derived_map.reasons)
        self.assertIn("GEOGRAPHY_OLD_NOW", out.derived_map.reasons)

    def test_partial_map_roster_is_quarantined_even_if_all_recent(self):
        n, v = self.attempt(N, 1), self.attempt(V, 1)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        out = self.result(a, 2, self.packet(a, pairs, 2, 2, {m.scope_pin(N)}))
        self.assertEqual(out.coverage, "ALL_PLANNED_RECENT_ONLY")
        self.assertEqual(out.derived_map.reasons, ("PARTIAL_MAP_ROSTER",))

    def test_historical_map_binding_unavailable_not_verified(self):
        n, v = self.attempt(N, 1), self.attempt(V, 1)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        packet = self.packet(a, pairs, 2, 2)
        missing = self.inputs([(N, (n,)), (V, None)])
        out = self.result(missing, 2, packet)
        self.assertEqual(out.derived_map.status, "QUARANTINE")
        self.assertEqual(out.derived_map.verified_bindings, 1)
        self.assertIn("SOURCE_STREAM_UNAVAILABLE", out.derived_map.reasons)

    def test_later_source_window_invalidates_old_map_including_zero(self):
        n = self.attempt(N, 0)
        old = [(N, (n,))]
        a = self.inputs(old)
        packet = self.packet(a, old, 0, 0)
        w = self.attempt(N, 1, "window", 3, 8, rows=())
        out = self.result(self.inputs([(N, (n, w))]), 1, packet)
        self.assertEqual(out.coverage, "ALL_PLANNED_RECENT_ONLY")
        self.assertEqual(out.derived_map.reasons, ("DIARY_SNAPSHOT_CHANGED",))
        self.assertEqual(self.by_scope(out, N).projection.observed_cases, 1)

    def test_later_derived_marker_does_not_change_bound_diary_snapshot(self):
        n = self.attempt(N, 0)
        old = [(N, (n,))]
        a = self.inputs(old)
        packet = self.packet(a, old, 0, 0)
        out = self.result(self.inputs([(N, (n, f.Marker(1, "derived")))]), 1, packet)
        self.assertEqual(out.derived_map.status, "SYNTHETIC_BOUND_ONLY")
        self.assertEqual(self.by_scope(out, N).projection.last_complete_tick, 0)

    def test_later_pause_and_missing_page_quarantine_existing_map(self):
        n, v = self.attempt(N, 0), self.attempt(V, 0)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        packet = self.packet(a, pairs, 0, 0)
        failed = self.attempt(V, 1, "window", 3, 8, rows=(B,), missing=True)
        out = self.result(self.inputs([(N, (n, f.Marker(1, "pause"))), (V, (v, failed))]),
                          1, packet)
        self.assertEqual(self.by_scope(out, N).status, "PAUSED")
        self.assertEqual(self.by_scope(out, V).status, "INCOMPLETE")
        self.assertIn("DIARY_NOT_RECENT_NOW", out.derived_map.reasons)

    def test_rehashed_map_binding_scope_swap_and_future_time_hold(self):
        n, v = self.attempt(N, 0), self.attempt(V, 0)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        p = self.packet(a, pairs, 0, 0)
        doc = d.parse(p.raw)
        doc["bindings"][0]["stream"], doc["bindings"][1]["stream"] = (
            doc["bindings"][1]["stream"], doc["bindings"][0]["stream"])
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result(a, 0, replace(p, raw=raw, pin=d.sha(raw)))
        future = self.packet(a, pairs, 1, 0)
        with self.assertRaises(d.Hold):
            self.result(a, 0, future)

    def test_geography_pin_and_scope_roster_binding_hold(self):
        n = self.attempt(N, 0)
        a = self.inputs([(N, (n,))])
        p = self.packet(a, [(N, (n,))], 0, 0)
        with self.assertRaises(d.Hold):
            self.result(a, 0, replace(p, geography_pin="0" * 64))
        other = self.inputs([(N, (n,)), (V, None)])
        with self.assertRaises(d.Hold):
            self.result(other, 0, p)

    def test_projection_guard_and_no_global_age_or_case_total(self):
        n, v = self.attempt(N, 0), self.attempt(V, 0)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        packet = self.packet(a, pairs, 0, 0)
        with patch("socket.socket", side_effect=AssertionError("network")), \
                patch("sqlite3.connect", side_effect=AssertionError("database")), \
                patch("subprocess.Popen", side_effect=AssertionError("subprocess")):
            out = self.result(a, 1, packet)
        self.assertFalse(hasattr(out, "age_ticks"))
        self.assertFalse(hasattr(out, "observed_cases"))
        self.assertEqual([x.projection.observed_cases for x in out.scopes], [1, 1])

    def test_all_unavailable_is_not_zero_or_global_freshness(self):
        out = self.result(self.inputs([(N, None), (V, None)]), 5)
        self.assertEqual((out.coverage, out.recent_count, out.missing_count),
                         ("NO_RECENT_SCOPE", 0, 2))
        self.assertEqual(out.derived_map.status, "NOT_PROVIDED")
        self.assertTrue(all(x.projection is None for x in out.scopes))

    def test_map_ages_after_build_without_new_receipts(self):
        n = self.attempt(N, 0)
        pairs = [(N, (n,))]
        a = self.inputs(pairs)
        p = self.packet(a, pairs, 0, 0)
        out = self.result(a, 4, p)
        self.assertEqual(out.derived_map.reasons, ("DIARY_NOT_RECENT_NOW", "GEOGRAPHY_OLD_NOW"))
        self.assertEqual(out.coverage, "NO_RECENT_SCOPE")

    def test_duplicate_and_rehashed_observation_tick_hold(self):
        n, v = self.attempt(N, 0), self.attempt(V, 0)
        pairs = [(N, (n,)), (V, (v,))]
        a = self.inputs(pairs)
        p = self.packet(a, pairs, 1, 0)
        doc = d.parse(p.raw)
        doc["bindings"][1] = doc["bindings"][0]
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result(a, 1, replace(p, raw=raw, pin=d.sha(raw)))
        doc = d.parse(p.raw)
        doc["bindings"][0]["observed_tick"] = 1
        raw = d.raw(doc)
        with self.assertRaises(d.Hold):
            self.result(a, 1, replace(p, raw=raw, pin=d.sha(raw)))
