"""Read-only local candidate inventory of one owner-supplied national mark ZIP.

No network calls, credentials, copies, extraction, source writes or archive deletion.
This is not a supplier delivery identity or geography acceptance gate.
Run on a trusted, quiescent local filesystem, outside cloud-sync folders.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import sys

from scripts import topografi50_national_mark_acquisition as mark

Error = mark.Error


def _fixed_windows_drive(path):
    if os.name == "nt":
        # Reject UNC/device paths and mapped remote drives before touching
        # the file. Fixed media is not proof of absence of cloud sync.
        import ctypes
        if len(path.drive) != 2 or not path.drive[0].isalpha() or path.drive[1] != ":":
            raise Error("local_drive_denied")
        get_drive_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW
        get_drive_type.argtypes = [ctypes.c_wchar_p]
        get_drive_type.restype = ctypes.c_uint
        if get_drive_type(path.anchor) != 3:  # DRIVE_FIXED
            raise Error("local_drive_denied")


def _safe_info(path, *, directory=False):
    info = path.lstat()  # do not follow the final entry
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & (0x400 | 0x1000)):  # reparse/offline
        raise Error("local_reparse_or_link_denied")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise Error("local_parent_not_directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_ino:
        raise Error("local_file_type_or_identity_denied")
    return info


def _path_info(path):
    for parent in reversed(path.parents):
        _safe_info(parent, directory=True)
    return _safe_info(path)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_nlink)


def _check_stable(file, path, original):
    observed = os.fstat(file.fileno())
    if (not stat.S_ISREG(observed.st_mode) or _identity(observed) != original
            or _identity(_path_info(path)) != original):
        raise Error("local_source_changed")


def _open_readonly(name, flags):
    # Read-only; no-follow and nonblocking where available. On Windows,
    # metadata checks are not a mandatory lock against a hostile writer.
    return os.open(name, flags | getattr(os, "O_NOFOLLOW", 0)
                   | getattr(os, "O_NONBLOCK", 0))


def _digest(file, length):
    file.seek(0)
    remaining = length
    digest = hashlib.sha256()
    while remaining:
        block = file.read(min(mark.CHUNK, remaining))
        if not block:
            raise Error("local_size_changed")
        digest.update(block)
        remaining -= len(block)
    if file.read(1):
        raise Error("local_size_changed")
    return digest.hexdigest()


def inventory(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != mark.TARGET
            or path.drive.startswith("\\")
            or any(ord(char) < 32 or ord(char) == 127 for char in str(path))):
        raise Error("local_path_denied")
    _fixed_windows_drive(path)
    info = _path_info(path)
    if info.st_size != mark.EXPECTED_BYTES:
        raise Error("local_size_mismatch")
    original = _identity(info)
    with open(path, "rb", opener=_open_readonly) as source:
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "hash_first",
                          "expected_bytes": mark.EXPECTED_BYTES}), flush=True)
        first = _digest(source, mark.EXPECTED_BYTES)
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "zip_central_only"}), flush=True)
        report = mark._zip_inventory_stream(source, mark.EXPECTED_BYTES)
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "hash_second"}), flush=True)
        second = _digest(source, mark.EXPECTED_BYTES)
        _check_stable(source, path, original)
        if first != second:
            raise Error("local_digest_mismatch")
        report.update({"status": "local_mark_candidate_inventory_complete",
                       "archive_bytes": mark.EXPECTED_BYTES, "sha256": first,
                       "two_local_hash_reads_equal": True,
                       "observed_file_identity_stable": True,
                       "supplier_delivery_identity_verified": False,
                       "supplier_checksum_verified": False,
                       "accepted_reference": False, "extracted": False,
                       "county_pilot_verified": False, "network_requests": 0,
                       "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-mark-inventory":
            raise Error("confirmation_required")
        report = inventory(sys.argv[2], confirmed=True)
        print(json.dumps(report, sort_keys=True), flush=True)
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_read_or_inventory_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
