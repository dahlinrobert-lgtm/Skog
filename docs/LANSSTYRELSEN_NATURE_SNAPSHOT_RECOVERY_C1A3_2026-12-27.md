# NATURE-SNAPSHOT-RECOVERY-C1a.3 — diary historical Git tree metadata census

Status: **PASS for 20/20 successful diary output commits and 60/60 file
metadata entries. Full raw custody, personal-data handling, source-method
clearance, replay and release remain HOLD.**
[#2526](https://github.com/dahlinrobert-lgtm/Skog/pull/2526) verified merged
`20ab7ee078e40837988e231274afc7e53f1e8c13`. Three main status docs read.
[C0 manifest](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C0_MANIFEST_2026-12-27.json)
blob `99ed7c8e450ea5d739f3b226b2b166fd5f825c08`; [Life2Taiga C1a.2 receipt](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A2_MANIFEST_2026-12-27.json)
blob `c15c1998626d4476f1f2d6ec0271202470c7b220`. No raw blob/patch/source/private
Drive/artifact access, ref pinning, production or source-data writes, schedule
changes, data PR merges or external contact.

## Scope and actual metadata checks

Exact 20 successful diary output commits from unchanged C0, chronological UTC
observation order. Excludes the failed run 49683211652 / diagnostic artifact
16946703415, which has no verified output commit. First canary run 47854457593
at `a6c2305d2466c1ac3b1e619df936a88a79f36794` matched both prior report and
history pins before remaining 19 checked. Git Data commit metadata and three
nonrecursive tree GET per run via GitHub integration (root→data→lansstyrelsen-diary),
exactly 80/80 preregistered metadata GET successful, no retry/fallback/STOP.
Validate returned SHA, truncated=false, exact unique paths, ordinary file mode
100644/type blob and strictly positive integer length; no content/encoding
fields in tree entries. Directory listings include other entry metadata
but not retained here. No blob or patch requested. 40/40 prior report/history
blob pins match. Newly identified 20 state blob IDs and all 60 byte lengths.
[Machine-readable exact metadata receipt](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1A3_MANIFEST_2026-12-27.json)
records every output/tree/path/mode/ID/length and explicit scope. No raw
SHA-256, independent Git hash, bytes or content validation, availability
guarantee, privacy conclusion or recovery claim. No new code/test suite;
earlier synthetic B4 69/69 not rerun.

## Results and capacity implications

| Path (relative to data/lansstyrelsen-diary/) | Entries | Unique Git blobs | Unique/logical bytes | Per-file min–max bytes |
|---|---:|---:|---:|---|
| state.json | 20 | 20 | 164,582,850 | 7,990,770–8,405,185 |
| last-run-summary.json | 20 | 20 | 107,727 | 5,384–5,387 |
| events.jsonl | 20 | 20 | 537,987,628 | 26,675,311–26,976,350 |
| **Total** | **60** | **60** | **702,678,205** | — |

No exact duplicate object IDs across the 60 diary objects. No overlapping
blob IDs with the Life2Taiga 79 unique blobs. Combined metadata inventory:
47 successful output commits, 141 file entries, 139 distinct Git blobs,
713,180,259 logical / 712,819,169 unique bytes. Life2Taiga 10,140,964 unique
bytes; diary 702,678,205; these are catalog sizes, not a transfer budget
or evidence that every file is recoverable. Git object retention unguaranteed.

The earliest diary tuple is 34,840,733 advertised bytes,
latest 35,364,835; a single history blob can
approach 27 MB. Whole-state and cumulative history snapshots dominate volume.
No assumption of prefix/append-only parity from unique hashes or file lengths;
distinct state/history IDs do not prove independent changed cases. Future
dedup/incremental archiving only after raw identity and independently verified
prefix/transition semantics, retaining exact originals and no invented dates.
20 successful UTC dates Dec 7–27, missing Dec 15 remains; Dec 16 failed
diagnostic separate from verified success. Source coverage and privacy
remain HOLD (C0); no new diary collection.

Separate diary artifact metadata from A (12,401,572 advertised bytes total)
is not full Git state/history; no current availability or ZIP integrity
check. Life2Taiga A2 report ZIP mismatch remains; #2513 27 exact report copies
40,430 bytes with matching prior storage metadata, no independent raw readback.
Neither 52 unique Life2Taiga state/history blobs nor 60 diary blobs have
verified private custody. Earliest previously stated ZIP expiries Life2Taiga
Dec 30 20:45:56 CET, diary Jan 6 16:37:49 CET, not freshly checked.

## Updated order

1. **C1c.0 (next, offline planning and synthetic transport/identity rehearsal
   only):** consolidate exact canary tuples from C1a.2 and this receipt:
   Life2Taiga earliest zero-change + Dec 3 first changed candidate,
   separate from diary one successful candidate. Compare existing approved
   storage/transport capabilities with actual compressed/uncompressed and
   diary file sizes; qualify exact Git blob identity, bounded raw streaming,
   total bytes, timeout, no fallback/retry, private create-only destination,
   checksum receipt and independent restore. Synthetic test bytes only;
   no real reads, uploads, new private resources, rights/privacy clearance
   or transfer exception. Prefer small Life2Taiga before large diary; diary
   report-only or state/history separately scoped, no personal fields in
   public logs/commits. Prepare exact owner decision packet (purpose,
   rights, access, retention, destination, costs and STOP).
2. **C1b optional original report ZIP quarantine:** prior expiries as above;
   not required for historical Git report custody, distinct owner decision
   and scope; previous mismatch retained. No re-download authority.
3. **C1c.1 Life2Taiga real canary**, then separately **C1c.2 diary** only
   with explicit rights/method/privacy/owner approval and qualified transport/
   private target; no assumption of bulk release. No current source requests.
4. **C1d / DERIVATIVE-C / RELEASE-D:** isolate replay, verified history and
   coverage, independent restore and integrity anchor, downstream provenance
   and customer/deployment only separate approval. Actual routine collection
   and existing data PRs remain separately gated.

Preflight: 24 observed open PR file sets, new #2525 overlaps AI_HANDOVER;
older central overlaps remain REVIEW. No active C1a.3-specific target
overlap. Stage standalone evidence and manifest; central C1a.3 integration
deferred until #2525 terminal and fresh preflight (prior conflict policy).
