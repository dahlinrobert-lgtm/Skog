# NATURE-SNAPSHOT-CONTINUITY-B3 — source-specific synthetic coverage gate

Status: **PASS in bounded local synthetic coverage fixtures; durable admission,
actual source completeness, historical recovery, rights and release remain HOLD.**
Follows [#2517](https://github.com/dahlinrobert-lgtm/Skog/pull/2517), verified
merged at `bda3a2f47f1f00b23db2a3ee6d7f1875538d8545`, and the
[B2 checkpoint](NATURE_SNAPSHOT_CONTINUITY_B2_2026-12-27.md). #2518 subsequently
merged; B and B2 source blobs are unchanged on that base.

## Contract and scope

[Pure gate](../scripts/nature_snapshot_coverage_rehearsal.py) and
[tests](../tests/test_nature_snapshot_coverage_rehearsal.py) use artificial rows,
not actual Life2Taiga/diary payloads. B/B2 code unchanged. No source requests,
private archive access, workflow/configuration, production writes, permission or
cost changes. No collection client, storage choice or customer release.

- Independently pinned synthetic plan binds source, run, UTC observation time,
  expected revision, county/query axes, exact Cartesian units and expected page,
  per-unit and union counts. Every page binds its exact raw SHA-256, observation
  digest and plan digest. Dates, JSON keys, integer/boolean types and field sets
  are strict; page ordering is immaterial, identity is not.
- Synthetic project layer requires a single nonempty expected scope; exact
  per-unit page and count agreement and observed stable-ID/value equality.
  Diary fixtures require all planned county/query units and page identities,
  even where expected count is zero. Identical overlap across queries in the same
  county deduplicates; duplicates inside a unit, inconsistent payloads or
  cross-county identity collisions are rejected. B's diary absence semantics
  still cannot establish removal; project removal is only removed_from_source.
- A missing middle page is not cured by a terminal response. Failed requests,
  incomplete declarations or absent identities quarantine even if some data is
  valid. Count mismatch quarantines; conflicting, malformed or unbound evidence
  is HOLD. No reducer invocation for these cases, no baseline/events/removal.
  Exact supplied bytes of well-formed incomplete evidence are returned in memory,
  not durably stored; malformed input is refused without retained raw bytes.
- Complete and consistent evidence only reaches B's pure reducer; B still
  enforces exact replay, stale revision, baseline and time checks. Result
  COMPLETE_SYNTHETIC means internal agreement with caller-provided fixture pins,
  not authenticated authority, independently verified provider totals, actual
  query windows or coverage, or acquisition permission.
- 32 pages, 64 KiB per page/observation, 256 unique rows are artificial limits;
  the current 21-county × two-query diary scope alone exceeds 32 units. Actual
  scope, paging, identity and time-window semantics need separate qualification.
  B2 can still be invoked directly: B3 does not protect its durable entry point
  and no atomic coverage/evidence receipt is persisted.

## Verification

Python 3.12.16; final local suite 52/52 (19 existing B, 12 existing B2, 21 new
B3 distinct methods). Hosted CI not assessed. Command:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -p 'test_nature_snapshot_*rehearsal.py' -q
```

| Case | Result |
|---|---|
| Fully covered project baseline / one later removal | Baseline has no events; later source-only removal |
| Missing / failed / declared-incomplete pages | Quarantine; existing state untouched |
| Counts disagree or page union does not equal observation | Quarantine counts or HOLD; no complete transition |
| Diary county/query matrix, identical query overlap, empty query | Exact coverage accepted; absent records never cause removal |
| Missing unit or middle page, wrong terminal or page count | Quarantine or HOLD; terminal alone insufficient |
| Duplicate, conflicting, cross-county, mixed identity and digest | HOLD |
| Invalid shape/types/date/JSON/size, page reorder, replay and stale revision | Strict refusal or preserved B semantics |

SHA-256 source:
`ebee7105618ec56b1fccbc70e1dc7a0238e97a91eca8b495e68c4f0eb9a731ba`.
SHA-256 test:
`c13f54aa64e5cb3406780ab6542acd05ab9b64dc8e171a70a5d379b9e0cc9dd1`.

## Updated development order

1. **CONTINUITY-B4 (next, synthetic-only):** bind exact coverage receipts (plan,
   intent, observation and pages) to a single disposable durable admission path;
   prevent bypass, persist valid incomplete evidence separately without state or
   event changes, verify replay identity and reconstruction, transaction/crash
   and concurrent writer boundaries. Define bounded handling for invalid evidence
   before persistence; do not treat rejected bytes as authoritative.
2. **RECOVERY-C:** separately authorize real historical snapshot and diary
   custody/replay, resolve original ZIP identity mismatch, verify rights/method/
   privacy. #2513 secured 27 report-only copies; no full snapshot or diary
   artefact recovery claim. Preserve missing dates as unknown, not zero/removals.
3. **DERIVATIVE-C / RELEASE-D:** source binding and completeness through
   geocoding/timeline, interpretation abstention, customer/deployment gate.
   No existing data PR merge or production rollout authorized.

Central docs updated additively after #2518 terminal; 23 previously observed
open PRs remain, older central-file overlaps retained for REVIEW; no active
B3 target overlap observed. No prior text removed.
