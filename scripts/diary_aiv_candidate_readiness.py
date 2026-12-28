"""G2a.1a4 exact AIV request policy and local socketpair TLS rehearsal.

No production dialer, DNS, external HTTP client or live acquisition entry point.
The historical request bytes are a declarative review artifact only.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import ssl
import threading
import time
from urllib.parse import urlsplit

from scripts.diary_aiv_metadata_rehearsal import (
    PLAN, PER_RESPONSE, TOTAL_BYTES, TOTAL_MS, Hold, MetadataReceipt,
    _headers, _schema,
)
from scripts.diary_aiv_https_custody_rehearsal import (
    FIXTURE_HOST, HISTORICAL_HOST, HEADER_CAP, MAX_FIXTURE, READ_CHUNK,
    _contexts, _save_checked, _sync_dir, _readback, _sha,
)

SAFE_IGNORED_HEADERS = frozenset({
    "date", "server", "cache-control", "expires", "last-modified", "etag", "vary",
})
CLEANUP_SECONDS = 1.0


@dataclass(frozen=True)
class Reply:
    wire: bytes
    scenario: str = "ok"


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    attempts: int
    finished_workers: int
    receipts: tuple = ()
    manifest_sha256: str = ""
    live_acquisition_allowed: bool = False
    actual_origin_verified: bool = False
    actual_source_schema_verified: bool = False
    private_source_custody_verified: bool = False
    publication_allowed: bool = False


def _need(condition, reason):
    if not condition:
        raise Hold(reason)


def _remaining(end):
    left = end - time.monotonic()
    _need(left > 0, "deadline")
    return left


def request_bytes(index, *, fixture=False):
    """Fixed review bytes (real Host is never sent by run_local)."""
    _need(type(index) is int and 0 <= index < 4 and type(fixture) is bool, "scope")
    p = urlsplit(PLAN[index].url)
    exact = "/arcgis/rest/services/atgarderivatten/lst_aiv_read/MapServer"
    expected_path = exact + ("", "/0", "/1", "/2")[index]
    _need(p.scheme == "https" and p.netloc == HISTORICAL_HOST and p.path == expected_path
          and p.query == "f=json" and not p.fragment, "scope")
    host = FIXTURE_HOST if fixture else HISTORICAL_HOST
    return (f"GET {expected_path}?f=json HTTP/1.1\r\nHost: {host}\r\n"
            "Accept: application/json\r\nAccept-Encoding: identity\r\n"
            "Connection: close\r\n\r\n").encode("ascii")


def review_plan():
    """Immutable exact plan receipt; equality is not authorization."""
    return tuple((PLAN[i].url, hashlib.sha256(request_bytes(i)).hexdigest())
                 for i in range(4))


def _recv(peer, count, end):
    peer.settimeout(_remaining(end))
    data = peer.recv(count)
    _remaining(end)
    return data


def _send(peer, data, end):
    peer.settimeout(_remaining(end))
    peer.sendall(data)
    _remaining(end)


def _parse_head(header):
    try:
        lines = header[:-4].decode("ascii").split("\r\n")
    except UnicodeError:
        raise Hold("http_header") from None
    _need(lines[0] == "HTTP/1.1 200 OK", "http_status")
    seen = set()
    pairs = []
    for line in lines[1:]:
        _need(re.fullmatch(r"[A-Za-z-]+: [\x20-\x7e]+", line) is not None, "http_header")
        name, value = line.split(": ", 1)
        name = name.lower()
        _need(name not in seen and value == value.strip(), "http_header")
        seen.add(name)
        if name == "connection":
            _need(value == "close", "http_framing")
        elif name not in SAFE_IGNORED_HEADERS:
            pairs.append((name, value))
    _need("connection" in seen and "content-length" in seen, "http_framing")
    # Explicit safe headers are discarded, not printed or copied to receipts.
    return _headers(tuple(pairs))


def _read_http(peer, end):
    header = bytearray()
    while not header.endswith(b"\r\n\r\n"):
        b = _recv(peer, 1, end)
        _need(bool(b) and len(header)+1 <= HEADER_CAP, "http_header_cap_or_eof")
        header.extend(b)
    length = _parse_head(bytes(header))
    body = bytearray()
    while True:
        allowance = min(PER_RESPONSE-len(body), length-len(body))
        b = _recv(peer, min(READ_CHUNK, allowance+1), end)
        if not b:
            break
        _need(len(b) <= allowance, "body_cap_or_length")
        body.extend(b)
    _need(len(body) == length, "body_length")
    return bytes(body)


def _server(raw, context, expected, reply, end, stop, outcome):
    peer = None
    try:
        raw.settimeout(_remaining(end))
        peer = context.wrap_socket(raw, server_side=True, do_handshake_on_connect=False,
                                   suppress_ragged_eofs=False)
        peer.settimeout(_remaining(end))
        peer.do_handshake()
        data = bytearray()
        while len(data) < len(expected):
            b = _recv(peer, len(expected)-len(data), end)
            _need(bool(b), "fixture_request")
            data.extend(b)
        _need(bytes(data) == expected, "fixture_request")
        if reply.scenario == "stall_header":
            stop.wait(_remaining(end))
            return
        if reply.scenario == "paced":
            if stop.wait(min(0.6, _remaining(end))):
                return
        if reply.scenario == "stall_body":
            split = reply.wire.index(b"\r\n\r\n") + 4
            _send(peer, reply.wire[:split] + reply.wire[split:split+1], end)
            stop.wait(_remaining(end))
            return
        _send(peer, reply.wire, end)
        if reply.scenario == "abrupt":
            return
        peer.settimeout(_remaining(end))
        raw2 = peer.unwrap()
        raw2.close()
        outcome.append("ok")
    except (OSError, ValueError, Hold, ssl.SSLError):
        # No raw response, cert, exception or private path disclosed.
        outcome.append("failed")
    finally:
        if peer is not None:
            peer.close()
        raw.close()


def _exchange(client_ctx, server_ctx, index, reply, end, counts):
    _remaining(end)
    expected = request_bytes(index, fixture=True)
    # Only AF_UNIX pair. No connect, resolver, external listener or address.
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    stop = threading.Event()
    outcome = []
    worker = threading.Thread(target=_server, args=(right, server_ctx, expected, reply,
                                                   end, stop, outcome), daemon=True)
    peer = None
    started = False
    try:
        counts[0] += 1
        worker.start()
        started = True
        left.settimeout(_remaining(end))
        peer = client_ctx.wrap_socket(left, server_hostname=FIXTURE_HOST,
                                      do_handshake_on_connect=False,
                                      suppress_ragged_eofs=False)
        peer.settimeout(_remaining(end))
        peer.do_handshake()
        _need(peer.selected_alpn_protocol() == "http/1.1"
              and peer.version() in ("TLSv1.2", "TLSv1.3"), "tls_policy")
        _send(peer, expected, end)
        body = _read_http(peer, end)
        peer.settimeout(_remaining(end))
        raw2 = peer.unwrap()
        raw2.close()
        worker.join(_remaining(end))
        _need(not worker.is_alive() and outcome == ["ok"], "fixture_worker")
        _remaining(end)
        return body
    except (OSError, ssl.SSLError):
        # A peer may close/reset just as the common deadline expires.
        # Classify the network boundary conservatively without leaking raw errors.
        _remaining(end)
        raise Hold("tls_rejected") from None
    finally:
        stop.set()
        if peer is not None:
            peer.close()
        left.close()
        if started:
            worker.join(CLEANUP_SECONDS)
            right.close()
            if worker.is_alive():
                raise Hold("fixture_cleanup_unverified")
            counts[1] += 1
        else:
            right.close()


def run_local(root, grant, replies, *, certificate, key, fixture_ca,
              session_seconds=TOTAL_MS / 1000):
    """Controlled socketpair + trusted disposable custody, not a live runner."""
    started = time.monotonic()
    counts = [0, 0]
    if (os.name != "posix" or not isinstance(root, Path) or root.is_symlink()
            or type(grant) is not str or not re.fullmatch(r"[a-z0-9_-]{1,48}", grant)
            or type(replies) is not tuple or len(replies) != 4
            or any(type(r) is not Reply or type(r.wire) is not bytes
                   or len(r.wire) > MAX_FIXTURE or type(r.scenario) is not str
                   or r.scenario not in ("ok", "stall_header", "stall_body", "paced", "abrupt")
                   for r in replies)
            or type(session_seconds) not in (int, float)
            or not 0 < session_seconds <= TOTAL_MS/1000):
        return Result("HOLD", "invalid_envelope", *counts)
    end = started + session_seconds
    try:
        directory = root / ("aiv4-" + grant)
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
        for index, reply in enumerate(replies):
            _remaining(end)
            body = _exchange(cc, sc, index, reply, end, counts)
            total += len(body)
            _need(total <= TOTAL_BYTES, "aggregate_cap")
            schema = _schema(body, index)
            _remaining(end)
            _save_checked(pending / f"response-{index}.bin", body)
            receipts.append(MetadataReceipt(PLAN[index].url, len(body), _sha(body),
                                            "root" if index == 0 else str(index-1), schema))
        manifest = json.dumps({
            "scope": "synthetic-socketpair-only",
            "review_plan": review_plan(),
            "responses": [{"file": f"response-{i}.bin", "size": r.size, "sha256": r.sha256,
                           "url": r.request_url} for i, r in enumerate(receipts)],
        }, sort_keys=True, separators=(",", ":")).encode()
        _save_checked(pending / "manifest.json", manifest)
        for i, r in enumerate(receipts):
            body = _readback(pending / f"response-{i}.bin", r.size)
            _need(len(body) == r.size and _sha(body) == r.sha256, "custody_readback")
        _need(_readback(pending / "manifest.json", len(manifest)) == manifest, "custody_readback")
        _sync_dir(pending)
        _remaining(end)
        accepted = directory / "accepted"
        _need(not accepted.exists(), "custody_collision")
        pending.rename(accepted)
        try:
            _sync_dir(directory)
            _remaining(end)
        except (Hold, OSError):
            # The rename may have happened. Try to quarantine rather than return
            # an admission receipt; neither directory name authorizes live use.
            try:
                accepted.rename(pending)
                _sync_dir(directory)
            except OSError:
                raise Hold("custody_cleanup_unverified") from None
            raise
        return Result("LOCAL_READINESS_PASS", "fixture_receipts", *counts,
                      tuple(receipts), _sha(manifest))
    except Hold as exc:
        return Result("HOLD", str(exc), *counts)
    except TimeoutError:
        return Result("HOLD", "deadline", *counts)
    except ssl.SSLError:
        return Result("HOLD", "tls_rejected", *counts)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            RecursionError, RuntimeError):
        return Result("HOLD", "local_or_malformed", *counts)
