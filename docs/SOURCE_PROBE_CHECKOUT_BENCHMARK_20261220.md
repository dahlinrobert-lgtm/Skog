# CI-SOURCE-PROBE-001 — checkout qualification candidate (local, HOLD)

Base main: ab4e7270a97fe48f244a5f18781241a46e424207.
Ordinary workflow blob 4df864d6a4fa86e311cfa3d9313889ec2ae27eb2;
SHA256 55a63d695ba05c9124a1dbbc5175445ddc2d69674a64befbdaf6251a851ee64d.
Ordinary triggers and all existing jobs untouched. No live probes in the experiment.

Three successful PR jobs (run IDs 50659451208, 50657557055, 50653931798)
had job durations 43/33/39s, checkout 28/24/26s (whole-second API timings,
not billed minutes). Root data tree contained 1105 blobs / 892154806 bytes.
58 locally materialized dependency files compared to their exact Git blob IDs;
seven ordinary offline steps succeeded on local Node 24 (160+9 reported tests).
Missing published UI file causes ENOENT, restoration requalifies.

Proposed two paired trials on the same hosted revision, full vs only root data/
excluded, four independent runners. Node 20 as ordinary workflow, strict
ordinary workflow hash and command extraction. Compare exact ordered reported
test names/outcomes, SQL guard report, normalized deterministic radius benchmark
counts (timing intentionally excluded), syntax command successes, full tracked
materialization and revision, runtime including runner image. Require all four
artifacts and successful prerequisites. Negative control removes the actual
published HTML fixture on each ephemeral worker then restores exact bytes.
Checkout timing distinct from test timing; no guarantee of queued wall time.
Both experimental checkout routes disable persist-credentials, which differs
from ordinary checkout's default. No HTTP override. No ordinary workflow,
data, rights, permission or live probe changes.

Local: 9/9 regression methods, compile and parsed YAML exact command parity.
Historical real Node20 job 156318719954 parsed 160+9 ordered outcomes; local
Node24 with explicit TAP reporter exactly matched those ordered identities.
Other five actual local command logs parsed 18 non-test outcomes; not a
same-revision Node20 hosted qualification or full/sparse hosted measurement.
Missing-file negative control executed with actual local fixture and restored.
Actual hosted candidate, timing, same-revision Node20 parity remain unverified.

Publication HOLD: PR #2025 open and overlaps central AI_HANDOVER, advisory
pilot active but no reservation taken; do not bypass stale/overlap checks.
Before publication re-read main and current open PRs; append handover only
after current preflight and pilot reservation procedure if still active.

## Local requalification after #2025

#2025 and #2026 verified merged. Source probe ordinary workflow unchanged.
58 previously collected dependency blobs matched main 16eff57dda8f1862cabc43a7816b90010d42f21f.
A separate local synthetic Git repository with those 58 files, the pinned
ordinary workflow and a tiny synthetic root data file (60 tracked entries)
ran both full and non-cone data-excluded checkout. Full 60 materialized,
sparse 59; 169 ordered TAP passes and 18 non-test outcomes identical.
Real published HTML negative/restore passed independently in both routes;
Git status clean and revision identical. Node 24 explicit TAP for local
replay only; not a full real-repository checkout, hosted Node 20 proof or
performance measurement. Do not extrapolate local bytes or time.

## Publication coordination

Owner approved early advisory pilot stop with no reservation/registry mutation, and separately approved this five-file CI-only documentation scope. Fresh complete observed open PR census at 21:29:15 UTC on main 9e80efb7667c79436b87bbc700b2adb4b1fa2970: 47 PRs, zero candidate-path overlaps, READY_FOR_REVIEW. Central AI_HANDOVER remains untouched for this PR; follow-up after coordinated publication. No merge authorization; recheck before owner merge.


## Hosted qualification #2029 and guarded ordinary candidate

[#2029](https://github.com/dahlinrobert-lgtm/Skog/pull/2029) merged cff3173c30af3d0643261a82070a0e05fd9e1ad4. [Run 50682475876](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50682475876) all four cohorts and compare success; Snapshot run 50682475729 success. All five ZIP SHA256 matched GitHub digest and CRC/exact filenames verified; independently replayed comparator output byte-equal to summary. Run head 0339b5f505e8c7a1ebc45ecbbdee6a76f29de3f5; tested synthetic PR merge revision f7e33634342b29ed6effa280d76019189d28e05a, direct parents base 9e80efb7667c79436b87bbc700b2adb4b1fa2970 and head. Node v20.20.2, Python 3.14.4, ubuntu26 image 20261214.36.1. Exact 169 reported TAP passes and 18 other outcomes in 7 original commands, real negative restore each. Full/sparse checkout seconds 26.999/3.963 and 28.839/3.938; mean 27.919→3.951 (-85.8%). Full/sparse API job durations 38/14 and 45/16 secs, queue excluded. Materialized bytes 973782230→81627424 (1105 root data blobs excluded). Neither billed nor end-to-end PR latency.

Candidate changes ordinary checkout only: validated event selection, default sparse for pull_request/push, schedule/workflow_dispatch always full (original checkout credential default retained for full; sparse persist false as measured). Explicit offline rollback: SOURCE_PROBE_OFFLINE_CHECKOUT full, no retry. Exact revision, clean tracked tree and full/sparse inventory guard before tests. Original workflow hashes allowed only original, candidate and exact full-fallback; original and new reports separately bound. All seven original offline, two live steps, upload, Node 20, job name, permissions, timeout, schedule/manual conditions preserved; only original push/PR paths extended for guard/test changes. 12/12 local regression methods including 15 event/config cases, actual Git sparse/full inventory and revision/dirty rejection, full fallback hash, historical report byte-equal replay, compile and parsed YAML exact step/trigger preservation. Temporary benchmark auto-trigger retained for candidate requalification, ordinary PR/main evidence required before retirement; no live dispatch. No direct main, production/data/rights or permissions changes.

Owner approved CI-specific documentation for remaining CI work after #2029; central AI_HANDOVER update deferred to coordinated consolidated follow-up. Candidate base 50c004e14b3faad966abd1870da3d84e0b767176, exact five paths preflight 21:39:52 UTC: complete observed 47 open PRs, no overlap, READY_FOR_REVIEW; recheck before merge. No reservation or registry change.


## #2031 ordinary PR/main proof and experimental trigger retirement candidate

[#2031](https://github.com/dahlinrobert-lgtm/Skog/pull/2031) merged `9957ff4ff5b36899793c6c270d3678eb54f1c8fb`, head `31abac0473e9a6278f1e50c7f2e2fec87ca09848`. [Ordinary PR run 50683593041](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50683593041), [main push 50684125297](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50684125297), Snapshot PR 50683592993/main 50684125282 all success. Job steps confirm sparse checkout success, full checkout skipped, exact revision/coverage guard success and all seven offline commands success; both live steps skipped and upload step success. Main guard logged revision matching merge commit, 1966 tracked materialized, zero root-data blobs. Raw ordinary PR and main job logs compared: all 169 ordered TAP pass lines identical, counts 160 and 9 with zero failures. No live dispatch or new source requests.

[Updated benchmark 50683593033](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50683593033): all four paired cohorts and compare job completed successfully, comparator log revision `fad6af3536747a1ffd394386bc0d2fbe55864dbc`, all-four reported parity true, 169 passes + 18 other outcomes per cohort, full/sparse 3071/1966 materialized, root data 1105/0. Paired checkout seconds 31.150247/4.087846 and 36.681096/4.589651; mean 33.916→4.339 (-87.2%). Five artifacts listed with SHA256 digests, not independently downloaded/CRC/replayed in this follow-up; this is hosted comparator-log evidence, distinct from independent #2029 replay. Timing is checkout only, not billing or end-to-end delay.

Retirement candidate removes exactly the five-line pull_request path trigger from `.github/workflows/source-probe-checkout-benchmark.yml`; `workflow_dispatch`, all jobs, comparator, permissions, timeouts, and artifact definitions unchanged (parsed YAML structure equality after deleting only pull_request PASS). Ordinary workflow and code unchanged, schedule/manual live full checkout and explicit offline full fallback retained. No manual dispatch, data/production/rights/permission change. After owner merge read back workflow and verify no automatic experiment run on a relevant PR; manual benchmark remains available. Next CI candidate authenticated pin, then rewetting and PM workflows.

Publication: prior owner-approved CI-specific scope, central AI_HANDOVER deferred. Base `cb164f8141fff6cd0a208adb9ce78a2f09650cc4`; preflight 2026-12-20T21:53:27Z: GitHub page total 47 open PR, same 47 in ascending and descending connector search, direct PR metadata and paginated filenames inspected, no overlap, READY_FOR_REVIEW. No registry/reservation mutation, no automatic merge. Recheck before merge. AI review inbox search no open exact-prefix issues and no open PR touching docs/ai-reviews; incoming directory listing unavailable, partial control, no observed blocker for this CI scope.
