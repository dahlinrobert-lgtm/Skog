"""Offline typed snapshot-pagination rehearsal; not an Azure listing adapter.

An authenticated immutable manifest is an explicit fixture assumption. No
network, wire decoding, callbacks, persistence, dispatch or production clock.
The existing single-page wire gate is not changed. Local monotonic budget is
checked across calls; it cannot cancel an external producer or CPU work.
"""
from dataclasses import dataclass
import hmac
import math
import threading
import time

from scripts import rewetting_pilot_remote_custody_rehearsal as custody

MAX_PAGES = 8
MAX_PAGE_RECORDS = 16
MAX_SECONDS = 2.0
MANIFEST_DOMAIN = b'PM027-SNAPSHOT-MANIFEST-FIXTURE-V1\0'
PAGE_DOMAIN = b'PM027-SNAPSHOT-PAGE-FIXTURE-V1\0'


def require(ok, reason):
    custody.require(ok, reason)


def _key(key):
    require(type(key) is bytes and len(key) == 32, 'pagination_key')


def query_sha256(pin, challenge, page_size):
    require(type(pin) is custody.Pin, 'pagination_pin')
    pin.validate()
    require(custody.hex_value(challenge, 32) and custody.integer(page_size, 1, MAX_PAGE_RECORDS),
            'pagination_query')
    return custody.digest(custody.encode({'scope': custody.SCOPE, 'reader': custody.READER,
            'epoch': pin.epoch, 'sequence': pin.sequence, 'head': pin.head_sha256,
            'policy': pin.policy_sha256, 'challenge': challenge, 'page_size': page_size}))


@dataclass(frozen=True)
class Manifest:
    scope: str
    reader: str
    epoch: int
    challenge: str
    query_sha256: str
    policy_sha256: str
    head_sha256: str
    count: int
    total_bytes: int
    page_size: int
    observed_at: int
    page_hashes: tuple[str, ...]
    census_mac: str
    mac: str


@dataclass(frozen=True)
class Page:
    snapshot_id: str
    index: int
    offset: int
    cursor: str | None
    next_cursor: str | None
    complete: bool
    slots: tuple[str, ...]
    records: tuple[bytes, ...]
    mac: str


def _manifest_body(m):
    require(type(m) is Manifest and type(m.scope) is str and len(m.scope) <= 100
            and type(m.reader) is str and len(m.reader) <= 100
            and custody.integer(m.epoch, 1, 2**31-1) and custody.hex_value(m.challenge, 32)
            and all(custody.hex_value(x) for x in (m.query_sha256, m.policy_sha256,
                                                   m.head_sha256, m.census_mac))
            and custody.integer(m.count, 0, custody.MAX_RECORDS)
            and custody.integer(m.total_bytes, 0, custody.MAX_CENSUS_BYTES)
            and custody.integer(m.page_size, 1, MAX_PAGE_RECORDS)
            and custody.integer(m.observed_at, 0, 2**63-1)
            and type(m.page_hashes) is tuple and 1 <= len(m.page_hashes) <= MAX_PAGES
            and all(custody.hex_value(x) for x in m.page_hashes), 'manifest_shape')
    count_pages = max(1, (m.count+m.page_size-1)//m.page_size)
    require(len(m.page_hashes) == count_pages and (m.total_bytes == 0) == (m.count == 0)
            and m.total_bytes >= m.count, 'manifest_coverage')
    return custody.encode({'scope':m.scope, 'reader':m.reader, 'epoch':m.epoch,
            'challenge':m.challenge, 'query_sha256':m.query_sha256,
            'policy_sha256':m.policy_sha256, 'head_sha256':m.head_sha256,
            'count':m.count, 'total_bytes':m.total_bytes, 'page_size':m.page_size,
            'observed_at':m.observed_at, 'page_hashes':m.page_hashes, 'census_mac':m.census_mac})


def manifest_mac(key, manifest):
    _key(key)
    return hmac.digest(key, MANIFEST_DOMAIN+_manifest_body(manifest), 'sha256').hex()


def snapshot_id(manifest):
    return custody.digest(MANIFEST_DOMAIN+_manifest_body(manifest))


def cursor_for(snapshot, index, offset):
    require(custody.hex_value(snapshot) and custody.integer(index, 1, MAX_PAGES-1)
            and custody.integer(offset, 1, custody.MAX_RECORDS-1), 'page_cursor_shape')
    return custody.digest(custody.encode({'snapshot':snapshot,'index':index,'offset':offset}))


def page_content_hash(index, offset, slots, records):
    require(custody.integer(index, 0, MAX_PAGES-1) and custody.integer(offset, 0, custody.MAX_RECORDS)
            and type(slots) is tuple and type(records) is tuple
            and len(slots) == len(records) <= MAX_PAGE_RECORDS
            and all(type(s) is str and len(s) <= 64 for s in slots)
            and all(type(raw) is bytes and 0 < len(raw) <= custody.MAX_RECORD_BYTES for raw in records)
            and sum(map(len, records)) <= custody.MAX_CENSUS_BYTES, 'page_shape_capacity')
    return custody.digest(custody.encode({'index':index,'offset':offset,'slots':slots,
                                         'record_sha256':[custody.digest(raw) for raw in records]}))


def page_mac(key, page):
    _key(key)
    require(type(page) is Page and custody.hex_value(page.snapshot_id)
            and (page.cursor is None or custody.hex_value(page.cursor))
            and (page.next_cursor is None or custody.hex_value(page.next_cursor))
            and type(page.complete) is bool, 'page_shape')
    content = page_content_hash(page.index, page.offset, page.slots, page.records)
    raw = custody.encode({'snapshot_id':page.snapshot_id,'cursor':page.cursor,
                          'next_cursor':page.next_cursor,'complete':page.complete,
                          'content_sha256':content})
    return hmac.digest(key, PAGE_DOMAIN+raw, 'sha256').hex()


class SnapshotReview:
    """One snapshot only. No fetching callbacks; caller supplies typed pages.

    Shared deadline spans constructor, accepts and finish. Invalid page,
    timeout or early finish permanently closes *this instance*.
    """
    def __init__(self, manifest, *, retained_pin, reader_fixture_key, expected_challenge,
                 expected_page_size, before, after, timeout_seconds):
        require(type(timeout_seconds) in (float,int) and 0 < timeout_seconds <= MAX_SECONDS
                and math.isfinite(timeout_seconds), 'pagination_timeout')
        self._deadline = time.monotonic()+timeout_seconds
        self._lock = threading.Lock()
        self._closed = False
        self._slots = []
        self._records = []
        self._bytes = 0
        self._index = 0
        self._cursor = None
        self._key = reader_fixture_key
        self._pin = retained_pin
        self._challenge = expected_challenge
        self._before, self._after = before, after
        self._check_deadline()
        expected_query = query_sha256(retained_pin, expected_challenge, expected_page_size)
        require(type(before) is custody.ClockWindow and type(after) is custody.ClockWindow,
                'pagination_clock')
        before.validate()
        after.validate()
        require(before.high <= after.low, 'pagination_clock')
        expected_mac = manifest_mac(reader_fixture_key, manifest)
        require(custody.hex_value(manifest.mac) and hmac.compare_digest(expected_mac, manifest.mac),
                'manifest_mac')
        require(manifest.scope == custody.SCOPE and manifest.reader == custody.READER
                and manifest.epoch == retained_pin.epoch and manifest.challenge == expected_challenge
                and manifest.query_sha256 == expected_query and manifest.policy_sha256 == retained_pin.policy_sha256
                and manifest.head_sha256 == retained_pin.head_sha256 and manifest.count == retained_pin.sequence
                and manifest.page_size == expected_page_size and before.high <= manifest.observed_at <= after.low,
                'manifest_binding')
        self._manifest = manifest
        self._snapshot = snapshot_id(manifest)
        self._check_deadline()

    def _check_deadline(self):
        require(time.monotonic() < self._deadline, 'pagination_deadline_hold')

    def accept(self, page):
        with self._lock:
            require(not self._closed, 'pagination_already_held')
            try:
                self._accept(page)
            except BaseException:
                self._closed = True
                raise

    def _accept(self, page):
        self._check_deadline()
        m = self._manifest
        require(self._index < len(m.page_hashes), 'pagination_extra_page')
        expected_mac = page_mac(self._key, page)
        require(custody.hex_value(page.mac) and hmac.compare_digest(expected_mac, page.mac), 'page_mac')
        offset = len(self._records)
        terminal = self._index == len(m.page_hashes)-1
        length = min(m.page_size, m.count-offset)
        expected_next = None if terminal else cursor_for(self._snapshot,self._index+1,offset+length)
        require(page.snapshot_id == self._snapshot and page.index == self._index and page.offset == offset
                and page.cursor == self._cursor and page.next_cursor == expected_next
                and page.complete is terminal and len(page.records) == length, 'page_binding_coverage')
        require(page.slots == tuple(custody.slot(m.epoch,n) for n in range(offset+1,offset+length+1)),
                'page_slot_coverage')
        require(page_content_hash(page.index,page.offset,page.slots,page.records) == m.page_hashes[self._index],
                'page_snapshot_content')
        added = sum(map(len,page.records))
        require(self._bytes+added <= m.total_bytes <= custody.MAX_CENSUS_BYTES,
                'pagination_byte_budget')
        self._check_deadline()
        self._slots.extend(page.slots)
        self._records.extend(page.records)
        self._bytes += added
        self._cursor = expected_next
        self._index += 1

    def finish(self):
        with self._lock:
            require(not self._closed, 'pagination_already_held')
            self._closed = True  # successful and failed finish are terminal
            self._check_deadline()
            m = self._manifest
            require(self._index == len(m.page_hashes) and self._cursor is None
                    and len(self._records) == m.count and self._bytes == m.total_bytes,
                    'pagination_incomplete')
            # Reuse the reader's original full-census MAC from the signed manifest.
            # Do NOT issue a new signature based merely on assembled pages.
            census = custody.Census(m.scope,m.epoch,m.reader,m.challenge,m.observed_at,True,None,
                                     tuple(self._slots),tuple(self._records),m.census_mac)
            custody.review_census(census,pin=self._pin,key=self._key,challenge=self._challenge,
                                  before=self._before,after=self._after)
            self._check_deadline()
            return {'schema':'pm027-snapshot-pagination-review-fixture-v1',
                    'status':'fixture_complete_snapshot_held','snapshot_id':self._snapshot,
                    'sequence':m.count,'pages':self._index,'decoded_bytes':self._bytes,
                    'successor_held':True,**dict.fromkeys(custody.FLAGS,False)}
