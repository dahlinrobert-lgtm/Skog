"""Local, consent-gated STAC image capability reconnaissance, no asset access.

No network is used by importing this module or by its default CLI. A future
separately approved local run uses Basic auth only, no ambient proxy/cookies,
fixed HTTPS paths, standard TLS verification and subprocess time budgets.
Worker stdout is exclusively a bounded, sanitized JSON summary.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import http.client
import json
from pathlib import Path
import re
import ssl
import subprocess
import sys
import time
import warnings

HOST = "api.lantmateriet.se"
BASE = "/stac-bild/v1/"
PATHS = {"root": BASE, "conformance": BASE + "conformance",
         "collections": BASE + "collections"}
STAGES = tuple(PATHS)
DIAGNOSTIC_STAGE = "collections_diagnostic"
CENSUS_STAGE = "collections_census"
WORKER_STAGES = (*STAGES, DIAGNOSTIC_STAGE, CENSUS_STAGE)
COLLECTION_DIAGNOSTICS = frozenset({
    "top_level_not_object", "links_missing", "links_not_list", "links_limit",
    "link_not_object", "link_rel_missing", "link_rel_not_string",
    "link_href_missing", "link_href_not_string", "pagination_unsupported",
    "collections_missing", "collections_not_list", "collections_limit",
    "collection_not_object", "collection_type_missing", "collection_type_unexpected",
    "collection_id_missing", "collection_id_not_string", "collection_id_policy",
    "collection_id_duplicate", "schema_accepted",
})
MAX_BODY = 1024 * 1024
MAX_LIST = 256
# Separate, bounded census only; never widen the original capability gate.
MAX_CENSUS_COLLECTIONS = 4096
MAX_WORKER_INPUT = 8192
MAX_SUMMARY = 4096
REQUEST_SECONDS = 15
TOTAL_SECONDS = 60
ERRORS = frozenset({
    "endpoint_denied", "invalid_credentials", "invalid_json", "invalid_schema",
    "unsupported_version", "missing_or_ambiguous_link", "link_denied",
    "pagination_unsupported", "response_type_denied", "response_encoding_denied",
    "response_size_denied", "http_redirect_denied", "http_unauthorized",
    "http_forbidden", "http_status_denied", "transport_failed", "deadline_exceeded",
    "worker_failed", "confirmation_required", "interactive_console_required",
})
KNOWN_CONFORMANCE = {"core_declared": "https://api.stacspec.org/v1.0.0/core",
                     "collections_declared": "https://api.stacspec.org/v1.0.0/collections",
                     "item_search_declared": "https://api.stacspec.org/v1.0.0/item-search"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z", re.ASCII)


class ProbeError(ValueError):
    def __init__(self, code):
        super().__init__(code if code in ERRORS else "worker_failed")


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ProbeError("invalid_json")
        result[key] = value
    return result


def _constant(_):
    raise ProbeError("invalid_json")


def _parse(raw, limit=MAX_BODY):
    if type(raw) is not bytes or not 1 <= len(raw) <= limit:
        raise ProbeError("response_size_denied")
    try:
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ProbeError("invalid_json") from None
    if type(body) is not dict:
        raise ProbeError("invalid_schema")
    return body


def _list(body, key):
    value = body.get(key)
    if type(value) is not list or len(value) > MAX_LIST:
        raise ProbeError("invalid_schema")
    return value


def _links(body):
    links = _list(body, "links")
    if any(type(x) is not dict or type(x.get("rel")) is not str
           or type(x.get("href")) is not str for x in links):
        raise ProbeError("invalid_schema")
    if any(x["rel"] == "next" for x in links):
        raise ProbeError("pagination_unsupported")
    return links


def _root_link(links, rel):
    link_rel = "data" if rel == "collections" else rel
    found = [x for x in links if x["rel"] == link_rel]
    if len(found) != 1:
        raise ProbeError("missing_or_ambiguous_link")
    p = PATHS[rel]
    # No URL normalization, urljoin, percent decoding or arbitrary endpoint.
    # Accept only explicitly enumerated absolute, root-relative or simple
    # relative spelling; actually request our fixed path, never the href.
    if found[0]["href"] not in ("https://" + HOST + p, p, rel):
        raise ProbeError("link_denied")
    if found[0].get("method", "GET") != "GET":
        raise ProbeError("link_denied")


def report_top_level(census):
    result = {"schema_reason": "top_level_not_object", "schema_accepted": False}
    if census:
        result["collection_count"] = None
    return result


def _diagnose_collections(raw, *, census=False):
    """First failed strict structural check; never emit server values or keys."""
    try:
        body = _parse(raw)
    except ProbeError as exc:
        if str(exc) != "invalid_schema":
            raise
        return report_top_level(census)
    count = None
    def report(reason):
        result = {"schema_reason": reason, "schema_accepted": reason == "schema_accepted"}
        if census:
            result["collection_count"] = count
        return result
    if "links" not in body:
        return report("links_missing")
    links = body["links"]
    if type(links) is not list:
        return report("links_not_list")
    if len(links) > MAX_LIST:
        return report("links_limit")
    for link in links:
        if type(link) is not dict:
            return report("link_not_object")
        if "rel" not in link:
            return report("link_rel_missing")
        if type(link["rel"]) is not str:
            return report("link_rel_not_string")
        if "href" not in link:
            return report("link_href_missing")
        if type(link["href"]) is not str:
            return report("link_href_not_string")
    if any(x["rel"] == "next" for x in links):
        return report("pagination_unsupported")
    if "collections" not in body:
        return report("collections_missing")
    collections = body["collections"]
    if type(collections) is not list:
        return report("collections_not_list")
    limit = MAX_CENSUS_COLLECTIONS if census else MAX_LIST
    if len(collections) > limit:
        return report("collections_limit")
    count = len(collections)
    ids = set()
    for c in collections:
        if type(c) is not dict:
            return report("collection_not_object")
        if "type" not in c:
            return report("collection_type_missing")
        if c["type"] != "Collection":
            return report("collection_type_unexpected")
        if "id" not in c:
            return report("collection_id_missing")
        cid = c["id"]
        if type(cid) is not str:
            return report("collection_id_not_string")
        if not ID.fullmatch(cid):
            return report("collection_id_policy")
        if cid in ids:
            return report("collection_id_duplicate")
        ids.add(cid)
    # Original positives still pass the original strict parser. Census is
    # only a structural observation, not promotion to capability acceptance.
    if not census:
        inspect("collections", raw)
    return report("schema_accepted")


def inspect(stage, raw):
    """Fixed schema/count summary, never returns arbitrary input values."""
    if stage not in STAGES:
        raise ProbeError("endpoint_denied")
    body = _parse(raw)
    if stage == "root":
        if body.get("type") != "Catalog" or body.get("id") != "lantmateriet-stac-bild":
            raise ProbeError("invalid_schema")
        if body.get("stac_version") != "1.0.0":
            raise ProbeError("unsupported_version")
        links = _links(body)
        for rel in ("conformance", "collections"):
            _root_link(links, rel)
        return {"catalog_id": "lantmateriet-stac-bild", "stac_version": "1.0.0",
                "fixed_links_verified": True}
    if stage == "conformance":
        values = _list(body, "conformsTo")
        if (not values or any(type(v) is not str or not 1 <= len(v) <= 512 for v in values)
                or len(set(values)) != len(values)):
            raise ProbeError("invalid_schema")
        if "links" in body:
            _links(body)
        return {"declared_conformance_count": len(values),
                **{name: uri in values for name, uri in KNOWN_CONFORMANCE.items()}}
    links = _links(body)
    collections = _list(body, "collections")
    ids = set()
    for c in collections:
        if type(c) is not dict or c.get("type") != "Collection":
            raise ProbeError("invalid_schema")
        cid = c.get("id")
        if type(cid) is not str or not ID.fullmatch(cid) or cid in ids:
            raise ProbeError("invalid_schema")
        ids.add(cid)
    # No IDs were preapproved for disclosure as part of this first probe.
    # Do not log even syntactically valid arbitrary server-supplied IDs.
    return {"collection_count": len(ids), "collection_ids_disclosed": False,
            "single_page_observed": True}


def _auth(username, password):
    if (type(username) is not str or type(password) is not str or not username or not password
            or ":" in username or max(len(username), len(password)) > 1024
            or any(ord(c) < 32 or ord(c) == 127 for c in username + password)):
        raise ProbeError("invalid_credentials")
    try:
        return "Basic " + base64.b64encode((username + ":" + password).encode("utf-8")).decode("ascii")
    except UnicodeError:
        raise ProbeError("invalid_credentials") from None


def _one_header(response, name):
    values = [v for k, v in response.getheaders() if k.lower() == name]
    if len(values) > 1:
        raise ProbeError("response_type_denied")
    return values[0] if values else None


def _https(stage, username, password):
    if stage not in WORKER_STAGES:
        raise ProbeError("endpoint_denied")
    path = PATHS["collections"] if stage in (DIAGNOSTIC_STAGE, CENSUS_STAGE) else PATHS[stage]
    auth = _auth(username, password)
    conn = None
    try:
        conn = http.client.HTTPSConnection(HOST, 443, timeout=REQUEST_SECONDS,
                                           context=ssl.create_default_context())
        conn.request("GET", path, headers={
            "Accept": "application/json", "Accept-Encoding": "identity",
            "Authorization": auth, "User-Agent": "Skogssikt-Ortofoto-capabilities/1.0"})
        response = conn.getresponse()
        status = response.status
        if status != 200:
            reason = ("http_redirect_denied" if 300 <= status <= 399 else
                      "http_unauthorized" if status == 401 else
                      "http_forbidden" if status == 403 else "http_status_denied")
            raise ProbeError(reason)
        content_type = _one_header(response, "content-type")
        if content_type is None or content_type.split(";", 1)[0].strip().lower() not in (
                "application/json", "application/geo+json", "application/vnd.stac+json"):
            raise ProbeError("response_type_denied")
        encoding = _one_header(response, "content-encoding")
        if encoding is not None and encoding.lower().strip() != "identity":
            raise ProbeError("response_encoding_denied")
        length = _one_header(response, "content-length")
        transfer = _one_header(response, "transfer-encoding")
        if transfer is not None and (transfer.strip().lower() != "chunked" or length is not None):
            raise ProbeError("response_type_denied")
        if length is not None and (not re.fullmatch(r"[0-9]{1,7}", length)
                                   or not 1 <= int(length) <= MAX_BODY):
            raise ProbeError("response_size_denied")
        raw = response.read(MAX_BODY + 1)
        if not 1 <= len(raw) <= MAX_BODY or (length is not None and len(raw) != int(length)):
            raise ProbeError("response_size_denied")
        if stage in (DIAGNOSTIC_STAGE, CENSUS_STAGE):
            return _diagnose_collections(raw, census=True) if stage == CENSUS_STAGE else _diagnose_collections(raw)
        return inspect(stage, raw)
    except ProbeError:
        raise
    except Exception:
        raise ProbeError("transport_failed") from None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _validate_summary(stage, value):
    if type(value) is not dict:
        raise ProbeError("worker_failed")
    if stage in (DIAGNOSTIC_STAGE, CENSUS_STAGE):
        expected = {"schema_reason", "schema_accepted"}
        if stage == CENSUS_STAGE:
            expected.add("collection_count")
        if (set(value) != expected
                or type(value["schema_reason"]) is not str
                or value["schema_reason"] not in COLLECTION_DIAGNOSTICS
                or value["schema_accepted"] is not (value["schema_reason"] == "schema_accepted")):
            raise ProbeError("worker_failed")
        if stage == CENSUS_STAGE:
            count = value["collection_count"]
            counted_reasons = {"schema_accepted", "collection_not_object",
                               "collection_type_missing", "collection_type_unexpected",
                               "collection_id_missing", "collection_id_not_string",
                               "collection_id_policy", "collection_id_duplicate"}
            if value["schema_reason"] in counted_reasons:
                if (type(count) is not int or not 0 <= count <= MAX_CENSUS_COLLECTIONS
                        or (count == 0 and not value["schema_accepted"])):
                    raise ProbeError("worker_failed")
            elif count is not None:
                raise ProbeError("worker_failed")
    elif stage == "root":
        if value != {"catalog_id": "lantmateriet-stac-bild", "stac_version": "1.0.0",
                     "fixed_links_verified": True} or value["fixed_links_verified"] is not True:
            raise ProbeError("worker_failed")
    elif stage == "conformance":
        if (set(value) != {"declared_conformance_count", *KNOWN_CONFORMANCE} or type(value["declared_conformance_count"]) is not int
                or any(type(value[name]) is not bool for name in KNOWN_CONFORMANCE)
                or not 1 <= value["declared_conformance_count"] <= MAX_LIST):
            raise ProbeError("worker_failed")
    elif stage == "collections":
        if (set(value) != {"collection_count", "collection_ids_disclosed", "single_page_observed"}
                or type(value["collection_count"]) is not int or not 0 <= value["collection_count"] <= MAX_LIST
                or value["collection_ids_disclosed"] is not False or value["single_page_observed"] is not True):
            raise ProbeError("worker_failed")
    else:
        raise ProbeError("endpoint_denied")
    return value


def run_probe(fetch, *, clock=time.monotonic):
    """Sequence controller: one attempt per stage, stop on any failure."""
    started = clock()
    summaries = {}
    attempts = 0
    try:
        for stage in STAGES:
            remaining = TOTAL_SECONDS - (clock() - started)
            if remaining <= 0:
                raise ProbeError("deadline_exceeded")
            attempts += 1
            summaries[stage] = _validate_summary(stage, fetch(stage, min(REQUEST_SECONDS, remaining)))
            if clock() - started >= TOTAL_SECONDS:
                raise ProbeError("deadline_exceeded")
    except ProbeError as exc:
        return {"status": "blocked", "stage": stage, "reason": str(exc),
                "attempted_requests": attempts, "completed_stages": list(summaries),
                "product_entitlement_verified": False, "assets_requested": False}
    return {"status": "capability_sequence_complete", "attempted_requests": attempts,
            "stages": summaries, "product_entitlement_verified": False,
            "assets_requested": False, "actual_reference_verified": False,
            "model_evaluation_authorized": False}


def run_collections_diagnostic(fetch):
    """Exactly one collections GET; no root/conformance repeat or promotion."""
    flags = {"attempted_requests": 1, "product_entitlement_verified": False,
             "assets_requested": False, "actual_reference_verified": False,
             "model_evaluation_authorized": False}
    try:
        result = _validate_summary(DIAGNOSTIC_STAGE, fetch(DIAGNOSTIC_STAGE, REQUEST_SECONDS))
    except ProbeError as exc:
        return {"status": "blocked", "stage": DIAGNOSTIC_STAGE, "reason": str(exc), **flags}
    return {"status": "collections_schema_diagnostic_complete", "stage": DIAGNOSTIC_STAGE,
            **result, **flags}


def run_collections_census(fetch):
    """One bounded collections-only census, never capability/entitlement approval."""
    flags = {"attempted_requests": 1, "product_entitlement_verified": False,
             "assets_requested": False, "actual_reference_verified": False,
             "model_evaluation_authorized": False, "strict_capability_verified": False}
    try:
        result = _validate_summary(CENSUS_STAGE, fetch(CENSUS_STAGE, REQUEST_SECONDS))
    except ProbeError as exc:
        return {"status": "blocked", "stage": CENSUS_STAGE, "reason": str(exc), **flags}
    return {"status": "collections_bounded_census_complete", "stage": CENSUS_STAGE,
            **result, **flags}


def _worker_fetch(stage, username, password, timeout):
    if stage not in WORKER_STAGES or not 0 < timeout <= REQUEST_SECONDS:
        raise ProbeError("endpoint_denied")
    # Credentials on private stdin, not command line or environment. Child
    # output is sanitized summary, not response body. No shell, no retry.
    data = json.dumps({"username": username, "password": password}, ensure_ascii=True).encode("ascii")
    if len(data) > MAX_WORKER_INPUT:
        raise ProbeError("invalid_credentials")
    try:
        child = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
                                "--private-worker", stage, "--confirm-live-local-metadata-only",
                                "--confirm-local-environment-terms"],
                               input=data, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise ProbeError("deadline_exceeded") from None
    except Exception:
        raise ProbeError("worker_failed") from None
    if child.returncode != 0:
        raise ProbeError("worker_failed")
    envelope = _parse(child.stdout, MAX_SUMMARY)
    if set(envelope) == {"error"}:
        error = envelope["error"]
        raise ProbeError(error if type(error) is str else "worker_failed")
    if set(envelope) != {"summary"}:
        raise ProbeError("worker_failed")
    return _validate_summary(stage, envelope["summary"])


def _emit(obj):
    print(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True))


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        _emit({"status": "blocked", "reason": "confirmation_required", "attempted_requests": 0})
        raise SystemExit(2)


def main(argv=None):
    parser = _SafeParser(description="Ortofoto STAC capability-only local probe (live gated)")
    parser.add_argument("--confirm-live-local-metadata-only", action="store_true")
    parser.add_argument("--confirm-local-environment-terms", action="store_true")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--collections-schema-diagnostic", action="store_true")
    modes.add_argument("--collections-bounded-census", action="store_true")
    parser.add_argument("--private-worker", choices=WORKER_STAGES, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if not (args.confirm_live_local_metadata_only and args.confirm_local_environment_terms):
        _emit({"status": "blocked", "reason": "confirmation_required", "attempted_requests": 0})
        return 2
    if args.private_worker:
        try:
            private = _parse(sys.stdin.buffer.read(MAX_WORKER_INPUT + 1), MAX_WORKER_INPUT)
            if set(private) != {"username", "password"}:
                raise ProbeError("invalid_credentials")
            _emit({"summary": _https(args.private_worker, private["username"], private["password"])})
        except ProbeError as exc:
            _emit({"error": str(exc)})
        except Exception:
            _emit({"error": "worker_failed"})
        return 0
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        _emit({"status": "blocked", "reason": "interactive_console_required", "attempted_requests": 0})
        return 2
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            username = getpass.getpass("Lantmäteriet username (hidden): ")
            password = getpass.getpass("Lantmäteriet password (hidden): ")
        _auth(username, password)
        controller = (run_collections_census if args.collections_bounded_census else
                      run_collections_diagnostic if args.collections_schema_diagnostic else run_probe)
        result = controller(lambda stage, timeout: _worker_fetch(stage, username, password, timeout))
    except (ProbeError, EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        _emit({"status": "blocked", "reason": "invalid_credentials", "attempted_requests": 0})
        return 2
    _emit(result)
    return 0 if result["status"] == "capability_sequence_complete" or (
        result["status"] in ("collections_schema_diagnostic_complete", "collections_bounded_census_complete")
        and result["schema_accepted"] is True) else 2


if __name__ == "__main__":
    sys.exit(main())
