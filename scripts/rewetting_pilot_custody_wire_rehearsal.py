"""Bounded *offline* custody census wire rehearsal over an owned POSIX pipe.

No network/SDK, provider, subprocess, actual key or real approval. A local
monotonic I/O deadline is not a trusted approval clock. Reject pagination;
this module is not a live reader or a process-supervision implementation.
"""
import base64
import binascii
import hmac
import json
import math
import os
import selectors
import stat
import time

from scripts import rewetting_pilot_remote_custody_rehearsal as custody

MAX_WIRE_BYTES = 768 * 1024
MAX_IO_SECONDS = 2.0
HEADER_BYTES = 4
WIRE_SCHEMA = 'pm027-custody-census-wire-fixture-v1'
FIELDS = {'schema', 'scope', 'epoch', 'reader', 'challenge', 'observed_at',
          'complete', 'continuation', 'slots', 'records_b64', 'mac'}
MAX_ENCODED_RECORD = 4 * ((custody.MAX_RECORD_BYTES + 2) // 3)


def require(ok, reason):
    custody.require(ok, reason)


def encode_page(page):
    """Fixture serializer; the caller must supply a signed test Census."""
    require(type(page) is custody.Census, 'wire_shape')
    # Validate bounded lengths before encoding any record.
    require(type(page.records) is tuple and len(page.records) <= custody.MAX_RECORDS
            and all(type(raw) is bytes and 0 < len(raw) <= custody.MAX_RECORD_BYTES
                    for raw in page.records)
            and sum(map(len, page.records)) <= custody.MAX_CENSUS_BYTES, 'wire_record_capacity')
    require(type(page.slots) is tuple and len(page.slots) == len(page.records)
            and all(type(name) is str and len(name) <= 64 for name in page.slots), 'wire_shape')
    require(type(page.scope) is str and len(page.scope) <= 100
            and type(page.reader) is str and len(page.reader) <= 100
            and custody.hex_value(page.challenge, 32) and custody.hex_value(page.mac)
            and custody.integer(page.epoch, 1, 2**31-1)
            and custody.integer(page.observed_at, 0, 2**63-1)
            and type(page.complete) is bool and (page.continuation is None or
                (type(page.continuation) is str and len(page.continuation) <= 128)), 'wire_shape')
    raw = custody.encode({'schema': WIRE_SCHEMA, 'scope': page.scope, 'epoch': page.epoch,
                          'reader': page.reader, 'challenge': page.challenge,
                          'observed_at': page.observed_at, 'complete': page.complete,
                          'continuation': page.continuation, 'slots': page.slots,
                          'records_b64': [base64.b64encode(x).decode('ascii') for x in page.records],
                          'mac': page.mac})
    require(0 < len(raw) <= MAX_WIRE_BYTES, 'wire_size')
    return raw


def decode_page(raw, *, reader_fixture_key, expected_epoch, expected_challenge):
    """Decode only canonical bounded bytes, and reject partial/foreign census.

    This is only the wire boundary. RemoteCustodyReview still validates the
    independently supplied pin, complete record chain and observation windows.
    """
    require(type(raw) is bytes and 0 < len(raw) <= MAX_WIRE_BYTES, 'wire_size')
    require(custody.integer(expected_epoch, 1, 2**31-1)
            and custody.hex_value(expected_challenge, 32), 'wire_expectation')
    try:
        obj = json.loads(raw.decode('ascii'))
        require(type(obj) is dict and set(obj) == FIELDS and obj['schema'] == WIRE_SCHEMA,
                'wire_shape')
        require(type(obj['slots']) is list and type(obj['records_b64']) is list
                and len(obj['slots']) == len(obj['records_b64']) <= custody.MAX_RECORDS
                and all(type(s) is str and len(s) <= 64 for s in obj['slots']), 'wire_shape')
        records = []
        total = 0
        for encoded in obj['records_b64']:
            require(type(encoded) is str and 0 < len(encoded) <= MAX_ENCODED_RECORD,
                    'wire_record_capacity')
            record = base64.b64decode(encoded, validate=True)
            require(0 < len(record) <= custody.MAX_RECORD_BYTES, 'wire_record_capacity')
            total += len(record)
            require(total <= custody.MAX_CENSUS_BYTES, 'wire_record_capacity')
            records.append(record)
        page = custody.Census(obj['scope'], obj['epoch'], obj['reader'], obj['challenge'],
                              obj['observed_at'], obj['complete'], obj['continuation'],
                              tuple(obj['slots']), tuple(records), obj['mac'])
        # census_mac validates exact types/caps before authenticating the bytes.
        expected = custody.census_mac(reader_fixture_key, page)
        require(custody.hex_value(page.mac) and hmac.compare_digest(expected, page.mac), 'wire_mac')
        require(raw == encode_page(page), 'wire_noncanonical')  # duplicate keys, alternate encoding, whitespace
        require(page.scope == custody.SCOPE and page.reader == custody.READER
                and page.epoch == expected_epoch and page.challenge == expected_challenge, 'wire_binding')
        require(page.complete is True and page.continuation is None, 'wire_incomplete')
        return page
    except custody.Rejected:
        raise
    except (ValueError, TypeError, KeyError, RecursionError, UnicodeError, binascii.Error):
        raise custody.Rejected('wire_invalid') from None


def frame(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_WIRE_BYTES, 'wire_size')
    return len(raw).to_bytes(HEADER_BYTES, 'big') + raw


def _remaining(deadline):
    left = deadline - time.monotonic()
    require(left > 0, 'wire_deadline_hold')
    return left


def _read_frame(fd, deadline, *, max_bytes=MAX_WIRE_BYTES):
    """Nonblocking read; one deadline across header, body and mandatory EOF."""
    os.set_blocking(fd, False)
    with selectors.DefaultSelector() as sel:
        sel.register(fd, selectors.EVENT_READ)

        def read_some(size):
            while True:
                left = _remaining(deadline)
                if not sel.select(left):
                    raise custody.Rejected('wire_deadline_hold')
                _remaining(deadline)
                try:
                    data = os.read(fd, size)
                except BlockingIOError:
                    continue
                _remaining(deadline)
                return data

        def exact(size):
            data = bytearray()
            while len(data) < size:
                chunk = read_some(min(size-len(data), 65536))
                require(bool(chunk), 'wire_truncated')
                data.extend(chunk)
            return bytes(data)

        n = int.from_bytes(exact(HEADER_BYTES), 'big')
        require(0 < n <= max_bytes <= MAX_WIRE_BYTES, 'wire_size')
        raw = exact(n)
        require(read_some(1) == b'', 'wire_extra_bytes')
        return raw


def read_census_pipe(fd, *, timeout_seconds, reader_fixture_key, expected_epoch,
                     expected_challenge):
    """Read exactly one frame then EOF from an exclusively owned POSIX read FD.

    Once accepted as a FIFO the descriptor is consumed and closed even on
    failure. Caller must not share/duplicate it or reuse it during this call.
    No arbitrary blocking callback is run; producer supervision is external.
    Non-FIFO or invalid FD is rejected without taking ownership.
    """
    require(os.name == 'posix' and type(fd) is int and fd >= 0, 'wire_pipe_required')
    try:
        require(stat.S_ISFIFO(os.fstat(fd).st_mode), 'wire_pipe_required')
    except OSError:
        raise custody.Rejected('wire_pipe_required') from None
    try:
        require(type(timeout_seconds) in (int, float) and math.isfinite(timeout_seconds)
                and 0 < timeout_seconds <= MAX_IO_SECONDS, 'wire_timeout_invalid')
        deadline = time.monotonic() + timeout_seconds
        raw = _read_frame(fd, deadline)
        _remaining(deadline)
        page = decode_page(raw, reader_fixture_key=reader_fixture_key, expected_epoch=expected_epoch,
                           expected_challenge=expected_challenge)
        _remaining(deadline)  # parsing is byte-bounded, but not asynchronously interrupted
        return page
    except custody.Rejected:
        raise
    except (OSError, ValueError, OverflowError):
        raise custody.Rejected('wire_io_unknown_hold') from None
    finally:
        os.close(fd)
