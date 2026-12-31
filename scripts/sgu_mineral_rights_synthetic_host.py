"""MRR-004b2: Linux process resource rehearsal, only generated fixtures.

No source URL, external input, private storage target, or live execution path.
RLIMIT_AS is address space, not RSS; RLIMIT_FSIZE is per regular file.
No claim of a filesystem/network/native-code sandbox.
"""
import errno
import json
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time

AS_BYTES = 256 * 1024 * 1024
CPU_SECONDS = 10
WALL_SECONDS = 15
OUTPUT_BYTES = 4096
PRLIMIT = "/usr/bin/prlimit"
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path(__file__).resolve()
CHECKS = (
    "limits_inherited", "allocation_rejected", "file_growth_rejected",
    "fixture_pass", "fixture_counts_match",
)


class _Hold(ValueError):
    pass


def _receipt(result, reason, checks=None):
    return {"result": result, "reason": reason, "checks": checks or {},
            "download_authorized": False, "source_activation": False,
            "private_custody_verified": False, "baseline_authorized": False,
            "publication_authorized": False}


def _require(condition, code):
    if not condition:
        raise _Hold(code)


def _argv():
    _require(sys.platform == "linux" and os.path.isfile(PRLIMIT)
             and os.access(PRLIMIT, os.X_OK), "unsupported_host")
    return [PRLIMIT, f"--as={AS_BYTES}:{AS_BYTES}", "--fsize=0:0", "--core=0:0",
            f"--cpu={CPU_SECONDS}:{CPU_SECONDS}", "--nofile=32:32", "--",
            sys.executable, "-I", "-B", str(SCRIPT), "--worker"]


def _kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _bounded_child(argv, workdir, wall_seconds=WALL_SECONDS):
    """Private test seam: fixed argv at the production-free call site."""
    deadline = time.monotonic() + wall_seconds
    process = subprocess.Popen(
        argv, cwd=workdir, env={"HOME": workdir, "TMPDIR": workdir, "LANG": "C.UTF-8"},
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        close_fds=True, start_new_session=True,
    )
    completed = False
    try:
        output = bytearray()
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while True:
                remaining = deadline - time.monotonic()
                _require(remaining > 0 and selector.select(remaining), "worker_timeout")
                chunk = os.read(process.stdout.fileno(), OUTPUT_BYTES + 1 - len(output))
                if not chunk:
                    break
                output.extend(chunk)
                _require(len(output) <= OUTPUT_BYTES, "worker_output_bound")
        remaining = deadline - time.monotonic()
        _require(remaining > 0, "worker_timeout")
        try:
            code = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise _Hold("worker_timeout") from None
        _require(code == 0, "worker_nonzero")
        completed = True
        return bytes(output)
    finally:
        try:
            if not completed:
                _kill_group(process)
                process.wait(timeout=2)
        finally:
            process.stdout.close()


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "worker_receipt")
        result[key] = value
    return result


def _decode(raw):
    try:
        packet = json.loads(raw.decode("ascii"), object_pairs_hook=_unique_pairs)
    except (UnicodeError, ValueError, RecursionError):
        raise _Hold("worker_receipt") from None
    _require(type(packet) is dict and set(packet) == set(CHECKS)
             and all(packet[key] is True for key in CHECKS), "worker_receipt")
    return packet


def rehearse_host():
    """Only starts a fixed resource-limited generated-fixture worker."""
    try:
        argv = _argv()
        with tempfile.TemporaryDirectory(prefix="mrr004b2-synthetic-") as workdir:
            directory = os.stat(workdir, follow_symlinks=False)
            _require(stat.S_ISDIR(directory.st_mode) and directory.st_uid == os.getuid()
                     and stat.S_IMODE(directory.st_mode) == 0o700, "temp_mode")
            checks = _decode(_bounded_child(argv, workdir))
            _require(not os.listdir(workdir), "unexpected_temp_entries")
        return _receipt("PASS", "synthetic_process_limits_only", checks)
    except _Hold as exc:
        return _receipt("HOLD", str(exc))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return _receipt("HOLD", "host_or_worker_failure")


def _worker():
    # The worker cannot run the fixture until its actual inherited ceilings match.
    import resource
    import runpy
    expected = {
        resource.RLIMIT_AS: (AS_BYTES, AS_BYTES),
        resource.RLIMIT_CPU: (CPU_SECONDS, CPU_SECONDS),
        resource.RLIMIT_FSIZE: (0, 0), resource.RLIMIT_CORE: (0, 0),
        resource.RLIMIT_NOFILE: (32, 32),
    }
    _require(all(resource.getrlimit(key) == value for key, value in expected.items()),
             "worker_limits_missing")
    try:
        bytearray(AS_BYTES + 1)
    except MemoryError:
        allocation_rejected = True
    else:
        allocation_rejected = False
    _require(allocation_rejected, "allocation_not_rejected")
    # Prove a one-byte regular-file write fails, with no retained payload.
    # This zero-length synthetic probe is not a storage/custody qualification.
    name = "synthetic-zero-byte-probe"
    fd = os.open(name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    growth_rejected = False
    try:
        try:
            os.write(fd, b"x")
        except OSError as exc:
            growth_rejected = exc.errno == errno.EFBIG
        growth_rejected = growth_rejected and os.fstat(fd).st_size == 0
    finally:
        os.close(fd)
        os.unlink(name)
    _require(growth_rejected, "file_growth_not_rejected")

    # Exact fixed checked-out paths; no external file argument or source read.
    sys.path.insert(0, str(ROOT))
    from scripts import sgu_mineral_rights_gpkg_contract as contract
    fixture = runpy.run_path(str(ROOT / "tests/test_sgu_mineral_rights_gpkg_contract.py"))
    receipt = contract.rehearse_gpkg_package(fixture["package"](fixture["make_db"]()))
    _require(receipt == {
        "result": "PASS", "reason": "synthetic_gpkg_profile_only",
        "synthetic_counts": dict(zip(contract.LAYERS, range(4))),
        "download_authorized": False, "source_activation": False,
        "publication_authorized": False, "baseline_authorized": False,
    }, "fixture_failed")
    print(json.dumps(dict.fromkeys(CHECKS, True), sort_keys=True))


def main():
    if sys.argv[1:] == ["--worker"]:
        try:
            _worker()
        except (OSError, ValueError, RuntimeError, ImportError, MemoryError):
            return 2
        return 0
    if sys.argv[1:]:
        return 2
    receipt = rehearse_host()
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["result"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
