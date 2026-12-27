# Länsstyrelsen – snapshot continuity and nature-conservation review (2026-12-27)

Status: **HOLD for claiming complete daily history or approving the data PRs as a history release**. This is a read-only review of existing GitHub evidence, not a workflow activation, rights clearance, or direction to discard records.

## Evidence boundary

Main reviewed at `0b512be83461aba3c1fd2a0718e27cba6c43972d` (#2506). The central handover, source status and data overview were read on main and rechecked unchanged before staging. Candidate observations are pinned below; moving PR heads are not stable evidence. Times are UTC. No supplier requests, Actions dispatch, original-data writes, private-device access, or data PR merges performed.

| Record | Pinned head / file | Observed result |
|---|---|---|
| [Life2Taiga archive #832](https://github.com/dahlinrobert-lgtm/Skog/pull/832) | [caef13d5](https://github.com/dahlinrobert-lgtm/Skog/tree/caef13d5ec03ab940c34db434b23e99d46b8cb11) | Report 2026-12-27 14:02; 339/339, 0 missing geometry; 3 added, 11 updated, 3 removed_from_source; 17 new history rows. |
| Previous observed #832 head | [e588d945](https://github.com/dahlinrobert-lgtm/Skog/tree/e588d9452a896d367564c03379034fc687e3b5b2) | History file still readable by commit; 17 new rows at 2026-12-26 13:47. |
| [Diary archive #1073](https://github.com/dahlinrobert-lgtm/Skog/pull/1073) | [4f334ec1](https://github.com/dahlinrobert-lgtm/Skog/tree/4f334ec197e6cb1006bea6f95a4df65013ffcc2b) | Report 2026-12-27 11:12; 21 counties, 42 successful query combinations (two search terms), 95 pages, 3,508/3,508 results, no invalid/duplicate records reported; 216 first_seen, 284 changed, 3,008 observed; state count reported 4,123 → 4,339. |
| [Life2Taiga geometry #550](https://github.com/dahlinrobert-lgtm/Skog/pull/550) | [50c7d5ea](https://github.com/dahlinrobert-lgtm/Skog/tree/50c7d5ea7939cf9d701c116238ccb3e2e545cf79) | Parsed FeatureCollection 2026-12-27 13:43; 339 features, Layer 13, EPSG:4326; count matches archive report, not proven identity/geometry parity. |
| [Diary geocoding #947](https://github.com/dahlinrobert-lgtm/Skog/pull/947) | [7f602330](https://github.com/dahlinrobert-lgtm/Skog/tree/7f602330c69668184e7493afd4cd60d532031146) | Parsed export 2026-12-27 13:58; 4,123 source-report records and 81 map features. |
| [Burn timeline #949](https://github.com/dahlinrobert-lgtm/Skog/pull/949) | [2e435cff](https://github.com/dahlinrobert-lgtm/Skog/tree/2e435cffee83695877d00f486dd0bc6dad0a43f0) | Parsed schema v2 export 2026-12-27 14:28; 4,461 events = 4,123 diary + 338 Life2Taiga. 63,908 link candidates are triage, not verified links or probabilities. |

### Life2Taiga history continuity

- Main `data/lifetaiga-naturvardsatgarder/latest-report.json`: 2026-11-29, 339/339, one missing geometry; that report has no new change events. Main history contains one pre-existing row.
- Read `data/lifetaiga-naturvardsatgarder/history/events.jsonl` in main and both pinned PR heads. Main text is an exact prefix of the 27 December candidate (one prior row; 18 rows total). The two PR heads each contain 18 rows; exactly one row identical across both, and all 18 rows identical after excluding only `observed_at`. The 17 candidate rows from Dec 26 are absent as exact observations from the Dec 27 head; their timestamps were replaced with Dec 27. This proves loss of observation-time continuity **within the latest candidate**, not source changes on both days, irreversible deletion, or absence from every artifact/commit.
- Previous/current history blobs: `f197ed26c2fb44830d40665255321ead430faa17` / `86ed2495a4de38cfd28a1c1e40082e858d44413d`. Historical observations remain recoverable at least from the known previous head at review time. Do not blindly append both equivalent baseline-relative change sets as independent real-world changes.
- The [archive workflow](../.github/workflows/lifetaiga-naturvardsatgarder-archive.yml) uses checkout, archive script, then create-pull-request with a fixed automation branch; it also uploads an artifact. This structure is consistent with the observed replacement of pending observations. Artifact inventory and exact execution logs were not reviewed. `current.json.gz` contents were not independently decoded or reconciled against event payloads in this review.
- `removed_from_source` is an observation about source presence, not a cancellation, deletion of historical evidence, or proof of a physical outcome.

### Diary history continuity

- Main last-run report 2026-12-06: 3,402/3,402 results; state count 4,123.
- Read all logical JSONL lines from `data/lansstyrelsen-diary/events.jsonl` at pinned main and candidate in bounded 4,000-line ranges: main 51,687; candidate 55,195. All 51,687 main rows match candidate prefix line-for-line; 3,508 appended rows parse as JSON and carry a single Dec 27 observation timestamp. Counts match report (216 first_seen, 284 changed, 3,008 observed); no intervening Dec 7–26 observation rows verified in this appended range. Blob IDs main `6720e1aedc3b72cf9900483bbd26b39c0d69902b`, candidate `fb44e74cf763ebdb11b20d585bd5d502e553d4e9`. This is a logical-line comparison, not a separately recomputed raw-byte digest. Candidate state totals are report-level evidence; full state file not independently parsed.
- [Diary search workflow](../.github/workflows/lansstyrelsen-diary-search.yml) checks out main for non-PR execution, explicitly resets to latest origin/main, rebuilds validated state/history, then updates a fixed automation PR branch. A successful current candidate audit therefore does not demonstrate preservation of intermediate unmerged runs. The workflow uploads search results and review artefacts; availability/completeness for missing dates is unknown.
- Missing query results are not removals. Do not fill missing dates with repeated rows, fabricated timestamps or inferred cancellations. Diary presence does not prove a burn occurred.
- Derivative files currently reference/count 4,123 diary records, vs 4,339 reported in the pending history candidate. The timeline's 338 Life2Taiga events are not the same count as the 339 source polygons. Counts alone do not prove exact source inputs, a missing polygon error or parity; exact input pins and exclusion semantics need review.

## Next development order

1. **NATURE-SNAPSHOT-RECOVERY-A** (next): read-only inventory of already existing candidate commit IDs and Actions artifact metadata for the dates between the merged baseline and latest observations. Establish a coverage matrix by source/date/run/record count/completeness/input and artifact availability; distinguish absent evidence from failed/unscheduled runs. Preserve existing reference pins; no raw record re-publication. Separate authorization before accessing restricted artifacts or downloading any new supplier data.
2. **NATURE-SNAPSHOT-CONTINUITY-B**: synthetic replay of two completed runs before merge, repeated identical observation and subsequent genuine change; keep immutable observations/run receipts, deduplicate replays by stable run identity/content digest, preserve exact prior bytes/observation times and do not duplicate baseline-relative changes. Test partial run, retry/crash, concurrency, stale base/CAS, conflicting input, missing county/page, first baseline with zero alerts, and no inferred removal on incomplete runs. Review necessary storage/custody and rights before a live design.
3. **NATURE-SNAPSHOT-DERIVATIVE-C**: bind exact input commit/digest, complete observation coverage and policy to geocoding/timeline; enforce source separation, explicit abstention, no inferred actual burns. Rebuild only from approved retained evidence.
4. **NATURE-SNAPSHOT-RELEASE-D**: owner review rights, request method, retention, privacy, source/customer display and release gate independently; then decide approved bounded deployment and scheduling. Do not assume a publicly reachable page grants all downstream rights.

## Rights and operational boundary

Existing [Life2Taiga rights review](source-rights-reviews/2026-11-29-life2taiga.md) remains unresolved for retention/reuse/customer display. Diary [reuse clarification](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md) records permission context for publicly published information, not blanket authorization for automated collection, document acquisition, personal-data handling or customer display. [Diary collection policy](LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md) treats the existing scheduled configuration as requiring separate method/access review. This review does not grant new collection rights or activate/pause schedules. No decision to merge #832/#1073/#550/#947/#949.

## Handover and conflict boundary

The 24 open PR file lists were checked before staging this uniquely named document. #2508 overlaps AI_HANDOVER.md and remains pending, alongside older central-document edits including #1072. No central-file changes are staged here to avoid overlapping work; after #2508 reaches terminal state and a fresh conflict preflight succeeds, integrate this checkpoint and the next step into the central handover/status/overview with evidence intact. This is an evidence-only document and does not change application behavior.
