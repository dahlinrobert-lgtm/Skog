# Managed steady-state failure analysis – 2026-12-15

## Authoritative evidence

- PR [#1504](https://github.com/dahlinrobert-lgtm/Skog/pull/1504) merged as `37e9f45a68aa3cd374e72009162864ee25ab11eb`.
- Manually dispatched [workflow #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49582461379) failed in both matrix jobs, 20,000 rows (job 152677349074) and 200,000 rows (job 152677349737).
- Locked Python 3.12 cryptography dependencies installed and `pip check` passed. The first worker exception in both jobs is `AssertionError: steady-state parity or timeout` at line 61 of the benchmark. Other workers then report `revoke timeout` and the parent `_queue.Empty` after waiting 90 seconds; these are secondary failures.
- PR-head [authenticated-pin CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49411781418) passed its 200-row, four-level smoke and 154 tests. This does **not** establish larger-load correctness.

## Root-cause boundary and correction

The benchmark conflated `result != expected` with a fatal parity mismatch. The existing `GenerationReader.search` intentionally returns `blocked()` and closes its snapshot when a ledger/IO/SQLite integrity boundary fails. Under high concurrency, `BEGIN IMMEDIATE` is held for the complete lookup, and the ledger connection retains its 5-second SQLite timeout. A denial under load could therefore be a correct fail-closed outcome, not data corruption. The first log alone **does not establish which failure caused the denial**. The benchmark's old error hid the observed status and its subsequent waiting workers produced misleading timeout cascades.

The isolated correction:
1. Treat exact expected results as successes.
2. Count exactly shaped `blocked()` as a separate `denied_during_load`, **not** success; stop using the permanently closed reader. Label any such trial `inconclusive_fail_closed_denial`. Report observed `BEGIN IMMEDIATE` lock errors separately rather than assume the cause.
3. Keep all other mismatching results fatal (including changed candidate payload with the same status); unit-test both classes.
4. Keep five blocked responses after signed revoke compulsory for every worker. If a reader was already closed during load, these responses do not prove revocation of a live reader: report `post_commit_live_reader_proof` separately.
5. Propagate worker startup/lookup exceptions to the parent promptly instead of hiding them behind the 90-second drain timeout, and count denied trials in the end marker.

## Validation gates

Run the pinned PR CI: existing 200-row matrix, classification unit tests and short 20k/2-reader smoke. A successful CI run verifies test execution and the fail-closed classification, **not** a successful 24-trial large-load matrix. After merge, manually run the 20k/200k workflow and inspect every `MANAGED_STEADY` line and `trials_with_fail_closed_denials`. Do not infer a production SLA from these synthetics.

If load denials remain, investigate the first failed lookup under controlled reader counts (including measured SQLite lock errors and full SHA workload) and run separate concurrency/revocation experiments. Do not extend SQLite timeout, remove `BEGIN IMMEDIATE`, skip full SHA, change real keys, or adopt a production architecture from this failure alone. No real data, Azure writes or production code changes.

## PR validation evidence (2026-12-15)

[Authenticated pin CI #49584427670](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49584427670) succeeded: 158 unit/security tests; original 200-row 1/2/4/8 smoke completed with zero load denials; added 20,000-row/2-reader/0.25 s smoke had 6 exact successful lookups, 0 pre-revocation denials, 0 observed BEGIN IMMEDIATE lock errors, and all 10 required post-commit denials for still-live readers. The 20k measurement is not a throughput estimate (very short window; only six lookups). [Other three PR checks](https://github.com/dahlinrobert-lgtm/Skog/pull/1508/checks) succeeded: synthetic transport, customer UI and snapshot storage. No 200k PR load was run and the 24-trial manual workload has **not** been re-executed after this fix. After merge, manually run the full workflow and evaluate whether denied events occur.


## Second managed full run – 2026-12-15, run #49588336199

This is **new evidence**, not a rerun of run #1. [Run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49588336199) used the #1511 correction, merge commit `7523eecfb9da0cb57d3c0597aee2314c9e8f6c2d`.

- 20,000 rows, job 152698408481: 12/12 trials emitted `MANAGED_STEADY` and a COMPLETE marker, and the workflow job exited successfully; **9/12 trials had at least one pre-commit fail-closed denial**. The 1-reader control yielded 169–170 successful requests per ~10 s, 0 denials. Multi-reader 2/4/8 had 1/3/7 denied readers per trial respectively; some readers completed zero successful queries. `begin_immediate_lock_errors` equaled 1/3/7, while successful-request P95 was about 59 ms and the successful-path lock P95 was ~0.03 ms. Aggregate success rate near 17/s does not demonstrate multi-reader scalability or fairness. All signed revoke checks after drain were blocked, but for multi-reader trials only the still-active readers counted as live-reader post-revoke proof.
- 200,000 rows, job 152698409087: 1/2/4-reader first-repeat trials emitted results with 16 successful lookups each and ~1.5 successes/s; 2/4-reader levels had 1/3 fail-closed denials and `BEGIN IMMEDIATE` lock errors respectively; observed lock wait P95 around **5008 ms** (a timeout was among few samples). 1-reader had none. 8-reader first-repeat warmup failed in four workers with `AssertionError: warmup parity`; the harness aborted before emitting a valid 8-reader measurement. Full 200k matrix was not completed; **no 200k capacity verdict**.
- Under that abort path, the parent `finally` block incorrectly set `committed` despite never applying signed admin CAS. Other workers then ran their five `post-commit access` checks against a still-active issuer, producing misleading secondary assertion errors. **This is a test harness phase-ordering defect**, not evidence that a correctly committed revoke was bypassed. The true warmup-denial cause is not fully proven from the original warmup logs; 200k preceding trials strongly implicate SQLite writer-lock contention, and no production lock/timeouts should be adjusted on that inference alone.

## Staged follow-up correction

- Introduce a separate `abort` event and `await_gate` that prioritizes abort. On exceptional cleanup, set abort/start/stop to release workers, but **never synthesize `committed`**. Only successful signed administrative CAS can signal `committed`.
- Report an exact warmup `blocked()` as **`warmup fail-closed denial`**, not a parity mismatch. Other mismatches remain hard failures. Return early on abort before postcommit checks.
- Emit a `MANAGED_STEADY_ABORT` record with row count/repetition/reader count and `capacity_verdict=incomplete`; retain nonzero exit so a partial test never appears successful.
- Add deterministic, synthetic regression tests for abort priority, timeout, warmup denial, early exit and no fake revoke. Keep original signature, generation, snapshot hashing, five post-commit denials and SQLite 5-second timeout unchanged.
- Verify PR CI, then rerun the bounded manual workflow after merge to capture the real failed phase without misleading downstream assertions. Further action: investigate lock starvation and one-writer serialisation with independent evidence, then revisit the architecture *without weakening fail-closed guarantees*. Neither national capacity nor production SLA has been demonstrated.

All data synthetic. No Azure operations, customer data, private key provisioning, production runtime changes or automatic alert changes.
