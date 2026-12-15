# Eight-reader admission diagnostic

PR #1513 merged as `28244852974ec0e36920c79ca838087a04338b83`; its CI #49590389826 passed 163 tests and bounded smoke. Full 200k capacity remains unverified.

Compare two independent 200,000-row synthetic jobs with eight readers: concurrent admission versus serial admission (one first lookup at a time, then identical concurrent two-second load). Each warmup emits outcome, elapsed milliseconds, BEGIN IMMEDIATE waits and observed lock errors, including denials. Warmup measurements are cleared before steady measurements. A denial still aborts the trial, with no fabricated commit. Serial admission is a diagnostic control, not a production proposal. No runtime changes, timeout extension, real data or Azure. Elapsed minus lock wait is only residual time, not an isolated hash measurement. One trial per mode cannot establish fairness or capacity. Inspect both jobs even if one fails. Next: isolate hash/admission costs and compare repeated controlled workloads before proposing a lock redesign. PR CI includes a 200-row serial admission smoke; full manual workflow after merge. Shared handover update deferred to avoid concurrent conflicts.


## Verified main-only manual run #1 (2026-12-15)

[Run 49591985267](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49591985267), based on #1515 merge commit `0491cf26123ee80362b7ffc7acb963920df1ba6f`:

- **Serial warmup, job 152711620433: success.** All eight first lookups returned exact expected results; each elapsed about 1,299–1,308 ms; first `BEGIN IMMEDIATE` waited only 0.053–0.076 ms; zero warmup lock errors. Subsequent simultaneous two-second load: 9 successful lookups, 2 fail-closed denied, 2 lock errors; successful-throughput metric 1.69/s **includes drain time** (5.318 s); post-commit denial was 40/40, of which 30 were live-reader proof. This experiment remains capacity-inconclusive despite a successful workflow exit.
- **Concurrent warmup, job 152711620776: failed as expected under lock contention.** Three successful readers were observed at ~1,322/2,519/3,837 ms, a fourth successful reader at ~5,153 ms (3,833 ms lock wait), and four `blocked` warmup reads each had a `BEGIN IMMEDIATE` lock failure at about 5,007–5,009 ms. The harness emitted `MANAGED_STEADY_ABORT` with `capacity_verdict=incomplete`, without synthetic signed-revoke completion. Zero subsequent capacity trials were reported.

**Conclusion supported:** concurrent first-use admission creates SQLite writer-lock contention and can cause fail-closed timeouts. Sequential admission avoids *warmup* timeouts here but does not prevent subsequent load denials. This is not a production-capacity proof; these were two isolated synthetic 200k runs. Five-second timeout and security gates remain unchanged.

## Next bounded experiment: held-lock duration

Read-only test-harness instrumentation of the same ledger `BEGIN IMMEDIATE` path records time from a successfully acquired lock through SQLite connection `close()` (including close overhead); failed lock acquisition is counted only as a wait/error and **never** as a held lock. Print `lock_hold_ms` per warmup and aggregate `lock_hold_p95_ms`, `lock_hold_total_ms` and per-reader holds during steady load, excluding post-revoke lookups. Keep per-reader wait/hold counters separate across warmup and steady phases. This can test the hypothesis that full hash and snapshot validation occupy the protected ledger interval. It **does not** separately attribute time to SHA, I/O, SQLite lookup, or kernel scheduling, nor justify removing the lock. Add deterministic SQLite lock-accounting tests and an existing CI smoke; run the existing 200k/8 concurrent-vs-serial workflow only after verified PR CI and merge. Do not mask fail-closed denial as success or change live-reader revoke ordering.

No real property data, Azure writes, key replacement, new data source or customer publication. Shared `AI_HANDOVER.md` deliberately deferred in this PR to avoid merging a concurrently edited 1.3MB file; the dedicated project report is the bounded change record and follow-up.
