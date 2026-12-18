import dataclasses
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_custody_pagination_rehearsal as p
from scripts import rewetting_pilot_remote_custody_rehearsal as r
from scripts import rewetting_pilot_custody_wire_rehearsal as wire

KEY=b'k'*32
POLICY='f'*64
CH='a'*32
BEFORE=r.ClockWindow(100,100)
AFTER=r.ClockWindow(102,102)


def history(count, duplicate=False):
    pin=r.Pin(1,0,r.ZERO,POLICY)
    records=[]
    for i in range(1,count+1):
        n=1 if duplicate else i
        req=r.Request(1,f'{n:064x}',f'{n+100:064x}','a'*40,str(n),1,
                f'{n:032x}',f'{n+100:032x}',POLICY,'e'*64,r.REPOSITORY,1,1000,2000)
        raw=r.record(pin,req,r.ClockWindow(10,10))
        records.append(raw)
        pin=r.Pin(1,i,r.digest(raw),POLICY)
    return pin,tuple(records)


def sign_manifest(m, **changes):
    m=dataclasses.replace(m,**changes)
    return dataclasses.replace(m,mac=p.manifest_mac(KEY,m))


def sign_page(page, **changes):
    page=dataclasses.replace(page,**changes)
    return dataclasses.replace(page,mac=p.page_mac(KEY,page))


def fixture(count=5,size=2,challenge=CH,duplicate=False):
    pin,records=history(count,duplicate)
    names=tuple(r.slot(pin.epoch,i) for i in range(1,count+1))
    offsets=range(0,count,size) if count else (0,)
    chunks=[(off,names[off:off+size],records[off:off+size]) for off in offsets]
    content=tuple(p.page_content_hash(index,off,slots,rs)
                  for index,(off,slots,rs) in enumerate(chunks))
    census=r.Census(r.SCOPE,pin.epoch,r.READER,challenge,101,True,None,names,records,'')
    cmac=r.census_mac(KEY,census)
    m=sign_manifest(p.Manifest(r.SCOPE,r.READER,pin.epoch,challenge,p.query_sha256(pin,challenge,size),
              POLICY,pin.head_sha256,count,sum(map(len,records)),size,101,content,cmac,''))
    return pin,m,pages_for(m,chunks),census


def pages_for(m,chunks):
    snapshot=p.snapshot_id(m)
    pages=[]
    for i,(off,slots,rs) in enumerate(chunks):
        last=i==len(chunks)-1
        current=None if i==0 else p.cursor_for(snapshot,i,off)
        nxt=None if last else p.cursor_for(snapshot,i+1,off+len(rs))
        pages.append(sign_page(p.Page(snapshot,i,off,current,nxt,last,slots,rs,'')))
    return pages


def reviewer(pin,m,**changes):
    args=dict(retained_pin=pin,reader_fixture_key=KEY,expected_challenge=CH,
              expected_page_size=m.page_size,before=BEFORE,after=AFTER,timeout_seconds=1.5)
    args.update(changes)
    return p.SnapshotReview(m,**args)


class PaginationTests(unittest.TestCase):
    def setUp(self):
        self.pin,self.m,self.pages,self.census=fixture()

    def assert_held(self,v):
        with self.assertRaisesRegex(r.Rejected,'pagination_already_held'):
            v.finish()

    def test_exact_three_pages_complete_held_without_network(self):
        with patch('socket.socket',side_effect=AssertionError('no network')):
            v=reviewer(self.pin,self.m)
            for page in self.pages:v.accept(page)
            result=v.finish()
        self.assertEqual((result['pages'],result['sequence'],result['decoded_bytes']),
                         (3,5,self.m.total_bytes))
        self.assertTrue(result['successor_held'])
        self.assertTrue(all(result[k] is False for k in r.FLAGS))
        self.assert_held(v)

    def test_empty_genesis_requires_signed_terminal_page(self):
        pin,m,pages,_=fixture(0)
        v=reviewer(pin,m)
        v.accept(pages[0])
        self.assertEqual(v.finish()['sequence'],0)
        v=reviewer(pin,m)
        with self.assertRaisesRegex(r.Rejected,'pagination_incomplete'):
            v.finish()
        self.assert_held(v)

    def test_maximum_eight_pages_128_records(self):
        pin,m,pages,_=fixture(128,16)
        v=reviewer(pin,m)
        for page in pages:v.accept(page)
        self.assertEqual(v.finish()['sequence'],128)

    def test_missing_page_and_early_finish_sticky(self):
        v=reviewer(self.pin,self.m)
        v.accept(self.pages[0])
        with self.assertRaisesRegex(r.Rejected,'pagination_incomplete'):
            v.finish()
        with self.assertRaisesRegex(r.Rejected,'pagination_already_held'):
            v.accept(self.pages[1])

    def test_duplicate_reordered_or_skipped_page_sticky(self):
        for index in (0,2):
            v=reviewer(self.pin,self.m)
            v.accept(self.pages[0])
            with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
                v.accept(self.pages[index])
            self.assert_held(v)

    def test_extra_page_after_terminal_stops(self):
        v=reviewer(self.pin,self.m)
        for page in self.pages:v.accept(page)
        with self.assertRaisesRegex(r.Rejected,'pagination_extra_page'):
            v.accept(self.pages[-1])
        self.assert_held(v)

    def test_modified_cursor_offset_and_completion_even_signed(self):
        for changes in ({'cursor':'d'*64},{'offset':1},{'next_cursor':'d'*64},
                        {'complete':True},{'next_cursor':None}):
            v=reviewer(self.pin,self.m)
            with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
                v.accept(sign_page(self.pages[0],**changes))
            self.assert_held(v)

    def test_terminal_wrong_cursor_or_completion(self):
        for changes in ({'next_cursor':'d'*64},{'complete':False}):
            v=reviewer(self.pin,self.m)
            for page in self.pages[:-1]:v.accept(page)
            with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
                v.accept(sign_page(self.pages[-1],**changes))
            self.assert_held(v)

    def test_valid_mac_mixed_snapshot_and_changed_head(self):
        other_pin,other_m,other_pages,_=fixture(6)
        v=reviewer(self.pin,self.m)
        v.accept(self.pages[0])
        with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
            v.accept(other_pages[1])
        self.assert_held(v)
        with self.assertRaisesRegex(r.Rejected,'manifest_binding'):
            reviewer(self.pin,other_m)

    def test_stale_challenge_manifest_and_mixed_page(self):
        _,m,pages,_=fixture(challenge='b'*32)
        with self.assertRaisesRegex(r.Rejected,'manifest_binding'):
            reviewer(self.pin,m)
        v=reviewer(self.pin,self.m)
        with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
            v.accept(pages[0])
        self.assert_held(v)

    def test_changed_page_content_even_signed_race(self):
        v=reviewer(self.pin,self.m)
        v.accept(self.pages[0])
        mutated=sign_page(self.pages[1],records=(b'new committed content',self.pages[1].records[1]))
        with self.assertRaisesRegex(r.Rejected,'page_snapshot_content'):
            v.accept(mutated)
        self.assert_held(v)

    def test_wrong_slots_gap_duplicate_even_signed(self):
        for names in ((r.slot(1,1),r.slot(1,1)),(r.slot(1,1),r.slot(1,3)),('foreign',r.slot(1,2))):
            v=reviewer(self.pin,self.m)
            with self.assertRaisesRegex(r.Rejected,'page_slot_coverage'):
                v.accept(sign_page(self.pages[0],slots=names))
            self.assert_held(v)

    def test_wrong_page_length_even_signed(self):
        v=reviewer(self.pin,self.m)
        with self.assertRaisesRegex(r.Rejected,'page_binding_coverage'):
            v.accept(sign_page(self.pages[0],slots=self.pages[0].slots[:1],records=self.pages[0].records[:1]))
        self.assert_held(v)

    def test_bad_manifest_mac_and_page_mac(self):
        with self.assertRaisesRegex(r.Rejected,'manifest_mac'):
            reviewer(self.pin,dataclasses.replace(self.m,mac='0'*64))
        v=reviewer(self.pin,self.m)
        with self.assertRaisesRegex(r.Rejected,'page_mac'):
            v.accept(dataclasses.replace(self.pages[0],mac='0'*64))
        self.assert_held(v)

    def test_signed_manifest_wrong_scope_reader_epoch_policy_time_query(self):
        for changes in ({'scope':'foreign'},{'reader':'foreign'},{'epoch':2},{'policy_sha256':'c'*64},
                        {'query_sha256':'d'*64},{'observed_at':99},{'observed_at':103}):
            with self.assertRaisesRegex(r.Rejected,'manifest_binding'):
                reviewer(self.pin,sign_manifest(self.m,**changes))
        with self.assertRaisesRegex(r.Rejected,'manifest_binding'):
            reviewer(self.pin,self.m,expected_page_size=3)

    def test_count_total_and_page_budget(self):
        for changes in ({'count':129},{'total_bytes':r.MAX_CENSUS_BYTES+1},
                        {'page_hashes':('a'*64,)*9},{'page_size':17},{'page_hashes':self.m.page_hashes[:2]}):
            with self.assertRaises(r.Rejected):
                sign_manifest(self.m,**changes)
        with self.assertRaisesRegex(r.Rejected,'page_shape_capacity'):
            p.page_content_hash(0,0,('s',)*17,(b'x',)*17)
        with self.assertRaisesRegex(r.Rejected,'page_shape_capacity'):
            p.page_content_hash(0,0,('s',),(b'x'*(r.MAX_RECORD_BYTES+1),))

    def test_aggregate_bytes_declared_under_and_over(self):
        chunks=[(x.offset,x.slots,x.records) for x in self.pages]
        for delta in (-1,1):
            m=sign_manifest(self.m,total_bytes=self.m.total_bytes+delta)
            pages=pages_for(m,chunks)
            v=reviewer(self.pin,m)
            with self.assertRaisesRegex(r.Rejected,'pagination_byte_budget|pagination_incomplete'):
                for page in pages:v.accept(page)
                v.finish()
            self.assert_held(v)

    def test_manifest_census_mac_not_reissued(self):
        m=sign_manifest(self.m,census_mac='0'*64)
        pages=pages_for(m,[(x.offset,x.slots,x.records) for x in self.pages])
        v=reviewer(self.pin,m)
        for page in pages:v.accept(page)
        with self.assertRaisesRegex(r.Rejected,'census_mac'):
            v.finish()
        self.assert_held(v)

    def test_full_chain_duplicate_consumption_still_rejected(self):
        pin,m,pages,_=fixture(3,2,duplicate=True)
        v=reviewer(pin,m)
        for page in pages:v.accept(page)
        with self.assertRaisesRegex(r.Rejected,'census_duplicate_consumption'):
            v.finish()
        self.assert_held(v)

    def test_one_monotonic_budget_across_pages_and_finish(self):
        now=[10.0]
        with patch.object(p.time,'monotonic',side_effect=lambda:now[0]):
            v=reviewer(self.pin,self.m,timeout_seconds=1)
            now[0]=10.9
            v.accept(self.pages[0])
            now[0]=11.0
            with self.assertRaisesRegex(r.Rejected,'pagination_deadline_hold'):
                v.accept(self.pages[1])
            self.assert_held(v)
            now[0]=20.0
            v=reviewer(self.pin,self.m,timeout_seconds=1)
            for page in self.pages:v.accept(page)
            now[0]=21.0
            with self.assertRaisesRegex(r.Rejected,'pagination_deadline_hold'):
                v.finish()
            self.assert_held(v)

    def test_invalid_budget_and_observation_intervals(self):
        for timeout in (0,True,float('nan'),float('inf'),2.1):
            with self.assertRaisesRegex(r.Rejected,'pagination_timeout'):
                reviewer(self.pin,self.m,timeout_seconds=timeout)
        with self.assertRaisesRegex(r.Rejected,'pagination_clock'):
            reviewer(self.pin,self.m,before=AFTER,after=BEFORE)

    def test_existing_wire_continuation_gate_not_relaxed(self):
        c=dataclasses.replace(self.census,complete=False,continuation='next')
        c=dataclasses.replace(c,mac=r.census_mac(KEY,c))
        with self.assertRaisesRegex(r.Rejected,'wire_incomplete'):
            wire.decode_page(wire.encode_page(c),reader_fixture_key=KEY,
                             expected_epoch=1,expected_challenge=CH)

    def test_recreated_reviewer_same_fixture_can_replay_inert_review(self):
        # No durable challenge/consumption registry or true freshness authority.
        for _ in range(2):
            v=reviewer(self.pin,self.m)
            for page in self.pages:v.accept(page)
            self.assertTrue(v.finish()['successor_held'])


if __name__ == '__main__':
    unittest.main()
