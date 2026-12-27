"""D2.2b independent enumerated synthetic history and disposable process tests."""
from contextlib import closing
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

from scripts import diary_incremental_cursor_rehearsal as d


def scope(mode="modified", query="synthetic-nature"):
    return {"source": "synthetic-diary-search", "county": "synthetic-county",
            "query": query, "mode": mode, "contract": "synthetic-v1"}


# Explicit independent history. A2 is an older registration's new version.
# C2 and F1 arrive after the initial snapshot, with backdated modification ticks.
# The oracle lists source availability and expected windows explicitly, rather
# than using the adapter's filter/order/reducer to generate expected outcomes.
def row(case, version, registration, modified, value):
    return {"case": "synthetic-c" + case, "version": version,
            "registration": registration, "modified": modified, "value": "synthetic-" + value}


A1 = row("a", 1, 1, 1, "aone")
B1 = row("b", 1, 2, 3, "bone")
C1 = row("c", 1, 1, 4, "cone")
A2 = row("a", 2, 1, 5, "atwo")
D1 = row("d", 1, 5, 5, "done")
C2 = row("c", 2, 1, 2, "ctwo")
F1 = row("f", 1, 0, 1, "fone")
BASE = [A1, B1, C1]
DELTA = [B1, C1, A2, D1]  # 2 overlap duplicates; t=5 tied across cases
FULL = [A1, F1, C2, B1, C1, A2, D1]
ALL_VERSIONS = {"synthetic-ca-v1", "synthetic-cb-v1", "synthetic-cc-v1",
                "synthetic-ca-v2", "synthetic-cd-v1", "synthetic-cc-v2", "synthetic-cf-v1"}
EXPECTED_LATEST = {"synthetic-ca": A2, "synthetic-cb": B1, "synthetic-cc": C2,
                   "synthetic-cd": D1, "synthetic-cf": F1}


def bundle(run, seq, revision, kind, low, high, slots, s=None, clock="synthetic-integer-tick-v1"):
    """Test-side precommitted fixture manifest: explicit expected rows per page."""
    p = {"scope": s or scope(), "run": f"synthetic-r{run}",
         "observed": f"2026-01-{run:02d}T00:00:00Z", "seq": seq, "revision": revision,
         "kind": kind, "clock": clock, "lower": low, "upper": high,
         "snapshot": f"synthetic-s{run}",
         "slots": [[d.sha(d.raw(r)) for r in page] for page in slots]}
    plan_raw = d.raw(p)
    pin = d.sha(plan_raw)
    pages = tuple(d.raw({"plan": pin, "snapshot": p["snapshot"], "index": i,
                         "ok": True, "terminal": i == len(slots), "rows": rows})
                  for i, rows in enumerate(slots, 1))
    return plan_raw, pin, pages


def mutate_page(args, index, **changes):
    p, pin, pages = args
    items = list(pages)
    obj = json.loads(items[index])
    obj.update(changes)
    items[index] = d.raw(obj)
    return p, pin, tuple(items)


def exit_worker(path, args, phase):
    def hook(point):
        if point == phase:
            os._exit(73)
    d.append(path, *args, hook=hook)
    os._exit(74)


def competing_worker(path, args, start, output):
    start.wait(8)
    try:
        output.put(d.append(path, *args)[0])
    except d.Hold:
        output.put("HOLD")


class CursorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = d.create(Path(self.tmp.name), scope())
        self.base = bundle(1, 0, 0, "baseline", 0, 5, [BASE[:2], BASE[2:]])
        self.delta = bundle(2, 1, 1, "window", 3, 8, [DELTA[:2], DELTA[2:]])
        self.full = bundle(3, 2, 2, "reconcile", 0, 8, [FULL[:3], FULL[3:]])
        self.zero = bundle(4, 3, 3, "window", 6, 10, [[]])

    def run_base(self):
        self.assertEqual(d.append(self.path, *self.base)[0], "BASELINE")
        state, pins = d.check(self.path)
        self.assertEqual(state["candidates"], [])
        self.assertEqual(state["modification_cursor"], 5)
        self.assertIsNone(state["registration_cursor"])
        self.assertEqual(len(state["versions"]), 3)
        return state, pins

    def assert_hold(self, args):
        before = d.check(self.path)
        with self.assertRaises(d.Hold):
            d.append(self.path, *args)
        self.assertEqual(d.check(self.path), before)

    def test_exact_oracle_late_backdated_and_overlap(self):
        self.run_base()
        self.assertEqual(d.append(self.path, *self.delta)[0], "WINDOW")
        s, _ = d.check(self.path)
        self.assertEqual(set(s["versions"]), ALL_VERSIONS - {"synthetic-cc-v2", "synthetic-cf-v1"})
        self.assertEqual(len(s["versions"]), 5)  # 5 of 7 truth versions; 2 missed
        self.assertEqual(s["latest"]["synthetic-ca"], A2)
        self.assertEqual(s["latest"]["synthetic-cc"], C1)  # unseen update, NOT known-current truth
        self.assertNotIn("synthetic-cf", s["latest"])
        self.assertEqual(len(s["candidates"]), 2)
        self.assertEqual(s["coverage_claim"], "synthetic_window_only")
        self.assertIsNone(s["reconciled_fence"])
        self.assertEqual(d.append(self.path, *self.full)[0], "RECONCILE")
        s, _ = d.check(self.path)
        self.assertEqual(set(s["versions"]), ALL_VERSIONS)
        self.assertEqual(s["latest"], EXPECTED_LATEST)
        self.assertEqual(s["modification_cursor"], 8)  # reconcile doesn't move cursor
        self.assertEqual(s["reconciled_fence"], 8)
        self.assertEqual([(x["case"], x["before"], x["after"]) for x in s["candidates"]],
                         [("synthetic-ca", 1, 2), ("synthetic-cd", None, 1),
                          ("synthetic-cc", 1, 2), ("synthetic-cf", None, 1)])
        self.assertTrue(all(not x["notification"] for x in s["candidates"]))
        self.assertFalse(s["release"])

    def test_scoped_zero_no_deletion(self):
        self.run_base()
        d.append(self.path, *self.delta)
        d.append(self.path, *self.full)
        prev, _ = d.check(self.path)
        self.assertEqual(d.append(self.path, *self.zero)[0], "WINDOW")
        post, _ = d.check(self.path)
        self.assertEqual(post["latest"], prev["latest"])
        self.assertEqual(post["versions"], prev["versions"])
        self.assertEqual(post["candidates"], prev["candidates"])
        self.assertEqual(post["modification_cursor"], 10)
        self.assertEqual(post["reconciled_fence"], 8)  # not silently expanded

    def test_registration_not_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = scope("registration")
            path = d.create(Path(tmp), s)
            args = bundle(1, 0, 0, "baseline", 0, 5, [[A1, C1, B1]], s)
            d.append(path, *args)
            # Old registrations A2 and C2 are out of this window.
            args = bundle(2, 1, 1, "window", 3, 8, [[D1]], s)
            d.append(path, *args)
            result, _ = d.check(path)
            self.assertEqual(result["registration_cursor"], 8)
            self.assertIsNone(result["modification_cursor"])
            self.assertEqual(result["latest"]["synthetic-ca"], A1)
            self.assertEqual(result["latest"]["synthetic-cc"], C1)
            self.assertEqual(len(result["versions"]), 4)
            self.assertFalse(result["release"])

    def test_unknown_clock_scope_drift_gap_and_first_window(self):
        self.assert_hold(bundle(1, 0, 0, "baseline", 0, 5, [BASE], clock="unknown"))
        self.assert_hold(bundle(1, 0, 0, "window", 0, 5, [BASE]))
        self.run_base()
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [DELTA], scope(query="synthetic-other")))
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [DELTA], scope("registration")))
        self.assert_hold(bundle(2, 1, 1, "window", 6, 8, [[D1]]))
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [[A1]]))

    def test_same_count_replacement_and_snapshot_drift(self):
        self.run_base()
        self.assert_hold(mutate_page(self.delta, 1, rows=[A2, row("e", 1, 5, 5, "fake")]))
        self.assert_hold(mutate_page(self.delta, 1, snapshot="synthetic-other"))
        self.assert_hold(mutate_page(self.delta, 0, rows=[C1, B1]))
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [[C1, B1], [A2, D1]]))

    def test_plan_pin_and_duplicate_page_rejected(self):
        self.run_base()
        p, pin, pages = self.delta
        changed = json.loads(p)
        changed["upper"] = 9
        self.assert_hold((d.raw(changed), pin, pages))
        self.assert_hold((p, pin, (pages[0], pages[0])))
        self.assert_hold((p, "0"*64, pages))

    def test_explicit_zero_baseline_is_not_missing(self):
        arg = bundle(1, 0, 0, "baseline", 0, 5, [[]])
        self.assertEqual(d.append(self.path, *arg)[0], "BASELINE")
        s, _ = d.check(self.path)
        self.assertEqual(s["modification_cursor"], 5)
        self.assertEqual(s["versions"], {})
        self.assertEqual(s["candidates"], [])
        self.assertEqual(s["revision"], 1)

    def test_conflicting_version_with_recomputed_manifest(self):
        self.run_base()
        changed_b = row("b", 1, 2, 3, "altered")
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [[changed_b, C1, A2, D1]]))

    def test_immutable_version_tie_and_page_order(self):
        self.run_base()
        p, pin, pages = self.delta
        self.assertEqual(d.append(self.path, p, pin, tuple(reversed(pages)))[0], "WINDOW")
        before = d.check(self.path)
        self.assertEqual(d.append(self.path, *self.delta)[0], "REPLAY")
        self.assertEqual(d.check(self.path), before)
        self.assert_hold((p, pin, pages[:1]))

    def test_quarantine_then_fresh_revision_and_missing_zero(self):
        self.run_base()
        p, pin, pages = self.delta
        self.assertEqual(d.append(self.path, p, pin, pages[:1])[0], "QUARANTINE_COVERAGE")
        prev, _ = d.check(self.path)
        self.assertEqual((prev["seq"], prev["revision"], prev["modification_cursor"]), (2, 1, 5))
        self.assertEqual(prev["candidates"], [])
        self.assertEqual(d.append(self.path, p, pin, pages[:1])[0], "REPLAY")
        self.assert_hold(self.delta)  # cannot promote quarantined run
        self.assert_hold(bundle(3, 1, 1, "window", 3, 8, [DELTA]))  # stale seq
        new = bundle(3, 2, 1, "window", 3, 8, [DELTA])
        self.assertEqual(d.append(self.path, *new)[0], "WINDOW")
        zero = bundle(4, 3, 2, "window", 6, 10, [[]])
        self.assertEqual(d.append(self.path, zero[0], zero[1], ())[0], "QUARANTINE_COVERAGE")
        s, _ = d.check(self.path)
        self.assertEqual(s["modification_cursor"], 8)
        self.assertEqual(s["revision"], 2)
        good = bundle(5, 4, 2, "window", 6, 10, [[]])
        self.assertEqual(d.append(self.path, *good)[0], "WINDOW")
        self.assertEqual(d.check(self.path)[0]["modification_cursor"], 10)

    def test_failed_page_and_no_baseline(self):
        bad = mutate_page(self.base, 1, ok=False, terminal=False, rows=[])
        self.assertEqual(d.append(self.path, *bad)[0], "QUARANTINE_COVERAGE")
        s, _ = d.check(self.path)
        self.assertIsNone(s["modification_cursor"])
        self.assertEqual(s["revision"], 0)
        self.assertEqual(s["versions"], {})
        self.assertEqual(s["candidates"], [])
        self.assert_hold(self.base)

    def test_half_open_boundary(self):
        self.run_base()
        outside = row("e", 1, 8, 8, "eight")
        self.assert_hold(bundle(2, 1, 1, "window", 3, 8, [[outside]]))
        d.append(self.path, *self.delta)
        self.assertEqual(d.append(self.path, *bundle(3, 2, 2, "window", 6, 10, [[outside]]))[0],
                         "WINDOW")
        self.assertIn("synthetic-ce", d.check(self.path)[0]["latest"])

    def test_late_old_version_no_regression(self):
        self.run_base()
        d.append(self.path, *self.delta)
        # Reconciliation includes A1 again even after A2 observed.
        d.append(self.path, *self.full)
        self.assertEqual(d.check(self.path)[0]["latest"]["synthetic-ca"], A2)

    def test_tampered_projection_or_receipt(self):
        self.run_base()
        with closing(sqlite3.connect(self.path)) as db:
            projection = json.loads(db.execute("SELECT projection FROM meta").fetchone()[0])
            projection["modification_cursor"] = 99
            db.execute("UPDATE meta SET projection=?", (d.raw(projection),))
            db.commit()
        with self.assertRaises(d.Hold):
            d.check(self.path)

    def test_rehashed_receipt_divergence_and_prefix(self):
        self.run_base()
        _, pins = d.check(self.path)
        with self.assertRaises(d.Hold):
            d.check(self.path, (*pins, "0"*64))
        with closing(sqlite3.connect(self.path)) as db:
            obj = json.loads(db.execute("SELECT body FROM receipts").fetchone()[0])
            obj["b4"] = "00"
            body = d.raw(obj)
            db.execute("UPDATE receipts SET body=?,pin=?", (body, d.sha(body)))
            db.commit()
        with self.assertRaises(d.Hold):
            d.check(self.path)

    def test_create_only_and_distinct_format(self):
        with self.assertRaises(FileExistsError):
            d.create(Path(self.tmp.name), scope())
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("PRAGMA application_id=0")
        with self.assertRaises(d.Hold):
            d.check(self.path)

    def test_actual_process_exits_complete_and_quarantine(self):
        ctx = multiprocessing.get_context("spawn")
        for quarantine in (False, True):
            for phase in ("after_receipt", "before_commit", "after_commit"):
                with self.subTest(quarantine=quarantine, phase=phase), tempfile.TemporaryDirectory() as tmp:
                    path = d.create(Path(tmp), scope())
                    d.append(path, *self.base)
                    before, pins = d.check(path)
                    args = self.delta if not quarantine else (*self.delta[:2], self.delta[2][:1])
                    process = ctx.Process(target=exit_worker, args=(path, args, phase))
                    process.start()
                    process.join(12)
                    if process.is_alive():
                        process.terminate()
                        process.join(3)
                        self.fail("process timeout")
                    self.assertEqual(process.exitcode, 73)
                    if phase == "after_commit":
                        committed, after = d.check(path)
                        self.assertEqual(len(after), len(pins) + 1)
                        self.assertEqual(committed["modification_cursor"], 5 if quarantine else 8)
                        self.assertEqual(d.append(path, *args)[0], "REPLAY")
                        self.assertEqual(d.check(path), (committed, after))
                    else:
                        self.assertEqual(d.check(path, pins), (before, pins))
                        self.assertEqual(d.append(path, *args)[0],
                                         "QUARANTINE_COVERAGE" if quarantine else "WINDOW")

    def test_competing_writers_one_advance(self):
        self.run_base()
        ctx = multiprocessing.get_context("spawn")
        start = ctx.Event()
        output = ctx.Queue()
        alternate = bundle(3, 1, 1, "window", 3, 8, [DELTA])
        processes = [ctx.Process(target=competing_worker, args=(self.path, a, start, output))
                     for a in (self.delta, alternate)]
        for p in processes:
            p.start()
        start.set()
        try:
            for p in processes:
                p.join(12)
                self.assertEqual(p.exitcode, 0)
            self.assertEqual(sorted(output.get(timeout=3) for _ in processes), ["HOLD", "WINDOW"])
            result, pins = d.check(self.path)
            self.assertEqual((result["seq"], result["revision"], len(pins)), (2, 2, 2))
            self.assertEqual(result["modification_cursor"], 8)
        finally:
            for p in processes:
                if p.is_alive():
                    p.terminate()
                    p.join(3)
            output.close()
            output.join_thread()
