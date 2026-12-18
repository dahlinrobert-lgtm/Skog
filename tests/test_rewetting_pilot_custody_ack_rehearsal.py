import dataclasses
import json
import threading
import time
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_ack_rehearsal as a
from scripts import rewetting_pilot_remote_custody_rehearsal as r
from test_rewetting_pilot_remote_custody_rehearsal import Store, request, GENESIS, KEY, C1, C2

WKEY = b'w'*32
C3 = 'c'*32
W = r.ClockWindow


class AckTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.attempt = a.RetainedAttempt(GENESIS, reader_key=KEY, writer_key=WKEY,
                                        timeout_seconds=2)

    def start(self, **kw):
        args = dict(pre=self.store.page(1, C1, 11), pre_challenge=C1, ack_challenge=C3,
                    post_challenge=C2, before=W(10,10), after=W(12,12), window=W(14,14))
        args.update(kw)
        return self.attempt.begin(request(), **args)

    def ack(self, i, outcome='created', **kw):
        return a.sign_ack_fixture({**a.ack_body(i, outcome), **kw}, WKEY)

    def write(self, i):
        return self.store.create(r.SCOPE, i.slot, i.raw, '*')

    def confirm(self, **kw):
        args = dict(before=W(16,16), after=W(18,18))
        args.update(kw)
        return self.attempt.confirm(self.store.page(1, C2, 17), **args)

    def held(self, status='unknown_held', writes=None):
        out = self.attempt.restart_hold()
        self.assertEqual(out['status'], status)
        self.assertTrue(out['successor_held'] and out['attempt_consumed'])
        self.assertFalse(out['retry_allowed'])
        self.assertTrue(all(out[k] is False for k in r.FLAGS))
        with self.assertRaisesRegex(r.Rejected, 'already_held'):
            self.start()
        if writes is not None:
            self.assertEqual(len(self.store.writes), writes)
        return out

    def test_exact_ack_and_readback_but_never_authority(self):
        with patch('socket.socket', side_effect=AssertionError('no network')):
            i = self.start()
            self.assertEqual(self.write(i), 'created')
            result = self.attempt.accept_ack(self.ack(i))
            self.assertEqual(result['status'], 'ack_matched_held')
            self.assertFalse(result['fixture_exact_readback'])
            result = self.confirm()
        self.assertTrue(result['fixture_exact_readback'])
        self.assertEqual(result['expected_successor_sha256'], r.digest(i.raw))
        self.held('confirmed_held', 1)

    def test_lost_ack_after_commit_restart_no_retry(self):
        i = self.start()
        self.write(i)
        out = self.held(writes=1)
        self.assertEqual(out['intent_sha256'], i.sha256)
        with self.assertRaises(r.Rejected):
            self.attempt.accept_ack(self.ack(i))
        with self.assertRaises(r.Rejected):
            self.confirm()

    def test_lost_handoff_before_write_restart_no_retry(self):
        i = self.start()
        out = self.held(writes=0)
        self.assertEqual(out['intent_sha256'], i.sha256)

    def test_restart_after_ack_before_readback(self):
        i = self.start()
        self.write(i)
        self.attempt.accept_ack(self.ack(i))
        self.held(writes=1)
        with self.assertRaises(r.Rejected):
            self.confirm()

    def test_restart_before_begin_has_no_envelope(self):
        out = self.held(writes=0)
        self.assertIsNone(out['intent_sha256'])

    def test_conflict_ack_retained_hold(self):
        i = self.start()
        with self.assertRaisesRegex(r.Rejected, 'not_created'):
            self.attempt.accept_ack(self.ack(i, 'conflict'))
        self.held(writes=0)

    def test_unknown_ack_retained_hold(self):
        i = self.start()
        with self.assertRaisesRegex(r.Rejected, 'not_created'):
            self.attempt.accept_ack(self.ack(i, 'unknown'))
        self.held(writes=0)

    def test_exact_ack_without_commit_never_confirms(self):
        i = self.start()
        self.attempt.accept_ack(self.ack(i))
        with self.assertRaises(r.Rejected):
            self.confirm()
        self.held(writes=0)

    def test_malformed_ack_inputs(self):
        for raw in (None, '', b'', b'{}', b'\xff', b'x'*2049, b'['*1000):
            with self.subTest(raw_type=type(raw), size=len(raw) if raw is not None else None):
                self.setUp()
                self.start()
                with self.assertRaises(r.Rejected):
                    self.attempt.accept_ack(raw)
                self.held(writes=0)

    def test_noncanonical_ack_whitespace_duplicate_and_types(self):
        for mode in ('whitespace','duplicate','type'):
            self.setUp()
            i = self.start()
            raw = self.ack(i)
            if mode == 'whitespace':
                raw += b' '
            elif mode == 'duplicate':
                raw = b'{"epoch":1,'+raw[1:]
            else:
                raw = self.ack(i, epoch=True)
            with self.assertRaises(r.Rejected):
                self.attempt.accept_ack(raw)
            self.held(writes=0)

    def test_wrong_mac_and_reader_key(self):
        for key in (KEY, b'x'*32):
            self.setUp()
            i = self.start()
            with self.assertRaisesRegex(r.Rejected, 'ack_mac'):
                self.attempt.accept_ack(a.sign_ack_fixture(a.ack_body(i,'created'), key))
            self.held(writes=0)

    def test_foreign_ack_even_correct_mac(self):
        for changes in ({'scope':'foreign'}, {'writer':'wrong'}, {'epoch':2},
                        {'slot':r.slot(1,2)}, {'if_none_match':'other'},
                        {'intent_sha256':'0'*64}, {'record_sha256':'0'*64},
                        {'challenge':C2}, {'schema':'other'}):
            self.setUp()
            i = self.start()
            with self.assertRaises(r.Rejected):
                self.attempt.accept_ack(self.ack(i, **changes))
            self.held(writes=0)

    def test_prior_intent_ack_rejected(self):
        i = self.start()
        ack = self.ack(i)
        self.setUp()
        self.start(ack_challenge='d'*32)
        with self.assertRaises(r.Rejected):
            self.attempt.accept_ack(ack)
        self.held(writes=0)

    def test_untrusted_pre_no_intent(self):
        pre = dataclasses.replace(self.store.page(1,C1,11), mac='0'*64)
        with self.assertRaises(r.Rejected):
            self.start(pre=pre)
        self.assertIsNone(self.held(writes=0)['intent_sha256'])

    def test_mixed_challenge_and_invalid_clock(self):
        for kw in ({'post_challenge':C3}, {'window':W(11,11)}, {'window':W(1000,1000)}):
            self.setUp()
            with self.assertRaises(r.Rejected):
                self.start(**kw)
            self.held(writes=0)

    def test_post_wrong_challenge_incomplete_or_wrong_record(self):
        for changes in ({'challenge':C1}, {'complete':False}, {'records':(b'foreign',)}):
            self.setUp()
            i = self.start()
            self.write(i)
            self.attempt.accept_ack(self.ack(i))
            post = Store.sign(self.store.page(1,C2,17), **changes)
            with self.assertRaises(r.Rejected):
                self.attempt.confirm(post,before=W(16,16),after=W(18,18))
            self.held(writes=1)

    def test_confirm_without_ack_never_success(self):
        i = self.start()
        self.write(i)
        with self.assertRaises(r.Rejected):
            self.confirm()
        self.held(writes=1)

    def test_shared_deadline_late_ack(self):
        with patch.object(a.time,'monotonic',return_value=10) as clock:
            i = self.start()
            self.write(i)
            clock.return_value = 12
            with self.assertRaisesRegex(r.Rejected,'deadline'):
                self.attempt.accept_ack(self.ack(i))
        self.held(writes=1)

    def test_shared_deadline_late_post_even_good_ack(self):
        with patch.object(a.time,'monotonic',return_value=10) as clock:
            i = self.start()
            self.write(i)
            clock.return_value = 11.9
            self.attempt.accept_ack(self.ack(i))
            clock.return_value = 12
            with self.assertRaisesRegex(r.Rejected,'deadline'):
                self.confirm()
        self.held(writes=1)

    def test_actual_monotonic_late_ack(self):
        self.attempt = a.RetainedAttempt(GENESIS,reader_key=KEY,writer_key=WKEY,timeout_seconds=.1)
        i = self.start()
        time.sleep(.12)
        with self.assertRaisesRegex(r.Rejected,'deadline'):
            self.attempt.accept_ack(self.ack(i))
        self.held(writes=0)

    def test_bad_timeout_and_key_separation(self):
        for seconds in (0,-1,True,float('nan'),3):
            with self.assertRaises(r.Rejected):
                a.RetainedAttempt(GENESIS,reader_key=KEY,writer_key=WKEY,timeout_seconds=seconds)
        with self.assertRaises(r.Rejected):
            a.RetainedAttempt(GENESIS,reader_key=KEY,writer_key=KEY,timeout_seconds=1)

    def test_two_concurrent_begin_only_one_intent(self):
        results = []
        guard = threading.Barrier(2)
        def run():
            guard.wait()
            try:
                results.append(self.start())
            except r.Rejected:
                results.append(None)
        threads = [threading.Thread(target=run) for _ in range(2)]
        for t in threads: t.start()
        for t in threads: t.join(2)
        self.assertEqual(sum(isinstance(x,a.Intent) for x in results),1)
        self.assertEqual(len(results),2)
        self.held(writes=0)

    def test_fresh_retained_object_negative_control_not_durable(self):
        i = self.start()
        self.held(writes=0)
        self.attempt = a.RetainedAttempt(GENESIS,reader_key=KEY,writer_key=WKEY,timeout_seconds=2)
        self.assertEqual(self.start().sha256,i.sha256)  # explicit limitation

    def test_entire_observation_window_not_reset_after_intent(self):
        i = self.start()
        self.write(i)
        self.attempt.accept_ack(self.ack(i))
        with self.assertRaisesRegex(r.Rejected,'ack_clock'):
            self.attempt.confirm(self.store.page(1,C2,41),before=W(40,40),after=W(42,42))
        self.held(writes=1)

    def test_duplicate_ack_before_readback_fail_closed(self):
        i = self.start()
        self.write(i)
        raw = self.ack(i)
        self.attempt.accept_ack(raw)
        with self.assertRaises(r.Rejected):
            self.attempt.accept_ack(raw)
        with self.assertRaises(r.Rejected):
            self.confirm()
        self.held(writes=1)

    def test_ack_before_intent_burns_fixture_attempt(self):
        with self.assertRaises(r.Rejected):
            self.attempt.accept_ack(b'{}')
        self.held(writes=0)
