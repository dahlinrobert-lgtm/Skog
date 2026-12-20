"""Opt-in browser acceptance of the separate synthetic client. No downloads or server."""
from pathlib import Path
import argparse
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
ORIGIN = "https://journey-fixture.invalid"
PREFIX = "skogskoll/tests/browser/customer-journey/"
ASSETS = {
    PREFIX+"index.html": "text/html",
    PREFIX+"journey.css": "text/css",
    PREFIX+"ui.mjs": "text/javascript",
    PREFIX+"model.mjs": "text/javascript",
    PREFIX+"workspace.mjs": "text/javascript",
    PREFIX+"property-fixture.mjs": "text/javascript",
    PREFIX+"inbox-fixture.mjs": "text/javascript",
    PREFIX+"release-client.mjs": "text/javascript",
    "skogskoll/tests/browser/supabase-fixture.mjs": "text/javascript",
    **{f"skogskoll/src/{name}.mjs": "text/javascript" for name in (
        "watch-area-repository", "watch-area-preview", "geometry-match",
        "snapshot-envelope-adapter", "change-feed-contract")},
}

def response_for(url, method):
    if method != "GET":
        return None
    for path, mime in ASSETS.items():
        if url == f"{ORIGIN}/{path}":
            return mime, (ROOT / path).read_bytes()
    return None

class BoundaryTests(unittest.TestCase):
    def test_exact_assets(self):
        for path in ASSETS:
            self.assertIsNotNone(response_for(f"{ORIGIN}/{path}", "GET"))
    def test_denies_all_other_routes(self):
        for url in (f"{ORIGIN}/{PREFIX}index.html?query=true", f"{ORIGIN}/skogskoll/index.html",
                    f"{ORIGIN}/{PREFIX}../supabase-fixture.mjs", "https://esm.sh/supabase",
                    "https://example.supabase.co/rest/v1/watch_areas",
                    "https://a.tile.openstreetmap.org/1/1/1.png"):
            self.assertIsNone(response_for(url, "GET"))
        self.assertIsNone(response_for(f"{ORIGIN}/{PREFIX}index.html", "POST"))

def run_browser(executable):
    from playwright.sync_api import sync_playwright, expect
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable, headless=True,
            chromium_sandbox=True, args=["--disable-background-networking",
            "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND"])
        try:
            for width in (320, 375, 768, 1440):
                context = browser.new_context(viewport={"width":width,"height":850},
                    service_workers="block", offline=True, accept_downloads=False)
                blocked, errors = [], []
                def route_request(route):
                    reply = response_for(route.request.url, route.request.method)
                    if reply is None:
                        blocked.append("unexpected-request")
                        route.abort()
                    else:
                        mime, body = reply
                        route.fulfill(status=200, content_type=mime, body=body,
                            headers={"Cache-Control":"no-store"})
                context.route("**/*", route_request)
                context.route_web_socket("**/*", lambda ws: (blocked.append("websocket"), ws.close()))
                page = context.new_page()
                page.set_default_timeout(5000)
                page.on("pageerror", lambda _: errors.append("page-error"))
                try:
                    page.goto(f"{ORIGIN}/{PREFIX}index.html", wait_until="load")
                    expect(page.locator("#workspace")).to_be_hidden()
                    page.locator("#login-a").click()
                    expect(page.locator("#account")).to_have_text("Testkonto A")
                    page.locator("#add").click()
                    expect(page.locator("#areas li")).to_have_count(1)
                    page.locator('[data-view="overview"]').click()
                    expect(page.locator("#history-list li")).to_have_count(2)
                    expect(page.locator("#map-grid button")).to_have_count(2)
                    expect(page.locator("#events li")).to_have_count(2)
                    assert page.locator("#history-list li").evaluate_all("(nodes)=>nodes.map(n=>n.dataset.eventId)") == page.locator("#events li").evaluate_all("(nodes)=>nodes.map(n=>n.dataset.eventId)")
                    page.locator('[data-view="feed"]').click()
                    expect(page.locator("#events li")).to_have_count(2)
                    ids = page.locator("#events li").evaluate_all("(nodes)=>nodes.map(n=>n.dataset.eventId)")
                    page.locator("#events button").first.click()
                    expect(page.locator("#detail")).to_be_visible()
                    page.locator('[data-view="history"]').click()
                    expect(page.locator("#view-title")).to_have_text("Historik")
                    assert page.locator("#events li").evaluate_all("(nodes)=>nodes.map(n=>n.dataset.eventId)") == ids
                    page.locator('[data-view="map"]').click()
                    expect(page.locator("#map-grid button")).to_have_count(2)
                    assert page.locator("#map-grid button").evaluate_all("(nodes)=>nodes.map(n=>n.dataset.eventId)") == ids
                    page.locator("#day").select_option("2026-01-01")
                    expect(page.locator("#status")).to_contain_text("baslinje")
                    page.locator("#day").select_option("2026-01-02")
                    expect(page.locator("#status")).to_contain_text("inte verifierad")
                    page.locator("#day").select_option("2026-01-03")
                    expect(page.locator("#map-grid button")).to_have_count(2)
                    page.locator("#revoke").click()
                    expect(page.locator("#status")).to_have_text("Åtkomst nekad")
                    expect(page.locator("#map-grid button")).to_have_count(0)
                    page.locator("#logout").click()
                    expect(page.locator("#workspace")).to_be_hidden()
                    page.locator("#login-b").click()
                    expect(page.locator("#areas li")).to_have_count(0)
                    page.locator("#kind").select_option("polygon")
                    page.locator("#add").click()
                    page.locator('[data-view="feed"]').click()
                    expect(page.locator("#events li")).to_have_count(2)
                    page.locator('[data-view="watch"]').click()
                    page.locator("#property-search").click()
                    expect(page.locator("#property-candidates li")).to_have_count(2)
                    page.locator("#property-buffer").fill("500")
                    page.locator('[data-property-id="fixture-property-north"]').click()
                    expect(page.locator("#property-preview")).to_contain_text("2 ursprungliga delområden")
                    page.locator("#property-confirm").click()
                    expect(page.locator("#areas li")).to_have_count(2)
                    page.locator('[data-view="overview"]').click()
                    expect(page.locator("#events li")).to_have_count(3)
                    page.locator('[data-view="inbox"]').click()
                    page.locator("#inbox-next").click()
                    expect(page.locator("#inbox-status")).to_contain_text("inga nya aviseringar")
                    page.locator("#inbox-next").click()
                    expect(page.locator("#inbox-status")).to_contain_text("Partiell")
                    page.locator("#inbox-next").click()
                    expect(page.locator("#inbox-list li")).to_have_count(5)
                    page.locator("[data-inbox-read]").first.click()
                    expect(page.locator("#inbox-status")).to_contain_text("4 olästa")
                    page.locator("[data-inbox-open]").first.click()
                    expect(page.locator("#detail")).to_be_visible()
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                    assert not blocked and not errors
                    results.append({"width":width,"status":"pass"})
                finally:
                    context.close()
        finally:
            browser.close()
    print(json.dumps({"status":"pass","results":results}))

if __name__ == "__main__":
    if sys.flags.optimize:
        raise SystemExit("Assertions required.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--boundary-only", action="store_true")
    parser.add_argument("--chromium-executable")
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if not args.boundary_only:
        if not args.chromium_executable:
            parser.error("Already reviewed chromium executable required")
        run_browser(args.chromium_executable)
