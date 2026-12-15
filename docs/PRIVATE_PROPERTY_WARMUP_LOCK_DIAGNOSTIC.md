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


## Verified main-only manual run #2 – ledger lock hold (2026-12-15)

PR [#1516](https://github.com/dahlinrobert-lgtm/Skog/pull/1516) merged as `060ab56dcd8c7fad5ffa2224539e3bb4b6e10b18`. [Run #49593560546](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49593560546) used that merge commit:

- **Concurrent warmup (job 152717300672): failed correctly.** Five exact-match first queries had ledger lock holds ~1,072–1,098 ms. Their observed lock waits included ~0, 1,031, 2,138, 3,233 and 4,334 ms. Three other workers received `blocked()` after their SQLite `BEGIN IMMEDIATE` attempts waited ~5,005–5,010 ms; no lock hold was counted for failed acquisitions. The harness emitted `MANAGED_STEADY_ABORT` with `incomplete`. No signed revoke commit was fabricated.
- **Serial warmup (job 152717301865): workflow success, capacity inconclusive.** 8/8 first queries returned exact results. Per-reader lock-hold durations were ~1,777–1,798 ms and acquire waits ~0.076–0.082 ms. The subsequently concurrent two-second load plus drain yielded seven successful reads and three fail-closed denials (three `BEGIN IMMEDIATE` lock errors). Measured p95 successful-path lock hold was ~749 ms, total observed locked time ~5,237 ms; some workers had zero successful requests. All 40 post-commit calls blocked, but only 25 were from still-active readers. Reported 1.276 successful reads/s includes drain (5.486 s) and **is not production throughput**.
- Differences between independent CI workers and small samples do not imply that serial warmup changes disk/SHA performance. They show full protected lookup time occupies the exclusive SQLite ledger transaction. The cost of **SHA alone** is not yet isolated.

## Next bounded experiment: full-byte digest cost decomposition

Stage a synthetic, read-only timing wrapper for the **existing** `scripts.private_property_reusable_snapshot_probe.digest`, without modifying that source module or its result. It calls the original full-byte digest every time and re-raises all exceptions. Aggregate only elapsed milliseconds, attempt counts and error counts in three safe categories: source SQLite, separately verified private snapshot, and metadata files (plus `other`); never log paths, source bytes, coordinates or property labels. Measure warmup separately from steady load; do not include post-commit calls. Correlate category totals with ledger lock holds. This **cannot** attribute time to disk I/O versus CPU hashing or to SQLite integrity_check/census, so the residual is not a trusted timing of a single step.

The pinned PR CI should run the classification, existing crypto/snapshot tests, hash-wrapper unit tests and short synthetic single-reader smoke. A separate *manual*, main-only `Private property digest cost diagnostic` workflow compares two independent 200,000-row/2-second experiments: one reader and eight readers with serial first-use admission. Both preserve signed CAS revoke, existing 5-second SQLite timeout, exact search parity, full hash/integrity/census validations and fail-closed denials. A job that completes with denied readers remains `capacity_verdict=inconclusive` despite GitHub success; no performance SLA or production architectural change is authorized by these experiments.

Shared `docs/AI_HANDOVER.md` deliberately excluded from the diagnostic PR because parallel work repeatedly caused unresolved merges. Update it in a separate, carefully rebased documentation change after the diagnostic code merges, preserving all other workstreams. No real data, Azure writes or customer publication.


## Verified main-only manual run #3 – digest decomposition (2026-12-15)

PR [#1518](https://github.com/dahlinrobert-lgtm/Skog/pull/1518) merged as `af89bcad7cc4eaa1e8b29c3a33414617230d9fce`. [GitHub Actions run 49594833883](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49594833883) completed successfully in both independent jobs with original hash validation, original ledger locking and signed revoke:

| Observation, 200,000 synthetic rows | Solo (job 152721861337) | Eight serial warmups (job 152721862171) |
|---|---:|---:|
| First-use admission matched | 1/1 | 8/8 |
| Successful steady lookups | 4 | 9 |
| Fail-closed steady denials | 0 | 2 (both BEGIN IMMEDIATE timeouts) |
| Total steady lock holds | 2,643.813 ms | 5,236.691 ms |
| Total steady digest time | 2,637.847 ms | 5,222.341 ms |
| Metadata digest time | 581.514 ms | 1,165.926 ms |
| Private snapshot digest time | 1,003.974 ms | 2,011.685 ms |
| Source selective SQLite digest time | 1,052.359 ms | 2,044.730 ms |
| First-use lock hold | 1,630.904 ms | about 1,298–1,322 ms each |
| Signed revoke postcommit denial | 5/5 live-reader | 40/40, 30 live-reader proofs |

Measured digest totals divided by observed held-lock totals are approximately **99.8% (solo)** and **99.7% (eight-reader)**. These are aggregate durations rounded from observed job metrics; they support the narrow causal finding that repeated full-byte hash checks happen *inside* the exclusive ledger transaction and dominate its measured hold time. The wrapper measures synchronous call durations, not independent CPU time, and cannot separate page-cache effects, I/O or kernel scheduling. This must not be interpreted as a full performance-model or national-data SLA.

The solo result was `capacity_verdict=diagnostic_only`, not a production approval. Eight-reader job emitted `capacity_verdict=inconclusive` despite GitHub success: 2 readers timed out after ~5 seconds, and all their postcommit denies were from readers already closed; 30/40 are live-reader post-revoke proofs. No parity mismatch, data access after correctly signed commit, snapshot integrity relaxation or lost original data was reported.

### Architectural boundary, not yet a change decision

The existing trusted-reader model uses `GenerationReader.search` to acquire `BEGIN IMMEDIATE`, validates fingerprint, rotation floor and current pinned generation, then calls `ReusableSnapshot.search` *before releasing the ledger lock*. That inner call hashes the active pointer, manifest, catalog, source SQLite and private snapshot at least twice per warm lookup. The synchronized lock prevents a cooperating administrative revoke from committing while an admitted reader is still serving, which is an important verified safety property. Moving full-byte digests outside this critical section **could change authorization and revocation ordering**, particularly when the issuer is revoked while a read is in flight. Do not move hashing, cache verification across requests, lower admission checks, change read isolation or increase the 5-second timeout based solely on these measurements.

**Next concrete work:** Create a separate synthetic and deterministic *revoke-versus-hash scheduling* experiment; keep existing runtime code intact. It must model both read-first and revoke-first interleavings with a paused digest and prove fail-closed postcommit behavior, no premature return, full digest parity and no bypass in the presence of injected hash failures. Compare future architectural variants only after this boundary is tested, then repeat realistic concurrency benchmarks with explicit per-reader fairness. Trusted ledger rollback and same-identity hostile publisher assumptions remain unresolved. Keep separate the technical ability to read fastighetsdata and any customer/commercial entitlement.

No real property data, Azure writes, customer publication or automatic alerts were triggered by this run. The large shared AI handover file is handled separately after code/diagnostic decisions to avoid recurrent concurrent PR conflicts.
