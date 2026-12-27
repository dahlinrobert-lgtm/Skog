import unittest
from dataclasses import replace
from scripts.diary_collection_budget_rehearsal import (
    Event, Coverage, evaluate, example_plan, CAPS, PER_ATTEMPT_RESERVE,
)


def trace():
    return tuple(i for s in example_plan() for i in (
        Event(s, "navigation", 200, 1000),
        Event(s, "postback", 200, 1000),
        Event(s, "search", 200, 2000),
        Event(s, "asset", 200, 500),
        Coverage(s, 1, 1, True, True, False),
    ))


class BudgetTests(unittest.TestCase):
    def assert_hold(self, stream, reason):
        r = evaluate(stream)
        self.assertEqual((r.outcome, r.reason), ("HOLD", reason))
        self.assertFalse(any((r.acquisition_allowed, r.cursor_advance_allowed,
                              r.notification_allowed, r.deletion_allowed)))
        return r

    def test_complete_both_partitions(self):
        r = evaluate(trace())
        self.assertEqual(r.outcome, "SYNTHETIC_COMPLETE")
        self.assertEqual((r.discovery_attempts, r.reconcile_attempts), (8, 8))
        self.assertEqual((r.discovery_bytes, r.reconcile_bytes), (9000, 9000))
        self.assertEqual(r.completed, example_plan())
        self.assertFalse(any((r.acquisition_allowed, r.cursor_advance_allowed,
                              r.notification_allowed, r.deletion_allowed)))

    def test_date_only_and_month_shapes(self):
        a,b,c,d = example_plan()
        self.assertEqual((a.start.day,b.start.day), (1,2))
        self.assertIsNone(a.phrase)
        self.assertEqual((c.start.day,c.end.day), (1,29))
        self.assertNotEqual(c.phrase,d.phrase)

    def test_attempt_cap_no_borrow(self):
        a = example_plan()[0]
        r = self.assert_hold((Event(a,"asset",200,1),)*13, "partition_budget")
        self.assertEqual((r.discovery_attempts,r.reconcile_attempts), (12,0))

    def test_exact_byte_reservation_then_stop(self):
        a = example_plan()[0]
        r = self.assert_hold((Event(a,"page",200,PER_ATTEMPT_RESERVE),)*7,
                             "partition_budget")
        self.assertEqual(r.discovery_bytes,CAPS["date_only"][1])
        self.assertEqual(r.discovery_attempts,6)

    def test_breach_charged_not_hidden(self):
        a = example_plan()[0]
        r = self.assert_hold((Event(a,"navigation",200,8001),),"wire_reservation_breach")
        self.assertEqual((r.discovery_attempts,r.discovery_bytes),(1,8001))

    def test_transport_stop_charged(self):
        a = example_plan()[0]
        for status in (403,429,500,502,503,504,301,0):
            with self.subTest(status=status):
                r = self.assert_hold((Event(a,"navigation",status,17),)+trace(),
                                     "transport_stop")
                self.assertEqual((r.discovery_attempts,r.discovery_bytes),(1,17))

    def test_retry_and_redirect_not_authorized(self):
        a = example_plan()[0]
        for kind in ("retry","redirect"):
            self.assert_hold((Event(a,kind,200,5),),"transport_stop")

    def test_missing_reconcile_not_complete(self):
        r = self.assert_hold(trace()[:10],"incomplete_plan")
        self.assertEqual(r.completed,example_plan()[:2])

    def test_mismatch_and_unstable_same_count(self):
        t = trace()
        for bad in (replace(t[4],unique_rows=0),replace(t[4],consistent=False),
                    replace(t[4],terminal=False),replace(t[4],declared_total=True)):
            self.assert_hold(t[:4]+(bad,)+t[5:],"coverage_unproven")

    def test_explicit_zero(self):
        t = trace()
        zero = replace(t[4],declared_total=0,unique_rows=0,explicit_zero=True)
        self.assertEqual(evaluate(t[:4]+(zero,)+t[5:]).outcome,"SYNTHETIC_COMPLETE")
        self.assert_hold(t[:4]+(replace(zero,explicit_zero=False),),"coverage_unproven")
        self.assert_hold((zero,),"coverage_unproven")

    def test_scope_and_order(self):
        t = trace()
        self.assert_hold(t[5:],"scope_or_order")
        self.assert_hold((replace(t[0],scope=replace(t[0].scope,county="OTHER")),),
                         "scope_or_order")
        self.assert_hold(t+(t[-1],),"scope_or_order")

    def test_invalid_envelope_and_attempt(self):
        self.assert_hold(trace()*2,"envelope")
        self.assert_hold(list(trace()),"envelope")
        self.assert_hold((replace(trace()[0],wire_bytes=-1),),"invalid_attempt")
