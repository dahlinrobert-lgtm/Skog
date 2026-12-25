# PM-033-DAILY-DELTA-003 — permanent Samråd archive custody candidate

2026-12-25. #2307 verified merged at c8172f797418ca881cc4589e2cfd784c9628997b.
Main archive now has 44 dated paths, including all 14 recovered original blob
identities; the fifteenth remains on #737 and the recovery branch pinned at
ce41216b30269695a287343c505d5a7076015082. Previous raw byte verification: 15/15,
not nationwide data or a full hosted geospatial integration check.

## Reuse the existing architecture

The daily collect-samrad.yml and the monthly
skogsstyrelsen-monthly-source-audit.yml both use collect_samrad.py and a
rebuildable create-pull-request branch. Only the regional monitor already has
the protected cumulative branch design. Repository ruleset listing currently
shows Protect main, Protect-project-manager-history and
Protect-regional-monitor-history; no dedicated Samråd history rule observed.
Do not infer effective privileges from this listing.

Proposed distinct samrad-monitor-history branch, limited to dated archive
objects plus independently qualified immutable observation receipts. Seed
from exact current main + #737/recovery union of existing objects, never
infer omitted historical days. Create-only branch provisioning and separate
active ruleset on exact ref with deletion/non-fast-forward protection,
no bypass and a verified read-only ruleset-evidence identity, patterned on
the existing regional gate. Owner approval is required before provisioning
or changing rules/permissions; no new secret, token, branch or cost here.

## Candidate implementation

scripts/samrad_archive_custody.py creates ONLY a local detached Git tree
from pinned local source tree/commit IDs. It reuses original Git blobs,
checks exact path/date/mode, refuses differing bytes at an existing name,
unions both archives idempotently and validates tree readback and addition-only
diff. It uses a temporary index, not the current index, HEAD or remote refs.
Nonarchive changes in source trees are deliberately not imported.
It does not itself call GitHub, fetch, commit, push or qualify raw payloads.
A trusted isolated Git repo/environment is assumed; this is not a sandbox,
a full protected-ref writer, a source-completeness gate or immutable WORM.

Six local test methods passed in Python 3.12.16 / Git 2.56.1, including a real
disposable local bare Git repository and competing sibling commits where
the second normal push is rejected; after union with the accepted head,
the retry adds its original observation without dropping the first. Also
tests review reconstruction, original latest preservation, idempotency,
conflicting path, symlink/nested/unknown path and invalid revision/date.
Command: python -m unittest discover -s tests -p test_samrad_archive_custody.py -v
py_compile PASS. Initial test failure exposed ls-tree ancestor metadata;
fixed by permitting only the two exact expected directory-tree entries.

## Integration gates (not activated)

1. Owner approves branch seed and protection separately, validate exact
   tree/readback and ruleset; retain original recovery branch and current PR.
2. Stage both collector routes, not only daily. Before collection require
   verified protection, exact scope and known retained history. Each producer
   qualifies its own new snapshot/manifest (exact blob/size/digest, gzip,
   scope and completeness checks). Persist immutable snapshot and per-run
   receipt first, even if later event-bundle/PR construction fails. Failed or
   partial observations get diagnostic receipts, never advance complete view;
   legacy files retained without upgrading their eligibility.
3. Candidate archive commit parent must equal latest verified protected head.
   Normal fast-forward push only; on concurrent rejection fetch bounded once
   and recompute union from exact original objects. No forced update or
   deletion, no silent overwrite. If persistence fails, stop downstream
   publication and retain bounded existing-copy failure evidence for
   explicit recovery. Independent readback and expected head receipt before
   derived latest or review branch may advance. Protect against file deletion
   even in fast-forward commits via exact prior-prefix comparison; a branch
   ruleset alone does not ensure this. Retention/rollback threats remain to be
   qualified, including failure before remote persistence.
4. Daily/monthly routes must coordinate archive writer and PR scopes;
   rebuild derived event data from the durable union without dropping old
   files; avoid duplicate archive ownership in competing PRs. Verify latest
   by complete observation timestamp and scope rather than whichever job
   finishes last. Keep current schedule, scope and rights. Existing daily
   workflow push paths currently can trigger real collection on merge of
   workflow/script changes: separate owner approval before any activation.
5. Qualification: no network local Git tests, then separately owner-approved
   hosted synthetic rehearsal of exact protected writer and failure/recovery,
   then explicit operational approval. No new national source access or
   private report, production switch, schedule or retention change here.

Next after custody qualification: compare actual production feature-delta
formats against the normalized candidate on identical inputs, with restore
and checkpoint/index overhead. Do not delete original archives to save space.

## 2026-12-25 — owner-provisioned seed, protection and writer guard

Owner approved creating the separate history branch with 45 already-existing
originals. Seed commit c317e0c953b3cc877ea6b668e19b912c1d47a4bb has exactly
archive-only tree f4997fcff5e1fc1c84e1c885bedee89117236dee, parent retained
recovery commit ce41216b30269695a287343c505d5a7076015082 (not orphan).
All 45 paths/blob identities/sizes match the recovery commit (18,038,753
reported compressed bytes); 44 main and #737's remaining original united.
Read-only verification of owner-created ruleset 30519055:
Protect-samrad-monitor-history, exact refs/heads/samrad-monitor-history,
active, deletion and non_fast_forward, empty bypass, current user can bypass
never. Same principle as regional. Effective branch-rules endpoint was
unavailable through connector; no deny-write/deletion probe performed.
The branch remains at seed, no automatic writers activated.

New scripts/samrad_archive_writer.py is a detached local commit preparation
and prefix-validation guard. Validates exact observed ruleset shape,
archive-only tree, exact single parent and strict monotonic blob/path prefix
for every transition from pinned seed (bounded 4096 transitions, no trusted
checkpoint renewal yet). Explicit qualified-blob allowlist; collisions,
unapproved additions, mismatched source, ambiguous rule, empty commit,
merge, ordinary fast-forward deletion or rewrite, and delete/re-add chain
rejected. Idempotent event retries do not create a commit. Does not mutate
working index or refs, call provider, look up credential, fetch or push.
Rule metadata input is not authenticated enforcement evidence; upstream
source qualification and independent receipt ledger remain mandatory.

13/13 local test methods PASS (6 earlier + 7 writer, 1.463 s,
Python 3.12.16/Git 2.56.1), compile PASS.
Command: python -m unittest discover -s tests -p 'test_samrad_archive_*.py' -v.
Actual read-only retrieved ruleset metadata also passed qualify_ruleset.
Local competing writers use Git update-ref CAS in disposable test only:
stale expected head fails, recomputation preserves both observations;
ordinary deletion + later re-add detected by full chain. No production
branch mutation after seed, no remote write qualification, no schedule,
new source, actual provider checks, secrets or cost. Current user bypass
metadata does not establish effective privileges of the future Actions
identity. Need bounded real hosted evidence of protected writer and
independently retained expected head before production publication.

## 2026-12-25 — owner-approved hosted local-transport rehearsal

#2314 merged at c79bf948ba776a2a26ca2dc6be6433468dba7dbb.
PR snapshot run 51847005212: route, four workers and test success;
serial skipped by the selected route. Customer UI PR run 51847005117
success. Main verification observed in progress, not claimed complete.
Read-only protected branch remains at seed, exact ruleset shape unchanged.

Owner approves at most one manual standard-hosted job, five minutes,
synthetic Git only, no dependency install, external forestry data source,
production archive write, private data or new resource. New workflow
samrad-archive-hosted-rehearsal.yml is workflow_dispatch only; owner
confirmation SAMRAD-SYNTHETIC-ONCE; main, repository and attempt=1 guard;
read-only contents, checkout pinned and credentials not persisted, sparse
exact paths, four existing code/test blob pins. No setup-python or pip,
host Python and Git only. Two 90-second command limits inside five-minute
job. Git subprocesses limited to file protocol, system/global configs
disabled, no interactive credentials. This is not a network sandbox.

New hosted_archive_rehearsal.py uses generated deterministic gzip blobs,
a disposable bare repository with local non-fast-forward/deletion settings,
two separate writer clones and independent reader clone (no hardlinks).
Checks stale normal push rejected, one bounded replan, exact three-blob
union, original gzip byte restoration, two-transition prefix, idempotent
retry and ordinary deletion rejected by guard without pushing deletion.
Synthetic ruleset fixture is NOT evidence about actual GitHub enforcement.
No real ref/ruleset/credential mutation. Local PASS of rehearsal and 13/13
existing tests, compile PASS. Workflow has no schedule, PR or push trigger.
Attempt guard prevents retries, not multiple new dispatches: one-shot
enforced by owner/operator and preflight run census, then retire dispatch.
Do not start if prior run exists or pins/host/scope changed; no retry.
The connector exposes no dispatch operation; owner must trigger exactly
once after merge and fresh main/workflow/run census. Read back result and
retire workflow separately. Protected remote writer identity, effective
rule enforcement, failure custody and both collectors remain future gates.


## 2026-12-25 — hosted local-transport qualification and retirement

Owner-dispatched [run 51848796519](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51848796519), attempt 1, main 1e60506377f86ee2136fbdc59f614e085800b638, job 160296515263, completed success. Created 21:13:03Z, updated 21:13:16Z (13 seconds run interval, not billing). All six steps success. Job log: ubuntu-24.04, Python 3.12.3, Git 2.56.1; 13 unittest methods in 2.130 s, OK. Structured rehearsal receipt PASS: file transport, synthetic_only=true, 3 snapshots, 2 transitions, stale push rejected, 1 bounded replan, independent readback, exact gzip bytes, idempotent retry, ordinary deletion rejected; remote_github_qualified=false. No retry; recent repository run census spans before #2317 merge and contains exactly this workflow run (workflow-specific runs endpoint unavailable). PR #2317 merged; workflow/read-only history guard branch and ruleset metadata unchanged; seed c317e0c953b3cc877ea6b668e19b912c1d47a4bb remains intact. No external forestry source, production writes, private data or installation in the rehearsal.

Retire the dispatch by removing only samrad-archive-hosted-rehearsal.yml from main through this PR; retain executable offline fixture and published run/evidence. Verify removal and run census after merge; do not dispatch or rerun. No deletion of run, retained history, protections, code tests or ordinary CI gates.

Next scope proposal, not activated:
1. Stage independent expected-head/receipt validation offline: exact producer observation identity/scope, completeness, gzip digest/blob identity, seed/parent/commit, read-back head and previous receipt anchor; reject missing, stale, reordered, replayed or conflicting evidence and never allow derived publication on failure. Separate authentic evidence from producer claims; immutable receipt retention and recovery path require later design approval.
2. Qualify actual remote transport with synthetic data on an owner-approved isolated repository/branch and narrowly scoped temporary identity. Check exact target/ruleset/no bypass and non-destructive normal fast-forward only; use one bounded stale-head rejection/replan, independent remote readback and receipt retention. No force/delete probes; no production branch, token scope change, repository creation, rule mutation, network run or new charge until explicit scope approval. Synthetic remote qualification does not prove effective rights of the production identity; separately verify those before a production canary. Do not equate fixture ruleset metadata with authoritative enforcement.
3. Integrate both collectors only after those gates and separate production approval. Keep existing schedules, source scope, completeness filters and all original archives. Then benchmark normalized per-object delta formats and checkpoint/index overhead with exact historical reconstruction on identical inputs.


## 2026-12-25 — offline receipt and independent-readback contract

#2321 merged 073d4d0d2d48e9ec64f337be3f2a3194092abbd2. Workflow file absent on main; recent repository runs spanning before merge still show only 51848796519 attempt 1 success. No retry. Fixture, guard and original snapshots retained.

New scripts/samrad_archive_receipt.py is a deliberately inert pure/local Git-read qualification boundary, using the existing collector manifest v1 shape and existing archive guard. Caller supplies independently trusted exact source commit, seed, expected parent/candidate/readback head, path, UTC observation timestamp, scope hash, manifest and compressed snapshot SHA-256, and previous canonical receipt digest (null only at seed bootstrap). Checks separate local repository/common Git dir, reader HEAD equals independently pinned readback, full post-seed history, exact one-path monotonic append, source/archive blob identity, identical bytes, bounded compressed/expanded JSON, duplicate keys rejected, manifest and gzip identity, scope canonical hash, three exhausted layers, strict integer/nonnegative counts/geometry failure zero/reconciled in/out and retained feature count. Previous canonical receipt anchored to expected digest/parent/seed/scope/latest path/blob; strict chronological progress, replay and missing anchor rejected. Legacy archive seed not retro-qualified. Late arrivals and scope changes require separate historical/backfill/transition protocol; no wall-clock freshness policy inferred. Bounded limits 1 MiB manifest/receipt, 64 MiB gzip, 256 MiB expanded; larger fail closed for later measured capacity decision. No authentic trust acquisition, remote identity, actual source completeness proof, signatures, timestamp authority or immutable receipt store; caller must use independent complete local Git copies without lazy fetch and authenticate pins/observed HEAD. Separate dirs alone do not prove independent provenance. Output status qualified_offline_only is NOT a production publication permission. Existing collector explicitly reports source_total_reconciled=false; preserve that limitation, do not claim national reconciliation or geometry revalidation. No collector/workflow changes. No real data, private access, credentials, actual ref writes or new runtime job. 17 new synthetic test methods plus 13 existing = 30/30 PASS (4.688 s), py_compile PASS; local file-only Git fixtures, no provider dependency. Next qualify immutable receipt retention/failure recovery and then isolated remote writer under separate owner approval; actual producer/source completeness, effective protection, both collector routes and production identity remain gated.


## 2026-12-25 — local durable receipt intent journal and recovery classification

#2323 merged 760f9888b91c65b46042936614b9c989d3f456c0; PR snapshot 51850254792 and customer UI 51850254806 success. New local SQLite journal stores only canonical intent/receipt metadata, not duplicate gzip bytes. Explicit exclusive bootstrap, existing-file-only reopen, DELETE rollback journal with FULL synchronous transactions and BEGIN IMMEDIATE; append-only event sequence/digest chain and externally retained exact tail required on each call. No update/delete or implicit bootstrap code. Stage one intent before external append; verify same pins and existing independent reader receipt guard before finalizing receipt atomically. Read-only recovery classes: settled-local-only, pending not published HOLD, pending readback required HOLD, diverged head HOLD. All return publication_authorized=false. If crash after local commit but before external tail retention, stale anchor fails closed; no automatic recovery/republish. Missing/rollback/tampered ledger, changed intent/receipt, duplicate pending or out-of-order observations rejected. Bounded replay 8192 events (two per complete observation) and 1 MiB/event; future authenticated checkpoints/rotation required. Separate external tail authenticity, durability/retention/access controls, receipt store and recovery authority not established; SQLite FULL transaction and exception/rollback tests are not physical power-loss/host/storage durability proof. No source, network, actual remote write, production ledger, credentials, permissions or workflow change. 14 new ledger test methods plus one real receipt integration (separate local Git reader) + 30 prior = 45/45 PASS (6.255 s), py_compile PASS. Simulated failure after INSERT before COMMIT rolls back; tests verify stale external anchor, rollback copy and tampered payload. Next explicit isolated synthetic remote transport/identity qualification and external anchor custody design; no production enablement, source fetch or resource creation without separate owner approval.


## 2026-12-25 — isolated remote PASS/retirement and actual historical storage measurement

Qualification repo [#6](https://github.com/dahlinrobert-lgtm/skogssikt-snapshot-qualification/pull/6) merged at 5b217f9d80813aba644c11b21c900feaf9dcabd0. Dispatch workflow absent; three total runs exactly (failure, diagnostic success, paired success). [Paired run 51856755756](https://github.com/dahlinrobert-lgtm/skogssikt-snapshot-qualification/actions/runs/51856755756) attempt 1 successful, 20 s run interval, independently verified two single-parent appends and intact 3/3 gzip Git objects, 2/2 receipt digests and linkage, genesis and 4/4 journal event anchors. One ordinary stale rejection/replan; no server denial or durable independently authenticated anchor claim. Synthetic remote profile only, not production identity. Skog protected history remains unchanged at c317e0c953b3cc877ea6b668e19b912c1d47a4bb; neither collector changed or activated.

Read-only benchmark against all 45 original objects in that exact Skog commit, pin manifest samrad-pinned-inputs.json, 45/45 byte size and Git blob SHA-1 verified, 45/45 gzip decompressed, all schema v1/success and same scope hash. Source eligibility not retrospectively upgraded: no full national reconciliation. 35 observed calendar dates within 2026-11-02 through 2026-12-23; gaps and multiple observations preserved, no invented dates. 997 feature observations: 0 points, 457 lines, 540 areas. Baseline 18,038,753 gzip bytes, expanded 47,071,705 bytes.

| Format | Checkpoint period (observations) | Frames + pool + compressed manifest, bytes | Savings vs original gzip |
|---|---:|---:|---:|
| Whole-feature delta | 15 | 9,656,383 | 46.5% |
| Geometry pool + delta | 15 | 522,065 | 97.1% |
| Whole-feature delta | 45 | 9,656,531 | 46.5% |
| Geometry pool + delta | 45 | 522,242 | 97.1% |

All four options 45/45 exact expanded JSON byte reconstructs, including metadata, array order, missing/added objects and all observation timestamps. Independent checkpoint-target replay and subsequent sequential checkpoint-reset replay yielded identical measurements; 15-observation option requires up to 15 frame applications (pool additionally requires earlier geometry objects). Gzip level 9 and mtime=0; raw originals are preserved, not re-created gzip bitstreams. Pool variant with 15-observation checkpoints: 118,332 frame + 397,607 geometry pool + 6,126 manifest bytes. Hypothetical format payload totals only, exclude database/storage-engine overhead, filesystem allocation, redundancy, backup, network, CPU, authentication and persistent index/lookup overhead. Originals plus derivative cost MORE, no actual storage reduction or deletion performed. Compare geometry pool lookup/checkpoint/restore performance and externally authenticated storage before production; this pilot cannot establish savings for national scope or other datasets. Use period 15 rather than 45 in the next candidate as it was slightly smaller here and limits replay. Not a production codec; no source queries, imports, dependency installation, workflows, new manual runs or external resources. Reproduce locally using pinned originals copied to a separate directory: python .github/ci/daily-delta/samrad_delta_benchmark.py <directory> .github/ci/daily-delta/samrad-pinned-inputs.json. Results and seven stdlib unit test methods (PASS) alongside. No raw feature records, geometries or UUID values are published in results.

Identity diagnostic: 49 distinct layer/ObjectID vs 24 distinct layer/UUID (no missing UUID in this sample, no within-layer duplicate; 23 UUID with multiple ObjectID). Adjacent ObjectID keyed deltas: 507 added, 510 removed, 0 changed, 466 unchanged; adjacent UUID matching: 973 shared observations, 507 ObjectID changes, 0 geometry changes, 1 non-ObjectID property change, 466 exact unchanged, 0 UUID additions and 3 disappearances. Disappearance is observed absence only, not evidence of deletion or completed action. UUID not independently proven durable across all source/scope/time; no production identity switch. Next: qualify versioned UUID identity with explicit collision/missing/changed/scope semantics; benchmark geometry-pool candidate with bounded indexed random reads and real retention overhead, compare regional harvest sources using their existing retained data, then separately approve any production changes. Effective production rights, independent durable authenticated anchor and source reconciliation remain HOLD.

Documentation kept in dedicated PM-033 daily-delta plan rather than concurrent central AI_HANDOVER.md (nine older central-only overlaps observed, 23 open PR census, no overlap with candidate paths in first 100 files per PR). Fresh main a8ce25408b495d5c834acaab370854192793a972 has unchanged plan; no production activation or merge authorization.


## 2026-12-25 — versioned layer/UUID identity shadow qualification

#2338 verified merged 832954ae69d28c2c2ff16567496217a3c83e6edf; protected source history unchanged at c317e0c953b3cc877ea6b668e19b912c1d47a4bb. Read-only replay of exactly the same 45 pinned gzip objects (18,038,753 bytes), no new fetch or original edits; existing benchmark read_entries verifies blob hash, size and bounded expansion. The existing production event builder uses ObjectId in raw source-record identity, and separately groups cases by case number/UUID/fallback. This candidate is NOT a replacement for case grouping, customer-facing events or original record preservation, nor proof that present alerts are duplicated.

New offline shadow profile samrad-layer-uuid-v1-shadow: identity scoped by fixed source, pinned-input scope hash (recomputed against archived scope object, NOT authenticating source), layer and normalized non-nil UUID; accept hyphenated hex with optional paired braces and case difference only. Keep original id/ObjectId/UUID untouched; stricter raw ID consistency, canonical UUID collisions and duplicate OIDs within layer reject; historical same-scope/layer OID reassignment to a different UUID fails closed. Same UUID on distinct layers/scopes not merged. Enforce UTC checked_at and filename-second binding (fraction retained), strict chronological order, exact row count, coherent counter generation; only observed three-counter legacy shape allowed for diagnostic, excluded from strict cohort. Missing/incomplete mixed shape, bool counts, explicit errors or contradictions reject; no fallback to ObjectId for missing UUID. Compare geometry canonical JSON (no semantic topological equivalence) and attributes excluding only technical ObjectId/OBJECTID/UUID fields; unknown non-identifier fields included. No semantic deletion or completed-work claims: absence/return only, continuity reset on scope changes or excluded observations. No gap filling; segment baseline is not a new event. Candidate is deliberately inert; publication_authorized=false always.

| Diagnostic | All archived observations | Strict counter cohort only |
|---|---:|---:|
| Observations / rows | 45 / 997 | 21 / 441 |
| Adjacent transitions | 44 | 20 |
| Matched UUID observations | 973 | 420 |
| ObjectID changes (may overlap content change) | 507 | 231 |
| Technical-only changes | 506 | 231 |
| Non-identifier content changes | 1 | 0 |
| Geometry changes | 0 | 0 |
| Unchanged canonical row | 466 | 189 |
| Observed absence | 3 | 0 |
| First seen after segment baseline / observed again | 0 / 0 | 0 / 0 |

24 distinct scoped/layer UUIDs vs 49 OIDs; zero cross-layer UUID collision observed, no historical OID reassignment. All 997 UUID strings were braced uppercase valid UUIDs; 997/997 raw id/ObjectId consistent. The 24 legacy snapshots lack three reconciliation fields; 21 later snapshots have the complete counter shape. 45/45 agreement with the exact current builder's structural gate (locally extracted timestamp and samrad_snapshot_is_complete functions, no geo dependency imports; 21 accepted). This is structural agreement on this corpus, not proof of actual provider completeness or durable UUID semantics, nor general equivalence of stricter check. One content change in the legacy diagnostic cohort, no classification as a real forest action; 3 absences not deletions. No payloads/UUID values published; aggregate results only. 13 new standard-library unit test methods pass, compile PASS, repeat final replay exact aggregate readback. Reproduce python .github/ci/daily-delta/samrad_uuid_qualification.py <directory> .github/ci/daily-delta/samrad-pinned-inputs.json. Use existing benchmark sibling unchanged. No workflow/source/production/retention modifications, new source or hosted run, or production switch. Next: geometry pool indexed local random-read/restore benchmark including index/overhead; evaluate already retained planned/executed harvest history and their own identity profiles, never assume UUID contract transfers. Production identity and durable externally authenticated receipts, collector reconciliation and explicit canary approval still HOLD. Dedicated plan append avoids central AI_HANDOVER conflicts (23 open PR census, 9 older central-only overlaps, no candidate path overlaps in observed file lists). Fresh main eb4bc7ad2cd9b399a3dc0819438edf820265f73c, existing plan and benchmark unchanged; owner review/merge.


## 2026-12-25 — indexed SQLite history benchmark (disposable shadow)

#2340 verified merged 2fa481d7e67e6e5c5f03cc2ef25565bcaffb152e; protected source history still c317e0c953b3cc877ea6b668e19b912c1d47a4bb. Reused the same 45 local copies using pinned-input manifest and exact original gzip/Git blob verification (18,038,753 bytes); existing benchmark and UUID qualification siblings unchanged. No new source or archive fetch. Local disposable stdlib SQLite DB created exclusively in a temporary directory, transaction, foreign key/integrity checks, read-only reopen, no WAL/journal sidecar after close. Original files untouched, database removed with temporary directory and NOT published. Aggregate-only results/code/tests added. No workflow, collector, production database or retention switch.

Prototype: exact expanded JSON checkpoints every 15 observations or scope transition; full OID-keyed raw-feature frames unchanged in semantics, separate keyed compressed geometry objects; index UTC day/timestamp and shadow scope/layer/UUID identity with consecutive observation intervals keyed by semantic content (plus strict counter cohort). Each interval is a range of observation sequence numbers, not invented daily coverage; absence, noncontiguous scope and strict/legacy boundary split intervals. All raw metadata/order/technical ID changes remain in the frames. UTC date lookup returns only actual observations, including multiple on same day, nothing on absent dates. Cross-scope/reversed endpoint comparison rejected, other comparisons are diagnostic only. Checksum and bounded (max 15 frames) reconstruction from nearest checkpoint; geometry primary-key lookup only for required distinct final geometries, no full historical pool scan. Read-only DB query, frame and geometry hash, exact expanded SHA-256 and reconstructed metadata validation. No authenticated external anchor/signatures or malicious coherent DB rewrites defense; physical durability, production rights, source completeness and external backup not established. No spatial index, as-of interpolation or calendar backfill. Legacy observations are retained but not promoted.

Final measured SQLite file **614,400 bytes** (150 x 4096-byte pages), including B-tree indexes, metadata/page slack; compressed frames + geometry payloads 518,714 bytes, remainder 95,686 bytes. 96.594% hypothetical replacement reduction vs 18,038,753 bytes original gzip, 29.36x smaller; prior packed format 522,065 bytes did not include an actual SQLite file. 45 observation rows, 24 geometry rows, 24 identity rows, 46 semantic/cohort intervals representing all 997 feature observations. 45/45 byte-exact expanded JSON restores in shuffled deterministic order with fresh read-only DB connection per target, up to 15 frame applications and 24 geometry lookups. 35 UTC observation dates plus 17 missing dates verified without filling gaps (52-day span); all 24 object histories and 997 observations independently compared against original row semantics. First/last endpoint diagnostic: 21 matched UUID, one content change, 20 technical-only, three observed-only-first, zero observed-only-last, strict_endpoints=false; not deletion or actual forestry-action inference. Query plans search date index and unique scope/layer/UUID index plus interval primary key; no temporary date sort in final variant.

One local warm-cache benchmark, not a cold OS cache/hosted/customer latency or billing claim: build 14,688.5 ms; full indexed random restoration p50 168.8 ms / p95 231.8 ms includes read-only connection and JSON/metadata/digest checks; direct gzip expansion p50 4.4 ms (simpler operation, byte equality checked, no equivalent indexed reconstruction cost). Indexed metadata-only date lookup p50 9.4 microseconds, object interval lookup p50 8.3 microseconds (same open DB, tiny pilot; no geometry materialization). Final actual DB size includes index and page overhead but excludes raw originals, replication, backup, filesystem allocation, authenticated custody and production operating costs; retaining originals PLUS derivative increases actual storage. No claims of nationwide savings, lifetime UUID stability or production scalability. Ten stdlib tests PASS and py_compile PASS; negative cases include duplicate DB creation, read-only writes, frame/geometry tampering, malformed checkpoint or strict metadata, source OID reassignment, absent day/multiple same-day observations, absence/return and scope discontinuity. Reproduce python .github/ci/daily-delta/samrad_indexed_history.py <directory> .github/ci/daily-delta/samrad-pinned-inputs.json. Results and code only, no raw features, UUID values or DB artifact published.

Next: shift to existing planned/executed harvest history and reuse their existing production storage mechanisms before adding anything. Main read-only tree census (not input data inspection) finds data/snapshots 865 paths/312,980,945 bytes and data/national/snapshots five paths/303,262,056 bytes; these are repository tree byte sums, not source-specific independent completeness or deduplicated disk usage. Select bounded authoritative historical cohorts, inspect existing harvest_disk_delta/harvest_payload_delta/completed_snapshot_store etc. and identity contracts before benchmark; do not assume Samråd UUID semantics apply. Source collection/production identity, externally authenticated receipt retention and explicit canary approval still HOLD. Dedicated PM-033 plan append (24 open PR census including fresh #2341 (PM-036 files and central handover only; disjoint candidate paths), nine older central-only overlaps, no candidate path overlap), exact current base 2fa481d7e67e6e5c5f03cc2ef25565bcaffb152e, no auto-merge.


## 2026-12-25 — regional harvest archive census and bounded real delta-payload pilot

#2342 verified merged b7947bed060c7876691f3f317b4553c492a08722. Same Samråd protected seed c317e0c953b3cc877ea6b668e19b912c1d47a4bb; protected regional ref 501b7e115bed2cefdc765f8a4518ee6a11a6114e (commit date 2026-12-10T22:42:59Z). Nontruncated Git tree: 459 planned JSON paths /87,903,989 bytes, 458 completed gzip paths /233,416,278 bytes, 917 distinct Git blobs /321,320,267 path bytes total, 40 observed UTC dates for each from Oct 24 to Dec 10 (48-day span). 52 regional files absent on main; zero conflicting shared path/blob pairs. These are repository tree byte sums, not Git pack physical size or complete source-observation reconciliation. Do not lose the 52 originals; protected branch is the authoritative retained regional path inventory. No mutation. Main national manifest schema 2 status complete as reported, snapshot 20261202T180727Z, 133,809 records; metadata-only no fresh national restore. National `national-monitor.yml` separately schedules 1st/16th 05:47 UTC; workflow-specific run listing unavailable via connector, no claim of actual execution or national completeness today. No access to private national backup/ZIP/Azure/OneDrive. Relevant previously documented private ZIP observation planned for Dec 26, separate authority.

Critical daily USP gap: current .github/workflows/monitor.yml is manual-only dispatch and requires confirm_network_ready=true; active workflow definition is not an active daily schedule. SOURCE_STATUS documents Dec 12 accidental run 48995386332 after #1301: history restore passed (459/458), Skogsstyrelsen TCP/HTTPS ConnectTimeout, no snapshot write; fix removed automatic triggers. Last retained regional date Dec 10, not current daily history. Respect existing HOLD; do not dispatch or change schedule/timeout/retry. Need separately approved bounded source/network readiness and rights checks before controlled canary, publication, then daily continuity/coverage and gap alerts. Do not infer missing dates as unchanged. Samråd archive last Dec 23 retained on protected seed (not daily coverage claim).

Existing production storage: scripts/snapshot_store.py uses planned feature-delta-v1, 30-day checkpoints, id/OBJECTID/Beteckn fallback; scripts/completed_snapshot_store.py uses completed-feature-delta-v1, same checkpoint interval, gzip and smaller-full selection, existing content hash excludes technical id/OBJECTID and multiset rekey handling. Reuse rather than duplicate. Regional Git branch already append-only; existing national harvest_disk_delta/harvest_payload_delta separate verified/synthetic baselines. Existing early planned chain: pinned Oct 24 21:54:34 full checkpoint, 22:04:13 and 22:21:34 deltas; 3/3 reconstructed by exact existing snapshot_store reader, independent feature-id/hash map equality (164 unique records each), identical scope and two zero-change deltas. Early completed checkpoint 20261024T220425Z (6,217,018 bytes) connector read failed; two successor deltas readable and zero-change, but NOT full-state replay. No retry or alternate private source. All thirteen successfully obtained public regional original blobs verified exact Git blob identity and bytes, eight selected for payload benchmark; early pins and missing checkpoint in regional census.

New offline payload benchmark selects four files per source: two large changed-payload deltas from Dec 8 and Dec 10 and two Dec 10 zero-change successors. Both planned changed files each 161 added/161 removed/0 updated (164→164 reported); both completed each 1057 added/1057 removed/1 updated (1631→1631 reported). Exact payload set/disjoint operations/counts and supplied attributes/geometry hashes verified, source scope compared (completed declared fingerprint and archived metadata, not full query recomputation). Within each pair of large delta payloads, content multiset overlap excluding technical id/OBJECTID = 161/161 planned and 1058/1058 completed; geometry multiset overlap same. This is diagnostic payload overlap, NOT a direct matching of entire prior/next states, a stable ID proof, or semantic deletion/felling/rekey event claim. The actual predecessor chains of December delta files not read; do not claim state reconstruction or rewrite prior classifications.

| Selected existing delta payload files | Existing bytes | gzip same expanded content | pooled geometry + gzip frames + manifest |
|---|---:|---:|---:|
| Planned (4) | 1,742,087 | 478,170 | 412,533 |
| Completed (4) | 9,243,405 | 9,243,405 | 4,815,777 |

76.3% planned reduction vs existing uncompressed JSON (only 13.7% additional vs simple gzip); 47.9% completed vs existing gzip. 322 geometry occurrences ->161 unique planned, 2116 ->1058 unique completed. 8/8 exact expanded archive-file byte reconstruction, includes compressed manifest and geometry pool but excludes SQLite/index/storage engine, backup, originals, physical Git packing, CPU, authentication and random-read overhead; no original gzip byte-stream reconstruction and no production storage reduction. Reproduce python .github/ci/daily-delta/harvest_delta_payload_benchmark.py <directory> .github/ci/daily-delta/harvest-regional-payload-pins.json. Six stdlib methods PASS and py_compile PASS. Only aggregate results, public pinned object metadata and code/tests, no raw features/UUIDs/coordinates published. No new live source calls, private access, hosted dispatch, dependency installation, production/workflow/retention changes. Next: qualify bounded full base-chain replay and lossless indexed/pool format per source, with existing archive tools, plus separately owner-approved tiny network/readiness diagnostic proposal to restore actual daily continuity. Production activation and external durable authenticated receipt store remain HOLD. Dedicated PM-033 plan avoids central overlap; fresh main bc8aa00d47dbab3e8c2196b369ef5940f78ce509; #2344 PM-036 disjoint candidate paths, 24 open PR census, nine older central-only overlaps, no candidate path overlap. No auto-merge.
