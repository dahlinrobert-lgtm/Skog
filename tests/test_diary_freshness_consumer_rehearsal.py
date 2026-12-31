"""D2.2f.2: consumer view fixtures with real disposable synthetic receipts."""
import unittest
from scripts import diary_freshness_consumer_rehearsal as c
from scripts import diary_freshness_rehearsal as f
from scripts import diary_incremental_cursor_rehearsal as d
from scripts import diary_multiscope_freshness_rehearsal as m
from tests import test_diary_multiscope_freshness_rehearsal as fixture

N, V, W, R = fixture.N, fixture.V, fixture.W, fixture.R


class ConsumerTests(unittest.TestCase):
    setUp = fixture.MultiScopeTests.setUp
    attempt = fixture.MultiScopeTests.attempt
    inputs = fixture.MultiScopeTests.inputs
    packet = fixture.MultiScopeTests.packet

    def read(self, pairs, now, packet=None):
        args = self.inputs(pairs)
        raw = c.build(*args, now, packet)
        self.assertEqual(c.accept(raw, d.sha(raw), *args, now, packet), raw)
        return d.parse(raw)

    def row(self, view, scope):
        return next(r for r in view["scopes"] if r["scope"] == m.scope_pin(scope))

    def test_scoped_age_not_global(self):
        out = self.read([(N, (self.attempt(N, 0),)), (V, (self.attempt(V, 4),))], 4)
        self.assertEqual(out["coverage"], {"status": "MIXED_COVERAGE", "label": "SOME_DECLARED_SCOPES_NOT_RECENT", "denominator": "DECLARED_SCOPES_ONLY", "planned": 2, "recent": 1, "unavailable": 0, "not_recent": 1})
        self.assertEqual((self.row(out, N)["status"], self.row(out, N)["age_ticks"]), ("STALE", 4))
        self.assertEqual((self.row(out, V)["status"], self.row(out, V)["age_ticks"]), (m.RECENT, 0))
        self.assertNotIn("age_ticks", out)

    def test_missing_empty_zero_are_not_conflated(self):
        out = self.read([(N, None), (V, ()), (W, (self.attempt(W, 0, rows=()),))], 0)
        missing, empty, zero = (self.row(out, s) for s in (N, V, W))
        self.assertEqual([x["status"] for x in (missing, empty, zero)], ["MISSING_SCOPE", "NO_BASELINE", m.RECENT])
        self.assertIsNone(missing["gap_unresolved"])
        self.assertFalse(empty["gap_unresolved"])
        self.assertIsNone(empty["last_complete_tick"])
        self.assertEqual(zero["last_complete_tick"], 0)
        self.assertNotIn("case_count", zero)
        self.assertNotIn("result_count", zero)

    def test_same_county_mode_and_query_have_separate_rows(self):
        out = self.read([(N, ()), (W, None), (R, (self.attempt(R, 2),))], 2)
        self.assertEqual(len({r["scope"] for r in out["scopes"]}), 3)
        self.assertEqual(self.row(out, R)["mode"], "registration")
        self.assertEqual(self.row(out, W)["query"], W["query"])

    def test_failed_attempt_does_not_replace_complete_tick(self):
        n = self.attempt(N, 0)
        bad = self.attempt(N, 1, "window", 3, 6, rows=(), missing=True)
        row = self.row(self.read([(N, (n, bad))], 1), N)
        self.assertEqual((row["status"], row["last_complete_tick"], row["last_attempt_tick"]), ("INCOMPLETE", 0, 1))
        self.assertEqual(row["last_complete_receipt"], n.receipt_pin)
        self.assertTrue(row["gap_unresolved"])

    def test_pause_resume_and_derived_do_not_hide_gap(self):
        n = self.attempt(N, 0)
        pairs = [(N, (n, f.Marker(1, "pause")))]; out = self.read(pairs, 1)
        self.assertEqual(self.row(out, N)["status"], "PAUSED")
        out = self.read([(N, (n, f.Marker(1, "pause"), f.Marker(2, "resume")))], 2)
        self.assertEqual(self.row(out, N)["status"], "RECOVERY_PENDING")
        out = self.read([(N, (n, f.Marker(1, "derived")))], 4)
        row = self.row(out, N)
        self.assertEqual((row["last_derived_tick"], row["last_complete_tick"], row["status"]), (1, 0, "STALE"))

    def test_all_recent_is_declared_only_and_no_map(self):
        out = self.read([(N, (self.attempt(N, 1),))], 1)
        self.assertEqual(out["coverage"]["label"], "ALL_DECLARED_SCOPES_RECENT_ONLY")
        self.assertEqual(out["map"]["status"], "NOT_PROVIDED")
        self.assertIsNone(out["map"]["verified_bindings"])
        self.assertFalse(out["map"]["render_allowed"])

    def test_bound_map_never_renderable(self):
        pairs = [(N, (self.attempt(N, 1),))]; args = self.inputs(pairs)
        out = self.read(pairs, 1, self.packet(args, pairs, 1, 1))
        self.assertEqual(out["map"]["status"], "SYNTHETIC_BOUND_ONLY")
        self.assertFalse(out["map"]["payload_verified"])
        self.assertFalse(out["map"]["render_allowed"])
        self.assertTrue(all(v is False for v in out["authority"].values()))

    def test_partial_map_is_quarantined(self):
        pairs = [(N, (self.attempt(N, 1),)), (V, (self.attempt(V, 1),))]
        args = self.inputs(pairs)
        out = self.read(pairs, 1, self.packet(args, pairs, 1, 1, {m.scope_pin(N)}))
        self.assertEqual(out["coverage"]["recent"], 2)
        self.assertIn("PARTIAL_MAP_ROSTER", out["map"]["reasons"])
        self.assertEqual(out["map"]["verified_bindings"], 1)
        self.assertFalse(out["map"]["render_allowed"])

    def test_old_map_cannot_restore_when_source_ages(self):
        pairs = [(N, (self.attempt(N, 1),))]; args = self.inputs(pairs)
        pkt = self.packet(args, pairs, 1, 1)
        previous = c.build(*args, 1, pkt)
        with self.assertRaises(d.Hold): c.accept(previous, d.sha(previous), *args, 4, pkt)
        out = self.read(pairs, 4, pkt)
        self.assertIn("DIARY_NOT_RECENT_NOW", out["map"]["reasons"])
        self.assertFalse(out["map"]["render_allowed"])

    def test_old_cache_rejected_even_with_same_status(self):
        args = self.inputs([(N, (self.attempt(N, 1),))])
        previous = c.build(*args, 1)
        with self.assertRaises(d.Hold): c.accept(previous, d.sha(previous), *args, 2)

    def test_rehashed_false_presentation_rejected(self):
        args = self.inputs([(N, None), (V, ())]); raw = c.build(*args, 2)
        edits = [lambda x: x["coverage"].update(recent=2),
                 lambda x: x["scopes"][0].update(age_ticks=0),
                 lambda x: x["scopes"].pop(),
                 lambda x: x["map"].update(render_allowed=True),
                 lambda x: x["authority"].update(customer_release=True),
                 lambda x: x.update(global_age=0),
                 lambda x: x["scopes"].reverse(),
                 lambda x: x["map"].update(payload={"points": []})]
        labels = ("coverage", "age", "missing_scope", "map_authority",
                  "customer_release", "global_age", "scope_order", "map_payload")
        for label, edit in zip(labels, edits, strict=True):
            with self.subTest(case=label):
                forged = d.parse(raw); edit(forged); b = d.raw(forged)
                with self.assertRaises(d.Hold): c.accept(b, d.sha(b), *args, 2)

    def test_wrong_pin_noncanonical_and_oversized_rejected(self):
        args = self.inputs([(N, ())]); raw = c.build(*args, 2)
        for candidate, pin in [(raw, "a" * 64), (raw + b"\n", d.sha(raw + b"\n")), (b" " * (c.MAX_OUTPUT + 1), d.sha(b" " * (c.MAX_OUTPUT + 1)))]:
            with self.assertRaises(d.Hold): c.accept(candidate, pin, *args, 2)

    def test_old_view_rejected_after_new_complete_zero(self):
        n = self.attempt(N, 0); pairs = [(N, (n,))]; args = self.inputs(pairs)
        pkt = self.packet(args, pairs, 0, 0); raw = c.build(*args, 1, pkt)
        z = self.attempt(N, 1, "window", 3, 6, rows=()); new_pairs = [(N, (n, z))]
        new = self.inputs(new_pairs)
        with self.assertRaises(d.Hold): c.accept(raw, d.sha(raw), *new, 1, pkt)
        out = self.read(new_pairs, 1, pkt)
        self.assertIn("DIARY_SNAPSHOT_CHANGED", out["map"]["reasons"])
        self.assertEqual(self.row(out, N)["last_complete_receipt"], z.receipt_pin)

    def test_unavailable_stream_does_not_inherit_historical_view(self):
        n = self.attempt(N, 0); args = self.inputs([(N, (n,))]); raw = c.build(*args, 0)
        new = self.inputs([(N, None)])
        with self.assertRaises(d.Hold): c.accept(raw, d.sha(raw), *new, 0)
        self.assertIsNone(self.row(self.read([(N, None)], 0), N)["last_complete_receipt"])

    def test_invalid_source_replay_never_accepts_previous_valid_view(self):
        args = self.inputs([(N, ())]); raw = c.build(*args, 0)
        broken = (*args[:3], "f" * 64, args[4])
        with self.assertRaises(d.Hold): c.accept(raw, d.sha(raw), *broken, 0)

    def test_map_packet_change_invalidates_cached_view(self):
        pairs = [(N, (self.attempt(N, 1),))]; args = self.inputs(pairs)
        raw = c.build(*args, 1)
        pkt = self.packet(args, pairs, 1, 1)
        with self.assertRaises(d.Hold): c.accept(raw, d.sha(raw), *args, 1, pkt)
        new = c.build(*args, 1, pkt)
        with self.assertRaises(d.Hold): c.accept(new, d.sha(new), *args, 1)

    def test_fresh_diary_does_not_certify_old_geography(self):
        pairs = [(N, (self.attempt(N, 4),))]
        args = self.inputs(pairs)
        out = self.read(pairs, 4, self.packet(args, pairs, 4, 0))
        self.assertEqual(self.row(out, N)["status"], m.RECENT)
        self.assertEqual(out["map"]["status"], "QUARANTINE")
        self.assertIn("GEOGRAPHY_OLD_AT_BUILD", out["map"]["reasons"])

    def test_missing_map_lineage_is_not_verified(self):
        n = self.attempt(N, 1)
        pairs = [(N, (n,)), (V, (self.attempt(V, 1),))]
        args = self.inputs(pairs)
        pkt = self.packet(args, pairs, 1, 1)
        out = self.read([(N, None), pairs[1]], 1, pkt)
        self.assertEqual(out["map"]["declared_bindings"], 2)
        self.assertEqual(out["map"]["verified_bindings"], 1)
        self.assertIn("SOURCE_STREAM_UNAVAILABLE", out["map"]["reasons"])

    def test_maximum_roster_projection_is_bounded_and_deterministic(self):
        pairs = [(fixture.scope(county=f"synthetic-c{i}"), ()) for i in range(8)]
        args = self.inputs(pairs)
        raw = c.build(*args, 0)
        self.assertLessEqual(len(raw), c.MAX_OUTPUT)
        self.assertEqual(raw, c.build(*self.inputs(list(reversed(pairs))), 0))
        self.assertEqual(len(d.parse(raw)["scopes"]), 8)

    def test_all_missing_is_no_recent_not_empty_result(self):
        out = self.read([(N, None), (V, None)], 0)
        self.assertEqual(out["coverage"]["status"], "NO_RECENT_SCOPE")
        self.assertEqual(out["coverage"]["unavailable"], 2)
        self.assertTrue(all(r["age_ticks"] is None for r in out["scopes"]))


if __name__ == "__main__":
    unittest.main()
