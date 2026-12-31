"""Offline-only Z2 candidate: injected feed/ZIP responses, no live adapter or CLI."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

from scripts.samrad_gpkg_local_inventory import NAME, ZIP_LIMIT, inspect

HOST = "https://geodpags.skogsstyrelsen.se"
FEED = HOST + "/geodataport/feeds/Samrad.xml"
# Validation fence only: never construct a request from this constant.
ALLOWED_LINK = HOST + "/geodataport/data/" + NAME
ATOM = "{http://www.w3.org/2005/Atom}"
FEED_LIMIT = 256 * 1024
CHUNK = 64 * 1024
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})")


REASONS = frozenset({
    "invalid_length", "invalid_updated", "feed_size", "unsafe_xml", "invalid_xml",
    "not_atom_feed", "xml_base_unsupported", "unexpected_zip_link",
    "missing_or_ambiguous_zip_link", "unexpected_response", "duplicate_header",
    "unexpected_encoding", "unexpected_media", "missing_length",
    "response_read_contract", "body_limit", "body_length", "feed_length_mismatch",
    "inventory_hold",
})


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def length(value, cap):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,9}", value)
            and int(value) <= cap, "invalid_length")
    return int(value)


def updated(node):
    nodes = node.findall(ATOM + "updated")
    require(len(nodes) == 1 and not list(nodes[0]), "invalid_updated")
    value = nodes[0].text
    require(isinstance(value, str) and STAMP.fullmatch(value), "invalid_updated")
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise Hold("invalid_updated") from None
    return value


@dataclass(frozen=True)
class Delivery:
    url: str
    feed_updated: str
    entry_updated: str
    declared_bytes: int | None


def parse_feed(raw):
    require(type(raw) is bytes and 0 < len(raw) <= FEED_LIMIT, "feed_size")
    try:
        source = raw.decode("utf-8-sig", "strict")
        require("\x00" not in source and not re.search(r"<!\s*(?:DOCTYPE|ENTITY)", source, re.I),
                "unsafe_xml")
        root = ET.fromstring(source)
    except (UnicodeError, ET.ParseError):
        raise Hold("invalid_xml") from None
    require(root.tag == ATOM + "feed", "not_atom_feed")
    require(not any("{http://www.w3.org/XML/1998/namespace}base" in n.attrib for n in root.iter()),
            "xml_base_unsupported")
    candidates = []
    # Only an entry-bound ZIP link supplies a versioned candidate.
    for entry in root.findall(ATOM + "entry"):
        for link in entry.findall(ATOM + "link"):
            href = link.get("href", "")
            if link.get("type") == "application/zip" or NAME in href:
                require(href == ALLOWED_LINK, "unexpected_zip_link")
                require(link.get("type") == "application/zip"
                        and link.get("rel", "alternate") in ("alternate", "enclosure"),
                        "unexpected_zip_link")
                declared = link.get("length")
                candidates.append(Delivery(href, updated(root), updated(entry),
                                           None if declared is None else length(declared, ZIP_LIMIT)))
    require(len(candidates) == 1, "missing_or_ambiguous_zip_link")
    return candidates[0]


def response_length(response, url, cap, media, *, required):
    # Injected response contract: exact final URL and raw header pairs.
    require(response.url == url and type(response.status) is int and response.status == 200,
            "unexpected_response")
    headers = {}
    for name, value in response.headers:
        key = name.lower()
        if key in ("content-length", "content-type", "content-encoding", "transfer-encoding"):
            require(key not in headers, "duplicate_header")
            headers[key] = value
    require(headers.get("content-encoding", "identity").lower() == "identity"
            and "transfer-encoding" not in headers, "unexpected_encoding")
    require(headers.get("content-type", "").split(";", 1)[0].strip().lower() in media,
            "unexpected_media")
    value = headers.get("content-length")
    require(value is not None or not required, "missing_length")
    return None if value is None else length(value, cap)


def read_bounded(response, cap, declared, sink):
    limit = cap if declared is None else declared
    count = 0
    digest = hashlib.sha256()
    while True:
        allowance = min(CHUNK, limit - count + 1)
        payload = response.read(allowance)
        require(type(payload) is bytes and len(payload) <= allowance, "response_read_contract")
        if not payload:
            break
        count += len(payload)
        require(count <= limit, "body_limit")
        digest.update(payload)
        sink(payload)
    require(count > 0 and (declared is None or count == declared), "body_length")
    return count, digest.hexdigest()


def rehearse(fetch):
    """Injected GET-only transport; caller supplies synthetic responses.

    No default fetcher, credentials, retry, files retained, network or scheduler.
    On a real adapter, independent time/egress/redirect enforcement is mandatory.
    """
    attempts = 0
    result = {"status": "HOLD", "source_authenticity_proven": False,
              "national_completeness_proven": False, "snapshot_written": False,
              "production_authorized": False}
    try:
        attempts += 1
        with fetch(FEED) as response:
            declared = response_length(response, FEED, FEED_LIMIT,
                                       {"application/atom+xml", "application/xml", "text/xml"},
                                       required=False)
            raw = bytearray()
            _, feed_digest = read_bounded(response, FEED_LIMIT, declared, raw.extend)
        delivery = parse_feed(bytes(raw))
        with tempfile.TemporaryDirectory(prefix="samrad-z2-fixture-") as directory:
            path = Path(directory) / NAME
            attempts += 1
            with fetch(delivery.url) as response:
                declared = response_length(response, delivery.url, ZIP_LIMIT,
                                           {"application/zip", "application/octet-stream"},
                                           required=True)
                require(delivery.declared_bytes is None or delivery.declared_bytes == declared,
                        "feed_length_mismatch")
                with path.open("xb") as target:
                    count, digest = read_bounded(response, ZIP_LIMIT, declared, target.write)
            inventory = inspect(path, digest)
            require(inventory["status"] == "PASS_LOCAL_INVENTORY_ONLY"
                    and inventory["zip_bytes"] == count and inventory["zip_sha256"] == digest,
                    "inventory_hold")
        result.update(status="PASS_SYNTHETIC_ACQUISITION_ONLY", byte_count=count,
                      zip_sha256=digest, feed_sha256=feed_digest,
                      feed_updated=delivery.feed_updated, entry_updated=delivery.entry_updated,
                      inventory_status=inventory["status"])
    except Hold as exc:
        result["reason"] = str(exc) if str(exc) in REASONS else "transport_or_inventory_hold"
    except Exception:
        result["reason"] = "transport_or_inventory_hold"
    result["attempted_fixture_gets"] = attempts
    return result
