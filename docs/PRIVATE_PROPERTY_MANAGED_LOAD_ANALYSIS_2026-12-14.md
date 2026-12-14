# Managed SQLite reader-load analysis — 2026-12-14

## Verified evidence

PR [#1499](https://github.com/dahlinrobert-lgtm/Skog/pull/1499) merged as `a43561a8cc22714f6d1179bb905017768ad737c5`.
[Offline authenticated-pin CI #50](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49408534866), job `152077167172`, passed **149 tests**; all four PR workflow checks succeeded.
The test emits `MANAGED_LOAD` records in the job log with one observation for each reader count:

| Spawn readers | Attempts/s | Request P95 ms | SQLite BEGIN IMMEDIATE wait P95 ms | Signed revoke ms | Successful | Blocked | Post-commit denied | Lock timeouts |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 718.89 | 0.819 | 0.030 | 94.144 | 74 | 6 | 5 | 0 |
| 2 | 1257.62 | 0.770 | 0.016 | 69.955 | 518 | 12 | 10 | 0 |
| 4 | 1318.63 | 0.776 | 0.016 | 10.417 | 2910 | 24 | 20 | 0 |
| 8 | 1129.58 | 2.886 | 1.111 | 11.524 | 676 | 48 | 40 | 0 |

Elapsed observation windows respectively: 0.111, 0.421, 2.225 and 0.641 seconds.
Attempts/s includes successful and blocked requests, **not successful throughput alone**.
The revocation measurement includes waiting for the same `BEGIN IMMEDIATE` lock.
The test's small two-municipality synthetic fixture, startup synchronization and different elapsed windows make this an exploratory single-run diagnostic, **not a capacity estimate, duration-normalized steady-state performance result, SLA or statistical proof**. All post-commit responses must remain denied; pre-commit in-flight authorized reads may finish before the revoke commits.

## Reproducible log evaluation

Save the unmodified Actions job log and run:
`python scripts/summarize_private_property_managed_load.py /path/to/job.log`
The offline evaluator rejects absent/unequal 1,2,4,8 levels, malformed/invalid numbers, lock timeouts, missing post-commit denial and incomplete observations. It reports medians per reader level when multiple complete sets have been collected. It **does not** change the runtime or authenticate a log; trust the GitHub provenance of the saved log separately.

## Planned next experimental boundary — not implemented here

Repeat independently with at least three balanced full 1/2/4/8 matrices and 20k/200k synthetic-row fixtures. Separate warm serving from startup, signed revoke request, drain to commit, post-commit denial, full input/pin checks and memory; report successes/s separate from attempts/s. Fix randomized/interleaved process-count order and an explicitly controlled steady-state window to reduce cache/scheduling bias. Fail closed if revocation ever releases a stale response after commit or a lock timeout produces access. Maintain original snapshots, trusted-state lock serialisation, full byte gates, separate secure key provision/retention, and zero production/Azure/data changes. Do not select lock architecture from one matrix.
