import copy
import hashlib
import json
import unittest

from scripts import sgu_mineral_rights_synthetic_delta as d


def row(n=1, layer=d.LAYERS[0], **kw):
    return dict(layer=layer, synthetic_id=f"SYN-{n}", status="synthetic-pending",
                geometry_sha256="a"*64, application_date="2020-01-01",
                decision_date=None, valid_from=None, valid_until=None) | kw


def observation(day="2026-12-01", rows=(), **kw):
    rows = sorted(rows, key=lambda r: (r["layer"], r["synthetic_id"]))
    return d._raw(dict(schema=d.SCHEMA, scope=d.SCOPE, day=day, complete=True,
                       counts={l: sum(r["layer"] == l for r in rows) for l in d.LAYERS},
                       source_sha256="b"*64, rows=rows) | kw)


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


class DeltaTests(unittest.TestCase):
    def assert_hold(self, p, c, reason):
        result = d.compare(p, c)
        self.assertEqual(result, d._receipt("HOLD", reason))

    def test_initial_baseline_no_alarms(self):
        raw = observation(rows=[row()])
        result = d.compare(None, raw)
        self.assertEqual(result["result"], "BASELINE")
        self.assertIsNone(result["delta"])
        self.assertIsNone(result["manifest"]["previous_sha256"])
        self.assertEqual(result["manifest"]["current_sha256"], pin(raw))
        self.assertEqual(result["customer_events"], [])

    def test_unchanged_daily_observation(self):
        old = observation(rows=[row()])
        new = observation("2026-12-02", [row()])
        r = d.compare(old, new)
        self.assertEqual(r["result"], "DELTA")
        self.assertEqual(r["delta"], dict(added=[], updated=[], absent=[]))
        self.assertEqual(d.replay(old, r, pin(new)), new)

    def test_add_update_absent_and_exact_replay(self):
        old = observation(rows=[row(1), row(2)])
        new = observation("2026-12-02", [row(1, status="synthetic-active",
                         decision_date="2026-12-01", geometry_sha256="c"*64), row(3)])
        r = d.compare(old, new)
        self.assertEqual(r["delta"]["added"], [row(3)])
        self.assertEqual(r["delta"]["updated"][0]["fields"],
                         ["status", "geometry_sha256", "decision_date"])
        self.assertEqual(r["delta"]["absent"][0]["key"], [d.LAYERS[0], "SYN-2"])
        self.assertFalse(r["legal_removal_authorized"])
        self.assertFalse(r["publication_authorized"])
        self.assertEqual(r["customer_events"], [])
        self.assertEqual(d.replay(old, r, pin(new)), new)

    def test_date_only_change(self):
        p = observation(rows=[row()])
        c = observation("2026-12-02", [row(valid_until="2027-01-01")])
        r = d.compare(p, c)
        self.assertEqual(r["delta"]["updated"][0]["fields"], ["valid_until"])
        self.assertEqual(d.replay(p, r, pin(c)), c)

    def test_independent_namespaces_and_empty_complete(self):
        p = observation(rows=[row(), row(layer=d.LAYERS[1])])
        c = observation("2026-12-02", [])
        r = d.compare(p, c)
        self.assertEqual(len(r["delta"]["absent"]), 2)
        self.assertFalse(r["legal_removal_authorized"])
        self.assertEqual(d.replay(p, r, pin(c)), c)

    def test_incomplete_or_wrong_scope_never_removes(self):
        p = observation(rows=[row()])
        for label, kwargs, reason in (
            ("partial", {"complete": False}, "incomplete"),
            ("scope", {"scope": "other"}, "scope_schema"),
            ("schema", {"schema": "unknown"}, "scope_schema"),
            ("count", {"counts": {d.LAYERS[0]: 1, d.LAYERS[1]: 0}}, "count_mismatch"),
            ("missing_layer", {"counts": {d.LAYERS[0]: 0}}, "counts")):
            with self.subTest(case=label):
                self.assert_hold(p, observation("2026-12-02", [], **kwargs), reason)

    def test_duplicate_invalid_identity_and_dates(self):
        p = observation(rows=[row()])
        for label, rows, reason in (
            ("duplicate", [row(), row()], "duplicate_identity"),
            ("id", [row(synthetic_id="")], "identity"),
            ("date", [row(valid_until="2026-02-30")], "date"),
            ("geom", [row(geometry_sha256="invalid")], "material"),
            ("extra", [row(owner="not allowed")], "row_shape")):
            with self.subTest(case=label):
                self.assert_hold(p, observation("2026-12-02", rows), reason)

    def test_gap_and_failed_day_preserves_predecessor(self):
        p = observation(rows=[row()])
        self.assert_hold(p, observation("2026-12-02", complete=False), "incomplete")
        c = observation("2026-12-04", [row(2)])
        r = d.compare(p, c)
        self.assertEqual(r["manifest"]["gap_days"], 2)
        self.assertEqual(r["manifest"]["previous_sha256"], pin(p))
        self.assertEqual(d.replay(p, r, pin(c)), c)

    def test_replay_conflict_and_order(self):
        p = observation(rows=[row()])
        self.assertEqual(d.compare(p, p)["result"], "REPLAY")
        self.assert_hold(p, observation(rows=[row(2)]), "same_day_conflict")
        self.assert_hold(p, observation("2026-11-30"), "out_of_order")
        self.assert_hold(observation(complete=False), p, "previous_invalid")

    def test_strict_canonical_and_bounds(self):
        raw = observation(rows=[row()])
        self.assert_hold(None, raw+b" ", "noncanonical")
        self.assert_hold(None, raw[:-1]+b',"complete":true}', "noncanonical")
        self.assert_hold(None, b"x"*(d.MAX_BYTES+1), "input_bound")
        self.assert_hold(None, b"\xff", "encoding")
        self.assert_hold(None, observation(rows=[row(i) for i in range(d.MAX_ROWS+1)]), "counts")

    def test_tampered_receipt_and_wrong_parent_or_pin(self):
        p = observation(rows=[row(1), row(2)])
        c = observation("2026-12-02", [row(1, valid_until="2028-01-01"), row(3)])
        original = d.compare(p, c)
        for label, mutate in (
            ("field", lambda x: x["delta"]["updated"][0]["fields"].clear()),
            ("absent", lambda x: x["delta"]["absent"].clear()),
            ("add", lambda x: x["delta"]["added"].append(row(3))),
            ("old_hash", lambda x: x["delta"]["updated"][0].update(previous_row_sha256="0"*64)),
            ("gap", lambda x: x["manifest"].update(gap_days=99)),
            ("publish", lambda x: x.update(publication_authorized=True))):
            with self.subTest(case=label):
                changed = copy.deepcopy(original)
                mutate(changed)
                self.assertIsNone(d.replay(p, changed, pin(c)))
        self.assertIsNone(d.replay(p, original, "0"*64))
        self.assertIsNone(d.replay(observation(rows=[row(2)]), original, pin(c)))

    def test_multiday_chain_exact_reconstruction(self):
        base = observation(rows=[row()])
        day2 = observation("2026-12-02", [row(), row(2)])
        day3 = observation("2026-12-03", [row(2, status="synthetic-closed")])
        a = d.compare(base, day2)
        b = d.compare(day2, day3)
        intermediate = d.replay(base, a, pin(day2))
        self.assertEqual(intermediate, day2)
        self.assertEqual(d.replay(intermediate, b, pin(day3)), day3)
        self.assertIsNone(d.replay(base, b, pin(day3)))


if __name__ == "__main__":
    unittest.main()
