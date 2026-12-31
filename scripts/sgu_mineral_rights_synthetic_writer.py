"""MRR-004c2b: fixed Linux synthetic writer, no live acquisition.

Separate from the no-write host qualification. Per-file size and child
address-space ceilings are not aggregate filesystem quotas or RSS limits.
"""
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path(__file__).resolve()
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from scripts import sgu_mineral_rights_synthetic_host as host
from scripts import sgu_mineral_rights_synthetic_transfer as transfer

FILE_BYTES = transfer.MAX_COMPRESSED
BLOCK = b"MRR-synthetic-0123456789".ljust(64, b".") * 1024
PREFIX = "mrr004c2b-synthetic-"
CHECKS = ("limits_inherited", "allocation_rejected", "transfer_verified",
          "file_growth_rejected")
PARENT_CHECKS = CHECKS + ("parent_readback_verified",)


def _require(condition, code):
    host._require(condition, code)


def _argv():
    _require(sys.platform == "linux" and os.path.isfile(host.PRLIMIT)
             and os.access(host.PRLIMIT, os.X_OK), "unsupported_host")
    return [host.PRLIMIT, f"--as={host.AS_BYTES}:{host.AS_BYTES}",
            f"--fsize={FILE_BYTES}:{FILE_BYTES}", "--core=0:0",
            f"--cpu={host.CPU_SECONDS}:{host.CPU_SECONDS}", "--nofile=32:32",
            "--", sys.executable, "-I", "-B", str(SCRIPT), "--worker"]


def _receipt(result, reason, checks=None):
    return dict(result=result, reason=reason, checks=checks or {}, attempted=0,
                download_authorized=False, private_custody_verified=False,
                aggregate_disk_verified=False, rss_verified=False,
                baseline_authorized=False, source_activation=False,
                publication_authorized=False)


def _decode(raw):
    try:
        row = json.loads(raw.decode("ascii"), object_pairs_hook=host._unique_pairs)
    except (UnicodeError, ValueError, RecursionError):
        raise host._Hold("writer_receipt") from None
    _require(type(row) is dict and set(row) == set(CHECKS)
             and all(row[k] is True for k in CHECKS), "writer_receipt")
    return row


def _private_generated_dir(root):
    info = root.lstat()
    _require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
             and stat.S_IMODE(info.st_mode) == 0o700, "temp_mode")


def _expected_digest():
    digest = hashlib.sha256()
    for _ in range(FILE_BYTES // len(BLOCK)):
        digest.update(BLOCK)
    return digest.digest()


def _parent_readback(root, end):
    _private_generated_dir(root)
    _require(os.listdir(root) == [transfer.NAME], "unexpected_temp_entries")
    path = root / transfer.NAME
    info = path.lstat()
    _require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
             and stat.S_IMODE(info.st_mode) == 0o600 and info.st_nlink == 1
             and info.st_size == FILE_BYTES, "writer_file_metadata")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        _require((opened.st_dev, opened.st_ino, opened.st_size, opened.st_mode,
                  opened.st_uid, opened.st_nlink) ==
                 (info.st_dev, info.st_ino, info.st_size, info.st_mode,
                  info.st_uid, info.st_nlink), "writer_file_metadata")
        digest = hashlib.sha256()
        remaining = FILE_BYTES
        while remaining:
            part = transfer._read(stream, min(transfer.CHUNK, remaining), end)
            _require(part, "parent_readback_length")
            digest.update(part)
            remaining -= len(part)
        _require(not transfer._read(stream, 1, end), "parent_readback_length")
        _require(digest.digest() == _expected_digest(), "parent_readback_hash")
    transfer._deadline(end)


def rehearse_writer():
    """Only creates a disposable generated fixture; no path parameter."""
    try:
        argv = _argv()
        with tempfile.TemporaryDirectory(prefix=PREFIX) as directory:
            root = Path(directory)
            _private_generated_dir(root)
            end = time.monotonic() + host.WALL_SECONDS
            checks = _decode(host._bounded_child(
                argv, directory, wall_seconds=end-time.monotonic()))
            _parent_readback(root, end)
            checks["parent_readback_verified"] = True
        transfer._deadline(end)
        return _receipt("PASS", "synthetic_writer_limits_only", checks)
    except (host._Hold, transfer._Hold) as exc:
        return _receipt("HOLD", str(exc))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return _receipt("HOLD", "writer_host_or_io")


def _worker():
    import resource
    expected = {
        resource.RLIMIT_AS: (host.AS_BYTES, host.AS_BYTES),
        resource.RLIMIT_CPU: (host.CPU_SECONDS, host.CPU_SECONDS),
        resource.RLIMIT_FSIZE: (FILE_BYTES, FILE_BYTES),
        resource.RLIMIT_CORE: (0, 0), resource.RLIMIT_NOFILE: (32, 32),
    }
    _require(all(resource.getrlimit(k) == v for k, v in expected.items()),
             "writer_limits_missing")
    root = Path.cwd()
    _private_generated_dir(root)
    _require(root.name.startswith(PREFIX) and os.environ.get("TMPDIR") == str(root)
             and not os.listdir(root), "writer_root")
    os.umask(0o077)
    try:
        bytearray(host.AS_BYTES + 1)
    except MemoryError:
        pass
    else:
        raise host._Hold("allocation_not_rejected")

    _require(FILE_BYTES % len(BLOCK) == 0, "fixture_size")
    body = BLOCK * (FILE_BYTES // len(BLOCK))
    header = (f"HTTP/1.1 200 Fixture\r\nContent-Type: application/zip\r\n"
              f"Content-Length: {FILE_BYTES}\r\n\r\n").encode("ascii")
    end = time.monotonic() + host.WALL_SECONDS
    with io.BytesIO(header + body) as stream:
        status, fields = transfer._headers(stream, end)
        _require(status == 200 and transfer._length(fields) == FILE_BYTES, "fixture_header")
        transfer._stage(stream, root, FILE_BYTES, end)
    # Try exactly one byte past the kernel-enforced per-file ceiling; no
    # alternate file or expansion. Parent independently verifies unchanged bytes.
    fd = os.open(root / transfer.NAME, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
    try:
        try:
            os.write(fd, b"x")
        except OSError as exc:
            _require(exc.errno == errno.EFBIG, "file_growth_not_rejected")
        else:
            raise host._Hold("file_growth_not_rejected")
        _require(os.fstat(fd).st_size == FILE_BYTES, "file_growth_not_rejected")
    finally:
        os.close(fd)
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
    receipt = rehearse_writer()
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["result"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
