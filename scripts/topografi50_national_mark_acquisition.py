"""One explicitly authorized national mark archive; temporary custody only.

No POST, redirects, asset retries, other assets, extraction, geometry, or persistence.
Optional bounded recovery is limited to the post-download metadata sandwich.
The observed latest-delivery sandwich is not an immutable supplier version pin.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import stat
import struct
import sys
import tempfile
import time
import zipfile

from scripts import topografi50_geotorget_metadata_probe as probe

EXPECTED_BYTES = 2_533_598_293
EXPECTED_DELIVERY_BYTES = 5_371_411_388
EXPECTED_ROOT_FILES = 14
TARGET = "mark_sverige.zip"
PATH_PREFIX = "/leverans/latest/files/root/" + TARGET + "?q="
MIN_FREE = 4 * 1024**3
RESERVE = 1024**3
CHUNK = 1024**2
ASSET_SECONDS = 600
EXTENDED_ASSET_SECONDS = 1800
SLOW_TRANSFER_ASSET_SECONDS = 10800
POST_METADATA_BACKOFF = (15, 45)
PROGRESS_SECONDS = 60
PROGRESS_BYTES = 256 * 1024**2
SOCKET_SECONDS = 20
MAX_MEMBERS = 128
MAX_CENTRAL_BYTES = 1024**2
MAX_DECLARED_EXPANSION = 32 * 1024**3

Error = probe.ProbeError


def _text(value):
    if (type(value) is not str or not 1 <= len(value) <= 256
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise Error("metadata_identity_invalid")
    return value


def _delivery_key(doc):
    size = probe._delivery_summary(doc)["delivery_size_bytes_declared"]
    if size != EXPECTED_DELIVERY_BYTES or doc.get("typ") != "BAS":
        raise Error("delivery_scope_changed")
    return (_text(doc.get("objektidentitet")), _text(doc.get("skapad")),
            _text(doc.get("uppdaterad")), size)


def _asset_path(value):
    # Only the documented relative root path of the one asset; q is opaque.
    if type(value) is not str or not value.startswith(PATH_PREFIX):
        raise Error("asset_path_denied")
    token = value[len(PATH_PREFIX):]
    if not 1 <= len(token) <= 8192 or not re.fullmatch(
            r"(?:[A-Za-z0-9._~+/=\-]|%[0-9A-Fa-f]{2})+", token):
        raise Error("asset_path_denied")
    return value


def _candidate(entries):
    report = probe._listing_summary(entries)
    if (not report["listing_flat"] or report["root_files"] != EXPECTED_ROOT_FILES
            or report["national_mark_bytes_declared"] != EXPECTED_BYTES
            or report["other_mark_filename_candidates"] != 0):
        raise Error("listing_scope_changed")
    entry = next(item for item in entries if item["title"] == TARGET)
    return _asset_path(entry.get("path")), (_text(entry.get("updated")), entry["length"])


def _free(path, required):
    free = shutil.disk_usage(path).free
    if free < required:
        raise Error("insufficient_temporary_disk")
    return free


class AssetFailure(Error):
    """Fixed reason and aggregate diagnostics only; never retain transport details."""

    def __init__(self, reason, diagnostics):
        super().__init__(reason)
        self.diagnostics = diagnostics


def _stream_asset(order_id, path, auth, output, *, asset_seconds=ASSET_SECONDS):
    if type(asset_seconds) is not int or asset_seconds not in (
            ASSET_SECONDS, EXTENDED_ASSET_SECONDS, SLOW_TRANSFER_ASSET_SECONDS):
        raise Error("asset_budget_denied")
    if not probe._valid_order_id(order_id):
        raise Error("invalid_order_id")
    path = _asset_path(path)
    conn = None
    size = received = 0
    digest = hashlib.sha256()
    started = time.monotonic()
    deadline = started + asset_seconds
    last_time, last_bytes = started, 0
    phase = "request"

    def diagnostics(now):
        return {"asset_phase": phase, "received_bytes": received,
                "written_bytes": size, "expected_bytes": EXPECTED_BYTES,
                "asset_elapsed_seconds": round(max(0, now - started), 1),
                "asset_budget_seconds": asset_seconds}

    def progress(force=False):
        nonlocal last_time, last_bytes
        now = time.monotonic()
        if now >= deadline:
            raise Error("asset_timeout")
        if force or now - last_time >= PROGRESS_SECONDS or size - last_bytes >= PROGRESS_BYTES:
            print(json.dumps({"status": "asset_progress", **diagnostics(now)}, sort_keys=True),
                  flush=True)
            last_time, last_bytes = now, size

    try:
        progress(force=True)
        conn = http.client.HTTPSConnection(probe.HOST, 443, timeout=SOCKET_SECONDS,
                                           context=ssl.create_default_context())
        conn.request("GET", probe.BASE + order_id + path, headers={
            "Accept": "application/octet-stream, application/zip",
            "Accept-Encoding": "identity", "Authorization": auth,
            "User-Agent": "Skogssikt-Topografi50-mark-ephemeral/1.0"})
        phase = "headers"
        progress(force=True)
        response = conn.getresponse()
        progress()
        if response.status != 200:
            raise Error("asset_http_denied")
        if response.getheader("Content-Type", "").split(";", 1)[0].strip().lower() not in (
                "application/octet-stream", "application/zip"):
            raise Error("asset_content_type_denied")
        if (response.getheader("Content-Encoding", "identity").lower() != "identity"
                or response.getheader("Transfer-Encoding") is not None
                or response.getheader("Content-Range") is not None):
            raise Error("asset_framing_denied")
        # No missing/ambiguous length, no partial HTTP response.
        if response.getheader("Content-Length") != str(EXPECTED_BYTES):
            raise Error("asset_declared_size_mismatch")
        phase = "body"
        progress(force=True)
        with output.open("xb") as file:
            while True:
                progress()
                block = response.read1(min(CHUNK, EXPECTED_BYTES + 1 - size))
                received += len(block)
                progress()
                if not block:
                    break
                if size + len(block) > EXPECTED_BYTES:
                    raise Error("asset_size_exceeded")
                if file.write(block) != len(block):
                    raise Error("asset_short_write")
                size += len(block)
                digest.update(block)
                _free(output.parent, RESERVE)
            if size != EXPECTED_BYTES:
                raise Error("asset_truncated")
            phase = "local_flush"
            progress(force=True)
            file.flush()
            os.fsync(file.fileno())
            progress()
        phase = "stream_complete"
        progress(force=True)
        return digest.hexdigest()
    except Error as exc:
        raise AssetFailure(str(exc), diagnostics(time.monotonic())) from None
    except TimeoutError:
        raise AssetFailure("asset_socket_timeout", diagnostics(time.monotonic())) from None
    except (OSError, ValueError, http.client.HTTPException):
        raise AssetFailure("asset_transport_or_write_failed", diagnostics(time.monotonic())) from None
    finally:
        if conn is not None:
            conn.close()


def _verify_file(path, digest):
    if path.stat().st_size != EXPECTED_BYTES:
        raise Error("local_size_mismatch")
    with path.open("rb") as file:
        observed = hashlib.file_digest(file, "sha256").hexdigest()
    if observed != digest:
        raise Error("local_digest_mismatch")


def _central_directory_stream(file, length):
    """Bound ZIP/ZIP64 central-directory read on the supplied open handle.

    Reject multi-disk, split/extra trailers and oversized metadata; no inflate.
    """
    tail_start = max(0, length - 65557)
    file.seek(tail_start)
    tail = file.read(length - tail_start + 1)
    if len(tail) != length - tail_start:
        raise Error("zip_size_changed")
    pos = tail.rfind(b"PK\x05\x06")
    if pos < 0 or len(tail) - pos < 22:
        raise Error("zip_end_missing")
    end_offset = length - len(tail) + pos
    _, disk, central_disk, disk_count, count, size, offset, comment = struct.unpack_from(
        "<4s4H2IH", tail, pos)
    if pos + 22 + comment != len(tail) or disk or central_disk or disk_count != count:
        raise Error("zip_end_invalid")
    central_end = end_offset
    locator = b""
    if end_offset >= 20:
        file.seek(end_offset - 20)
        locator = file.read(20)
    if locator.startswith(b"PK\x06\x07"):
        _, locator_disk, zip64_offset, disks = struct.unpack("<4sIQI", locator)
        if locator_disk or disks != 1 or zip64_offset + 56 != end_offset - 20:
            raise Error("zip64_locator_invalid")
        file.seek(zip64_offset)
        values = struct.unpack("<4sQ2H2I4Q", file.read(56))
        sig, record_size, _, _, d1, d2, n1, n2, s64, o64 = values
        if (sig != b"PK\x06\x06" or record_size != 44 or d1 or d2 or n1 != n2
                or count not in (n2, 0xffff)
                or size not in (s64, 0xffffffff) or offset not in (o64, 0xffffffff)):
            raise Error("zip64_end_invalid")
        count, size, offset, central_end = n2, s64, o64, zip64_offset
    elif count == 0xffff or size == 0xffffffff or offset == 0xffffffff:
        raise Error("zip64_locator_missing")
    if (not 1 <= count <= MAX_MEMBERS or not 46 <= size <= MAX_CENTRAL_BYTES
            or offset + size != central_end):
        raise Error("zip_central_budget_or_bounds")
    return count, offset


class _CentralReader:
    """Limit every read/reposition by the observed file size and metadata cap."""

    def __init__(self, file, length):
        self.file = file
        self.length = length

    def tell(self):
        return self.file.tell()

    def seek(self, offset, whence=os.SEEK_SET):
        if whence == os.SEEK_SET:
            target = offset
        elif whence == os.SEEK_CUR:
            target = self.tell() + offset
        elif whence == os.SEEK_END:
            target = self.length + offset
        else:
            raise Error("zip_seek_denied")
        if not 0 <= target <= self.length:
            # ZipFile expects OSError for small archives when a negative
            # end-relative seek is attempted; do not make a real seek.
            if target < 0:
                raise OSError("zip_seek_before_start")
            raise Error("zip_seek_denied")
        return self.file.seek(target)

    def read(self, size=-1):
        remaining = self.length - self.tell()
        size = remaining if size < 0 else size
        if not 0 <= size <= MAX_CENTRAL_BYTES:
            raise Error("zip_read_budget_exceeded")
        return self.file.read(min(size, remaining))


def _zip_inventory_stream(file, length):
    count, central_offset = _central_directory_stream(file, length)
    total = gpkg = files = 0
    seen = set()
    with zipfile.ZipFile(_CentralReader(file, length), "r") as archive:
        members = archive.infolist()
        if len(members) != count:
            raise Error("zip_member_count_mismatch")
        for info in members:
            name = info.orig_filename
            trimmed = name[:-1] if info.is_dir() else name
            parts = trimmed.split("/")
            if (not 1 <= len(name) <= 512 or any(not part or part in (".", "..") for part in parts)
                    or ":" in name or "\\" in name or any(ord(c) < 32 or ord(c) == 127 for c in name)
                    or trimmed.casefold() in seen):
                raise Error("zip_member_name_denied")
            seen.add(trimmed.casefold())
            mode = stat.S_IFMT(info.external_attr >> 16)
            if (mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                    or (mode == stat.S_IFDIR and not info.is_dir())
                    or (mode == stat.S_IFREG and info.is_dir())
                    or info.flag_bits & 1
                    or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or not 0 <= info.header_offset < central_offset
                    or info.compress_size > central_offset - info.header_offset
                    or (info.is_dir() and info.file_size)):
                raise Error("zip_member_type_or_bounds_denied")
            total += info.file_size
            if total > MAX_DECLARED_EXPANSION:
                raise Error("zip_declared_expansion_exceeded")
            if not info.is_dir():
                files += 1
                gpkg += int(trimmed.lower().endswith(".gpkg"))
        if not gpkg:
            raise Error("zip_no_geopackage_candidate")
    return {"zip_central_members": count, "zip_file_members": files,
            "gpkg_filename_candidates": gpkg, "declared_uncompressed_bytes": total,
            "zip_crc_verified": False, "geopackage_contents_verified": False}


def _central_directory(path):
    with path.open("rb") as file:
        return _central_directory_stream(file, os.fstat(file.fileno()).st_size)


def _zip_inventory(path):
    with path.open("rb") as file:
        return _zip_inventory_stream(file, os.fstat(file.fileno()).st_size)


class MetadataFailure(Error):
    """Fixed metadata stage and counts, including whether the asset completed."""

    def __init__(self, reason, diagnostics, retryable=False):
        super().__init__(reason)
        self.diagnostics = diagnostics
        self.retryable = retryable


def acquire(order_id, username, password, temp_root, *, confirmed=False, budget_confirmed=False,
            extended_budget_confirmed=False, slow_transfer_budget_confirmed=False,
            post_metadata_recovery_confirmed=False):
    if (confirmed is not True or budget_confirmed is not True
            or type(extended_budget_confirmed) is not bool
            or type(slow_transfer_budget_confirmed) is not bool
            or type(post_metadata_recovery_confirmed) is not bool
            or (extended_budget_confirmed and slow_transfer_budget_confirmed)
            or (post_metadata_recovery_confirmed and not slow_transfer_budget_confirmed)):
        raise Error("confirmation_required")
    if not probe._valid_order_id(order_id):
        raise Error("invalid_order_id")
    asset_seconds = (SLOW_TRANSFER_ASSET_SECONDS if slow_transfer_budget_confirmed else
                     EXTENDED_ASSET_SECONDS if extended_budget_confirmed else ASSET_SECONDS)
    auth = probe._auth(username, password)
    with tempfile.TemporaryDirectory(prefix="topo50-mark-", dir=temp_root) as tmp:
        folder = Path(tmp)
        preflight_free = _free(folder, max(MIN_FREE, EXPECTED_BYTES + RESERVE))

        metadata_get_count = 0

        def get(suffix, phase, post_round=0):
            nonlocal metadata_get_count
            metadata_get_count += 1
            diag = {"metadata_phase": phase, "metadata_get_count": metadata_get_count,
                    "post_metadata_round": post_round,
                    "local_asset_stream_complete": post_round > 0}
            print(json.dumps({"status": "metadata_progress", **diag}, sort_keys=True), flush=True)
            try:
                return probe._get_json(order_id, suffix, auth)
            except Error as exc:
                retryable = isinstance(exc, probe.RetryableTransportError) or str(exc) == "metadata_timeout"
                kind = exc.kind if isinstance(exc, probe.RetryableTransportError) else (
                    "deadline" if str(exc) == "metadata_timeout" else "not_classified")
                raise MetadataFailure(str(exc), {**diag, "metadata_transport_kind": kind,
                                      "metadata_retryable": retryable}, retryable) from None

        order = probe._order_summary(get(probe.SUFFIXES[0], "pre_order"), order_id)
        if (order["order_status"] != "AKTIV" or order["subscription"] is not True
                or not order["declared_epsg3006"]):
            raise Error("order_scope_changed")
        key = _delivery_key(get(probe.SUFFIXES[1], "pre_delivery_first"))
        asset_path, fingerprint = _candidate(get(probe.SUFFIXES[2], "pre_listing"))
        if _delivery_key(get(probe.SUFFIXES[1], "pre_delivery_second")) != key:
            raise Error("delivery_changed_before_asset")
        _free(folder, max(MIN_FREE, EXPECTED_BYTES + RESERVE))
        output = folder / TARGET
        digest = _stream_asset(order_id, asset_path, auth, output, asset_seconds=asset_seconds)
        post_download_free = _free(folder, RESERVE)
        # No retry of the asset or pre-download requests. If explicitly approved,
        # repeat the entire post-download sandwich, not just its failing GET.
        # Any observed identity/size/listing mismatch is terminal, even in a
        # partially completed round. Do not retry TLS, HTTP or schema errors.
        backoff = POST_METADATA_BACKOFF if post_metadata_recovery_confirmed else ()
        for index in range(len(backoff) + 1):
            post_round = index + 1
            try:
                if _delivery_key(get(probe.SUFFIXES[1], "post_delivery_first", post_round)) != key:
                    raise Error("delivery_changed_after_asset")
                _, after = _candidate(get(probe.SUFFIXES[2], "post_listing", post_round))
                if after != fingerprint or _delivery_key(
                        get(probe.SUFFIXES[1], "post_delivery_second", post_round)) != key:
                    raise Error("delivery_or_listing_changed_after_asset")
                break
            except MetadataFailure as exc:
                if not exc.retryable or index >= len(backoff):
                    raise
                print(json.dumps({"status": "post_metadata_retry",
                                  "reason": str(exc), **exc.diagnostics,
                                  "delay_seconds": backoff[index]}, sort_keys=True), flush=True)
                time.sleep(backoff[index])
                _free(folder, RESERVE)
        _verify_file(output, digest)
        report = _zip_inventory(output)
        report.update({"status": "temporary_mark_archive_inventory_complete",
                       "archive_bytes": EXPECTED_BYTES, "sha256": digest,
                       "asset_budget_seconds": asset_seconds,
                       "preflight_free_bytes": preflight_free,
                       "post_download_free_bytes": post_download_free,
                       "metadata_get_count": metadata_get_count, "asset_requests": 1,
                       "post_metadata_rounds": post_round,
                       "post_metadata_recovery_authorized": post_metadata_recovery_confirmed,
                       "delivery_observations_equal": True, "same_delivery_pinned": False,
                       "extracted": False, "county_pilot_verified": False})
    report["temporary_cleanup_complete"] = True
    return report


def main():
    try:
        required = ["--confirm-national-mark-download", "--confirm-ephemeral-budget"]
        extended = required + ["--confirm-extended-asset-budget"]
        slow = required + ["--confirm-slow-transfer-budget"]
        recover = slow + ["--confirm-post-download-metadata-recovery"]
        if sys.argv[1:] not in (required, extended, slow, recover):
            raise Error("confirmation_required")
        report = acquire(os.environ.get("GEOTORGET_ORDER_ID", ""),
                         os.environ.get("GEOTORGET_USERNAME", ""),
                         os.environ.get("GEOTORGET_PASSWORD", ""),
                         os.environ.get("RUNNER_TEMP") or None,
                         confirmed=True, budget_confirmed=True,
                         extended_budget_confirmed=sys.argv[1:] == extended,
                         slow_transfer_budget_confirmed=sys.argv[1:] in (slow, recover),
                         post_metadata_recovery_confirmed=sys.argv[1:] == recover)
        print(json.dumps(report, sort_keys=True))
    except (AssetFailure, MetadataFailure) as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc), **exc.diagnostics},
                         sort_keys=True), flush=True)
        return 2
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}))
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"unexpected_failure"}')
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
