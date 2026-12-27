# NATURE-SNAPSHOT-CONTINUITY-B2 — disposable durable transaction rehearsal

Status: **PASS in bounded disposable local synthetic SQLite fixtures; production
storage selection, live acquisition, actual completeness and release remain HOLD.**
Follows [#2516](https://github.com/dahlinrobert-lgtm/Skog/pull/2516), merged
`55a54f5f7fd70ce32082a88e1712de432f2e5fdd`, and the
[B rehearsal](NATURE_SNAPSHOT_CONTINUITY_B_2026-12-27.md).
Existing B source/test hashes unchanged; #2513 report-only custody, original
ZIP mismatch, rights/method/privacy and missing historical days unchanged.

## Synthetic design and boundary

- [Disposable SQLite adapter](../scripts/nature_snapshot_durable_rehearsal.py)
  over the unchanged synthetic B reducer; [tests](../tests/test_nature_snapshot_durable_rehearsal.py).
  Chosen locally available stdlib SQLite as a rehearsal substrate, **not** a
  production architecture/storage decision. No CLI, collector wiring,
  workflow/config changes, real GIS/diary files, data PR merge, source calls,
  private Drive access, permissions or cost changes.
- Fixed synthetic fixture filename, exclusive creation in caller-owned
  disposable directory, explicit application/version marker, existing read/write
  mode (no implicit create), DELETE journal and FULL synchronous on connection,
  foreign keys on, five-second SQLite busy timeout. Trusted local test paths
  and processes only; not a sandbox, shared/network-filesystem qualification,
  tamper-resistant custody, hard disk quota or hostile database parser.
  128-receipt / pre-open 16 MiB fixture limits are rehearsal limits; capacity
  exhaustion is HOLD, never pruning. B's 64 KiB / 256-record bounds retained.
- One BEGIN IMMEDIATE transaction reads and validates the current journal/
  materialized state. Exact immutable receipt/raw bytes, state rows, transition
  rows and conditional revision update are committed together; replay/hold
  outcomes roll back without mutation. Rebuild uses B from exact stored receipts
  and compares the materialized revision, baseline, state and transitions.
  Mismatch raises IntegrityHold (no automatic repair); coordinated modification
  of journal and materializations is not cryptographically prevented.
- New record identity/time/digest checks, first baseline no alert, project
  incomplete/empty quarantine and diary absence policy still delegated to B.
  Synthetic completeness remains a declaration, not actual source coverage.
  No missing days filled, no inference of actual cancellation/physical change.

## Observed local results

Python 3.12.16 / SQLite 3.55.0, disposable directories and actual independent
Python spawn processes. Final 31/31 tests (19 existing B, 12 new B2) passed
three consecutive full local runs (93 successful test-method executions,
31 distinct methods). One intermediate test harness variable-name error was
fixed before these final runs; no unresolved failure. Existing B pins:
source `272eb965349a232ce8ac936f1a82eae4e4a862e00e268920301efbf86e3b7a0e`,
test `1c351341a7f46eeb95bec553c091d2144434b19ee3e58be4bfc5b9ae7e835586`.
New source SHA-256
`d817cefff7420395b592954a602ffb4b962424f6be5f10bedffef819fdef1538`;
new test SHA-256
`3846d8d6096234d7610176fd11d8d515a7c6e249595634de6466047bbdbdf510`.

| Case | Observed result |
|---|---|
| 25 equivalent complete follow-ups plus initial baseline, reopening DB | 26 persisted observations; 17 transitions exactly once, baseline no events |
| Partial observation and later read | Quarantine receipt advances revision; state/events unchanged |
| Diary search absence and later read | No removal |
| Injected exception after transitions, before commit | Entire transaction rolled back |
| Abrupt process exit before receipt, after receipt, after state, after transitions, before commit (5 distinct points) | Old state/journal/events recovered; exact intent then accepted once |
| Abrupt process exit after commit before acknowledgement | New state recovered; exact retry REPLAY, no duplicate |
| Two independent same-revision writers with different receipts | First holds lock; second's zero-wait diagnostic observes SQLITE_BUSY; reader still sees old state; first OBSERVED, second HOLD_STALE_REVISION |
| Two independent writers with identical receipt | One OBSERVED, one REPLAY |
| Five isolated journal/materialization corruption mutations | Rebuild and commit both hold; no repair |
| Existing file, wrong format/source/path and capacity bound | Refuse overwrite/invalid format/source/path; hold at bound without pruning |

Abrupt exits are actual child process exits (not machine power loss). Injected
write failure is a synthetic exception, not physical disk-full/IO failure.
Lock/SERIAL behavior is constrained to this local SQLite configuration;
no Windows, cloud blob, network share, cross-host, actual production process,
or performance/scale verdict. No hosted CI result asserted. Reproduction:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_nature_snapshot_*rehearsal.py' -v
```

## Updated order

1. **CONTINUITY-B3 (next, synthetic-only):** bind exact acquisition intent and
   source-specific coverage receipts to canonical observations: project layer
   expected count and stable IDs, diary county/query/page completeness and
   search-window semantics, failed/partial data immutable custody and
   quarantine, report identity/digest mismatch. Missing, stale, mixed or
   inconsistent evidence must block complete/alert/removal eligibility.
   Review proposed durable deployment architecture separately; SQLite here
   is only a disposable test substrate.
2. **RECOVERY-C:** separate owner approval and rights/method/privacy scope for
   complete historical snapshot/history custody and exact replay; investigate
   A2 archive identity mismatch independently. 27 report-only copies
   secured, no full snapshot or diary artefact recovery claim.
3. **DERIVATIVE-C / RELEASE-D:** source binding and completeness through
   geocoding/timeline, interpretation abstention, customer/deployment gate.

Preflight base #2516 merge above, 24 open PR file lists inspected, no
new-source/test/doc target overlap. Active #2515 overlaps the central
handover; do not stage central changes in this PR while it is open. The
standalone checkpoint records the next step; integrate it into central
handover/status/overview with a fresh conflict check after #2515 terminal.
