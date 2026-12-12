"""Bounded V2 page traversal using existing transport; no live entrypoint."""
import json
from urllib.parse import parse_qs, urlsplit
from scripts.probe_sentinel_extended_windows import (
    STAC_SEARCH, MAX_PAGES, _get_url, _check_url, fetch_page, next_request, query, utc_datetime,
)
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256
from scripts.sentinel_v2_control import inventory, compare

def check_scope(method, url, page_body, original):
    """Conservative explicit-scope policy; opaque cursor-only links are not accepted."""
    parts = urlsplit(url)
    if parts.fragment:
        raise ValueError("unexpected continuation fragment")
    params = parse_qs(parts.query, keep_blank_values=True, strict_parsing=True)
    cursor_keys = {"page", "token", "cursor"}
    if method == "POST":
        if set(params) - cursor_keys or not isinstance(page_body, dict):
            raise ValueError("unexpected POST continuation")
        if set(page_body) - set(original) - cursor_keys:
            raise ValueError("unexpected POST fields")
        if any(page_body.get(k) != v for k,v in original.items()):
            raise ValueError("POST scope changed")
    elif method == "GET":
        expected = parse_qs(urlsplit(_get_url(original)).query, keep_blank_values=True)
        if set(params) - set(expected) - cursor_keys:
            raise ValueError("unexpected GET fields")
        for key, value in expected.items():
            actual = params.get(key)
            if key == "intersects":
                if not actual or len(actual) != 1 or json.loads(actual[0]) != original["intersects"]:
                    raise ValueError("GET geometry changed")
            elif actual != value:
                raise ValueError("GET scope changed")
    else:
        raise ValueError("invalid continuation method")
    if any(len(v) != 1 or not v[0] for v in params.values()):
        raise ValueError("ambiguous continuation parameter")

def collect(session, method, geometry, day, budget):
    body = query(geometry, day, day)
    if method not in ("GET", "POST"):
        raise ValueError("invalid initial method")
    url = _get_url(body) if method == "GET" else STAC_SEARCH
    page_body = body if method == "POST" else None
    seen, pages = set(), []
    while True:
        _check_url(url)
        check_scope(method, url, page_body, body)
        if len(pages) >= MAX_PAGES:
            raise ValueError("page cap exceeded")
        fingerprint = (method, url, canonical_sha256(page_body))
        if fingerprint in seen:
            raise ValueError("pagination cycle")
        seen.add(fingerprint)
        page = fetch_page(session, method, url, page_body, budget)
        for item in page["features"]:
            if utc_datetime(item).date() != day:
                raise ValueError("scene outside acquisition day")
        pages.append(page)
        continuation = next_request(page, url, body)
        if continuation is None:
            inventory(pages)
            return pages
        method, url, page_body = continuation

def control(session, geometry, day, known_id, known_acquired_at, budget):
    get_pages = collect(session, "GET", geometry, day, budget)
    post_pages = collect(session, "POST", geometry, day, budget)
    return compare(get_pages, post_pages, known_id, known_acquired_at)
