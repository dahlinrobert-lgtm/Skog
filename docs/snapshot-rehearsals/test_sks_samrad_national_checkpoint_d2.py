from copy import deepcopy
from dataclasses import replace
from datetime import date, timedelta
import gzip
import hashlib
import unittest
from unittest.mock import patch

import sks_samrad_national_checkpoint_d2 as d2
import sks_samrad_national_delta_d1 as d1
from sks_daily_semantic_parity_f3 import Hold
from test_sks_daily_semantic_parity_f3 import pair


def freeze(delivery):
    return d1.freeze(delivery, hashlib.sha256(repr(delivery).encode()).hexdigest(),
                     original_preserved=True)


def cohort(days=35, per_layer=32):
    initial, _ = pair()
    all_rows = []
    for layer_i, row in enumerate(initial.rows):
        for i in range(per_layer):
            r = deepcopy(row)
            r["stable_id"] = f"{layer_i+1:08x}-0000-4000-8000-{i+1:012x}"
            r["object_id"] = i+1
            r["attrs"]["case"] = f"synthetic-{layer_i}-{i}"
            all_rows.append(r)
    result = []
    for i in range(days):
        if i and i % 4:
            all_rows[i % len(all_rows)]["attrs"]["status"] = f"stage-{i}"
        context = replace(initial.context, delivery_day=(date(2026,1,1)+timedelta(days=i)).isoformat())
        delivery = replace(initial, context=context, rows=tuple(deepcopy(all_rows)),
                           expected_counts=(per_layer,)*3)
        result.append(freeze(delivery))
    return tuple(result)


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.states = cohort(9, 3)
        self.expected = d2.witnesses(self.states)
        self.entries = d2.build(self.states, self.expected, interval=7)

    def test_restore_every_observation(self):
        for interval in (1, 7, 30):
            entries = d2.build(self.states, self.expected, interval=interval)
            for i, original in enumerate(self.states):
                self.assertEqual(d2.restore(entries, self.expected, i), original)

    def test_checkpoint_interval_and_empty_delta(self):
        self.assertEqual([i for i,e in enumerate(self.entries) if e.kind=="full"], [0,7])
        delta = d2.decode(self.entries[4])
        self.assertEqual((delta.added,delta.updated,delta.absent_from_snapshot), ((),(),()))
        self.assertNotEqual(delta.base_sha256, delta.target_sha256)

    def test_calendar_gap_no_fabricated_day(self):
        a,b = pair()[0],pair()[0]
        b = replace(b, context=replace(b.context, delivery_day="2027-02-01"))
        states = (freeze(a),freeze(b))
        entries = d2.build(states,d2.witnesses(states),interval=7)
        self.assertEqual(tuple(e.kind for e in entries), ("full","full"))

    def test_wrong_checkpoint_and_witness(self):
        bad = (d2.encode("full",self.states[1]),)+self.entries[1:]
        with self.assertRaises(Hold):
            d2.restore(bad,self.expected,0)
        altered = self.expected[:1]+(replace(self.expected[1],sha256="0"*64),)+self.expected[2:]
        with self.assertRaises(Hold):
            d2.restore(self.entries,altered,1)

    def test_missing_reordered_and_corrupted_entry(self):
        for entries in (self.entries[1:], self.entries[:1]+self.entries[2:3]+self.entries[1:2]+self.entries[3:],
                        self.entries[:1]+(replace(self.entries[1],data=self.entries[1].data[:-1]),)+self.entries[2:]):
            with self.assertRaises(Hold):
                d2.restore(entries,self.expected,1)

    def test_gzip_boundary_and_cap(self):
        entry=self.entries[0]
        for data in (entry.data+entry.data,entry.data+b"x",b"not gzip"):
            with self.assertRaises(Hold):
                d2.decode(replace(entry,data=data))
        small=gzip.compress(b"x"*1000)
        with patch.object(d2,"MAX_RAW",100), self.assertRaises(Hold):
            d2.decode(replace(entry,data=small))
        with patch.object(d2,"MAX_COMPRESSED",10), self.assertRaises(Hold):
            d2.decode(entry)

    def test_rekey_holds_even_at_checkpoint(self):
        a,b = pair()[0],pair()[0]
        b = replace(b,context=replace(b.context,delivery_day="2027-01-01"))
        b.rows[0]["stable_id"]="aaaaaaaa-1111-4111-8111-111111111111"
        states=(freeze(a),freeze(b))
        for interval in (1,30):
            with self.assertRaises(Hold):
                d2.build(states,d2.witnesses(states),interval=interval)

    def test_layer_disappearance_and_partial_hold(self):
        a,b = pair()[0],pair()[0]
        b=replace(b,context=replace(b.context,delivery_day="2027-01-01"),rows=b.rows[1:],
                  expected_counts=(0,1,1))
        states=(freeze(a),freeze(b))
        with self.assertRaises(Hold):
            d2.build(states,d2.witnesses(states),interval=1)
        with self.assertRaises(Hold):
            freeze(replace(b,completeness_attested=False))

    def test_scope_and_profile_transition_hold(self):
        original=pair()[0]
        for field,value in (("scope","local"),("profile","new")):
            with self.subTest(field=field), self.assertRaises(Hold):
                b=replace(original,context=replace(original.context,delivery_day="2027-01-01",**{field:value}))
                states=(freeze(original),freeze(b))
                d2.build(states,d2.witnesses(states),interval=1)

    def test_allowed_absence_is_not_deletion(self):
        a,_=pair()
        extra=deepcopy(a.rows[0]);extra["stable_id"]="aaaaaaaa-1111-4111-8111-111111111111"
        a=replace(a,rows=a.rows+(extra,),expected_counts=(2,1,1))
        b=replace(a,rows=a.rows[:-1],expected_counts=(1,1,1),
                  context=replace(a.context,delivery_day="2027-01-01"))
        states=(freeze(a),freeze(b)); exp=d2.witnesses(states)
        entries=d2.build(states,exp,interval=30)
        self.assertEqual(len(d2.decode(entries[1]).absent_from_snapshot),1)
        self.assertEqual(d2.restore(entries,exp,1),states[1])

    def test_restore_cannot_bypass_rekey_guard_with_direct_delta(self):
        a,b = pair()[0],pair()[0]
        b=replace(b,context=replace(b.context,delivery_day="2027-01-01"))
        b.rows[0]["stable_id"]="aaaaaaaa-1111-4111-8111-111111111111"
        states=(freeze(a),freeze(b)); exp=d2.witnesses(states)
        entries=(d2.encode("full",states[0]),d2.encode("delta",d1.plan(*states)))
        with self.assertRaises(Hold):
            d2.restore(entries,exp,1)

    def test_noncanonical_envelope_and_duplicate_keys_hold(self):
        entry=self.entries[0]
        raw=gzip.decompress(entry.data)
        for data in (b" "+raw, raw.replace(b'"kind":"full"',b'"kind":"full","kind":"full"',1)):
            with self.assertRaises(Hold):
                d2.decode(replace(entry,data=gzip.compress(data)))

    def test_deterministic_compression_and_limits(self):
        self.assertEqual(self.entries,d2.build(self.states,self.expected,interval=7))
        for value in (0,True,61):
            with self.assertRaises(Hold):
                d2.build(self.states,self.expected,interval=value)
        with self.assertRaises(Hold):
            d2.restore(self.entries,self.expected,True)


if __name__=="__main__":
    unittest.main()
