"""Inert direct-child fixture supervisor; no real report entrypoint.

Only caller-owned synthetic commands are supported at this stage. No shell,
real report stdin, retries, file discovery, connector or persistent output. This is a
bounded acceptance window, not a hard OS process-tree containment guarantee:
Popen, kernel termination and cleanup can block outside Python's control.
"""
import base64
import hashlib
import hmac
import json
import math
import os
import re
import subprocess
import threading
import time

from inventory_status_handoff import consume_status, MAX_BYTES

MAX_WIRE = 12288
MAX_SECONDS = 120
_FIELDS = {"decision", "byte_count", "sha256", "base64"}


def _hold(reason):
    return {"decision": "HOLD", "reason": reason, "receipt": None}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError()
        result[key] = value
    return result


def _validate(raw, now_utc):
    """Reconstruct only the four permitted receipt fields after byte replay."""
    try:
        # Exactly one ASCII JSON line, with optional single terminal CRLF/LF.
        line = raw.removesuffix(b"\n").removesuffix(b"\r") if raw.endswith(b"\n") else raw
        if not line or b"\r" in line or b"\n" in line:
            raise ValueError()
        obj = json.loads(line.decode("ascii"), object_pairs_hook=_unique)
        if type(obj) is not dict or set(obj) != _FIELDS or obj["decision"] != "candidate":
            raise ValueError()
        count, digest, encoded = obj["byte_count"], obj["sha256"], obj["base64"]
        if type(count) is not int or not 1 <= count <= MAX_BYTES:
            raise ValueError()
        if type(digest) is not str or re.fullmatch(r"[a-f0-9]{64}", digest) is None:
            raise ValueError()
        if type(encoded) is not str or len(encoded) != 4 * ((count + 2) // 3):
            raise ValueError()
        payload = base64.b64decode(encoded, validate=True)
        if (len(payload) != count or base64.b64encode(payload).decode("ascii") != encoded
                or not hmac.compare_digest(hashlib.sha256(payload).hexdigest(), digest)):
            raise ValueError()
        view = consume_status(payload, now_utc)
        if (view["report_state"] != "metadata_ready" or view["pilot_authorized"] is not False
                or any(row["status"] != "unknown" or row["reason"] not in
                       {"residency_evidence_missing", "candidate_not_observed", "scope_not_covered"}
                       for row in view["datasets"])):
            raise ValueError()
        return {"decision": "candidate", "reason": "synthetic_receipt_verified",
                "receipt": {"decision": "candidate", "byte_count": count,
                            "sha256": digest, "base64": encoded}}
    except (ValueError, TypeError, KeyError, RecursionError):
        return _hold("invalid_receipt")


class _Pipe:
    """Bound retained bytes, including overflow detection; never log raw output."""
    def __init__(self, stream, limit):
        self.data = bytearray()
        self.bad = threading.Event()
        self.done = threading.Event()
        self.thread = threading.Thread(target=self._read, args=(stream, limit), daemon=True)

    def _read(self, stream, limit):
        try:
            with stream:
                while True:
                    chunk = os.read(stream.fileno(), min(4096, limit + 1 - len(self.data)))
                    if not chunk:
                        break
                    if len(self.data) + len(chunk) > limit:
                        self.bad.set()
                        break
                    self.data.extend(chunk)
        except (OSError, ValueError):
            self.bad.set()
        finally:
            self.done.set()


class _Input:
    """Bounded private fixture input; never log data or exceptions."""
    def __init__(self, stream, payload):
        self.bad = threading.Event()
        self.done = threading.Event()
        self.thread = threading.Thread(target=self._write, args=(stream, payload), daemon=True)

    def _write(self, stream, payload):
        try:
            with stream:
                remaining = memoryview(payload)
                while remaining:
                    count = os.write(stream.fileno(), remaining[:4096])
                    if count <= 0:
                        raise OSError()
                    remaining = remaining[count:]
        except (OSError, ValueError):
            self.bad.set()
        finally:
            self.done.set()


_WORKER_FAILURES = {41: 'worker_runtime_rejected', 42: 'worker_stdin_rejected',
                    43: 'worker_frame_rejected', 44: 'worker_pin_rejected',
                    45: 'worker_compile_failed', 46: 'worker_source_load_failed',
                    47: 'worker_report_read_rejected', 48: 'worker_projection_rejected',
                    49: 'worker_receipt_write_failed', 50: 'worker_report_path_rejected'}


def supervise_fixture(command, now_utc, timeout=MAX_SECONDS, *, fixture_input=None,
                      fixture_diagnostics=False):
    """One direct child in synthetic tests only; no automatic retry.

    Deadline starts before Popen. Reserve a cleanup interval. Only release a
    receipt after zero exit, both EOFs, no stderr, completed joins and digest /
    consumer validation inside the deadline. Caller must supply a trusted
    fixture command, never an owner report path, path binding or secret.
    """
    if fixture_input is not None and (type(fixture_input) is not bytes or not 1 <= len(fixture_input) <= 131072):
        return _hold("invalid_fixture_scope")
    if (type(timeout) not in (int, float) or not math.isfinite(timeout)
            or not 0.1 <= timeout <= MAX_SECONDS
            or type(command) not in (list, tuple) or not command
            or any(type(arg) is not str or not arg or "\0" in arg for arg in command)
            or not os.path.isabs(command[0])):
        return _hold("invalid_fixture_scope")
    end = time.monotonic() + timeout
    work_end = end - min(3.0, timeout / 3)
    proc = None
    pipes = []
    writer = None
    reason = "child_failed"
    result = None
    try:
        proc = subprocess.Popen(command, shell=False, stdin=subprocess.PIPE if fixture_input is not None else subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                close_fds=True)
        pipes = [_Pipe(proc.stdout, MAX_WIRE), _Pipe(proc.stderr, 0)]
        for pipe in pipes:
            pipe.thread.start()
        if fixture_input is not None:
            writer = _Input(proc.stdin, fixture_input)
            writer.thread.start()
        endpoints = pipes + ([writer] if writer is not None else [])
        while time.monotonic() < work_end:
            if any(pipe.bad.is_set() for pipe in endpoints):
                reason = "output_rejected"
                break
            if proc.poll() is not None and all(pipe.done.is_set() for pipe in endpoints):
                if proc.returncode == 0:
                    result = _validate(bytes(pipes[0].data), now_utc)
                else:
                    reason = (_WORKER_FAILURES.get(proc.returncode, "child_failed")
                              if fixture_diagnostics is True else "child_failed")
                break
            time.sleep(min(0.01, max(0, work_end - time.monotonic())))
        else:
            reason = "deadline_exceeded"
    except (OSError, ValueError, RuntimeError):
        reason = "child_failed"
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=max(0, end - time.monotonic()))
            except (OSError, subprocess.TimeoutExpired):
                reason = "cleanup_unverified"
                result = None
            for pipe in pipes + ([writer] if writer is not None else []):
                if pipe.thread.ident is not None:
                    pipe.thread.join(max(0, end - time.monotonic()))
            if any(not pipe.done.is_set() for pipe in pipes + ([writer] if writer is not None else [])) or proc.poll() is None:
                reason = "cleanup_unverified"
                result = None
    if time.monotonic() >= end:
        return _hold("deadline_exceeded" if reason != "cleanup_unverified" else reason)
    if any(pipe.bad.is_set() for pipe in pipes + ([writer] if writer is not None else [])):
        return _hold("output_rejected")
    if result is not None:
        return result
    return _hold(reason)
