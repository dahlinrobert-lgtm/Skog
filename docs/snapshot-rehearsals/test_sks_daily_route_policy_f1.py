from dataclasses import replace
import unittest
from unittest.mock import patch

from sks_daily_route_policy_f1 import Context, Route, Receipt, Observation, evaluate

CTX = Context("samrad", "2026-12-31", "national", "fixture-v1", "fixture-profile",
              ("points", "lines", "areas"))
ROUTES = (Route("ZIP", "shared", True), Route("FILE", "independent", True),
          Route("REST", "shared", True))
GOOD = Receipt(CTX, (0, 10, 4), (0, 10, 4), True, True, True)


class Policy(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def check(self, observations=(), *, context=CTX, routes=ROUTES, committed=False,
              status="KEEP_LAST_GOOD", route=None, reason=None):
        d = evaluate(context, routes, observations, already_committed=committed)
        self.assertEqual((d.status, d.fixture_route), (status, route))
        if reason is not None:
            self.assertEqual(d.reason, reason)
        self.assertTrue(d.retain_previous)
        self.assertFalse(d.production_authorized)
        self.assertFalse(d.snapshot_written)
        return d

    def test_primary_first(self):
        self.check(status="NEXT_FIXTURE_ONLY", route="ZIP")

    def test_primary_complete_no_fallback(self):
        self.check((Observation("ZIP", "COMPLETE", GOOD),), status="CANDIDATE_ONLY", route="ZIP")

    def test_product_outage_file_then_rest(self):
        first = Observation("ZIP", "RESOURCE_UNAVAILABLE")
        second = Observation("FILE", "RESOURCE_UNAVAILABLE")
        self.check((first,), status="NEXT_FIXTURE_ONLY", route="FILE")
        self.check((first, second), status="NEXT_FIXTURE_ONLY", route="REST")
        self.check((first, second, Observation("REST", "COMPLETE", GOOD)),
                   status="CANDIDATE_ONLY", route="REST")

    def test_file_complete(self):
        self.check((Observation("ZIP", "RESOURCE_UNAVAILABLE"), Observation("FILE", "COMPLETE", GOOD)),
                   status="CANDIDATE_ONLY", route="FILE")

    def test_shared_domain_is_skipped(self):
        first = Observation("ZIP", "DOMAIN_UNAVAILABLE")
        self.check((first,), status="NEXT_FIXTURE_ONLY", route="FILE")
        self.check((first, Observation("FILE", "DOMAIN_UNAVAILABLE")), reason="routes_exhausted")
        self.check((first, Observation("FILE", "RESOURCE_UNAVAILABLE"),
                    Observation("REST", "COMPLETE", GOOD)), reason="unexpected_route")

    def test_unqualified_reserve_skipped(self):
        routes = (ROUTES[0], replace(ROUTES[1], fixture_qualified=False), ROUTES[2])
        self.check((Observation("ZIP", "RESOURCE_UNAVAILABLE"),),
                   routes=routes, status="NEXT_FIXTURE_ONLY", route="REST")
        self.check((Observation("ZIP", "DOMAIN_UNAVAILABLE"),), routes=routes, reason="routes_exhausted")

    def test_unqualified_primary_blocks_all(self):
        self.check(routes=(replace(ROUTES[0], fixture_qualified=False), *ROUTES[1:]),
                   reason="primary_unqualified")

    def test_denial_throttling_unknown_invalid_stop_every_route(self):
        for name, prefix in (("ZIP", ()), ("FILE", (Observation("ZIP", "RESOURCE_UNAVAILABLE"),)),
                             ("REST", (Observation("ZIP", "RESOURCE_UNAVAILABLE"),
                                       Observation("FILE", "RESOURCE_UNAVAILABLE")))):
            for status in ("DENIED", "RATE_LIMIT", "UNKNOWN", "INVALID"):
                with self.subTest(route=name, status=status):
                    self.check(prefix + (Observation(name, status),), reason="stop_"+status.lower())

    def test_exhausted_retains_latest(self):
        self.check(tuple(Observation(name, "RESOURCE_UNAVAILABLE") for name in ("ZIP","FILE","REST")),
                   reason="routes_exhausted")

    def test_already_committed(self):
        self.check(committed=True, reason="already_committed")
        self.check((Observation("ZIP","RESOURCE_UNAVAILABLE"),), committed=True,
                   reason="unexpected_after_commit")

    def test_no_out_of_order_repeat_or_extra_after_success(self):
        self.check((Observation("REST","COMPLETE",GOOD),), reason="unexpected_route")
        self.check((Observation("ZIP","RESOURCE_UNAVAILABLE"), Observation("ZIP","COMPLETE",GOOD)),
                   reason="unexpected_route")
        self.check((Observation("ZIP","COMPLETE",GOOD), Observation("FILE","COMPLETE",GOOD)),
                   reason="unexpected_after_complete")

    def test_cross_product_day_version_scope_profile_layers_rejected(self):
        changes = (("product","planned_harvest"),("delivery_day","2026-12-30"),
                   ("version","other"),("scope","local"),("profile","other"),
                   ("layers",("lines","areas","points")))
        for key,value in changes:
            with self.subTest(field=key):
                self.check((Observation("ZIP","COMPLETE",replace(GOOD,context=replace(CTX,**{key:value}))),),
                           reason="receipt_not_comparable")

    def test_bad_receipts_hold_no_fallback(self):
        for field,value in (("observed_counts",(0,9,4)),("expected_counts",(False,10,4)),
                            ("observed_counts",(0,-1,4)),("observed_counts",(0,10)),
                            ("identity_ok",False),("comparable",False),("original_preserved",False),
                            ("identity_ok",1)):
            with self.subTest(field=field,value=value):
                self.check((Observation("ZIP","COMPLETE",replace(GOOD,**{field:value})),),
                           reason="receipt_not_comparable")
        self.check((Observation("ZIP","COMPLETE"),), reason="receipt_not_comparable")

    def test_failure_does_not_carry_receipt(self):
        self.check((Observation("ZIP","RESOURCE_UNAVAILABLE",GOOD),), reason="unexpected_receipt")

    def test_other_products_independent_fixture_contexts(self):
        for product in ("planned_harvest","completed_harvest"):
            with self.subTest(product=product):
                c = replace(CTX,product=product,layers=("fixture_features",))
                r = replace(GOOD,context=c,expected_counts=(3,),observed_counts=(3,))
                self.check((Observation("ZIP","COMPLETE",r),),context=c,
                           status="CANDIDATE_ONLY",route="ZIP")

    def test_invalid_inputs(self):
        self.check(context=replace(CTX,delivery_day="2026-02-31"),reason="invalid_context")
        self.check(context=replace(CTX,layers=("lines","areas")),reason="invalid_context")
        self.check(routes=ROUTES[::-1],reason="invalid_routes")
        self.check(routes=(replace(ROUTES[0],fixture_qualified=1),*ROUTES[1:]),reason="invalid_routes")
        self.check((Observation("ZIP","unexpected"),),reason="invalid_observations")
        self.check(committed=1,reason="invalid_context")


if __name__ == "__main__":
    unittest.main()
