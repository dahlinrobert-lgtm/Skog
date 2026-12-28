# D2.2f.3 — diary integration readiness, existing map and coverage consumers

2026-12-28. **Read-only code review and offline behavioral observations PASS; current implementation is NOT qualified for new customer release.** [#2602](https://github.com/dahlinrobert-lgtm/Skog/pull/2602) verified merged at `8aa0bde84642e88d15067b46d37d4238f3423248`. [D2.2f.2](LANSSTYRELSEN_DIARY_CONSUMER_FRESHNESS_D2_2F2_2026-12-28.md) remains synthetic. No actual historical/source payload, live page, browser, provider, credentials, private storage or hosted run inspected. No existing runtime paths changed.

## Verified paths and boundaries

| Existing code (line ranges at reviewed main) | Actual behavior and gap |
| --- | --- |
| [Extractor](../scripts/lansstyrelsen_diary_geocoding.py) 119–142 | Reads consolidated diary state, maps records to geographic clues. Not a current independently pinned roster/coverage observation. |
| [Matcher](../scripts/lansstyrelsen_diary_protected_area_match.py) 250–367 | Produces matches/references and counts from candidates and official polygons; partial/type ambiguity remains as documented in G0. No D2.2f.1 scope/map lineage in output. |
| [Exporter](../scripts/lansstyrelsen_diary_web_export.py) 11–104 | Schema v1 FeatureCollection, output wall-clock generated_at, counts of records/locations, point+radius and raw title/diary number/clues/source link. Accepts type mismatch as low confidence, legacy single location, empty report as zero locations. No source receipt/time, expected scope coverage, map payload/hash or release gate. Temp replacement is one file only, not a joined source/map transaction. |
| [Map](karta.html) 49, 63, 228–278, 1304–1328 | Fetches static ./data/lansstyrelsen-geocoding.json with no-store at startup; response OK + features array and numeric coordinate/radius checks, not strict schema or receipts. Circle reference extent not burn footprint, popup shows raw title/diary number/clues. Status element initially display:none and loader sets text only. Default checkbox checked; applyVisibility does not explicitly manage diary in ordinary view. No request generation fencing or clear-on-error. Separate focused mode removes other layers. Main map search-radius changes do not scope the diary loader. |
| [Case handling coverage producer](../scripts/collect_lansstyrelsen_case_handlings.py) 112–144, 352–377 | Coverage is an intersection of eligible discovered identities with case-store membership, not freshness or independently proven national completeness; empty denominator yields 0. Case store membership can be old. |
| [Coverage page](lansstyrelsen-tackning.html) 75–115 | Separate relative ../data/lansstyrelsen-diary/analysis/coverage-report.json read, report generated_at shown as updated, null/missing counts formatted as zero, national/county aggregate display. Catch updates status/table, not all numeric fields. This is not a D2.2f.1 roster or geographic match rate. Hosting/resolution and actual current values not tested. |
| [Geocoding workflow](../.github/workflows/lansstyrelsen-diary-geocoding-integration.yml) | Same PR/push path triggers include map, collector/extractor, matcher/export and workflow itself; 06:45 UTC schedule and dispatch. Installs spatial dependencies and downloads official polygons even on matching PRs; exports and on successful non-PR main creates data PR; uploads review artifacts. Neither modification nor execution authorized. D2.2e.5 remains HOLD; separate review of derived geocoding route is required, not just diary acquisition paths. |

Default-branch code search for exact geocoding filename returned exporter/map/workflow, then read all three at pinned commit. Exact coverage filename returned coverage page/collector, then read at pinned commit. Search index returned earlier commit `1bde5142d90e9191ba59a970d244bd6f2e176a14`; do not infer exhaustive absence of other readers. Additional pinned eight HTML entrypoints checked for literal diary route references (coverage page plus docs/bevakning, bevakning-test, index, händelsekedjor, utforda, historik and skogskoll/index); no matching diary route in other seven. No actual data JSON read.

## Offline evidence: reproduce current behavior, not desired correctness

11 source/workflow Git blob identities verified by SHA-1 over exact UTF-8 bytes, including no trailing newline in the two HTMLs. Python 3.12.16; Node 24.24.0. Disposable scratch only. Existing exporter unittest 3/3 PASS. Nine observation groups reproduced:

| ID | Input / observation |
| --- | --- |
| O1 | Legacy fixture with features only -> two drawing objects (circle + marker) for one location; no receipt required. |
| O2 | After O1, HTTP 404 -> error message but previous two objects remain. |
| O3 | After O1, missing features array -> previous objects remain. |
| O4 | After O1, unchecked diary checkbox + applyVisibility in ordinary view -> diary layer still attached. |
| O5 | Two deliberately overlapping calls to existing loader; newer response completes first, older later -> older points replace newer points. Startup currently calls loader once; this is a concurrency hazard for future reload, not evidence of live concurrent calls. |
| O6 | Empty unreceipted features array -> cleared layer and text '0 platser', no distinction unknown vs verified zero. |
| O7 | Coverage formatter with undefined -> '0' and '0,0 %'. |
| O8 | Exporter invented mismatch -> low-confidence location emitted; generated_at set, no observation receipt, empty report -> zero locations. |
| O9 | Exact coverage helper with one eligible identity and old membership -> 100%; empty eligible input -> 0%. |

Method: extracted exact function text of loadDiaryGeocoding (up to lifeTaigaLayer) and applyVisibility (up to radiusSelect listener) from pinned map HTML in Node VM, supplied fake fetch/Leaflet/map/DOM with in-memory layer tracking and fake responses, no I/O beyond local source text. For O7 ran exact fmt/pct declarations from coverage page; for O9 compiled only build_coverage_summary via Python AST, no collector import/execution. O8 imported pure exporter build_map_data, no file generation. Test assertions initially expected two fractional zeros instead of locale's one zero in O7; corrected expected locale output and reran all seven JS observations successfully. Python O8–O9 passed. This is not a browser or integration run, nor measured actual data quality; no geometry validation, source access, production exposure or current status claimed.

Pinned review blobs (path -> Git blob SHA):
- `scripts/lansstyrelsen_diary_web_export.py`: `10cfcd44bdde0c3ccf72370e5d105ea4e90fc5c9`
- `scripts/test_lansstyrelsen_diary_web_export.py`: `ff5177dfbaea8e2fe090d166f6024397d5fbb11f`
- `docs/karta.html`: `231fd7ef938072650309fb336326d4ebdcd6e946`
- `docs/lansstyrelsen-tackning.html`: `9350ed0b6bde6043acebb99adbf0249355030142`
- `scripts/collect_lansstyrelsen_case_handlings.py`: `63aeeee2c12f77efc1dfe712a311b6ea4d219d7f`
- `scripts/lansstyrelsen_diary_geocoding.py`: `4e626fdd47d8d4016b4e52ddf2daaf0ae25dd8c1`
- `scripts/lansstyrelsen_diary_protected_area_match.py`: `4c54104fb277e399b9f224c91aa3f0c0d7ad4a96`
- `.github/workflows/lansstyrelsen-diary-geocoding-integration.yml`: `2fd67694b4cdcd4a23f762a41b71a7fde3767264`
- `skogskoll/src/observation-core.mjs`: `c9f3d50e767813b30ccc0d22f1399365fdc32cd6`
- `skogskoll/src/snapshot-envelope-adapter.mjs`: `9a3dee2253efc3e5b273f77ece68b72d3ff971b2`
- `skogskoll/src/change-feed-contract.mjs`: `14e0184f451e9a2638eb874e1b5115974d047ab4`

## Minimal shared integration seam (proposed, not implemented)

Reuse the existing neutral snapshot envelope, comparability and change-feed gates: [snapshot-envelope-adapter](../skogskoll/src/snapshot-envelope-adapter.mjs) binds product/endpoint/layer/query/coverage/schema/identity and worker completeness, its key is descriptive not a digest; [observation-core](../skogskoll/src/observation-core.mjs) separates received date and observation time; [change-feed-contract](../skogskoll/src/change-feed-contract.mjs) requires comparable completed snapshots and customer-rights evidence, silent baseline/no disappearance events. These do not independently establish diary receipts, immutable bytes or current display authority. Do not invent a successful worker scan for legacy diary JSON. Newly merged [shared acquisition policy](SKOGSSIKT_GD9_6E6F2B1_SHARED_ACQUISITION_POLICY_20261228.md) supplies a candidate upstream identity/bytes-policy seam, not a production authority or coverage proof. Keep provider-specific source names, scope, limits/rights separate; use shared presentation lifecycle instead of a diary-specific UI framework.

1. Existing collection/custody and source-specific verified receipt -> existing snapshot envelope adapter (real diary mapping still unqualified) -> independently pinned expected roster/current evidence. Never convert generated_at to actual source observation time. Legacy schema v1 and coverage-report are history-only/unqualified, even when recent build time or zero features; do not delete, overwrite or silently upgrade them.
2. D2.2f.1/f.2 semantics -> source status and derived receipt (independent geography, exact per-scope lineage, quality, purpose/rights and source-current context). For future delivery bind map payload bytes/hash, version and view receipt to same generation; no join of separate unversioned files. No customer fields or geometry until G3/G4 and source rights. No map render for current synthetic outputs.
3. Shared isolated consumer lifecycle seam beside existing JS contracts: generation/request identity and current trusted context supplied explicitly; start clears/suppresses previous unqualified layer, cancels/supersedes old requests, stages accepted view off-map, validates entire projection before commit, checks still-current token and visibility, atomically replaces display or clears on failure/HOLD (not source deletion). Late success/failure ignored; no hidden old layer resurrected by toggle/retry, no fallback on missing/inconsistent receipt, accessible visible unknown/gap status independent of map. Do not equate AbortController with current generation validation.
4. Only after isolated tests, owner-approved trigger isolation and fresh preflight, adapt existing map loader/coverage page to internal preview, without changing unrelated layers. Coverage denominator must be labelled declared scope vs historical eligible case membership (separate metrics); missing stays unknown; never infer site action geometry, national coverage, absence or notification. Customer release remains separate decision.

### Preregistered next acceptance matrix (D2.2f.4)
- Pure shared JS lifecycle candidate plus injected map/renderer fixture in a new non-production path: current accepted diagnostic vs stale/rehashed/wrong generation/current context, complete zero vs legacy/missing, clear on HTTP/schema/HOLD/render errors, old success/failure after new start/finish, focus/toggle/off after start and no stale reattach, unrelated layers untouched, explicit unknown status plus no rendering/authority in synthetic mode.
- Require distinct real source observation, attempts and map build timestamps; fake clock and independently supplied generation, no browser/authority calls; test at least two synthetic source identities for shared lifecycle isolation. Cross-language byte/schema parity and actual payload validation separate before runtime wiring. No changes to listed PR/push trigger paths in this step.
- D2.2e.5 activation and actual source method, AIV private route/custody, D2.5b1/P1c and G3/G4 remain separately gated. Life2Taiga stays paused.

Main refreshed to `7adfd756935d822a96d5ce44e8f0d6c40115bb63`, only independent #2603 shared policy files added since reviewed main, three authoritative docs reread (unchanged); 23 older open PRs remain outside scope. Only this review and additive handover changed; source registry/data overview unchanged, no workflow/data changes or auto-merge.
