import base64
import dataclasses
import json
import os
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_wire_rehearsal as w
from scripts import rewetting_pilot_remote_custody_rehearsal as r

KEY = b'k'*32
CHALLENGE = 'a'*32
OTHER = 'b'*32
POLICY = 'f'*64
PIN = r.Pin(1, 0, r.ZERO, POLICY)


def signed_page(records=(), **changes):
    p = r.Census(r.SCOPE, 1, r.READER, CHALLENGE, 11, True, None,
                 tuple(r.slot(1, n) for n in range(1, len(records)+1)), tuple(records), '')
    p = dataclasses.replace(p, **changes)
    return dataclasses.replace(p, mac=r.census_mac(KEY, p))


def decode(raw, **changes):
    args = dict(reader_fixture_key=KEY, expected_epoch=1, expected_challenge=CHALLENGE)
    args.update(changes)
    return w.decode_page(raw, **args)


def pipe_read(fd, timeout=1.5, challenge=CHALLENGE):
    return w.read_census_pipe(fd, timeout_seconds=timeout, reader_fixture_key=KEY,
                              expected_epoch=1, expected_challenge=challenge)


def wire(page=None):
    return w.frame(w.encode_page(page or signed_page()))


def write_all(fd, data):
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]


@unittest.skipUnless(os.name == 'posix', 'POSIX local pipe rehearsal')
class WireTests(unittest.TestCase):
    def assert_closed(self, fd):
        with self.assertRaises(OSError):
            os.fstat(fd)

    def small_pipe(self, data):
        rd, wr = os.pipe()
        try:
            write_all(wr, data)
        finally:
            os.close(wr)
        return rd

    def test_exact_canonical_signed_frame_no_network(self):
        page = signed_page((b'fixture-record',))
        fd = self.small_pipe(wire(page))
        with patch('socket.socket', side_effect=AssertionError('network prohibited')):
            self.assertEqual(pipe_read(fd), page)
        self.assert_closed(fd)

    def test_fragmented_header_body_and_large_response(self):
        page = signed_page((b'x'*r.MAX_RECORD_BYTES,)*8)
        blob = wire(page)
        rd, wr = os.pipe()
        errors = []
        def producer():
            try:
                for chunk in (blob[:1], blob[1:3], blob[3:7], blob[7:]):
                    write_all(wr, chunk)
            except OSError as exc:
                errors.append(exc)
            finally:
                os.close(wr)
        t=threading.Thread(target=producer)
        t.start()
        try:
            self.assertEqual(pipe_read(rd), page)
        finally:
            t.join(3)
        self.assertFalse(t.is_alive())
        self.assertFalse(errors)
        self.assert_closed(rd)

    def test_zero_and_oversize_header_rejected_before_body(self):
        for n in (0, w.MAX_WIRE_BYTES+1, 2**32-1):
            rd, wr = os.pipe()
            try:
                write_all(wr,n.to_bytes(4,'big'))  # producer still open
                with self.assertRaisesRegex(r.Rejected,'wire_size'):
                    pipe_read(rd)
                self.assert_closed(rd)
            finally:
                os.close(wr)

    def test_truncated_header_and_body(self):
        for data in (b'',b'\x00\x00',wire()[:-1]):
            fd=self.small_pipe(data)
            with self.assertRaisesRegex(r.Rejected,'wire_truncated'):
                pipe_read(fd)
            self.assert_closed(fd)

    def test_extra_bytes_or_multiple_frames_rejected(self):
        for extra in (b'x',wire()):
            fd=self.small_pipe(wire()+extra)
            with self.assertRaisesRegex(r.Rejected,'wire_extra_bytes'):
                pipe_read(fd)
            self.assert_closed(fd)

    def test_stalled_header_body_or_missing_eof_real_deadline(self):
        for prefix in (b'',wire()[:2],wire()[:10],wire()):
            with self.subTest(prefix=len(prefix)):
                rd,wr=os.pipe()
                try:
                    write_all(wr,prefix)
                    start=time.monotonic()
                    with self.assertRaisesRegex(r.Rejected,'wire_deadline_hold'):
                        pipe_read(rd,timeout=.08)
                    elapsed=time.monotonic()-start
                    self.assertLess(elapsed,1.5)
                    self.assertGreaterEqual(elapsed,.06)
                    self.assert_closed(rd)
                finally:
                    os.close(wr)

    def test_slow_trickle_does_not_reset_deadline(self):
        rd,wr=os.pipe()
        blob=wire()
        def producer():
            try:
                for chunk in (blob[:1], blob[1:2], blob[2:3], blob[3:]):
                    write_all(wr,chunk)
                    time.sleep(.06)
            except BrokenPipeError:
                pass
            finally:
                os.close(wr)
        t=threading.Thread(target=producer)
        t.start()
        try:
            with self.assertRaisesRegex(r.Rejected,'wire_deadline_hold'):
                pipe_read(rd,timeout=.14)
            self.assert_closed(rd)
        finally:
            t.join(2)
        self.assertFalse(t.is_alive())

    def test_timeout_validation_consumes_accepted_pipe(self):
        for timeout in (True,0,-1,float('nan'),float('inf'),w.MAX_IO_SECONDS+.1):
            fd=self.small_pipe(wire())
            with self.assertRaisesRegex(r.Rejected,'wire_timeout_invalid'):
                pipe_read(fd,timeout=timeout)
            self.assert_closed(fd)

    def _integrated_client(self, *, post_stall=False, pre_bad=False):
        slots = {}
        writes = []
        now = [8]
        def clock():
            now[0] += 2
            return r.ClockWindow(now[0], now[0])
        req = r.Request(1, '1'*64, '2'*64, 'a'*40, '1', 1, '3'*32, '4'*32,
                        POLICY, 'e'*64, r.REPOSITORY, 1, 1000, 2000)
        def reader(scope, epoch, challenge):
            page = signed_page(tuple(slots.values()), challenge=challenge, observed_at=now[0]+1)
            if pre_bad and challenge == CHALLENGE:
                fd = self.small_pipe(wire(page)+b'x')
            elif post_stall and challenge == OTHER:
                fd, wr = os.pipe()
                try:
                    write_all(wr, wire(page))  # deliberately no EOF
                    return pipe_read(fd, timeout=.08, challenge=challenge)
                finally:
                    os.close(wr)
            else:
                fd = self.small_pipe(wire(page))
            return pipe_read(fd, challenge=challenge)
        def writer(scope, slot, raw, condition):
            self.assertEqual((scope, slot, condition), (r.SCOPE, r.slot(1,1), '*'))
            writes.append(slot)
            slots[slot] = raw
            return 'created'
        client = r.RemoteCustodyReview(PIN, reader=reader, writer=writer, clock=clock,
                                      reader_fixture_key=KEY)
        return client, req, writes

    def test_integrated_pre_post_wire_exact_commit_held(self):
        client, req, writes = self._integrated_client()
        outcome=client.review_once(req,before_challenge=CHALLENGE,after_challenge=OTHER)
        self.assertEqual(writes,[r.slot(1,1)])
        self.assertTrue(outcome['successor_held'])
        self.assertTrue(all(outcome[f] is False for f in r.FLAGS))

    def test_integrated_missing_post_eof_sticky_hold_no_retry(self):
        client, req, writes = self._integrated_client(post_stall=True)
        with self.assertRaisesRegex(r.Rejected,'wire_deadline_hold'):
            client.review_once(req,before_challenge=CHALLENGE,after_challenge=OTHER)
        with self.assertRaisesRegex(r.Rejected,'review_already_held'):
            client.review_once(req,before_challenge=CHALLENGE,after_challenge=OTHER)
        self.assertEqual(writes,[r.slot(1,1)])

    def test_integrated_bad_pre_wire_no_commit_sticky_hold(self):
        client, req, writes = self._integrated_client(pre_bad=True)
        with self.assertRaisesRegex(r.Rejected,'wire_extra_bytes'):
            client.review_once(req,before_challenge=CHALLENGE,after_challenge=OTHER)
        with self.assertRaisesRegex(r.Rejected,'review_already_held'):
            client.review_once(req,before_challenge=CHALLENGE,after_challenge=OTHER)
        self.assertFalse(writes)

    def test_nonpipe_not_consumed(self):
        with tempfile.TemporaryFile() as f:
            with self.assertRaisesRegex(r.Rejected,'wire_pipe_required'):
                pipe_read(f.fileno())
            self.assertFalse(f.closed)
            os.fstat(f.fileno())


class DecodeTests(unittest.TestCase):
    def setUp(self):
        self.page=signed_page((b'fixture',))
        self.raw=w.encode_page(self.page)

    def test_wrong_mac_or_key(self):
        wrong=dataclasses.replace(self.page,mac='0'*64)
        for raw,key in ((w.encode_page(wrong),KEY),(self.raw,b'x'*32)):
            with self.assertRaisesRegex(r.Rejected,'wire_mac'):
                decode(raw,reader_fixture_key=key)

    def test_correct_mac_wrong_scope_reader_epoch_or_challenge(self):
        for changes in ({'scope':'foreign'},{'reader':'foreign'},{'epoch':2},{'challenge':OTHER}):
            with self.assertRaisesRegex(r.Rejected,'wire_binding'):
                decode(w.encode_page(signed_page((b'fixture',),**changes)))

    def test_signed_incomplete_and_continuation_blocked(self):
        for changes in ({'complete':False},{'continuation':'next'}):
            with self.assertRaisesRegex(r.Rejected,'wire_incomplete'):
                decode(w.encode_page(signed_page((b'fixture',),**changes)))

    def test_duplicate_keys_or_noncanonical_json(self):
        duplicate=self.raw[:-1]+b',"schema":"'+w.WIRE_SCHEMA.encode()+b'"}'
        for raw in (b' '+self.raw,duplicate,json.dumps(json.loads(self.raw),indent=2).encode()):
            with self.assertRaisesRegex(r.Rejected,'wire_noncanonical'):
                decode(raw)

    def test_malformed_and_trailing_json(self):
        for raw in (b'\xff',b'{',self.raw+b'{}',b'['*2000+b']'*2000):
            with self.assertRaises(r.Rejected):
                decode(raw)

    def test_strict_schema_fields_and_types(self):
        for changes in ({'unknown':'x'},{'schema':'wrong'},{'slots':'x'},{'epoch':True},
                        {'observed_at':1.5},{'complete':1},{'records_b64':[]}):
            obj=json.loads(self.raw)
            obj.update(changes)
            with self.assertRaises(r.Rejected):
                decode(r.encode(obj))

    def test_invalid_base64_and_alternate_padding(self):
        obj=json.loads(self.raw)
        for b64 in ('!!!!','Zg=', 'Zm l4dHVyZQ=='):
            obj['records_b64']=[b64]
            with self.assertRaises(r.Rejected):
                decode(r.encode(obj))
        # Alternate pad bits decode to the same bytes and authenticate, but aren't canonical.
        one=w.encode_page(signed_page((b'f',)))
        obj=json.loads(one)
        obj['records_b64']=['Zh==']
        with self.assertRaisesRegex(r.Rejected,'wire_noncanonical'):
            decode(r.encode(obj))

    def test_oversize_wire_record_and_total(self):
        with self.assertRaisesRegex(r.Rejected,'wire_size'):
            decode(b'x'*(w.MAX_WIRE_BYTES+1))
        obj=json.loads(self.raw)
        for records in ([base64.b64encode(b'x'*(r.MAX_RECORD_BYTES+1)).decode()],
                        [base64.b64encode(b'x'*r.MAX_RECORD_BYTES).decode()]*8+['eA==']):
            obj['records_b64']=records
            obj['slots']=['s']*len(records)
            self.assertLessEqual(len(r.encode(obj)),w.MAX_WIRE_BYTES)
            with self.assertRaisesRegex(r.Rejected,'wire_record_capacity'):
                decode(r.encode(obj))

    def test_fixture_encoder_rejects_unbounded_metadata(self):
        for changes in ({'scope':'x'*101},{'reader':'x'*101},
                        {'continuation':'x'*129},{'mac':'x'*1000}):
            with self.assertRaisesRegex(r.Rejected,'wire_shape'):
                w.encode_page(dataclasses.replace(self.page,**changes))

    def test_tampered_record_authenticated_digest_rejected(self):
        obj=json.loads(self.raw)
        obj['records_b64']=[base64.b64encode(b'tamper').decode()]
        with self.assertRaisesRegex(r.Rejected,'wire_mac'):
            decode(r.encode(obj))

    def test_reader_integration_retains_pin_and_freshness_checks(self):
        # Authenticated wire page still cannot replace the retained authority pin.
        page=decode(self.raw)
        with self.assertRaisesRegex(r.Rejected,'census_head_mismatch'):
            r.review_census(page,pin=PIN,key=KEY,challenge=CHALLENGE,
                            before=r.ClockWindow(10,10),after=r.ClockWindow(12,12))
        empty=decode(w.encode_page(signed_page()))
        with self.assertRaisesRegex(r.Rejected,'census_binding'):
            r.review_census(empty,pin=PIN,key=KEY,challenge=CHALLENGE,
                            before=r.ClockWindow(20,20),after=r.ClockWindow(22,22))


if __name__ == '__main__':
    unittest.main()
