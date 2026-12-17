"""Read-only local candidate inventory of one owner-supplied national or Norrbotten mark ZIP.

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
COUNTY_TARGET = "mark_ln25.zip"
MAX_COUNTY_BYTES = 1024**3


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
    elif (not stat.S_ISREG(info.st_mode)
          or (os.name != "nt" and (info.st_nlink != 1 or not info.st_ino))):
        raise Error("local_file_type_or_identity_denied")
    return info


def _path_info(path):
    for parent in reversed(path.parents):
        _safe_info(parent, directory=True)
    return _safe_info(path)


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_nlink)


def _windows_handle_identity(file):
    # Compare like-for-like native handle metadata rather than Python's
    # platform-dependent lstat/fstat representations. FILE_ID_INFO carries
    # a 128-bit file identifier as well as a volume serial.
    import ctypes
    from ctypes import wintypes
    import msvcrt

    class FileId(ctypes.Structure):
        _fields_ = [("volume", ctypes.c_uint64), ("file_id", ctypes.c_ubyte * 16)]

    class Basic(ctypes.Structure):
        _fields_ = [("created", ctypes.c_int64), ("accessed", ctypes.c_int64),
                    ("written", ctypes.c_int64), ("changed", ctypes.c_int64),
                    ("attributes", wintypes.DWORD)]

    class Standard(ctypes.Structure):
        _fields_ = [("allocation", ctypes.c_int64), ("end", ctypes.c_int64),
                    ("links", wintypes.DWORD), ("delete_pending", ctypes.c_ubyte),
                    ("directory", ctypes.c_ubyte)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    get_type = kernel.GetFileType
    get_type.argtypes = [wintypes.HANDLE]
    get_type.restype = wintypes.DWORD
    get_info = kernel.GetFileInformationByHandleEx
    get_info.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    get_info.restype = wintypes.BOOL
    handle = msvcrt.get_osfhandle(file.fileno())
    identity, basic, standard = FileId(), Basic(), Standard()
    if get_type(handle) != 1:  # FILE_TYPE_DISK
        raise Error("local_file_type_or_identity_denied")
    for kind, value in ((18, identity), (0, basic), (1, standard)):
        if not get_info(handle, kind, ctypes.byref(value), ctypes.sizeof(value)):
            raise Error("local_native_identity_unavailable")
    if basic.attributes & (0x400 | 0x1000):
        raise Error("local_reparse_or_link_denied")
    if (standard.directory or standard.delete_pending or standard.links != 1
            or not any(identity.file_id)):
        raise Error("local_file_type_or_identity_denied")
    return (identity.volume, bytes(identity.file_id), standard.end, basic.written,
            basic.changed, standard.links, basic.created)


def _handle_identity(file):
    if os.name == "nt":
        return _windows_handle_identity(file)
    observed = os.fstat(file.fileno())
    if not stat.S_ISREG(observed.st_mode) or observed.st_nlink != 1 or not observed.st_ino:
        raise Error("local_file_type_or_identity_denied")
    return _identity(observed)


def _check_stable(file, path, original):
    observed = _handle_identity(file)
    path_info = _path_info(path)
    if os.name == "nt":
        # Reopen the named entry read-only with the same sharing policy;
        # compare native identities from two handles, not stat vs fstat.
        with open(path, "rb", opener=_open_readonly) as named:
            named_identity = _handle_identity(named)
    else:
        named_identity = _identity(path_info)
    if observed != original or named_identity != original:
        raise Error("local_source_changed")


def _open_readonly(name, flags):
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        import msvcrt
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                           ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        create.restype = wintypes.HANDLE
        close = kernel.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL
        # GENERIC_READ, FILE_SHARE_READ only, OPEN_EXISTING,
        # FILE_FLAG_OPEN_REPARSE_POINT. No ordinary write/delete sharing.
        handle = create(name, 0x80000000, 1, None, 3, 0x00200000, None)
        if handle is None or handle == ctypes.c_void_p(-1).value:
            raise Error("local_read_handle_denied")
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            close(handle)
            raise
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


def _inventory(path, *, confirmed, target, expected_bytes, county):
    if confirmed is not True:
        raise Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != target
            or path.drive.startswith("\\")
            or any(ord(char) < 32 or ord(char) == 127 for char in str(path))):
        raise Error("local_path_denied")
    _fixed_windows_drive(path)
    info = _path_info(path)
    if info.st_size != expected_bytes:
        raise Error("local_size_mismatch")
    with open(path, "rb", opener=_open_readonly) as source:
        original = _handle_identity(source) if os.name == "nt" else _identity(info)
        if original[2] != expected_bytes:
            raise Error("local_size_mismatch")
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "hash_first",
                          "expected_bytes": expected_bytes}), flush=True)
        first = _digest(source, expected_bytes)
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "zip_central_only"}), flush=True)
        report = mark._zip_inventory_stream(source, expected_bytes)
        _check_stable(source, path, original)
        print(json.dumps({"status": "local_progress", "phase": "hash_second"}), flush=True)
        second = _digest(source, expected_bytes)
        _check_stable(source, path, original)
        if first != second:
            raise Error("local_digest_mismatch")
        report.update({"status": ("local_norrbotten_mark_candidate_inventory_complete" if county else
                                  "local_mark_candidate_inventory_complete"),
                       "archive_bytes": expected_bytes, "sha256": first,
                       "size_evidence": ("operator_declared" if county else "prior_observed_national_size"),
                       "county_code_candidate": "25" if county else None,
                       "county_scope_verified": False,
                       "windows_write_delete_sharing_denied": os.name == "nt",
                       "two_local_hash_reads_equal": True,
                       "observed_file_identity_stable": True,
                       "supplier_delivery_identity_verified": False,
                       "supplier_checksum_verified": False,
                       "accepted_reference": False, "extracted": False,
                       "county_pilot_verified": False, "network_requests": 0,
                       "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def inventory(path, *, confirmed=False):
    return _inventory(path, confirmed=confirmed, target=mark.TARGET,
                      expected_bytes=mark.EXPECTED_BYTES, county=False)


def inventory_norrbotten(path, expected_bytes, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    if type(expected_bytes) is not int or not 1 <= expected_bytes <= MAX_COUNTY_BYTES:
        raise Error("county_size_budget_denied")
    return _inventory(path, confirmed=True, target=COUNTY_TARGET,
                      expected_bytes=expected_bytes, county=True)


def main():
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--confirm-local-mark-inventory":
            report = inventory(sys.argv[2], confirmed=True)
        elif (len(sys.argv) == 5 and sys.argv[1] == "--confirm-local-norrbotten-mark-inventory"
              and sys.argv[2] == "--expected-bytes"):
            value = sys.argv[3]
            if not (1 <= len(value) <= 10 and value.isascii() and value.isdecimal()
                    and value[0] != "0"):
                raise Error("county_size_budget_denied")
            report = inventory_norrbotten(sys.argv[4], int(value), confirmed=True)
        else:
            raise Error("confirmation_required")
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
