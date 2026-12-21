# PR CI inventory — 2026-12-20

## Scope and method

GitHub Actions read-only census, event=pull_request, seven **complete UTC
calendar days 2026-12-13 through 2026-12-19**. Query each day separately,
page size 100, all pages (22 total); daily counts 169/209/203/158/221/303/407.
All 1670 unique run IDs matched returned totals. 695 distinct head SHAs,
61 distinct workflow paths observed; main 5a96dbc21a2d94b76cb110fdbbbd8ec4b2750e99
has 284 YAML workflow files (not all run on PR). This is a census of
run records, not unique PRs, jobs, attempts, or all scheduled flows.
Conclusions: 1582 success, 44 failure, 42 action_required, 2 cancelled.
A repeated attempt is one run record; earlier attempts are not included.
For successful/failed completed records, elapsed proxy = updated_at minus
run_started_at; median and nearest-rank p90 seconds; summed elapsed proxy
minutes across records, not actual runner/billed minutes or PR critical
path. Exclude action_required/cancelled from duration summaries. Workflow
versions and scope changed over the week; do not compare this historical
mix directly with the new permanent Snapshot latency. Date interval is UTC.
No CI config changes outside temporary Snapshot rehearsal in this PR.

## Prioritized opportunities

1. **Customer UI** (614 runs, 36.8% of records, median 46s, p90 63s).
   Current [main UI job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50626395846/job/156215182638)
   log span 45.694s; checkout command to next step 28.242s (~62%),
   national archive test step 11.510s (55 tests, 11.389s unittest).
   All Node tests 197 passes, Python 376 tests reported by commands.
   Current YAML uses full checkout with HTTP/1.1 fix, Node 22, many security
   and offline test commands. Both PR and push include docs/AI_HANDOVER.md
   and docs/PROJECT_BACKLOG.md among other paths. First candidate: read-only
   dependency census including dynamic fixtures, SQLite, archive tests,
   browser policies, repo-root accesses, git and symlinks. Then separate
   isolated full/sparse checkout comparison on identical merge revision,
   same commands and runtime, exact test identities/outcomes, missing-file
   negative controls. Preserve TLS/HTTP transport remedy, all tests and
   triggers until verified. Do not remove handover/backlog triggers on
   assumption; establish why they exist and whether necessary.
2. **Private property synthetic transport** (112, median 45s). Current
   broad scripts/private_property*.py and tests/test_private_property*.py
   path filters, two precise unittest commands; examine checkout and complete
   transitive dependencies before any trigger adjustment. Security boundary
   tests must remain.
3. **Sentinel reference** (72, median 51s) and **GeoPackage** (50, median
   72.5s, p90 107s). Inspect per-step runtime, full discovery and dependency
   requirements. GeoPackage may have a larger per-run latency opportunity.
4. **Authenticated pin** (49, median 64s) and **rewetting publication**
   (44, median 61.5s): signed/locked wheel and crash preflights, offline
   contracts; never loosen security/approval or pinned hash checks.
5. **Source probe** (47, median 47s): current YAML shares exact
   `node --test skogskoll/tests/*.test.mjs` command with UI but Node 20
   (UI Node 22), plus SQL/syntax/radius tests. Live network checks scheduled
   or manual only. All 47 source-probe head SHAs also had UI in this period;
   336 head SHAs had UI+Snapshot. Overlap is not proof of redundant coverage;
   no consolidation before runtime, PR trigger and production/schedule
   contracts independently verified.
6. **Project manager** (34, median 47s) and the remaining observed workflows:
   review after the higher-frequency/longer-duration candidates. Dedicated
   one-shot/manual/production jobs explicitly out of scope for PR speedups.

## Complete observed workflow ranking

Sort by run count, ties by retrieval order. Elapsed proxy columns are
seconds (median/p90) and summed minutes (not runner charges).
 
| Workflow file | Runs | Timed | Median s | P90 s | Sum min | Conclusions |
|---|---:|---:|---:|---:|---:|---|
| `skogskoll-customer-ui-tests.yml` | 614 | 614 | 46 | 63 | 509.4 | success:612, failure:2 |
| `snapshot-store-tests.yml` | 388 | 387 | 102 | 175 | 722.3 | success:372, failure:15, cancelled:1 |
| `private-property-synthetic-transport.yml` | 112 | 112 | 45 | 55 | 85.6 | success:112 |
| `sentinel-reference-eligibility.yml` | 72 | 72 | 51 | 76 | 61.8 | success:69, failure:3 |
| `lantmateriet-gpkg-tests.yml` | 50 | 50 | 72.5 | 107 | 63.0 | success:49, failure:1 |
| `private-property-authenticated-pin.yml` | 49 | 48 | 64 | 74 | 49.9 | success:44, failure:4, cancelled:1 |
| `skogskoll-source-probe.yml` | 47 | 47 | 47 | 61 | 38.9 | success:45, failure:2 |
| `rewetting-publication-contract.yml` | 44 | 44 | 61.5 | 82 | 47.0 | success:44 |
| `project-manager.yml` | 34 | 34 | 47 | 60 | 28.4 | success:34 |
| `lantmateriet-rike-offline-zip-qa.yml` | 19 | 19 | 44 | 53 | 14.1 | success:19 |
| `website-javascript-syntax.yml` | 19 | 19 | 40 | 57 | 13.7 | success:18, failure:1 |
| `topografi50-pilot-fixture-ci.yml` | 18 | 18 | 52.5 | 77 | 17.5 | success:16, failure:2 |
| `lantmateriet-rike-census-ci.yml` | 18 | 18 | 41 | 59 | 13.7 | success:16, failure:2 |
| `harvest-frozen-manifest-replay.yml` | 16 | 16 | 39 | 45 | 10.7 | success:16 |
| `lantmateriet-rike-topology-ci.yml` | 14 | 14 | 46.5 | 56 | 11.2 | success:11, failure:3 |
| `lansstyrelsen-burn-event-timeline.yml` | 13 | 0 | — | — | 0.0 | action_required:13 |
| `private-property-identity-contract.yml` | 13 | 13 | 38 | 42 | 8.3 | success:12, failure:1 |
| `diary-history-audit.yml` | 12 | 0 | — | — | 0.0 | action_required:12 |
| `lantmateriet-rike-coverage-ci.yml` | 11 | 11 | 50 | 58 | 9.0 | success:9, failure:2 |
| `private-property-isolated-generation-ci.yml` | 9 | 9 | 57 | 66 | 8.5 | success:6, failure:3 |
| `private-property-streaming-benchmark.yml` | 9 | 9 | 64 | 106 | 10.4 | success:9 |
| `private-property-serving-perf.yml` | 6 | 6 | 50 | 97 | 6.0 | success:6 |
| `lansstyrelsen-diary-geocoding-integration.yml` | 6 | 0 | — | — | 0.0 | action_required:6 |
| `lansstyrelsen-diary-geocoding-pilot.yml` | 6 | 0 | — | — | 0.0 | action_required:6 |
| `skogskoll-db-test.yml` | 6 | 6 | 68 | 73 | 6.4 | success:6 |
| `private-property-streaming.yml` | 6 | 6 | 42.5 | 84 | 4.8 | success:6 |
| `satmosaik-offline-qa.yml` | 5 | 5 | 44 | 51 | 3.8 | success:5 |
| `inventory-samrad-archives.yml` | 5 | 0 | — | — | 0.0 | action_required:5 |
| `private-property-perf-probe.yml` | 3 | 3 | 39 | 44 | 1.9 | success:3 |
| `orthophoto-stac-capability-fixture.yml` | 3 | 3 | 62 | 76 | 3.1 | success:3 |
| `harvest-derived-geometry-proof.yml` | 3 | 3 | 38 | 40 | 1.9 | success:3 |
| `private-property-reusable-snapshot.yml` | 3 | 3 | 51 | 55 | 2.4 | success:3 |
| `private-property-sqlite-selective.yml` | 3 | 3 | 42 | 43 | 2.0 | success:1, failure:2 |
| `private-property-pilot-windows-inventory-ci.yml` | 2 | 2 | 57 | 63 | 1.9 | success:2 |
| `private-property-versioned-index.yml` | 2 | 2 | 35.5 | 36 | 1.2 | success:1, failure:1 |
| `private-property-independent-load.yml` | 2 | 2 | 122.5 | 126 | 4.1 | success:2 |
| `topografi50-conda-candidate-review.yml` | 2 | 2 | 38.5 | 42 | 1.3 | success:2 |
| `topografi50-conda-metadata-plan.yml` | 2 | 2 | 45 | 50 | 1.5 | success:2 |
| `private-property-azure-inventory-ci.yml` | 2 | 2 | 42.5 | 43 | 1.4 | success:2 |
| `private-property-scaled-perf.yml` | 1 | 1 | 46 | 46 | 0.8 | success:1 |
| `private-property-crypto-wheel-inventory.yml` | 1 | 1 | 13 | 13 | 0.2 | success:1 |
| `private-property-offline-api.yml` | 1 | 1 | 36 | 36 | 0.6 | success:1 |
| `private-property-reference-catalog.yml` | 1 | 1 | 33 | 33 | 0.6 | success:1 |
| `private-property-release-scope.yml` | 1 | 1 | 35 | 35 | 0.6 | success:1 |
| `private-property-index-parity.yml` | 1 | 1 | 39 | 39 | 0.7 | success:1 |
| `private-property-search-index.yml` | 1 | 1 | 41 | 41 | 0.7 | success:1 |
| `harvest-crs-sqlite-rollback.yml` | 1 | 1 | 36 | 36 | 0.6 | success:1 |
| `harvest-crs-sqlite-replay.yml` | 1 | 1 | 36 | 36 | 0.6 | success:1 |
| `harvest-crs-offline-decision-ledger.yml` | 1 | 1 | 32 | 32 | 0.5 | success:1 |
| `harvest-crs-offline-budget.yml` | 1 | 1 | 35 | 35 | 0.6 | success:1 |
| `harvest-crs-paired-observation.yml` | 1 | 1 | 34 | 34 | 0.6 | success:1 |
| `harvest-crs-polygon-holes.yml` | 1 | 1 | 34 | 34 | 0.6 | success:1 |
| `harvest-crs-ring-equivalence.yml` | 1 | 1 | 34 | 34 | 0.6 | success:1 |
| `harvest-crs-paired-geometry.yml` | 1 | 1 | 33 | 33 | 0.6 | success:1 |
| `harvest-crs-response-evidence.yml` | 1 | 1 | 33 | 33 | 0.6 | success:1 |
| `harvest-baseline-schema.yml` | 1 | 1 | 38 | 38 | 0.6 | success:1 |
| `harvest-baseline-metadata.yml` | 1 | 1 | 34 | 34 | 0.6 | success:1 |
| `harvest-archive-origin.yml` | 1 | 1 | 32 | 32 | 0.5 | success:1 |
| `harvest-derived-test-envelope.yml` | 1 | 1 | 37 | 37 | 0.6 | success:1 |
| `private-property-reusable-load.yml` | 1 | 1 | 178 | 178 | 3.0 | success:1 |
| `private-property-reusable-benchmark.yml` | 1 | 1 | 114 | 114 | 1.9 | success:1 |

## Next gate

Scope one candidate at a time: UI dependency census and controlled
checkout experiment first. No skip/path-filter removal on speculation.
Preserve existing named status checks and branch rules; demonstrate
exact same test selection/identity/outcome, failure sensitivity,
fixture closure and measured latency before any permanent modification.
If branch protection is to be strengthened, separately design check
routing for path-filtered workflows and obtain owner approval. Do not
change settings as part of this inventory.

## Progress update after #1959 (2026-12-20)

Snapshot parallel gate and Customer UI sparse checkout now hosted verified
on main. UI five paired trials mean checkout 29.233 → 3.792s (-87.0%);
ordinary PR/main reported test identities and outcomes match benchmark
exactly (24 commands, 573 reported occurrences each). See
[Customer UI evidence](CUSTOMER_UI_CHECKOUT_BENCHMARK_20261220.md).
Temporary UI benchmark retirement candidate removes only its automatic PR
trigger; manual dispatch and all comparison jobs retained. Original seven-day
census above is historical, not recalculated.

Next priority remains Private property synthetic transport. Current
workflow full checkout, Python 3.12, same two explicit unittest discovery
patterns and original triggers. [Sample successful job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618970169/job/156192032867)
log span 29.446s, checkout-to-setup 27.303s (~92.7%), 18+35 reported
unittest passes (0.266s combined unittest elapsed). Initial direct test
and transitive import review started; complete dependency/fixture closure
and controlled same-revision full/sparse parity proof required first.
No property code, workflow or path trigger changed in UI retirement.

## CI-PROPERTY-001: qualification candidate after #1960

UI retirement PR and main ordinary UI success; no automatic experimental runs, manual dispatch retained. Private property synthetic transport dependency review and local 53 reported outcome parity complete; two full/sparse paired hosted trials staged separately, ordinary workflow unchanged. See [property checkout evidence](PRIVATE_PROPERTY_CHECKOUT_BENCHMARK_20261220.md). Await hosted parity and timing before permanent decision.

## CI-PROPERTY-001: hosted benchmark success after #1961

Two pairs with exact 53 reported pass identities and negative controls; 5 artifact ZIPs verified and summary replayed. Mean checkout 33.324→3.765s (-88.7%), mean job log span 38.164→9.242s (-75.8%, no queue). Stage separate permanent sparse candidate with explicit full rollback, unchanged original two test steps, check name, original paths/manual dispatch, guard dependencies only. Await hosted candidate verification; next ranked Sentinel reference and GeoPackage remain unchanged.

## CI-PROPERTY-001: permanent verification after #1962

Ordinary PR and owner-triggered main #120 green, exact 53 reported outcomes
match hosted qualification. Four paired checkout measurements across two
revisions: 30.076→3.711s mean (-87.7%); ordinary main run 20s overall,
6.170s log span. Retirement candidate removes only automatic experimental
PR trigger; manual benchmark and ordinary full rollback remain. See
[property evidence](PRIVATE_PROPERTY_CHECKOUT_BENCHMARK_20261220.md).

## Next candidate: Sentinel reference eligibility (read-only profiling)

Current main workflow already checks out scripts and tests sparsely on both
Ubuntu and Windows; do not broaden or reduce checkout without separate proof.
[Sample run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630098613)
Linux job 156226709095 log span 62.822s, 1013 tests in 58.704s; Windows job
156226709315 log span 161.021s, 36 separate Python -I -S -B discovery
commands, 667 reported tests, aggregate unittest elapsed 124.442s, checkout
8.638s. Largest supervised FTPS loopback command 59.059s, next composed
command 16.924s. A newer active-PR revision [run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486897)
Linux 1030 tests, log span 65.567s; Windows 37 commands/684 reported tests,
157.040s log span, supervised loopback 58.823s. Different scope/revision,
not a paired performance comparison. Concurrent satellite work changes this
suite; avoid touching ordinary workflow until coordinated and current
revision reread. Next qualify isolated Windows serial versus 2/4 balanced
whole-command shards at identical revision/runtime, each original command
retaining its own Python process and flags, exact discovered reported
identities/counts/outcomes and fail-closed completeness gate. Compare
critical path and summed runner elapsed separately; no test skipping,
process combining, timeout relaxation or quality change. Treat timing as
advisory; cross-command interaction and negative controls must be tested.
No Sentinel implementation or optimization claimed here.

## CI-SENTINEL-001: qualification candidate after #1965

Property retirement confirmed (PR/main UI success; no automatic property benchmark). Main advanced during Sentinel preparation; exact updated 37 Windows commands/684 reported results bound to current ordinary workflow. See [Sentinel Windows benchmark](SENTINEL_WINDOWS_CI_BENCHMARK_20261220.md). Separate serial/2/4 whole-command benchmark staged; ordinary workflow untouched. No hosted candidate performance yet. Next Sentinel hosted verification and possible guarded promotion, then GeoPackage CI. Owner explicitly added **PR merge conflict investigation immediately after GeoPackage**; establish evidence, incidence/limitations, root causes and prevention separately before moving on to other frequent workflows. Do not equate check failures with merge conflicts or weaken reviews/branch rules.

## CI-SENTINEL-001: #1968 qualified, two-shard exclusive route rehearsal

Seven Windows cohorts + comparator success, all 8 ZIP SHA/CRC and independent summary replay verified; exact 37/684 reported parity. Serial/2/4 max Windows log span 145.909/78.977/78.950s; sum 145.909/157.061/190.692s. Select two; four offers negligible wait benefit. Separate route rehearsal (PR parallel, manual serial or parallel; fail-closed exclusive gate, dynamic strict source plan). Ordinary workflow unchanged because open #1967 modifies it. Await hosted route verification and same-revision serial/parallel pair before guarded promotion. [Evidence](SENTINEL_WINDOWS_CI_BENCHMARK_20261220.md). After Sentinel: GeoPackage, then PR merge conflict root-cause analysis as owner requested.

## CI-SENTINEL-001: #1970 verified same-revision routes

PR parallel + owner main serial/parallel success; 3 PR + 5 manual artifact ZIP SHA-256/CRC and exact independent replay, same main revision/runtime/37 commands/684 ordered reported passes. Serial/parallel main max command phase 133.500→64.984s (-51.3%), max Windows log span 148.574→82.878s (-44.2%), sum 148.574→148.981s. [Evidence, promotion coordination gate and initial GeoPackage profile](SENTINEL_WINDOWS_ROUTE_VERIFIED_20261220.md). #1967 modifies ordinary Sentinel + comparator, adds current-scope tests; wait for its hosted requalification/merge before permanent promotion, so no competing edits. GeoPackage sample 168.471s log span, checkout 37.773s, main 909 tests in 121.196s and topology 10+1. After Sentinel promotion: GeoPackage, then PR conflict root-cause analysis, then remaining workflows.

## CI-SENTINEL-001: #1967 expanded scope and permanent candidate

#1972 and #1967 merged, new benchmark 38/708 exact reported parity, 8 ZIP SHA/CRC and independent replay verified. Serial/2/4 max Windows log span 138.371/82.317/72.994s (sum 138.371/157.461/199.802s). Two remains rehearsed candidate. Permanent PR candidate: original Linux/job name/paths and serial steps intact, default parallel 2 via explicit route plan, stable fail-closed Windows gate, manual serial/parallel choice, benchmark pinned candidate plus immutable fixture. Local 12 regressions and exact #1967 report replay, not hosted candidate yet. [Evidence](SENTINEL_WINDOWS_ROUTE_VERIFIED_20261220.md). After ordinary PR/main qualification retire temporary automatic triggers, then GeoPackage and PR conflict analysis.


## CI-SENTINEL-001: #1973 main ordinary routes — same-revision hold

#88 parallel and #89 direct serial both success; all four ZIP SHA/CRC verified, route replay and 708 ordered actual log identities equal. **Different revisions** including modified FTPS supervised loopback test body; no valid same-revision timing/parity promotion claim. Hold automatic experiment retirement until owner dispatches both on one SHA. [Evidence and GeoPackage static audit](SENTINEL_WINDOWS_ROUTE_VERIFIED_20261220.md). GeoPackage scope increased to 75 explicit + 2 topology modules; three confirmed data/schema fixtures outside scripts/tests. Benchmark conservatively without changing ordinary workflow after Sentinel; follow with PR conflict root-cause analysis as requested.


## CI-SENTINEL-001: #91/#92 same-revision ordinary qualification

Identical revision, 38 commands/708 exact reported ordered passes, Linux 1054 each, mutually exclusive routes, four ZIP SHA/CRC and independent replay verified. Same-revision Windows route plan-to-gate log span 245.779→152.106s (-38.1%), max Windows job span 227.128→132.037s (-41.9%), summed Windows spans 227.128→230.511s (+1.5%). Retirement candidate removes only automatic PR triggers of two experiments; manual dispatch and ordinary serial fallback retained. [Evidence](SENTINEL_WINDOWS_ROUTE_VERIFIED_20261220.md). After retirement merge verification, GeoPackage full/sparse benchmark on updated scope, then owner-requested PR conflict analysis.


## CI-GPKG-001: Sentinel retirement verified, GeoPackage full/sparse experiment

#1983 merged; main and PR UI success, no automatic Sentinel experiment observed, both workflows manual-only. #1980 expanded GeoPackage to 76 explicit + 2 topology modules, 970 reported successful tests (10/1/959). Separate 4-cohort paired checkout experiment retains everything outside root data plus data/lantmateriet, including schema/rotation/reference fixtures; exact original two installs + three test commands, package freezes, ordered outcomes, revision/census and real schema remove/restore test; ordinary workflow untouched. 6/6 local regressions and actual historical log parse + real fixture negative/restore PASS; hosted experiment pending. [Evidence](GPKG_CHECKOUT_BENCHMARK_20261220.md). After GeoPackage: PR conflict root-cause analysis, then remaining frequent workflows.


## CI-GPKG-001: #1984 verified, expanded-scope guarded candidate

Five hosted ZIP SHA/CRC + independent replay; 970 exact reported passes across two full/sparse pairs and same runtime/dependencies. Mean checkout 32.328→3.867s (-88.0%), mean job log span 183.307→128.728s (-29.8%), 972799367→80661820 materialized bytes. #1985 expanded scope to 983 reported passes; prior proof not same scope. Guarded ordinary candidate preserves all original five command steps, explicit full/sparse manual route and versioned sparse default, revision/materialization/fixture gate; same PR triggers all four expanded benchmark cohorts to requalify before merge. 9/9 local regressions and historical replay/YAML invariants PASS. [Evidence](GPKG_CHECKOUT_BENCHMARK_20261220.md). After ordinary main verification/retirement assess sharding, then requested merge-conflict analysis.


## CI-GPKG-001: #1988 expanded hosted proof and ordinary sparse PR

Four cohorts + compare green, 5 ZIP SHA/CRC and independent exact replay; ordinary PR sparse and guard green, actual 983 identities equal to all experiment reports. Mean checkout 28.315→3.650s (-87.1%), mean job log span 185.549→146.075s (-21.3%); timing variable. Main manual full/sparse same-SHA ordinary proof remains before retirement. Read-only profile of 77-module main command 137.401s, advisory balancing 2/4 groups ~68.7/34.35s (not measured). [Evidence](GPKG_CHECKOUT_BENCHMARK_20261220.md). After checkout closure stage separate sharding parity experiment, then PR conflict root-cause analysis.


## CI-GPKG-001: ordinary main #269/#270 same-revision closure

Both ordinary routes success on `df45936463cf6f6d501d90143168cd300bc69836`; exclusive checkout step selection, guard green, exact 983 reported identities equal each other and #1988 artifacts. Sparse/full log span 137.331/180.726s (-24.0%); sparse queue wait ~853s excluded, cause unknown. #1989 expanded 995 tests, distinct four-cohort run 5 ZIP SHA/CRC and independent replay, ordinary actual 995 identities equal. Retirement candidate removes only automatic checkout benchmark PR trigger; manual benchmark and ordinary reserve kept. [Evidence](GPKG_CHECKOUT_BENCHMARK_20261220.md). After merge stage separate sharding qualification on latest scope, then owner-requested conflict analysis.


## CI-SOURCE-PROBE-001: local paired qualification candidate

After #2025 and #2026 merged, ordinary Source probe workflow unchanged. Three recent PR jobs 33–43s, checkout 24–28s. Local 58 actual dependency blobs verified, 169 ordered test passes identical to historical Node 20 log (local Node 24 explicit TAP). Local Git full/sparse pair with tiny synthetic root data: 169 test + 18 other outcomes exactly equal; negative actual HTML control and restoration both pass, no changed tracked files. Candidate four hosted cohorts, same seven offline command steps, Node 20, no live probe invocation. Nine regression methods, compile and YAML command equality PASS. [Evidence](SOURCE_PROBE_CHECKOUT_BENCHMARK_20261220.md). Hosted exact Node 20 parity and timing remain required; ordinary workflow, scheduled/manual live probes and triggers unchanged. After verification, separately consider guarded promotion, then authenticated pin and rewetting.

Owner-approved scope: five CI-specific files only; central AI_HANDOVER update deferred to a coordinated follow-up. Pilot stopped with an empty registry, no new reservation. Historical and local proof not equivalent to hosted Node 20 evidence.


## CI-SOURCE-PROBE-001: #2029 hosted qualification and guarded candidate

Benchmark all 5 jobs green; five ZIP SHA/CRC and independently byte-identical comparator summary. Four same-revision cohorts, 169 reported passes + 18 other outcomes, exact 7 offline steps, Node 20. Checkout mean 27.919→3.951s (-85.8%), measured job duration pairs 38→14 and 45→16s. Candidate PR/push sparse root data excluded, explicit full rollback; schedule/manual live routes always original full checkout, no live contact. Revision/clean tracked tree/inventory guard, pinned original/candidate/fallback workflow hashes. 12/12 local tests, compile, YAML exact original step preservation and historical artifact replay. Ordinary PR and main push plus updated benchmark requalification pending. See [Evidence](SOURCE_PROBE_CHECKOUT_BENCHMARK_20261220.md). After proof retire auto benchmark trigger; then authenticated pin, rewetting.


## CI-SOURCE-PROBE-001: #2031 ordinary PR/main and benchmark requalification

#2031 merged at `9957ff4ff5b36899793c6c270d3678eb54f1c8fb`. Ordinary [PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50683593041) and [main push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50684125297) succeeded; sparse checkout + revision/coverage guard and seven offline steps green, full and both live probes skipped as intended. Actual ordered TAP pass identities equal across PR and main (169, zero failed). Updated [benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50683593033) all four cohorts + compare green, hosted comparison reports 169 test passes + 18 other outcomes, exact reported parity; mean checkout 33.916→4.339s (-87.2%). Five artifacts listed, not independently downloaded/replayed for this requalification; previous #2029 independent replay remains historical. [Evidence](SOURCE_PROBE_CHECKOUT_BENCHMARK_20261220.md). Retirement candidate removes only automatic PR trigger of experimental benchmark; manual benchmark, ordinary sparse/rollback and full live paths unchanged. YAML structure equality after removal PASS. After merge verify manual-only definition and no automatic benchmark, then authenticated pin CI (not a live/auth activation), rewetting, project manager.


## CI-AUTH-PIN-001: read-only baseline and offline identity parser after #2033

#2033 merged; main benchmark readback manual-only, no push runs at merge revision (later relevant PR observation pending). Authenticated pin historical #1564 successful job, identical ordinary workflow blob to current main, checkout 39.147s / 71.148s checkout-to-cleanup span; broad unittest 219 occurrences. 57 exact Git blobs collected as observed source-import closure, local Python 3.12.16/crypto 50.0.0 (hosted frozen 51.0.1) all 3 unittest and 6 smoke commands success, missing actual pin module negative/restore PASS. New strict offline parser handles interleaved diagnostic JSON, 6/6 synthetic cases and exact historical/local 222 ordered passes. Broad 219 occurrences/159 distinct, 12 identities repeated six times from six modules importing VersionedIndexTests, no removal. [Evidence](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md). Ordinary workflow and security gates unchanged; next build paired checkout experiment and stable diagnostic comparator, then separately consider test deduplication; no hosted job yet.


## CI-AUTH-PIN-001: paired checkout experiment after #2036

#2036 merged; Snapshot PR success. New temporary four-cohort full/sparse benchmark on same revision; pinned ordinary workflow and exact 13 commands (4 dependency gates, 3 unittest, 6 smoke), Ubuntu 24.04/Python 3.12, frozen wheel digest and version checks, revision/materialization/clean-tree guard and actual pin import negative/restore. Nominal 24 PyPI/OSV metadata requests across four original audits + four normal pip downloads; no live data/source/auth provider contacts. Exact 222 ordered occurrences and six diagnostic profiles (finite/extended accounting, warmup, denied versus independent post-commit live proofs); timing-dependent counters not parity assertions, valid denial/lock-error/inadequate progress => HOLD. 14/14 local tests incl 8 comparator, compile/YAML parity, historical and local nine-log replay both 222 and six eligible. Hosted run pending; ordinary workflow and repeated tests unchanged. [Evidence](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md). After proof separate guarded candidate, main/PR acceptance, retire automatic experiment, then consider deduplication.


## CI-REWETTING-001: historical baseline and paired checkout candidate

Authenticated pin promotion remains HOLD at owner's request pending four older PRs; no merge or publication. Rewetting historical #1776 628 unique ordered passes, 42 test modules, checkout 38.656s / unittest 21.498s, ordinary workflow blob unchanged. 81 source/test + 4 fixture workflow blobs verified, no root data copied; local original discovery 628/628, exact historical ordered identities, missing actual inert workflow fixture failure/restore. New four-cohort checkout experiment, only root data excluded, exact command/digest, same Ubuntu-latest/Python 3.12, revision/coverage guard and runtime equality, strict log framing; 6/6 comparator regressions and actual historical/local replay on synthetic census PASS. Hosted timing/parity pending. Existing offline gate, live pilot, actual publication, source and Azure untouched. [Evidence](REWETTING_CHECKOUT_BENCHMARK_20261220.md).


## CI-REWETTING-001: #2048 verified, guarded ordinary candidate

Four cohorts + compare green, five ZIP SHA/CRC and independent byte-identical replay; 628 exact ordered passes each, actual missing inert workflow fixture negative/restore. Mean checkout 35.250→4.518s (-87.2%), materialized 974177727→82022921 bytes. Candidate PR sparse, manual default full or explicit sparse, versioned full rollback; original offline discovery command, job, permissions, timeout and existing triggers preserved. Exact revision/coverage guard and pinned original/candidate/fallback digests; 7/7 local tests, YAML parity, historical replay and tiny real Git negative checks PASS. Updated hosted benchmark and ordinary PR/main manual qualification pending before retirement; no live source/Azure/publication change. [Evidence](REWETTING_CHECKOUT_BENCHMARK_20261220.md). Authenticated pin remains HOLD.


## CI-REWETTING-001: #2049 ordinary PR/main verification and retirement candidate

#2049 merged; ordinary PR sparse and full/sparse same-revision main manual #49/#50 successful, exact 628 unique ordered identities all three. Updated benchmark all five jobs green, five ZIP SHA/CRC and independent byte-identical replay, mean checkout 32.5103→3.91655s (-88.0%). Main pair checkout 26.72466→3.64822s (-86.35%), 974225678→82070872 bytes materialized. Earlier #47/#48 not a same-revision pair. Retirement candidate removes only automatic PR trigger of experimental benchmark; manual benchmark and ordinary gate/rollback unchanged. YAML structure and remaining byte equality PASS. After owner merge read back manual-only definition and verify no automatic experiment, then independently inventory Project manager workflows. Authenticated pin HOLD unchanged pending coordination of #1483/#1491/#1508/#1509. [Evidence](REWETTING_CHECKOUT_BENCHMARK_20261220.md).

## CI-PROJECT-MANAGER-001: #2054 verified, offline baseline and exact identity candidate

#2054 merged; main experimental Rewetting benchmark manual-only, no automatic experiment in observed PR-head/merge push listings. Project Manager current workflow blob identical across six historical green main push tests jobs, inventory skipped. Checkout median 28.985s, summed unittest median 4.629s; 16 exact commands and 220 distinct ordered test passes each, Node syntax checks green. 33 exact Git blobs copied to local source-only tree with no root data; original two JS checks and all 16 unittest commands successful, same identities; actual import failure on required module removal/restoration PASS. Strict offline parser 8/8 regressions, compile and six historical/local transcript replay PASS. Ordinary workflow untouched, no live inventory or authorization changes. Next temporary same-revision full/sparse pairs and strict comparator; preserve manual inventory full route. Authenticated pin HOLD unchanged. [Evidence](PROJECT_MANAGER_CHECKOUT_BASELINE_20261221.md).

## CI-PROJECT-MANAGER-001: paired experiment after #2055

#2055 merged; independent four-cohort full/sparse experiment with pinned ordinary workflow and exact 18 commands (2 Node syntax, 16 unittest), 220 unique ordered identities per cohort. Same Ubuntu/Python/image-provided Node; revision/clean tree/census guard, missing actual consultant script negative/restore, runtime and exact four artifact comparison. Both routes contents:read only and persist-credentials false, manual inventory not invoked or changed. 15/15 local regressions, compile/YAML parity, actual four workers and comparison in disposable real Git fixture PASS (880 test occurrences, 8 JS checks); synthetic durations only, hosted timing/parity pending. After proof separate guarded ordinary candidate, main/PR acceptance, retire automatic experiment. Authenticated pin HOLD unchanged. [Evidence](PROJECT_MANAGER_CHECKOUT_BASELINE_20261221.md).

## CI-PROJECT-MANAGER-001: #2056 verified, guarded ordinary candidate

Four cohorts + compare green, five ZIP SHA/CRC and independent byte-identical replay; 220 ordered passes and both JS syntax checks each, missing actual consultant script negative/restore. Mean checkout 36.527→4.212s (-88.5%), materialized 974322599→82167793 bytes. Candidate PR/push sparse, manual tests always full, inventory job byte-identical; versioned full fallback, all original test commands/runner/permissions/triggers preserved plus shared guard trigger. Exact revision/coverage guard and pinned original/promoted/fallback digests; 16/16 local tests, YAML parity, historical replay and tiny real Git negative checks PASS. Updated hosted benchmark and ordinary PR/main push qualification pending. No manual real inventory dispatch, source/Azure/publication change. [Evidence](PROJECT_MANAGER_CHECKOUT_BASELINE_20261221.md). Authenticated pin remains HOLD.


## CI-PROJECT-MANAGER-001: #2059 verified, benchmark retirement candidate

#2059 merged; ordinary PR and main push tests green, guard verified zero root-data files, 220 exact ordered test identities and two JS syntax checks each; inventory skipped. Updated paired benchmark all five jobs green, five ZIP SHA/CRC and independent byte-identical replay; mean checkout 32.0690→4.7296s (-85.25%), materialized 974360326→82205520 bytes. Candidate removes only automatic PR trigger of experimental benchmark; manual benchmark, ordinary tests, full manual inventory route and versioned rollback retained. No actual manual inventory invoked. YAML/byte parity PASS; after owner merge read back manual-only definition and no automatic experiment. Authenticated pin HOLD unchanged. [Evidence](PROJECT_MANAGER_CHECKOUT_BASELINE_20261221.md).


## CI-AUTH-PIN-001: #2042 verified; promotion candidate held

Five hosted jobs green, all five ZIP SHA/CRC and independent byte-identical replay; 222 ordered reported passes and six eligible diagnostic profiles each. Mean checkout 32.342→6.827s (-78.89%), materialized 974098538→81943732 bytes. Candidate guarded ordinary sparse PR / default full manual + explicit sparse, versioned full rollback; 13 original steps unchanged, 15/15 regressions, YAML parity and tiny real Git negative tests. Requalify hosted experiment before acceptance; same-main ordinary routes before retiring auto triggers. Four older workflow overlaps #1483/#1491/#1508/#1509, actual patch additions already on main and preserved. Owner declined publication pending coordination; candidate branch only, no PR/execution/merge. [Evidence](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md).


## CI-AUTH-PIN-001: previous HOLD resolved; guarded candidate refreshed

Robert approved closing superseded #1483/#1491/#1508/#1509 without merge; exact 16/16 non-handover blob comparisons at replacements #1485/#1494/#1511, replacement CI green, all four verified closed/unmerged with references. Main 8987c872bed9eedfa599a655b97693a37094a570: 95 intervening commits, four candidate code/config blobs preserved; CI index append-only. 27/27 local regression tests, compile and YAML parity PASS; historical #2042 timing/evidence unchanged, hosted requalification pending. Fresh 44-PR preflight zero overlaps, READY_FOR_REVIEW. No deduplication, real data/source/Azure or permissions change; all 13 original commands retained. [Evidence](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md).

Reconciled onto 13b4f143c56b964b403762a8f6b8ffb0ae95a6d3 after #2064, 43 observed open PRs and zero overlaps; four implementation blobs unchanged.


## CI-AUTH-PIN-001: #2065 verified, final experimental retirement candidate

Updated benchmark all five jobs green, all five ZIP SHA/CRC and independent byte-identical replay; 222 exact ordered pass occurrences and six eligible profiles in all cohorts and ordinary PR. Mean 33.48136→5.83568s (-82.57%). Same-main manual #84 full/#85 sparse both green and independently replayed to same ordered identity digest and six eligible profiles; checkout 33.656811→5.570016s (-83.45%), 974462424→82307618 bytes materialized. Candidate removes only automatic PR trigger of experimental benchmark, keeps manual benchmark and ordinary gate/rollback unchanged. YAML and remaining byte parity PASS. After owner merge read back manual-only and verify absence of auto experiment, then aggregate CI follow-up census. [Evidence](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md).


## CI-CLOSEOUT-001: all nine priority promotions qualified (2026-12-21)

[#2070](https://github.com/dahlinrobert-lgtm/Skog/pull/2070) verified merged at `4421735064ea68c347bda830824a46a439f4f3f1`. At this revision, directly fetched the twelve changed workflow files identified from retirement PRs #1953/#1960/#1965/#1983/#1996/#2010/#2033/#2054/#2062/#2070. All twelve YAML trigger maps parse to exactly `workflow_dispatch` (12/12 local assertions). The authenticated-pin benchmark has no run in the observed #2070 PR-head or merge-SHA push listing; absence in those two listings is not a prospective census. This is a closure of the planned promotions, not deletion of diagnostic workflows or proof of zero future automatic runs repository-wide.

| Priority ordinary workflow | Historical PR run records (13–19 Dec UTC) | Qualified comparison, baseline → optimized | Reduction | Evidence |
|---|---:|---|---:|---|
| Snapshot storage | 388 | legacy wall 250.825 → permanent PR wall 139.660 s (different revisions); summed log span 250.825 → 386.283 s (+54.0%) | 44.3% wall | #1952, runs 50625955754/50625955777/50626395911 |
| Customer UI | 614 | five paired mean checkout 29.233 → 3.792 s; 573 ordered occurrences | 87.0% checkout | [UI](CUSTOMER_UI_CHECKOUT_BENCHMARK_20261220.md) |
| Private property synthetic transport | 112 | four paired mean checkout 30.076 → 3.711 s; 53 outcomes | 87.7% checkout | [Transport](PRIVATE_PROPERTY_CHECKOUT_BENCHMARK_20261220.md) |
| Sentinel Windows | 72 | same-main plan-to-gate 245.779 → 152.106 s; 708 reported Windows passes, Linux 1054; summed Windows log span +1.5% | 38.1% route | [Sentinel](SENTINEL_WINDOWS_ROUTE_VERIFIED_20261220.md) |
| GeoPackage tests | 50 | same-main serial/full → parallel/sparse route-to-gate 241.879 → 90.002 s; 1018 exact identities, combined checkout and sharding; sum 223.969 → 212.071 s | 62.8% route | [Sharding](GPKG_SHARDING_BENCHMARK_20261220.md), #2005/#2009 |
| Source probe | 47 | paired mean checkout 33.916 → 4.339 s; 169 pass + 18 other outcomes | 87.2% checkout | [Source](SOURCE_PROBE_CHECKOUT_BENCHMARK_20261220.md) |
| Authenticated pin | 49 | same-main checkout 33.656811 → 5.570016 s; 222 reported passes + six eligible diagnostic profiles | 83.45% checkout | [Pin](PRIVATE_PROPERTY_AUTHENTICATED_PIN_CI_20261220.md), runs 50852631421/50852653713 |
| Rewetting | 44 | same-main checkout 26.72466 → 3.64822 s; 628 identities | 86.35% checkout | [Rewetting](REWETTING_CHECKOUT_BENCHMARK_20261220.md) |
| Project manager | 34 | paired mean checkout 32.0690 → 4.7296 s; 220 identities + two JS checks | 85.25% checkout | [PM](PROJECT_MANAGER_CHECKOUT_BASELINE_20261221.md) |

Historical total 1410/1670 = 84.43% of PR run records; this is coverage of the historical workflow mix, not observed savings. Comparisons have different denominators, test scopes and revisions; do not average percentages or equate any with costs. Snapshot main push verified completeness, not a simultaneous serial comparison; owner chose shorter waiting time despite additional log-span resources. GeoPackage later expanded test scopes and route hashes; historical pair is not parity evidence for subsequently added tests. The property ordinary full fallback was locally verified; hosted full comparison used experimental route. All timing excludes initial queue where specified. No test deduplication, trigger suppression of ordinary workflows, live/provider scope changes or billing assertions. Existing rollback routes and manual diagnostics retained.

### Follow-up census — planned, not collected

Use seven complete UTC days 2026-12-22 through 2026-12-28 (review on/after 2026-12-29). Read-only daily pagination, event pull_request, same inclusion/exclusion and nearest-rank p90 method as initial census. Verify counts per day and unique run IDs, record current main and workflow revisions, report missing/partial data honestly. Separate ordinary target paths, the twelve retired experiments, other workflows, manual/push/scheduled events (not in PR census), conclusions and attempts; report run counts, distinct SHA, median/p90 and summed elapsed proxy per workflow. Compare normalized per-run elapsed and actual volume separately; additional sample of comparable checkout/route timing and job-level sums, queue separately if evidenced. Inspect failures, unexpected automatic experiments, gate/rollback regressions and scope drift. If billing records are not available, mark actual billed minutes/cost unknown. Holiday/workload mix may differ, so observe a second comparable week if needed; no causal claim from aggregate totals alone. The complete post-retirement window is not yet available; no run/dispatch or new schedule was initiated for this document. Keep further optimizations (duplicate authenticated-pin occurrences, overlapping UI/source commands, path filters) separate and HOLD until independent exact coverage and runtime/trigger analysis with owner-approved trade-off.

Publication preflight 2026-12-21T17:16:42Z: 44 observed open PRs, matching UI count and both search orders; direct metadata and paginated changed filenames, same main, zero overlap, offline READY_FOR_REVIEW. Review-inbox search no exact-prefix open issue, no observed incoming path overlap; incoming directory enumeration unverified, partial. Only this CI-specific file is modified; central AI_HANDOVER deferred under owner-approved scoped documentation. Owner review/merge only.
