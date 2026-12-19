"""Synthetic reference coverage and recheck; no Azure SDK or deletion."""
from dataclasses import replace
import unittest

from scripts.lantmateriet_pinned_activation import Predecessor
from scripts.lantmateriet_version_retention_plan import (
    Census, Delivery, Protection, plan_retention, recheck_retention,
)
from tests.test_lantmateriet_active_version_reader import active
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE

ROLES = ("reader", "staging", "release", "rollback", "audit", "backup", "recovery")


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.store = VersionStore()
        self.a = prepare(self.store, "v1")
        a = active(self.store, self.a)
        self.b = prepare(self.store, "v2", Predecessor("v1", a.pointer_sha256, a.pointer_etag))
        b = active(self.store, self.b)
        self.c = prepare(self.store, "v3", Predecessor("v2", b.pointer_sha256, b.pointer_etag))
        c = active(self.store, self.c)
        self.d = prepare(self.store, "v4")
        self.census = Census(SCOPE, CODE, 1, 1000, c, (
            Delivery(self.a, 100), Delivery(self.b, 200),
            Delivery(self.c), Delivery(self.d, 950)),
            (), ROLES, True, True)
        self.store.writes.clear()
        self.store.reads.clear()

    def tearDown(self):
        self.assertEqual(self.store.writes, [])
        self.assertEqual(self.store.reads, [])

    def plan(self, census=None, grace=100):
        p = plan_retention(self.census if census is None else census, grace_seconds=grace)
        self.assertFalse(p.deletion_authorized)
        self.assertFalse(p.live_readiness_verified)
        return p

    def hold(self, census):
        p = self.plan(census)
        self.assertEqual(p.status, "HOLD")
        self.assertEqual(p.candidates, ())

    def test_only_old_unreferenced_exact_package_candidate(self):
        p = self.plan()
        self.assertEqual(p.status, "CANDIDATE_ONLY")
        self.assertEqual(p.candidates, (self.a.package,))
        self.assertEqual(p.retained_packages, (self.b.package, self.c.package, self.d.package))
        self.assertEqual(p.retained_manifests, tuple(a.manifest for a in (self.a,self.b,self.c,self.d)))

    def test_each_reference_role_independently_protects_old_package(self):
        for role in ROLES:
            with self.subTest(role=role):
                p = self.plan(replace(self.census, protections=(Protection(role,self.a),)))
                self.assertEqual(p.candidates, ())

    def test_unretired_and_grace_boundary(self):
        for retired, expected in ((None, ()), (901, ()), (900, (self.a.package,))):
            rows = (Delivery(self.a, retired),) + self.census.deliveries[1:]
            self.assertEqual(self.plan(replace(self.census, deliveries=rows)).candidates, expected)

    def test_missing_coverage_and_unresolved_activation_hold_everything(self):
        for changes in ({"inventory_complete":False}, {"inventory_complete":1},
                        {"activation_clear":False}, {"activation_clear":None},
                        {"complete_roles":ROLES[:-1]}, {"complete_roles":ROLES[:-1]+("reader",)}):
            self.hold(replace(self.census, **changes))

    def test_missing_active_predecessor_or_reference(self):
        for index in (1,2):
            rows = tuple(r for i,r in enumerate(self.census.deliveries) if i != index)
            self.hold(replace(self.census, deliveries=rows))
        self.hold(replace(self.census, deliveries=self.census.deliveries[1:],
                          protections=(Protection("reader",self.a),)))

    def test_wrong_version_same_bytes_and_duplicate_delivery_hold(self):
        fake = replace(self.a, package=replace(self.a.package,
                        version_id="2026-12-19T12:00:00.9999999Z"))
        self.hold(replace(self.census, protections=(Protection("reader",fake),)))
        self.hold(replace(self.census, deliveries=self.census.deliveries+(Delivery(fake,100),)))

    def test_wrong_scope_code_custody_and_pointer_hold(self):
        for changes in ({"scope":replace(SCOPE,account="otheraccount")},
                        {"municipality_code":"0000"},
                        {"active":replace(self.census.active,pointer_sha256="0"*64)},
                        {"active":replace(self.census.active,pointer_etag='W/"weak"')},
                        {"active":None}):
            self.hold(replace(self.census, **changes))
        bad = replace(self.a,custody_sha256="0"*64)
        self.hold(replace(self.census, deliveries=(Delivery(bad,100),)+self.census.deliveries[1:]))

    def test_invalid_times_active_retired_and_unknown_role(self):
        for index, when in ((0,1001),(0,True),(2,999)):
            rows = list(self.census.deliveries)
            rows[index] = replace(rows[index],retired_at=when)
            self.hold(replace(self.census, deliveries=tuple(rows)))
        self.hold(replace(self.census, protections=(Protection("unknown",self.a),)))
        self.assertEqual(self.plan(grace=0).status,"HOLD")

    def test_fresh_identical_census_rechecks_but_never_authorizes(self):
        original = self.plan()
        fresh = replace(self.census, observed_at=1001, deliveries=self.census.deliveries[::-1])
        p = recheck_retention(original,fresh,grace_seconds=100)
        self.assertEqual(p.status,"CANDIDATE_ONLY")
        self.assertEqual(p.candidates,original.candidates)
        self.assertFalse(p.deletion_authorized)

    def test_reader_recovery_revision_and_policy_interleavings_hold(self):
        original = self.plan()
        for changes in ({"protections":(Protection("reader",self.a),)},
                        {"protections":(Protection("recovery",self.a),)},
                        {"activation_clear":False}, {"revision":2}):
            fresh = replace(self.census,observed_at=1001,**changes)
            self.assertEqual(recheck_retention(original,fresh,grace_seconds=100).status,"HOLD")
        fresh = replace(self.census, observed_at=1001)
        self.assertEqual(recheck_retention(original,fresh,grace_seconds=101).status,"HOLD")

    def test_stale_observation_or_new_candidate_at_grace_boundary_hold(self):
        p = self.plan()
        for t in (999,1000,1050):
            self.assertEqual(recheck_retention(p,replace(self.census,observed_at=t),
                                              grace_seconds=100).status,"HOLD")

    def test_tampered_plan_cannot_add_candidates(self):
        p = replace(self.plan(),candidates=(self.c.package,))
        fresh = replace(self.census,observed_at=1001)
        self.assertEqual(recheck_retention(p,fresh,grace_seconds=100).status,"HOLD")


if __name__ == "__main__":
    unittest.main()
