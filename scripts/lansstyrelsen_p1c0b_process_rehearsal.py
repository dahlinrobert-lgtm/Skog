"""P1c.0b: fixed synthetic local pipe + bounded POSIX child, no provider route.

Public runner accepts only fixed scenario names; worker stdin verifies synthetic identity.
No URL, user path, credentials or arbitrary commands.
Not network isolation, remote transfer qualification, or production parser.
"""
import base64
import errno
import gzip
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import tempfile
import time

from scripts import lansstyrelsen_p1c0a_synthetic_decode as a

MEM = 256 * 1024 * 1024
CPU = 4
FILE = 1024 * 1024
WALL = 8.0
RESPONSE_CAP = 2048
# One artificial sentinel byte only: valid envelope is exactly BASE64_CHARS.
WIRE_CAP = a.BASE64_CHARS + 1
CHUNK = 16384
CASES = ("valid", "truncated", "overlong", "mutated", "expansion", "json",
         "memory", "cpu", "file", "stall", "overresponse", "partial_response",
         "wrong_receipt", "exit_after_receipt")


def expected_report():
    return {"scope": "synthetic_only", "synthetic_raw_bytes": a.RAW_BYTES,
            "synthetic_base64_chars": a.BASE64_CHARS,
            "synthetic_decoded_bytes": a.DECODED_BYTES,
            "synthetic_features": 3, "synthetic_null_geometry": 1,
            "decision": "HOLD", "source_access_allowed": False,
            "private_access_allowed": False, "actual_transfer_allowed": False,
            "actual_content_parse_allowed": False, "production_allowed": False,
            "notifications_allowed": False}


def receipt(result, probe=None):
    return {"status": result, "probe": probe, "report": expected_report()
            if result == "SYNTHETIC_PASS" else None}


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"


def _limits(case):
    import resource
    cpu = 1 if case == "cpu" else CPU
    file = 1024 if case == "file" else FILE
    for kind, value in ((resource.RLIMIT_AS, MEM), (resource.RLIMIT_CPU, cpu),
                        (resource.RLIMIT_FSIZE, file)):
        resource.setrlimit(kind, (value, value))
        if resource.getrlimit(kind) != (value, value):
            raise RuntimeError("limit mismatch")


def _read_envelope():
    data = bytearray()
    while len(data) <= a.BASE64_CHARS:
        part = os.read(0, min(CHUNK, WIRE_CAP-len(data)))
        if not part:
            break
        data.extend(part)
    if len(data) != a.BASE64_CHARS:
        raise ValueError("envelope length")
    return bytes(data).decode("ascii")


def _emit(obj):
    sys.stdout.buffer.write(encode(obj))
    sys.stdout.buffer.flush()


def _worker(case):
    """Fixed test dispatch. Limits precede input reads (interpreter already started)."""
    if case not in CASES:
        return 2
    _limits(case)
    try:
        # Even artificial parser/probe cases receive the exact fixture envelope.
        raw = a.accept_synthetic_base64(_read_envelope())
        body = a._decode_single_member(raw)
        import hashlib
        if len(body) != a.DECODED_BYTES or hashlib.sha256(body).hexdigest() != a.DECODED_SHA256:
            raise ValueError("decoded identity")
        frame = a._strict_synthetic_frame(body)
        if frame != {"synthetic_features": 3, "synthetic_null_geometry": 1}:
            raise ValueError("fixture frame")
    except (ValueError, UnicodeError):
        _emit(receipt("ENVELOPE_HOLD"))
        return 0
    if case == "expansion":
        try:
            a._decode_single_member(gzip.compress(b"x" * (a.MAX_DECODED+1), mtime=0))
        except ValueError as exc:
            if str(exc) == "decoded cap":
                _emit(receipt("DECODE_CAP_HOLD"))
                return 0
        return 3
    if case == "json":
        try:
            a._strict_synthetic_frame(b'{"a":1,"a":2}')
        except ValueError as exc:
            if str(exc) == "duplicate JSON key":
                _emit(receipt("JSON_HOLD"))
                return 0
        return 3
    if case == "memory":
        try:
            bytearray(MEM * 2)
        except MemoryError:
            _emit(receipt("MEMORY_LIMIT", MEM))
            return 0
        return 3
    if case == "file":
        # Anonymous disposable synthetic file; limit applies to file, not pipes.
        with tempfile.TemporaryFile(buffering=0) as f:
            if f.write(b"x" * 2048) != 1024:
                return 3
            try:
                f.write(b"x")
            except OSError as exc:
                if exc.errno != errno.EFBIG or os.fstat(f.fileno()).st_size != 1024:
                    return 3
                _emit(receipt("FILE_LIMIT", 1024))
                return 0
        return 3
    if case == "cpu":
        while True:
            pass
    if case == "stall":
        time.sleep(20)
        return 3
    if case == "overresponse":
        sys.stdout.buffer.write(b"x" * (RESPONSE_CAP+1))
        sys.stdout.buffer.flush()
        return 0
    if case == "partial_response":
        sys.stdout.buffer.write(b'{"status":"SYNTHETIC_PASS"')
        sys.stdout.buffer.flush()
        return 0
    if case == "wrong_receipt":
        wrong = receipt("SYNTHETIC_PASS")
        wrong["report"]["actual_transfer_allowed"] = True
        _emit(wrong)
        return 0
    _emit(receipt("SYNTHETIC_PASS"))
    return 17 if case == "exit_after_receipt" else 0


def _payload(case):
    raw = a.fixture()
    if case == "mutated":
        raw = raw[:-30] + bytes([raw[-30] ^ 1]) + raw[-29:]
    payload = base64.b64encode(raw)
    if case == "truncated":
        payload = payload[:-4]
    if case == "overlong":
        payload += b"A"
    return payload


def _terminate(proc):
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.wait()


def _exchange(proc, payload, deadline):
    """Nonblocking parent pipe exchange, strict byte ceilings before accumulation."""
    sent, response = 0, bytearray()
    reason = None
    with selectors.DefaultSelector() as selector:
        for pipe, event in ((proc.stdin, selectors.EVENT_WRITE),
                            (proc.stdout, selectors.EVENT_READ)):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, event)
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                reason = "DEADLINE_HOLD"
                break
            for key, event in selector.select(remaining):
                pipe = key.fileobj
                if event == selectors.EVENT_WRITE:
                    try:
                        sent += os.write(pipe.fileno(), payload[sent:sent+CHUNK])
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        selector.unregister(pipe)
                        pipe.close()
                        continue
                    if sent == len(payload):
                        selector.unregister(pipe)
                        pipe.close()
                else:
                    try:
                        part = os.read(pipe.fileno(), min(CHUNK, RESPONSE_CAP+1-len(response)))
                    except BlockingIOError:
                        continue
                    if not part:
                        selector.unregister(pipe)
                        pipe.close()
                    else:
                        response.extend(part)
                        if len(response) > RESPONSE_CAP:
                            reason = "RESPONSE_CAP_HOLD"
                            break
            if reason:
                break
    if reason is None:
        try:
            proc.wait(timeout=max(0, deadline-time.monotonic()))
        except subprocess.TimeoutExpired:
            reason = "DEADLINE_HOLD"
    if reason is not None:
        _terminate(proc)
    return sent, bytes(response), reason


def run(case="valid"):
    """Only predefined synthetic scenarios, each exactly one child attempt."""
    if sys.platform != "linux" or type(case) is not str or case not in CASES:
        raise ValueError("Linux fixed synthetic scenario only")
    payload = _payload(case)
    if not 0 < len(payload) <= WIRE_CAP:
        raise ValueError("sender cap")
    # Minimal environment, no inherited application credentials. No OS network
    # sandbox claim. The child has a fixed module and no network calls.
    root = Path(__file__).resolve().parents[1]
    wall = 0.75 if case == "stall" else WALL
    deadline = time.monotonic() + wall
    proc = subprocess.Popen([sys.executable, "-B", "-m",
                             "scripts.lansstyrelsen_p1c0b_process_rehearsal", "--worker", case],
                            cwd=root, env={"PATH": os.defpath, "LANG": "C.UTF-8"},
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        sent, response, reason = _exchange(proc, payload, deadline)
        if reason is None:
            if proc.returncode != 0:
                reason = "EXIT_HOLD"
            elif sent != len(payload):
                reason = "INCOMPLETE_SEND_HOLD"
            else:
                # Compare exact encoded approved aggregate receipt, not a prefix or
                # merely parseable JSON. No bytes from child are returned to caller.
                allowed = {encode(receipt(status, probe)): status for status, probe in (
                    ("SYNTHETIC_PASS", None), ("ENVELOPE_HOLD", None),
                    ("DECODE_CAP_HOLD", None), ("JSON_HOLD", None),
                    ("MEMORY_LIMIT", MEM), ("FILE_LIMIT", 1024))}
                reason = allowed.get(response, "RECEIPT_HOLD")
                # A valid-looking but wrong scenario receipt cannot pass.
                expected = {"valid": "SYNTHETIC_PASS", "truncated": "ENVELOPE_HOLD",
                            "overlong": "ENVELOPE_HOLD", "mutated": "ENVELOPE_HOLD",
                            "expansion": "DECODE_CAP_HOLD", "json": "JSON_HOLD",
                            "memory": "MEMORY_LIMIT", "file": "FILE_LIMIT"}
                if reason != expected.get(case):
                    reason = "RECEIPT_HOLD"
        return {"case": case, "result": reason, "attempts": 1, "input_bytes": sent,
                "response_bytes": len(response), "exit_code": proc.returncode,
                "decision": "HOLD", "source_access_allowed": False,
                "private_access_allowed": False, "actual_transfer_allowed": False,
                "actual_content_parse_allowed": False, "production_allowed": False}
    finally:
        _terminate(proc)
        for pipe in (proc.stdin, proc.stdout):
            pipe.close()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        sys.exit(_worker(sys.argv[2]))
    if len(sys.argv) == 1:
        print(json.dumps([run(case) for case in CASES], indent=2))
    else:
        sys.exit(2)
