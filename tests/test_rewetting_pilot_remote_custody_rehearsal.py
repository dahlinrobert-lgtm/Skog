import dataclasses
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_remote_custody_rehearsal as r

KEY = b'k'*32
POLICY = 'f'*64
GENESIS = r.Pin(1, 0, r.ZERO, POLICY)
C1, C2 = 'a'*32, 'b'*32


def request(n=1, **overrides):
    obj = r.Request(1, f'{n:064x}', f'{n+100:064x}', 'a'*40, str(n), 1,
                    f'{n:032x}', f'{n+100:032x}', POLICY, 'e'*64, r.REPOSITORY, 1, 1000, 2000)
    return dataclasses.replace(obj, **overrides)


class Clock:
    def __init__(self, start=10):
        self.last = start-2

    def __call__(self):
        self.last += 2
        return r.ClockWindow(self.last, self.last)


class Store:
    """Test-only memory store. Lock models conditional create, not Azure."""
    def __init__(self):
        self.slots = {}
        self.lock = threading.Lock()
        self.writes = []

    def create(self, scope, slot, raw, condition):
        assert scope == r.SCOPE and condition == '*'
        with self.lock:
            self.writes.append(slot)
            if slot in self.slots:
                return 'conflict'
            self.slots[slot] = raw
            return 'created'

    def page(self, epoch, challenge, observed):
        with self.lock:
            names = tuple(sorted(self.slots))
            raw = tuple(self.slots[s] for s in names)
        page = r.Census(r.SCOPE, epoch, r.READER, challenge, observed, True, None, names, raw, '')
        return self.sign(page)

    @staticmethod
    def sign(page, **changes):
        page = dataclasses.replace(page, **changes)
        return dataclasses.replace(page, mac=r.census_mac(KEY, page))


def client(store, pin=GENESIS, *, clock=None, read=None, write=None):
    clock = clock or Clock()
    return r.RemoteCustodyReview(pin, reader=read or (
        lambda scope, epoch, challenge: store.page(epoch, challenge, clock.last+1)),
        writer=write or store.create, clock=clock, reader_fixture_key=KEY)


def attempt(c, req=None):
    return c.review_once(req or request(), before_challenge=C1, after_challenge=C2)


def pin(result):
    return r.Pin(result['epoch'], result['sequence'], result['head_sha256'], result['policy_sha256'])


class RemoteCustodyTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_exact_commit_held_no_socket(self):
        with patch('socket.socket', side_effect=AssertionError('no network')):
            c = client(self.store)
            result = attempt(c)
        self.assertEqual(self.store.writes, [r.slot(1, 1)])
        self.assertEqual(result['head_sha256'], r.digest(self.store.slots[r.slot(1, 1)]))
        self.assertTrue(result['fixture_reservation_consumed'] and result['successor_held'])
        self.assertTrue(all(result[k] is False for k in r.FLAGS))
        with self.assertRaisesRegex(r.Rejected, 'review_already_held'):
            attempt(c, request(2))

    def test_second_distinct_slot_and_full_replay_checks(self):
        p = pin(attempt(client(self.store)))
        result = attempt(client(self.store, p, clock=Clock(30)), request(2))
        self.assertEqual(result['sequence'], 2)
        self.assertEqual(self.store.writes, [r.slot(1, 1), r.slot(1, 2)])

    def test_each_consumption_identifier_unique(self):
        p = pin(attempt(client(self.store)))
        first = request()
        for field in ('request_sha256','plan_sha256','run_id','nonce','approval_id'):
            with self.subTest(field=field):
                with self.assertRaisesRegex(r.Rejected, 'replay_held'):
                    attempt(client(self.store, p, clock=Clock(30)), request(2, **{field:getattr(first,field)}))
        self.assertEqual(len(self.store.writes), 1)

    def test_incomplete_or_continuation_even_signed(self):
        for changes in ({'complete':False}, {'continuation':'next'}):
            clock = Clock()
            read = lambda s,e,c: self.store.sign(self.store.page(e,c,clock.last+1), **changes)
            with self.assertRaisesRegex(r.Rejected, 'census_incomplete'):
                attempt(client(self.store, clock=clock, read=read))
        self.assertEqual(self.store.writes, [])

    def test_wrong_scope_epoch_reader_challenge_time_even_signed(self):
        for changes in ({'scope':'foreign'}, {'epoch':2}, {'reader':'wrong'},
                        {'challenge':'c'*32}, {'observed_at':1}):
            with self.subTest(changes=changes):
                clock = Clock()
                read = lambda s,e,c: self.store.sign(self.store.page(e,c,clock.last+1), **changes)
                with self.assertRaisesRegex(r.Rejected, 'census_binding'):
                    attempt(client(self.store, clock=clock, read=read))
        self.assertFalse(self.store.writes)

    def test_bad_mac_no_write(self):
        clock = Clock()
        read = lambda s,e,c: dataclasses.replace(self.store.page(e,c,clock.last+1), mac='0'*64)
        with self.assertRaisesRegex(r.Rejected, 'census_mac'):
            attempt(client(self.store, clock=clock, read=read))
        self.assertFalse(self.store.writes)

    def test_stale_signed_page_after_create_sticky(self):
        clock = Clock()
        pages = []
        def read(s,e,c):
            if not pages:
                pages.append(self.store.page(e,c,clock.last+1))
            return pages[0]
        c = client(self.store, clock=clock, read=read)
        with self.assertRaisesRegex(r.Rejected, 'census_binding'):
            attempt(c)
        self.assertEqual(len(self.store.writes), 1)
        with self.assertRaisesRegex(r.Rejected, 'review_already_held'):
            attempt(c)

    def test_lost_ack_post_commit_no_retry(self):
        def write(*args):
            self.store.create(*args)
            raise TimeoutError('secret not returned')
        c = client(self.store, write=write)
        with self.assertRaisesRegex(r.Rejected, '^transport_or_clock_unknown_hold$'):
            attempt(c)
        with self.assertRaisesRegex(r.Rejected, 'review_already_held'):
            attempt(c)
        with self.assertRaisesRegex(r.Rejected, 'census_head_mismatch'):
            attempt(client(self.store))
        self.assertEqual(len(self.store.writes), 1)

    def test_denial_conflict_or_unknown_ack_no_retry(self):
        for ack in ('denied', 'conflict', None, True):
            calls = []
            def write(*args):
                calls.append(args)
                return ack
            c = client(self.store, write=write)
            with self.assertRaisesRegex(r.Rejected, 'create_unknown_or_conflict_hold'):
                attempt(c)
            with self.assertRaisesRegex(r.Rejected, 'review_already_held'):
                attempt(c)
            self.assertEqual(len(calls), 1)

    def test_post_read_unavailable_after_commit(self):
        clock = Clock()
        def read(s,e,c):
            if c == C2:
                raise TimeoutError('unavailable')
            return self.store.page(e,c,clock.last+1)
        with self.assertRaisesRegex(r.Rejected, 'transport_or_clock_unknown_hold'):
            attempt(client(self.store, clock=clock, read=read))
        self.assertEqual(len(self.store.writes), 1)

    def test_exact_pin_rejects_rollback_and_unexpected_ahead(self):
        p = pin(attempt(client(self.store)))
        with self.assertRaisesRegex(r.Rejected, 'census_head_mismatch'):
            attempt(client(self.store), request(2))
        self.store.slots.clear()  # simulate compromised storage restore
        with self.assertRaisesRegex(r.Rejected, 'census_head_mismatch'):
            attempt(client(self.store, p, clock=Clock(30)), request(2))
        self.assertEqual(len(self.store.writes), 1)

    def test_negative_control_restore_store_and_retained_pin(self):
        attempt(client(self.store))
        self.store.slots.clear()
        # If both trust assumptions are lost, replay of inert review is possible.
        self.assertTrue(attempt(client(self.store))['fixture_reservation_consumed'])
        self.assertEqual(len(self.store.writes), 2)

    def test_signed_gap_duplicate_or_wrong_slot(self):
        p = pin(attempt(client(self.store)))
        p = pin(attempt(client(self.store,p,clock=Clock(30)),request(2)))
        for names in ((r.slot(1,1),r.slot(1,3)),(r.slot(1,1),r.slot(1,1)),(r.slot(1,2),r.slot(1,1))):
            clock = Clock(50)
            read = lambda s,e,c: self.store.sign(self.store.page(e,c,clock.last+1),slots=names)
            with self.assertRaisesRegex(r.Rejected, 'census_slot_order'):
                attempt(client(self.store,p,clock=clock,read=read),request(3))
        self.assertEqual(len(self.store.writes), 2)

    def test_signed_noncanonical_record_rejected(self):
        p = pin(attempt(client(self.store)))
        raw = self.store.slots[r.slot(1,1)] + b' '
        self.store.slots[r.slot(1,1)] = raw
        p = dataclasses.replace(p,head_sha256=r.digest(raw))
        with self.assertRaisesRegex(r.Rejected, 'record_noncanonical'):
            attempt(client(self.store,p,clock=Clock(30)),request(2))

    def test_signed_duplicate_consumption_inside_census(self):
        p = pin(attempt(client(self.store)))
        raw = r.record(p,request(2,nonce=request().nonce),r.ClockWindow(30,30))
        self.store.slots[r.slot(1,2)] = raw
        p = r.Pin(1,2,r.digest(raw),POLICY)
        with self.assertRaisesRegex(r.Rejected, 'census_duplicate_consumption'):
            attempt(client(self.store,p,clock=Clock(50)),request(3))

    def test_historical_retention_expired_no_new_slot(self):
        p = pin(attempt(client(self.store),request(expires_at=25,retain_until=40)))
        with self.assertRaisesRegex(r.Rejected, 'record_window_scope'):
            attempt(client(self.store,p,clock=Clock(40)),request(2))
        self.assertEqual(len(self.store.writes),1)

    def test_clock_expiry_before_write_and_after_commit(self):
        with self.assertRaisesRegex(r.Rejected, 'clock_expired_or_budget'):
            attempt(client(self.store),request(expires_at=14))
        self.assertFalse(self.store.writes)
        with self.assertRaisesRegex(r.Rejected, 'clock_expired_or_budget'):
            attempt(client(self.store),request(expires_at=16))
        self.assertEqual(len(self.store.writes),1)

    def test_clock_regression(self):
        values=iter([r.ClockWindow(10,10),r.ClockWindow(9,9)])
        with self.assertRaisesRegex(r.Rejected, 'clock_regression'):
            attempt(client(self.store,clock=lambda:next(values),read=lambda *args:None))
        self.assertFalse(self.store.writes)

    def test_request_epoch_policy_and_challenge(self):
        for req in (request(epoch=2),request(policy_sha256='e'*64),request(attempt=True),
                    request(repository='foreign/repo'),request(event_head_sha256='invalid')):
            with self.assertRaises(r.Rejected):
                attempt(client(self.store),req)
        with self.assertRaisesRegex(r.Rejected, 'challenge_invalid'):
            client(self.store).review_once(request(),before_challenge=C1,after_challenge=C1)
        self.assertFalse(self.store.writes)

    def test_census_record_count_and_bytes_bounds(self):
        page=self.store.page(1,C1,11)
        for records in ((b'x',)*(r.MAX_RECORDS+1),(b'x'*(r.MAX_RECORD_BYTES+1),),
                        (b'x'*r.MAX_RECORD_BYTES,)*9):
            with self.assertRaisesRegex(r.Rejected, 'census_capacity'):
                r.census_mac(KEY,dataclasses.replace(page,records=records,slots=('s',)*len(records)))
        full=r.Pin(1,r.MAX_RECORDS,'a'*64,POLICY)
        with self.assertRaisesRegex(r.Rejected,'census_capacity'):
            attempt(client(self.store,full))
        self.assertFalse(self.store.writes)

    def test_two_clients_same_or_distinct_request_one_slot(self):
        for distinct in (False,True):
            store=Store()
            barrier=threading.Barrier(2)
            outcomes=[]
            lock=threading.Lock()
            def worker(n):
                clock=Clock()
                def read(s,e,c):
                    page=store.page(e,c,clock.last+1)
                    if c==C1:
                        barrier.wait(timeout=3)
                    return page
                try:
                    val=attempt(client(store,clock=clock,read=read),request(n))['status']
                except r.Rejected as exc:
                    val=str(exc)
                with lock:
                    outcomes.append(val)
            threads=[threading.Thread(target=worker,args=(n,)) for n in (1,2 if distinct else 1)]
            for t in threads:t.start()
            for t in threads:t.join(5)
            self.assertTrue(all(not t.is_alive() for t in threads))
            self.assertCountEqual(outcomes,['fixture_committed_held','create_unknown_or_conflict_hold'])
            self.assertEqual(store.writes,[r.slot(1,1),r.slot(1,1)])
            self.assertEqual(len(store.slots),1)


if __name__ == '__main__':
    unittest.main()
