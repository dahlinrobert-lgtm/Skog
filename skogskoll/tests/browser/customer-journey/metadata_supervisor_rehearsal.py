"""Linux/POSIX direct-child watchdog rehearsal with fixed artificial children.

No network worker, caller-supplied executable/arguments/environment or CLI.
This cannot authorize or attest a real metadata exchange or browser execution.
"""
import hashlib
import os
from pathlib import Path
import selectors
import re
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
IPC_FIXTURE = """import os, sys, time, json
stage, binding, mode = int(sys.argv[1]), sys.argv[2], sys.argv[3]
if set(os.environ) != {"LANG", "LC_ALL"}:
    sys.exit(7)
if mode == "hang":
    time.sleep(20)
if mode == "flood":
    while True:
        os.write(1, b"x" * 4096)
if mode == "nonzero":
    sys.exit(9)
rows = [{'status': 200, 'media_type': 'application/vnd.oci.image.index.v1+json', 'content_digest': 'sha256:865729d1b421682d6451e1d70e4a5288360d3d57d74dbe8414f985fdd488c523', 'body_b64': 'eyJzY2hlbWFWZXJzaW9uIjoyLCJtZWRpYVR5cGUiOiJhcHBsaWNhdGlvbi92bmQub2NpLmltYWdlLmluZGV4LnYxK2pzb24iLCJtYW5pZmVzdHMiOlt7Im1lZGlhVHlwZSI6ImFwcGxpY2F0aW9uL3ZuZC5vY2kuaW1hZ2UubWFuaWZlc3QudjEranNvbiIsInNpemUiOjQwMSwiZGlnZXN0Ijoic2hhMjU2OmYwM2Q0MDExZjU2OTIyMWQxNmQzNzk5MGViYzdiNWM1NmVmZGYzYmRmYjljMWNlNjA3MTMwMWQ2ODhlNWY1MjEiLCJwbGF0Zm9ybSI6eyJvcyI6ImxpbnV4IiwiYXJjaGl0ZWN0dXJlIjoiYW1kNjQifX1dfQ==', 'body_sha256': '865729d1b421682d6451e1d70e4a5288360d3d57d74dbe8414f985fdd488c523'}, {'status': 200, 'media_type': 'application/vnd.oci.image.manifest.v1+json', 'content_digest': 'sha256:f03d4011f569221d16d37990ebc7b5c56efdf3bdfb9c1ce6071301d688e5f521', 'body_b64': 'eyJzY2hlbWFWZXJzaW9uIjoyLCJtZWRpYVR5cGUiOiJhcHBsaWNhdGlvbi92bmQub2NpLmltYWdlLm1hbmlmZXN0LnYxK2pzb24iLCJjb25maWciOnsibWVkaWFUeXBlIjoiYXBwbGljYXRpb24vdm5kLm9jaS5pbWFnZS5jb25maWcudjEranNvbiIsInNpemUiOjEyMywiZGlnZXN0Ijoic2hhMjU2OmFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWEifSwibGF5ZXJzIjpbeyJtZWRpYVR5cGUiOiJhcHBsaWNhdGlvbi92bmQub2NpLmltYWdlLmxheWVyLnYxLnRhcitnemlwIiwic2l6ZSI6MTIzLCJkaWdlc3QiOiJzaGEyNTY6YmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYmJiYiJ9XX0=', 'body_sha256': 'f03d4011f569221d16d37990ebc7b5c56efdf3bdfb9c1ce6071301d688e5f521'}, {'status': 200, 'media_type': 'application/json', 'content_digest': None, 'body_b64': 'eyJpbmZvIjp7Im5hbWUiOiJwbGF5d3JpZ2h0IiwidmVyc2lvbiI6IjEuNjYuMCIsInlhbmtlZCI6ZmFsc2UsInJlcXVpcmVzX3B5dGhvbiI6Ij49My45IiwicmVxdWlyZXNfZGlzdCI6WyJmaXh0dXJlLWRlcD09MSJdfSwidXJscyI6W3siZmlsZW5hbWUiOiJwbGF5d3JpZ2h0LTEuNjYuMC1weTMtbm9uZS1tYW55bGludXgxX3g4Nl82NC53aGwiLCJwYWNrYWdldHlwZSI6ImJkaXN0X3doZWVsIiwieWFua2VkIjpmYWxzZSwic2l6ZSI6MTAwLCJkaWdlc3RzIjp7InNoYTI1NiI6ImNjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2NjY2MifX1dfQ==', 'body_sha256': '36ad9eb0d649c98ea5d3a2f892cafe5a740df9fc4fa7f8bec4fa720bb1407a5c'}]
record = dict(rows[stage], schema="fixture-ipc-1", stage=stage, binding=binding)
if mode == "wrong_binding":
    record["binding"] = "0" * 64
if mode == "wrong_body":
    record["body_sha256"] = "0" * 64
if mode == "bad_status":
    record["status"] = 401
payload = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("ascii")
frame = len(payload).to_bytes(4, "big") + payload
if mode == "truncated":
    frame = frame[:-1]
if mode == "trailing":
    frame += b"x"
while frame:
    sent = os.write(1, frame)
    frame = frame[sent:]
"""
IPC_FIXTURE_SHA256 = "ad404227604b5309143aa95ebd4cc63e6f021c3a039d3ce7c2e124d365f0d725"
IPC_MAX_OUTPUT = 4096
IPC_MODES = frozenset({"ok", "hang", "flood", "nonzero", "wrong_binding", "wrong_body", "bad_status", "truncated", "trailing"})


def _run(profile, args, timeout_ms):
    if profile == "watchdog":
        program, pin, cap = FIXTURE, FIXTURE_SHA256, MAX_OUTPUT
    elif profile == "ipc":
        program, pin, cap = IPC_FIXTURE, IPC_FIXTURE_SHA256, IPC_MAX_OUTPUT
    else:
        raise ValueError("invalid fixture profile")
    report = dict(schema="skogssikt-v1-metadata-supervisor-fixture-1",
                  status="hold", reason="invalid_scope", fixture_status="unverified",
                  child_started=False, child_reaped=False, kill_requested=False,
                  stdout_bytes_read=0, stderr_bytes_read=0, exit_zero=False,
                  elapsed_ms=None, fixture_sha256=pin,
                  hard_deadline_verified=False, network_bytes_verified=False,
                  transport_verified=False, acquisition_authorized=False,
                  execution_authorized=False)
    valid_args = (type(args) is tuple and (
        (profile == "watchdog" and len(args) == 1 and type(args[0]) is str and args[0] in MODES)
        or (profile == "ipc" and len(args) == 3 and type(args[0]) is str and args[0] in ("0", "1", "2")
            and type(args[1]) is str and re.fullmatch("[0-9a-f]{64}", args[1])
            and type(args[2]) is str and args[2] in IPC_MODES)))
    if not valid_args or type(timeout_ms) is not int or not 1 <= timeout_ms <= MAX_TIMEOUT_MS:
        return report, None
    if sys.platform != "linux" or os.name != "posix":
        report["reason"] = "platform_unsupported"
        return report, None
    if hashlib.sha256(program.encode("utf-8")).hexdigest() != pin:
        report["reason"] = "fixture_digest_mismatch"
        return report, None
    binary = Path(sys.executable)
    if not binary.is_absolute() or not binary.is_file():
        report["reason"] = "interpreter_unavailable"
        return report, None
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
                                 program, *args], stdin=subprocess.DEVNULL,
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
                    count = 1 if label == "stderr" else cap + 1 - len(stdout)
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
                        if len(stdout) > cap:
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
                                                "unexpected_output" if profile == "watchdog" and stdout != EXPECTED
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
    return report, bytes(stdout) if report["fixture_status"] == "passed" and profile == "ipc" else None


def rehearse(mode, timeout_ms=1000):
    """Preserve the previous fixed watchdog report interface."""
    report, _ = _run("watchdog", (mode,), timeout_ms)
    return report


def rehearse_ipc(stage, binding, mode="ok", timeout_ms=1000):
    """Fixed artificial IPC worker only; raw result private to integration."""
    if type(stage) is not int or stage not in range(3):
        stage = "invalid"
    return _run("ipc", (str(stage), binding, mode), timeout_ms)
