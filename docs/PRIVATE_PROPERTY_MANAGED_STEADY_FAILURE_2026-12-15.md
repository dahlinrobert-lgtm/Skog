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
