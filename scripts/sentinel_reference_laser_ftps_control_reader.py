"""Bounded FTP control reply parser/stream reader; no connection creation.

Only accepts an already supplied recv/settimeout stream and monotonic clock.
The future owner adapter must enforce peer/TLS, hard process deadline, cleanup
and one-shot custody separately. CLI never connects.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import math
import re
import time

MAX_LINE = 512
MAX_LINES = 32
MAX_REPLY = 8192
MAX_SESSION = 65536
MAX_REPLIES = 11  # Greeting, nine command replies, MLSD completion.
MAX_READS = 64
MAX_LISTING_BYTES = 65536
MAX_DATA_READS = 64
DEADLINE_SECONDS = 10
HEADER = re.compile(rb"[1-5][0-9]{2}[ -]")
EPSV = re.compile(rb"[^()]*\(\|\|\|([1-9][0-9]{0,4})\|\)\.?")

class Stop(ValueError):
    """Fixed local reason only; do not emit response text."""


def _epsv(body):
    # Deliberately only canonical pipe syntax, no advertised address.
    match = EPSV.fullmatch(body)
    if match is None:
        raise Stop("epsv_shape")
    port = int(match.group(1))
    if not 1024 <= port <= 65535:
        raise Stop("epsv_port")
    return port


def _parse(raw):
    """Return (numeric code, EPSV port or None), or None if incomplete."""
    if type(raw) is not bytes or len(raw) > MAX_REPLY:
        raise Stop("control_byte_budget")
    lines = raw.split(b"\r\n")
    if len(lines) > MAX_LINES + 1:
        raise Stop("control_line_budget")
    for line in lines[:-1]:
        if not 0 < len(line) <= MAX_LINE or any(b < 32 or b > 126 for b in line):
            raise Stop("control_line_invalid")
    # Only an unfinished CR is allowed in the remaining fragment.
    tail = lines[-1]
    if tail.endswith(b"\r"):
        tail = tail[:-1]
    if len(tail) > MAX_LINE or any(b < 32 or b > 126 for b in tail):
        raise Stop("control_line_invalid")
    if len(lines) == 1:
        return None
    first = lines[0]
    if HEADER.match(first) is None:
        raise Stop("control_header")
    code = int(first[:3])
    if first[3:4] == b" ":
        if len(lines) != 2 or lines[-1]:
            raise Stop("control_trailing_bytes")
        return code, _epsv(first[4:]) if code == 229 else None
    if code == 229:
        raise Stop("epsv_multiline")
    terminal = first[:3] + b" "
    for index, line in enumerate(lines[1:-1], 1):
        if line.startswith(terminal):
            if index != len(lines)-2 or lines[-1]:
                raise Stop("control_trailing_bytes")
            return code, None
        # Reject nested/ambiguous reply headers rather than silently accepting.
        if HEADER.match(line):
            raise Stop("control_nested_reply")
    return None


def parse_complete_reply(raw):
    result = _parse(raw)
    if result is None:
        raise Stop("control_incomplete")
    return result


class ControlReader:
    """One bounded reader per control session; any failure latches closed."""

    def __init__(self, stream, clock=time.monotonic):
        self._stream = stream
        self._clock = clock
        self._last = None
        self._bytes = 0
        self._replies = 0
        self._failed = False
        self._last_code = None
        self._listing_attempted = False
        self._end = self._now() + DEADLINE_SECONDS

    def _now(self):
        value = self._clock()
        if (type(value) not in (int, float) or not math.isfinite(value)
                or (self._last is not None and value < self._last)):
            raise Stop("control_clock")
        self._last = value
        return value

    def _remaining(self):
        remaining = self._end - self._now()
        if remaining <= 0:
            raise Stop("control_deadline")
        return remaining

    def receive(self):
        if self._failed:
            raise Stop("control_latched")
        try:
            if self._replies >= MAX_REPLIES:
                raise Stop("control_reply_budget")
            raw = b""
            for _ in range(MAX_READS):
                cap = min(1024, MAX_REPLY-len(raw), MAX_SESSION-self._bytes)
                if cap <= 0:
                    raise Stop("control_byte_budget")
                self._stream.settimeout(self._remaining())
                chunk = self._stream.recv(cap)
                self._remaining()
                if type(chunk) is not bytes or not 0 < len(chunk) <= cap:
                    raise Stop("control_read_invalid")
                self._bytes += len(chunk)
                raw += chunk
                result = _parse(raw)
                if result is not None:
                    self._replies += 1
                    self._last_code = result[0]
                    return result
            raise Stop("control_read_budget")
        except Stop:
            self._failed = True
            raise
        except Exception:
            self._failed = True
            raise Stop("control_stream_failed") from None

    def receive_listing_bytes(self, protected_stream):
        """One bounded data read after 125/150, sharing the control deadline.
        Caller must supply a verified TLS data stream; this method does not
        assert TLS, close either stream, validate MLSD, or prove completion.
        A terminal 226/clean close is still required by the future adapter.
        """
        if self._failed:
            raise Stop("control_latched")
        try:
            if self._listing_attempted or self._last_code not in (125, 150):
                raise Stop("data_phase")
            self._listing_attempted = True
            raw = bytearray()
            for _ in range(MAX_DATA_READS):
                cap = min(4096, MAX_LISTING_BYTES+1-len(raw))
                protected_stream.settimeout(self._remaining())
                chunk = protected_stream.recv(cap)
                self._remaining()
                if type(chunk) is not bytes or len(chunk) > cap:
                    raise Stop("data_read_invalid")
                if not chunk:
                    return bytes(raw)
                raw.extend(chunk)
                if len(raw) > MAX_LISTING_BYTES:
                    raise Stop("data_byte_budget")
            raise Stop("data_read_budget")
        except Stop:
            self._failed = True
            raise
        except Exception:
            self._failed = True
            raise Stop("data_stream_failed") from None
