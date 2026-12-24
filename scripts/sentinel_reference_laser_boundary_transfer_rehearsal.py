"""Fixed synthetic two-file transfer/cleanup rehearsal; no live entrypoint.

Uses only invented byte streams, NOT ZIP/GPKG parsing, connector calls or
owner files. Models a POSIX local worker and a parent-owned staging directory.
A deadline observation is not a guarantee of OS I/O or connector cancellation.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_boundary_transfer_rehearsal"}')
    raise SystemExit(2)

import hashlib
import math
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import stat
import tempfile
import time

from scripts import sentinel_reference_laser_ftps_supervisor_rehearsal as supervisor

# No owner filenames or provider/URL/credentials accepted.
FIXTURES = (("fixture-archive.bin", b"fixture archive only\n" * 17),
            ("fixture-member.bin", b"fixture member only\n" * 31))
SCENARIOS = frozenset(("complete", "short", "overflow", "drift", "first_stall",
                       "second_stall", "after_receipt_stall", "crash",
                       "extra_artifact", "symlink", "receipt_missing"))
MAX_SECONDS = 10
CLEANUP_RESERVE = 1.5


def _identity(path):
    s = path.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_mode & 0o077:
        raise ValueError("private_stage_required")
    return s.st_dev, s.st_ino


def _worker(stage, scenario, attempts, accepted, marker):
    root = Path(stage)
    for i, (name, payload) in enumerate(FIXTURES):
        attempts[i] += 1
        data = payload
        if i == 1:
            if scenario == "short":
                data = data[:-1]
            elif scenario == "overflow":
                data += b"x"
            elif scenario == "drift":
                data = b"x" + data[1:]
        fd = os.open(root / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY
                     | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as target:
            # Write no more than the independently fixed per-object cap.
            for offset in range(0, len(data), 23):
                chunk = data[offset:offset + 23]
                if offset + len(chunk) > len(payload):
                    return
                target.write(chunk)
                if offset == 0 and scenario == ("first_stall" if i == 0 else "second_stall"):
                    target.flush()
                    marker.value = i + 1
                    time.sleep(60)
        if len(data) != len(payload) or hashlib.sha256(data).digest() != hashlib.sha256(payload).digest():
            return
    if scenario == "crash":
        os._exit(7)
    if scenario == "extra_artifact":
        (root / "unexpected.bin").write_bytes(b"fixture")
    if scenario == "symlink":
        (root / FIXTURES[1][0]).unlink()
        (root / FIXTURES[1][0]).symlink_to(FIXTURES[0][0])
    if scenario != "receipt_missing":
        accepted.value = 1
    if scenario == "after_receipt_stall":
        marker.value = 3
        time.sleep(60)


def _verify(root):
    if {p.name for p in root.iterdir()} != {name for name, _ in FIXTURES}:
        return False
    for name, expected in FIXTURES:
        path = root / name
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_mode & 0o077 or before.st_size != len(expected)):
            return False
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
            after = os.fstat(f.fileno())
            if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                return False
            if f.read(len(expected) + 1) != expected:
                return False
    return True


def rehearse_boundary_transfer(scenario="complete", timeout_seconds=MAX_SECONDS):
    """No caller paths, payloads, worker targets or real requests accepted.

    Parent reserves time for termination/reaping and cleans only its own
    observed stage identity after confirmed child exit. No accepted receipt
    if any step fails or is late. Filesystem cleanup itself may block.
    """
    report = dict(decision="HOLD", reason="fixture_rejected",
                  synthetic_accepted=False, worker_started=False,
                  worker_exit_confirmed=False, worker_handle_released=False,
                  synthetic_attempts=None, stall_marker=0, timed_out=False,
                  stage_cleanup_observed=False, completed_within_budget=False,
                  actual_transport_verified=False, actual_cleanup_verified=False,
                  actual_hard_deadline_verified=False, actual_source_read=False,
                  owner_approval_consumed=False, actual_cell_selected=False,
                  network_requests=0, raster_requests=0)
    if (type(scenario) is not str or scenario not in SCENARIOS
            or type(timeout_seconds) not in (int, float)
            or not math.isfinite(timeout_seconds)
            or not 2.5 <= timeout_seconds <= MAX_SECONDS):
        return report
    if os.name != "posix" or not shutil.rmtree.avoids_symlink_attacks:
        return dict(report, reason="fixture_platform_unsupported")
    end = time.monotonic() + timeout_seconds
    worker_end = end - CLEANUP_RESERVE
    root = process = identity = attempts = marker = None
    valid = False
    reason = "fixture_failed"
    try:
        root = Path(tempfile.mkdtemp(prefix="skog-boundary-transfer-fixture-"))
        identity = _identity(root)
        ctx = mp.get_context("spawn")
        attempts = ctx.RawArray("I", 2)
        accepted = ctx.RawValue("I", 0)
        marker = ctx.RawValue("I", 0)
        process = ctx.Process(target=_worker, args=(str(root), scenario, attempts, accepted, marker),
                              daemon=True)
        if time.monotonic() < worker_end:
            process.start()
            report["worker_started"] = True
            process.join(max(0, worker_end - time.monotonic()))
            if process.exitcode is None or time.monotonic() >= worker_end:
                report["timed_out"] = True
                reason = "fixture_worker_timeout"
            elif process.exitcode != 0:
                reason = "fixture_worker_failed"
            elif (accepted.value == 1 and list(attempts) == [1, 1]
                  and _identity(root) == identity and _verify(root)):
                valid = True
                reason = "fixture_transfer_verified"
            else:
                reason = "fixture_transfer_rejected"
        else:
            report["timed_out"] = True
            reason = "fixture_worker_timeout"
    except Exception:
        reason = "fixture_failed"
    finally:
        if process is not None:
            try:
                report["worker_started"] |= process.pid is not None
                if report["worker_started"]:
                    report["worker_exit_confirmed"] = supervisor._stop(process)
                    if report["worker_exit_confirmed"]:
                        report["synthetic_attempts"] = list(attempts)
                        report["stall_marker"] = marker.value
                if not report["worker_started"] or report["worker_exit_confirmed"]:
                    process.close()
                    report["worker_handle_released"] = True
            except Exception:
                reason = "fixture_cleanup_unverified"
        if root is not None and (not report["worker_started"] or report["worker_exit_confirmed"]):
            try:
                if identity is not None and _identity(root) == identity:
                    shutil.rmtree(root)
                    # lstat observes absence, not merely an inaccessible path.
                    try:
                        root.lstat()
                    except FileNotFoundError:
                        report["stage_cleanup_observed"] = True
            except Exception:
                pass
        report["completed_within_budget"] = time.monotonic() < end
        if not (report["worker_handle_released"] and report["stage_cleanup_observed"]
                and (not report["worker_started"] or report["worker_exit_confirmed"])):
            reason = "fixture_cleanup_unverified"
        elif not report["completed_within_budget"]:
            reason = "fixture_cleanup_late"
    report["reason"] = reason
    report["synthetic_accepted"] = valid and reason == "fixture_transfer_verified"
    return report
