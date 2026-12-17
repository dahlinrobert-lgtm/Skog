"""Loopback-only HTTPS exchange candidate with a disposable worker process.

Never resolves or connects to the authority: the only socket destination is
127.0.0.1 and the fixture port, with explicit test CA and real hostname/SNI
verification. There is deliberately no production resolver or CA default.
The parent bounds communicate() and kills/reaps the worker on expiry.
Process startup/OS termination latency is not a hard real-time guarantee.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import socket
import ssl
import subprocess
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from scripts import rewetting_bounded_transport as policy
from scripts import rewetting_publication_contract as contract

HOST = urlsplit(contract.LAYER_URL).hostname
MAX_OUTPUT = 12 * policy.MiB
MAX_INPUT = 64 * 1024


def _check(condition):
    if not condition:
        raise policy.TransportError("Loopback exchange rejected")


def _validate(request):
    _check(type(request) is policy.Request)
    parsed = urlsplit(request.url)
    _check(parsed.scheme == "https" and parsed.netloc == HOST and not parsed.fragment)
    try:
        pairs = parse_qsl(parsed.query if request.method == "GET" else request.body.decode("ascii"),
                          strict_parsing=True, keep_blank_values=True, max_num_fields=12)
        _check(len(pairs) == len(dict(pairs)))
        canonical = policy.build_request("https://" + HOST + parsed.path, dict(pairs))
    except (ValueError, UnicodeError):
        raise policy.TransportError("Invalid fixture request") from None
    _check(replace(request, response_limit=None, header_limit=None) == canonical)
    cap = {"metadata": policy.MiB, "inventory": policy.MiB, "features": 8*policy.MiB}[canonical.kind]
    _check(type(request.response_limit) is int and 1 <= request.response_limit <= cap)
    _check(type(request.header_limit) is int and 1 <= request.header_limit <= 16*1024)
    return parsed


class Reader:
    def __init__(self, stream, deadline):
        self.stream, self.deadline = stream, deadline

    def recv(self, size):
        remaining = self.deadline - time.monotonic()
        _check(remaining > 0)
        self.stream.settimeout(remaining)
        return self.stream.recv(size)

    def line(self, limit):
        # No application-layer overread beyond the header/framing budget.
        buf = bytearray()
        while len(buf) < limit:
            byte = self.recv(1)
            _check(bool(byte))
            buf += byte
            if buf.endswith(b"\r\n"):
                return bytes(buf)
        raise policy.TransportError("HTTP line exceeds budget")

    def exact(self, count):
        buf = bytearray()
        while len(buf) < count:
            part = self.recv(min(65536, count - len(buf)))
            _check(bool(part))
            buf.extend(part)
        return bytes(buf)


def _read_response(stream, deadline, request):
    reader = Reader(stream, deadline)
    line = reader.line(request.header_limit)
    remaining = request.header_limit - len(line)
    match = re.fullmatch(rb"HTTP/1\.[01] ([1-5][0-9]{2})(?: [ -~]*)?\r\n", line)
    _check(match is not None)
    status = int(match.group(1))
    headers, seen = [], {}
    while True:
        line = reader.line(remaining)
        remaining -= len(line)
        if line == b"\r\n":
            break
        match = re.fullmatch(rb"([!#$%&'*+.^_`|~0-9A-Za-z-]+): *([ -~]*)\r\n", line)
        _check(match is not None)
        key, value = (x.decode("ascii") for x in match.groups())
        _check(key.lower() not in seen)
        seen[key.lower()] = value.strip()
        headers.append((key, value.strip()))
    # One exchange, one TLS connection. No redirects, 1xx chaining, or reuse.
    if status != 200:
        return status, headers, b""
    _check(seen.get("content-type", "").lower().replace(" ", "") in
           ("application/json", "application/json;charset=utf-8"))
    _check(seen.get("content-encoding", "identity").lower() == "identity")
    length, transfer = seen.get("content-length"), seen.get("transfer-encoding")
    if length is not None:
        _check(transfer is None and length.isascii() and length.isdecimal() and len(length) <= 10)
        length = int(length)
        _check(0 < length <= request.response_limit)
        return status, headers, reader.exact(length)
    _check(transfer is not None and transfer.lower() == "chunked")
    body = bytearray()
    framing = 16*1024
    for _ in range(4097):
        line = reader.line(min(32, framing))
        framing -= len(line)
        _check(re.fullmatch(rb"[0-9A-Fa-f]{1,8}\r\n", line) is not None)
        length = int(line[:-2], 16)
        if length == 0:
            # No trailers or extensions in this intentionally strict profile.
            _check(framing >= 2 and reader.exact(2) == b"\r\n" and bool(body))
            return status, headers, bytes(body)
        _check(length <= request.response_limit - len(body) and framing >= 2)
        body.extend(reader.exact(length))
        _check(reader.exact(2) == b"\r\n")
        framing -= 2
    raise policy.TransportError("Chunk count exceeded")


def _exchange(request, port, cafile, timeout):
    parsed = _validate(request)
    _check(type(port) is int and 1 <= port <= 65535)
    _check(type(timeout) in (float, int) and math.isfinite(timeout) and 0 < timeout <= 5)
    deadline = time.monotonic() + timeout
    context = ssl.create_default_context(cafile=cafile)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    _check(context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED)
    # No getaddrinfo, proxy discovery or DNS: numeric loopback only.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
        raw.settimeout(max(0.001, deadline - time.monotonic()))
        raw.connect(("127.0.0.1", port))
        with context.wrap_socket(raw, server_hostname=HOST) as tls:
            target = parsed.path + ("?" + parsed.query if parsed.query else "")
            head = (request.method + " " + target + " HTTP/1.1\r\nHost: " + HOST + "\r\n" +
                    "".join(k + ": " + v + "\r\n" for k, v in request.headers) + "\r\n")
            remaining = deadline - time.monotonic()
            _check(remaining > 0)
            tls.settimeout(remaining)
            tls.sendall(head.encode("ascii") + request.body)
            return _read_response(tls, deadline, request)


class BufferedResponse:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.body = status, headers, body
        self.offset = 0
        self.closed = False

    def read(self, size, timeout):
        _check(not self.closed and size > 0 and timeout > 0)
        part = self.body[self.offset:self.offset+size]
        self.offset += len(part)
        return part

    def close(self):
        self.closed = True
        self.body = b""


class LoopbackExchange:
    """Explicit test CA/port, no exposed destination parameter or live mode."""
    def __init__(self, port, cafile):
        _check(type(port) is int and 1 <= port <= 65535)
        self.port = port
        self.cafile = str(Path(cafile).resolve(strict=True))
        _check(Path(self.cafile).is_file())
        self.last_returncode = None
        self.last_worker_killed = False

    def __call__(self, request, timeout):
        _validate(request)
        _check(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 5)
        self.last_returncode = None
        self.last_worker_killed = False
        payload = asdict(request)
        payload["body"] = base64.b64encode(request.body).decode("ascii")
        raw = json.dumps({"request": payload, "port": self.port,
                          "cafile": self.cafile, "timeout": timeout}).encode("utf-8")
        _check(len(raw) <= MAX_INPUT)
        deadline = time.monotonic() + timeout
        root = Path(__file__).resolve().parents[1]
        # No inherited proxies, Python injection paths or SSL trust overrides.
        env = {"PATH": os.environ.get("PATH", ""), "LC_ALL": "C"}
        if os.name == "nt" and "SYSTEMROOT" in os.environ:
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        proc = subprocess.Popen([sys.executable, "-m", "scripts.rewetting_https_loopback", "--worker"],
                                cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL)
        try:
            output, _ = proc.communicate(raw, timeout=max(0.001, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            self.last_worker_killed = True
            proc.kill()
            proc.communicate(timeout=2)
            self.last_returncode = proc.returncode
            raise policy.TransportError("Loopback worker deadline; terminated") from None
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate(timeout=2)
            self.last_returncode = proc.returncode
        _check(proc.returncode == 0 and time.monotonic() <= deadline and len(output) <= MAX_OUTPUT)
        try:
            value = json.loads(output)
            body = base64.b64decode(value["body"], validate=True)
            _check(len(body) <= request.response_limit)
            return BufferedResponse(value["status"], value["headers"], body)
        except (ValueError, TypeError, KeyError):
            raise policy.TransportError("Invalid loopback worker output") from None


def _worker():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        _check(0 < len(raw) <= MAX_INPUT)
        data = json.loads(raw)
        fields = data["request"]
        fields["body"] = base64.b64decode(fields["body"], validate=True)
        fields["headers"] = tuple(tuple(x) for x in fields["headers"])
        request = policy.Request(**fields)
        status, headers, body = _exchange(request, data["port"], data["cafile"], data["timeout"])
        result = json.dumps({"status": status, "headers": headers,
                             "body": base64.b64encode(body).decode("ascii")}).encode("utf-8")
        _check(len(result) <= MAX_OUTPUT)
        sys.stdout.buffer.write(result)
        return 0
    except Exception:
        # Never disclose response data, request payload, paths or socket exceptions.
        return 1


if __name__ == "__main__":
    sys.exit(_worker() if sys.argv[1:] == ["--worker"] else 2)
