"""G2a.1a2: bounded local POSIX child/pipe rehearsal, no HTTP/network client."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time

from scripts.diary_aiv_metadata_rehearsal import (
    PLAN, PER_RESPONSE, TOTAL_BYTES, TOTAL_MS, MetadataReceipt,
    Hold, _headers, _schema, _unique_pairs, _invalid_constant,
)

HEADER_CAP = 4096  # includes the newline; one reject sentinel may be read
READ_CHUNK = 8192
CLEANUP_SECONDS = 1.0

_PIPE_EMITTER = r"""
if scenario in ("max", "max_extra"):
    body = body.ljust(262144, b" ")
if scenario == "oversize_body":
    body = body.ljust(262145, b" ")
status = 302 if scenario == "redirect" else 503 if scenario == "status" else 200
headers = [["Content-Type", "application/json"]]
if scenario != "oversize_body":
    headers.append(["Content-Length", str(262145 if scenario == "declared_oversize" else len(body))])
if scenario == "auth_header":
    headers.append(["Set-Cookie", "synthetic-secret"])
if scenario == "compressed":
    headers.append(["Content-Encoding", "gzip"])
if scenario == "wrong_url":
    url += "&synthetic=1"
frame = json.dumps({"url": url, "status": status, "headers": headers},
                   separators=(",", ":")).encode() + b"\n"
if scenario == "duplicate_header":
    frame = b'{"url":"x","url":"y","status":200,"headers":[]}\n'
if scenario == "oversize_header":
    frame = b"x" * 4097
if scenario == "malformed":
    frame = b"NOT_FOR_OUTPUT\n"
def write_all(data):
    view = memoryview(data)
    while view:
        view = view[os.write(1, view):]
if scenario == "stall_header":
    time.sleep(10)
if scenario == "paced":
    time.sleep(0.6)
if scenario == "fragment":
    for part in (frame[:3], frame[3:], body[:5], body[5:]):
        write_all(part)
        time.sleep(0.005)
else:
    write_all(frame)
    if scenario == "stall_body":
        write_all(body[:5])
        time.sleep(10)
    elif scenario == "short":
        write_all(body[:-1])
    else:
        write_all(body)
        if scenario in ("extra_body", "max_extra"):
            write_all(b"x")
if scenario == "stall_exit":
    os.close(1)
    time.sleep(10)
if scenario == "nonzero":
    sys.exit(7)
"""

# Only this constant program is spawned, with an index and an allowlisted scenario.
# It does not import network, open files, receive arbitrary bodies or spawn children.
_WORKER = r"""
import json, os, sys, time
index, scenario = int(sys.argv[1]), sys.argv[2]
base = ("https://ext-geodata-acc.lansstyrelsen.se/arcgis/rest/services/"
        "atgarderivatten/lst_aiv_read/MapServer")
url = base + (("", "/0", "/1", "/2")[index]) + "?f=json"
layers = [{"id": i, "name": n, "geometryType": g} for i, (n, g) in enumerate((
    ("Punkt", "esriGeometryPoint"), ("Linje", "esriGeometryPolyline"),
    ("Polygon", "esriGeometryPolygon")))]
if index == 0:
    obj = {"currentVersion": 11.1, "spatialReference": {"wkid": 3006},
           "layers": layers, "maxRecordCount": 2000}
else:
    obj = dict(layers[index-1], type="Feature Layer", spatialReference={"wkid": 3006},
               fields=[{"name":"FictionalOID","type":"esriFieldTypeOID"},
                       {"name":"FictionalAction","type":"esriFieldTypeString"}],
               objectIdField="FictionalOID", maxRecordCount=2000, hasAttachments=False)
if scenario == "wrong_schema":
    obj["features"] = [{"synthetic_marker": "NOT_FOR_OUTPUT"}]
body = json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode()
""" + _PIPE_EMITTER

SCENARIOS = frozenset({
    "ok", "max", "fragment", "paced", "stall_header", "stall_body", "stall_exit",
    "oversize_header", "oversize_body", "declared_oversize", "short",
    "wrong_url", "redirect", "status", "auth_header", "compressed",
    "duplicate_header", "malformed", "wrong_schema", "nonzero",
})


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    attempts: int
    header_bytes: int
    body_bytes: int
    reaped_workers: int
    elapsed_ms: int
    receipts: tuple = ()
    live_acquisition_allowed: bool = False
    source_schema_verified: bool = False
    custody_verified: bool = False
    publication_allowed: bool = False


def _need(condition, reason):
    if not condition:
        raise Hold(reason)


def _deadline(deadline):
    remaining = deadline - time.monotonic()
    _need(remaining > 0, "deadline")
    return remaining


def _read(fd, maximum, deadline):
    while True:
        _need(bool(select.select([fd], [], [], _deadline(deadline))[0]), "deadline")
        _deadline(deadline)
        try:
            return os.read(fd, maximum)
        except BlockingIOError:
            continue


def _lease(root, grant):
    """Trusted disposable directory only; marker retained even after failure."""
    import fcntl
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    fd = None
    try:
        fd = os.open("aiv2-session.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
                     0o600, dir_fd=directory)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("session_busy") from None
        try:
            marker = os.open("aiv2-used-" + grant,
                             os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                             0o600, dir_fd=directory)
        except FileExistsError:
            raise Hold("grant_consumed") from None
        try:
            _need(os.write(marker, b"synthetic-only\n") == 15, "marker_write")
            os.fsync(marker)
        finally:
            os.close(marker)
        os.fsync(directory)
        return fd
    except BaseException:
        if fd is not None:
            os.close(fd)
        raise
    finally:
        os.close(directory)


def _frame(raw, index):
    try:
        frame = json.loads(raw.decode("ascii"), object_pairs_hook=_unique_pairs,
                           parse_constant=_invalid_constant)
    except Hold:
        raise
    except (UnicodeError, ValueError, RecursionError, OverflowError):
        raise Hold("invalid_frame") from None
    _need(type(frame) is dict and set(frame) == {"url", "status", "headers"},
          "invalid_frame")
    _need(frame["url"] == PLAN[index].url, "response_url")
    _need(type(frame["status"]) is int and frame["status"] == 200, "http_status")
    pairs = frame["headers"]
    _need(type(pairs) is list and len(pairs) <= 3
          and all(type(pair) is list and len(pair) == 2 for pair in pairs),
          "response_headers")
    return _headers(tuple(tuple(pair) for pair in pairs))


def _exchange_frame(root, command, parse_header, consume, deadline, counts):
    """Private fixture-only pipe seam; callers supply fixed worker programs."""
    _deadline(deadline)
    counts[0] += 1
    proc = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env={}, cwd=root, close_fds=True, start_new_session=True,
    )
    try:
        fd = proc.stdout.fileno()
        os.set_blocking(fd, False)
        header = bytearray()
        # One byte until the delimiter: no body bytes are read before validation.
        while True:
            chunk = _read(fd, 1, deadline)
            _need(bool(chunk), "incomplete_frame")
            counts[1] += 1
            _need(len(header) + 1 <= HEADER_CAP, "header_cap")
            header.extend(chunk)
            if chunk == b"\n":
                break
        declared = parse_header(bytes(header))
        body = bytearray()
        while True:
            room = min(PER_RESPONSE - len(body), TOTAL_BYTES - counts[2])
            if declared is not None:
                room = min(room, declared - len(body))
            # A single bounded reject sentinel is necessary to distinguish EOF.
            chunk = _read(fd, min(READ_CHUNK, room + 1), deadline)
            if not chunk:
                break
            counts[2] += len(chunk)
            if len(chunk) > room:
                if len(body) + len(chunk) > PER_RESPONSE or counts[2] > TOTAL_BYTES:
                    raise Hold("body_cap")
                raise Hold("content_length_mismatch")
            body.extend(chunk)
        _need(declared is None or declared == len(body), "content_length_mismatch")
        try:
            status = proc.wait(timeout=_deadline(deadline))
        except subprocess.TimeoutExpired:
            raise Hold("deadline") from None
        _deadline(deadline)
        _need(status == 0, "worker_exit")
        result = consume(bytes(body))
        _deadline(deadline)
        return result
    finally:
        try:
            if proc.poll() is None:
                proc.kill()
            try:
                proc.wait(timeout=CLEANUP_SECONDS)
            except subprocess.TimeoutExpired:
                raise Hold("worker_cleanup_unverified") from None
            counts[3] += 1
        finally:
            proc.stdout.close()


def _exchange(root, index, scenario, deadline, counts):
    def consume(raw):
        schema = _schema(raw, index)
        _deadline(deadline)
        return MetadataReceipt(PLAN[index].url, len(raw), hashlib.sha256(raw).hexdigest(),
                               "root" if index == 0 else str(index - 1), schema)
    return _exchange_frame(
        root, [sys.executable, "-I", "-S", "-c", _WORKER, str(index), scenario],
        lambda raw: _frame(raw, index), consume, deadline, counts)



def run(root, grant, scenarios, *, session_seconds=TOTAL_MS / 1000):
    """One local synthetic session, no actual source transport or raw persistence.

    The caller must own the trusted disposable directory. Blocking spawn/fsync,
    in-process JSON parsing and bounded cleanup are not preempted by this timer.
    Whole-response acceptance nevertheless checks monotonic time before/after.
    """
    started = time.monotonic()
    counts = [0, 0, 0, 0]  # attempts/actual header reads/actual body reads/reaped
    receipts = []

    def result(reason, success=False):
        return Result("SYNTHETIC_PIPE_PASS" if success else "HOLD", reason,
                      *counts, int((time.monotonic()-started)*1000),
                      tuple(receipts) if success else ())

    if os.name != "posix":
        return result("unsupported_platform")
    if (not isinstance(root, Path) or type(grant) is not str
            or re.fullmatch(r"[a-z0-9_-]{1,48}", grant) is None
            or type(scenarios) is not tuple or len(scenarios) != len(PLAN)
            or any(type(s) is not str or s not in SCENARIOS for s in scenarios)
            or type(session_seconds) not in (int, float)
            or not 0 < session_seconds <= TOTAL_MS / 1000):
        return result("invalid_envelope")
    deadline = started + session_seconds
    lease = None
    try:
        lease = _lease(root, grant)
        for index, scenario in enumerate(scenarios):
            receipts.append(_exchange(root, index, scenario, deadline, counts))
        _deadline(deadline)
        return result("all_four_local_receipts", success=True)
    except Hold as exc:
        return result(str(exc))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            RecursionError, subprocess.SubprocessError):
        return result("local_or_malformed")
    finally:
        if lease is not None:
            os.close(lease)
