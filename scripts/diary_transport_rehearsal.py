"""D2.2d: disposable POSIX fake transport; never a source client."""
from dataclasses import dataclass
import fcntl
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time

from scripts.diary_collection_budget_rehearsal import CAPS, PER_ATTEMPT_RESERVE

# A constant worker, with only invented scenarios; no URL, input data or network.
_WORKER = """
import os, sys, time
case = sys.argv[1]
if case == 'stall':
    time.sleep(10)
elif case == 'slow_body':
    os.write(1, b'200\\n')
    time.sleep(10)
elif case == 'malformed':
    os.write(1, b'bad')
elif case == 'nonzero':
    os.write(1, b'200\\nabc')
    sys.exit(7)
elif case == 'oversized':
    os.write(1, b'200\\n' + b'x' * 16000)
elif case == 'maximum':
    os.write(1, b'200\\n' + b'x' * 7987)
elif case.startswith('status'):
    os.write(1, case[6:].encode('ascii') + b'\\n')
else:
    os.write(1, b'200\\nabc')
"""
_SCENARIOS = frozenset({
    "ok", "stall", "slow_body", "malformed", "nonzero", "oversized",
    "maximum", "status403", "status429", "status500", "status503", "status302",
})
_REQUEST_BYTES = 8  # invented outbound token; not OS/process/HTTP bytes
_KINDS = frozenset({"navigation", "postback", "search", "page", "asset"})
_PARTITIONS = ("date_only", "phrase_month")


@dataclass(frozen=True)
class Attempt:
    partition: str
    kind: str
    scenario: str = "ok"


@dataclass(frozen=True)
class Receipt:
    outcome: str
    reason: str
    attempts: tuple[int, int]
    counted_bytes: tuple[int, int]
    live_acquisition_allowed: bool = False
    coverage_complete: bool = False
    cursor_advance_allowed: bool = False
    notification_allowed: bool = False
    deletion_allowed: bool = False


class _Hold(Exception):
    pass


def _lease(root: Path, grant: str) -> int:
    """Same trusted disposable directory/inode for all synthetic workflows.

    Lock is held for the whole session; never unlink lock or grant markers.
    Marker is create-only and fsynced before any worker dispatch. No retry
    after crash or failure under the same grant, even if no request occurred.
    """
    fd = os.open(root / "session.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise _Hold("session_busy") from exc
        try:
            marker = os.open(root / ("used-" + grant), os.O_CREAT | os.O_EXCL |
                             os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        except FileExistsError as exc:
            raise _Hold("grant_consumed") from exc
        try:
            os.write(marker, b"synthetic-only\n")
            os.fsync(marker)
        finally:
            os.close(marker)
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        return fd
    except BaseException:
        os.close(fd)
        raise


def _dispatch(scenario: str, deadline: float, counted: list[int], idx: int) -> None:
    """Read an actual bounded local pipe; keep one byte as reject sentinel.

    Request token counted on attempted spawn; bytes counted on parent reads,
    including frame/error/sentinel. No claim about unread worker output.
    """
    counted[idx] += _REQUEST_BYTES
    room = PER_ATTEMPT_RESERVE - _REQUEST_BYTES
    proc = subprocess.Popen(
        [sys.executable, "-I", "-S", "-c", _WORKER, scenario],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    header = bytearray()
    try:
        fd = proc.stdout.fileno()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise _Hold("deadline")
            if time.monotonic() >= deadline:
                raise _Hold("deadline")
            chunk = os.read(fd, min(256, room))
            if not chunk:
                break
            counted[idx] += len(chunk)
            room -= len(chunk)
            if room == 0:
                raise _Hold("byte_sentinel")
            if len(header) < 4:
                header.extend(chunk[:4-len(header)])
                if len(header) == 4 and header != b"200\n":
                    raise _Hold("status_or_frame")
        try:
            status = proc.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired as exc:
            raise _Hold("deadline") from exc
        if time.monotonic() >= deadline:
            raise _Hold("deadline")
        if header != b"200\n" or status != 0:
            raise _Hold("incomplete_worker")
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdout.close()


def run(root: Path, grant: str, steps: tuple[Attempt, ...], *,
        session_seconds: float = 4.0, request_seconds: float = 1.0) -> Receipt:
    """Test only; caller owns a trusted disposable directory, not arbitrary IO."""
    attempts, counted = [0, 0], [0, 0]

    def receipt(reason: str, complete=False):
        return Receipt("SYNTHETIC_TRANSPORT_COMPLETE" if complete else "HOLD",
                       reason, tuple(attempts), tuple(counted))

    if (type(grant) is not str or not re.fullmatch(r"[a-z0-9_-]{1,48}", grant)
            or type(steps) is not tuple or not 1 <= len(steps) <= 24
            or type(session_seconds) not in (int, float)
            or type(request_seconds) not in (int, float)
            or not 0 < session_seconds <= 4 or not 0 < request_seconds <= 1):
        return receipt("invalid_envelope")
    deadline = time.monotonic() + session_seconds
    lease = None
    try:
        lease = _lease(root, grant)
        for step in steps:
            if (type(step) is not Attempt or type(step.partition) is not str
                    or step.partition not in _PARTITIONS
                    or type(step.kind) is not str or step.kind not in _KINDS
                    or type(step.scenario) is not str or step.scenario not in _SCENARIOS):
                raise _Hold("unplanned_or_retry")
            idx = _PARTITIONS.index(step.partition)
            slots, cap = CAPS[step.partition]
            if attempts[idx] >= slots or counted[idx] + PER_ATTEMPT_RESERVE > cap:
                raise _Hold("partition_budget")
            now = time.monotonic()
            if now >= deadline:
                raise _Hold("deadline")
            attempts[idx] += 1
            _dispatch(step.scenario, min(deadline, now + request_seconds), counted, idx)
        return receipt("all_fake_attempts_returned", complete=True)
    except _Hold as exc:
        return receipt(str(exc))
    except OSError:
        return receipt("local_io")
    finally:
        if lease is not None:
            os.close(lease)
