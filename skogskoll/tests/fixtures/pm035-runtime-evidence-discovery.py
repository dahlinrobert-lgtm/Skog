"""Inert B2b discovery receipt rehearsal, never HTTP or authorization.

Input ledger is caller-supplied bytes and independently recorded hash. Positive
observations are still unverified declarations. Plans/lengths are private;
only sanitized() may be published. Transport/time enforcement is NOT provided.
"""
import base64
import hashlib
import json
import re

VERSION = "1.66.1"
NAMES = ("playwright", "playwright-core")
INDEX = "application/vnd.oci.image.index.v1+json"
MAX_LEDGER = 128 * 1024
MAX_BODY = 256 * 1024
MAX_HEADERS = 16 * 1024
MAX_ARCHIVE_HINT = 64 * 1024 * 1024
MAX_DESCRIPTORS = 32


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def json_object(raw, limit):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate JSON key")
            result[k] = v
        return result

    def constant(_):
        raise ValueError("nonfinite JSON")

    require(type(raw) is bytes and 0 < len(raw) <= limit, "JSON byte bound")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                           parse_constant=constant)
    except (UnicodeError, RecursionError, ValueError):
        raise ValueError("invalid bounded JSON") from None
    require(type(value) is dict, "JSON object required")
    return value


def digest(value):
    return type(value) is str and re.fullmatch(r"sha256:[0-9a-f]{64}", value) is not None


def sri(value):
    if type(value) is not str or not value.startswith("sha512-"):
        return False
    try:
        raw = base64.b64decode(value[7:], validate=True)
        return len(raw) == 64 and base64.b64encode(raw).decode() == value[7:]
    except ValueError:
        return False


def plan(raw, expected_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_LEDGER
            and type(expected_sha256) is str and
            re.fullmatch(r"[a-f0-9]{64}", expected_sha256) and
            hashlib.sha256(raw).hexdigest() == expected_sha256, "ledger pin")
    obj = json_object(raw, MAX_LEDGER)
    require(obj.get("schema") == "pm035-private-descriptor-ledger-v1"
            and obj.get("version") == VERSION and obj.get("decision") == "HOLD"
            and obj.get("canonical_original_match") is True
            and obj.get("semantic_replay_consistent") is True
            and all(obj.get(k) is False for k in (
                "source_authenticity_verified", "runtime_qualified",
                "acquisition_authorized", "browser_authorized",
                "hosting_authorized", "publication_authorized")), "ledger scope")
    oci = obj.get("oci")
    require(type(oci) is dict and oci.get("registry_repository") == "mcr.microsoft.com/playwright"
            and oci.get("platform") == "linux/amd64", "OCI scope")
    roster = []
    subjects = []
    for kind in ("index", "manifest"):
        value = oci.get(kind)
        require(type(value) is dict and digest(value.get("digest")), "subject identity")
        subjects.append(value["digest"])
        roster.append({"id": "oci-" + kind, "method": "GET",
                       "url": "https://mcr.microsoft.com/v2/playwright/referrers/" + value["digest"]})
    require(subjects[0] != subjects[1], "subject alias")
    packages = obj.get("npm")
    require(type(packages) is list and len(packages) == 2, "npm roster")
    for item, name in zip(packages, NAMES):
        url = f"https://registry.npmjs.org/{name}/-/{name}-{VERSION}.tgz"
        require(type(item) is dict and item.get("name") == name
                and item.get("version") == VERSION and item.get("tarball") == url
                and sri(item.get("sri")) and "archive_bytes" in item
                and item["archive_bytes"] is None
                and item.get("archive_bytes_verified") is False
                and item.get("dependency_closure_verified") is False, "npm identity")
        roster.append({"id": "npm-" + name, "method": "HEAD", "url": url})
    return roster


def headers(value):
    require(type(value) is list and len(value) <= 64, "header roster")
    out = {}
    total = 0
    for pair in value:
        require(type(pair) is list and len(pair) == 2, "header pair")
        key, val = pair
        require(type(key) is str and re.fullmatch(r"[A-Za-z0-9-]{1,64}", key)
                and type(val) is str and len(val) <= 4096
                and all(32 <= ord(ch) < 127 for ch in val), "header syntax")
        key = key.lower()
        require(key not in out, "duplicate header")
        out[key] = val
        total += len(key) + len(val) + 4
    require(total <= MAX_HEADERS, "header limit")
    require(not set(out) & {"location", "link", "transfer-encoding", "content-range"}
            and out.get("content-encoding", "identity") == "identity", "alternate/partial representation")
    return out


def length(h, maximum):
    val = h.get("content-length")
    require(type(val) is str and re.fullmatch(r"[1-9][0-9]{0,8}", val)
            and int(val) <= maximum, "unknown or excessive length")
    return int(val)


def referrers(raw, h):
    require(h.get("content-type") == INDEX and type(raw) is bytes
            and length(h, MAX_BODY) == len(raw), "referrer framing")
    obj = json_object(raw, MAX_BODY)
    require(type(obj.get("schemaVersion")) is int and obj["schemaVersion"] == 2
            and obj.get("mediaType") == INDEX, "referrer index")
    entries = obj.get("manifests")
    require(type(entries) is list and len(entries) <= MAX_DESCRIPTORS, "referrer count")
    seen = set()
    for entry in entries:
        require(type(entry) is dict and digest(entry.get("digest"))
                and type(entry.get("size")) is int and 0 < entry["size"] <= (1 << 53)-1
                and type(entry.get("mediaType")) is str and 0 < len(entry["mediaType"]) <= 256
                and type(entry.get("artifactType")) is str and 0 < len(entry["artifactType"]) <= 256
                and not set(entry) & {"urls", "data"}
                and entry["digest"] not in seen, "referrer descriptor")
        seen.add(entry["digest"])
    return len(entries)


def review(raw, expected_sha256, observations):
    roster = plan(raw, expected_sha256)
    require(type(observations) is list and len(observations) == len(roster), "complete four-slot roster")
    counts, lengths = [], []
    for requested, received in zip(roster, observations):
        require(type(received) is dict and set(received) == {"request", "status", "headers", "body"}
                and received["request"] == requested
                and type(received["status"]) is int and received["status"] == 200, "request/status mismatch")
        h = headers(received["headers"])
        if requested["method"] == "GET":
            counts.append(referrers(received["body"], h))
        else:
            require(received["body"] == b"" and type(received["body"]) is bytes
                    and h.get("content-type") in {"application/gzip", "application/x-gzip",
                                                 "application/octet-stream"}, "HEAD representation")
            lengths.append(length(h, MAX_ARCHIVE_HINT))
    return {"decision": "HOLD", "referrer_counts": counts, "head_length_hints": lengths,
            "verified_payloads": 0, "source_authenticity_verified": False,
            "archive_sizes_verified": False, "acquisition_authorized": False,
            "runtime_qualified": False, "browser_authorized": False}


def sanitized(result):
    require(result.get("decision") == "HOLD", "review state")
    return {"decision": "HOLD", "referrer_lists_observed": len(result["referrer_counts"]),
            "head_length_hints_observed": len(result["head_length_hints"]),
            "verified_payloads": 0, "archive_sizes_verified": False,
            "source_authenticity_verified": False, "runtime_qualified": False,
            "acquisition_authorized": False, "browser_authorized": False}
