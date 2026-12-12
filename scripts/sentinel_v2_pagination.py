"""Bounded V2 page traversal using existing transport; no live entrypoint."""
from scripts.probe_sentinel_extended_windows import (
    STAC_SEARCH, MAX_PAGES, _get_url, _check_url, fetch_page, next_request, query, utc_datetime,
)
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256
from scripts.sentinel_v2_control import inventory, compare

def collect(session, method, geometry, day, budget):
    body = query(geometry, day, day)
    if method not in ("GET", "POST"):
        raise ValueError("invalid initial method")
    url = _get_url(body) if method == "GET" else STAC_SEARCH
    page_body = body if method == "POST" else None
    seen, pages = set(), []
    while True:
        _check_url(url)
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
