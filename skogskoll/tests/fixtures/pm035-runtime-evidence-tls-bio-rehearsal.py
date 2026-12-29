"""B2b.2b.1 isolated TLS byte-pump candidate: synthetic peer only.

No sockets, DNS resolver, HTTP client, subprocess, disk, ambient trust loader
or live adapter. TLS MemoryBIOs exercise actual local crypto, not network
wire/TCP accounting or provider trust. Synthetic CA/plan are test-only.
"""
import hashlib
import ipaddress
import re
import ssl
import time
import types

PARSER_PIN = "078e13f34aee93268ca622aed7ecf3c108eb4b714290a63fdb33cc5efd89968d"
MAX_TLS_CHUNK = 4096
MAX_REQUEST = 1024
MAX_TLS_TX_SLOT = 64 * 1024
MAX_TLS_RX_GET = 512 * 1024
MAX_TLS_RX_HEAD = 128 * 1024
MAX_TLS_TX_TOTAL = 4 * MAX_TLS_TX_SLOT
MAX_TLS_RX_TOTAL = 2 * MAX_TLS_RX_GET + 2 * MAX_TLS_RX_HEAD
MAX_SLOT_OPS = 4096
TOTAL_NS = 30_000_000_000
SLOT_NS = 7_500_000_000


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load_parser(source):
    require(type(source) is bytes and hashlib.sha256(source).hexdigest() == PARSER_PIN,
            "plaintext parser pin")
    mod = types.ModuleType("pm035_pinned_plaintext")
    exec(compile(source, "pm035-pinned-plaintext.py", "exec"), mod.__dict__)
    return mod


def request_bytes(record):
    """Fixed serializations only; not a URL fetching interface."""
    require(type(record) is dict and set(record) == {"id", "method", "url"}
            and all(type(v) is str for v in record.values()), "fixed request shape")
    ident, method, url = record["id"], record["method"], record["url"]
    if ident in ("oci-index", "oci-manifest"):
        host = "mcr.microsoft.com"
        match = re.fullmatch(r"https://mcr\.microsoft\.com(/v2/playwright/referrers/sha256:[0-9a-f]{64})", url)
        require(method == "GET" and match is not None, "OCI route")
        path = match[1]
        accept = "application/vnd.oci.image.index.v1+json"
    else:
        require(ident in ("npm-playwright", "npm-playwright-core") and method == "HEAD",
                "npm route")
        name = ident[4:]
        host = "registry.npmjs.org"
        path = f"/{name}/-/{name}-1.66.1.tgz"
        require(url == "https://" + host + path, "npm route")
        accept = "application/gzip, application/x-gzip, application/octet-stream"
    raw = (f"{method} {path} HTTP/1.1\r\nHost: {host}\r\nAccept: {accept}\r\n"
           "Accept-Encoding: identity\r\nConnection: close\r\n"
           "User-Agent: Skogssikt-PM035-metadata/1\r\n\r\n").encode("ascii")
    require(len(raw) <= MAX_REQUEST, "request byte cap")
    return host, raw


def select_ipv4(answers, selected):
    """Pure conservative supplied observation, never performs DNS/connect.

    Actual resolver, DNS age, peer address pin and egress enforcement remain HOLD.
    """
    require(type(answers) is list and len(answers) == 1
            and type(answers[0]) is str and type(selected) is str
            and answers[0] == selected, "ambiguous or mismatched address")
    try:
        addr = ipaddress.IPv4Address(selected)
    except ipaddress.AddressValueError:
        raise ValueError("noncanonical IPv4") from None
    require(str(addr) == selected and addr.is_global
            and not (addr.is_private or addr.is_reserved or addr.is_loopback
                     or addr.is_link_local or addr.is_unspecified or addr.is_multicast)
            and addr not in ipaddress.IPv4Network("192.0.0.0/24"), "nonpublic address")
    return selected


def synthetic_context(ca_pem):
    """Isolated test CA from supplied string; never system trust/live authority."""
    require(type(ca_pem) is str and 0 < len(ca_pem) <= 16 * 1024, "test CA size")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.check_hostname = True
    ctx.hostname_checks_common_name = False
    ctx.set_alpn_protocols(["http/1.1"])
    ctx.load_verify_locations(cadata=ca_pem)
    return ctx


class _Plaintext:
    def __init__(self, parser, discovery, request):
        self.parser, self.discovery, self.request = parser, discovery, request
        self.header, self.body = bytearray(), bytearray()
        self.headers = self.normalized = self.length = None
        self.valid = False

    def feed(self, chunk):
        require(type(chunk) is bytes and 0 < len(chunk) <= self.parser.MAX_CHUNK,
                "plaintext chunk")
        if self.headers is None:
            self.header.extend(chunk)
            pos = self.header.find(b"\r\n\r\n")
            if pos < 0:
                require(len(self.header) < self.parser.MAX_HEADER, "header cap")
                return
            boundary = pos + 4
            require(boundary <= self.parser.MAX_HEADER, "header cap")
            self.headers, self.normalized, self.length = self.parser.strict_header(
                bytes(self.header[:boundary]), self.discovery, self.request["method"])
            chunk = bytes(self.header[boundary:])
            self.header.clear()
        require(len(self.body) + len(chunk) <= self.length, "surplus plaintext")
        self.body.extend(chunk)
        if len(self.body) == self.length and not self.valid:
            if self.request["method"] == "GET":
                self.discovery.referrers(bytes(self.body), self.normalized)
            self.valid = True

    def finish(self):
        require(self.valid and self.headers is not None and len(self.body) == self.length,
                "truncated plaintext")
        return {"request": self.request, "status": 200, "headers": self.headers,
                "body": bytes(self.body)}


class SyntheticSession:
    """One bounded in-memory four-slot state machine; not a live transport API.

    Calls are nonblocking BIO operations. Monotonic checks are cooperative, not
    an external process deadline. A first failure latches HOLD for this object.
    No packet or receipt is persisted and no authorization can result.
    """
    def __init__(self, parser_source, discovery_source, ledger, ledger_pin,
                 packet, packet_size, packet_pin, ca_pem, clock=time.monotonic_ns):
        self.parser = load_parser(parser_source)
        self.discovery = self.parser.load_discovery(discovery_source)
        self.roster = self.parser.bind(self.discovery, ledger, ledger_pin,
                                       packet, packet_size, packet_pin)
        self.ledger, self.ledger_pin = ledger, ledger_pin
        self.context = synthetic_context(ca_pem)
        self.clock = clock
        self.started = self.last = self.clock()
        require(type(self.started) is int and self.started >= 0, "monotonic start")
        self.slot_started = None
        self.phase = "IDLE"
        self.failed = False
        self.observations = []
        self.rx_total = self.tx_total = self.plain_total = 0

    def _time(self):
        now = self.clock()
        require(type(now) is int and self.last <= now <= self.started + TOTAL_NS,
                "total or monotonic deadline")
        if self.slot_started is not None:
            require(now <= self.slot_started + SLOT_NS, "slot deadline")
        self.last = now

    def _guard(self, fn, *args):
        require(not self.failed and self.phase != "DONE", "terminal session")
        try:
            self._time()
            result = fn(*args)
            self._time()
            return result
        except Exception:
            self.failed = True
            self.phase = "HOLD"
            raise ValueError("synthetic transport HOLD") from None

    def _active(self):
        require(self.phase in ("HANDSHAKE", "WRITE", "READ", "SHUTDOWN", "CLOSED"), "active slot")
        self.ops += 1
        require(self.ops <= MAX_SLOT_OPS, "operation cap")

    def start(self, answers, selected):
        return self._guard(self._start, answers, selected)

    def _start(self, answers, selected):
        require(self.phase == "IDLE" and len(self.observations) < len(self.roster), "slot order")
        select_ipv4(answers, selected)
        record = self.roster[len(self.observations)]
        host, self.request = request_bytes(record)
        require(self.context.verify_mode == ssl.CERT_REQUIRED and self.context.check_hostname
                and not self.context.hostname_checks_common_name
                and self.context.minimum_version == ssl.TLSVersion.TLSv1_2
                and self.context.maximum_version == ssl.TLSVersion.TLSv1_3
                and self.context.keylog_filename is None, "synthetic TLS policy")
        self.incoming, self.outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.tls = self.context.wrap_bio(self.incoming, self.outgoing, server_side=False,
                                         server_hostname=host)
        self.rx = self.tx = self.ops = self.sent = 0
        self.rx_limit = MAX_TLS_RX_GET if record["method"] == "GET" else MAX_TLS_RX_HEAD
        self.collector = _Plaintext(self.parser, self.discovery, record)
        self.slot_started = self.last
        self.phase = "HANDSHAKE"

    def feed(self, raw):
        return self._guard(self._feed, raw)

    def _feed(self, raw):
        self._active()
        require(self.phase != "CLOSED" and type(raw) is bytes and 0 < len(raw) <= MAX_TLS_CHUNK,
                "ciphertext ingress")
        require(self.rx + len(raw) <= self.rx_limit and self.rx_total + len(raw) <= MAX_TLS_RX_TOTAL,
                "ciphertext ingress cap")
        # Charge before exposing bytes to OpenSSL.
        self.rx += len(raw)
        self.rx_total += len(raw)
        require(self.incoming.write(raw) == len(raw), "short BIO feed")

    def drain(self):
        return self._guard(self._drain)

    def _check_pending(self):
        require(self.tx + self.outgoing.pending <= MAX_TLS_TX_SLOT
                and self.tx_total + self.outgoing.pending <= MAX_TLS_TX_TOTAL,
                "ciphertext egress cap")

    def _drain(self):
        self._active()
        self._check_pending()
        n = min(MAX_TLS_CHUNK, self.outgoing.pending)
        raw = self.outgoing.read(n) if n else b""
        require(len(raw) == n, "short BIO drain")
        self.tx += n
        self.tx_total += n
        return raw

    def advance(self):
        return self._guard(self._advance)

    def _advance(self):
        self._active()
        if self.phase == "CLOSED":
            return
        try:
            if self.phase == "HANDSHAKE":
                self.tls.do_handshake()
                require(self.tls.selected_alpn_protocol() == "http/1.1"
                        and self.tls.version() in ("TLSv1.2", "TLSv1.3"), "TLS protocol")
                self.phase = "WRITE"
            if self.phase == "WRITE":
                count = self.tls.write(self.request[self.sent:])
                require(0 < count <= len(self.request) - self.sent, "request write")
                self.sent += count
                if self.sent == len(self.request):
                    self.phase = "READ"
            if self.phase == "READ":
                try:
                    raw = self.tls.read(self.parser.MAX_CHUNK)
                except ssl.SSLZeroReturnError:
                    raw = b""
                if raw:
                    require(self.plain_total + len(raw) <= self.parser.MAX_PLAINTEXT,
                            "aggregate plaintext cap")
                    self.plain_total += len(raw)
                    self.collector.feed(raw)
                else:
                    # Only TLS close_notify, not supplied TCP EOF, completes a slot.
                    self.collector.finish()
                    self.phase = "SHUTDOWN"
            if self.phase == "SHUTDOWN":
                self.tls.unwrap()
                require(self.incoming.pending == 0, "surplus ciphertext at closure")
                self.phase = "CLOSED"
        except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
            pass
        self._check_pending()

    def peer_eof(self):
        """Raw stream EOF is deliberately not accepted as authenticated close."""
        return self._guard(self._peer_eof)

    def _peer_eof(self):
        self._active()
        raise ValueError("unauthenticated stream EOF")

    def finish_slot(self):
        return self._guard(self._finish_slot)

    def _finish_slot(self):
        self._active()
        require(self.phase == "CLOSED" and self.incoming.pending == self.outgoing.pending == 0
                and self.sent == len(self.request), "incomplete TLS/response")
        # Slot deadline also covers finishing and semantic validation.
        observation = self.collector.finish()
        self._time()
        self.observations.append(observation)
        self.slot_started = None
        self.phase = "IDLE"

    def result(self):
        return self._guard(self._result)

    def _result(self):
        require(self.phase == "IDLE" and len(self.observations) == len(self.roster),
                "complete roster")
        clean = self.discovery.sanitized(self.discovery.review(
            self.ledger, self.ledger_pin, self.observations))
        self.phase = "DONE"
        return {**clean, "synthetic_tls_slots": len(self.observations),
                "synthetic_tls_consistent": True, "actual_provider_requests": 0,
                "actual_wire_bytes": None, "actual_elapsed_ms": None,
                "real_transport_qualified": False, "execution_authorized": False}
