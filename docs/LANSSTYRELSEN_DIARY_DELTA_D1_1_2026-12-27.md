# NATURE-SNAPSHOT-RECOVERY D1.1 — diary version + membership parity

**PASS for offline generated observations and logical-size comparison only.
Real custody, rights/privacy, collection, migration, production storage and
customer release remain HOLD.**
[#2528](https://github.com/dahlinrobert-lgtm/Skog/pull/2528) verified merged
`d00f3ef0bfef8b91dc3e3220b54eeedd5876af15`; [C1c.0](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1C0_2026-12-27.md)
and all three main status documents reviewed. No source requests, source
payloads, private resources, live data/PR merge, workflow changes or cost.

## Experiment

New pure fixture [module](../scripts/diary_delta_storage_rehearsal.py) and
[tests](../tests/test_diary_delta_storage_rehearsal.py). 20 attempted
observations over 21 synthetic calendar days, one intentionally unobserved
date, two abstract counties, two abstract query terms, 1,000 initial cases.
Same number in different counties distinct; overlap, paging, a later
new case, non-title correction, reversion to old content, search absence
and reappearance. Two quarantined attempts: missing row and explicit
request failure. Retain every original logical row in order, even duplicate
query matches and quarantined observations. No real personal data.

Compare two canonical JSON bundles, both with exact run digest, receipt and
disposition: full observation per attempt vs a version dictionary keyed by
SHA-256 of county/case/full synthetic projection, plus per-row membership
references preserving exact query, page, ordinal and original row order.
Each run restored from serialized archive against independently held
original run digest list; byte-exact canonical observations, then same
reducer produces identical current state, change history, receipts and
revision. Full snapshot comparator is **not** legacy cumulative
state.json/events.jsonl output, not Git storage, not real data. Original
transport bytes/page raw evidence are deliberately not modeled; no claim
of preservation of noncanonical source bytes or actual B3 evidence.

Admission contract inspired by [B3](NATURE_SNAPSHOT_CONTINUITY_B3_2026-12-27.md)
and [B4](NATURE_SNAPSHOT_CONTINUITY_B4_2026-12-27.md); D1.1 fixture classifier
only checks synthetic per-page slots, overlap consistency, request flag.
Not a B3/B4 admission or replacement; not usable for arbitrary input.
Re-use the existing B3/B4 admission seam in D1.2 with explicit coverage
and exact evidence; don't create another production truth. Main B3/B4
blobs `17165cf21f0347724a2ce654f1fa563319370162` /
`20b89406b5e9fcdd46949881da1ee5d866fafc57`; existing diary persistence
`641287a8fbb70ac8854c905a2c32bc7a6ac119b3`, unchanged.
Exact duplicate attempt is replay; conflicting same ID/new stale run
rejected. Failed attempts retain distinct evidence but do not change
state/revision/events. Unreturned case persists; initial first_seen
baseline-only, subsequent first_seen separate; no notification system.
No arbitrary-input validation, hard memory/deadline limits, atomicity
or crash-durable storage in this in-memory experiment.

## Actual local results

Python 3.12.16; 14/14 new tests PASS, compileall PASS. Run:

```sh
python -m unittest tests.test_diary_delta_storage_rehearsal -v
python -m scripts.diary_delta_storage_rehearsal
```

| Quantity | Observed |
|---|---:|
| Attempts / admitted / quarantined | 20 / 18 / 2 |
| Exact logical rows incl. quarantine/overlap | 24013 |
| Distinct case/content versions incl. quarantine | 1014 |
| Current distinct cases | 1001 |
| Baseline first_seen / later first_seen / changes | 1000 / 1 / 14 |

| Canonical bundle | Full-per-run | Version + membership | Reduction |
|---|---:|---:|---:|
| Uncompressed bytes | 9872447 | 2646479 | 73.19% |
| Gzip level 6, whole bundle, mtime=0 bytes | 1399191 | 1034963 | 26.03% |

Both gzip roundtrips exact. Compression comparison uses the whole bundle
in both arms (not one file vs separately compressed files); no claim
about per-segment compression, write amplification, actual disk usage
or production cost. Actual experiment retains ordered membership for
all rows; synthetic data change frequency, field lengths and overlap
are chosen fixtures, not a measured real distribution. Results not
extrapolated to the historical 702,678,205 logical Git object bytes.
The much smaller compressed advantage is important: benchmark realistic
retention/compression/checkpoints before selecting schema.

Full bundle SHA-256 `e760a13c98d04a0f8f84966b92f801c86a694aea67cad0a1ebad012f1b8d9adc`; delta `0e3102bc83dff3e315cd8416ae1a4960c945fab79505a4bc89331279427707cc`.
Local file SHA-256 source `28ffda182f68ea1a4ce259d468aef57effbe606827353e3c65b05c70b45cf542`;
tests `6624147323437ff5672aa41ac432cc61aff44f38e722783a150705c79a98458e`.
Raw source observation pins are generated in this process only, not a
trusted external signer/anchor. Negative tests: changed/missing version,
changed membership/time/disposition, missing attempt, orphan version,
repacked altered observation against original pins, retry collision,
new stale run, conflicting overlap, duplicate slot. No prior tests rerun
or hosted CI inferred.

## Next order

1. **D1.2 (next):** offline disposable segmented append-only version/membership
   receipt journal, compare interval 7 vs 30 (at least 60 generated attempts
   for multiple checkpoints), full replay vs checkpoint replay, compression
   both per-segment/whole, logical and actual local writes/size, latency,
   integrity, quarantine and process-interruption recovery. Use B3/B4's
   admitted/quarantined boundary (no bypass; raw evidence separate), no
   production schema or deletion. Verify no loss on exact restart, no
   retroactive baseline/alarm, no inferred deletion; test divergent checkpoint.
   Size/timing are synthetic local measurements, not savings promises.
2. **D2.1:** synthetic title taxonomy precision and abstention for proposed
   nature terms; no live query expansion. D2.2 only documentary review of
   supported incremental collection method, overlap and watermark semantics;
   live acquisition still gated.
3. **C1c.1 / C1c.2 / C1d** independent historical recovery branch remains HOLD
   until exact rights/method/privacy/owner/transport grant. GD8b.3 now recorded
   in merged infrastructure documentation (small synthetic 627-byte GML
   functional roundtrip with acknowledged missing hard limits/version binding),
   not proof of actual archive transport. C1b optional original ZIP quarantine
   separate expiry/approval, not rechecked. DERIVATIVE-C/RELEASE-D HOLD.

Preflight: main #2528 merge; 23 open PR file sets reviewed, older central
overlaps REVIEW (#1072 includes related source policy; not changed),
#2525 terminal/no longer open. #1073 diary data PR untouched. No active
D1.1-specific overlap. Central handover adds concise checkpoint without
changing existing text; source/data overview unchanged because source
status, data coverage and production configuration unchanged. No auto-merge.

Publication reconciliation: #2529 merged while #2530 was opened; main advanced to
`37c61eec9daecb5f81910242cb18889f4ea983d3` with only central handover and
infrastructure plan changed. Fresh three-doc preflight and compare; new main
handover contains the entire previous handover intact. Merge main into the
PR branch preserving full new infrastructure checkpoint and all D1.1 files.
No main ref update or history rewrite.
