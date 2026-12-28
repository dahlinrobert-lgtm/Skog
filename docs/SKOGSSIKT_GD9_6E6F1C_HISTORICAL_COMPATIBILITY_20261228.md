# GD9.6e6f.1c – historical source compatibility (metadata scope only)

2026-12-28. INFRA-ONEDRIVE-ACCESS-001. Previous owner-nominated inventory #138: one GET, selection-only 13/13 PASS; reported 2026-12-21 18:27:24 UTC, attempt 1, ordinary schedule, success. Historical source `e1a43646fe5ecb1b4f0ca763e7ef61e1ccfa0fb1`; reviewed current PM main `c022a4fe2b569bf0fa7597499e4bb864da4c2724`. Scope is ordinary tracked repository code/configuration and a static test, not a second run metadata call or artifact/job/log read. PM [provider contract](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/blob/c022a4fe2b569bf0fa7597499e4bb864da4c2724/docs/GD9_6E6F_PROVIDER_ARTIFACT_CONTRACT_20261228.md) remains authoritative.

## Exact tracked-file comparison

GitHub compare reports current PM main 46 commits ahead, zero behind; 43 changed paths listed (no authoritative completeness assertion). Explicit paired reads below, exact SHA and UTF-8 content equality for eighteen of nineteen. This is a scoped compatibility review, not a full tree/runtime attestation.

| Path | Historical blob | Current blob | Exact |
|---|---|---|---|
| `.github/workflows/project-manager-inventory.yml` | `681f3861c585e91fd9535491009599f09d546ef7` | `681f3861c585e91fd9535491009599f09d546ef7` | YES |
| `.github/workflows/project-manager-publish-snapshot.yml` | `ab83b45a848cb0283d9de3a16eaa9a2d4b78ecfe` | `ab83b45a848cb0283d9de3a16eaa9a2d4b78ecfe` | YES |
| `scripts/collect_github.py` | `09a9689718913ae96c6589d5f48e4001e99a4fe9` | `09a9689718913ae96c6589d5f48e4001e99a4fe9` | YES |
| `scripts/schedule_gate.py` | `4927b09f81043cf21309fbbe05ee6cf23d2ecdee` | `4927b09f81043cf21309fbbe05ee6cf23d2ecdee` | YES |
| `scripts/daily_source_report.py` | `9851c95dcffbf3c1abf06983bd129b5872152348` | `9851c95dcffbf3c1abf06983bd129b5872152348` | YES |
| `scripts/validate_inventory.py` | `c80cd57381a0f5b89b5a61c6f621b1a70b0209aa` | `c80cd57381a0f5b89b5a61c6f621b1a70b0209aa` | YES |
| `data/projects.json` | `d23995406de56da676830d1e460ff55d78d3ee2c` | `d23995406de56da676830d1e460ff55d78d3ee2c` | YES |
| `requirements.txt` | `69ba9637516cddc036d6087d205318783087008d` | `69ba9637516cddc036d6087d205318783087008d` | YES |
| `tests/test_snapshot_publisher_workflow_contract.py` | `951bfcfdd74f347620eba071131f406b89589add` | `951bfcfdd74f347620eba071131f406b89589add` | YES |
| `scripts/project_backlog.py` | `d9a1b96e9446547d062f593721ecd5d9536268a2` | `d9a1b96e9446547d062f593721ecd5d9536268a2` | YES |
| `scripts/weekly_planning.py` | `932f6992f3e243e834bfe331abb98942ffc96e59` | `932f6992f3e243e834bfe331abb98942ffc96e59` | YES |
| `scripts/priority_decisions.py` | `0e83a3f446a900b0b1680d7db1f8aca7be9f1380` | `0e83a3f446a900b0b1680d7db1f8aca7be9f1380` | YES |
| `scripts/resource_intake.py` | `6d15c9c38cac58d270ae7bf7565fc5b48d64874b` | `6d15c9c38cac58d270ae7bf7565fc5b48d64874b` | YES |
| `scripts/source_snapshot_adapters.py` | `29dad65b4a0e4fb1153fbee8c9e5c3aeda409d3e` | `29dad65b4a0e4fb1153fbee8c9e5c3aeda409d3e` | YES |
| `scripts/review_intake.py` | `4da1a74bd6dca6fcf061d2fc1d65b0df04094af8` | `4da1a74bd6dca6fcf061d2fc1d65b0df04094af8` | YES |
| `data/source_operations_profiles.json` | `6c64c3ae097283ea5e2649b089cbea9da77c5928` | `6c64c3ae097283ea5e2649b089cbea9da77c5928` | YES |
| `dashboard/app.js` | `ec0d0cd8b8694b7577e46bec6d3273e3693d8786` | `0a8368b408c03681c9dca43c1bfac5352cdb0a8f` | NO |
| `scripts/resource_observations.py` | `a638dec403639e9bea962a84c518ece198a5e84d` | `a638dec403639e9bea962a84c518ece198a5e84d` | YES |
| `scripts/azure_police_manifest.py` | `424d4488d676a19d42da8ee9c9c7a6ca9893ae08` | `424d4488d676a19d42da8ee9c9c7a6ca9893ae08` | YES |

Both workflows, schedule gate, collector, validator, registry, declared requirements, optional report, source profiles and identified local imports (including optional Azure police adapter) match. Dashboard app changed as expected for later storage overview work; inventory workflow uses it for JS syntax checking, not as the collector's output producer. The broader comparison reports dashboard and added docs/tests/storage modules; no equivalence claim for full test suite or UI. Static historical publisher workflow and its five existing tests independently recomputed 2/2 Git blob SHA-1, local `python3 -m unittest discover -s tests -p test_snapshot_publisher_workflow_contract.py -v` 5/5 PASS in disposable directory, no provider/production execution. Full suite not run; initial combined local hashing command exceeded process argument limit and did not execute, replaced by scoped two-blob check. Remaining equality checks are connector blob SHA plus exact returned text, not independently recomputed.

## Interpretation and next gate

**PASS_HISTORICAL_TRACKED_SCOPE** only. Historical producer and current contract agree on expected inventory artifact name based on run ID and one dashboard JSON; separate optional source report is excluded. Requested retention 14 days is not actual availability. Mutable action tags, Ubuntu runner, Python minor/runtime, Azure dependency ranges and transitive resolved package versions, environment/permissions, external project data and actual jobs/upload are not proven by these reads. The registry file is identical but external source state can differ. The existing publisher's 24h observation-age validation is not relaxed; historical run is not eligible as a current publication merely from metadata. No actual archive, digest, completion/coverage, attempt-specific upload or publication verified.

Proposed GD9.6e6f.1d, separate explicit owner approval only: one historical run previously nominated by owner, no new selection or fallback. At most four connector metadata calls: (1) exact run GET re-observe original identity/attempt/head/event/success; (2) first-page latest-attempt jobs metadata, require successful inventory collector and upload step evidence if present; (3) first-page run artifact metadata, exact expected inventory name (not hourly source report), require one identifiable nonexpired candidate, positive size and SHA-256 if returned, reject ambiguity/missing/expired; (4) exact run GET recheck identity/attempt after observations. Stop immediately on mismatch/missing required evidence/error, no retries. Connector first-page limitations and unverified hard byte/time bounds persist; report only sanitized field-presence and result, no complete listing/atomic version/attempt-to-artifact or actual ZIP claim. No job logs, ZIP, payload, download, source data, dispatch or production writes. This is a proposal, not authority to execute. The earlier one-call nomination approval is consumed. GD9.6e6f.2, GD9.6e5c/d/f, GD9.7 and 032 remain HOLD.
