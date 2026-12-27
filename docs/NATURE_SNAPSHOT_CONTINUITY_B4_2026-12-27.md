# NATURE-SNAPSHOT-CONTINUITY-B4 — disposable durable coverage admission

Status: **PASS in bounded local synthetic fixtures. Live coverage, full historical
custody/replay, provider rights, production storage and release remain HOLD.**
[#2519](https://github.com/dahlinrobert-lgtm/Skog/pull/2519) verified merged
`2ed122c59d3605013a5ba557b1bec994c4eb55b6`.
[B3](NATURE_SNAPSHOT_CONTINUITY_B3_2026-12-27.md) and all six B/B2/B3 source/test
Git blobs unchanged and local Git hashes matched main. No new source or archive
requests, original ZIP/diary files, production workflow/data/permissions or costs.

## Design

[New disposable admission](../scripts/nature_snapshot_admission_rehearsal.py)
and [tests](../tests/test_nature_snapshot_admission_rehearsal.py); B/B2/B3
unchanged. One distinct fixed SQLite filename and application/version marker,
exclusive create in an absolute trusted disposable directory; old B2 API cannot
open it, and B4 cannot adopt old B2 format even if renamed. No migration or
production storage decision. SQLite DELETE journal, FULL synchronous and a
five-second busy timeout. Trusted local processes/files only; not a sandbox,
authentication, malicious SQL/database defense or tamper-resistant custody.

- In one BEGIN IMMEDIATE transaction, read/rebuild entire evidence journal and
  compare revision, baseline, state and transitions. Run B3 against the current
  immutable B ledger. Only COMPLETE_SYNTHETIC with BASELINE/OBSERVED may update
  state/events. No B2 commit call. Complete receipt, state, transitions and
  meta (conditional seq/revision update) commit together after replay check.
- Receipt contains canonical plan bytes, exact plan pin, intent fields, exact
  observation bytes, full page digest+raw bytes set (canonical sorted, independent
  of arrival order), original run/time, disposition and SHA-256 of canonical
  packed payload. Same logical observation with different exact page bytes is
  not a replay. Duplicate run accepted only as exact complete receipt replay;
  changed evidence is HOLD, never overwrite. Receipt integrity is local
  consistency, not independent signer/provider authentication.
- Well-formed QUARANTINE_COVERAGE/QUARANTINE_COUNTS consumes a journal sequence
  and run ID but not B revision, baseline or state/event changes. A later new
  run can use the unchanged B revision; both paths enforce expected B revision
  and chronological admission across all accepted/quarantined runs. A
  quarantined run cannot silently become complete. Invalid evidence is refused
  without persistence; exact retry of accepted quarantine is REPLAY.
- Rebuild reconstructs every stored plan, page and observation from exact
  canonical bytes and reruns the same B3 and B logic, including quarantine and
  ordering. Recomputed payload digest alone does not bypass B3. Any divergent
  receipt/materialized state causes IntegrityHold, no auto-repair. A coordinated
  rewrite or rollback to a fully consistent older DB is not independently
  detectable; no WORM, external anchor, recovery backup or hostile file parser.
- 32 receipts; 5 MiB packed receipt, 16 MiB aggregate journal and 32 MiB
  pre-open DB bound. Length checks before journal payload reads, bounded
  materialization row reads; these are synthetic local bounds, not hard
  storage or memory quotas. B3 32 pages still cannot cover 21 counties × two
  queries; real search windows and stable identity/coverage semantics unproven.

## Verified locally

Python 3.12.16 / SQLite 3.55.0; 69/69 distinct test methods (19 B + 12 B2 +
21 B3 + 17 B4). No hosted CI claim. Final suite command:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_nature_snapshot_*rehearsal.py' -q
```

| Case | Observed |
|---|---|
| Baseline then complete project change | Exact plan/intent/observation/page receipt recovered, no initial events, update and removed_from_source |
| Quarantine before/after baseline and count mismatch | Exact evidence stays in journal; ledger revision/state/events unchanged |
| Exact retry, page reorder, changed page bytes, quarantine promotion | Replay only for identical canonical evidence; different evidence HOLD |
| Stale or late quarantined run, malformed digest, wrong plan, duplicate page | HOLD, no new receipt |
| B2 API against B4 name/renamed DB, B4 against renamed B2, missing evidence arguments | Refused; no bypass via legacy entry point |
| Search-window absence | No diary removal |
| Seven journal/materialization corruption mutations plus rehashed incomplete coverage | Read and commit HOLD, no auto-repair |
| Receipt count and aggregate byte boundary (small patched limits) | HOLD, no pruning |
| Six process exits for complete admissions, three for quarantine | Before commit old snapshot recovered; after commit exact replay, no duplicate |
| Three independent competing writer pairs (complete distinct/identical, quarantine identical) | Actual SQLITE_BUSY from competing writer probe; reader sees old state; OBSERVED/HOLD_STALE_REVISION or REPLAY; quarantine exactly once |

Process exits use actual independent spawned Python processes and os._exit;
not machine power loss, physical disk failure, network share or multi-host
validation. Local steady-state throughput and production schema not qualified.

Source SHA-256 `15866b0a155c8ec8c7826d934f90262df4d0ab76714d29b2c96ee6caf84d5e6c`.
Tests SHA-256 `e49d63d46bb4e58c04e550132e42b30ec288ec7f1578a6d80a20bc1ca837802c`.

## Next order

1. **RECOVERY-C0 (next, offline metadata-only planning):** reconcile the existing
   historical census and exact retained report pins; preregister a full-snapshot
   custody/identity test with explicit per-object source, original ZIP vs report,
   expected historical run/time/digest, diary privacy/rights, missing-date
   handling and bounded STOP criteria. Distinguish original ZIP mismatch from
   #2513's 27 report-only copies. No new source or private archive access in C0.
   Define the real county/query/time-window coverage and capacity qualification
   before any production admission.
2. **RECOVERY-C1:** separately authorize narrowly scoped real historical
   archive custody/replay only after rights/method/privacy/identity checks and
   approved storage/transport. No existing data PR merge authorized; absent
   or expired data remain unknown.
3. **DERIVATIVE-C / RELEASE-D:** source binding and completeness through
   geocoding/timeline, interpretation abstention, customer and deployment gate.

Preflight: #2519 verified merged; all 24 observed open PR file lists inspected.
Active #2520 overlaps AI_HANDOVER.md. Following prior conflict policy, stage
only this standalone checkpoint and two new files; defer central
AI_HANDOVER/SOURCE_STATUS/DATA_OVERVIEW integration to a fresh preflight after
#2520 terminal. No active B4-specific target overlap observed.
