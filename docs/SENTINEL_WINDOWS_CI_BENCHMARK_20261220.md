# Sentinel Windows whole-command qualification (CI-SENTINEL-001)

## Prior work and source binding

Owner approved continuing after [#1965](https://github.com/dahlinrobert-lgtm/Skog/pull/1965), merged `6a9bb1a7cb63e0ee2ed3abd74cfc055329d31f5e`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635228658) and [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635379709) success; no automatic property benchmark in either run list. Original ordinary property workflow and manual benchmark preserved. Full ordinary fallback locally verified, not separately hosted.

Main advanced during preparation to `055e8323b144816242520988b977fa3e5729e1a1` with new satellite documentary gate, workflow and shared docs changes. Three mandatory docs reread. Exact workflow Git blob `114eecd76c4775c18cfd826ca7f1c0b38cb522c2`, SHA-256 `df0271394ee7bbddec35b917e9ad6aaf300c6362ab8fcc375cfe530b0c9874dd`. Current 37 named Windows commands, 684 expected reported passes. Verified all command strings, ordering, counts and advisory durations against [successful Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486897/job/156240553822). Historical log parser reproduced 684 reported identities across 37 commands. Earlier sample 36/667 superseded; not a paired timing measurement.

## Experiment

Separate temporary workflow, narrow PR trigger only its own YAML/script/test plus manual dispatch. No changes to ordinary Sentinel Linux or Windows workflow, job names, paths, Python3.12, isolation flags, checks or other satellite work. Seven independent Windows runners (1+2+4), ordinary sparse checkout, exact SHA, same setup Python and five-minute timeout. Serial and each shard execute original commands using separate interpreter subprocesses with -I -S -B, exact code and original relative discovery path; no shell interpolation or combining tests. Historical weighted assignment deterministic, original command order within each shard, no split of a command. Weights only advisory; workload estimates, not measured candidate times:

| Route | Estimated largest command-phase s | Estimated summed unittest s | Commands per shard |
|---|---:|---:|---|
| Serial | 122.234 | 122.234 | 37 |
| 2 | 61.120 | 122.234 | 11, 26 |
| 4 | 58.823 | 122.234 | 1, 7, 14, 15 |

Longest command dominates; two may be preferable to four depending on actual wait, overhead and runner sum. The exact workflow digest fails closed on any ordinary workflow drift, including unrelated changes: rereview and rebind before new run. Runtime binds Windows, Python 3.12 and image identity; compare requires identical runtime fingerprint and exact revision, workflow digest, seven artifact paths, assignments, passing counts and ordered identities per command. Reject missing/extra/repeated command, failed subprocess, unknown route, missing/duplicate test or non-pass, non-finite timing and inconsistent elapsed. Gate requires every matrix job success before comparing; no continue-on-error. No release or test reduction. No production data. Each command's original result establishes only reported top-level identities, not unseen subtests/assertions or global inter-command state equivalence. Actual concurrent runs compare isolated workers; future deployment needs separate validation and rollback route.

## Local verification and next gate

Five local regression tests passed (fixture repo with exact ordinary workflow blob, not full Windows repository); real child subprocess passes flags check, wrong discovery count and intentional assertion failure rejected. Comparator mutations cover missing artifacts, provenance, assignment, identities, counts, timing and duplicate/missing result. Python compile, parsed original/experiment YAML invariants, exact source command extraction, historical hosted log parse confirmed. No new hosted measurements or Windows execution claimed yet. After PR: verify seven cohorts and comparator, artifacts SHA/CRC and independent replay, same-revision serial/2/4 measured waits and summed runner elapsed; compare existing PR status and actual check durations. If quality or timing uncertain, keep ordinary workflow as is. Prefer lower wait without quality loss; if 4 offers negligible benefit compared to 2 use 2 candidate, subject to evidence. Review current main again before any promotion.

## Owner-added next stage (2026-12-20)

After Sentinel and GeoPackage CI optimization, conduct dedicated read-only investigation of recent PR merge conflicts. Establish comparison windows and denominator, distinguish active merge conflicts from stale checks/failed runs, inspect recent conflict-resolving commits and PR timelines, identify overlapping files/hunks, concurrent branch lifetimes and outdated base SHAs. Quantify if evidence allows; historical resolved conflicts can be undercounted by current mergeability fields. Investigate shared handover and status files as hypotheses, not established root cause. Propose practical prevention (scope separation, current-base checks, coordination and documentation strategy) without rewriting shared history, auto-merging, changing branch protection or dropping evidence. Implement only separately agreed changes after diagnosis. Then continue remaining frequent PR workflows.
