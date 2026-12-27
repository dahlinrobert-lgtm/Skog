# NATURE-SNAPSHOT-RECOVERY D1.3 — synthetic capacity, compaction and recovery

2026-12-27; **PASS for bounded generated canonical observation archive comparisons only. Actual source custody, acquisition, rights/privacy, retention, migration, production storage and release HOLD.** [#2541](https://github.com/dahlinrobert-lgtm/Skog/pull/2541) verified merged at `59b11184b6ceab7978124ddc362e6780d780cc7e`. [D1.1](LANSSTYRELSEN_DIARY_DELTA_D1_1_2026-12-27.md), [D1.2](LANSSTYRELSEN_DIARY_DELTA_D1_2_2026-12-27.md), [D2.2b](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2B_2026-12-27.md) remain unchanged. No real data, original ZIP/raw custody, private resources, costs, source requests or workflow changes.

## Experiment and boundaries

New [module](../scripts/diary_delta_capacity_rehearsal.py), [tests](../tests/test_diary_delta_capacity_rehearsal.py) and [exact aggregate benchmark receipt](LANSSTYRELSEN_DIARY_DELTA_D1_3_BENCHMARK_2026-12-27.json), SHA-256 `065761f92d36f0da2fcf834c38cdd14eaa84f3a7c44cd62161e7d490bffee6c4`. Two deterministic larger cohorts, 1,600 initial synthetic cases in four abstract counties × three abstract phrases, 45 attempts over 46 artificial dates (one gap), overlapping matches, varying description length and deterministic tokens, 5 or 40 per mille scheduled changes (8 or 64 selected existing cases/attempt), revisions, non-title changes, explicit reversion, two new cases, temporary search absence, missing row and explicit request failure. Not fitted to actual source population/churn/entropy. 93,714 logical rows per cohort (includes duplicate query memberships/quarantines), 42 admitted and 3 quarantined, 1,602 latest observed cases, 1,600 baseline-only first_seen/2 later first_seen, 346/2,754 observed changes. No initial notification or deletion. Full comparator is exact **canonical synthetic observation**, not noncanonical transport/page bytes, cumulative production state/events or Git disk/billing size. Rich canonical rows exceed B3 token model, so reuse D1.1's synthetic classify/pack/restore plus independently checked projection fold; this does not extend or bypass B3/B4/D2.2b admission, is not a new source authority.

All variants retain every attempt, full receipt/disposition and ordered query/page/ordinal memberships, including quarantine. Full: independent gzip per attempt. Delta: version dictionary local to each self-contained segment plus membership; 7-attempt group with checkpoint at each full boundary (6), and actual create-only compaction of verified delta7 into new 30-attempt group and one checkpoint (no source reread for compaction). Whole delta: one 45-attempt segment plus index, no checkpoint. Checkpoint stores materialized last-observed state/history/receipts/revision, not replacement for earlier evidence. Same gzip level 6/mtime=0. Matched full grouping controls also compress all canonical full observations in 7/30/45 groups; compare **payload only**, not indexed archive. No pruning. Both original full and precompaction delta7 file hashes verified unchanged after other outputs; all are disposable generated stores cleaned up after trial, not actual original-data deletion.

External-to-archive fixture anchor: ordered SHA-256 of every original canonical run, checkpoint projection digests and final projection digest, generated from original observations before transformation, saved as a separate exact pinned file (3,648 bytes each). Restore validates against independently retained caller pin, checks contiguous segment ranges and each original run digest; full history replay checks all historical checkpoint contents and final result. Final result equals unchanged D1.1 fold oracle on full original runs. Checkpoint+tail validates checkpoint pin and tail only, so **cannot certify intact historic prefix**: test removes earlier segment, checkpoint restore succeeds but full audit HOLD. Same-process synthetic independent copy, not authenticated provider/cross-host durable or WORM anchor. No power-loss/atomic publishing or source admission claim; create-only local files, no destructive compaction/retention. 
Bounded local readers: 32 MiB compressed, 64 MiB uncompressed single gzip member with output limit (reject over-limit, truncated/trailing/concatenated members), 1 MiB index/anchor, bounded fixture dimensions and per-run ≤3,000 rows, ≤6 pages/unit and ≤100 slots/page, typed version/ref/receipt checks before D1.1 restore. 2,000 initial cases/60 attempts maximum declared; combinations may exceed decoded cap and fail. These are byte and structural guards on generated/trusted files, not hard total RSS/CPU/deadline/wire/storage quota or hostile database/JSON parser qualification.

## Local measurements

Python 3.12.16; two larger trials, byte totals are actual file **lengths** including segment files, checkpoints and index, excluding separately retained identical 3,648-byte anchor per scenario, not filesystem allocation/physical writes or billed cost. Checkpoints include state and event history, can dominate short-segment size. Original full per-attempt gzip comparator is stronger than uncompressed full.

| Model | Low churn bytes | Higher churn bytes | Reduction vs same-cohort full (low/high) |
|---|---:|---:|---:|
| Full daily + index | 16,778,486 | 16,961,164 | — |
| Delta 7 + 6 checkpoints | 8,158,826 | 9,291,222 | 51.37% / 45.22% |
| Compacted delta 30 + 1 checkpoint | 4,564,791 | 5,225,719 | 72.79% / 69.19% |
| Whole delta 45 + index | 3,840,637 | 4,376,156 | 77.11% / 74.20% |

Matched grouping gzip payload (exclude index, checkpoints and external anchor):

| Group size | Low full / delta bytes | Higher full / delta bytes | Reduction (low/high) |
|---|---:|---:|---:|
| 7 | 16,761,159 / 5,922,989 | 16,944,000 / 6,398,709 | 64.66% / 62.24% |
| 30 | 16,759,518 / 4,187,968 | 16,942,278 / 4,712,848 | 75.01% / 72.18% |
| 45 | 16,759,207 / 3,840,383 | 16,941,890 / 4,375,901 | 77.08% / 74.17% |

Grouping full gzip hardly reduces this fixture's payload; version dedup adds substantial reduction even at same segment size. Actual 7-checkpoint vs 30-checkpoint gzip overhead low 2,233,927 / 376,292 and higher 2,890,603 / 512,340 bytes. More frequent state copies trade space for projection restore time. Do not extrapolate to 702,678,205 historic logical Git object bytes or actual volume/cost.

Warm local single samples (seconds; lower/higher churn; unisolated executor, regression tests may overlap during early benchmark, no cold cache/physical write/SLA or uncertainty estimate):

| Model | Build low/high | Full history audit low/high | Checkpoint + tail projection low/high | Last-attempt retrieval low/high |
|---|---:|---:|---:|---:|
| Full | 2.433 / 2.270 | 2.120 / 1.807 | 2.197 / 1.936 (no checkpoint) | 0.042 / 0.047 |
| Delta7 | 4.226 / 4.089 | 2.008 / 2.356 | 0.185 / 0.239 | 0.135 / 0.146 |
| Delta30 | 3.989 / 4.146 | 1.714 / 1.708 | 0.613 / 0.707 | 0.504 / 0.565 |
| Whole | 3.559 / 4.085 | 1.605 / 1.819 | 1.533 / 1.708 (no checkpoint) | 1.381 / 1.407 |

Build time full excludes generator time (includes validation/encoding/state anchor calculation; final index/anchor writes outside per-attempt timing); delta includes read/verification of input and construction of state/segments/checkpoints. Last-attempt retrieval validates complete containing segment; checkpoint restore validates only checkpoint plus tail (3 attempts after boundary 42 for delta7, 15 after boundary 30 for delta30), not entire prior history. Full audit includes history and historical checkpoint verification. Same final projection and per-attempt hashes verified in each variant, original byte pins unchanged; exact aggregate receipt records source pins and all measurements. 30 is attractive middle-ground in this fixture, 7 lower projection latency, full fastest random single-day read and whole smallest but most expensive single-day read. No production segment size selection; evaluate required recovery SLA, retention, anchor persistence and actual distribution before decision.

## Verification and next

12 new +139 regression = **151/151 local tests PASS**, compileall PASS. 21 existing regression source/test/fixture Git blob IDs verified byte-identical on reviewed main. Two large final trials above completed; small tests check exact restoration/compaction, byte preservation, quarantine/no initial notification/no inferred removal, decompression bounds and single-member, rehashed observation/membership/checkpoint rejection, external anchor mismatch, bounded slot declaration, missing segment/index, checkpoint prefix distinction. No hosted CI claim.

```sh
PYTHONDONTWRITEBYTECODE=1 python -m scripts.diary_delta_capacity_rehearsal
PYTHONDONTWRITEBYTECODE=1 python -m unittest tests.test_diary_delta_capacity_rehearsal tests.test_diary_nature_title_holdout_rehearsal tests.test_diary_incremental_cursor_rehearsal tests.test_diary_delta_checkpoint_rehearsal tests.test_diary_delta_storage_rehearsal tests.test_nature_snapshot_continuity_rehearsal tests.test_nature_snapshot_durable_rehearsal tests.test_nature_snapshot_coverage_rehearsal tests.test_nature_snapshot_admission_rehearsal tests.test_diary_nature_title_taxonomy_rehearsal tests.test_lansstyrelsen_action_leads -q
python -m compileall -q scripts/diary_delta_capacity_rehearsal.py tests/test_diary_delta_capacity_rehearsal.py
```

Source SHA-256 `6eadec2401844be182bffe84d83b2f231ddb1f9981a62394a16457f3fb8f3872`; tests `da0b842f55531ba729a13187ce568ad9aa550ac06a194c3a43c3fada750d30f2`.

1. **D2.4 next**: semantic quality remediation following D2.3. Independently review/adjudicate frozen labels where feasible, versioned conservative negation/admin/paraphrase handling, retain D2.3 as regression only. D2.5 newly frozen untouched holdout and independently reviewed predeclared gates; no real source/classifier activation.
2. **D1.4 conditional**: durable compaction/restore and external anchor qualification, independently trusted original authority, atomic publication/recovery, hard resource/retention constraints and realistic distributions; no deletion, migration or provider use now.
3. C1c.1/2 custody/rights/method/privacy/owner/transport separate; C1b optional original ZIP quarantine (expiry not rechecked); C1d and DERIVATIVE-C/RELEASE-D HOLD. Actual source-modification cursor and rights HOLD.

Preflight: #2541 verified merged; all three main docs read; concurrent GD9.4b main `5db4fa4346db85c640bfb44c49646685c3aa0ef1` compared (central handover and infrastructure register/code/tests only), three docs reread. 23 older open PR file sets rechecked unchanged, #1072/#1073/#466 untouched; no D1.3 target overlap. Additive central handover preserving main exactly; source/data overview unchanged, no auto-merge.
