# NATURE-SNAPSHOT-RECOVERY D1.4 — disposable durable compaction and bounded restore

**PASS for this local synthetic, single-compaction generation-switch rehearsal only.** 2026-12-27. [#2553](https://github.com/dahlinrobert-lgtm/Skog/pull/2553) verified merged at `66af2a27ba3a8d5ae5ca1849e1a26cf866ab3e5a`. [D1.3](LANSSTYRELSEN_DIARY_DELTA_D1_3_2026-12-27.md) remains the capacity experiment; [P1c.0a](LANSSTYRELSEN_NATURE_P1C0A_RIGHTS_AND_SYNTHETIC_DECODE_2026-12-27.md) remains a separate purpose/transport gate. Real source, custody, retention, privacy, production and release HOLD.

## Scope and design

New [module](../scripts/diary_delta_durable_compaction_rehearsal.py) and [tests](../tests/test_diary_delta_durable_compaction_rehearsal.py) reuse D1.3's exact synthetic archive format, bounded gzip/JSON, original ordered observation pins, complete history/checkpoint audit and D1.1 independent projection fold, without modifying either. No B3/B4 admission or source transport is introduced. One complete disposable cohort of 32 initial cases, 32 attempts, 40 per mille scheduled churn: 30 admitted / 2 quarantined, 34 last-observed cases. Anchor created from originals before compaction and supplied independently to worker/recovery; in this fixture SHA-256 `211b660342e0df6912bd9cb2cf74c492370fdd79616d4a8a482e907b4654ed64`; projection `a4151e2eb2f082ca58af5233dbf3c584ef21abf5b15fa209d92f49680bd30c8c`. Same-author, same host, temporary fixture, not authenticated cross-host anchor, real custody or independent permanent backup.

Retain full canonical observation archive and original delta7 generation. Create new delta30 candidate in a unique directory, audit every original observation pin, all checkpoint contents, final projection and exact declared file inventory. fsync every candidate file and directory plus parent before publishing. SQLite DELETE rollback-journal, synchronous EXTRA; a transaction inserts immutable generation receipt and compare-and-swap singleton active revision 0→1 together. Final audit under write transaction before commit. Recovery reads committed catalog transactionally and verifies both original and all catalogued generations against their persisted manifest hashes plus the separately supplied original anchor. No latest-directory discovery or automatic fallback on corruption. A completed retry returns REPLAY; incomplete candidates remain unreferenced and quarantined, not deleted or reused. No pruning, migration, source semantics change or new notification authority.

Limits: generated paths only in trusted fresh temporary root; no hostile concurrent filesystem writers/symlink race defense, multiprocess writer contention proof, service deployment or general transaction protocol. One supervised writer/recovery at a time; CAS is a defensive condition, not a proven distributed lock. Catalog not cryptographically authenticated. Process-exit recovery is not power-loss, storage controller durability, remote filesystem, distributed consensus or crash-at-every-instruction proof.

## Local resource controls

Spawned POSIX worker applies hard OS address-space 512 MiB, CPU 8 s, max individual file 32 MiB (RLIMIT_AS/CPU/FSIZE); parent kills still-running worker after a 15 s join deadline. Same limits on full recovery worker. Explicit probes: 1 GiB allocation rejected, 1 KiB file cap enforced against attempted 2 KiB write, separate 1 s CPU busy-loop terminated, sleeping worker killed at 0.5 s test deadline. CPU probe uses lower limit than normal worker; probes are artificial. Parent startup/kill/join overhead is not a hard end-to-end wall guarantee; limits per worker, no hard total disk quota, aggregate host RSS, process-tree isolation, network limits or Windows equivalence. Inventory admits at most four candidate directories and 96 MiB aggregate known file lengths before/after build, not a hard write quota; D1.3 compressed/decoded/structural bounds still apply. Fixture creation and direct measurement helper not resource-isolated; supervised publication/recovery tests are. Limits are not a production capacity recommendation.

## Actual local process exits

| Exit boundary | Reopened active revision | Unreferenced candidate | Subsequent attempt |
|---|---:|---:|---|
| Artificial partial segment (two gzip header bytes) | 0 | 1 | publish new candidate |
| Build completed, before audit/fsync | 0 | 1 | publish new candidate |
| Complete audit and fsync, before transaction | 0 | 1 | publish new candidate |
| After catalog insertion/CAS, before commit | 0 | 1 | publish new candidate |
| After commit, before response | 1 | 0 | exact replay |

All five spawned processes actually exited with code 73. Partial-build case explicitly creates a deliberately incomplete synthetic segment before exit; not random process termination during the real compressor. Every recovered history/projection matches original anchor; full and delta7 file hashes unchanged in every successful recovery case, including after retries. Missing older segment HOLD despite checkpoint; corrupt active HOLD without implicit fallback; wrong anchor HOLD; candidate limit HOLD without automatic cleanup. Resource failures do not update active revision. Production/deletion flags false.

## Byte comparison (small fixture, no real-data extrapolation)

Separate local direct measurement on exactly the cohort above: actual file lengths including generation index/checkpoints, not allocated/billed bytes.

| Item | Bytes |
|---|---:|
| Full canonical archive | 215801 |
| Original delta7 | 81709 |
| Compacted delta30 | 32530 |
| All retained files before switch (includes catalog and external anchor) | 320623 |
| All retained files after switch | 353153 |

Delta30 is 60.19% smaller than delta7 for this fixture; retaining all original and compacted copies increases total footprint by 32530 bytes (10.15%). No claim of realized total storage savings, production retention period, Git packing savings, actual diary size, or cost reduction. D1.3 larger comparisons remain separate. Retention/cleanup requires separate rights, restore/availability and owner decisions; this rehearsal deliberately performs no destructive compaction.

## Verification and next

12 new +203 prior local tests = **215/215 PASS**, compileall PASS. 32 referenced code/test blob IDs verified against main (unchanged); local Python 3.12.16 Linux. Tests include 5 actual abrupt process exits, successful publish/replay, wrong anchor, corrupt historic/active prefix, candidate budget and four resource probes. Existing regression groups: 94 diary +69 observation +40 Länsstyrelsen. No hosted CI result claimed.

Next: **P1c.0b** owner decision whether to submit unsent narrow Life2Taiga purpose-rights query; separately qualify hard method/route/decoder process limits on synthetic bytes (this POSIX archive worker is not that transport qualification). D2.5b remains unscored pending independent reviewer. Further D1.4b only if needed: independently authenticated external anchor and controlled concurrency/power-loss/retention design, no real migration. Actual C1c/P1c/P1d/DERIVATIVE-C/RELEASE-D HOLD, source/data overview unchanged. No source requests, private storage, new data, deletion, workflow or production changes.
