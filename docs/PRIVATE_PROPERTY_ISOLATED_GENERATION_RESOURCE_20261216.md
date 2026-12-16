# Isolated synthetic v2 builder and signed v1 serving resource diagnostic

Date: 2026-12-16. Status: **code staged in PR branch; CI not yet verified**.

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
