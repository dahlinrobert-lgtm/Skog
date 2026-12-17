"""Inactive production-transport candidate. No live invocation is enabled.

The private implementation is exercised only with injected/mocked dependencies.
A separate reviewed activation change is needed before a real source pilot.
Application address rules are not an OS/network firewall or proof of ownership.
"""
from __future__ import annotations

import base64
import ipaddress
import json
import math
import os
import socket
import ssl
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from scripts import rewetting_bounded_transport as policy
from scripts import rewetting_https_loopback as wire

LIVE_ENABLED = False
PORT = 443
MAX_ANSWERS = 32
# Conservative IPv4-only candidate: no transition, multicast or special ranges.
# is_global alone differs across Python versions and accepts multicast.
DENY = tuple(ipaddress.IPv4Network(x) for x in (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
    "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24",
    "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
    "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4",
))


def _require(condition):
    if not condition:
        raise policy.TransportError("Inactive live candidate rejected")


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    _require(math.isfinite(remaining) and remaining > 0)
    return remaining


def _validate_timeout(timeout):
    _require(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 5)


def _resolve(deadline):
    """Resolve the fixed authority once inside the disposable process.

    Every result must be acceptable before any connect. No alternative DNS,
    fallback, IPv6 or retries; select the first unique validated IPv4 address.
    """
    _remaining(deadline)
    answers = socket.getaddrinfo(wire.HOST, PORT, socket.AF_INET, socket.SOCK_STREAM,
                                 socket.IPPROTO_TCP)
    _remaining(deadline)
    _require(type(answers) is list and 1 <= len(answers) <= MAX_ANSWERS)
    addresses = []
    for item in answers:
        _require(type(item) is tuple and len(item) == 5)
        family, kind, proto, _, addr = item
        _require(family == socket.AF_INET and kind == socket.SOCK_STREAM and
                 proto == socket.IPPROTO_TCP and type(addr) is tuple and len(addr) == 2)
        host, port = addr
        _require(type(host) is str and type(port) is int and port == PORT)
        try:
            ip = ipaddress.IPv4Address(host)
        except ValueError:
            raise policy.TransportError("Invalid resolver address") from None
        _require(str(ip) == host and ip.is_global and not ip.is_multicast and
                 not ip.is_reserved and not any(ip in block for block in DENY))
        if host not in addresses:
            addresses.append(host)
    return (addresses[0], PORT)


def _context():
    # The worker environment excludes SSL_CERT_FILE/DIR, proxies and Python
    # injection paths. Platform trust and hostname verification are mandatory.
    ctx = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.set_alpn_protocols(["http/1.1"])
    _require(ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED)
    return ctx


def _exchange(request, timeout):
    """Private staged exchange. Never called by CI with real DNS or sockets."""
    parsed = wire._validate(request)
    _validate_timeout(timeout)
    deadline = time.monotonic() + timeout
    address = _resolve(deadline)
    context = _context()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as raw:
        raw.settimeout(_remaining(deadline))
        raw.connect(address)  # numeric tuple, no hostname re-resolution
        _require(raw.getpeername() == address)
        raw.settimeout(_remaining(deadline))
        with context.wrap_socket(raw, server_hostname=wire.HOST) as tls:
            _require(tls.getpeername() == address)
            _require(tls.selected_alpn_protocol() in (None, "http/1.1"))
            target = parsed.path + ("?" + parsed.query if parsed.query else "")
            head = (request.method + " " + target + " HTTP/1.1\r\nHost: " + wire.HOST + "\r\n" +
                    "".join(k + ": " + v + "\r\n" for k, v in request.headers) + "\r\n")
            tls.settimeout(_remaining(deadline))
            tls.sendall(head.encode("ascii") + request.body)
            result = wire._read_response(tls, deadline, request)
            _remaining(deadline)
            return result


def _environment():
    env = {"PATH": os.environ.get("PATH", ""), "LC_ALL": "C"}
    if os.name == "nt" and "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return env


def _run_worker(command, payload, timeout):
    """One bounded process covering resolver, trust, connect and response.

    The OS may delay startup/kill/reap; not a hard real-time guarantee.
    """
    _validate_timeout(timeout)
    _require(type(payload) is bytes and len(payload) <= wire.MAX_INPUT)
    deadline = time.monotonic() + timeout
    proc = subprocess.Popen(command, cwd=Path(__file__).resolve().parents[1],
                            env=_environment(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    try:
        try:
            output, _ = proc.communicate(payload, timeout=_remaining(deadline))
        except subprocess.TimeoutExpired:
            raise policy.TransportError("Resolver/exchange worker deadline") from None
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate(timeout=2)
    _require(proc.returncode == 0 and len(output) <= wire.MAX_OUTPUT)
    _remaining(deadline)
    return output


class LiveExchange:
    """Hard-disabled candidate, no runtime config or environment enables it."""
    def __call__(self, request, timeout):
        _require(LIVE_ENABLED is True)
        wire._validate(request)
        _validate_timeout(timeout)
        fields = asdict(request)
        fields["body"] = base64.b64encode(request.body).decode("ascii")
        payload = json.dumps({"request": fields, "timeout": timeout}).encode("utf-8")
        raw = _run_worker([sys.executable, "-m", "scripts.rewetting_live_exchange_candidate",
                           "--worker"], payload, timeout)
        try:
            value = json.loads(raw)
            body = base64.b64decode(value["body"], validate=True)
            _require(len(body) <= request.response_limit)
            return wire.BufferedResponse(value["status"], value["headers"], body)
        except (ValueError, KeyError, TypeError):
            raise policy.TransportError("Invalid worker response") from None


def _worker():
    if LIVE_ENABLED is not True:
        return 2
    try:
        raw = sys.stdin.buffer.read(wire.MAX_INPUT + 1)
        _require(0 < len(raw) <= wire.MAX_INPUT)
        data = json.loads(raw)
        fields = data["request"]
        fields["body"] = base64.b64decode(fields["body"], validate=True)
        fields["headers"] = tuple(tuple(x) for x in fields["headers"])
        status, headers, body = _exchange(policy.Request(**fields), data["timeout"])
        result = json.dumps({"status": status, "headers": headers,
                             "body": base64.b64encode(body).decode("ascii")}).encode("utf-8")
        _require(len(result) <= wire.MAX_OUTPUT)
        sys.stdout.buffer.write(result)
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    sys.exit(_worker() if sys.argv[1:] == ["--worker"] else 2)
