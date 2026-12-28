# D2.2e.2 — inert diary acquisition pause and CI isolation candidate

Date: 2026-12-28. **PREPARED / NOT ACTIVE; recurring acquisition method HOLD.**

## Evidence and scope

G2c.4 #2586 verified merged. D2.2e/e.1 documented the acquisition-route inventory and historical authority correspondence: ordinary restrained human use and reuse (including commercial) were discussed, not recurring automated scraping; no official API or structured export was described in the November 2026 reply. This does not establish a prohibition, an automated method authorization, customer-display clearance or a new interpretation of source rights. No new authority contact in this step.

At reviewed main `2f394e463cf12dee1f0a889091be406b5161814b`, all 20 previously inventoried workflow Git blob IDs matched the D2.2e census. Four distinct files (two schedules and three push routes, with daily search in both groups) are in the candidate scope. Fourteen were previously classified direct acquisition routes; the other ten direct/manual routes remain unchanged and on operational HOLD, not disabled. Prior enabled-state observation was on 2026-12-28; no new run/state/queue census or actual request counts established here. Other source workflows are not covered by this candidate.

Owner approved preparation of an inactive pause and CI isolation candidate, with a separate activation decision. Job computer context: no employer device, private PC, private storage, source request or live test used.

## Candidate files (text only)

All prospective replacements and a SHA-256/size + original Git blob manifest are under [diary-pause-candidate-20261228](diary-pause-candidate-20261228/). The .txt suffix and docs location are intentional. These are neither executable workflows nor installed tests. This PR changes no live configuration.

| Target | Existing automatic route | Candidate behavior |
| --- | --- | --- |
| lansstyrelsen-diary-search.yml | daily 04:17 UTC; main push | schedule removed; push/PR/dispatch fixture tests only; contents read; no browser, collection, archive write, publication or raw artifact; pause status |
| lansstyrelsen-diary-all-county-validation.yml | matching push | push/dispatch fixture tests only; read-only; no all-county observation or artifact |
| lansstyrelsen-diary-form-debug.yml | matching push | push/dispatch syntax compile only; no probe execution, request, or artifact |
| lansstyrelsen-case-handling-history.yml | daily 05:43 UTC | schedule and collector removed; explicit restore_only=true manual dispatch on main only; false or non-main skip; preserved baseline/restoration/analysis and reviewed publication branch |

The restore-only route is not read-only: it can install the Python Playwright package for existing imports (no Chromium installation), fetch the pinned Git history, rebuild historical analysis, propose a PR and retain restoration artifacts if separately dispatched. Existing data PRs and stored history are untouched by this preparation. Other three routes do not execute collectors; no source inputs remain on them. The daily validator switches to a distinct concurrency group because it no longer writes the archive; monthly workflow and its existing contract are unchanged. Existing job names for daily and case history change, so required-check configuration and downstream workflow_run behavior must be checked before activation. In particular diary-history-audit may run on completion of daily search, not itself proof of a new source observation. The candidate is not a network sandbox or proof about all indirect dependencies.

## Local verification

* Parsed the four prospective YAML texts with PyYAML BaseLoader; checked exact event sets, one job each, read-only permissions, allowed action and command prefixes on the three validators, and the explicit restore-only main/dispatch/boolean guard plus absent collector command on restore.
* Copied candidates and exact unchanged monthly YAML (Git blob `8ab508a34f9118171d6e5eba3c1d102a191f7398`) into a disposable local directory solely for the prospective publication test, then removed the directory. All five static unittest methods passed. No source fixture suite, actual Actions workflow or restore execution run in this step.
* Manifest binds original target blob IDs and candidate hashes. Publication test replacement retains the three existing monthly contract checks and replaces daily and restore expectations; must be applied atomically with the four YAML replacements, not separately.
* No observed runtime/queue state, successful hosted checks, source reachability, collection authorization, network isolation or production admission is claimed.

## Later activation gate (not authorized)

1. Review exact five prospective replacements and manifest, refresh main and open PR targets plus complete workflow trigger/dependency and required-check review. Inspect current queued/running runs and old branch workflows; a config change is not a cancellation of already queued or running work. Separate owner decision if cancellation/disable is warranted; never cancel or rerun by default. Existing manual direct routes must remain unexecuted without separate approved method.
2. Obtain distinct owner authorization before writing active workflow files or staging an activation PR. Stage all five in one atomic commit on a new branch; do not make a sequence of live workflow writes. The first pushed branch revision must already contain the entire reviewed candidate (push filters exist on old workflows). Verify actual trigger semantics and avoid any old-source run. If atomic route or safe staging cannot be established, HOLD.
3. Review hosted validation and current settings with owner; no automatic merge. After separately approved activation, verify exact main workflow and check identities, paused trigger/queue state and absence of unexpected source observation. No new collection proof inferred from successful CI or from absence of a run.
4. Pausing can cause gaps in new diary/handling observations. Mark freshness as unknown/stale or paused, not zero coverage or source deletion; never generate disappearance alarms, reconstruct missing dates, or automatically backfill. Retain all history and original snapshots. Do not silently restore collection from an older revision. Re-enable requires a documented suitable method/rights, privacy, geographic/coverage and operational proof and fresh owner approval.

Next: review this PR; then owner gate for activation, and separately clarify the supported diary access method (no email sent by this step). AIV G2a.1 metadata probe remains HOLD until permitted private execution route and original custody are decided; no work-device or fallback provider access. G3 real material, G4 production, D2.5 and Life2Taiga remain separate. Existing source status and data overview unchanged as this records no live configuration or data change.
