from copy import deepcopy
from dataclasses import replace
import unittest
from unittest.mock import patch

import sks_samrad_national_delta_d1 as d
import sks_daily_semantic_parity_f3 as f3
from test_sks_daily_semantic_parity_f3 import pair

A, B = "a"*64, "b"*64


class DeltaFixture(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.old, self.rest = pair()
        self.new = replace(deepcopy(self.old),
                           context=replace(self.old.context, delivery_day="2027-01-01"))

    def freeze(self, delivery, sha=A):
        return d.freeze(delivery, sha, original_preserved=True)

    def verify(self, new):
        base, target = self.freeze(self.old), self.freeze(new, B)
        delta = d.plan(base, target)
        self.assertEqual(d.replay(base, delta, expected_target_sha256=target.sha256), target)
        return delta

    def test_baseline_no_events_and_immutable_geometry(self):
        before = deepcopy(self.old)
        snap = self.freeze(self.old)
        self.assertEqual(self.old, before)
        self.assertEqual(snap.counts, (1,1,1))
        self.old.rows[0]["geometry"]["coordinates"][0] += 1
        self.assertNotEqual(snap, self.freeze(self.old))
        self.assertEqual(snap, self.freeze(before))

    def test_added_updated_absent(self):
        new = self.new
        new.rows[0]["attrs"]["status"] = "closed"
        extra = deepcopy(new.rows[0])
        extra["stable_id"] = "44444444-4444-4444-4444-444444444444"
        delta = self.verify(replace(new, rows=(new.rows[0], new.rows[1], extra),
                                    expected_counts=(2,1,0)))
        self.assertEqual(tuple(map(len, (delta.added, delta.updated, delta.absent_from_snapshot))),
                         (1,1,1))
        self.assertEqual(delta.absent_from_snapshot[0][0], "areas")

    def test_empty_delta_oid_and_order(self):
        self.new.rows[0]["object_id"] = 999
        delta = self.verify(replace(self.new, rows=self.new.rows[::-1]))
        self.assertEqual((delta.added, delta.updated, delta.absent_from_snapshot), ((),(),()))
        self.assertNotEqual(delta.base_sha256, delta.target_sha256)

    def test_geometry_change(self):
        self.new.rows[1]["geometry"]["coordinates"][0][0] += 1
        delta = self.verify(self.new)
        self.assertEqual(len(delta.updated), 1)
        self.assertEqual(delta.updated[0][0][0], "lines")

    def test_partial_and_original_missing_hold(self):
        for invalid in (replace(self.new, completeness_attested=False),
                        replace(self.new, rows=self.new.rows[:-1]),
                        replace(self.new, expected_counts=(0,2,1))):
            with self.subTest(invalid=invalid), self.assertRaises(f3.Hold):
                self.freeze(invalid)
        for sha, attested in ((A, False), ("bad", True), (A, 1)):
            with self.subTest(sha=sha, attested=attested), self.assertRaises(f3.Hold):
                d.freeze(self.new, sha, original_preserved=attested)

    def test_rest_and_other_profile_scope_hold(self):
        with self.assertRaises(f3.Hold):
            self.freeze(self.rest)
        for field, value in (("scope","local"),("product","planned_harvest"),
                             ("profile","new-profile"),("delivery_day",self.old.context.delivery_day)):
            with self.subTest(field=field), self.assertRaises(f3.Hold):
                d.plan(self.freeze(self.old), self.freeze(replace(
                    self.new, context=replace(self.new.context, **{field:value}))))

    def test_new_source_version_same_profile(self):
        delta = self.verify(replace(self.new, context=replace(self.new.context, version="new-version")))
        self.assertEqual(delta.added, ())
        self.assertEqual(delta.updated, ())

    def test_replay_wrong_digest_and_mutations(self):
        base, target = self.freeze(self.old), self.freeze(self.new, B)
        delta = d.plan(base, target)
        with self.assertRaises(f3.Hold):
            d.replay(base, delta, expected_target_sha256=A)
        for invalid in (replace(delta, base_sha256=B), replace(delta, original_sha256=A),
                        replace(delta, counts=(0,0,0)), replace(delta, updated=(base.rows[0],)),
                        replace(delta, absent_from_snapshot=(base.rows[0][0],))):
            with self.subTest(invalid=invalid), self.assertRaises(f3.Hold):
                d.replay(base, invalid, expected_target_sha256=target.sha256)
        with self.assertRaises(f3.Hold):
            d.plan(replace(base, sha256=B), target)

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(f3.Hold):
            self.freeze(replace(self.new, rows=self.new.rows+(deepcopy(self.new.rows[0]),),
                                expected_counts=(2,1,1)))

    def test_gap_is_observation_not_fabricated_days(self):
        delta = self.verify(replace(self.new, context=replace(self.new.context,
                                                            delivery_day="2027-01-04")))
        self.assertEqual(delta.context.delivery_day, "2027-01-04")
        self.assertEqual(delta.added, ())


if __name__ == "__main__":
    unittest.main()
