"""Offline writer ACK and restart-hold rehearsal, never an authorization.

The retained object models a trusted, atomic, independently surviving state
service explicitly assumed by the fixture. It is not durable storage, external
custody, a provider API, cryptographic owner authentication or a live writer.
No callback, network, filesystem, worker or retry. Restart is read/hold only.
"""
from dataclasses import dataclass, asdict
import hmac
import json
import math
import threading
import time

from scripts import rewetting_pilot_remote_custody_rehearsal as custody

MAX_ACK_BYTES = 2048
MAX_SECONDS = 2.0
DOMAIN = b'PM027-WRITER-ACK-FIXTURE-V1\0'
SCHEMA = 'pm027-writer-ack-fixture-v1'


@dataclass(frozen=True)
class Intent:
    pin: custody.Pin
    request: custody.Request
    window: custody.ClockWindow
    pre_challenge: str
    post_challenge: str
    ack_challenge: str
    slot: str
    raw: bytes

    @property
    def sha256(self):
        return custody.digest(custody.encode({
            'scope': custody.SCOPE, 'writer': custody.WRITER, 'pin': asdict(self.pin),
            'request': asdict(self.request), 'window': asdict(self.window),
            'pre_challenge': self.pre_challenge, 'post_challenge': self.post_challenge,
            'ack_challenge': self.ack_challenge, 'slot': self.slot, 'if_none_match': '*',
            'record_sha256': custody.digest(self.raw)}))

    @property
    def successor(self):
        return custody.Pin(self.pin.epoch, self.pin.sequence+1,
                           custody.digest(self.raw), self.pin.policy_sha256)


def require(ok, reason):
    custody.require(ok, reason)


def key_check(key):
    require(type(key) is bytes and len(key) == 32, 'ack_key')


def ack_body(intent, outcome):
    require(type(outcome) is str and outcome in ('created', 'conflict', 'unknown'),
            'ack_outcome')
    return {'schema': SCHEMA, 'scope': custody.SCOPE, 'writer': custody.WRITER,
            'epoch': intent.pin.epoch, 'slot': intent.slot, 'if_none_match': '*',
            'intent_sha256': intent.sha256, 'record_sha256': custody.digest(intent.raw),
            'challenge': intent.ack_challenge, 'outcome': outcome}


def sign_ack_fixture(body, key):
    """Fixture signer only, never called by reviewer to manufacture evidence."""
    key_check(key)
    raw = custody.encode(body)
    require(len(raw) <= MAX_ACK_BYTES, 'ack_size')
    return custody.encode({**body, 'mac': hmac.digest(key, DOMAIN+raw, 'sha256').hex()})


def verify_ack(raw, intent, key):
    key_check(key)
    require(type(raw) is bytes and 0 < len(raw) <= MAX_ACK_BYTES, 'ack_size')
    try:
        obj = json.loads(raw.decode('ascii'))
        require(type(obj) is dict and set(obj) == set(ack_body(intent, 'created')) | {'mac'},
                'ack_shape')
        expected = ack_body(intent, obj['outcome'])
        require(custody.hex_value(obj['mac']), 'ack_mac')
        actual = {k: v for k, v in obj.items() if k != 'mac'}
        require(custody.encode(actual) == custody.encode(expected)
                and raw == custody.encode(obj), 'ack_binding_or_canonical')
        mac = hmac.digest(key, DOMAIN+custody.encode(expected), 'sha256').hex()
        require(hmac.compare_digest(mac, obj['mac']), 'ack_mac')
        # Byte equality also rejects alternate types, duplicate keys and whitespace.
        require(obj['outcome'] == 'created', 'ack_not_created_hold')
    except custody.Rejected:
        raise
    except (ValueError, TypeError, KeyError, RecursionError, UnicodeError):
        raise custody.Rejected('ack_invalid') from None


class RetainedAttempt:
    """One explicit retained fixture slot; no reset, renew, repair or retry.

    All method transitions serialized under one lock. A new review instance must
    share this same retained object; constructing a fresh object is NOT recovery.
    begin returns a write intent only after retaining it. No actual write occurs.
    """
    def __init__(self, retained_pin, *, reader_key, writer_key, timeout_seconds):
        require(type(retained_pin) is custody.Pin, 'ack_pin')
        retained_pin.validate()
        key_check(reader_key)
        key_check(writer_key)
        require(reader_key != writer_key, 'ack_key_separation')
        require(type(timeout_seconds) in (int, float)
                and 0 < timeout_seconds <= MAX_SECONDS and math.isfinite(timeout_seconds),
                'ack_timeout')
        self._pin = retained_pin
        self._reader_key, self._writer_key = reader_key, writer_key
        self._timeout = timeout_seconds
        self._lock = threading.Lock()
        self._state = 'unused'
        self._intent = None
        self._pre = None
        self._deadline = None
        self._start_window = None
        self._fixture_worker_claimed = False

    def _check(self):
        require(time.monotonic() < self._deadline, 'ack_deadline_hold')

    def _receipt(self):
        return {'schema': 'pm027-retained-ack-review-fixture-v1',
                'status': self._state, 'intent_sha256': (
                    self._intent.sha256 if self._intent else None),
                'expected_successor_sha256': (
                    self._intent.successor.head_sha256 if self._intent else None),
                'attempt_consumed': self._state != 'unused',
                'successor_held': True, 'retry_allowed': False,
                'fixture_exact_readback': self._state == 'confirmed_held',
                **dict.fromkeys(custody.FLAGS, False)}

    def begin(self, req, *, pre, pre_challenge, ack_challenge, post_challenge,
              before, after, window):
        with self._lock:
            require(self._state == 'unused', 'ack_attempt_already_held')
            self._state = 'unknown_held'
            self._deadline = time.monotonic()+self._timeout
            self._check()
            pin = self._pin
            require(type(req) is custody.Request, 'ack_request')
            req.validate()
            require(pin.sequence < custody.MAX_RECORDS and req.epoch == pin.epoch
                    and req.policy_sha256 == pin.policy_sha256, 'ack_request_scope')
            challenges = (pre_challenge, ack_challenge, post_challenge)
            require(all(custody.hex_value(c, 32) for c in challenges)
                    and len(set(challenges)) == 3, 'ack_challenge')
            for w in (before, after, window):
                require(type(w) is custody.ClockWindow, 'ack_clock')
                w.validate()
            require(req.not_before <= before.low and before.high <= after.low
                    and after.high <= window.low and window.high < req.expires_at
                    and window.high-before.low <= custody.MAX_FIXTURE_SECONDS, 'ack_clock')
            used = custody.review_census(pre, pin=pin, key=self._reader_key,
                                        challenge=pre_challenge, before=before, after=after)
            require(not any(v in seen for v, seen in zip(req.consumed(), used)), 'ack_replay')
            raw = custody.record(pin, req, window)
            require(len(raw) <= custody.MAX_RECORD_BYTES and
                    sum(map(len, pre.records))+len(raw) <= custody.MAX_CENSUS_BYTES,
                    'ack_capacity')
            intent = Intent(pin, req, window, pre_challenge, post_challenge,
                            ack_challenge, custody.slot(pin.epoch, pin.sequence+1), raw)
            self._check()
            # Retain exact intent before returning even one write envelope.
            self._intent, self._pre = intent, pre
            self._start_window = before
            self._state = 'intent_retained'
            return intent

    def accept_ack(self, raw):
        with self._lock:
            if self._state != 'intent_retained':
                if self._state != 'confirmed_held':
                    self._state = 'unknown_held'
                raise custody.Rejected('ack_attempt_already_held')
            # Any exception, negative, malformed or late ACK burns the attempt.
            self._state = 'unknown_held'
            self._check()
            verify_ack(raw, self._intent, self._writer_key)
            self._check()
            self._state = 'ack_matched_held'
            return self._receipt()

    def confirm(self, post, *, before, after):
        with self._lock:
            if self._state != 'ack_matched_held':
                if self._state != 'confirmed_held':
                    self._state = 'unknown_held'
                raise custody.Rejected('ack_attempt_already_held')
            self._state = 'unknown_held'
            self._check()
            i = self._intent
            for w in (before, after):
                require(type(w) is custody.ClockWindow, 'ack_clock')
                w.validate()
            require(i.window.high <= before.low and before.high <= after.low
                    and after.high < i.request.expires_at
                    and after.high-self._start_window.low <= custody.MAX_FIXTURE_SECONDS, 'ack_clock')
            custody.review_census(post, pin=i.successor, key=self._reader_key,
                                  challenge=i.post_challenge, before=before, after=after)
            require(post.records == self._pre.records+(i.raw,) and
                    post.slots == self._pre.slots+(i.slot,), 'ack_readback_not_exact')
            self._check()
            self._state = 'confirmed_held'
            return self._receipt()

    def restart_hold(self):
        """Conservative retained restart, never returns an envelope or permits retry."""
        with self._lock:
            if self._state != 'confirmed_held':
                self._state = 'unknown_held'
            return self._receipt()
