"""Offline TLS MemoryBIO/HTTP framing and synthetic filesystem custody.

No sockets, DNS, HTTP dispatcher, real trust store, or live acquisition mode.
Only invented .invalid TLS peer and fixture HTTP messages are admitted.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import time
from urllib.parse import urlsplit

from scripts.diary_aiv_metadata_rehearsal import (
    PLAN, PER_RESPONSE, TOTAL_BYTES, TOTAL_MS, Hold, MetadataReceipt,
    _headers, _schema,
)

FIXTURE_HOST = "aiv-fixture.invalid"
HISTORICAL_HOST = "ext-geodata-acc.lansstyrelsen.se"
HEADER_CAP = 4096
READ_CHUNK = 8192
MAX_FIXTURE = HEADER_CAP + PER_RESPONSE + 2


@dataclass(frozen=True)
class Fixture:
    wire: bytes
    close_notify: bool = True


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    attempts: int
    receipts: tuple = ()
    manifest_sha256: str = ""
    live_acquisition_allowed: bool = False
    source_schema_verified: bool = False
    private_source_custody_verified: bool = False
    publication_allowed: bool = False


def _need(condition, reason):
    if not condition:
        raise Hold(reason)


def _deadline(end):
    _need(time.monotonic() < end, "deadline")


def _request(index):
    """Fixed origin/path policy; fixture Host only, never real network bytes."""
    _need(type(index) is int and 0 <= index < len(PLAN), "scope")
    p = urlsplit(PLAN[index].url)
    _need(p.scheme == "https" and p.netloc == HISTORICAL_HOST and p.query == "f=json"
          and not p.fragment, "scope")
    return (f"GET {p.path}?f=json HTTP/1.1\r\nHost: {FIXTURE_HOST}\r\n"
            "Accept: application/json\r\nAccept-Encoding: identity\r\n"
            "Connection: close\r\n\r\n").encode("ascii")


def _contexts(cert, key, ca):
    # Explicit fixture CA only. Never default/system trust or environment override.
    client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    client.minimum_version = ssl.TLSVersion.TLSv1_2
    client.verify_mode = ssl.CERT_REQUIRED
    client.check_hostname = True
    client.hostname_checks_common_name = False
    client.load_verify_locations(cafile=os.fspath(ca))
    client.set_alpn_protocols(["http/1.1"])
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.minimum_version = ssl.TLSVersion.TLSv1_2
    server.load_cert_chain(os.fspath(cert), os.fspath(key))
    server.set_alpn_protocols(["http/1.1"])
    return client, server


def _transfer(source, dest):
    while source.pending:
        dest.write(source.read(min(READ_CHUNK, source.pending)))


def _pair(client_ctx, server_ctx, end, *, hostname=FIXTURE_HOST):
    ci, co, si, so = (ssl.MemoryBIO() for _ in range(4))
    c = client_ctx.wrap_bio(ci, co, server_side=False, server_hostname=hostname)
    s = server_ctx.wrap_bio(si, so, server_side=True)
    done = [False, False]
    for _ in range(64):
        _deadline(end)
        for i, peer in enumerate((c, s)):
            if not done[i]:
                try:
                    peer.do_handshake()
                    done[i] = True
                except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                    pass
            _transfer(co, si)
            _transfer(so, ci)
        if all(done):
            break
    _need(all(done) and c.selected_alpn_protocol() == "http/1.1"
          and s.selected_alpn_protocol() == "http/1.1"
          and c.version() in ("TLSv1.2", "TLSv1.3"), "tls_policy")
    return c, s, ci, co, si, so


def _send(peer, outgoing, incoming, data, end):
    # Fixture input is already resident. This is not a wire/memory hard cap.
    offset = 0
    while offset < len(data):
        _deadline(end)
        n = peer.write(data[offset:offset + READ_CHUNK])
        _need(type(n) is int and n > 0, "tls_write")
        offset += n
        _transfer(outgoing, incoming)


def _header_fields(data):
    _need(data.endswith(b"\r\n\r\n"), "http_header")
    try:
        lines = data[:-4].decode("ascii").split("\r\n")
    except UnicodeError:
        raise Hold("http_header") from None
    pairs = []
    seen = set()
    for line in lines[1:]:
        _need(re.fullmatch(r"[A-Za-z-]+: [\x20-\x7e]+", line) is not None, "http_header")
        name, value = line.split(": ", 1)
        name = name.lower()
        _need(name not in seen and value == value.strip(), "http_header")
        seen.add(name)
        if name == "connection":
            _need(value == "close", "http_framing")
        else:
            pairs.append((name, value))
    _need("connection" in seen and "content-length" in seen, "http_framing")
    return lines[0], tuple(pairs)


def _parse_headers(data):
    status, pairs = _header_fields(data)
    _need(status == "HTTP/1.1 200 OK", "http_status")
    return _headers(pairs)


def _read_response(peer, end, *, parse_header=_parse_headers):
    header = bytearray()
    while not header.endswith(b"\r\n\r\n"):
        _deadline(end)
        b = peer.read(1)
        _need(bool(b) and len(header) + 1 <= HEADER_CAP, "http_header_cap_or_eof")
        header.extend(b)
    length = parse_header(bytes(header))
    body = bytearray()
    while True:
        _deadline(end)
        allowance = min(PER_RESPONSE - len(body), length - len(body))
        b = peer.read(min(READ_CHUNK, allowance + 1))
        if not b:
            break
        _need(len(b) <= allowance, "body_cap_or_length")
        body.extend(b)
    _need(len(body) == length, "body_length")
    return bytes(body)


def _exchange_request(client_ctx, server_ctx, fixture, request, end, *,
                      hostname=FIXTURE_HOST, parse_header=_parse_headers):
    """Private fixture-only TLS exchange; no socket or real provider route."""
    c, s, ci, co, si, so = _pair(client_ctx, server_ctx, end, hostname=hostname)
    _send(c, co, si, request, end)
    received = bytearray()
    while len(received) < len(request):
        _deadline(end)
        received.extend(s.read(len(request)-len(received)))
    _need(bytes(received) == request, "request_binding")
    _send(s, so, ci, fixture.wire, end)
    if fixture.close_notify:
        try:
            s.unwrap()
        except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
            pass
        _transfer(so, ci)
    else:
        ci.write_eof()
    body = _read_response(c, end, parse_header=parse_header)
    # Require the peer close_notify: an abrupt TLS EOF is an SSL error during read.
    _need(fixture.close_notify, "tls_truncation")
    _deadline(end)
    return body, bytes(received)


def _exchange(client_ctx, server_ctx, fixture, index, end):
    body, _ = _exchange_request(client_ctx, server_ctx, fixture, _request(index), end)
    return body


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_once(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        _need(stream.write(data) == len(data), "short_write")
        stream.flush()
        os.fsync(stream.fileno())


def _readback(path, size):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        return stream.read(size + 1)


def _save_checked(path, data):
    _write_once(path, data)
    actual = _readback(path, len(data))
    _need(actual == data and _sha(actual) == _sha(data), "custody_readback")


def run(root, grant, fixtures, *, certificate, key, fixture_ca,
        session_seconds=TOTAL_MS / 1000):
    """Trusted disposable directory only; raw data are invented fixture bytes.

    One create-only run directory consumes a local fixture grant. Pending files
    are not admissions. No private source destination or live mode exists.
    """
    attempts = 0
    start = time.monotonic()
    if (os.name != "posix" or not isinstance(root, Path) or root.is_symlink()
            or type(grant) is not str or not re.fullmatch(r"[a-z0-9_-]{1,48}", grant)
            or type(fixtures) is not tuple or len(fixtures) != len(PLAN)
            or any(type(f) is not Fixture or type(f.wire) is not bytes
                   or len(f.wire) > MAX_FIXTURE or type(f.close_notify) is not bool
                   for f in fixtures)
            or type(session_seconds) not in (int, float)
            or not 0 < session_seconds <= TOTAL_MS / 1000):
        return Result("HOLD", "invalid_envelope", attempts)
    end = start + session_seconds
    try:
        _deadline(end)
        directory = root / ("aiv3-" + grant)
        try:
            directory.mkdir(mode=0o700, exist_ok=False)
        except FileExistsError:
            raise Hold("grant_consumed") from None
        _sync_dir(root)
        pending = directory / "pending"
        pending.mkdir(mode=0o700)
        _sync_dir(directory)
        cc, sc = _contexts(certificate, key, fixture_ca)
        receipts = []
        total = 0
        for index, fixture in enumerate(fixtures):
            _deadline(end)
            attempts += 1
            body = _exchange(cc, sc, fixture, index, end)
            total += len(body)
            _need(total <= TOTAL_BYTES, "aggregate_cap")
            schema = _schema(body, index)
            _deadline(end)
            _save_checked(pending / f"response-{index}.bin", body)
            receipts.append(MetadataReceipt(PLAN[index].url, len(body), _sha(body),
                                            "root" if index == 0 else str(index-1), schema))
        manifest = json.dumps({
            "scope": "synthetic-only",
            "responses": [{"file": f"response-{i}.bin", "url": r.request_url,
                           "size": r.size, "sha256": r.sha256}
                          for i, r in enumerate(receipts)],
        }, sort_keys=True, separators=(",", ":")).encode()
        _save_checked(pending / "manifest.json", manifest)
        # Re-read complete staged set before the rename.
        for i, r in enumerate(receipts):
            body = _readback(pending / f"response-{i}.bin", r.size)
            _need(len(body) == r.size and _sha(body) == r.sha256, "custody_readback")
        _need(_readback(pending / "manifest.json", len(manifest)) == manifest, "custody_readback")
        _sync_dir(pending)
        _deadline(end)
        accepted = directory / "accepted"
        _need(not accepted.exists(), "custody_collision")
        pending.rename(accepted)
        _sync_dir(directory)
        _deadline(end)
        return Result("SYNTHETIC_HTTPS_CUSTODY_PASS", "fixture_receipts", attempts,
                      tuple(receipts), _sha(manifest))
    except Hold as exc:
        return Result("HOLD", str(exc), attempts)
    except ssl.SSLError:
        return Result("HOLD", "tls_rejected", attempts)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            RecursionError):
        return Result("HOLD", "local_or_malformed", attempts)
