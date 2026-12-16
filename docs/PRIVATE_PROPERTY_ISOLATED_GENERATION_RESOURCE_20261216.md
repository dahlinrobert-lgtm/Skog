# Isolated synthetic v2 builder and signed v1 serving resource diagnostic

Date: 2026-12-16. Status: **code staged in PR #1569; first 200-row regression CI verified green on earlier code head; final scoped-workflow head recheck pending**.

Context: [distinct 200k run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49882725663) demonstrated atomic distinct-snapshot transition, but v2 building occurred inside the serving process (observed VmHWM 1355.840 MiB and checkpoint logical files 1192.385 MiB). These are not Azure capacity limits.

## This next experiment

- Original synthetic v1 is built in a separate fresh process with the established frozen crypto dependencies.
- Another independent serving process admits **four** signed v1 `SharedLedgerReader` objects and their original SHA-bound private snapshots first.
- Only then a concurrent independent v2 builder process constructs distinct 200/200000 source rows, bounded municipal/national fixture, rejects incomplete v2, stages complete v2 with injected pointer failure, creates the existing sealed SQLite derivative and signals staging. During staging, all four old signed read requests must still match.
- At the staging barrier record the distinct process PIDs, each process's own VmRSS, cumulative VmHWM, user/system CPU and phase duration, v1/v2 source files, private copies, total logical/allocated file census and free filesystem bytes.
- After the serving process approves activation, builder invokes existing atomic pointer replacement; four old signed pins are denied on subsequent search, one signed v2 admitted reference query matches, both original version trees remain and custody/workspaces are cleaned. No original-source garbage collection.
- `on.workflow_dispatch` is main-only with an explicit false-by-default checkbox for **200000**, and 200 rows run in CI first. Do not start the large workflow automatically.

These measurements remain **finite checkpoint observations** rather than continuous filesystem peaks, total container memory/page cache, a production SLA or successful in-flight search spanning the atomic switch. The four readers are distinct objects sharing one serving process, **not four independent OS processes**. Treat all cloud sizes, actual property data, customer rights, secrets and external trust as unverified. No change to production security policy or runtime.

## Acceptance and next steps

1. Review exact PR code and CI for the 200-row regression, check the separate PID assertion, snapshot integrity, builder/reader phase attribution, fail-closed paths, cleanup and absence of unexpected skips/failures.
2. Merge only after green checks and review. Owner may then explicitly dispatch the 200000 synthetic workflow on **main**, with `confirm_synthetic=true`. Inspect raw job logs and 200k report before drawing resource hypotheses.
3. If CI or bounded simulation fails, fix the implementation and rerun before merging. Do not infer cloud resources from old mixed-process HWM.
4. Update this report and `AI_HANDOVER.md` with verified results after a successful run. Source/status/data overview are unchanged because the experiment does not touch data sources or permissions.

## First GitHub verification, 2026-12-16

[CI run #49886399203](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49886399203), head `920ff5d29418aa04b797071bc3fbf27b01e3c647`, job `153735405472`, completed successfully. Raw job log: CPython 3.12.16; frozen cryptography 51.0.1, cffi 2.1.1 and pycparser 3.12; pip check green. **6/6 methods passed, zero skips** (two isolated-resource and four existing distinct-snapshot regressions). The new 200-row lifecycle test asserted different builder/serving PIDs, 4 old custody snapshots, staged v2 overlap, four old denials, one new reference match and cleanup. Two earlier new-workflow runs failed YAML validation before any test job because pip's `=:all:` command was an unquoted YAML scalar; the corrected block commands are now verified.

This proves the finite 200-row regression, NOT 200000-row memory/resource behavior. A subsequent PR commit limits CI triggers to relevant property files and main; check that exact last head before merge. Workflow remains manually gated for large main-only run. No Azure resource or safety margin chosen.
