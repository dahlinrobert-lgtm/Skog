"""P1c.0a: local, invented exact-size gzip/base64 challenge only.

No paths, credentials, source callbacks, network or real decoder entrypoint.
Synthetic pins are intentionally unrelated to the historical source object.
Application buffer checks are NOT hard wire/CPU/RSS/time limits.
"""
import base64
import binascii
import hashlib
import json
import math
import struct
import zlib

RAW_BYTES = 360207
DECODED_BYTES = 360159
BASE64_CHARS = 480276
MAX_DECODED = 16 * 1024 * 1024
MAX_ROWS = 10000
CHUNK = 65536
# Exact synthetic pins; Git identity independently computed with git hash-object.
SHA256 = "5406206ae3d07efe0f9590f6ba7caec1235198a29f74eaa782f70cf611ee88c6"
GIT_SHA1 = "4da6852b3ab1c54d70b3993fbb7aa3460b733336"
DECODED_SHA256 = "a9bebba921bea0b58e3c139d4e6fb07b4f37bbfecb86c84f422b1353ee88a17e"


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _git_hash(blob):
    return hashlib.sha1(f"blob {len(blob)}\0".encode("ascii") + blob).hexdigest()


def _json_bytes(padding):
    frame = {"kind": "synthetic-p1c0a-v1", "feature_count": 3,
             "features": [{"id": "SYN-0001", "geometry": {"kind": "invented"}},
                          {"id": "SYN-0002", "geometry": None},
                          {"id": "SYN-0003", "geometry": {"kind": "invented"}}],
             "padding": "x" * padding}
    return json.dumps(frame, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def fixture():
    """Deterministic gzip composed of six stored DEFLATE blocks, no source bytes."""
    body = _json_bytes(DECODED_BYTES - len(_json_bytes(0)))
    blocks = []
    for offset in range(0, len(body), 65535):
        block = body[offset:offset + 65535]
        blocks.append(bytes([int(offset + len(block) == len(body))])
                      + struct.pack("<HH", len(block), 0xFFFF ^ len(block)) + block)
    raw = (b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" + b"".join(blocks)
           + struct.pack("<II", zlib.crc32(body), len(body)))
    _require(len(raw) == RAW_BYTES and len(body) == DECODED_BYTES, "fixture size drift")
    return raw


def accept_synthetic_base64(encoded):
    """Fixed in-memory ASCII envelope; cannot accept the real candidate."""
    _require(type(encoded) is str and len(encoded) == BASE64_CHARS and encoded.isascii(), "base64 envelope size/type")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("invalid base64") from None
    _require(base64.b64encode(raw).decode("ascii") == encoded, "noncanonical base64")
    _require(len(raw) == RAW_BYTES and hashlib.sha256(raw).hexdigest() == SHA256
             and _git_hash(raw) == GIT_SHA1, "synthetic identity")
    return raw


def _decode_single_member(raw, limit=MAX_DECODED):
    """Application-level bounded zlib output; helper tested on artificial faults."""
    _require(type(raw) is bytes and 0 < len(raw) <= RAW_BYTES
             and type(limit) is int and 0 < limit <= MAX_DECODED, "decode input bounds")
    decoder = zlib.decompressobj(wbits=31)
    output = bytearray()
    for offset in range(0, len(raw), CHUNK):
        _require(not decoder.eof, "trailing member or bytes")
        chunk = raw[offset:offset + CHUNK]
        try:
            part = decoder.decompress(chunk, limit - len(output) + 1)
        except zlib.error:
            raise ValueError("invalid gzip") from None
        _require(len(part) <= limit - len(output), "decoded cap")
        output.extend(part)
        _require(not decoder.unconsumed_tail and not decoder.unused_data, "trailing member or bytes")
    _require(decoder.eof, "truncated gzip")
    return bytes(output)


def _pairs(items):
    result = {}
    for key, value in items:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _finite(text):
    value = float(text)
    _require(math.isfinite(value), "nonfinite number")
    return value


def _strict_synthetic_frame(body):
    _require(type(body) is bytes and 0 < len(body) <= MAX_DECODED, "JSON input bounds")
    try:
        data = json.loads(body.decode("utf-8", errors="strict"), object_pairs_hook=_pairs,
                          parse_constant=lambda _: _require(False, "nonfinite constant"),
                          parse_float=_finite)
    except (UnicodeError, RecursionError, json.JSONDecodeError):
        raise ValueError("invalid JSON encoding/shape") from None
    _require(type(data) is dict and set(data) == {"kind", "feature_count", "features", "padding"}
             and data["kind"] == "synthetic-p1c0a-v1" and type(data["padding"]) is str
             and all(c == "x" for c in data["padding"]), "invented frame schema")
    rows = data["features"]
    n = data["feature_count"]
    _require(type(n) is int and type(rows) is list and 0 <= n <= MAX_ROWS and n == len(rows), "frame count")
    ids = set()
    null_count = 0
    for row in rows:
        _require(type(row) is dict and set(row) == {"id", "geometry"}
                 and type(row["id"]) is str and len(row["id"]) == 8
                 and row["id"].isascii() and row["id"].startswith("SYN-") and row["id"][4:].isdigit()
                 and row["id"] not in ids, "invented identity")
        ids.add(row["id"])
        geometry = row["geometry"]
        _require(geometry is None or geometry == {"kind": "invented"}, "invented geometry shape")
        null_count += geometry is None
    return {"synthetic_features": n, "synthetic_null_geometry": null_count}


def report():
    """Run only the pinned synthetic fixture. No source bytes or real parser."""
    raw = accept_synthetic_base64(base64.b64encode(fixture()).decode("ascii"))
    body = _decode_single_member(raw)
    _require(len(body) == DECODED_BYTES and hashlib.sha256(body).hexdigest() == DECODED_SHA256,
             "synthetic decoded identity")
    frame = _strict_synthetic_frame(body)
    return {"scope": "synthetic_only", "synthetic_raw_bytes": len(raw), "synthetic_base64_chars": BASE64_CHARS,
            "synthetic_decoded_bytes": len(body), **frame, "decision": "HOLD",
            "source_access_allowed": False, "private_access_allowed": False, "actual_transfer_allowed": False,
            "actual_content_parse_allowed": False, "production_allowed": False, "notifications_allowed": False}
