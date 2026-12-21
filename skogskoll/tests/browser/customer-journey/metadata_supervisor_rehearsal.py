"""Linux/POSIX direct-child watchdog rehearsal with fixed artificial children.

No network worker, caller-supplied executable/arguments/environment or CLI.
This cannot authorize or attest a real metadata exchange or browser execution.
"""
import hashlib
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time

# Only this fixed fixture program may be launched. No imports of project modules,
# file paths, URLs, credentials or other input are passed to it.
FIXTURE = """import os, sys, time
mode = sys.argv[1]
if mode == "ok":
    if set(os.environ) != {"LANG", "LC_ALL"}:
        sys.exit(7)
    os.write(1, b"fixture-ok")
elif mode == "wrong":
    os.write(1, b"fixture-private")
elif mode == "nonzero":
    sys.exit(9)
elif mode == "stderr":
    os.write(2, b"fixture-private")
elif mode == "hang":
    time.sleep(20)
elif mode == "closed_hang":
    os.close(1)
    os.close(2)
    time.sleep(20)
elif mode == "flood":
    while True:
        os.write(1, b"x" * 4096)
elif mode == "exact_cap":
    os.write(1, b"x" * 128)
else:
    sys.exit(8)
"""
FIXTURE_SHA256 = "1e1a46c499c52299fa559cc1fb9b7e288972174943091f2cd0a50dde7702ef49"
MODES = frozenset({"ok", "wrong", "nonzero", "stderr", "hang", "closed_hang",
                   "flood", "exact_cap"})
EXPECTED = b"fixture-ok"
MAX_OUTPUT = 128
MAX_TIMEOUT_MS = 2000
CLEANUP_SECONDS = 1.0


def rehearse(mode, timeout_ms=1000):
    report = dict(schema="skogssikt-v1-metadata-supervisor-fixture-1",
                  status="hold", reason="invalid_scope", fixture_status="unverified",
                  child_started=False, child_reaped=False, kill_requested=False,
                  stdout_bytes_read=0, stderr_bytes_read=0, exit_zero=False,
                  elapsed_ms=None, fixture_sha256=FIXTURE_SHA256,
                  hard_deadline_verified=False, network_bytes_verified=False,
                  transport_verified=False, acquisition_authorized=False,
                  execution_authorized=False)
    if (type(mode) is not str or mode not in MODES or type(timeout_ms) is not int
            or not 1 <= timeout_ms <= MAX_TIMEOUT_MS):
        return report
    if sys.platform != "linux" or os.name != "posix":
        report["reason"] = "platform_unsupported"
        return report
    if hashlib.sha256(FIXTURE.encode("utf-8")).hexdigest() != FIXTURE_SHA256:
        report["reason"] = "fixture_digest_mismatch"
        return report
    binary = Path(sys.executable)
    if not binary.is_absolute() or not binary.is_file():
        report["reason"] = "interpreter_unavailable"
        return report
    start = time.monotonic_ns()
    deadline = start + timeout_ms * 1_000_000
    proc = None
    stdout = bytearray()

    def remaining():
        return (deadline - time.monotonic_ns()) / 1_000_000_000

    try:
        # The deadline covers observed elapsed startup, but Popen itself is not
        # interruptible by this loop. This is not a hard end-to-end guarantee.
        proc = subprocess.Popen([str(binary.resolve(strict=True)), "-I", "-S", "-B", "-c",
                                 FIXTURE, mode], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env={"LANG": "C", "LC_ALL": "C"}, cwd="/",
                                close_fds=True, start_new_session=True, shell=False)
        report["child_started"] = True
        report["reason"] = "fixture_deadline"
        with selectors.DefaultSelector() as selector:
            for stream, label in ((proc.stdout, "stdout"), (proc.stderr, "stderr")):
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, label)
            while selector.get_map():
                left = remaining()
                if left <= 0:
                    break
                events = selector.select(left)
                for key, _ in events:
                    if remaining() <= 0:
                        break
                    label = key.data
                    count = 1 if label == "stderr" else MAX_OUTPUT + 1 - len(stdout)
                    try:
                        chunk = os.read(key.fd, count)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(key.fileobj)
                    elif label == "stderr":
                        report["stderr_bytes_read"] += len(chunk)
                        report["reason"] = "stderr_output"
                        break
                    else:
                        stdout.extend(chunk)
                        report["stdout_bytes_read"] = len(stdout)
                        if len(stdout) > MAX_OUTPUT:
                            report["reason"] = "stdout_overflow"
                            break
                if report["reason"] != "fixture_deadline":
                    break
            else:
                # A child can close both pipes and continue to execute.
                left = remaining()
                if left > 0:
                    try:
                        code = proc.wait(timeout=left)
                        report["child_reaped"] = True
                        report["exit_zero"] = code == 0
                        if remaining() > 0:
                            report["reason"] = ("child_nonzero" if code else
                                                "unexpected_output" if stdout != EXPECTED
                                                else "fixture_pass")
                    except subprocess.TimeoutExpired:
                        pass
    except (OSError, ValueError, subprocess.SubprocessError):
        report["reason"] = "fixture_process_error"
    finally:
        if proc is not None:
            if not report["child_reaped"]:
                try:
                    if proc.poll() is None:
                        report["kill_requested"] = True
                        proc.kill()  # fixed direct child only; no descendant claim
                    proc.wait(timeout=CLEANUP_SECONDS)
                    report["child_reaped"] = True
                except (OSError, subprocess.SubprocessError):
                    report["reason"] = "cleanup_unverified"
            for stream in (proc.stdout, proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        report["reason"] = "cleanup_unverified"
        report["elapsed_ms"] = (time.monotonic_ns() - start) // 1_000_000
    if report["reason"] == "fixture_pass" and report["child_reaped"]:
        report["fixture_status"] = "passed"
    return report
