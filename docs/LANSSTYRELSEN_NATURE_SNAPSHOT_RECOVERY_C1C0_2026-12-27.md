# NATURE-SNAPSHOT-RECOVERY-C1c.0 — synthetic custody identity and diary delta design

**PASS: offline synthetic byte-identity rehearsal only. HOLD: actual custody,
transport qualification, source method, rights/privacy, replay and release.**
[#2527](https://github.com/dahlinrobert-lgtm/Skog/pull/2527) verified merged
`343d94e63a0a0f008c66d486818f95556b6a0383`. Read all three main status docs.
Owner additionally requested review of diary collection/storage optimization and
nature-related search terms. No provider payload, private storage lookup/write,
source request, workflow dispatch/change, historical rewrite or data PR merge.

## Exact metadata-only candidate pins

From [Life2Taiga C1a.2](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A2_MANIFEST_2026-12-27.json)
(blob `c15c1998626d4476f1f2d6ec0271202470c7b220`) and
[diary C1a.3](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json)
(blob `0cb7cd7e3fa1eac046c429ebdcdb5dd2825fd144`).
These are Git object IDs and advertised byte sizes, not independently verified
raw SHA-256 or authority to read.

| Run | Output commit | Relative source path | Git blob SHA-1 | Bytes |
|---|---|---|---|---:|
| 46498673318 | `21eee9bcdf66349c93efbe74cced819d019959ae` | `current.json.gz` | `722061b63e5605a897a0d9507b4ef45e4b6f4ac8` | 360207 |
| 46498673318 | `21eee9bcdf66349c93efbe74cced819d019959ae` | `latest-report.json` | `3055cae1652c9a3ff188ae6de911d77bf6a00b34` | 1640 |
| 46498673318 | `21eee9bcdf66349c93efbe74cced819d019959ae` | `history/events.jsonl` | `2711b54948867de49f0355bf7e41c427ccf1dfe9` | 883 |
| 46804262896 | `e58dd437a2df5dd5bd635ae8a4e2302ab4af9f0c` | `current.json.gz` | `722061b63e5605a897a0d9507b4ef45e4b6f4ac8` | 360207 |
| 46804262896 | `e58dd437a2df5dd5bd635ae8a4e2302ab4af9f0c` | `latest-report.json` | `61b592f98fab97c2c6fafa67e3624652627c79f9` | 1640 |
| 46804262896 | `e58dd437a2df5dd5bd635ae8a4e2302ab4af9f0c` | `history/events.jsonl` | `2711b54948867de49f0355bf7e41c427ccf1dfe9` | 883 |
| 47065677262 | `425d5f02b005ad968dc09ce6760316cf5c2c5fc5` | `current.json.gz` | `2235675e20edf0facb019a3beb64756b369edcd9` | 362038 |
| 47065677262 | `425d5f02b005ad968dc09ce6760316cf5c2c5fc5` | `latest-report.json` | `92b68ddc1969f7e18f5bc5fc402af2f24e450186` | 1486 |
| 47065677262 | `425d5f02b005ad968dc09ce6760316cf5c2c5fc5` | `history/events.jsonl` | `c548054cdfe6c2bda1c0e4ab108716af192b5150` | 27541 |
| 47854457593 | `a6c2305d2466c1ac3b1e619df936a88a79f36794` | `state.json` | `5d8bb82147249ac6961d503268bb68c535f5b252` | 7990770 |
| 47854457593 | `a6c2305d2466c1ac3b1e619df936a88a79f36794` | `last-run-summary.json` | `5c3188ab416edc9f56c32b02c04739d2dab15780` | 5384 |
| 47854457593 | `a6c2305d2466c1ac3b1e619df936a88a79f36794` | `events.jsonl` | `cc67e300341e7781d43b19e9a7c74be3d591ee5d` | 26844579 |

Life2Taiga earliest zero-change candidate (Nov 30 UTC, pre-existing baseline,
not first lifetime baseline) 362,730 bytes; Dec 3 first changed candidate
391,065 bytes; pair 753,795 bytes. Dec 2 immediate observed predecessor has
identical state/history to Nov 30 but a distinct 1,640-byte report. Include
Dec 2 only as additional explicit scope if necessary (755,435 unique bytes
across three tuples). No inference of feature change solely from object IDs.
Recommended prospective first real canary is **one** 360,207-byte Nov 30
state blob, not the pair or diary; receipt/rights and actual route not yet
qualified. The separate diary run is 34,840,733 bytes (including 7,990,770
state and 26,844,579 events); report-only 5,384 bytes is separate scope and
not automatically free of personal data. No full custody claim.

## Synthetic test and transport comparison

`python -m unittest scripts.test_nature_snapshot_custody_c1c0 -v`:
13/13 passed (Python 3.12.16). Fixture 362,038 bytes of artificial binary
pattern, not any original; independently calculated SHA-256 with hashlib and
Git blob SHA-1 with `git hash-object --stdin`:
`afb714ff115e92ec81f8dcb12595f738a14eb6e84bd84721622d7485577b110c` /
`07f45655bcaace7607f27a69ee2585019f27e63e`.
Check exact byte count, object header, both digests, alternative chunk
boundaries, truncation, surplus, same-length mutation, wrong pins, invalid
pins before iteration, chunk count/size/type and interrupted iterator.
Temporary local exclusive create, separate readback and mutation rejection.
Acceptance limits 400,000 bytes, 65,536 bytes/chunk, 1,024 chunks. These
are downstream local acceptance limits, not wire/time limits; iterator
may already have acquired data or block, no network timeout enforcement.
No gzip parsing, real-data reads, crash-durable storage, transport or
cloud ACL proof. Never use this fixture helper as a production collector.

- GitHub integration raw fetch contract is UTF-8/size limited; binary raw
  streaming, hard request byte/deadline limits not shown. Tree metadata
  does not deliver raw bytes. Do not use decoded/reconstructed text.
- Private Drive GD8a.3 640-byte synthetic functional ZIP roundtrip and
  GD8b.2 627-byte synthetic GML create/metadata receipt are in
  [transport plan](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md);
  no hard wire/deadline, atomic version binding or internal retry guarantee.
  GD8b.3/#2525 is still an open, separate PR at preflight, not merged evidence.
  Drive fetch raw/reference and upload new-file contracts do not expose all
  required hard limits. Earlier #2513 Life2Taiga report metadata custody is
  not full independent byte-readback proof. No reuse of tiny-fixture exceptions
  for real material or larger files.
- OneDrive private synthetic 792-byte owner-mediated proof, prior 403s,
  metadata pass but raw transport not qualified. No repeat/fallback.
- A future owner-local or supervised route is a *candidate* only: prove
  exact raw Git object identity, SHA-256 capture against verified source,
  bounded transfer and total wall time, no retry/fallback, private create-only
  storage, independently read back exact bytes and anchor the receipt.
  Separate decompression/output size and parser gates before replay.
  No chosen provider or execution approval in this step.

## Diary: current code and configured search scope (not new collection)

Reviewed [persist script](../scripts/persist_lansstyrelsen_diary.py) blob
`641287a8fbb70ac8854c905a2c32bc7a6ac119b3`, [search workflow](../.github/workflows/lansstyrelsen-diary-search.yml)
blob `f79c553b2b0a7efa7f2b15eba39cb084e85320a9`, and
[collection policy](LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md).
Scheduled/push route selects 21 counties and two title search phrases
**naturvårdsbränning** and **vattenverksamhet** (42 combinations);
manual default first phrase, optional additional phrases. Actual request
count differs from combinations (paging etc). No explicit date-window
CLI found. Existing policy proposes restricted scope and method clearance;
configured schedule is not evidence of permission, completeness, actual
request count or current operational status. No policy change. Monthly
snapshot and case-handling routes retain separate scope.

Persistence identifies a case using casefolded county/diary label plus trimmed
diary number. Source projection hash excludes query/paging and includes
source fields, e.g. title/status/dates/location/sender-recipient. A successful
persist rewrites complete state, appends first_seen (baseline_only),
record_changed on changed source projection, or observed for unchanged returned
rows. Unreturned is not deleted. Observation count, last observation time
and query membership can change without changed content. Legacy change-event
before/after fields are narrower than full projection; not sufficient alone
to replay all versions. State/events/summary written sequentially rather than
atomically, and missing observation time falls back to wall clock; exact
replay/idempotency and failure behavior need tests, not claims of corruption.
Publication resets to origin/main and reruns persistence before updating the
fixed automation PR. C0 historical outputs were main-based, not a proven
continuous parent chain. Never assume cumulative event prefix parity.

20 success outputs: 60 distinct Git blobs, 702,678,205 logical bytes:
164,582,850 state, 537,987,628 events, 107,727 reports. Earliest tuple
34,840,733; latest 35,364,835. These are uncompressed Git object sizes,
not Git-pack physical/storage billed bytes. No exact duplicate Git IDs,
but semantic overlap and identical prefixes remain unmeasured.

### D1 proposed storage trial (synthetic first, no migration)

Separate logical layers: immutable coverage receipt (run ID, scope/terms,
source counts, pages, completeness, observation time, error state); compact
per-run membership (stable case key, content-version reference, exact query
membership and observation metadata necessary for replay); immutable full
canonical version for changed/new content; first baseline explicitly not an
alarm; change events reference old/new versions; materialized current-state
cache and periodic verified checkpoints. Failed/incomplete receipts separate;
no state mutation or inferred removal. No inventing observation dates. Do
not drop unchanged observation evidence: compact references/coverage replace
repetition, not audit history. Preserve original bytes in separate restricted
custody where rights/retention allow; no rewriting Git history or deleting
originals. Exact blob dedup only with independently verified identity;
semantic dedup/prefix optimization requires verified raw/transition evidence.

Compare canonical full-per-run, segmented event JSONL, version+membership,
periodic checkpoint intervals (candidate 7/30 validated runs), compression
(gzip/zstd candidate, benchmark not selected), partition by source/time and
dictionary or columnar membership where beneficial. Measure logical and
compressed bytes, write amplification, replay latency, memory, integrity and
recovery. Reuse B3/B4 receipt/admission boundary and SQLite transactional
rehearsal; not a new independent source of truth. Test complete/incomplete,
duplicate overlapping terms, same-case different county, corrections including
non-title fields, unchanged runs, replay/collision, absence/reappearance,
quarantine/crash, baseline/no alerts, restoration and missing historical dates.
Require exact logical observation/coverage parity across strategies before
claiming a saving, then separate privacy/rights and current rights-compatible
raw audit before deciding a migration. No real-data savings estimate yet.

### D2 proposed collection efficiency and terms

Storage deltas are independent of collection deltas. Only after explicit
accepted source method and verified reliable modification-time/filter/stable
ordering semantics: investigate overlapping incremental windows, stable
watermark, bounded paging and periodic full reconciliation. Registration date
alone misses late changes; incomplete scan must not advance committed watermark.
Without supported incremental query, keep collection method HOLD, optimize
storage offline; no increased scope/frequency, bypass or new calls.

Existing terms above; candidate phrases (not historical terms or approved
new queries): återvätning, våtmarksrestaurering, dikespluggning, restaurering
av vattendrag, biotopvård, naturvårdsgallring, naturvårdsröjning, frihuggning,
biotopskydd, naturreservat, naturvårdsavtal, naturvårdsåtgärd, skötselåtgärd.
Vattenverksamhet is broad; evaluate precision and missed relevant cases
with synthetic title fixture and reviewed taxonomy before separate accepted
source pilot. Do not treat title match as confirmed nature-conservation action.

## Updated order and owner decision packet (proposal, not request to execute)

1. C1c.0 local rehearsal PASS; next D1.1 offline synthetic diary version +
   membership parity/size benchmark and deterministic replay/coverage tests,
   in parallel with paper transport qualification, no real data.
2. C1c.1 conditional Life2Taiga one real canary: before asking for execution
   approval confirm rights/method/privacy/retention, named private target
   owner-only/not shared and collision behavior, exact pins above, byte/time
   hard envelope and no retry/fallback, expected cost/no intended extra cost,
   independent restore and STOP on any mismatch. Any unverified condition
   stays HOLD. Separate acquisition and private write/readback approvals
   as needed; no bulk authority. C1b optional original report ZIP quarantine
   remains separate, prior expiry Dec 30 20:45:56 CET not rechecked.
3. D1.2 synthetic durability/checkpoint/compression benchmarks, then D2
   offline taxonomy and collection-method assessment. Do not alter live
   workflow or propose a live scan without accepted method and explicit scope.
4. C1c.2 diary real custody separate privacy/rights/owner/transport grant,
   larger envelopes; then C1d isolated replay and derivative/release gates.
   Keep current production and customer access HOLD.

Preflight: main exact #2527 merge; 24 open PRs, active #2525 modifies
AI_HANDOVER, #1072 also overlaps all three central docs and #858 source
status. Existing diary data PR #1073 remains open and untouched. Stage
standalone evidence and synthetic test; central handover integration deferred
under prior conflict policy until terminal #2525 and fresh preflight, with
older overlaps reviewed. No central edits, no auto-merge.
