"""Fixed GitHub blob request contract, with no default connection factory.

The caller supplies a synthetic connection factory. No CLI, token from
environment, redirect, retry, discovery, URL input or actual network access
by this module in its staged use. A future owner-gated entrypoint must bind a
real TLS factory and token separately.
"""
from contextlib import contextmanager
import ssl
import time
from .samrad_combined_reader import Pin, MAX_OBJECTS, MAX_ENVELOPE_BYTES, CHUNK
from .samrad_compatibility_audit import OID, REPOSITORY

HOST = "api.github.com"
PORT = 443
SOCKET_SECONDS = 8
OBJECT_SECONDS = 15
TOTAL_SECONDS = 360
SYNTHETIC_TOKEN = "synthetic-only-not-a-real-token"


def need(ok):
    if not ok:
        raise ValueError("combined_transport_hold")


class _Stream:
    def __init__(self, response, check):
        self.response = response
        self.check = check

    def read(self, n):
        self.check()
        need(type(n) is int and 0 < n <= CHUNK)
        # HTTPResponse.read1 avoids filling a whole caller-requested buffer
        # through repeated socket reads. Process wall guard remains mandatory.
        raw = self.response.read1(n)
        self.check()
        need(type(raw) is bytes and len(raw) <= n)
        return raw


class _Transport:
    """One exact ordered GET per pin; fixed host, namespace and headers."""

    def __init__(self, roster, *, connection_factory, token, clock=time.monotonic):
        need(type(roster) is tuple and len(roster) == MAX_OBJECTS and
             all(type(p) is Pin and OID.fullmatch(p.blob) and type(p.size) is int and p.size > 0
                 for p in roster) and len({p.blob for p in roster}) == MAX_OBJECTS
             and sum(2*p.size + 8192 for p in roster) == MAX_ENVELOPE_BYTES
             and callable(connection_factory) and callable(clock)
             and type(token) is str and 0 < len(token) <= 256 and token.isascii()
             and all(c.isalnum() or c in "_-" for c in token))
        self.roster = roster
        self.factory = connection_factory
        self.token = token
        self.clock = clock
        self.started = clock()
        self.attempted = 0
        self.failed = False

    @contextmanager
    def open(self, blob):
        conn = None
        try:
            need(not self.failed and self.attempted < MAX_OBJECTS)
            pin = self.roster[self.attempted]
            need(type(blob) is str and blob == pin.blob)
            started = self.clock()
            def check():
                now = self.clock()
                need(0 <= now-started <= OBJECT_SECONDS and
                     0 <= now-self.started <= TOTAL_SECONDS)
            check()
            self.attempted += 1
            context = ssl.create_default_context()
            conn = self.factory(HOST, PORT, timeout=SOCKET_SECONDS, context=context)
            check()
            conn.request("GET", "/repos/" + REPOSITORY + "/git/blobs/" + pin.blob,
                         headers={"Accept": "application/vnd.github+json",
                                  "Accept-Encoding": "identity",
                                  "Authorization": "Bearer " + self.token,
                                  "User-Agent": "Skogssikt-S3d-combined-rehearsal/1.0",
                                  "Connection": "close"})
            check()
            response = conn.getresponse()
            check()
            need(type(response.status) is int and response.status == 200)
            headers = response.getheaders()
            def values(name):
                return [v for k, v in headers if k.lower() == name]
            enc, length, transfer = (values(k) for k in ("content-encoding", "content-length", "transfer-encoding"))
            need(enc in ([], ["identity"]) and len(length) <= 1 and
                 transfer in ([], ["chunked"]) and not (length and transfer))
            if length:
                need(isinstance(length[0], str) and length[0].isascii() and
                     length[0].isdigit() and len(length[0]) <= 10 and
                     int(length[0]) <= 2*pin.size + 8192)
            yield response.status, enc[0] if enc else None, _Stream(response, check)
            check()
        except Exception:
            self.failed = True
            raise ValueError("combined_transport_hold") from None
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    self.failed = True
                    raise ValueError("combined_transport_hold") from None

class StagedTransport(_Transport):
    """Existing fake-only interface; the real CLI binds its own gate."""
    def __init__(self, roster, *, synthetic_connection_factory, clock=time.monotonic):
        super().__init__(roster, connection_factory=synthetic_connection_factory,
                         token=SYNTHETIC_TOKEN, clock=clock)
