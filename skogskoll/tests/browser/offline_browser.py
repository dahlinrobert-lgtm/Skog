"""Opt-in Chromium interaction fixture; all requests fulfilled in memory or denied.
No external service, local web server, credential, or downloaded browser required
by this script. An already reviewed Playwright/Chromium installation is required.
"""
from pathlib import Path
import argparse
import json
import sys
import unittest
from urllib.parse import urlsplit
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = Path(__file__).resolve().parent
ORIGIN = 'https://skogssikt-fixture.invalid'
CLIENT = 'https://esm.sh/@supabase/supabase-js@2.86.0'
LEAFLET = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'
LEAFLET_CSS = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'
WIDTHS = (320, 375, 768, 1440)
COPIES = ('skogskoll', 'docs/skogskoll')
ASSETS = {'index.html':'text/html', 'assets/css/tokens.css':'text/css',
          'assets/css/app-shell.css':'text/css', 'src/watch-area-preview.mjs':'text/javascript',
          'src/geometry-match.mjs':'text/javascript', 'src/watch-area-repository.mjs':'text/javascript'}


def response_for(url, method, copy):
    """Exact allowlist; never forward requests and never resolve user-provided paths."""
    if method != 'GET' or copy not in COPIES:
        return None
    if url == CLIENT:
        return 'text/javascript', (FIXTURE / 'supabase-fixture.mjs').read_bytes()
    if url == LEAFLET:
        return 'text/javascript', (FIXTURE / 'leaflet-fixture.js').read_bytes()
    if url == LEAFLET_CSS:
        return 'text/css', b'/* Local map stub has no external styles. */'
    for name, mime in ASSETS.items():
        if url == f'{ORIGIN}/{copy}/{name}':
            return mime, (ROOT / copy / name).read_bytes()
    return None


def launch_browser(chromium, executable):
    """Require the reviewed executable and Chromium sandbox; never retry weakened."""
    if not executable:
        raise ValueError('An explicitly reviewed Chromium executable is required.')
    return chromium.launch(executable_path=executable, headless=True,
        chromium_sandbox=True,
        args=['--disable-background-networking','--no-proxy-server',
              '--host-resolver-rules=MAP * ~NOTFOUND'])


class BoundaryTests(unittest.TestCase):
    def test_exact_allowlist(self):
        for copy in COPIES:
            for name in ASSETS:
                self.assertIsNotNone(response_for(f'{ORIGIN}/{copy}/{name}', 'GET', copy))
            for url in (CLIENT, LEAFLET, LEAFLET_CSS):
                self.assertIsNotNone(response_for(url, 'GET', copy))
    def test_denies_unexpected_requests(self):
        for url in (CLIENT+'?x=1', CLIENT+'/', LEAFLET.replace('1.9.4','1.9.5'),
                    ORIGIN+'/skogskoll/../docs/index.html', ORIGIN+'/skogskoll/index.html?x=1',
                    ORIGIN+'/docs/skogskoll/index.html', 'https://example.invalid/',
                    'https://a.tile.openstreetmap.org/1/1/1.png', 'https://example.supabase.co/rest/v1/watch_areas'):
            self.assertIsNone(response_for(url, 'GET', 'skogskoll'))
        self.assertIsNone(response_for(CLIENT, 'POST', 'skogskoll'))
        self.assertIsNone(response_for(CLIENT, 'GET', '../'))

    def test_launch_contract(self):
        chromium = Mock()
        self.assertIs(launch_browser(chromium, '/reviewed/chromium'), chromium.launch.return_value)
        chromium.launch.assert_called_once_with(
            executable_path='/reviewed/chromium', headless=True, chromium_sandbox=True,
            args=['--disable-background-networking','--no-proxy-server',
                  '--host-resolver-rules=MAP * ~NOTFOUND'])
        chromium.reset_mock()
        with self.assertRaises(ValueError):
            launch_browser(chromium, None)
        chromium.launch.assert_not_called()
        chromium.launch.side_effect = RuntimeError('sandbox unavailable')
        with self.assertRaises(RuntimeError):
            launch_browser(chromium, '/reviewed/chromium')
        chromium.launch.assert_called_once()


def run_browser(executable):
    from playwright.sync_api import sync_playwright, expect
    results = []
    with sync_playwright() as pw:
        browser = launch_browser(pw.chromium, executable)
        try:
            for copy in COPIES:
                for width in WIDTHS:
                    context = browser.new_context(viewport={'width':width,'height':900},
                        service_workers='block', offline=True, accept_downloads=False, has_touch=width <= 375)
                    unexpected, errors = [], []
                    def route_request(route):
                        url = route.request.url
                        reply = response_for(url, route.request.method, copy)
                        if reply is None:
                            unexpected.append(urlsplit(url).hostname or 'unknown')
                            route.abort(); return
                        mime, body = reply
                        route.fulfill(status=200, content_type=mime, body=body,
                            headers={'Access-Control-Allow-Origin':ORIGIN, 'Cache-Control':'no-store'})
                    context.route('**/*', route_request)
                    # No WebSocket may bypass request routing; require the supported API.
                    context.route_web_socket('**/*', lambda ws: (unexpected.append('websocket'), ws.close()))
                    page=context.new_page()
                    page.set_default_timeout(5000)
                    page.on('pageerror', lambda error: errors.append(type(error).__name__))
                    page.on('dialog', lambda dialog: dialog.accept())
                    try:
                        page.goto(f'{ORIGIN}/{copy}/index.html', wait_until='load')
                        expect(page.locator('#authStatus')).to_contain_text('Inte inloggad')
                        expect(page.locator('#saveArea')).to_be_disabled()
                        nav=page.locator('.skog-nav-links a')
                        assert nav.count()==5, 'navigation count'
                        for i, href in enumerate(('#flow','#map-preview','#watch-areas','#history','#account')):
                            assert nav.nth(i).get_attribute('href')==href, 'navigation destination'
                            if width <= 375:
                                nav.nth(i).tap()
                            else:
                                nav.nth(i).click()
                            assert page.url.endswith(href), 'navigation anchor'
                        expect(page.locator('#feedDayState')).to_contain_text('Inga verifierade snapshots')
                        page.locator('#flowDate').fill('2026-01-15')
                        page.locator('#nextFeedDay').focus()
                        page.locator('#nextFeedDay').press('Enter')
                        expect(page.locator('#flowDate')).to_have_value('2026-01-16')
                        page.locator('#previousFeedDay').click()
                        expect(page.locator('#flowDate')).to_have_value('2026-01-15')
                        # Synthetic credentials are checked only inside the in-memory stub.
                        page.locator('#authEmail').fill('fixture@example.invalid')
                        page.locator('#authPassword').fill('fixture-only-not-a-password')
                        page.locator('#signIn').click()
                        expect(page.locator('#authStatus')).to_contain_text('testmiljö')
                        page.locator('#areaName').fill('Syntetisk bevakning')
                        page.locator('#saveArea').click()
                        expect(page.locator('#savedAreas')).to_contain_text('Syntetisk bevakning')
                        page.locator('[data-map]').click()
                        expect(page.locator('[data-fixture-layer="circle"]')).to_have_count(1)
                        expect(page.locator('#mapStatus')).to_contain_text('Syntetisk bevakning')
                        page.locator('[data-load]').click()
                        page.locator('#areaName').fill('Syntetiskt ändrat område')
                        page.locator('#saveArea').click()
                        expect(page.locator('#savedAreas')).to_contain_text('Syntetiskt ändrat område')
                        page.locator('#seedMatchDemo').click()
                        expect(page.locator('#matchPreviewStatus')).to_contain_text('inte verkliga')
                        page.locator('#runMatchPreview').click()
                        expect(page.locator('#matchPreviewResults')).to_contain_text('syntetisk testdata')
                        page.locator('[data-delete]').click()
                        expect(page.locator('#savedAreas')).to_contain_text('Inga sparade')
                        expect(page.locator('[data-fixture-layer]')).to_have_count(0)
                        page.locator('#areaName').fill('Syntetisk polygon')
                        page.locator('#watch-areas details summary').click()
                        page.locator('#areaType').select_option('polygon')
                        page.locator('#polygonJson').fill(json.dumps({'type':'Polygon','coordinates':[[[19.6,63.7],[19.7,63.7],[19.7,63.8],[19.6,63.7]]]}))
                        page.locator('#preview').click()
                        expect(page.locator('[data-fixture-layer="polygon"]')).to_have_count(1)
                        page.locator('#signOut').click()
                        expect(page.locator('#saveArea')).to_be_disabled()
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'horizontal page overflow'
                        assert not unexpected, 'unexpected network route blocked'
                        assert not errors, 'page JavaScript error'
                        results.append({'copy':copy,'width':width,'status':'pass'})
                    finally:
                        context.close()
        finally:
            browser.close()
    print(json.dumps({'status':'pass','results':results,'count':len(results)}))


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run without Python optimization; assertions are required.')
    parser=argparse.ArgumentParser()
    parser.add_argument('--boundary-only',action='store_true')
    parser.add_argument('--chromium-executable', help='Already reviewed executable; no download performed')
    args=parser.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if not args.boundary_only:
        if not args.chromium_executable:
            parser.error('--chromium-executable is required for browser execution')
        run_browser(args.chromium_executable)
