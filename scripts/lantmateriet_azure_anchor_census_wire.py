"""Offline-only, actual HTTP/1.1 bytes over an unnamed local socketpair.

No connect/listen/bind/getaddrinfo, TLS, credentials, Azure, CLI, or generic
transport injection. The only terminal peer is a fixed synthetic test reply.
A distinct public test-signature domain binds the socketpair profile.
"""
from dataclasses import dataclass
import os
import re
import socket
import threading
import time
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_azure_anchor_census_execution import (
    Disposition, disposition_bytes, _PUBLIC, _execute_verified, _CHUNK,
)
from scripts.lantmateriet_azure_anchor_census_plan import (
    requests, Rejected, MAX_BODY,
)

MAX_HEADER = 8192
MAX_REQUEST = 2048
_MAX_FIELDS = 64
_DOMAIN = b"skog/synthetic-arm-census-socketpair-http1/v1\x00"
_CASES = ("ok", "fragment", "before", "header", "body", "eof", "after", "crash", "ignore_term")
_HOST = "management.azure.com"
_FIELD = re.compile(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
_STATUS = re.compile(rb"HTTP/1\.1 ([2-5][0-9]{2})(?: [\x20-\x7e]*)?")


@dataclass(frozen=True)
class WireReply:
    expected_request: bytes
    response: bytes
    case: str = "ok"


def wire_disposition_bytes(scope, revision, per_request_ms, total_ms):
    return _DOMAIN + disposition_bytes(scope, revision, per_request_ms, total_ms)


def _verify_wire(scope, disposition, expected_revision):
    if (type(disposition) is not Disposition or disposition.revision != expected_revision
            or type(disposition.signature) is not bytes or len(disposition.signature) != 64):
        raise Rejected("invalid wire fixture disposition")
    raw = wire_disposition_bytes(scope, disposition.revision, disposition.per_request_ms, disposition.total_ms)
    try:
        Ed25519PublicKey.from_public_bytes(_PUBLIC).verify(disposition.signature, raw)
    except InvalidSignature:
        raise Rejected("invalid wire fixture signature") from None
    if not scope.not_before <= time.time() < scope.expires:
        raise Rejected("wire fixture disposition outside window")


def _request_bytes(scope, ordinal, digest):
    if type(ordinal) is not int or not 0 <= ordinal < len(requests(scope)):
        raise Rejected("invalid fixture ordinal")
    req = requests(scope)[ordinal]
    url = urlsplit(req.url)
    # Scope is already restricted to the exact public fixture by the parent.
    if (req.digest != digest or url.scheme != "https" or url.netloc != _HOST
            or url.fragment or not url.path.startswith("/") or not url.query
            or any(ord(c) < 33 or ord(c) > 126 for c in url.path + url.query)):
        raise Rejected("invalid fixture target")
    raw = ("GET " + url.path + "?" + url.query + " HTTP/1.1\r\n"
           "Host: " + _HOST + "\r\nAccept: application/json\r\n"
           "Accept-Encoding: identity\r\nConnection: close\r\n\r\n").encode("ascii")
    if len(raw) > MAX_REQUEST:
        raise Rejected("fixture request budget exceeded")
    return raw


def _peer(sock, reply, matched):
    # Read through half-close, so pipelining, extra body or a second request
    # cannot match the exact expected bytes. No external connection.
    with sock:
        try:
            seen = bytearray()
            while True:
                chunk = sock.recv(min(_CHUNK, MAX_REQUEST + 1 - len(seen)))
                if not chunk:
                    break
                seen.extend(chunk)
                if len(seen) > MAX_REQUEST:
                    return
            if seen != reply.expected_request:
                return
            matched[0] = True
            if reply.case == "header":
                sock.sendall(reply.response[:10])
                time.sleep(3600)
            if reply.case == "body":
                boundary = reply.response.find(b"\r\n\r\n") + 4
                sock.sendall(reply.response[:boundary])
                time.sleep(3600)
            size = 1 if reply.case == "fragment" else _CHUNK
            for offset in range(0, len(reply.response), size):
                sock.sendall(reply.response[offset:offset+size])
            if reply.case == "eof":
                time.sleep(3600)
            sock.shutdown(socket.SHUT_WR)
        except OSError:
            # Expected if client rejects headers/status and closes early.
            return


def _headers(sock):
    # Bounded strict CRLF parsing; no implicit informational-response loop,
    # chunked decoder, decompression, redirect, or connection reuse.
    header = bytearray()
    while not header.endswith(b"\r\n\r\n"):
        if len(header) >= MAX_HEADER:
            raise Rejected("header budget")
        byte = sock.recv(1)
        if not byte:
            raise Rejected("truncated headers")
        header.extend(byte)
    lines = bytes(header[:-4]).split(b"\r\n")
    match = _STATUS.fullmatch(lines[0])
    if not match or len(lines) - 1 > _MAX_FIELDS:
        raise Rejected("invalid status or header count")
    fields = {}
    for line in lines[1:]:
        key, sep, val = line.partition(b":")
        key = key.lower()
        if (not sep or not _FIELD.fullmatch(key) or key in fields
                or any(c < 32 or c > 126 for c in val)):
            raise Rejected("invalid or duplicate header")
        fields[key] = val.strip(b" ")
    if (any(k in fields for k in (b"transfer-encoding", b"trailer", b"upgrade"))
            or fields.get(b"content-encoding", b"identity").lower() != b"identity"):
        raise Rejected("unsupported wire framing")
    return int(match[1]), fields


def _response(sock, packet):
    status, fields = _headers(sock)
    if status != 200:
        # Never read error/redirect body or dispatch a follow-up.
        return 2, status, 0
    if fields.get(b"content-type", b"").lower() not in (
            b"application/json", b"application/json; charset=utf-8"):
        raise Rejected("non-json wire response")
    raw = fields.get(b"content-length", b"")
    if not re.fullmatch(rb"0|[1-9][0-9]{0,9}", raw):
        raise Rejected("invalid content length")
    length = int(raw)
    if length > MAX_BODY:
        return 3, 0, MAX_BODY + 1
    offset = 0
    while offset < length:
        chunk = sock.recv(min(_CHUNK, length - offset))
        if not chunk:
            raise Rejected("truncated body")
        packet[offset:offset+len(chunk)] = chunk
        offset += len(chunk)
    # Require EOF and reject even a single extra byte; no pipelined response.
    if sock.recv(1):
        raise Rejected("trailing wire data")
    return 2, status, length


def _wire_worker(scope, ordinal, request_sha, reply, packet, state):
    try:
        raw = _request_bytes(scope, ordinal, request_sha)
    except Rejected:
        state[0] = 4
        return
    if reply.case == "ignore_term":
        import signal
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        time.sleep(3600)
    if reply.case == "before":
        time.sleep(3600)
    if reply.case == "crash":
        os._exit(9)
    state[0] = 1
    matched = [False]
    client, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    thread = threading.Thread(target=_peer, args=(peer, reply, matched), daemon=True)
    thread.start()
    result = (4, 0, 0)
    try:
        # A single write attempt, no fallback on partial send or any failure.
        client.sendall(raw)
        client.shutdown(socket.SHUT_WR)
        result = _response(client, packet)
    except (OSError, Rejected):
        pass
    finally:
        try:
            client.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        client.close()
        # The parent rejects/kills a child that has not finished by deadline.
        thread.join()
    if not matched[0]:
        result = (4, 0, 0)
    if reply.case == "after":
        time.sleep(3600)
    state[:] = result


def execute_wire_fixture(scope, disposition, expected_revision, reservation_root, replies):
    """Fixed local wire rehearsal; no authenticated owner permission."""
    _verify_wire(scope, disposition, expected_revision)
    if type(replies) not in (tuple, list):
        raise Rejected("invalid fixture sequence")
    replies = tuple(replies)
    if (len(replies) != len(requests(scope))
            or any(type(r) is not WireReply or type(r.expected_request) is not bytes
                   or not 1 <= len(r.expected_request) <= MAX_REQUEST
                   or type(r.response) is not bytes or len(r.response) > MAX_HEADER + MAX_BODY + 1
                   or type(r.case) is not str or r.case not in _CASES for r in replies)):
        raise Rejected("invalid local wire fixture")
    report = _execute_verified(scope, disposition, reservation_root, replies, _wire_worker)
    return {**report, "transport": "fixture_unix_socketpair_http1", "actual_azure_attempts": 0}
