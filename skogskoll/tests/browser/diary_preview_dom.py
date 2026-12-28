"""Opt-in D2.2f.8 actual DOM acceptance. No download, server or source access.
Use the existing explicit reviewed-executable, sandbox-required launcher.
Boundary-only executes without a browser. Real acceptance is separate.
"""
import argparse
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock
from offline_browser import launch_browser

ROOT = Path(__file__).resolve().parents[3]
ORIGIN = "https://diary-preview-fixture.invalid"
PAGE = "skogskoll/tests/browser/diary-preview-dom-fixture.html"
FILES = {
    PAGE: "text/html",
    "skogskoll/tests/browser/diary-preview-dom-fixture.css": "text/css",
    "skogskoll/tests/browser/diary-preview-dom-fixture.mjs": "text/javascript",
    "skogskoll/src/synthetic-preview-host-rehearsal.mjs": "text/javascript",
    "skogskoll/src/synthetic-consumer-lifecycle.mjs": "text/javascript",
}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def response_for(url, method):
    if method == "GET":
        for path, mime in FILES.items():
            if url == f"{ORIGIN}/{path}":
                return mime, (ROOT / path).read_bytes()
    return None


class BoundaryTests(unittest.TestCase):
    def test_exact_five_assets(self):
        for path, mime in FILES.items():
            self.assertEqual(response_for(f"{ORIGIN}/{path}", "GET"), (mime, (ROOT / path).read_bytes()))
        self.assertEqual(len(FILES), 5)

    def test_every_unexpected_route_denied(self):
        for url in (f"{ORIGIN}/{PAGE}?x=1", f"{ORIGIN}/{PAGE}/", f"{ORIGIN}/data/lansstyrelsen-geocoding.json",
                    f"{ORIGIN}/skogskoll/index.html", f"{ORIGIN}/skogskoll/src/synthetic-preview-payload-rehearsal.mjs",
                    "https://a.tile.openstreetmap.org/1/1/1.png", "https://unpkg.com/leaflet.js",
                    "http://127.0.0.1:8000", "file:///etc/passwd"):
            self.assertIsNone(response_for(url, "GET"))
        self.assertIsNone(response_for(f"{ORIGIN}/{PAGE}", "POST"))

    def test_no_connection_or_embedded_remote_asset(self):
        self.assertIn("default-src 'none'", CSP)
        self.assertNotIn("connect-src", CSP)
        html = (ROOT / PAGE).read_text()
        self.assertNotIn("https:", html)
        self.assertNotIn("http:", html)
        self.assertIn('id="pane" hidden inert aria-hidden="true"', html)
        self.assertIn('role="status" aria-live="polite" aria-atomic="true"', html)
        js = (ROOT / list(FILES)[2]).read_text()
        for forbidden in ("fetch(", "WebSocket(", "XMLHttpRequest(", "innerHTML", "localStorage"):
            self.assertNotIn(forbidden, js)

    def test_launcher_requires_sandbox_no_weaker_retry(self):
        chromium = Mock()
        with self.assertRaises(ValueError):
            launch_browser(chromium, None)
        chromium.launch.assert_not_called()
        chromium.launch.side_effect = RuntimeError("sandbox unavailable")
        with self.assertRaises(RuntimeError):
            launch_browser(chromium, "/reviewed/chromium")
        chromium.launch.assert_called_once_with(executable_path="/reviewed/chromium",
            headless=True, chromium_sandbox=True, args=["--disable-background-networking",
            "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND"])


def exercise(page, expect):
    pane, shell = page.locator("#pane"), page.locator("#shell")
    status = page.get_by_role("status")
    marker = page.get_by_role("button", name="Syntetisk referenspunkt")
    close = page.get_by_role("button", name="Stäng referens")
    tooltip = page.get_by_role("tooltip")
    toggle = page.get_by_role("button", name="Förhandsvisning")
    after = page.get_by_role("button", name="Efter kartytan")
    page.wait_for_function("window.fixture !== undefined")
    expect(pane).to_be_hidden()
    expect(toggle).to_have_attribute("aria-pressed", "false")
    expect(status).to_contain_text("avstängd")
    expect(marker).to_have_count(0)
    # No keyboard/accessibility exposure at startup.
    page.locator("#focus-switch").focus()
    page.keyboard.press("Tab")
    expect(after).to_be_focused()

    toggle.click()
    expect(marker).to_be_visible()
    expect(status).to_contain_text("Aktuell")
    expect(pane).not_to_have_attribute("aria-hidden", "true")
    point = marker.bounding_box()
    assert point is not None
    hit = {"x": point["x"] + point["width"]/2, "y": point["y"] + point["height"]/2}
    assert page.evaluate("p=>document.elementFromPoint(p.x,p.y)?.id", hit) == "reference"
    marker.focus()
    expect(tooltip).to_be_visible()
    page.keyboard.press("Enter")
    expect(close).to_be_focused()
    expect(marker).to_have_attribute("aria-expanded", "true")
    page.evaluate("fixture.focus(false)")
    expect(toggle).to_be_focused()
    expect(marker).to_have_count(0)
    expect(close).to_have_count(0)
    expect(tooltip).to_have_count(0)
    expect(pane).to_be_hidden()
    assert page.evaluate("p=>document.elementFromPoint(p.x,p.y)?.id", hit) != "reference"
    page.evaluate("fixture.focus(true)")
    expect(pane).to_be_hidden()  # no resurrection
    assert page.evaluate("fixture.load()") is True
    expect(marker).to_be_visible()

    # With clear failure raw fixture DOM may remain; outer pane must still
    # suppress descendants, focus and hit testing, and report conservative HOLD.
    marker.click()
    expect(close).to_be_focused()
    page.evaluate("fixture.fault('clear')")
    page.evaluate("fixture.enable(false)")
    expect(toggle).to_be_focused()
    expect(pane).to_be_hidden()
    expect(pane).to_have_attribute("inert", "")
    expect(pane).to_have_attribute("aria-hidden", "true")
    expect(page.locator("#reference")).to_have_count(1)
    expect(marker).to_have_count(0)
    expect(close).to_have_count(0)
    expect(tooltip).to_have_count(0)
    assert "Syntetisk referenspunkt" not in page.locator("main").aria_snapshot()
    assert "Stäng referens" not in page.locator("main").aria_snapshot()
    expect(status).to_contain_text("Ingen godkänd visning")
    assert page.evaluate("p=>document.elementFromPoint(p.x,p.y)?.id", hit) != "reference"
    page.locator("#focus-switch").focus()
    page.keyboard.press("Tab")
    expect(after).to_be_focused()
    assert page.evaluate("fixture.snapshot().clearFailed") is True
    page.evaluate("fixture.fault(null);fixture.enable(true)")
    assert page.evaluate("fixture.load()") is True
    expect(marker).to_be_visible()

    # Detached preparation, then a different current context. Late completion
    # cannot commit/reveal. Return to recent also requires new generation.
    page.evaluate("fixture.startPending()")
    page.wait_for_function("fixture.hasPending()")
    expect(pane).to_be_hidden()
    expect(page.locator("#reference")).to_have_count(0)
    page.evaluate("fixture.stale()")
    assert page.evaluate("fixture.finishPending()") is False
    expect(marker).to_have_count(0)
    assert page.evaluate("fixture.load()") is False
    page.evaluate("fixture.recent()")
    expect(pane).to_be_hidden()
    assert page.evaluate("fixture.fail()") is False
    expect(pane).to_be_hidden()
    assert page.evaluate("fixture.load()") is True

    # Both component operations fail. Enclosing section quarantines all
    # descendants independently; host still reports suppression UNKNOWN.
    marker.click()
    page.evaluate("fixture.fault('both');fixture.enable(false)")
    expect(shell).to_be_hidden()
    expect(shell).to_have_attribute("inert", "")
    expect(page.locator("#reference")).to_have_count(1)
    expect(marker).to_have_count(0)
    expect(close).to_have_count(0)
    expect(tooltip).to_have_count(0)
    assert "Syntetisk referenspunkt" not in page.locator("main").aria_snapshot()
    expect(toggle).to_be_focused()
    expect(status).to_contain_text("kunde inte döljas")
    assert page.evaluate("fixture.snapshot().suppression") == "UNKNOWN"
    assert page.evaluate("Object.values(fixture.snapshot().authority).every(x=>x===false)")
    page.evaluate("fixture.fault(null);fixture.enable(true)")
    assert page.evaluate("fixture.load()") is False
    expect(shell).to_be_hidden()
    expect(marker).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")


def run_browser(executable):
    from playwright.sync_api import sync_playwright, expect
    if not Path(executable).is_file() or not Path(executable).is_absolute():
        raise ValueError("An existing absolute reviewed executable is required.")
    results = []
    with sync_playwright() as pw:
        browser = launch_browser(pw.chromium, executable)
        try:
            for width in (375, 1024):
                context = browser.new_context(viewport={"width":width,"height":700},
                    offline=True, service_workers="block", accept_downloads=False)
                unexpected, observed, errors = [], set(), []
                def route_request(route):
                    reply = response_for(route.request.url, route.request.method)
                    if reply is None:
                        unexpected.append("denied-route")
                        route.abort()
                        return
                    observed.add(route.request.url)
                    mime, data = reply
                    route.fulfill(status=200, content_type=mime, body=data,
                        headers={"Content-Security-Policy":CSP,"Cache-Control":"no-store"})
                context.route("**/*",route_request)
                context.route_web_socket("**/*", lambda ws:(unexpected.append("denied-websocket"),ws.close()))
                page = context.new_page()
                page.set_default_timeout(5000)
                page.on("pageerror",lambda error:errors.append(type(error).__name__))
                try:
                    page.goto(f"{ORIGIN}/{PAGE}",wait_until="load")
                    exercise(page,expect)
                    assert observed == {f"{ORIGIN}/{p}" for p in FILES}, "asset parity"
                    assert not unexpected, "unexpected requests denied"
                    assert not errors, "page error"
                    results.append({"width":width,"status":"pass"})
                finally:
                    context.close()
        finally:
            browser.close()
    print(json.dumps({"status":"pass","results":results}))


if __name__ == "__main__":
    if sys.flags.optimize:
        raise SystemExit("Assertions required; no optimized mode.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--boundary-only",action="store_true")
    parser.add_argument("--chromium-executable")
    args = parser.parse_args()
    if not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests)).wasSuccessful():
        raise SystemExit(1)
    if not args.boundary_only:
        if not args.chromium_executable:
            parser.error("--chromium-executable is required for actual acceptance")
        run_browser(args.chromium_executable)
