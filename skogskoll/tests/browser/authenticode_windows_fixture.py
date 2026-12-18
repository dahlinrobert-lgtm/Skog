"""Owner-local Windows fixture only. No installer, external data, or trust calls."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

import authenticode_file_evidence as m
from test_authenticode_file_evidence import fixture

SCOPE = "synthetic_windows_file_fixture_only"
CONFIRM = "--confirm-local-synthetic-fixture"
ROOT_NAME = "F1R-A4-NativeFixture-20261218"
SHARING_VIOLATION = 32
REQUIRED = frozenset(("native_file_observation", "write_denied", "delete_denied",
                      "retained_identity", "write_released", "delete_released",
                      "unchanged_after_release", "hardlink_rejected", "reparse_rejected",
                      "post_links_observation"))


def hold_report():
    return dict(scope=SCOPE, decision="HOLD", checks={}, fixture_complete=False,
                native_trust_called=False, signature_verified=False,
                provenance_verified=False, acquisition_allowed=False,
                installation_allowed=False, google_requests_allowed=False,
                browser_execution_allowed=False, cleanup="not_started")


def native_access_probe(path, access):
    """Request access without using it: OPEN_EXISTING, no writes/deletes."""
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32.dll", use_last_error=True, winmode=0x800)
    create = k.CreateFileW
    create.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID,
                       w.DWORD, w.DWORD, w.HANDLE]
    create.restype = w.HANDLE
    close = k.CloseHandle
    close.argtypes, close.restype = [w.HANDLE], w.BOOL
    m.require(access in (0x40000000, 0x00010000), "access_scope")
    raw = create(str(path), access, 7, None, 3, 0x00200000, None)
    if raw in (None, ctypes.c_void_p(-1).value):
        return ctypes.get_last_error()
    m.require(close(raw), "probe_close")
    return 0


def directory_identity(path):
    item = path.lstat()
    m.require(stat.S_ISDIR(item.st_mode) and not
              item.st_file_attributes & 0x400, "directory_scope")
    return item.st_dev, item.st_ino


def checked_parent():
    m.require(os.name == "nt", "windows_required")
    parent = Path(os.environ["LOCALAPPDATA"]) / "Skogssikt"
    m.checked_path(str(parent / ROOT_NAME))
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32.dll", use_last_error=True, winmode=0x800)
    drive = k.GetDriveTypeW
    drive.argtypes, drive.restype = [w.LPCWSTR], w.UINT
    m.require(drive(parent.anchor) == 3, "fixed_drive_required")
    for ancestor in reversed((parent, *parent.parents)):
        directory_identity(ancestor)
    return parent


def verify_observation(result, expected):
    m.require(result["decision"] == "HOLD" and result["file_observed"] is True
              and result["file_sha256"] == expected, "observation_failed")
    for key in ("native_trust_called", "signature_verified", "provenance_verified",
                "acquisition_allowed", "installation_allowed",
                "google_requests_allowed", "browser_execution_allowed"):
        m.require(result[key] is False, "unexpected_authority")
    table = result["certificate_table"]
    m.require(table["table_entries"] == 1 and table["nested_signatures"] == "unknown"
              and table["catalog_status"] == "unknown", "table_observation")


def exercise(path, data, report, *, reader=m.windows_reader,
             observe=m.inspect, probe=native_access_probe):
    """Real file fixture orchestration; injected functions for portable tests."""
    want = hashlib.sha256(data).hexdigest()
    args = dict(expected_sha256=want, expected_bytes=len(data))
    result = observe(str(path), **args)
    verify_observation(result, want)
    report["checks"]["native_file_observation"] = True

    with reader(str(path)) as handle:
        ident, digest, body = m.snapshot(handle, len(data))
        m.require(digest == want and body == data, "retained_before")
        for label, access in (("write", 0x40000000), ("delete", 0x00010000)):
            m.require(probe(path, access) == SHARING_VIOLATION, "share_denial")
            report["checks"][label+"_denied"] = True
        after, digest, body = m.snapshot(handle, len(data))
        m.require(ident == after and digest == want and body == data, "retained_after")
    report["checks"]["retained_identity"] = True
    for label, access in (("write", 0x40000000), ("delete", 0x00010000)):
        m.require(probe(path, access) == 0, "release_failed")
        report["checks"][label+"_released"] = True
    verify_observation(observe(str(path), **args), want)
    report["checks"]["unchanged_after_release"] = True


def negative_links(root, file, data, report):
    args = dict(expected_sha256=hashlib.sha256(data).hexdigest(), expected_bytes=len(data))
    alias = root / "hardlink.bin"
    os.link(file, alias)
    try:
        for path in (file, alias):
            r = m.inspect(str(path), **args)
            m.require(r["decision"] == "HOLD" and not r["file_observed"]
                      and r["reason"] == "file_identity", "hardlink_not_rejected")
        report["checks"]["hardlink_rejected"] = True
    finally:
        # Only unlink the alias we created; never touch its target.
        alias.unlink()

    alias = root / "symlink.bin"
    try:
        os.symlink(file.name, alias, target_is_directory=False)
    except OSError as exc:
        if exc.winerror == 1314:
            report["checks"]["reparse_rejected"] = "not_tested_privilege"
            return
        raise
    try:
        r = m.inspect(str(alias), **args)
        m.require(r["decision"] == "HOLD" and not r["file_observed"]
                  and r["reason"] == "reparse_or_missing", "reparse_not_rejected")
        report["checks"]["reparse_rejected"] = True
    finally:
        alias.unlink()


def run(argv):
    report = hold_report()
    root = None
    try:
        m.require(argv == [CONFIRM], "explicit_confirmation_required")
        parent = checked_parent()
        root = parent / ROOT_NAME
        root.mkdir(exist_ok=False)
        root_id = directory_identity(root)
        report["cleanup"] = "retained_on_failure"
        file = root / "synthetic-pe.bin"
        data = fixture()
        with file.open("xb") as stream:
            m.require(stream.write(data) == len(data), "fixture_write")
        exercise(file, data, report)
        negative_links(root, file, data, report)
        verify_observation(m.inspect(str(file), expected_bytes=len(data),
                            expected_sha256=hashlib.sha256(data).hexdigest()),
                           hashlib.sha256(data).hexdigest())
        report["checks"]["post_links_observation"] = True
        m.require(directory_identity(root) == root_id and
                  set(p.name for p in root.iterdir()) == {file.name}, "cleanup_scope")
        # No recursive cleanup. Only the freshly created, unchanged fixture.
        file.unlink()
        root.rmdir()
        report["cleanup"] = "completed"
        report["fixture_complete"] = (set(report["checks"]) == REQUIRED and
                                      all(v is True for v in report["checks"].values()))
        report["reason"] = "fixture_complete_no_authority" if report["fixture_complete"] else "fixture_incomplete"
    except (m.Hold, OSError, KeyError, ValueError, AttributeError) as exc:
        report["reason"] = str(exc) if isinstance(exc, m.Hold) else "fixture_failed"
    return report


if __name__ == "__main__":
    result = run(sys.argv[1:])
    print(json.dumps(result, indent=2, ensure_ascii=True))
    raise SystemExit(0 if result["fixture_complete"] else 2)
