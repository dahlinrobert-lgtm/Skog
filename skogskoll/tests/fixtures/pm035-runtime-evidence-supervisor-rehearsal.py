"""External offline supervisor for one exact inert worker, not a live runner.

Linux x86_64 local candidate, no real plan, socket transport, provider or
arbitrary command. Local measured limits are not GitHub host qualification.
"""
import hashlib
import json
import os
from pathlib import Path
import select
import signal
import stat
import subprocess
import sys
import tempfile
import time

WORKER_PIN = "b31184b72a15704d6339ae8d754c9d4453d48f027d0c88849b3efdef89e59564"
ARTIFACT = b"PM035-SYNTHETIC-SUPERVISOR-ONLY\n"
FILE_CAP = 4096
OUT_CAP = 4096
ERR_CAP = 1024
RSS_ACCEPT_KIB = 96 * 1024
WALL_MS = 3000
HANG_WALL_MS = 250
CLEANUP_MS = 1500
MODES = ("OK", "HANG", "CPU", "OUTPUT_OVERFLOW", "STDERR", "FILE_OVERFLOW",
         "BAD_RECEIPT", "WRONG_ARTIFACT", "NO_RECEIPT")
EXPECTED = {
    "schema": "pm035-supervisor-worker-v1", "synthetic_only": True,
    "socket_creation_denied": True, "socketpair_denied": True,
    "new_file_open_denied": True, "oversized_allocation_denied": True,
    "rlimits_readback": True, "seccomp_loaded": True,
}
EXPECTED_STDOUT = json.dumps(EXPECTED, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def ms(ns):
    return max(0, ns // 1_000_000)


def supported():
    return (sys.platform == "linux" and os.uname().machine == "x86_64"
            and hasattr(os, "wait4") and hasattr(os, "pread")
            and os.path.isabs(sys.executable) and os.path.isfile(sys.executable))


def report():
    return {"decision": "HOLD", "rehearsal_pass": False, "reason": "not_started",
            "child_started": False, "child_reaped": False, "artifact_cleaned": False,
            "deadline_hit": False, "kill_sent": False, "exit_code": None,
            "child_maxrss_kib": None, "stdout_bytes": 0, "stderr_bytes": 0,
            "artifact_bytes": None, "artifact_match": False, "receipt_match": False,
            "observed_worker_policy_receipt": False, "test_ready_observed": False, "wall_limit_ms": None,
            "elapsed_to_stop_ms": None, "cleanup_elapsed_ms": None,
            "total_elapsed_ms": None, "real_host_qualified": False,
            "real_transport_qualified": False, "execution_authorized": False,
            "acquisition_authorized": False, "runtime_qualified": False,
            "browser_authorized": False, "actual_provider_requests": 0,
            "actual_wire_bytes": None}


class _Monitor:
    def __init__(self, process, result):
        self.p, self.result = process, result
        self.status = None
        self.data = {"stdout": bytearray(), "stderr": bytearray()}
        self.streams = {process.stdout.fileno(): ("stdout", OUT_CAP),
                        process.stderr.fileno(): ("stderr", ERR_CAP)}
        for fd in self.streams:
            os.set_blocking(fd, False)

    def reap(self):
        if self.status is None:
            pid, status, usage = os.wait4(self.p.pid, os.WNOHANG)
            if pid == self.p.pid:
                self.status = status
                self.p.returncode = os.waitstatus_to_exitcode(status)
                self.result["child_reaped"] = True
                self.result["exit_code"] = self.p.returncode
                self.result["child_maxrss_kib"] = usage.ru_maxrss

    def read_ready(self, timeout):
        if not self.streams:
            time.sleep(timeout)
            return None
        ready, _, _ = select.select(list(self.streams), [], [], timeout)
        for fd in ready:
            name, cap = self.streams[fd]
            buf = self.data[name]
            try:
                raw = os.read(fd, min(4096, cap - len(buf) + 1))
            except BlockingIOError:
                continue
            if not raw:
                del self.streams[fd]
                continue
            buf.extend(raw)
            self.result[name + "_bytes"] = len(buf)
            if len(buf) > cap:
                return name + "_cap"
            if name == "stderr":
                return "worker_stderr"
        return None

    def monitor(self, deadline):
        while True:
            # Even a late successful child is HOLD if observed after deadline.
            now = time.monotonic_ns()
            if now >= deadline:
                self.result["deadline_hit"] = True
                return "wall_deadline"
            self.reap()
            now = time.monotonic_ns()
            if now >= deadline:
                self.result["deadline_hit"] = True
                return "wall_deadline"
            if self.status is not None and not self.streams:
                return "complete" if self.p.returncode == 0 else "worker_exit"
            reason = self.read_ready(min(0.02, (deadline - now) / 1e9))
            if reason:
                return reason

    def cleanup(self):
        start = time.monotonic_ns()
        try:
            self.reap()
            if self.status is None:
                # The exact direct child is still unreaped; its PID cannot
                # be reassigned. No unrelated process or process group signal.
                try:
                    os.kill(self.p.pid, signal.SIGKILL)
                    self.result["kill_sent"] = True
                except ProcessLookupError:
                    pass
                deadline = start + CLEANUP_MS * 1_000_000
                while self.status is None and time.monotonic_ns() < deadline:
                    self.reap()
                    if self.status is None:
                        time.sleep(0.005)
                self.reap()
        finally:
            self.p.stdout.close()
            self.p.stderr.close()
            self.result["cleanup_elapsed_ms"] = ms(time.monotonic_ns() - start)


def _check_artifact(fd, directory, result):
    info = os.fstat(fd)
    result["artifact_bytes"] = info.st_size
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or info.st_size > FILE_CAP or sorted(os.listdir(directory)) != ["receipt.bin"]):
        return False
    named = os.stat(Path(directory) / "receipt.bin", follow_symlinks=False)
    if (named.st_dev, named.st_ino) != (info.st_dev, info.st_ino):
        return False
    raw = os.pread(fd, FILE_CAP + 1, 0)
    return raw == ARTIFACT and len(raw) == info.st_size


def rehearse(worker_source, mode="OK"):
    """Run a single pinned, fixed synthetic child; immediately latch failure.

    The only mode argument selects predefined tests. The worker source must
    match the fixed public SHA; no arbitrary command/path/env/plan accepted.
    """
    require(type(worker_source) is bytes and hashlib.sha256(worker_source).hexdigest() == WORKER_PIN,
            "worker source pin")
    require(type(mode) is str and mode in MODES, "fixed test mode")
    result = report()
    started = time.monotonic_ns()
    wall = HANG_WALL_MS if mode == "HANG" else WALL_MS
    result["wall_limit_ms"] = wall
    if not supported():
        result["reason"] = "host_unsupported"
        return result
    directory = None
    fd = None
    process = None
    monitor = None
    reason = "host_or_start"
    artifact_ok = receipt_ok = False
    try:
        directory = tempfile.TemporaryDirectory(prefix="pm035-supervisor-")
        path = Path(directory.name) / "receipt.bin"
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        require(3 <= fd < 32, "descriptor range")
        deadline = started + wall * 1_000_000
        require(time.monotonic_ns() < deadline, "startup budget")
        process = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", "-c", worker_source.decode("utf-8"), mode, str(fd)],
            cwd=directory.name, env={"LANG": "C", "LC_ALL": "C"},
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            close_fds=True, pass_fds=(fd,), start_new_session=True,
        )
        result["child_started"] = True
        monitor = _Monitor(process, result)
        reason = monitor.monitor(deadline)
        result["elapsed_to_stop_ms"] = ms(time.monotonic_ns() - started)
    except Exception:
        reason = "host_or_monitor_failure"
    finally:
        cleanup_started = time.monotonic_ns()
        if process is not None:
            if monitor is None:
                # Construction failure: still reap or kill the owned child,
                # using the same cleanup protocol without pipe setup.
                monitor = object.__new__(_Monitor)
                monitor.p, monitor.result, monitor.status = process, result, None
            try:
                monitor.cleanup()
            except Exception:
                reason = "cleanup_failure"
        if fd is not None:
            try:
                artifact_ok = _check_artifact(fd, directory.name, result)
                result["artifact_match"] = artifact_ok
            except Exception:
                reason = "artifact_check_failure"
            finally:
                os.close(fd)
        if directory is not None:
            try:
                directory.cleanup()
                result["artifact_cleaned"] = not os.path.lexists(directory.name)
            except Exception:
                reason = "cleanup_failure"
        completed = time.monotonic_ns()
        result["cleanup_elapsed_ms"] = ms(completed - cleanup_started)
        result["total_elapsed_ms"] = ms(completed - started)
        if completed - cleanup_started > CLEANUP_MS * 1_000_000:
            reason = "cleanup_deadline_observed"
    if monitor is not None and hasattr(monitor, "data"):
        received = bytes(monitor.data["stdout"])
        receipt_ok = received == EXPECTED_STDOUT and not monitor.data["stderr"]
        if mode in ("HANG", "CPU"):
            result["test_ready_observed"] = received == ("PM035-SYNTHETIC-" + mode + "-READY\n").encode("ascii")
    # The receipt is from the exact locally executed worker, not independent
    # OS/host attestation. Equality does not grant provider execution.
    result["receipt_match"] = receipt_ok
    result["observed_worker_policy_receipt"] = receipt_ok and result["exit_code"] == 0
    if not result["child_reaped"] and result["child_started"]:
        reason = "cleanup_unverified"
    elif not result["artifact_cleaned"] and directory is not None:
        reason = "cleanup_unverified"
    elif reason == "complete":
        if not receipt_ok:
            reason = "receipt_mismatch"
        elif not artifact_ok:
            reason = "artifact_mismatch"
        elif type(result["child_maxrss_kib"]) is not int or not 0 < result["child_maxrss_kib"] <= RSS_ACCEPT_KIB:
            reason = "rss_acceptance"
        elif mode != "OK":
            reason = "unexpected_mode_completion"
        else:
            reason = "synthetic_complete"
            result["rehearsal_pass"] = True
    result["reason"] = reason
    return result
