# Project manager CI checkout baseline — 2026-12-21 (Swedish date)

Task CI-PROJECT-MANAGER-001. Independent of CI-AUTH-PIN-001, which remains HOLD per Robert pending coordination of #1483/#1491/#1508/#1509; no candidate PR or older PR change for that workstream. Rewetting #2054 merged at `a3857319d2c9c810a42c06d3de86254567529279`: main experimental workflow readback workflow_dispatch only, no automatic benchmark in observed PR-head or merge push run listings. Ordinary gate and full rollback retained. No manual dispatch started.

## Read-only hosted baseline

Historical seven-day census (2026-12-13–19 UTC) in [PR CI inventory](PR_CI_INVENTORY_20261220.md): 34 PR runs, all successful; median 47s, p90 60s, 28.4 summed elapsed proxy minutes, not billed runner minutes. Current ordinary workflow blob `febf0c42da1a2631f5a6bc8f93831c308e74c027` byte-identical across main and all six sampled historical main push revisions. All six tests jobs success, inventory jobs skipped as intended. Actual raw job logs independently parsed. Checkout duration = checkout command start to setup-python command start; unittest = summed reported suite times, not total job duration.

| Main merge PR | Run | Job | Checkout s | Unittest s |
|---|---:|---:|---:|---:|
| #1790 | [50405331081](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50405331081) | 155517917806 | 27.859 | 4.547 |
| #1832 | [50503337540](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50503337540) | 155831289984 | 27.164 | 3.525 |
| #1919 | [50554252781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50554252781) | 155989974990 | 30.111 | 4.711 |
| #1924 | [50555373871](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555373871) | 155993499452 | 30.835 | 5.861 |
| #1927 | [50614861938](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50614861938) | 156179244422 | 27.171 | 3.770 |
| #1941 | [50636108473](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50636108473) | 156245589503 | 38.951 | 5.822 |

Checkout median 28.985s, unittest sum median 4.629s. All six runs exact 16 commands, 220 distinct ordered identities, 16 successful suite summaries; two dashboard Node syntax checks green. Counts per suite 13/10/9/16/16/16/14/11/17/18/15/17/12/10/11/15. Canonical SHA-256 of ordered per-suite identity arrays (compact JSON) `706193e356753d1f0b75310081030ba3842c416f1dc78c72984ca2aaac876590`. No timing savings claimed yet.

## Source-only local observation

At main `a3857319d2c9c810a42c06d3de86254567529279`, fetched 33 exact Git blobs (15 project-manager scripts, 16 test modules, 2 dashboard JS files) to isolated temporary directory, all verified with git hash-object; no root data copied. Source import scan: consultant/resume/authority/anchor/readiness/activation/coordination/routing/comparison/qualification/evidence/evaluation/responsibility; local SQLite, threading and multiprocessing; inventory client tests use injected fake/mocked responses (no real inventory); history tests disposable synthetic Git repo. Actual original two node --check commands and 16 original unittest commands under stripped process environment with isolated HOME, Linux, Python 3.12.16 and Node 24.24.0: all successful, exact 220 ordered identities match all six historical logs. Actual required consultant script removal yielded expected ModuleNotFoundError; exact blob restored and 13/13 affected tests pass. This is observed source closure, not proof of entire current Git tree or changes after the baseline; no cloud/provider/auth/publication operation invoked.

New offline parser strictly recognizes successful per-suite identity lines, counts, boundaries, exact command list in hosted framing, and frozen digest. Rejects unknown output, non-success, duplicate within suite, incomplete/extra suites, same-count replacement and command mutations. 8/8 local regressions, compile PASS, actual six historical transcripts and local source-only transcript replay to same digest. Not yet wired to workflow; no hosted paired benchmark, no measured sparse savings or current tracked-file census. Parser is offline evidence only, not attestation of exit status or fresh revision. Future experiment must separately verify exact commands and exits, revision, full/sparse materialization before/after, runtime parity, two Node syntax commands, test identities, missing actual required source negative/restoration, and measured timings across two same-revision pairs. Preserve all triggers, permissions, job names, and manual inventory job full checkout and token scope. No live inventory, actual agent activation, new permissions, schedule or production change.

## Publication

48 open PRs independently UI-counted; matching asc/desc connector searches, direct metadata and paginated filenames inspected; zero candidate file overlaps. Offline preflight 2026-12-20T23:37:50Z READY_FOR_REVIEW. AI-review exact-prefix open issue search empty, no observed incoming review PR path; directory listing unverified (partial). CI-specific evidence scope, AI_HANDOVER deferred. Recheck immediately before publication and merge. Owner review/merge only.
