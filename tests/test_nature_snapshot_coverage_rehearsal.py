import hashlib
import json
import unittest
from dataclasses import replace

from scripts.nature_snapshot_continuity_rehearsal import Intent, new_ledger
from scripts.nature_snapshot_coverage_rehearsal import (
    PROJECT, DIARY, MAX_PAGES, Plan, Unit, Page, plan_bytes, assess,
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def rows(items):
    return [{"id": f"synthetic-{k}", "value": f"synthetic-{v}"} for k, v in items]


def project(revision=0, day=1, total=2, pages=2):
    return Plan(PROJECT, f"synthetic-run-{day}", f"2026-01-{day:02d}T12:00:00Z",
                revision, ("synthetic-project",), ("synthetic-layer",),
                (Unit("synthetic-project", "synthetic-layer", pages, total),), total)


def diary(revision=0, day=1, total=1):
    counties = ("synthetic-county-a", "synthetic-county-b")
    queries = ("synthetic-query-a", "synthetic-query-b")
    return Plan(DIARY, f"synthetic-run-{day}", f"2026-01-{day:02d}T12:00:00Z",
                revision, counties, queries,
                tuple(Unit(c, q, 1, total) for c in counties for q in queries), 2 * total)


def encode(body):
    return json.dumps(body, sort_keys=True).encode()


def build(plan, observation, page_rows, *, complete=True):
    pin = digest(plan_bytes(plan))
    raw = encode({
        "schema": 1, "source": plan.source, "run_id": plan.run_id,
        "observed_at": plan.observed_at, "complete": complete,
        "expected_count": plan.unique_count, "records": rows(observation),
    })
    intent = Intent(plan.source, plan.run_id, plan.observed_at, digest(raw), plan.expected_revision)
    receipts = []
    for (unit_index, page_index, values, ok) in page_rows:
        u = plan.units[unit_index]
        data = encode({
            "schema": 1, "source": plan.source, "run_id": plan.run_id,
            "observed_at": plan.observed_at, "plan_sha256": pin,
            "observation_sha256": intent.sha256, "county": u.county, "query": u.query,
            "page": page_index, "pages": u.pages, "total": u.total,
            "request_ok": ok, "terminal": ok and page_index == u.pages, "records": rows(values),
        })
        receipts.append(Page(digest(data), data))
    return intent, raw, plan, pin, tuple(receipts)


def project_fixture(plan=None):
    return build(plan or project(), [("a", "old"), ("b", "same")],
                 [(0, 1, [("a", "old")], True), (0, 2, [("b", "same")], True)])


def diary_fixture(plan=None):
    return build(plan or diary(), [("a", "old"), ("b", "same")],
                 [(0, 1, [("a", "old")], True), (1, 1, [("a", "old")], True),
                  (2, 1, [("b", "same")], True), (3, 1, [("b", "same")], True)])


def mutate_page(args, index, **changes):
    i, raw, plan, pin, receipts = args
    body = json.loads(receipts[index].raw)
    body.update(changes)
    new = encode(body)
    return i, raw, plan, pin, receipts[:index] + (Page(digest(new), new),) + receipts[index+1:]


class CoverageTests(unittest.TestCase):
    def held(self, ledger, args, expected="HOLD_EVIDENCE"):
        result = assess(ledger, *args)
        self.assertEqual(result.code, expected)
        self.assertIs(result.decision.ledger, ledger)
        self.assertEqual(result.decision.new_transitions, ())
        return result

    def test_project_complete_exact_union_baseline(self):
        l = new_ledger(PROJECT)
        result = assess(l, *project_fixture())
        self.assertEqual(result.code, "COMPLETE_SYNTHETIC")
        self.assertEqual(result.decision.code, "BASELINE")
        self.assertEqual(result.decision.new_transitions, ())

    def test_project_missing_final_page_no_false_removal(self):
        l = assess(new_ledger(PROJECT), *project_fixture()).decision.ledger
        args = build(project(1, 2), [("a", "old")], [(0, 1, [("a", "old")], True)])
        q = self.held(l, args, "QUARANTINE_COVERAGE")
        self.assertEqual(q.observation, args[1])
        self.assertEqual(q.pages, args[-1])

    def test_project_actual_complete_change_eligible_only_after_coverage(self):
        l = assess(new_ledger(PROJECT), *project_fixture()).decision.ledger
        args = build(project(1, 2, total=1, pages=1), [("a", "old")],
                     [(0, 1, [("a", "old")], True)])
        d = assess(l, *args)
        self.assertEqual(d.code, "COMPLETE_SYNTHETIC")
        self.assertEqual([x.kind for x in d.decision.new_transitions], ["removed_from_source"])

    def test_missing_and_failed_pages_quarantine_exact_evidence(self):
        l = new_ledger(PROJECT)
        args = build(project(), [("a", "old")],
                     [(0, 1, [("a", "old")], True), (0, 2, [], False)])
        q = self.held(l, args, "QUARANTINE_COVERAGE")
        self.assertEqual(q.pages, args[-1])
        empty = build(project(), [], [])
        self.held(l, empty, "QUARANTINE_COVERAGE")

    def test_deliberately_incomplete_body_never_promoted(self):
        args = build(project(), [("a", "old"), ("b", "same")],
                     [(0, 1, [("a", "old")], True), (0, 2, [("b", "same")], True)],
                     complete=False)
        self.held(new_ledger(PROJECT), args, "QUARANTINE_COVERAGE")

    def test_complete_page_inventory_with_wrong_counts_quarantines(self):
        args = build(project(total=3), [("a", "old"), ("b", "same")],
                     [(0, 1, [("a", "old")], True), (0, 2, [("b", "same")], True)])
        self.held(new_ledger(PROJECT), args, "QUARANTINE_COUNTS")

    def test_diary_matrix_overlapping_queries_same_county_deduplicated(self):
        d = assess(new_ledger(DIARY), *diary_fixture())
        self.assertEqual(d.code, "COMPLETE_SYNTHETIC")
        self.assertEqual(len(d.decision.ledger.state), 2)
        later = build(diary(1, 2, total=0), [], [(k, 1, [], True) for k in range(4)])
        r = assess(d.decision.ledger, *later)
        self.assertEqual(r.code, "COMPLETE_SYNTHETIC")
        self.assertEqual(r.decision.ledger.state, d.decision.ledger.state)
        self.assertFalse(r.decision.new_transitions)

    def test_diary_missing_county_query_unit_quarantines(self):
        args = diary_fixture()
        self.held(new_ledger(DIARY), (*args[:-1], args[-1][:-1]), "QUARANTINE_COVERAGE")

    def test_diary_missing_middle_page_even_with_terminal_page_quarantines(self):
        counties, queries = ("synthetic-county-a",), ("synthetic-query-a",)
        p = Plan(DIARY, "synthetic-run-1", "2026-01-01T12:00:00Z", 0,
                 counties, queries, (Unit(counties[0], queries[0], 3, 3),), 3)
        complete = build(p, [("a", "old"), ("b", "same"), ("c", "extra")],
                         [(0, 1, [("a", "old")], True), (0, 2, [("b", "same")], True),
                          (0, 3, [("c", "extra")], True)])
        self.assertEqual(assess(new_ledger(DIARY), *complete).code, "COMPLETE_SYNTHETIC")
        incomplete = build(p, [("a", "old"), ("c", "extra")],
                           [(0, 1, [("a", "old")], True), (0, 3, [("c", "extra")], True)])
        self.held(new_ledger(DIARY), incomplete, "QUARANTINE_COVERAGE")

    def test_diary_cross_county_identity_not_collapsed(self):
        args = diary_fixture()
        args = mutate_page(args, 2, records=rows([("a", "old")]))
        self.held(new_ledger(DIARY), args)

    def test_diary_conflicting_same_county_query_records_rejected(self):
        args = mutate_page(diary_fixture(), 1, records=rows([("a", "other")]))
        self.held(new_ledger(DIARY), args)

    def test_unreconciled_union_cannot_claim_complete(self):
        args = mutate_page(project_fixture(), 1, records=rows([("b", "other")]))
        self.held(new_ledger(PROJECT), args)

    def test_duplicate_page_even_exact_replay_rejected(self):
        args = project_fixture()
        self.held(new_ledger(PROJECT), (*args[:-1], args[-1] + (args[-1][0],)))

    def test_duplicate_stable_id_across_project_pages_rejected(self):
        args = mutate_page(project_fixture(), 1, records=rows([("a", "old")]))
        self.held(new_ledger(PROJECT), args)

    def test_wrong_terminal_page_count_total_and_failed_result_rejected(self):
        for change in ({"terminal": True}, {"pages": 3}, {"total": 3}, {"page": 0},
                       {"request_ok": False}, {"request_ok": 1}, {"schema": True}):
            with self.subTest(change=change):
                self.held(new_ledger(PROJECT), mutate_page(project_fixture(), 0, **change))

    def test_mixed_source_run_time_plan_observation_or_scope_rejected(self):
        for change in ({"source": DIARY}, {"run_id": "synthetic-wrong"},
                       {"observed_at": "2026-01-02T12:00:00Z"},
                       {"plan_sha256": "0"*64}, {"observation_sha256": "0"*64},
                       {"county": "synthetic-other"}, {"query": "synthetic-other"}):
            with self.subTest(change=change):
                self.held(new_ledger(PROJECT), mutate_page(project_fixture(), 0, **change))

    def test_exact_page_digest_and_observation_digest_required(self):
        i, raw, plan, pin, p = project_fixture()
        self.held(new_ledger(PROJECT), (i, raw, plan, pin, (replace(p[0], raw=p[0].raw+b" "), p[1])))
        self.held(new_ledger(PROJECT), (i, raw+b" ", plan, pin, p))

    def test_scope_pin_matrix_and_limits(self):
        i, raw, plan, pin, p = diary_fixture()
        self.held(new_ledger(DIARY), (i, raw, plan, "0"*64, p))
        invalid = replace(plan, units=plan.units[:-1])
        with self.assertRaises(ValueError):
            plan_bytes(invalid)
        with self.assertRaises(ValueError):
            plan_bytes(project(pages=MAX_PAGES+1))
        with self.assertRaises(ValueError):
            plan_bytes(replace(project(), observed_at="2026-02-30T12:00:00Z"))
        with self.assertRaises(ValueError):
            plan_bytes(replace(project(), expected_revision=True))

    def test_strict_json_duplicate_keys_and_bound(self):
        i, raw, plan, pin, p = project_fixture()
        for bad in (b'{"schema":1,"schema":1}', b'\xff', b' ' * 65537, b'[' * 5000):
            self.held(new_ledger(PROJECT), (i, raw, plan, pin, (Page(digest(bad), bad),)))

    def test_out_of_order_pages_have_same_receipt_result(self):
        args = project_fixture()
        normal = assess(new_ledger(PROJECT), *args)
        reverse = assess(new_ledger(PROJECT), *args[:-1], tuple(reversed(args[-1])))
        self.assertEqual(normal.decision, reverse.decision)

    def test_replay_and_stale_revision_still_guarded_by_B(self):
        args = project_fixture()
        l = assess(new_ledger(PROJECT), *args).decision.ledger
        self.assertEqual(assess(l, *args).decision.code, "REPLAY")
        next_args = project_fixture(project(revision=0, day=2))
        self.held(l, next_args, "HOLD_STALE_REVISION")


if __name__ == "__main__":
    unittest.main()
