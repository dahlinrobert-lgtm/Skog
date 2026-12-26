#!/usr/bin/env python3
"""Inert offline candidate for a separately approved local Windows review.

No network, cloud client, archive extraction, input writes or output files.
Default CLI is HOLD before opening data. Result is local review only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

MEMBERS = {"national-harvest.json", "export-manifest.json", "restore-report.json"}
META_LIMIT = 65536
MAX_ROWS = 20
TARGET = "2582"


class Hold(Exception):
    """Fixed diagnostic only; never interpolate input data."""


def require(condition: bool, code: str) -> None:
    if not condition:
        raise Hold(code)


@dataclass(frozen=True)
class ArchivePin:
    zip_bytes: int
    zip_sha256: str
    json_bytes: int
    json_sha256: str
    canonical_sha256: str
    records: int
    target_polygons: int
    snapshot: str
    captured: str
    archive_path: str
    chain_count: int
    full_count: int
    delta_count: int


PIN = ArchivePin(
    103771805, "c6d40a95259fd342d91a3777070393a029f8d8d4995666b3df00d0a1879f76d3",
    319998857, "b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2",
    "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325",
    133809, 939, "20261202T180727Z", "2026-12-02T18:07:27.261546Z",
    "data/national/snapshots/20261202T180727Z.json.gz", 5, 2, 3,
)


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def nonfinite(_value):
    raise Hold("nonfinite_json")


def parse(raw: bytes):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs, parse_constant=nonfinite)


def check_deadline(deadline: float) -> None:
    require(time.monotonic() < deadline, "time_budget")


def digest_stream(stream: BinaryIO, limit: int, deadline: float) -> tuple[int, str]:
    digest = hashlib.sha256()
    n = 0
    while True:
        check_deadline(deadline)
        chunk = stream.read(min(1024 * 1024, limit - n + 1))
        if not chunk:
            break
        n += len(chunk)
        require(n <= limit, "byte_budget")
        digest.update(chunk)
    return n, digest.hexdigest()


def canonical_digest(value, deadline: float) -> str:
    # Matches monitor_national.canonical_hash on valid finite JSON;
    # iterencode avoids materializing a second 320 MB canonical string.
    encoder = json.JSONEncoder(ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)
    h = hashlib.sha256()
    for i, chunk in enumerate(encoder.iterencode(value)):
        if i % 16384 == 0:
            check_deadline(deadline)
        h.update(chunk.encode("utf-8"))
    return h.hexdigest()


def exact_fields(actual, expected, code):
    require(type(actual) is dict, code)
    require(set(actual) >= set(expected), code)
    for k, v in expected.items():
        require(type(actual[k]) is type(v) and actual[k] == v, code)


def zip_members(archive, pin):
    info = archive.infolist()
    require(len(info) == 3 and {x.filename for x in info} == MEMBERS, "zip_members")
    for x in info:
        require(not x.is_dir() and x.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                and not (x.flag_bits & 1), "zip_member_type")
        kind = (x.external_attr >> 16) & 0o170000
        require(kind in (0, stat.S_IFREG), "zip_member_type")
        if x.filename == "national-harvest.json":
            require(x.file_size == pin.json_bytes, "json_size")
        else:
            require(0 < x.file_size <= META_LIMIT, "metadata_size")


def verify_receipts(manifest, report, pin):
    common = dict(record_count=pin.records, canonical_sha256=pin.canonical_sha256,
                  source_snapshot_id=pin.snapshot, source_captured_at_utc=pin.captured,
                  source_archive_path=pin.archive_path, archive_snapshot_count=pin.chain_count,
                  full_snapshot_count=pin.full_count, delta_snapshot_count=pin.delta_count,
                  read_only=True, source_archive_modified=False)
    exact_fields(manifest, dict(common, format_version=1, export_file="national-harvest.json",
                                export_bytes=pin.json_bytes, export_sha256=pin.json_sha256), "export_manifest")
    exact_fields(report, dict(common, status="complete", azure_writes=0, network_requests=0,
                              customer_publication=False), "restore_report")


def safe_row(i, pin):
    return {"row": i + 1, "municipality_code": TARGET, "municipality": "Boden",
            "type": "Avverkningsanmälan", "observed_date": pin.captured[:10],
            "notification_date": None, "reported_area_ha": None,
            "source": "Skogsstyrelsen – Yttre gränser för avverkningsanmälda områden",
            "freshness": "historical_not_current", "execution": "unknown"}


def project(state, pin, deadline):
    require(type(state) is dict and type(state.get("cutting_notifications")) is dict, "state_schema")
    features = state["cutting_notifications"].get("features")
    require(type(features) is list and len(features) == pin.records, "record_count")
    count = 0
    for i, feature in enumerate(features):
        if i % 1024 == 0:
            check_deadline(deadline)
        require(type(feature) is dict and type(feature.get("properties")) is dict, "feature_schema")
        code = feature["properties"].get("Kommunnr")
        # Narrower than legacy coercion: exact string or int, no floats or bools.
        if not ((type(code) is str and code == TARGET) or (type(code) is int and code == 2582)):
            continue
        geom = feature.get("geometry")
        if type(geom) is dict and geom.get("type") in ("Polygon", "MultiPolygon"):
            count += 1
    require(count == pin.target_polygons, "municipal_count")
    # Deterministic first min(20,count) positions of pinned source order.
    # No raw identifier, geometry, date, exact area, free text or derived link.
    rows = [safe_row(i, pin) for i in range(min(MAX_ROWS, count))]
    return {"status": "local_review_only", "snapshot": pin.snapshot,
            "source_records_verified": pin.records, "municipal_polygon_count": count,
            "projected_rows": len(rows), "rows": rows, "customer_publication": False,
            "transfer_authorized": False, "alerts": False}


def review_archive(stream: BinaryIO, pin: ArchivePin, deadline: float):
    require(digest_stream(stream, pin.zip_bytes, deadline) == (pin.zip_bytes, pin.zip_sha256), "zip_identity")
    stream.seek(0)
    with zipfile.ZipFile(stream, "r") as archive:
        zip_members(archive, pin)
        manifest = parse(archive.read("export-manifest.json"))
        report = parse(archive.read("restore-report.json"))
        verify_receipts(manifest, report, pin)
        with archive.open("national-harvest.json", "r") as data:
            # Size is pinned before allocation; read once for hash and parse.
            raw = data.read(pin.json_bytes + 1)
            require(len(raw) == pin.json_bytes and hashlib.sha256(raw).hexdigest() == pin.json_sha256, "json_identity")
        check_deadline(deadline)
        state = parse(raw)
        del raw
        require(canonical_digest(state, deadline) == pin.canonical_sha256, "canonical_identity")
        result = project(state, pin, deadline)
    check_deadline(deadline)
    return result


def windows_local_preflight(path: Path) -> None:
    require(sys.platform == "win32" and sys.version_info[:2] == (3, 12), "windows_python312_required")
    require(path.is_absolute() and len(path.drive) == 2 and path.drive[1] == ":", "local_absolute_path")
    # Reject remote/mapped drives, links, reparse and offline/recall placeholders,
    # including parent paths. This cannot attest that network is disconnected.
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    kernel.GetDriveTypeW.restype = wintypes.UINT
    require(kernel.GetDriveTypeW(path.anchor) == 3, "fixed_local_drive_required")
    prohibited = 0x400 | 0x1000 | 0x40000 | 0x400000
    require(".." not in path.parts and all(":" not in part for part in path.parts[1:]), "unsafe_local_path")
    for p in (*reversed(path.parents), path):
        st = p.lstat()
        require(not (getattr(st, "st_file_attributes", prohibited) & prohibited), "reparse_or_offline_path")
    require(path.is_file() and path.stat().st_size == PIN.zip_bytes, "zip_size")
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
            (n, ctypes.c_ulonglong) for n in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile",
                                              "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
    kernel.GlobalMemoryStatusEx.restype = wintypes.BOOL
    require(bool(kernel.GlobalMemoryStatusEx(ctypes.byref(m))) and m.ullAvailPhys >= 8 * 1024**3, "memory_preflight")


class QuietParser(argparse.ArgumentParser):
    def error(self, _message):
        raise Hold("invalid_cli")


def supervise(path: Path) -> int:
    # Private in-memory pipe only. No shell, external command, raw export or retry.
    # --worker is an internal dispatch convention, not a security/consent boundary.
    try:
        completed = subprocess.run(
            [sys.executable, "-I", str(Path(__file__).resolve()), "--worker",
             "--confirm-local-reviewed-run", "--archive", str(path)],
            capture_output=True, timeout=600, check=False)
        require(len(completed.stdout) <= 32768 and not completed.stderr, "worker_output")
        result = parse(completed.stdout)
        require(type(result) is dict, "worker_output")
        if completed.returncode == 0:
            # Do not echo arbitrary subprocess fields. Only allow the fixed projection keys.
            require(set(result) == {"status", "snapshot", "source_records_verified",
                    "municipal_polygon_count", "projected_rows", "rows", "customer_publication",
                    "transfer_authorized", "alerts"}, "worker_output")
            exact_fields(result, {"status": "local_review_only", "snapshot": PIN.snapshot,
                         "source_records_verified": PIN.records, "municipal_polygon_count": PIN.target_polygons,
                         "projected_rows": min(MAX_ROWS, PIN.target_polygons), "customer_publication": False,
                         "transfer_authorized": False, "alerts": False}, "worker_output")
            require(type(result["rows"]) is list and len(result["rows"]) == result["projected_rows"], "worker_output")
            # Validate exact row values against fixed expected projection, no hidden extra fields.
            for i, row in enumerate(result["rows"]):
                expected = safe_row(i, PIN)
                require(type(row) is dict and set(row) == set(expected), "worker_output")
                exact_fields(row, expected, "worker_output")
            print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
            return 0
        # A nonzero worker never supplies partial rows or arbitrary strings to caller.
        print(json.dumps({"status": "HOLD", "reason": "worker_failed", "projected_rows": 0}))
    except subprocess.TimeoutExpired:
        print(json.dumps({"status": "HOLD", "reason": "worker_timeout", "projected_rows": 0}))
    except Exception:
        print(json.dumps({"status": "HOLD", "reason": "worker_validation_failed", "projected_rows": 0}))
    return 2


def main(argv=None):
    parser = QuietParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--confirm-local-reviewed-run", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    try:
        args = parser.parse_args(argv)
    except Hold:
        print(json.dumps({"status": "HOLD", "reason": "invalid_cli", "projected_rows": 0}))
        return 2
    if not args.confirm_local_reviewed_run or args.archive is None:
        print(json.dumps({"status": "HOLD", "reason": "separate_owner_approval_required", "projected_rows": 0}))
        return 2
    if not args.worker:
        if sys.platform != "win32" or sys.version_info[:2] != (3, 12):
            print(json.dumps({"status": "HOLD", "reason": "windows_python312_required", "projected_rows": 0}))
            return 2
        return supervise(args.archive)
    try:
        deadline = time.monotonic() + 540  # cooperative checks; parent has separate hard deadline
        windows_local_preflight(args.archive)
        with args.archive.open("rb") as stream:
            before = os.fstat(stream.fileno())
            result = review_archive(stream, PIN, deadline)
            after = os.fstat(stream.fileno())
            require((before.st_size, before.st_mtime_ns, before.st_ino) ==
                    (after.st_size, after.st_mtime_ns, after.st_ino), "archive_changed")
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
        return 0
    except Hold as exc:
        print(json.dumps({"status": "HOLD", "reason": str(exc), "projected_rows": 0}))
    except Exception:
        print(json.dumps({"status": "HOLD", "reason": "read_or_validation_failed", "projected_rows": 0}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
