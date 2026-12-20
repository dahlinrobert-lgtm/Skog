# GeoPackage sharding experiment — 2026-12-20

## Verified starting point

[#1996](https://github.com/dahlinrobert-lgtm/Skog/pull/1996) merged at `7e8225d6e730a96ed54200efaccf931c0610eae0`. The temporary checkout benchmark is manual-only; the ordinary guarded sparse/full workflow remains unchanged. Prior expanded evidence: [ordinary job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421661/job/156281066461) and [paired checkout](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647421683), 10+1+984=995 reported successful tests, 78 explicit modules. See [checkout evidence](GPKG_CHECKOUT_BENCHMARK_20261220.md). #1993 merged during candidate preparation. Latest main `5d8dae99ce09fe509bcff35ca676c6691f483d9a`, current ordinary workflow digest `07e9f518b88a2df7ca2faa8adbc7d60e3b9dd062a6b4174e932bfe2c1dac3b01` recognizes 10+1+989=1000 tests and the same 78 modules. Re-ran four local regression tests against this current profile; all passed. Historical 995-scope measurements are advisory only, not current parity proof.

## Candidate only

Separate PR-path-scoped/manual workflow with seven independent Linux/Python 3.12 cohorts: 1 serial, 2 and 4 whole-module groups. Original geometry install before both single-shard topology commands, original Azure install before main tests; each route runs both topology commands exactly once. Every worker retains the same guarded sparse checkout and both install constraints; comparator requires matching package freeze, runtime, exact revision/workflow digest, checkout census, original command plan, exact ordered IDs per module and full baseline equality. Any failed cohort, missing artifact, unknown ordinary workflow profile, count drift, skip or failed test fails closed. No ordinary test/route/required-check or production data change.

Advisory weights from first verbose event per module to next module (last to Ran summary) of job 156281066461: 122.758s aggregate main command span; projected 61.379s or ~30.690s maximum per group, not measured candidate times. New modules get conservative provisional 14s weight and require recognized ordinary workflow profile. Preserve original relative ordering inside each group. Independent jobs may affect shared-process interactions; exact observed outcome parity is a necessary gate, not proof of hidden assertions or all future timing. Measure actual end-to-end job log spans, comparator overhead and queue separately from phase max/sum; not billed minutes or SLA.

Local 4/4 regression tests including 14 adversarial comparator mutations, failed/skipped parser controls; parsed YAML and actual prior 984 main identities grouped into 78 modules; synthetic reconstruction of prior artifacts compared successfully (not independent hosted execution). Actual seven-cohort hosted measurement and artifact replay pending. If source expands, requalify against the new same-revision profile rather than reuse old counts. No permanent sharding until same-revision exact parity, measured advantage, route rehearsal and subsequent verification. After completing GeoPackage, investigate recurring PR conflicts before other workflows.

## #1997 merged — measured exact hosted parity

[Hosted benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50650289614), merge-test SHA `41e6253915e36fd36ea6522df1dd90010260a0cf`, workflow digest `07e9f518b88a2df7ca2faa8adbc7d60e3b9dd062a6b4174e932bfe2c1dac3b01`. Seven cohort jobs and compare successful; eight ZIPs checked against GitHub SHA-256 and CRC; local independent replay of comparator exactly reproduced summary. 10+1+989=1000 successful identities in all routes, 78 modules. Main shard counts 494/495 and 215/295/222/257 (index order). Same Python 3.12.16/Linux x86_64/ubuntu26 image 20261214.36.1/SQLite 3.46.1, 3027 tracked, 1926 materialized, zero of 1101 excluded materialized, package freezes 5 and 20 entries.

| Groups | Route log-span (s) | Summed job logs (s) | Max original command phase (s) | Sum command phase (s) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 138.356 | 138.356 | 128.802 | 128.802 |
| 2 | 96.436 | 175.448 | 87.673 | 156.826 |
| 4 | 57.409 | 197.773 | 49.330 | 168.901 |

Four reduces route log span 58.5% at 42.9% higher summed logs vs one; compare job 4.782s, shared by all three routes; waits until all cohorts complete, so not a direct measurement of standalone permanent gate. Job log timings exclude initial queue, not billable minutes or SLA. One hosted observation, owner prioritizes latency without quality loss. Four is the next candidate, not promotion.

## Exclusive route rehearsal candidate

Main `f5e4c882e05f04b2f06943f39399244d2c52b250` (#1997 merge). Separate workflow only on candidate paths and manual dispatch, default four parallel, explicit serial alternative, explicit sparse/full checkout independent of route. No automatic fallback; exact selected job success and opposite skipped required (always-running gate). Uses original source profile/commands and same checkout census and geometry/Azure installs, shard 0 retains both topology commands before Azure installation. In a separate Python subprocess after the relevant install, use unittest loader to discover the exact current full suite; every main shard records its full ordered discovery and actual assigned execution, compares expected selected identities before accepting. Topology discovery uses original discover patterns and count. Gate rejects mismatched provenance/freeze/runtime/materialization, missing/extra reports, missing/duplicate identities/order and mismatching independently discovered/executed union, and fails closed on unknown workflow digest. Discovery adds runtime and imports modules without executing tests; no promise of equal hidden assertions or shared-process order effects. Serial remains original command order and full execution. No changes to ordinary workflow, helper, tests, production data or rules.

Local 5/5 focused regressions including 144 route/status combinations (only two accepted), 18 negative report mutations, actual unittest loader fixture + incorrect count and artifact-file tests; YAML parse, synthetic discovery replay using prior real 1000-test reports for 1/4 (not new actual discovery). Await hosted rehearsal and after merge same-main-revision manual parallel + serial sparse, then explicit full reserve. Compare independent exact identity arrays and timing; stage permanent versioned default only if parity and speed confirmed. After verified GeoPackage closure, investigate recurring PR conflicts as requested.

## #2000 merged — hosted independent discovery qualification

[Hosted PR rehearsal](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651238135), merge-test SHA `a8928f82de7d04c3498ba1a45306a510a8d9ccd0`, digest `4a6068c85386ad0b910b98a8217bd76cd681579c00ef78becb765647d601da82`. Four parallel cohorts + gate successful, serial intentionally skipped. Five ZIPs verified against published SHA-256 and CRC; independent local `ci_gpkg_route.validate` replay exactly equals the hosted summary. Current profile 10+1+999=1010 successful discovered/executed identities, 79 modules, main per-index counts 235/243/234/287. Python 3.12.16, Linux x86_64, ubuntu26 image 20261214.36.1, SQLite 3.46.1; sparse census 1931/3032 materialized, zero of 1101 excluded. Worker log spans 40.466/61.308/57.323/48.902s; gate 8.761s; first worker log to gate last 88.179s, summed job spans 216.760s. Phase max/sum 53.189/180.700s incl discovery. Initial queue excluded; not billed minutes or SLA. No claim of same-revision serial parity from the earlier #1997 measurement with 1000 tests.

## Fixed same-revision manual proof — pending

#2000 merged at `a7a35cf7a74b20a447498662c73d4332f5f4f3c0`. Created and verified branch [`test/gpkg-route-proof-20261220`](https://github.com/dahlinrobert-lgtm/Skog/tree/test/gpkg-route-proof-20261220) pointing exactly to that existing main merge commit. Do not advance it. The fixed branch avoids accidental revision drift as other development merges. No production workflow or source changes. The owner can run the [rehearsal workflow](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/lantmateriet-gpkg-route-rehearsal.yml) manually, choosing the fixed branch for each trial, exactly once per combination:

| Route | Checkout |
| --- | --- |
| parallel | sparse |
| serial | sparse |
| serial | full |

All three pending, not dispatched by assistant (connector has no dispatch operation and browser session is signed out). Verify actual revision and route exclusivity, gate/artifacts SHA/CRC and independent replay; compare complete ordered identities, workflow digest, counts, package freezes/runtime across trials; full/sparse census must reflect intended materialization. Measure job spans and gate separately. Unknown/failed/mismatched evidence means HOLD, not automatic retry or promotion. After same-revision proof and approved latency comparison, stage separately reviewed permanent route and verify on main; retire automatic experiment only after permanent proof. Then investigate recurring merge conflicts.

## #2003 merged — actual same-revision proof

Three successful manually dispatched runs: [parallel/sparse #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652395751), [serial/sparse #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652422409), [serial/full #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652439117). Actual common SHA `75e9d5e8c4eedade00d47d99dfcae2f8b8c8fe0c` (#2001 merge), not the intended pinned branch (#2000 merge still at a7a35cf7). All ran on the same newer revision; digest `a78b01e8ff0e694b9646b842182d4532d2cd31cb0045745e87d9225847166b60`; 10+1+1007=1018 tests, 80 modules. Nine ZIPs checked SHA-256 and CRC; independent local validate replay exactly matched all three summaries; equal ordered identities, counts, runtime and packages, correct exclusive job results. Sparse 1933/3034 materialized, 0/1101 excluded; full 3034/3034. Python3.12.16, Linux x86_64, ubuntu26 image 20261214.36.1, SQLite3.46.1. Main groups 230/246/245/286. Actual common SHA ancestor of current main and ordinary profile unchanged; latest base `2e6948829cc4aaa34c4a7482464a2176069581dd` (unrelated subsequent merges, mandatory docs refreshed).

| Route | First worker log to gate last (s) | Summed job logs (s) | Max phase (s) |
| --- | ---: | ---: | ---: |
| parallel/sparse | 90.050 | 216.662 | 51.886 |
| serial/sparse | 154.951 | 144.344 | 132.892 |
| serial/full | 193.388 | 171.724 | 131.377 |

Parallel reduces measured wait 41.9%, at +50.1% summed job logs vs serial sparse. Initial queue excluded; includes gap to gate, not billable minutes or SLA. Owner prefers shorter waiting at no loss in observed test parity.

## Permanent route candidate (not promoted yet)

Preserve ordinary workflow name, original PR paths plus six candidate-file paths, exact original push paths/branch and workflow_dispatch checkout_mode. Add manual test_route input configured/parallel/serial; PR/push never use manual overrides. Versioned `.github/gpkg-test-route.txt` defaults to parallel; explicit reviewed serial change or workflow_dispatch serial for reserve, no automatic fallback. Route job checks exact SHA, tracked exact config bytes, allowed event/route/checkout; stable always-run `test` gate requires route success and exclusive selected worker success/opposite skipped, complete same-revision discovery and actual outcomes with all previous rehearsal checks. Workers retain original checkout mode, both installs, topology once and all whole modules. The canonical five original commands are embedded in workflow `GPKG_ORIGINAL_COMMANDS` block; the existing profile requires the exact new workflow SHA-256 and unchanged count, old profiles retained. Historical ordinary workflow preserved as fixture so earlier full/sparse proof remains regression-tested. Future suite changes must add canonical module(s), paths, counts and review/rebind profile; no silent drift.

Local 19/19 checkout/sharding/route regressions including 48 actual route shell selections, 144 status combinations, negative evidence controls. Parsed YAML verifies original event paths/branch/name and original five commands and 80 modules; real historical proof reports synthetically rebound to new workflow digest to exercise unchanged qualifier (not actual candidate hosted reports). No changes to data or production systems/branch protections. Temporary experiment remains until permanent candidate PR/main verified and explicit manual serial/full reserve verified. Then retire experiment automatic PR triggers and investigate repeated PR conflicts.

## #2005 merged — permanent PR proof

[Ordinary PR run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653366404) route + four workers + final stable `test` success, serial intentionally skipped; [rehearsal PR run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653366396) four workers + gate success, serial skipped. Same actual PR revision `ce2b6afc22d2016535fdb1d669911087c3e5afca`, digest `1171d64e4474e60c08d1a5577789c029b10ce29f64c01e9496f5f95b55f6eab9`. Ten ZIP archives verified SHA-256 and CRC; independent local validate of each reproduced exact hosted summary. Ordered identities, counts, runtime and packages equal across both reports and historical #2001 serial proof (cross-revision identity match, not same-revision serial execution). 10+1+1007=1018 tests, 80 modules, main groups 230/246/245/286; 1937/3038 sparse files, 0/1101 excluded materialized. Route job 1.879s, worker spans 40.879/45.944/50.636/51.247s, test gate 7.367s. First route log to final gate last 78.520s, summed log spans 197.952s. Initial queue excluded; not billed minutes or SLA. 19 local-style gate regressions successful. Snapshot and UI PR success.

## Main proof pending on fixed branch

#2005 merged at `941eae3e6123e527c6322b31286375fe07926a24`. Current versioned route is parallel. The ordinary GeoPackage workflow did not run on this merge push (original limited push paths deliberately unchanged); no manual dispatch found on that revision. Created and verified branch [`test/gpkg-permanent-proof-20261220`](https://github.com/dahlinrobert-lgtm/Skog/tree/test/gpkg-permanent-proof-20261220) pointing to the exact merged commit; do not advance it. Owner to dispatch **ordinary** [Lantmäteriet GeoPackage validation tests](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/lantmateriet-gpkg-tests.yml) exactly once per combination:

| test_route | checkout_mode |
| --- | --- |
| configured | sparse |
| serial | full |

Both pending; connector lacks dispatch. Verify actual revision, route selection and exclusivity, gate and artifact exact parity, package/runtime and checkout census; compare timing separately. No automatic experiment retirement until both qualify; then remove auto-PR triggers from the temporary GeoPackage rehearsal/sharding experiments as appropriate while preserving manual diagnostics. #2007 open and reported not mergeable, shares workflow/helper/test/handover files. Exact conflicting lines not established; no changes to that branch in this task. Investigate this concrete case and historical conflicts after GeoPackage qualification.

## #2009 merged — permanent main/serial-full proof verified

[Ordinary #278 configured/sparse](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50654737544) route/four workers/test green, serial skipped; [#279 serial/full](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50654757968) route/serial/test green, parallel skipped. Both actual fixed main-merge SHA `941eae3e6123e527c6322b31286375fe07926a24`, digest `1171d64e4474e60c08d1a5577789c029b10ce29f64c01e9496f5f95b55f6eab9`. Seven ZIP SHA-256/CRC validated, independent validate replay exactly equal to both summary artifacts; complete ordered identities, counts, runtime and package freezes identical across routes and prior PR. 10+1+1007=1018, 80 modules, 19 gate regressions in both. Sparse 1938/3039 tracked, 0/1101 excluded; full 3039/3039. Same Python3.12.16/ubuntu26 image/SQLite as prior evidence.

| Route | First route log to gate last (s) | Summed runner logs (s) |
| --- | ---: | ---: |
| configured/sparse | 90.002 | 212.071 |
| serial/full | 241.879 | 223.969 |

62.8% lower measured waiting vs full serial combines checkout and sharding, not isolated effect. Earlier same-revision sparse-only comparison remains 41.9% lower waiting at higher summed runner logs. Initial queue excluded, no billing/SLA claim.

#2007 subsequently merged, current main `693a45bf1e76633098e050360f461d7a769892e1`. [Ordinary PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50654836037) route+4+test green, actual PR SHA `ddcec2daa3cc045e8b260d005df172b1227d798a`, digest `c1273cb9751768e19faa2305477c5ba78f98a03428ecbf360405d9625d2d1c75`; five ZIP SHA/CRC + independent comparator replay exact. Expanded 1025 tests/80 modules, all previous 1018 identities retained in order; no fresh serial proof for seven additional tests. Current ordinary route intact.

Retirement candidate: remove automatic pull_request triggers only from `lantmateriet-gpkg-sharding-benchmark.yml` and `lantmateriet-gpkg-route-rehearsal.yml`; parsed YAML equality after removing exactly those triggers, manual dispatch and all jobs preserved. Checkout benchmark already manual-only. No ordinary workflow, helper, tests, branch protection, production or data changes. After merge verify manual-only triggers; subsequent conflict audit in [PR_CONFLICT_ANALYSIS_20261220.md](PR_CONFLICT_ANALYSIS_20261220.md).
