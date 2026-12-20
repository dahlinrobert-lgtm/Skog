"""Inert ARM census execution rehearsal. No live transport, auth or CLI.

Only public synthetic scope/fixture signer and an in-process byte stream in a
spawned child are supported. A signed fixture disposition is NOT owner approval.
The parent owns a local create-only reservation; never delete or retry it.
"""
from dataclasses import dataclass
import io
import multiprocessing as mp
import os
from pathlib import Path
import re
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_azure_anchor_census_plan import (
    Scope, Observation, Rejected, requests, plan_digest, reduce_observations,
    MAX_BODY, MAX_TOTAL, PER_REQUEST_SECONDS, WINDOW_SECONDS, _canonical,
)

_DOMAIN = b"skog/synthetic-arm-census-execution/v1\x00"
_PUBLIC = bytes.fromhex("11fd45714f88a20def29308b6fc2bb3f997717c74c059dbaf3bf5dadc6cf960a")
_SUB = "11111111-1111-1111-1111-111111111111"
_SCOPE = ("22222222-2222-2222-2222-222222222222", _SUB,
          "33333333-3333-3333-3333-333333333333",
          "/subscriptions/" + _SUB + "/resourceGroups/synthetic-rg/providers/Microsoft.Storage/storageAccounts/syntheticaccount",
          "synthetic-container")
_CHUNK = 8192
_CLEANUP_SECONDS = 1.0
_CASES = ("ok", "before", "read", "after", "crash", "ignore_term")


@dataclass(frozen=True)
class Disposition:
    revision: str
    per_request_ms: int
    total_ms: int
    signature: bytes


@dataclass(frozen=True)
class Reply:
    status: int
    body: bytes
    case: str = "ok"


def disposition_bytes(scope, revision, per_request_ms, total_ms):
    if (type(scope) is not Scope
            or (scope.tenant, scope.subscription, scope.principal,
                scope.account_id, scope.container) != _SCOPE
            or type(revision) is not str or re.fullmatch(r"[0-9a-f]{40}", revision) is None
            or type(per_request_ms) is not int or not 1 <= per_request_ms <= PER_REQUEST_SECONDS * 1000
            or type(total_ms) is not int or not per_request_ms <= total_ms <= WINDOW_SECONDS * 1000):
        raise Rejected("invalid synthetic execution parameters")
    return _DOMAIN + _canonical({
        "plan": plan_digest(scope), "revision": revision, "per_request_ms": per_request_ms,
        "total_ms": total_ms, "fixture_only": True, "owner_authorized": False,
        "cleanup_seconds": int(_CLEANUP_SECONDS),
    })


def _verify(scope, disposition, expected_revision):
    if type(disposition) is not Disposition or disposition.revision != expected_revision:
        raise Rejected("invalid fixture disposition")
    raw = disposition_bytes(scope, disposition.revision, disposition.per_request_ms, disposition.total_ms)
    if type(disposition.signature) is not bytes or len(disposition.signature) != 64:
        raise Rejected("invalid fixture signature")
    try:
        Ed25519PublicKey.from_public_bytes(_PUBLIC).verify(disposition.signature, raw)
    except InvalidSignature:
        raise Rejected("invalid fixture signature") from None
    if not scope.not_before <= time.time() < scope.expires:
        raise Rejected("fixture disposition outside window")


def _reserve_marker(root, name, raw):
    # Shared create-only primitive; only fixed hex names in two disjoint
    # fixture namespaces. No recovery, deletion or alternative path.
    if (type(name) is not str
            or re.fullmatch(r"[a-f0-9]{32}\.(?:hold|challenge-hold)", name) is None
            or type(raw) is not bytes
            or re.fullmatch(rb"[a-f0-9]{64}", raw) is None):
        raise Rejected("invalid reservation marker")
    try:
        path = Path(root)
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise OSError()
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            if not os.path.samestat(os.fstat(fd), path.stat()):
                raise OSError()
            marker = os.open(name,
                             os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                             0o600, dir_fd=fd)
            try:
                if os.write(marker, raw) != len(raw):
                    raise OSError()
                os.fsync(marker)
            finally:
                os.close(marker)
            os.fsync(fd)
        finally:
            os.close(fd)
    except (OSError, ValueError, TypeError, RuntimeError):
        raise Rejected("reservation unavailable or consumed") from None


def _reserve(root, scope):
    # Scope nonce is reserved across plan/revision changes in this directory.
    _reserve_marker(root, scope.nonce + ".hold", plan_digest(scope).encode("ascii"))


def _worker(scope, ordinal, request_sha, reply, packet, state):
    # Terminal fixture only: one simulated response, no URLs, sockets,
    # credentials, callbacks or external subprocesses. No reservation handle. The planned digest is checked before fixture admission.
    if (type(ordinal) is not int or not 0 <= ordinal < len(requests(scope))
            or requests(scope)[ordinal].digest != request_sha):
        return
    if reply.case == "ignore_term":
        import signal
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        state[0] = 1
        time.sleep(3600)
    if reply.case == "before":
        time.sleep(3600)
    state[0] = 1
    if reply.case == "crash":
        os._exit(9)
    state[1] = reply.status
    if reply.status != 200:
        state[0] = 2
        return
    stream = io.BytesIO(reply.body)
    length = 0
    while True:
        if reply.case == "read":
            time.sleep(3600)
        chunk = stream.read(min(_CHUNK, MAX_BODY + 1 - length))
        if not chunk:
            break
        if length + len(chunk) > MAX_BODY:
            state[2] = MAX_BODY + 1
            state[0] = 3
            return
        packet[length:length + len(chunk)] = chunk
        length += len(chunk)
    state[2] = length
    state[0] = 2
    if reply.case == "after":
        time.sleep(3600)


def _one(ctx, scope, ordinal, request_sha, reply, deadline, *, worker=_worker):
    packet = ctx.RawArray("B", MAX_BODY)
    state = ctx.RawArray("i", 3)
    process = ctx.Process(target=worker, args=(scope, ordinal, request_sha, reply, packet, state))
    started = False
    timely = False
    try:
        if time.monotonic() >= deadline:
            return ("deadline", None, None, False, True)
        process.start()
        started = True
        process.join(max(0, deadline - time.monotonic()))
        timely = not process.is_alive() and time.monotonic() < deadline
    except (OSError, ValueError, RuntimeError):
        return ("process_error", None, None, started, False)
    finally:
        if started and process.is_alive():
            process.terminate()
            process.join(_CLEANUP_SECONDS)
            if process.is_alive():
                process.kill()
                process.join(_CLEANUP_SECONDS)
    if process.is_alive():
        return ("cleanup_unconfirmed", None, None, started, False)
    try:
        if not timely:
            return ("deadline", None, None, started, True)
        if process.exitcode != 0:
            return ("process_error", None, None, started, True)
        phase, status, length = state[:]
        if phase == 3 and length == MAX_BODY + 1:
            return ("response_budget_exceeded", None, None, started, True)
        if phase == 4:
            return ("invalid_wire", None, None, started, True)
        if phase == 5:
            return ("tls_rejected", None, None, started, True)
        if phase != 2 or not 100 <= status <= 599 or not 0 <= length <= MAX_BODY:
            return ("invalid_result", None, None, started, True)
        return ("observed", status, bytes(packet[:length]), started, True)
    finally:
        process.close()


def execute_fixture(scope, disposition, expected_revision, reservation_root, replies):
    """Run fixed synthetic plan with bounded direct-child observations.

    Raw responses are private in memory; only the existing sanitized reducer
    plus fixed execution diagnostics are returned. Never releases HOLD.
    """
    _verify(scope, disposition, expected_revision)
    if type(replies) not in (tuple, list):
        raise Rejected("invalid fixture sequence")
    replies = tuple(replies)
    if (len(replies) != len(requests(scope))
            or any(type(r) is not Reply or type(r.status) is not int
                   or not 100 <= r.status <= 599 or type(r.body) is not bytes
                   or len(r.body) > MAX_BODY + 1 or type(r.case) is not str or r.case not in _CASES for r in replies)):
        raise Rejected("invalid terminal fixture")
    return _execute_verified(scope, disposition, reservation_root, replies, _worker)


def _execute_verified(scope, disposition, reservation_root, replies, worker):
    """Private shared supervisor; public fixture entry points verify first."""
    deadline = time.monotonic() + disposition.total_ms / 1000
    _reserve(reservation_root, scope)
    ctx = mp.get_context("spawn")
    obs = []
    attempts = 0
    cleanup = True
    halt = None
    for ordinal, (req, reply) in enumerate(zip(requests(scope), replies)):
        remaining = scope.expires - time.time()
        if remaining <= 0 or time.monotonic() >= deadline:
            halt = "deadline"
            break
        now = time.monotonic()
        result, status, raw, started, cleanup = _one(
            ctx, scope, ordinal, req.digest, reply, min(deadline, now + disposition.per_request_ms / 1000, now + remaining), worker=worker)
        attempts += int(started)
        if result != "observed":
            halt = result
            break
        stamp = int(time.time())
        if not scope.not_before <= stamp < scope.expires or time.monotonic() >= deadline:
            halt = "deadline"
            break
        if obs and stamp < obs[-1].observed_at:
            halt = "clock_regressed"
            break
        if sum(len(o.body) for o in obs) + len(raw) > MAX_TOTAL:
            halt = "response_budget_exceeded"
            break
        obs.append(Observation(plan_digest(scope), req.digest, stamp, status, raw))
        report = reduce_observations(scope, obs)
        if report["stop"] not in (None, "missing_observations"):
            halt = report["stop"]
            break
    report = reduce_observations(scope, obs)
    return {**report, "fixture_attempts_started": attempts, "fixture_execution_stop": halt,
            "direct_child_cleanup_confirmed": cleanup, "fixture_disposition_verified": True,
            "live_dispatch": False, "owner_authorized": False, "release": False, "decision": "HOLD"}
