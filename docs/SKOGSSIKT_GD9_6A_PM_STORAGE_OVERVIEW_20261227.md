# GD9.6a – Project Manager documentary storage overview (2026-12-27)

Task INFRA-ONEDRIVE-ACCESS-001, after merged #2550, base `1e371dbc2ffa1e055a349b9d1e0822db63ae9631`. Offline read-model candidate only. No private inventory, files, source/provider calls, live transfer, real restore, publication of private data, cost, migration, or dashboard deployment.

## Single source and contract

`scripts/project_manager_storage_overview.py::project_storage_overview(base_raw, extension_raw, proposal_raw, matrix_raw)` takes the exact existing four version-1 JSON byte sequences in docs (GD9.4 base + extension, GD9.5a priorities, GD9.5c gates). Existing inspectors verify all four pins and relationship constraints before projection. No new register, on-disk cache, copied data fixture, provider adapter, or external IO. Any malformed/changed/missing input returns unavailable, counts null, datasets/routes empty; never a false zero, partial merge, or stale fallback. Document date is not observation freshness. Pins are consistency checks, not signatures.

| View-model section | Meaning |
| --- | --- |
| summary | 21 documented aliases, 20 source/analysis + 1 synthetic, 1 supplementary scope, 3 historically scoped restores, all 21 current availability unknown; proposed priority counts 10 P1 / 7 P2 / 3 HOLD / 1 TEST_ONLY |
| datasets | Alias, kind, separate original/extension documentary scopes with historical custody labels, observations (scope, codes, date, optional source) and metrics (scope/unit/value); proposed RPO/RTO hours distinct from unknown actual values; historical restore scope, next documentary review |
| routes | Six paths, 16 requirements each, 90 unknown + 6 not-granted dispositions = 96 unresolved; 0 current passes. All HOLD |
| source_pins | Exact SHA-256 of four existing sources; documentary date and partial coverage |
| authority | Existing authority fields false; owner_approval=false, operation_allowed=false, current_inventory_verified=false; customer_readiness unknown |

Do not sum heterogeneous historical metrics into total bytes or present older copies as today's original, backup or available storage. NVR is one alias with two documentary scopes, not two sources; preserve separate observations as recorded. Historical receipts for national harvest, NVR and police archive remain scoped only. No current stock, physical residency, independent backup, commercial rights, source completeness, freshness, RPO/RTO, or customer release inference. A proposed P1 is planning priority, not operational permission. No credentials, storage object IDs, private paths or action buttons. The route and dataset sections have different denominators; do not merge them into a single readiness percentage.

## PM integration seam (not connected)

Read-only code/document inspection of separate `dahlinrobert-lgtm/skogskoll-project-manager-history` main `e1a43646fe5ecb1b4f0ca763e7ef61e1ccfa0fb1`: existing `scripts/collect_github.py` has the public Skog source registry reader, `dashboard/app.js` renders its source registry, and `docs/PROJECT_REGISTRY_READ_MODEL.md` and `docs/DASHBOARD_MVP.md` require private authenticated, freshness-aware views. No change or inventory run in that repo. This new pure projection is a separate documentary block, not a replacement for operational source registry, collector, artifact or history.

Next GD9.6b: after merge, review a pinned cross-repo adapter design against existing PM snapshot/publisher/validation contract and render an isolated, read-only Swedish storage card/table in offline fixture testing. Preserve single source, exact provenance, unavailable vs partial semantics, private display, no live retrieval or publication without separate review. Proposed display: Lagringsöversikt; dokumenterad täckning; prioriterad återställning; lagringsvägar; dokumenterade tidigare observationer; aktuell status okänd. Explicitly label proposed hours vs measured hours, and source/rights/customer readiness unknown. No user-facing claim of actual dashboard integration until tested in the PM repo.

## Verification

9 new tests + 42 prior unchanged = 51/51 local PASS; compileall PASS. Exact current repo file copies, independent alias and count oracle, NVR supplement, scope parity, proposed vs actual, routes/authority, invalid input all-or-nothing, deterministic independent output and no operational/private fields. No workflow changed or dedicated hosted selection claim. No source/rights changes. GD9.7 actual transport/recovery remains HOLD until specific route, current hard controls and separate owner disposition. OD-10/PC-02/032B/032 HOLD, work computer, 0/20 real Boden rows.
