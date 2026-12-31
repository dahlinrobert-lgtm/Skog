"""MRR-003b offline-only HEAD receipt rehearsal; never performs HTTP."""
import re

URL = "https://resource.sgu.se/data/oppnadata/mineralrattigheter/mineralrattigheter.zip"
MAX_HEADER_PAIRS = 64
MAX_FIXTURE_HEADER_CHARS = 16384
MAX_REPORTED_LENGTH = 2**63 - 1
TOKEN = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")
ETAG = re.compile(r'(W/)?"[!#-~]*"')


def rehearse_head(receipt):
    """Validate a normalized synthetic receipt, not actual transport evidence.

    No raw headers are returned. The length describes a selected representation,
    not downloaded bytes, count, decompressed size or freshness.
    """
    hold = {"result": "HOLD", "reported_bytes": None, "etag_kind": None,
            "last_modified_present": None, "source_activation": False,
            "download_authorized": False}
    keys = {"url", "method", "status", "redirected", "complete", "body_read", "headers"}
    if type(receipt) is not dict or set(receipt) != keys:
        return hold
    if (receipt["url"] != URL or receipt["method"] != "HEAD"
            or type(receipt["status"]) is not int or receipt["status"] != 200
            or receipt["redirected"] is not False or receipt["complete"] is not True
            or type(receipt["body_read"]) is not int or receipt["body_read"] != 0):
        return hold
    pairs = receipt["headers"]
    if type(pairs) is not list or not 1 <= len(pairs) <= MAX_HEADER_PAIRS:
        return hold
    relevant = {"content-length", "content-type", "content-encoding",
                "transfer-encoding", "content-range", "etag", "last-modified", "location"}
    headers = {}
    chars = 0
    for pair in pairs:
        if type(pair) is not tuple or len(pair) != 2:
            return hold
        name, value = pair
        if type(name) is not str or type(value) is not str:
            return hold
        chars += len(name) + len(value)
        if chars > MAX_FIXTURE_HEADER_CHARS or not TOKEN.fullmatch(name):
            return hold
        if any(not 32 <= ord(ch) <= 126 for ch in value):
            return hold
        name = name.lower()
        if name in relevant:
            if name in headers:
                return hold
            headers[name] = value.strip()
    if {"location", "content-range", "transfer-encoding"} & headers.keys():
        return hold
    if headers.get("content-encoding", "identity").lower() != "identity":
        return hold
    if headers.get("content-type", "").lower() not in {
        "application/zip", "application/octet-stream"
    }:
        return hold
    length = headers.get("content-length", "")
    if not re.fullmatch(r"[0-9]{1,19}", length):
        return hold
    size = int(length)
    if not 0 < size <= MAX_REPORTED_LENGTH:
        return hold
    etag = headers.get("etag")
    if etag is not None and not ETAG.fullmatch(etag):
        return hold
    if "last-modified" in headers and not headers["last-modified"]:
        return hold
    kind = "absent" if etag is None else ("weak" if etag.startswith("W/") else "strong")
    return {"result": "SYNTHETIC_PASS", "reported_bytes": size,
            "etag_kind": kind, "last_modified_present": "last-modified" in headers,
            "source_activation": False, "download_authorized": False}
