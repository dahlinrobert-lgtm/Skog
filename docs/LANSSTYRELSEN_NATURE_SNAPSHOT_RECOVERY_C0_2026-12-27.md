# NATURE-SNAPSHOT-RECOVERY-C0 — historical custody and replay preregistration

Status: **metadata reconciliation PASS; real recovery, new collection,
rights/method/privacy, production admission and customer release HOLD.**
[#2521](https://github.com/dahlinrobert-lgtm/Skog/pull/2521) verified merged
`cf530c03d4327833b1f0ae4ae4cde9f74b6e1ea4`; [B4 synthetic checkpoint](NATURE_SNAPSHOT_CONTINUITY_B4_2026-12-27.md)
69/69 local tests, not rerun here. Main status files reviewed. No source requests,
artifact downloads, private Drive access, raw source data retrieval, refs pinned,
data PR merges, collector/workflow changes, external contact or costs.

## 1. Reconciled historical metadata

[Machine-readable manifest](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C0_MANIFEST_2026-12-27.json)
is a deterministic, expiry-ordered join of the existing [A census](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_A_2026-12-27.md)
and [A2B receipts](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_A2B_2026-12-27.md).
48 run/job/initial input/artifact pins; 47 successful output/report/history pins;
one separate failure without output. Join validated 48 unique run and artifact
IDs and 27 exact matches on run, observed UTC timestamp, output commit and report
Git blob; all 27 previous custody receipts PASS, 40,430 bytes, provider SHA-256
metadata matched local Git bytes in A2B, not independent Drive raw readback.
Nulls denote missing pins, not proof of absence. No private IDs or payloads.
No current artifact availability recheck; expiration is prior advertised UTC.

| Evidence | Life2Taiga | Diary |
|---|---:|---:|
| Runs / success | 27 / 27 | 21 / 20 |
| Distinct successful UTC dates | 26 of 28 | 20 of 21 |
| Missing verified UTC dates | 2026-12-01, 12-14 | 2026-12-15 |
| Distinct report blobs | 27 | 20 |
| Distinct history blobs | 26 | 20 |
| Prior report copies with matched provider metadata | 27 | 0 |
| Full state candidate path at pinned output | 27 unverified | 20 unverified |
| Advertised ZIP total | 23,814 B | 12,401,572 B |
| Earliest stated expiry (UTC / CET) | 2026-12-30 19:45:56 / 20:45:56 | 2027-01-06 15:37:49 / 16:37:49 |

A2 first archive (ID 15416550045) matched 882 bytes and advertised digest but
member Git blob and observation timestamp did not match census. None of the
27 original ZIPs is in verified custody. Remaining 26 reads not authorized.
The failure diary artifact 16946703415 (2,630 advertised bytes) is diagnostic,
not a complete observation; the later success does not erase it. No loss or
availability beyond prior observed evidence is inferred.

## 2. Source-specific findings from current code, not source calls

Life2Taiga: archive script blob `801b423bf456e0176f9d617ba8498717ae305368`
uses `current.json.gz`, `history/events.jsonl`, `latest-report.json`.
It computes snapshot observed_at each successful collection, but writes
current.json.gz only if baseline_created or changes; every success updates the
report, and only changes append history. GlobalID is stable key, canonical
feature hash compared; duplicates fail. Thus a zero-change run can legitimately
reference an older snapshot; strict same timestamp applies to report but not
unconditionally to current.json.gz. Need independently bound preceding retained
state plus proof of unchanged content; a report alone cannot certify exact
full incoming observations. A2 mismatch in **report** remains a mismatch.
Report has 339 expected/returned but not national completeness, nor proof of
physical completion. Layer 13 is project-only. A census found 25 equivalent
baseline-relative change batches of 17 rows; do not generate 425 transitions.

Diary: workflow `f79c553b2b0a7efa7f2b15eba39cb084e85320a9`, browser collector
`2fe8c67642b619668ded1bc3c9c68e85ebc4d48d`, persistence
`641287a8fbb70ac8854c905a2c32bc7a6ac119b3`. Schedule/push use all counties and
naturvårdsbränning + vattenverksamhet. Browser CLI exposes county, term,
extra terms and output, no explicit date-window option. Source date
(In/Upp-datum), observation timestamp (tested_at_utc), and runtime are
different. Exact usable window/limits/order remain unknown; don't assume
six months or infer full historical coverage. Persistence uses casefolded
county label + diary number (browser page diagnostics also use case ID when
available); verify alias normalization and conflicts before combining runs.
Raw columns, titles, links and source dates are present in candidate state:
privacy review required, no raw diary records in this manifest. Historic
reports indicate 42 combinations/21 counties, Dec 27 report 95 pages and
3,508 records, not verified per-page bytes. B3/B4 limits 32 pages, 256 unique
rows, 32 receipts and disposable SQLite are not deployable here.

Capacity qualification (future offline first): exact versioned county-label
registry and query matrix; minimum 42 units, test at least the documented
95-page/3,607-record scale in synthetic data (observed in separate runs, not
established maxima or hard upper bounds). Pin explicit query/window semantics and fresh expected
scope, totals, exact pages, terminal proofs, capture-time identity and
deduplicated union; per-unit failures/partial results in quarantine. Set
hard byte/time/storage/request budget only from reviewed evidence and accepted
access method. No new automated diary calls authorized; no load increase.

## 3. C1 recovery plan, separate gates

### C1a — metadata discovery only (recommended before any raw custody)
Preregister three Life2Taiga output commits from manifest: earliest
46498673318 (`21eee9bcdf66349c93efbe74cced819d019959ae`, zero changes),
first changed 47065677262 (`425d5f02b005ad968dc09ce6760316cf5c2c5fc5`),
latest 52119538033 (`caef13d5ec03ab940c34db434b23e99d46b8cb11`).
For each list only exact current.json.gz, report, history path at the immutable
output commit, Git tree/blob SHA, byte sizes and type (no blob/patch download).
Compare existing known report/history pins; snapshot object ID and size
currently unknown. First canary alone, then other two only on match. If
metadata-only route cannot return these fields or silently reads raw content,
STOP, no fallback to payload fetch. No new refs. This connector does not expose a
direct tree-list operation in the inspected tool catalog; an exact approved
metadata-only Git tree route must be selected before execution. Any later
remaining 24 metadata census is separate expansion. Diary state/events metadata
pins can be reviewed in a separate tranche without reading contents.

### C1b — optional time-sensitive original report ZIP identity investigation
Not required for the existing verified report copies. Earliest expiry Dec 30
20:45:56 CET. If owner separately chooses quarantine-only preservation, first
recheck exact artifact 15416550045 run/input/size/digest/expiry metadata; only
one authorized acquisition (882 bytes expected), private destination and cost
scope separately approved. No old A2 retry authority. Need hard bounded
transport or explicit approved exception for tiny file, then exact byte count,
SHA-256 and safe member manifest before parsing, Git blob and timestamp match
independently. Prior mismatch means label unverified/quarantine; no overwrite
of A2B report or inclusion in observation/replay. A digest match alone is
insufficient. No remaining 26 read permission. If no approved retention
destination or expiry passed, preserve metadata only; do not recollect.

### C1c — full state and history custody (separate real-data approval)
Rights for historical storage of Layer 13 remain unknown in the [rights review](source-rights-reviews/2026-11-29-life2taiga.md).
Require documented authorized internal handling purpose, retention/access,
explicit owner-approved private target and bounded transport plan, no public
raw data or customer use. Only after C1a exact blob/size pins and raw acquisition
approval: one exact output commit tuple (report + current + history, per-object
byte and SHA-256 receipts; Git blob verified from bytes). Propose one changed
run as first semantic canary, compare to separately approved pinned preceding
baseline; no arbitrary latest substitution. Limits must be set from metadata
and independently approved, not assumed from 882-byte ZIP. Validate compressed
and uncompressed size before/while decoding, single gzip member/trailing data,
strict JSON/JSONL, source/schema/count/unique stable IDs and exact historical
base. Keep exact original bytes; parsed derivatives distinct. Compare report
timestamp exactly, and snapshot time with changed/unchanged write semantics
above; compare events and state against authenticated provenance before
interpreting change. Record missing/expired/corrupt as unknown or quarantine,
never fabricate baseline, historical observations or infer cancellation.

Diary separate privacy/method scope: prior [documented response](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md)
supports local saving/processing of public fields but not automated scraping
approval, full history/SLA or privacy/customer release. Require review of
necessary fields, access and retention, basis for handling, no attachments,
no new website requests. Only after approval one exact successful historical
artifact (earliest 16074559605 with 633,817 advertised bytes, run 47854457593),
plus pinned output report/history/state as appropriate; no diagnostic
artifact or other 19 by default. Validate safe archive allowlisted names
(diary-search.json, diary-history-audit.json, expected summary path from workflow;
archive layout to be confirmed without extraction), exact raw archive digest,
member-specific independent identity and schema, time/key/count and scope.
No personal content in Git/report/log. Historic history tail checks for most
runs do not prove full prefix or state; exact independent replay needed.
No re-collection to patch a missing date.

### C1d — isolated historical replay
Only after full custody and rights: use separate private replay workspace,
source/run/time/content pins, no production deployment or PR merge. Preserve
baseline, failed and missing days, repeated observation vs source transitions.
Prove monotonic order, exact dedup, complete coverage and no alerts from first
baseline. Cross-validate both event history and retained state; divergence HOLD.
B4 is a synthetic contract, not an actual migration/storage choice. Preserve
source/raw vs normalized/derived identities and review independent restore
and external integrity anchor before production adoption.

## 4. Decision and next steps

C0 completed metadata-only. C1a preferred next (exact 3-run Life2Taiga tree
metadata canary, no data reads); C1b optional expiry decision, C1c separate
rights/privacy/custody owner approval, C1d isolated replay; then DERIVATIVE-C
(geocoding/timeline exact provenance) and RELEASE-D (customer/deployment).
Real routine collection remains separately gated by accepted method, scope,
coverage, durable continuity, and owner release. Existing data PRs not approved.
No source, account or code changes. Historical dates in manifest are UTC.

Preflight: #2520 terminal; 24 observed open PR file sets inspected (23 older
plus newly opened #2522). #2522 overlaps AI_HANDOVER; no active C0-specific
target overlap observed. Stage this standalone checkpoint and manifest only;
central B4/C0 handover/status/overview integration deferred until #2522 terminal
and fresh preflight, following prior conflict policy.
