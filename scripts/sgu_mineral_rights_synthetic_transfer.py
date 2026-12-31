"""MRR-004c2a: generated-response transfer/staging rehearsal, never live.

No network adapter, CLI, external path, real-data admission or persistent store.
The public entry point only reads supplied synthetic bytes, not URLs or files.
"""
import hashlib
import io
from pathlib import Path
import re
import tempfile
import time

from scripts import sgu_mineral_rights_package_contract as envelope

URL = "https://resource.sgu.se/data/oppnadata/mineralrattigheter/mineralrattigheter.zip"
HEADER_CAP = 16384
PAIR_CAP = 64
MAX_COMPRESSED = envelope.MAX_COMPRESSED
CHUNK = envelope.CHUNK
WALL_SECONDS = 300
NAME = "synthetic-quarantine.bin"
TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", re.ASCII)


class _Hold(ValueError):
    pass


def _require(condition, code):
    if not condition:
        raise _Hold(code)


def _deadline(end):
    # Cooperative checks, not a hard interruption of blocked I/O.
    _require(time.monotonic() < end, "deadline")


def _read(stream, count, end):
    _deadline(end)
    part = stream.read(count)
    _deadline(end)
    _require(type(part) is bytes and len(part) <= count, "read_shape")
    return part


def _headers(stream, end):
    raw = bytearray()
    while len(raw) < HEADER_CAP:
        piece = _read(stream, 1, end)
        _require(len(piece) == 1, "header_incomplete")
        raw.extend(piece)
        if raw.endswith(b"\r\n\r\n"):
            break
    else:
        raise _Hold("header_bound")
    try:
        lines = bytes(raw[:-4]).decode("ascii").split("\r\n")
    except UnicodeError:
        raise _Hold("header_shape") from None
    status = re.fullmatch(r"HTTP/1\.[01] ([1-5][0-9]{2})(?: [ -~]*)?", lines[0])
    _require(status is not None and 1 <= len(lines) - 1 <= PAIR_CAP, "header_shape")
    fields = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        _require(sep and TOKEN.fullmatch(name) and all(32 <= ord(ch) <= 126 for ch in value),
                 "header_shape")
        key = name.lower()
        _require(key not in fields, "duplicate_header")
        fields[key] = value.strip(" ")
    return int(status.group(1)), fields


def _length(fields):
    _require(not ({"location", "transfer-encoding", "content-range", "trailer"} & fields.keys()),
             "ambiguous_framing")
    _require(fields.get("content-encoding", "identity").lower() == "identity",
             "content_encoding")
    _require(fields.get("content-type", "").lower() in
             ("application/zip", "application/octet-stream"), "content_type")
    raw = fields.get("content-length", "")
    _require(re.fullmatch(r"[1-9][0-9]{0,7}", raw) is not None, "content_length")
    length = int(raw)
    _require(length <= MAX_COMPRESSED, "compressed_bound")
    return length


def _readback(path, length, end):
    # Independent reopen of the generated file, bounded to expected bytes + EOF sentinel.
    digest = hashlib.sha256()
    remaining = length
    with path.open("rb") as stream:
        while remaining:
            part = _read(stream, min(CHUNK, remaining), end)
            _require(part, "readback_length")
            digest.update(part)
            remaining -= len(part)
        _require(not _read(stream, 1, end), "readback_length")
    return digest.digest()


def _stage(body, root, length, end):
    """Private test seam: only caller creates its own disposable synthetic root."""
    path = root / NAME
    digest = hashlib.sha256()
    remaining = length
    _deadline(end)
    # Exclusive creation; no replacement, promotion or baseline access.
    with path.open("xb") as target:
        while remaining:
            part = _read(body, min(CHUNK, remaining), end)
            _require(part, "body_short")
            _deadline(end)
            written = target.write(part)
            _deadline(end)
            _require(type(written) is int and written == len(part), "write_short")
            digest.update(part)
            remaining -= len(part)
        # One synthetic look-ahead byte, never staged, to detect excess input.
        _require(not _read(body, 1, end), "body_overlong")
    _deadline(end)
    _require(_readback(path, length, end) == digest.digest(), "readback_hash")
    _deadline(end)


def rehearse_transfer(response, *, method="GET", url=URL):
    """Synthetic bytes only; no external source or path accepted.

    The response is already materialized in memory. This models application
    framing and staging, not network/TLS, hard time, RSS, disk or custody limits.
    """
    attempts, status, verified = 0, None, 0
    reason, result = "synthetic_transfer_only", "PASS"
    try:
        _require(type(method) is str and method == "GET" and type(url) is str and url == URL,
                 "scope")
        _require(type(response) is bytes and len(response) <= HEADER_CAP + MAX_COMPRESSED + 1,
                 "synthetic_input_bound")
        end = time.monotonic() + WALL_SECONDS
        attempts = 1  # one fake response, NOT an HTTP send
        with io.BytesIO(response) as stream:
            status, fields = _headers(stream, end)
            _require(status == 200, "http_status")
            length = _length(fields)
            with tempfile.TemporaryDirectory(prefix="mrr004c2a-synthetic-") as directory:
                _stage(stream, Path(directory), length, end)
            _deadline(end)
        verified = length
    except _Hold as exc:
        result, reason = "HOLD", str(exc)
    except (OSError, ValueError, RuntimeError):
        # Never disclose paths or raw exceptions.
        result, reason = "HOLD", "synthetic_io_or_host"
    return dict(result=result, reason=reason, attempted=0,
                synthetic_attempts=attempts, http_status=status, verified_bytes=verified,
                hash_match=result == "PASS", download_authorized=False,
                private_custody_verified=False, baseline_authorized=False,
                source_activation=False, publication_authorized=False)
