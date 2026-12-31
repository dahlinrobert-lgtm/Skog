# Samråd national daily snapshot — D2 compressed checkpoint rehearsal (2026-12-31)

**PASS_LOCAL_SYNTHETIC_ONLY; actual acquisition, baseline and publication HOLD.** [D1 #2804](https://github.com/dahlinrobert-lgtm/Skog/pull/2804) verified merged at `4f16e3fd06cb491f1df825fe707f06d1888bdb97`; [D1 runbook](SKS_SAMRAD_NATIONAL_DELTA_D1_20261231.md) and F1/F2/F3a unchanged. Employer-PC pause of real Z3b unchanged.

## Candidate

[Checkpoint module](snapshot-rehearsals/sks_samrad_national_checkpoint_d2.py) SHA256 `da5d333174d28bcf1dbd08bb7e2884302d44c35e6b050dcb945d867b5390234d`; [tests and synthetic cohort](snapshot-rehearsals/test_sks_samrad_national_checkpoint_d2.py) SHA256 `50c1d211921b54fb54f69029d32e06e3ab875aef87235a33b5832de136b0816c`.

- In-memory, separately compressed canonical JSON envelopes, gzip level 6 and mtime=0, full checkpoint or D1 sparse delta. No real ZIP, disk archive, durable pointer, cloud, native geometry or publication. Maximum 60 observations, F3's 512-row / 256-vertex bounds, 2 MiB compressed and 8 MiB uncompressed per entry. Bounded decompression rejects truncated, concatenated/trailing and overlimit payloads; canonical round-trip rejects duplicate keys, noncanonical JSON and shape drift. Not a hardened production decoder or national resource qualification.
- First checkpoint after D1 validated fixture baseline, no alarms. Calendar-day interval 1..60 from last checkpoint; only observed days are represented; gaps do not invent snapshots. Every candidate transition (including full checkpoints) must pass D1 validation and comparability. Empty delta preserves the new day/version/digest without change rows.
- HOLD if additions and absences coexist within a layer (possible rekey **or ordinary churn**, intentionally conservative until independent rekey evidence); HOLD if a previously nonempty layer becomes entirely empty. Ordinary absence in a complete comparable fixture remains absent-from-snapshot, never legal deletion. Legitimate empty-layer transitions and same-layer churn may also be held; no automatic deletion or customer event. Partial/false completeness, scope/profile changes, duplicates and mismatched digest are rejected by D1/D2. Real provider completeness and stable identity are still unproven. A failed build returns no archive; actual preserve-last-good requires D3 durable transaction.
- Restore nearest full checkpoint and apply only its following deltas through target day, verifying independent expected fixture day/digest at each step and reapplying transition fences. Expected witnesses originate from directly frozen complete fixture states, **not** from compressed entries; not an authenticated external ledger. A full checkpoint is independently pinned and trusted as a starting point, not proof of earlier transitions. Restore does not re-audit unrelated earlier/later blobs; a production immutable ledger and independent complete membership validation remain D3. No actual source original modified or compressed; references are invented fixture digest assertions.

## Measured synthetic storage / recovery

Python 3.12.16 Linux: 35 consecutive invented observations, 96 or 384 rows (32 or 128 per each of points/lines/areas). Same small integer geometry per family, unique synthetic UUID/attributes; one status edit on 26 of 34 transitions, eight empty deltas. Only derived compressed envelope bytes are counted; exclude original files, durable ledger/index, filesystem/object overhead, replication, backup and actual network transfer. Synthetic compressibility/churn can differ substantially from national data; no extrapolation to national footprint.

| Rows | Checkpoint days | Full checkpoints | Total compressed bytes | Worst replay deltas | Build ms | Restore median ms | Restore Python peak bytes |
|---:|---:|---:|---:|---:|---:|---:|---:|
|96|1|35|38002|0|188.3|3.3|216827|
|96|7|5|17551|6|174.3|61.3|260834|
|96|30|2|15519|29|181.2|284.8|325777|
|384|1|35|103588|0|963.5|11.9|878004|
|384|7|5|26953|6|729.8|245.7|1418488|
|384|30|2|19304|29|684.6|2017.4|1442831|

Wall-clock build single trial, median of three restores of earliest maximum-chain observation; separate tracemalloc run for Python allocation peak (not RSS or total working-set memory, excludes already retained inputs). Exact equality to independently frozen expected state asserted on each measured restore. Timings are local observations, not guarantees. All-full comparator uses identical envelope and gzip settings, including the same transition gate. Seven days is the provisional D3 candidate for bounded restore latency; 30 days retained as alternative until representative real evidence. No checkpoint is a retention/deletion policy.

Reproduce from repository root with exact candidate and fixture modules, e.g.:

```python
# PYTHONPATH=.:docs/snapshot-rehearsals python -B
from test_sks_samrad_national_checkpoint_d2 import cohort
import sks_samrad_national_checkpoint_d2 as d
import time, tracemalloc, statistics
for per_layer in (32,128):
    states=cohort(35,per_layer)
    w=d.witnesses(states)
    for interval in (1,7,30):
        t=time.perf_counter()
        entries=d.build(states,w,interval=interval)
        build_ms=(time.perf_counter()-t)*1000
        starts=[i for i,e in enumerate(entries) if e.kind=="full"]
        worst=max(range(len(entries)),key=lambda i:i-max(j for j in starts if j<=i))
        timings=[]
        for _ in range(3):
            t=time.perf_counter()
            assert d.restore(entries,w,worst)==states[worst]
            timings.append((time.perf_counter()-t)*1000)
        tracemalloc.start()
        assert d.restore(entries,w,worst)==states[worst]
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(per_layer*3,interval,sum(len(e.data) for e in entries),
              len(starts),worst-max(j for j in starts if j<=worst),
              round(build_ms,1),round(statistics.median(timings),1),peak)
```

## Verification and next steps

`PYTHONPATH=. python -B -m unittest discover -s docs/snapshot-rehearsals -p 'test_sks_*' -q`: **68/68 PASS** (55 prior and 13 new D2). Exact main dependency/test blobs and preflight copied and Git hashes checked. Socket/DNS guards in tests; no source access. Tests include restoration for every observation at 1/7/30-day intervals, empty changes, gaps, reordering/missing/corruption, wrong pins, decompression bounds and canonical envelopes, scope/partial/layer disappearance, conservative rekey HOLD even at a checkpoint and direct delta replay, allowed absence and deterministic compression. No hosted CI or real capacity result claimed.

1. D2 review/merge. D3 next: bounded durable synthetic candidate, create-only checkpoint/delta custody, independent ledger/witness membership, atomic compare-and-swap pointer after complete readback, crash/restart/concurrent-writer and orphan reconciliation; preserve last committed state. Shared budget/ledger remains separate from transport authority. No original compaction or deletion.
2. F4 compose route, budget, committed receipt, delta and publication fences after D3. Z3b/Z3c real delivery and F3b real cross-route parity separately held pending provider-approved route, private host and explicit owner approval. Z4 first actual complete national baseline without alarms, Z5 second actual comparable snapshot and delta, Z6 controlled schedule. Existing local pilot remains separate.
3. Link D1/D2 runbooks in scoped handover when #2790 is resolved/merged and file overlap is clear. No data/source status or central handover change before actual evidence.

Publication base `68b695f8a609657f628182689e5e9954d4d1d0a8`; compared earlier #2804 main, only unrelated docs/handover/algdata.md changed (#2805 merged). Current mandatory docs and scoped handover fetched, 24 observed open PRs with state/head/time and all observed changed filenames, exact preflight REVIEW exit 2 holds [], inventory completeness unverified and no candidate overlap. #2790 still touches scoped handover; dedicated runbook only. AI-review title search empty (not authoritative), incoming not verified. Separate PR review, no auto-merge. No production/source/data/config/workflow/cost or permission changes.
