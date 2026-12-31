from dataclasses import replace
import unittest
from unittest.mock import patch

import sks_daily_request_budget_f2 as b
from test_sks_daily_route_policy_f1 import CTX, ROUTES, GOOD
from sks_daily_route_policy_f1 import Observation

LIMITS = b.Limits(2, 4, 6, 4, 1000, 800)
NOW = 100000


def ticket(key="new", product="samrad", route="ZIP", at=NOW, size=100, timeout=5):
    return b.Request(key, product, route, at, size, timeout)


class Budget(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def check(self, journal=(), request=None, *, context=CTX, observations=(), limits=LIMITS,
              now=NOW, start=NOW-10, end=NOW+10, provider_hold=False, committed=False,
              expected="reserved"):
        request = request or ticket(at=now)
        r = b.reserve(context, ROUTES, observations, limits, journal, request, now=now,
                      window_start=start, window_end=end, provider_hold=provider_hold,
                      already_committed=committed)
        self.assertEqual(r.reason, expected)
        self.assertFalse(r.production_authorized)
        self.assertFalse(r.snapshot_written)
        self.assertEqual(r.journal, journal + (request,) if expected=="reserved" else journal)
        return r

    def test_reserve_and_replay(self):
        r = self.check()
        self.check(r.journal, expected="invalid_request")
        self.check(r.journal,ticket("second"))

    def test_provider_minute_shared_across_products_and_routes(self):
        j = (ticket("a","planned_harvest","FILE",NOW-10),ticket("b","completed_harvest","REST",NOW-1))
        self.check(j,expected="provider_minute")

    def test_minute_exact_boundary(self):
        j = (ticket("a",at=NOW-60),ticket("b",at=NOW-59))
        self.check(j)

    def test_provider_hour_shared(self):
        j=tuple(ticket(str(i),"planned_harvest",at=NOW-300+i*60) for i in range(4))
        self.check(j,expected="provider_hour")

    def test_provider_day_shared_across_calendar_midnight(self):
        j=tuple(ticket(str(i),"planned_harvest",at=NOW-30000+i*4000) for i in range(6))
        self.check(j,expected="provider_day")

    def test_product_day_not_reset_by_version_or_route(self):
        j=tuple(ticket(str(i),route="FILE" if i%2 else "ZIP",at=NOW-30000+i*4000) for i in range(4))
        self.check(j,context=replace(CTX,version="fixture-new"),expected="product_day")
        c=replace(CTX,product="planned_harvest",layers=("features",))
        self.check(j,ticket(product=c.product),context=c)

    def test_provider_and_product_bytes(self):
        self.check((ticket("a","planned_harvest",at=NOW-200,size=950),),expected="provider_bytes")
        self.check((ticket("a",at=NOW-200,size=750),),expected="product_bytes")
        self.check((ticket("a",at=NOW-200,size=700),))

    def test_failed_attempt_reservation_not_refunded_on_fallback(self):
        r=self.check()
        obs=(Observation("ZIP","RESOURCE_UNAVAILABLE"),)
        self.check(r.journal,ticket("fallback",route="FILE",size=701),
                   observations=obs,expected="product_bytes")
        self.check(r.journal,ticket("fallback",route="FILE"),observations=obs)

    def test_shared_domain_not_bypassed(self):
        self.check(request=ticket(route="REST"),observations=(Observation("ZIP","DOMAIN_UNAVAILABLE"),
                   Observation("FILE","RESOURCE_UNAVAILABLE")),expected="route_hold")

    def test_f1_stop_and_provider_hold_no_reservation(self):
        for status in ("DENIED","RATE_LIMIT","UNKNOWN","INVALID"):
            with self.subTest(status=status):
                self.check(observations=(Observation("ZIP",status),),expected="route_hold")
        self.check(provider_hold=True,expected="provider_hold")
        self.check(committed=True,expected="route_hold")
        self.check(observations=(Observation("ZIP","COMPLETE",GOOD),),expected="route_hold")

    def test_window_deadline_and_exact_boundary(self):
        self.check(request=ticket(timeout=11),expected="deadline")
        self.check(request=ticket(timeout=10))
        self.check(end=NOW,expected="invalid_window")
        self.check(start=NOW-86401,expected="invalid_window")

    def test_day_exact_boundary(self):
        self.check((ticket("old",at=NOW-86400,size=1000),))

    def test_invalid_journal(self):
        for j in ((ticket("dup",at=NOW-20),ticket("dup",at=NOW-10)),
                  (ticket("future",at=NOW+1),),
                  (ticket("a",at=NOW-3),ticket("b",at=NOW-4)),
                  (ticket("bool",size=True),)):
            with self.subTest(case=j[0].key):
                self.check(j,expected="invalid_journal")

    def test_invalid_request_limits_and_types(self):
        for req in (ticket(size=True),ticket(size=0),ticket(timeout=False),ticket(at=NOW-1),
                    ticket(product="planned_harvest"),ticket(route="REST")):
            with self.subTest(req=req):
                self.check(request=req,expected="invalid_request")
        self.check(limits=replace(LIMITS,minute=True),expected="invalid_limits")
        self.check(limits=replace(LIMITS,product_day=7),expected="invalid_limits")


if __name__ == "__main__":
    unittest.main()
