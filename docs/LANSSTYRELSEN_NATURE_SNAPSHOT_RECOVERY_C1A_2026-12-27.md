# NATURE-SNAPSHOT-RECOVERY-C1a — Life2Taiga exact three-run tree metadata canary

Status: **PASS for 3/3 predeclared Git output trees and 9/9 file metadata
entries; payload identity/semantic replay, real custody, rights and release HOLD.**
[#2523](https://github.com/dahlinrobert-lgtm/Skog/pull/2523) verified merged
`dfc9f7b9ab855578de56a39a19344582745597c7`.
[C0 plan](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C0_2026-12-27.md) and
[manifest](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C0_MANIFEST_2026-12-27.json)
unchanged at current main `7b1ac4cca1bce1442e71e596015a74bc83e274f5`; three central main
documents re-read. No raw blob/patch download, source requests, private Drive,
artifact access, ref pinning, scheduling, code or source-data writes.

## Route and observations

The generic GitHub connector read supports exact Git Data REST URLs even
though no dedicated tree-list tool was present. Used only
`GET /repos/dahlinrobert-lgtm/Skog/git/commits/{output_sha}` and
`GET /repos/dahlinrobert-lgtm/Skog/git/trees/{tree_sha}` (nonrecursive).
Git commit metadata binds output SHA to root tree. Traverse root → data →
lifetaiga-naturvardsatgarder → history; select only current.json.gz,
latest-report.json, history/events.jsonl. Tree responses necessarily include
other entry metadata for the traversed directory; no other entries retained
here, no contents or patches requested. 15 successful GET total (3 Git
commits + 12 trees), one call per object per run, no retry/fallback. Verify
returned SHA, truncated=false, exact unique path, expected ordinary-file
mode/type and positive integer byte size. No `content` or `encoding` fields
in the tree entries. No raw data retrieval. First exact canary 46498673318
passed both pre-existing report/history pins; then remaining two checked.
All 6/6 report/history Git blob pins and 3/3 report sizes (A2B) matched.
Three newly observed current.json.gz Git blob IDs and byte lengths were
previously null in C0. This is GitHub-reported metadata, not independently
recomputed SHA-1/SHA-256 of payloads nor proof that a future blob read will work.

## Exact metadata receipts

All paths relative to `data/lifetaiga-naturvardsatgarder/`. Git IDs below are
blob SHA-1 identifiers, not SHA-256 of raw bytes. Bytes are provider tree sizes.

| Run ID | Path | Git blob SHA | Bytes | Mode/type |
|---|---|---|---:|---|
| 46498673318 | `current.json.gz` | `722061b63e5605a897a0d9507b4ef45e4b6f4ac8` | 360207 | 100644 / blob |
| 46498673318 | `latest-report.json` | `3055cae1652c9a3ff188ae6de911d77bf6a00b34` | 1640 | 100644 / blob |
| 46498673318 | `history/events.jsonl` | `2711b54948867de49f0355bf7e41c427ccf1dfe9` | 883 | 100644 / blob |
| 47065677262 | `current.json.gz` | `2235675e20edf0facb019a3beb64756b369edcd9` | 362038 | 100644 / blob |
| 47065677262 | `latest-report.json` | `92b68ddc1969f7e18f5bc5fc402af2f24e450186` | 1486 | 100644 / blob |
| 47065677262 | `history/events.jsonl` | `c548054cdfe6c2bda1c0e4ab108716af192b5150` | 27541 | 100644 / blob |
| 52119538033 | `current.json.gz` | `b47c4fe60f50bb2915df23360e8b62d99368edee` | 362036 | 100644 / blob |
| 52119538033 | `latest-report.json` | `d2a79c23cf8f51a28a92b5e860b0e7ded8849c5c` | 1486 | 100644 / blob |
| 52119538033 | `history/events.jsonl` | `86ed2495a4de38cfd28a1c1e40082e858d44413d` | 27541 | 100644 / blob |

| Run ID | Output commit | Root tree | Data tree | Source tree | History tree |
|---|---|---|---|---|---|
| 46498673318 | `21eee9bcdf66349c93efbe74cced819d019959ae` | `a2448637593660d211be6e5ce7f96e47cf946471` | `275a0b361315f72d02c686e1a133874584ad02f2` | `79b767c5e5d72ad7d566479537d309168d7c5559` | `abc45b744b7c217c7f37a30a3585d58b920a3969` |
| 47065677262 | `425d5f02b005ad968dc09ce6760316cf5c2c5fc5` | `7c6ba8f3530bb396fb1b00cd238e119f1eb73788` | `c9222bf732a4e058bb7c2ee1d64a8bc0634f24be` | `e300f9a6d990c0c3d4ffc792dfd7cb10a149d3de` | `cf74b218969b56beb5f9f3c2669f5e71fdb13ebd` |
| 52119538033 | `caef13d5ec03ab940c34db434b23e99d46b8cb11` | `fd46dfe1506767fd5bde330f4fe79f98d5abb5d6` | `3d592e682a7638e09b2dd1120f479c024852a0a3` | `ee2c313317d2c856aa781a760fb12de97d01e81c` | `9697a8535470be2a3bfbda130897bc33c231d674` |

| Observation UTC | Tuple bytes | Prior report |
|---|---:|---|
| 2026-11-30T19:45:51.474346+00:00 | 362,730 | 0 changes |
| 2026-12-03T08:21:16.159885+00:00 | 391,065 | 17 baseline-relative event rows |
| 2026-12-27T14:02:15.320421+00:00 | 391,063 | 17 baseline-relative event rows |

9 distinct blob IDs; 1,144,858 bytes in the three tuples; full snapshot
compressed blobs 1,084,281 bytes, reports 4,612 and history 55,965. These
are observed sizes only, not authorized transfer budget. Three snapshot
blob IDs differ, including Dec 3/27 whose history event payloads were
previously equivalent after removing observation time. No inference of
physical changes or even distinct feature content from compressed blob IDs
or byte lengths: gzip and embedded observation time may differ. No
decompression or semantic comparison performed; zero-change snapshot time
may predate report time by design (C0). No claim of 27 full snapshots yet.

## Next order

1. **C1a.2 (next, metadata-only):** separately stage the remaining 24 exact
   Life2Taiga output commits from unchanged C0 manifest (exclude the 3 above).
   Same Git Data route and paths; max 5 GET per run, max 120 metadata GET,
   serial run admission, no retry, stop on first missing/mismatched path,
   truncation, nonordinary blob, unexpected payload, permission error or
   report/history pin mismatch. Reconcile all sizes against A2B, compute
   distinct compressed-state IDs, reuse equivalence and exact aggregate
   bytes; no blob read. Historic Git object retention remains unguaranteed.
   This gives a meaningful bounded target for a later real-data decision.
2. **C1b optional original report ZIP quarantine:** prior earliest expiry
   Dec 30 20:45:56 CET, not freshly checked. A2 mismatch unchanged;
   27 report-only Git copies already preserved (#2513), no original ZIP
   custody or retry authorization. If no separate owner approval, preserve
   metadata and do not read ZIPs.
3. **C1c real state/history/diary custody:** separate explicit rights/method/
   privacy and owner decision, exact proven transport and private target.
   No acquisition pending these decisions; no customer distribution.
4. **C1d / DERIVATIVE-C / RELEASE-D:** isolate replay, independent validated
   restore, geocoding/timeline provenance and customer/deployment gates.
   Existing data PRs remain unapproved. No new routine source collection.

No code change/new test suite: actual metadata verification above; B4's prior
69/69 remains synthetic, not rerun here. 23 observed open PR file sets checked,
nine older handover overlaps REVIEW; no active target overlap observed.
#2522 terminal; central B4/C0/C1a additive checkpoints now staged together,
prior central files preserved.
