# NATURE-SNAPSHOT-RECOVERY D1.2 — synthetic segmented diary receipts and checkpoints

**PASS: disposable local synthetic rehearsal only.** Actual custody, acquisition,
rights/privacy, migration, production storage/customer release remain HOLD.
[#2530](https://github.com/dahlinrobert-lgtm/Skog/pull/2530) verified merged
`264c80bae072066bfcad4257530e7a6d378027c6`; all three main status docs read.
[D1.1](LANSSTYRELSEN_DIARY_DELTA_D1_1_2026-12-27.md) retained.
No source requests, real payloads, private storage, workflow/data changes or costs.

## Scope and implementation

[Module](../scripts/diary_delta_checkpoint_rehearsal.py) and
[tests](../tests/test_diary_delta_checkpoint_rehearsal.py) use distinct fixed
SQLite fixture name and application ID, create-only exclusive local file,
DELETE journal/FULL synchronous, BEGIN IMMEDIATE and atomic append of
receipt, immutable versions, membership, and optional checkpoint.
68 synthetic attempts across 69 calendar days (one absent date), 24 initial
cases across two abstract counties and overlapping query terms; one new case,
absence/reappearance, four quarantines (missing and failed pages, including
before baseline). No actual diary fields or person data. B3 token model
cannot express the 1,000-case rich D1.1 cohort; this is a distinct 24-case
fixture, not a measured real distribution or D1.1 scale extrapolation.

Reuse unchanged B3 `assess` and B ledger/reducer, B4 `_pack/_unpack` exact
canonical evidence codec. B4 durable fixture is capped at 32 receipts; D1.2
does not extend/bypass that API, instead experiments in distinct disposable
storage with cap 72. Valid B3 quarantine retained separately, no revision or
state advance; only BASELINE/OBSERVED admitted. Before each append full
audit replays B3, validates stored exact raw observation/plan/page receipts,
membership row refs, deduped version dictionary, and all expected checkpoint
contents from independently replayed B state. Enforce chronology and expected
revision for new entries. Exact retry compares original canonical receipt;
different same run ID refused. Independently generated fixture pin list
compared at each append and final audit, not independently authenticated
provider evidence. Complete observation, exact page bytes + pins retained
compressed in separate evidence BLOB; derived membership contains observation
and page query/ordinal references, not authority to replace raw evidence.
Checkpoint stores projection (baseline/revision/state/transitions), no
pruning. Full projection and last-checkpoint+tail replay match independently
verified B state and transition history; replay is measured only **after**
full B3 audit in same read transaction, not unaudited fast restore. No
external durable anchor, hostile database/gzip parser, hard decompression,
memory, time or physical storage bounds, power-loss, multi-host or production
qualification. DB size check is before open only, not a quota. Trusted disposable
fixture paths and generated inputs only.

## Actual local results

Python 3.12.16; 12 new tests + 83 regression (14 D1.1, 69 B/B2/B3/B4)
= **95/95**; compileall PASS. 6 actual spawned-process exits with SQLite
reopen: four around a would-be checkpoint (after receipt, after versions,
before/after commit), two around quarantine (before/after commit).
Before commit old verified prefix recovered and exact append allowed; after
commit complete receipt retained and exact retry REPLAY. Tests also cover
quarantine before baseline/no initial transitions; absence no removal;
invalid B3 page, conflicting/stale run, rehashed divergent checkpoint,
altered membership/version, missing external prefix, create-only/distinct
format. These are local process exits, not power-loss proof. No hosted CI
claim; no original B3/B4 code changed.

```sh
python -m unittest tests.test_diary_delta_checkpoint_rehearsal -v
python -m unittest tests.test_diary_delta_storage_rehearsal tests.test_nature_snapshot_continuity_rehearsal tests.test_nature_snapshot_durable_rehearsal tests.test_nature_snapshot_coverage_rehearsal tests.test_nature_snapshot_admission_rehearsal -q
python -m scripts.diary_delta_checkpoint_rehearsal
```

| Observed | Every 7 admitted | Every 30 admitted |
|---|---:|---:|
| Attempts / admitted / quarantine | 68 / 64 / 4 | 68 / 64 / 4 |
| Current cases / transitions | 25 / 27 | 25 / 27 |
| Checkpoints / remaining attempted receipts | 9 / 1 | 2 / 4 |
| SQLite file bytes at end | 315392 | 315392 |
| Inserted BLOB payload bytes (sum) | 164174 | 161790 |
| Peak observed rollback-journal bytes (before commit sample) | 25136 | 21032 |
| Total appends incl. prefix audits, s | 1.722 | 1.562 |
| Final full B3 audit, ms (one measurement) | 42.963 | 47.322 |
| Full projection replay, median of 5 ms | 10.412 | 10.53 |
| Last checkpoint + tail projection, median of 5 ms | 0.218 | 0.682 |

Identical final projection SHA-256 `a0ca399da71f34e1a241496aebaa0a6f6fb614162e9f5d1a10608abdf2f7a465`. No initial
transitions or inferred removal. Timings are local warm synthetic samples,
not comparable end-to-end cold restore SLA or statistically robust result.
Application payload sum counts actual BLOB arguments inserted into SQLite
(excludes integer/text metadata, SQLite internal writes); actual file length
and sampled rollback journal are measured, not filesystem cumulative
physical writes, write amplification or billed size.

Same length-framed evidence+membership stream (4-byte size prefix per BLOB)
for both checkpoint strategies, excluding version/checkpoint tables:
1019596 raw bytes, 160427 gzip level 6
per frame (sum), 44864 whole-stream gzip. Exact decompression
parity. This is illustrative codec comparison; actual database uses per-BLOB
gzip without framing, SQLite metadata overhead, all versions/checkpoints.
Whole-stream compression cannot alone supply independent arbitrary segment
reads. Independent decompressibility is not complete state recoverability
without referenced versions and verified prefix. No archive compaction or
retention/deletion implemented. More frequent checkpoints cost more inserted
BLOB bytes but same final SQLite page allocation in this small fixture;
7 interval has shorter tail and faster projection-only replay in this
particular end position. Do not select production interval or extrapolate
to the historical 702 MB Git logical size. Need realistic distribution and
hard-bound qualification before migration.

Source SHA-256 `a4803f2f0c3ca762ded14621779138b41e22b2d9015dc83dd0e18941e4a145e1`;
tests `d8d8fc4de09bb6add65ffa8539cd79f4f6095137146fd4bb852be73c70cee112`.
All ten pinned D1.1/B/B2/B3/B4 code/test files matched Git blob IDs on main.

## Next order

1. **D2.1 (next):** offline synthetic title taxonomy precision and abstention
   for existing naturvårdsbränning/vattenverksamhet plus proposed terms
   from C1c.0. Distinguish title hit from confirmed action, broad
   vattenverksamhet from explicit nature-restoration; positive/negative/
   ambiguous cases, Swedish forms/negation, overlapping tags, no actual
   queries, no live expansion or classification claim.
2. **D2.2:** documentary source-method and incremental semantics review;
   only accepted route, reliable modified-time filter, overlap/watermark
   and complete reconciliation; actual requests separately gated.
3. D1.3 conditional later capacity/retention evaluation with realistic
   synthetic distributions, bounded parsing/replay, segmented restore/
   compaction with independent anchors and no original deletion; no
   production schema selected. C1c.1/2 original custody HOLD until separate
   rights/method/privacy/owner/transport grant; C1b optional original ZIP
   quarantine separate, expiry not rechecked; C1d and DERIVATIVE/RELEASE HOLD.

Preflight: #2530 exact merge, 23 older open PR file sets reviewed; central
overlaps REVIEW (#1072 source policy, #1073 data PR untouched), no active
D1.2-specific overlap. Additive central handover, preserve entire main;
source/data overview unchanged because source status/production unchanged.
No auto-merge.

Publication reconciliation: #2531 merged while #2532 was open; main advanced to
`16f84a7c4f9630123853855b07878d973865e99a` with infrastructure plan, handover and new synthetic GeoJSON
module/tests. Fresh main three-doc preflight and compare: both handover
variants preserved complete prior main, so prepend only D1.2 addition to
complete new main. Preserve all unrelated infrastructure changes and D1.2
code/test blobs exactly. Merge current main into the PR branch without
updating main or rewriting branch history. Earlier local test results stand;
no claim of new test run in this reconciliation.
