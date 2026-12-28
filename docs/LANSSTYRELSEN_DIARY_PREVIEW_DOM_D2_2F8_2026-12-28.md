# D2.2f.8 — isolated DOM acceptance candidate

Status: **fixture and local boundary/regression PASS; actual Chromium acceptance HOLD**.
#2623 verified merged at be8518828b0de581ce83d21d014bc04824f4d4d0.
GitHub Actions for its PR head 008fdd5e609d04590f1ff45f89f4ff3b1d252c06:
Skogskoll source probe and customer UI tests completed successfully.
Three central main docs read; refreshed at 9dead921c35c8e1f0e0d424e2fafa8078cceac17
after #2624 (independent infrastructure docs and additive handover only).

## Fixture scope

- Self-contained test HTML/CSS/module under skogskoll/tests/browser. No live
  map, source geometry, tile, CDN, production dependency, private input,
  credentials, actual diary text, case identifiers or customer release.
- Reuse F6 host and F4 lifecycle unchanged, with fixed independently chosen
  synthetic canonical context. Browser fixture points/circle use screen
  positions, not CRS84, geocoder, Leaflet or an actual map projection. F7
  byte gate remains a Node fixture; this browser candidate does not bind or
  transfer the F7 payload or establish actual quality/rights.
- Default off; detached DocumentFragment stage, hidden commit, reveal on
  valid generation/ready acknowledgment only. Popup and tooltip are
  descendants of the dedicated pane. Focus restoration before suppression,
  hidden + inert + aria-hidden; status outside pane uses fixed F6 text.
  Clear failure can leave nodes attached; suppression and record of HOLD
  remain independent. Combined inner hide/clear failures use separate outer
  section quarantine, no automatic unquarantine; F6 still reports UNKNOWN
  and requests isolation, not a successful ordinary hide.
- Planned Chromium acceptance at 375/1024 px checks initial off, keyboard
  traversal, fixed marker hit testing, tooltip/popup, focus switching, no
  resurrection, retained-but-hidden nodes on clear fault, role/accessibility
  snapshot and hit-test rejection, stale pending generation, failure and
  explicit new generation, enclosing quarantine and authority false.
  Role/ARIA snapshot is not external screen-reader certification.

## Isolation and verification

Runner: skogskoll/tests/browser/diary_preview_dom.py. Five exact in-memory
GET route assets and MIME types, deny all other requests, offline context,
CSP default none (same origin fixture script/CSS and inert data favicon),
service workers/downloads blocked, WebSocket denial, no server or forwarding.
Reuse exact existing offline_browser.py sandbox-required launcher; explicit
reviewed executable, resolver denial and no weaker retry. No browser
installation or network namespace changes. This is page/context isolation
design, not proof of OS-wide network containment or binary provenance.

Local disposable checkout: 11 inherited Git blobs matched (F4/F5/F6/F7
modules/tests, adapter, frozen vector, existing browser launcher).
Python 3.12: 4 new static boundary checks PASS.
Node 24.24.0: 66/66 inherited targeted tests PASS, JS syntax check PASS.
Python syntax parsed. No browser execution: installed Playwright 1.62.0
and /usr/bin/chromium wrapper present but actual /usr/lib/chromium/chromium
and default Playwright browser binary absent; wrapper version invocation
failed. Network namespace probe rejected (operation not permitted); no
sandbox downgrade, package download, external browser or remote page used.
Actual DOM, ARIA, hit-testing, quarantine and two viewport scenarios not
verified until real opt-in run. Existing tests do not prove this UI works.

Reproduction on separately reviewed isolated runner (do not download a browser):
```sh
python -B skogskoll/tests/browser/diary_preview_dom.py --boundary-only
python -B skogskoll/tests/browser/diary_preview_dom.py --chromium-executable /absolute/reviewed/chromium
```
For actual run require fresh reviewed exact executable/provenance, sandbox
and network/config boundary, bounded test run, record two viewport results
and route/error accounting. No actual source/tile calls. Stop on failure,
do not automatically retry with no-sandbox or alternative browser.

No workflow edits/dispatch, no runtime source requests. Compare to D2.2e.4
census base: 79 changed files before #2624, no workflow changes; #2624 adds
only docs. Ten selected workflow paths re-read; diary live trigger filters
do not select these candidates, customer UI/source-probe PR/main push
offline routes. Static review, not proof scheduled jobs are paused.
Existing CI does not automatically execute this opt-in runner; its PASS
must never be inferred from unrelated hosted checks.

## Next steps

1. D2.2f.8b: actual isolated Chromium acceptance, separately preflight
   existing reviewed runner and its sandbox. No production host change.
2. D2.2f.9: only after acceptance, evidence-bound actual renderer adapter
   design; no real source calls or live map edits before distinct source,
   method/rights, privacy, CI isolation and operational approval. Need
   authentic real observation rights/quality and F7-to-renderer binding,
   actual Leaflet and accessibility behavior and separate coverage statuses.
3. D2.2e.5c A/B still unselected. No email. P0.2c/P0.3 shared follow-up;
   D2.2e.5 pause activation and actual source collection, P1c/D2.5b1,
   G3/G4, private AIV/custody and Life2Taiga HOLD. Source status unchanged.

## Exact candidate SHA-256 pins

```text
9218e8d47f40fa3832ba2b84e6c7bdb60eb7c10481279d78bfba273f47d5916d  skogskoll/tests/browser/diary-preview-dom-fixture.html
b72739c045a2b01013738e4882602530d9754dd4ae0e2710fe7371f73ab79037  skogskoll/tests/browser/diary-preview-dom-fixture.css
6cdbc2d321772ce0d6797d93092b7804b5a11a053940d23ce7529e532782a417  skogskoll/tests/browser/diary-preview-dom-fixture.mjs
2e9d087ae88b93ea13dcbe475229cbf72fdbfc3ff059739738ea295a3b298e90  skogskoll/tests/browser/diary_preview_dom.py
```
