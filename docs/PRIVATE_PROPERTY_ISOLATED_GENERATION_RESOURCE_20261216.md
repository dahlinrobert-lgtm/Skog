# Isolated synthetic v2 builder and signed v1 serving resource diagnostic

Date: 2026-12-16. Status: **PR #1569 merged; owner-confirmed isolated 200k run #49890967351 verified successful; finite process checkpoint diagnostic only**.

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

## Reconciled PR head CI verification

[Run #49887073386](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49887073386), job `153737778476`, exact merged-main-into-PR head `2f3abf88bccf955a20963158c8f6a4a6d8d5c9c9`: **6/6 methods passed, no skips**; frozen dependency lock, offline wheel install and pip check all passed. PR #1569 is now mergeable after incorporating the separately merged F03 main handover. This remains a 200-row diagnostic, not a 200k or Azure capacity measurement.


## Verified owner-confirmed isolated 200k run #1 (2026-12-16)

[Workflow run #49890967351](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49890967351), job `153751574395`, completed **success** on main with the explicit synthetic confirmation; exact raw job log was inspected. Frozen-crypto audit/download/offline install/pip check and six existing 200-row regression tests succeeded (zero failures/skips), followed by successful `--rows 200000` execution. Final marker: `ISOLATED_GENERATION_COMPLETE` with `rows=200000`, `readers=4`, `builder_isolated=true`, `distinct=true`, `old_denials=4`, `workspace_cleaned=true`, `verdict=finite_synthetic_diagnostic_only`. It also verified one signed v2 reference match, old v1 original retained and incomplete/faulted activation rejected. The four signed readers are **objects within one serving OS process**, not four processes.

The raw `ISOLATED_GENERATION` JSON records **different PIDs** builder 2510 and serving 2513, with finite process-local checkpoints (MiB below = 2^20 bytes):

| Observation | Builder PID 2510 | Serving PID 2513 |
| --- | ---: | ---: |
| Cumulative peak VmHWM at last checkpoint | 1359.0 MiB | 569.5 MiB |
| Last checkpoint VmRSS | 893.7 MiB (`builder_activated`) | 271.1 MiB (`temporary_cleaned`) |
| Cumulative user CPU by last checkpoint | 19.967 s | 18.159 s |
| Cumulative system CPU by last checkpoint | 2.665 s | 2.860 s |
| Local elapsed clock by last checkpoint | 32.219 s | 43.727 s |

These are **independent per-process cumulative peaks**, not simultaneous RAM measurements. Do not add peaks to obtain a measured container maximum. At `builder_staged`, builder RSS was 859.5 MiB (HWM 1298.9 MiB), and serving RSS was 40.9 MiB (HWM 42.7 MiB); even those phase labels are not a synchronized sample. Host cgroup `memory.current` sampled between about 3.13 and 4.46 billion bytes, but the code explicitly marks `cgroup_scope=not_attributed_to_trial`; it includes unrelated runner resources/page cache and must **not** be reported as trial RSS or an Azure limit. Host: Linux/Python 3.12.16; four logical/affinity CPUs; cgroup limits reported `max`. This is a finite generated-fixture run, no sustained load, production SLA, pricing or cloud instance recommendation.

Filesystem checkpoint evidence: at `old_admitted`, four signed private v1 copies had 697,073,664 logical bytes; at `builder_staged` old v1 275,338,030 bytes, v2 277,863,773 bytes and private copies 697,073,664 bytes coexisted. The measured **whole synthetic root tree** at staged overlap was 1,250,306,429 logical bytes and 1,250,361,344 allocated file bytes; this root count **already includes** source, custody and workspace and must not be added to them again. Temporary private copies were gone by `old_denied` and the final trial workspace was removed; both original generation trees remained during checks. These are finite censuses, **not an observed continuous filesystem peak** or a guarantee of actual disk provisioning including page cache, filesystem metadata, snapshots or margins.

**Consequence and next engineering gate:** keep original signature/ledger/SHA/CAS/deadline, generation integrity and cleanup policy unchanged. Add a separately gated, synthetic-only **timestamp-aligned cross-process sampler** recording simultaneously live builder/serving RSS (and the coordinator where attributable), cgroup memory where scope can be established, and high-water allocated filesystem tree over bounded intervals. Test sampler failure, sampling gaps, PID reuse/exit, incomplete observations, cleanup and absence of false resource claims, first at 200 rows. A 200k repeat must require a *new* explicit main-only owner confirmation. Only after comparing synchronized samples and known overhead should Azure scenarios be considered. Do not change Azure, production, real property data or customer publication based on this run. Source-status and data-overview files are unchanged: no source inventory, permissions or rights were modified.


## Proposed synchronized sampler gate (2026-12-16, PR staging — CI not yet verified)

The new test-only Linux monitor uses an independently spawned observer process and captures each pair of builder/serving PID + Linux process-start ticks. A bounded sequential same-interval measurement reads both process VmRSS and one **whole synthetic root** allocated-byte census (includes original versions, private copies and workspaces, never sum the components again). It validates identity both before and after each sample, requiring distinct live processes. Pair duration <=250 ms, subsequent sample gap <=500 ms, strictly ordered timestamps and at least two valid observations. Gaps, missing RSS, invalid unit, PID exit/reuse, malformed disk entries and missing monitor output **fail closed**. No extrapolation, silent interpolation, cgroup attribution or Azure capacity claim.

The reported maximum combined RSS is the largest **sum of two RSS readings within the same bounded sequential measurement window**, not simultaneous atomic acquisition and not combined lifetime HWM. The allocated disk maximum is the largest sampled whole-root census, not a continuous peak. Monitoring starts only after both workers advertise their identities (not process startup); after either exits, no further valid sample can be claimed. Filesystem census is vulnerable to concurrent mutation and reports only a best-effort observational lower bound, not an atomic filesystem snapshot or complete capacity envelope. The coordinator and monitor RSS, kernel overhead, page cache, and cgroup host load are not attributed to the pair. Synthetic-only evidence, no production security/reader/publisher policy modified.

Dedicated negative regression tests cover missing and single samples, malformed/negative RSS, missing process status, PID reuse/exit during measurement, excessive sample duration, reordering/gaps, disk errors and symlinks, plus a case where summing independent per-process peaks would invent an inflated combined maximum. CI executes the new tests and existing isolated/distinct 200-row regressions. **No CI success or measured 200-row synchronized result is claimed until inspecting the exact GitHub Action run.** The 200,000-row workflow remains manually dispatched from main with explicit false-by-default confirmation; merging alone does not authorize or start the larger run. Review CI and tests before merge and record exact run evidence in this document and AI_HANDOVER afterward.
