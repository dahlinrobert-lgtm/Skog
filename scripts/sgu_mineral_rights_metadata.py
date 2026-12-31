"""MRR-002a: isolated metadata probe candidate; no CLI, scheduling or source writes."""
import http.client
import json
import ssl
import time

HOST = "api.sgu.se"
ROOT = "/oppnadata/mineralrattigheter/ogc/features/v1"
COLLECTIONS = (
    "ut-metaller-industrimineral-ansokta",
    "ut-metaller-industrimineral-beviljade",
    "ut-metaller-industrimineral-forbud",
    "ut-metaller-industrimineral-forfallna",
)
PATHS = (ROOT, ROOT + "/collections", ROOT + "/conformance") + tuple(
    ROOT + "/collections/" + name + "/queryables" for name in COLLECTIONS
)
DATES = (
    ("appl_date", "export_date"),
    ("appl_date", "dec_date", "validfrom", "validto", "export_date"),
    ("validfrom", "validto", "export_date"),
    ("validfrom", "validto", "export_date"),
)
CAP = 512 * 1024
TOTAL_SECONDS = 240
SOCKET_SECONDS = 10
CORE = "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core"
MEDIA = {"application/json", "application/schema+json"}


class Stop(Exception):
    """Fixed diagnostic codes only; no upstream values."""


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Stop("duplicate_json_key")
        result[key] = value
    return result


def invalid_constant(_):
    raise Stop("invalid_json")


def inspect_schema(index, payload):
    if not isinstance(payload, dict) or "features" in payload or payload.get("type") in (
        "Feature", "FeatureCollection"
    ):
        raise Stop("unexpected_shape")
    if index == 0:
        links = payload.get("links")
        if not isinstance(links, list) or not links or not all(
            isinstance(link, dict) and isinstance(link.get("href"), str)
            and isinstance(link.get("rel"), str) for link in links
        ):
            raise Stop("landing_schema")
        return {"landing_links_present": True}
    if index == 1:
        rows = payload.get("collections")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) and isinstance(row.get("id"), str) for row in rows
        ):
            raise Stop("collections_schema")
        ids = [row["id"] for row in rows]
        if len(set(ids)) != len(ids) or not set(COLLECTIONS).issubset(ids):
            raise Stop("collection_scope_mismatch")
        return {"collection_count": len(ids), "required_collections_present": True}
    if index == 2:
        classes = payload.get("conformsTo")
        if not isinstance(classes, list) or not all(isinstance(x, str) for x in classes):
            raise Stop("conformance_schema")
        if CORE not in classes:
            raise Stop("core_not_declared")
        return {"core_declared": True, "conformance_count": len(classes)}
    props = payload.get("properties")
    if payload.get("type") != "object" or not isinstance(props, dict):
        raise Stop("queryables_schema")
    # Conservative check; unfamiliar encodings are HOLD, not silently mapped.
    required = ("permitid",) + DATES[index - 3]
    for key in required:
        field = props.get(key)
        if not isinstance(field, dict) or field.get("type") != "string":
            raise Stop("required_field_type")
        if key != "permitid" and field.get("format") not in ("date", "date-time"):
            raise Stop("required_date_format")
    return {"permitid_string": True, "date_fields_verified": list(required[1:])}


def fetch(index, deadline, *, connection_factory=http.client.HTTPSConnection, clock=time.monotonic):
    """Exactly one fixed-path GET; never follow redirects or payload links.

    Body-read cap, not full wire-byte cap; HTTP library may buffer headers/body.
    Socket timeouts are inactivity limits; a future pinned runner must also
    impose an external wall-clock process timeout.
    """
    if type(index) is not int or not 0 <= index < len(PATHS):
        raise Stop("invalid_request_index")
    remaining = deadline - clock()
    if remaining <= 0:
        raise Stop("deadline")
    conn = None
    try:
        conn = connection_factory(HOST, 443, timeout=min(SOCKET_SECONDS, remaining),
                                  context=ssl.create_default_context())
        conn.request("GET", PATHS[index], headers={
            "Accept": "application/schema+json, application/json" if index >= 3 else "application/json",
            "Accept-Encoding": "identity",
            "Connection": "close",
        })
        response = conn.getresponse()
        status = response.status
        if status != 200:
            # No response body or redirect target is retained.
            return {"http_status": status, "result": "HOLD", "reason": "http_status"}
        media = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
        if media not in MEDIA:
            raise Stop("content_type")
        if response.getheader("Content-Encoding", "identity").lower() != "identity":
            raise Stop("content_encoding")
        length = response.getheader("Content-Length")
        if length is not None:
            if not length.isascii() or not length.isdecimal() or len(length) > 10:
                raise Stop("content_length")
            if int(length) >= CAP:
                raise Stop("body_cap")
        body = bytearray()
        while len(body) < CAP:
            remaining = deadline - clock()
            if remaining <= 0:
                raise Stop("deadline")
            if conn.sock is not None:
                conn.sock.settimeout(min(SOCKET_SECONDS, remaining))
            chunk = response.read1(min(16384, CAP - len(body)))
            if not chunk:
                break
            body.extend(chunk)
        if len(body) >= CAP:
            raise Stop("body_cap")
        if length is not None and len(body) != int(length):
            raise Stop("body_length_mismatch")
        if clock() >= deadline:
            raise Stop("deadline")
        payload = json.loads(body.decode("utf-8"), object_pairs_hook=unique_pairs,
                             parse_constant=invalid_constant)
        details = inspect_schema(index, payload)
        return {"http_status": 200, "content_type": media, "body_bytes": len(body),
                "result": "PASS", **details}
    except Stop as exc:
        return {"result": "HOLD", "reason": str(exc)}
    except (OSError, http.client.HTTPException, UnicodeError, ValueError, RecursionError):
        return {"result": "HOLD", "reason": "transport_or_json"}
    finally:
        if conn is not None:
            conn.close()


def probe(*, fetcher, clock=time.monotonic):
    """Explicit injected transport only; no standalone live entry point."""
    start = clock()
    rows = []
    for index in range(len(PATHS)):
        if clock() >= start + TOTAL_SECONDS:
            break
        row = fetcher(index, start + TOTAL_SECONDS)
        rows.append({"request_index": index, **row})
        if row.get("result") != "PASS":
            break
    return {"probe": "MRR-002a", "result": "PASS" if len(rows) == len(PATHS)
            and all(row["result"] == "PASS" for row in rows) else "HOLD",
            "observations": rows, "source_activation": False}
