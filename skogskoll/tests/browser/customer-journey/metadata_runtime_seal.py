"""Offline byte-identity review of the synthetic worker source and local Python.

No subprocess, socket, install, trust-store access, or live worker activation.
Matching byte identity is not immutability, trusted runtime or authorization.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

SOURCE_REVISION = "13b4f143c56b964b403762a8f6b8ffb0ae95a6d3"
# filename, exact byte count, Git blob SHA-1, independent SHA-256.
PINS = (
    ("metadata_ipc_rehearsal.py", 5140, "8c2da0a1096be293751106654c29e8b3f2b71d27",
     "80291251ac934ac9914b1c6bab751221dfdf11d1b07942832906d532ea35323a"),
    ("metadata_supervisor_rehearsal.py", 11140, "730605f2bf65795fc2de6590a2daa2f92c15b4f5",
     "2ffe32aeb49376d853dfa603a57cb1f77dbaafca0e3877dfb5fab79edc59faf3"),
    ("metadata_transport_candidate.py", 7316, "bd39d5c633417e8a69d47e0da0a4110e406ceb19",
     "f432c62bc4901f8a468c05e3f1fac7d280107b39d6effc6821156be3c5bdebc4"),
    ("review_runtime_metadata.py", 9538, "87b782347497d785f75b890dcef7bd377b5196c0",
     "a26b86d816190cdd3c7fa5bfda571f5934fb468f1f9219d49e942e95b55c4ecc"),
)
MAX_SOURCE_BYTES = 64 * 1024
MAX_RUNTIME_BYTES = 64 * 1024 * 1024
RUNTIME_FIELDS = {"sha256", "bytes", "python_version", "platform", "machine"}


class SealHold(ValueError):
    """Fixed reason codes only."""


def need(test, reason):
    if not test:
        raise SealHold(reason)


def state(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size,
            s.st_mtime_ns, s.st_ctime_ns)


def _identity_fd(fd, max_size, exact_size=None):
    """Bounded regular single-link file read with before/after descriptor identity."""
    before = os.fstat(fd)
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "file_type")
    need(0 < before.st_size <= max_size and
         (exact_size is None or before.st_size == exact_size), "file_size")
    sha = hashlib.sha256()
    blob = hashlib.sha1(b"blob " + str(before.st_size).encode("ascii") + b"\0")
    count = 0
    while count < before.st_size:
        chunk = os.read(fd, min(65536, before.st_size-count))
        need(bool(chunk), "file_short")
        count += len(chunk)
        sha.update(chunk)
        blob.update(chunk)
    need(not os.read(fd, 1), "file_grew")
    need(state(os.fstat(fd)) == state(before), "file_changed")
    return dict(bytes=count, sha256=sha.hexdigest(), git_blob=blob.hexdigest()), before


def _exact_names(dirfd):
    names = {row[0] for row in PINS}
    count = 0
    with os.scandir(dirfd) as entries:
        for entry in entries:
            count += 1
            need(count <= len(PINS) and entry.name in names, "stage_scope")
            names.remove(entry.name)
    need(not names, "stage_scope")


def review_sources(stage):
    report = dict(source_status="unverified", verified_files=0, verified_bytes=0,
                  source_revision=SOURCE_REVISION, reason="source_unreadable")
    dirfd = None
    try:
        # Descriptor-relative no-follow opens; the caller explicitly selects the
        # staging directory. Ancestor path trust and future immutability are not attested.
        dirfd = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        initial = os.fstat(dirfd)
        _exact_names(dirfd)
        witnessed = {}
        for name, size, blob, sha256 in PINS:
            entry = os.stat(name, dir_fd=dirfd, follow_symlinks=False)
            need(stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1, "file_type")
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         dir_fd=dirfd)
            try:
                need(state(os.fstat(fd)) == state(entry), "source_replaced")
                observed, before = _identity_fd(fd, MAX_SOURCE_BYTES, size)
                need(observed["git_blob"] == blob and observed["sha256"] == sha256, "source_digest")
                need(state(os.stat(name, dir_fd=dirfd, follow_symlinks=False)) == state(before),
                     "source_replaced")
                witnessed[name] = state(before)
                report["verified_files"] += 1
                report["verified_bytes"] += size
            finally:
                os.close(fd)
        _exact_names(dirfd)
        for name, previous in witnessed.items():
            need(state(os.stat(name, dir_fd=dirfd, follow_symlinks=False)) == previous,
                 "source_changed_after_read")
        need(state(os.fstat(dirfd)) == state(initial), "stage_changed")
        need(state(os.stat(stage, follow_symlinks=False)) == state(initial), "stage_replaced")
        report.update(source_status="byte_match", reason="source_bytes_match")
    except SealHold as exc:
        report["reason"] = str(exc)
    except (OSError, ValueError, TypeError):
        pass
    finally:
        if dirfd is not None:
            os.close(dirfd)
    return report


def local_runtime_observation():
    """Observe current Linux executable bytes, not a publisher or runtime trust proof."""
    need(sys.platform == "linux" and os.name == "posix", "platform_unsupported")
    path = Path(sys.executable)
    need(path.is_absolute(), "runtime_path")
    resolved = path.resolve(strict=True)
    fd = os.open(resolved, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        actual = os.stat("/proc/self/exe")
        need(state(os.fstat(fd)) == state(actual), "runtime_process_identity")
        observed, before = _identity_fd(fd, MAX_RUNTIME_BYTES)
        need(state(os.stat("/proc/self/exe")) == state(before)
             and state(os.stat(resolved, follow_symlinks=False)) == state(before)
             and path.resolve(strict=True) == resolved, "runtime_replaced")
        return dict(sha256=observed["sha256"], bytes=observed["bytes"],
                    python_version=".".join(str(x) for x in sys.version_info[:3]),
                    platform=sys.platform, machine=os.uname().machine)
    finally:
        os.close(fd)


def valid_runtime_pin(pin):
    return (type(pin) is dict and set(pin) == RUNTIME_FIELDS
            and type(pin["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", pin["sha256"])
            and type(pin["bytes"]) is int and 0 < pin["bytes"] <= MAX_RUNTIME_BYTES
            and type(pin["python_version"]) is str and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", pin["python_version"])
            and pin["platform"] == "linux" and pin["machine"] == "x86_64")


def review_seal(stage, expected_runtime=None):
    report = dict(schema="skogssikt-v1-metadata-execution-seal-1", status="hold",
                  source_status="unverified", runtime_status="unverified",
                  reason="platform_unsupported", verified_files=0, verified_bytes=0,
                  source_revision=SOURCE_REVISION,
                  runtime_observation=None, immutability_verified=False,
                  runtime_trust_verified=False, dependency_closure_verified=False,
                  hard_deadline_verified=False, network_bytes_verified=False,
                  transport_verified=False, acquisition_authorized=False,
                  execution_authorized=False)
    if sys.platform != "linux" or os.name != "posix":
        return report
    if expected_runtime is not None and not valid_runtime_pin(expected_runtime):
        report["reason"] = "invalid_runtime_pin"
        return report
    report.update(review_sources(stage))
    if report["source_status"] != "byte_match":
        return report
    try:
        observed = local_runtime_observation()
        need(valid_runtime_pin(observed), "runtime_observation_invalid")
        report["runtime_observation"] = observed
        report.update(runtime_status="observed_unpinned", reason="independent_runtime_pin_required")
        if expected_runtime is not None:
            if observed != expected_runtime:
                report.update(runtime_status="pin_mismatch", reason="runtime_pin_mismatch")
            else:
                report.update(runtime_status="byte_match", reason="runtime_trust_and_live_gates_pending")
    except SealHold as exc:
        report["reason"] = str(exc)
    except (OSError, ValueError, TypeError):
        report["reason"] = "runtime_unreadable"
    return report
