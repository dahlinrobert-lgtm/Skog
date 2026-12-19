"""Offline-only supervisor of one trusted, synthetic read-session worker.

Reuses the read budget and response guard; no Azure client, credentials,
network or production entry point. Spawn is a lifecycle boundary, not a
sandbox. Only fixed fixtures are accepted, not arbitrary workers/commands.
The parent accepts a fixed-size receipt only after a timely clean child exit.
No blocking pipe receive or lock held by a terminated worker is required.
"""
from __future__ import annotations

import hashlib
import multiprocessing as mp
import os
import signal
import struct
import time
from dataclasses import dataclass
from enum import IntEnum

from scripts.lantmateriet_pinned_read_budget import (
    Chunk, Head, MAX_CHUNK, Policy, ReadBudget, VerificationReceipt, verify_package,
)
from scripts.lantmateriet_pinned_response_guard import EnvelopePolicy, ResponseGuard

_SIZE = MAX_CHUNK + 13
_NAME = "deliveries/supervisor-fixture/packages/9768.zip"
_ETAG = '"supervisor-fixture"'
_SHA = hashlib.sha256(b"a" * MAX_CHUNK + b"b" * 13).hexdigest()
_PACKET = struct.Struct("!8s32sIIII")
_MAGIC = b"SKOGREAD"
_GRACE = 0.5
_CASES = frozenset({"ok", "block-read", "block-close", "block-after-result",
                    "ignore-terminate", "short-body", "partial-result",
                    "wrong-result", "missing-result", "crash-after-result"})


class Phase(IntEnum):
    STARTING = 0
    VERIFYING = 1
    BLOCKED_READ = 2
    BLOCKED_CLOSE = 3
    RESULT = 4
    BLOCKED_EXIT = 5


@dataclass(frozen=True)
class SupervisionResult:
    status: str
    phase: Phase
    exit_code: int | None
    elapsed_ms: int
    receipt: VerificationReceipt | None = None


def _block():
    # Deliberately never cooperate with the local response deadline.
    while True:
        time.sleep(60)


class _Body:
    def __init__(self, data, fault, phase):
        self.data, self.offset = data, 0
        self.fault, self.phase = fault, phase

    def read(self, count):
        if self.fault in ("block-read", "ignore-terminate"):
            self.phase.value = Phase.BLOCKED_READ
            _block()
        result = self.data[self.offset:self.offset + count]
        self.offset += len(result)
        return result

    def close(self):
        if self.fault == "block-close":
            self.phase.value = Phase.BLOCKED_CLOSE
            _block()


class _Source:
    def __init__(self, budget, guard, fault, phase):
        self.b, self.g, self.fault, self.phase = budget, guard, fault, phase

    def head(self, name):
        self.g.before_dispatch("HEAD")
        self.b.reserve("HEAD", name)
        self.g.accept(200, [("ETag", _ETAG), ("Content-Length", str(_SIZE))],
                      _Body(b"", "ok", self.phase))
        return Head(_SIZE, _ETAG)

    def read_at(self, name, etag, offset, length):
        self.g.before_dispatch("GET", offset=offset, length=length)
        self.b.reserve("GET", name, etag=etag, offset=offset, length=length)
        data = (b"a" if offset == 0 else b"b") * length
        if self.fault == "short-body":
            data = data[:-1]
        headers = [("ETag", _ETAG), ("Content-Length", str(length)),
                   ("Content-Range", f"bytes {offset}-{offset+length-1}/{_SIZE}")]
        return Chunk(self.g.accept(206, headers, _Body(data, self.fault, self.phase)), etag)


def _pack(receipt):
    return _PACKET.pack(_MAGIC, bytes.fromhex(receipt.sha256), receipt.bytes_verified,
                        receipt.forwarded_requests, receipt.reserved_range_bytes,
                        receipt.largest_chunk_bytes)


def _expected():
    return VerificationReceipt(_SHA, _SIZE, _ETAG, 3, _SIZE, MAX_CHUNK)


def _worker(case, phase, packet):
    # No external input, secrets, file paths or SDK transports.
    if case == "ignore-terminate":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    phase.value = Phase.VERIFYING
    try:
        budget = ReadBudget(name=_NAME, expected_bytes=_SIZE, expected_etag=_ETAG,
                            policy=Policy(3, _SIZE, MAX_CHUNK, 1))
        guard = ResponseGuard(budget, EnvelopePolicy(30_000_000_000, 8, 1024, _SIZE))
        receipt = verify_package(_Source(budget, guard, case, phase), budget,
                                 expected_sha256=_SHA)
        result = _pack(receipt)
    except Exception:
        # Fixed nonzero exit; do not emit worker exception contents.
        os._exit(74)
    if case == "missing-result":
        return
    if case == "partial-result":
        packet[:12] = result[:12]
        return
    if case == "wrong-result":
        result = result[:-1] + bytes([result[-1] ^ 1])
    packet[:] = result
    phase.value = Phase.RESULT
    if case == "crash-after-result":
        os._exit(75)
    if case == "block-after-result":
        phase.value = Phase.BLOCKED_EXIT
        _block()


def _reap(process):
    """Bounded terminate/kill escalation for this direct child only.

    The caller must HOLD if exit cannot be confirmed. OS process creation,
    signaling, scheduling and join itself are not hard-real-time operations.
    """
    if process.exitcode is not None:
        process.join(0)
        return True
    for action in (process.terminate, process.kill):
        try:
            action()
        except (OSError, ValueError):
            pass
        process.join(_GRACE)
        if process.exitcode is not None:
            return True
    return False


def rehearse(case: str, *, deadline_ms: int = 5000) -> SupervisionResult:
    """Start exactly one fixed worker; the wall-clock budget includes startup.

    A result observed at/after the deadline is rejected even if the worker
    might have exited earlier. Cleanup has its own bounded grace periods.
    No retry, activation or promotion is possible from these test receipts.
    """
    if (type(case) is not str or case not in _CASES
            or type(deadline_ms) is not int or not 100 <= deadline_ms <= 10000
            or (case == "ignore-terminate" and os.name != "posix")):
        raise ValueError("invalid synthetic supervisor fixture")
    started = time.monotonic_ns()
    deadline = started + deadline_ms * 1_000_000
    ctx = mp.get_context("spawn")
    # Fixed shared record, one writer, no locks, no deserialized child objects.
    packet = ctx.RawArray("B", _PACKET.size)
    phase = ctx.RawValue("B", Phase.STARTING)
    process = ctx.Process(target=_worker, args=(case, phase, packet), daemon=True)
    status, receipt, code, observed_phase = "SUPERVISOR_ERROR", None, None, Phase.STARTING
    try:
        if time.monotonic_ns() >= deadline:
            return SupervisionResult("DEADLINE", Phase.STARTING, None,
                                     (time.monotonic_ns() - started) // 1_000_000)
        process.start()
        remaining = max(0, deadline - time.monotonic_ns()) / 1e9
        process.join(remaining)
        if time.monotonic_ns() >= deadline or process.exitcode is None:
            status = "DEADLINE"
        elif (process.exitcode != 0 or phase.value != Phase.RESULT
                or bytes(packet) != _pack(_expected())):
            status = "REJECTED"
        elif time.monotonic_ns() < deadline:
            status, receipt = "VERIFIED", _expected()
        else:
            status = "DEADLINE"
    except (OSError, RuntimeError):
        status, receipt = "SUPERVISOR_ERROR", None
    finally:
        if process.pid is not None:
            # Phase is diagnostic only; acceptance depends on complete record
            # and timely normal exit, not a live process's phase marker.
            observed_phase = Phase(phase.value)
            try:
                reaped = _reap(process)
            except (OSError, ValueError):
                reaped = False
            if reaped:
                code = process.exitcode
                process.close()
            else:
                status, receipt = "CLEANUP_UNCONFIRMED", None
        else:
            process.close()
    return SupervisionResult(status, observed_phase, code,
                             (time.monotonic_ns() - started) // 1_000_000, receipt)
