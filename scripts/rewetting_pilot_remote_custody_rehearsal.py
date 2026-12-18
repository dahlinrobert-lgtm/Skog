"""Offline injected custody protocol rehearsal, never an authorization.

No network/SDK, filesystem, real keys or real clock. A signed fixture census,
externally retained fixture pin and atomic create are explicit assumptions.
One epoch only; no recovery, fallback, retry or dispatch.
"""
from dataclasses import dataclass, asdict
import hashlib
import hmac
import json
import re
import threading

SCOPE = 'pm027-rewetting-remote-custody-fixture-v1'
REPOSITORY = 'dahlinrobert-lgtm/Skog'
WRITER = 'fixture-id-w'
READER = 'fixture-id-r'
MAX_RECORD_BYTES = 64 * 1024
MAX_RECORDS = 128
MAX_CENSUS_BYTES = 512 * 1024
MAX_FIXTURE_SECONDS = 30
ZERO = '0' * 64
FLAGS = ('execution_allowed', 'source_contact_authorized', 'publication_allowed',
         'independent_custody_verified', 'authoritative_ledger_verified',
         'trusted_clock_verified', 'owner_authenticated', 'requester_authenticated',
         'provider_selected', 'provisioning_authorized', 'live_enabled')


class Rejected(ValueError):
    """Fixed fixture diagnostic, never raw transport error."""


def require(ok, reason):
    if not ok:
        raise Rejected(reason)


def hex_value(x, n=64):
    return type(x) is str and re.fullmatch('[0-9a-f]{%d}' % n, x) is not None


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Request:
    epoch: int
    request_sha256: str
    plan_sha256: str
    revision: str
    run_id: str
    attempt: int
    nonce: str
    approval_id: str
    policy_sha256: str
    event_head_sha256: str
    repository: str
    not_before: int
    expires_at: int
    retain_until: int

    def validate(self):
        require(integer(self.epoch, 1, 2**31-1) and type(self.attempt) is int
                and self.attempt == 1, 'request_epoch_attempt')
        require(all(hex_value(x) for x in (self.request_sha256, self.plan_sha256,
                                           self.policy_sha256, self.event_head_sha256)) and hex_value(self.revision, 40)
                and type(self.repository) is str and self.repository == REPOSITORY
                and hex_value(self.nonce, 32) and hex_value(self.approval_id, 32)
                and type(self.run_id) is str and re.fullmatch('[1-9][0-9]{0,19}', self.run_id),
                'request_binding')
        require(all(integer(x, 0, 2**63-1) for x in (self.not_before, self.expires_at,
                                                      self.retain_until))
                and self.not_before < self.expires_at < self.retain_until, 'request_window')

    def consumed(self):
        return (self.request_sha256, self.plan_sha256, self.run_id, self.nonce, self.approval_id)


@dataclass(frozen=True)
class Pin:
    epoch: int
    sequence: int
    head_sha256: str
    policy_sha256: str

    def validate(self):
        require(integer(self.epoch, 1, 2**31-1) and integer(self.sequence, 0, MAX_RECORDS)
                and hex_value(self.head_sha256) and hex_value(self.policy_sha256)
                and ((self.sequence == 0) == (self.head_sha256 == ZERO)), 'pin_invalid')


@dataclass(frozen=True)
class ClockWindow:
    low: int
    high: int

    def validate(self):
        require(integer(self.low, 0, 2**63-1) and integer(self.high, self.low, 2**63-1)
                and self.high-self.low <= 2, 'clock_invalid')


@dataclass(frozen=True)
class Census:
    scope: str
    epoch: int
    reader: str
    challenge: str
    observed_at: int
    complete: bool
    continuation: str | None
    slots: tuple[str, ...]
    records: tuple[bytes, ...]
    mac: str


def slot(epoch, sequence):
    require(integer(epoch, 1, 2**31-1) and integer(sequence, 1, MAX_RECORDS), 'slot_invalid')
    return f'epoch-{epoch:010d}/slot-{sequence:06d}.json'


def census_mac(key, page):
    require(type(key) is bytes and len(key) == 32, 'fixture_key_invalid')
    require(type(page) is Census and type(page.slots) is tuple and type(page.records) is tuple
            and len(page.slots) == len(page.records) <= MAX_RECORDS and
            all(type(s) is str and len(s) <= 64 for s in page.slots)
            and all(type(r) is bytes and 0 < len(r) <= MAX_RECORD_BYTES for r in page.records)
            and sum(map(len, page.records)) <= MAX_CENSUS_BYTES, 'census_capacity')
    require(type(page.scope) is str and len(page.scope) <= 100 and type(page.reader) is str
            and len(page.reader) <= 100 and hex_value(page.challenge, 32)
            and integer(page.epoch, 1, 2**31-1) and integer(page.observed_at, 0, 2**63-1)
            and type(page.complete) is bool and (page.continuation is None or
                (type(page.continuation) is str and len(page.continuation) <= 128)), 'census_shape')
    body = encode({'scope': page.scope, 'epoch': page.epoch, 'reader': page.reader,
                   'challenge': page.challenge, 'observed_at': page.observed_at,
                   'complete': page.complete, 'continuation': page.continuation,
                   'slots': page.slots, 'record_sha256': [digest(r) for r in page.records]})
    return hmac.digest(key, b'PM027-REMOTE-CENSUS-FIXTURE-V1\0'+body, 'sha256').hex()


def record(pin, request, window):
    return encode({'scope': SCOPE, 'schema': 'pm027-remote-slot-fixture-v1',
                   'epoch': pin.epoch, 'sequence': pin.sequence+1,
                   'predecessor_sha256': pin.head_sha256, 'request': asdict(request),
                   'intent_window': asdict(window), 'reserved_and_consumed': True,
                   'successor_held': True, **dict.fromkeys(FLAGS, False)})


def parse_record(raw, pin, now):
    try:
        obj = json.loads(raw)
        req = Request(**obj['request'])
        window = ClockWindow(**obj['intent_window'])
        req.validate()
        window.validate()
        require(req.epoch == pin.epoch and req.policy_sha256 == pin.policy_sha256 and
                req.not_before <= window.low <= window.high < req.expires_at and
                window.high <= now.low and now.high < req.retain_until, 'record_window_scope')
        require(raw == record(pin, req, window), 'record_noncanonical')
        return req, window
    except (ValueError, TypeError, KeyError, RecursionError, UnicodeError) as exc:
        if isinstance(exc, Rejected):
            raise
        raise Rejected('record_invalid') from None


def review_census(page, *, pin, key, challenge, before, after):
    require(type(page) is Census, 'census_missing')
    require(hex_value(page.mac) and hmac.compare_digest(census_mac(key, page), page.mac), 'census_mac')
    require(page.scope == SCOPE and page.reader == READER and page.epoch == pin.epoch
            and page.challenge == challenge and before.high <= page.observed_at <= after.low,
            'census_binding')
    require(page.complete is True and page.continuation is None, 'census_incomplete')
    require(len(page.records) == pin.sequence, 'census_head_mismatch')
    prior = Pin(pin.epoch, 0, ZERO, pin.policy_sha256)
    used = tuple(set() for _ in range(5))
    last_high = 0
    for n, (name, raw) in enumerate(zip(page.slots, page.records), 1):
        require(name == slot(pin.epoch, n), 'census_slot_order')
        req, window = parse_record(raw, prior, after)
        require(last_high <= window.low, 'record_time_order')
        last_high = window.high
        for seen, value in zip(used, req.consumed()):
            require(value not in seen, 'census_duplicate_consumption')
            seen.add(value)
        prior = Pin(pin.epoch, n, digest(raw), pin.policy_sha256)
    require(prior == pin, 'census_head_mismatch')
    return used


class RemoteCustodyReview:
    """Injected reader(scope, epoch, challenge), writer(scope, slot, raw, if_none_match).

    Reader returns signed Census; writer returns exact literal 'created'.
    Any other result or raised exception is sticky hold; no retry or repair.
    Caller must supply a separately retained pin; never inferred from listing.
    """
    def __init__(self, retained_pin, *, reader, writer, clock, reader_fixture_key):
        require(type(retained_pin) is Pin, 'pin_missing')
        retained_pin.validate()
        require(type(reader_fixture_key) is bytes and len(reader_fixture_key) == 32,
                'fixture_key_invalid')
        self._pin = retained_pin
        self._reader, self._writer, self._clock = reader, writer, clock
        self._key = reader_fixture_key
        self._used = False
        self._lock = threading.Lock()

    def review_once(self, request, *, before_challenge, after_challenge):
        with self._lock:
            require(not self._used, 'review_already_held')
            self._used = True  # sticky even when validation or transport fails
            try:
                return self._review(request, before_challenge, after_challenge)
            except Rejected:
                raise
            except Exception:
                raise Rejected('transport_or_clock_unknown_hold') from None

    def _review(self, req, c1, c2):
        require(type(req) is Request, 'request_invalid')
        req.validate()
        pin = self._pin
        require(req.epoch == pin.epoch and req.policy_sha256 == pin.policy_sha256,
                'request_scope_policy')
        require(hex_value(c1, 32) and hex_value(c2, 32) and c1 != c2, 'challenge_invalid')
        require(pin.sequence < MAX_RECORDS, 'census_capacity')
        last = None
        first = None

        def tick():
            nonlocal last, first
            w = self._clock()
            require(type(w) is ClockWindow, 'clock_invalid')
            w.validate()
            require(last is None or last.high <= w.low, 'clock_regression')
            first = w.low if first is None else first
            require(req.not_before <= w.low and w.high < req.expires_at
                    and w.high < req.retain_until and w.high-first <= MAX_FIXTURE_SECONDS,
                    'clock_expired_or_budget')
            last = w
            return w

        start = tick()
        pre = self._reader(SCOPE, pin.epoch, c1)
        end = tick()
        used = review_census(pre, pin=pin, key=self._key, challenge=c1, before=start, after=end)
        require(not any(value in seen for value, seen in zip(req.consumed(), used)), 'replay_held')
        intent = tick()
        raw = record(pin, req, intent)
        require(len(raw) <= MAX_RECORD_BYTES and sum(map(len, pre.records))+len(raw) <= MAX_CENSUS_BYTES,
                'census_capacity')
        ack = self._writer(SCOPE, slot(pin.epoch, pin.sequence+1), raw, '*')
        require(type(ack) is str and ack == 'created', 'create_unknown_or_conflict_hold')
        tick()
        successor = Pin(pin.epoch, pin.sequence+1, digest(raw), pin.policy_sha256)
        start = tick()
        post = self._reader(SCOPE, pin.epoch, c2)
        end = tick()
        review_census(post, pin=successor, key=self._key, challenge=c2, before=start, after=end)
        require(post.records == pre.records+(raw,) and post.slots == pre.slots+(slot(pin.epoch, successor.sequence),),
                'readback_not_exact')
        return {'schema': 'pm027-remote-custody-review-fixture-v1', 'status': 'fixture_committed_held',
                'epoch': successor.epoch, 'sequence': successor.sequence,
                'head_sha256': successor.head_sha256, 'policy_sha256': successor.policy_sha256,
                'fixture_reservation_consumed': True, 'successor_held': True,
                **dict.fromkeys(FLAGS, False)}
