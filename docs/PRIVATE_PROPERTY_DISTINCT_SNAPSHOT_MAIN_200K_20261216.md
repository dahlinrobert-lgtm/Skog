# Verified main 200k distinct-snapshot transition — resource evidence (2026-12-16)

## Exact provenance and result

[PR #1564](https://github.com/dahlinrobert-lgtm/Skog/pull/1564) merged as `44839c26c10d8808dfde7d0677b69bd9e196a6ed`. Owner-dispatched [Private property 200k distinct synthetic generation transition #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49882725663) completed successfully, job `153722414867`, checkout verified in raw log at **exact merged main SHA** `44839c26c10d8808dfde7d0677b69bd9e196a6ed`. CPython 3.12.16 and hash-locked cryptography 51.0.1; dependency audit, frozen-wheel installation, `pip check`, and **4/4 distinct-generation regression tests** passed. Manually confirmed `--rows 200000` diagnostic completed and emitted both `DISTINCT_SNAPSHOT` and `DISTINCT_SNAPSHOT_COMPLETE` with `finite_synthetic_diagnostic_only`.

From full result: `rows=200000`, `readers=4`, `distinct=true`, `incomplete_rejected=true`, `atomic_activation=true`, `old_original_retained=true`, `post_switch_old_denials=4`, `new_reference_matches=1`, `custody_cleaned=true`, `workspace_cleaned=true`. The two actual immutable projections had *different* SHA-256 digests (`c70602c883c1f37feccc61785d04362368f6b6affc14c1f34323a572129601e8` vs `3213476babffaaa9c214d58b304aedcafb45ee0e909ff77ad0226a61abd42017`). These are synthetic data hashes, not real source attestation. One newly admitted reference case was checked, **not** a 200k-case full search-equivalence sweep. The deliberately incomplete candidate and injected activation failure retained the valid v1 pointer; complete v2 activated via existing atomic pointer replacement. All four old private copies remained byte-identical at `after_activation`; old-pinned *subsequent requests* were then denied and private copies cleaned. Both immutable originals were retained.

## Full phase checkpoint census, one synthetic 200k run

All sizes below are MiB, binary 2^20 bytes, rounded to three decimals. The `total` includes the source index and workspace (including private custody), **not additive** to the old/new/custody columns. `VmHWM` is *cumulative* process resident high-water, not phase-specific allocated RAM or host/container peak. `VmRSS` is process resident current at the checkpoint.

| Phase | Wall elapsed s | Process VmRSS MiB | Cumulative VmHWM MiB | Old version logical MiB | New version logical MiB | Private custody logical MiB (copies) | Total workspace+source logical MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| old_admitted | 6.761 | 65.840 | 553.750 | 262.583 | 0 | 664.781 (4) | 927.392 |
| new_incomplete_rejected | 12.935 | 539.488 | 1025.770 | 262.583 | 0 | 664.781 (4) | 927.394 |
| new_staged | 28.982 | 844.039 | 1292.789 | 262.583 | 264.992 | 664.781 (4) | 1192.385 |
| after_activation | 44.411 | 1063.027 | 1355.840 | 262.583 | 264.992 | 664.781 (4) | 1192.385 |
| old_denied | 44.451 | 1063.027 | 1355.840 | 262.583 | 264.992 | 0 (0) | 527.604 |
| old_closed | 44.453 | 1063.027 | 1355.840 | 262.583 | 264.992 | 0 (0) | 527.604 |
| new_admitted | 46.223 | 1063.031 | 1355.840 | 262.583 | 264.992 | 167.078 (1) | 694.682 |
| new_closed | 46.235 | 1063.031 | 1355.840 | 262.583 | 264.992 | 0 (0) | 527.604 |
| temporary_cleaned | 46.539 | 757.141 | 1355.840 | 262.583 | 264.992 | 0 (0) | 527.604 |

Largest observed total file blocks were **1192.434 MiB** at both `new_staged` and `after_activation`; logical **1192.385 MiB**. Four old copies were logically 664.781 MiB. Largest observed process VmHWM was **1355.840 MiB**, unlike the prior ordinary writer lifecycle ~43 MiB: this distinct run generated, validated, and assembled v2 in the *same fresh serving process*; it therefore conflates reference construction/build memory with serving memory. The old v1 fixture itself was constructed separately in a builder process. The environment had four logical/affinity CPUs, Linux CPython 3.12.16; cgroup limits reported `max`. Cgroup `memory.current` observations were **not attributed to this trial**; filesystem device `2049`, fragment size 4096 bytes. No standalone isolated v2 builder resource peak, page cache, total host/container RAM, actual cloud cost, ongoing workload or continuous filesystem peak measured.

## Architectural inference — conservative

1. **Keep four independent readers as the *conditional synthetic test candidate*.** A complete atomic pointer switch with distinct content, original retention and fail-closed old request handling passed. It did *not* prove successful read completion across an in-progress pointer switch, concurrent publication linearizability under all schedules, power-loss durability, or safe original GC. The old bytes were present immediately after switch; the subsequent old-authenticated call is intentionally denied.
2. **Do not size Azure from 1355.840 MiB.** The same-process new-generation fixture build/validation is the dominant confounder. Prior separate-builder serving measurements are not directly comparable test conditions. `VmHWM` is per-process, cumulative; checkpoint disk numbers are not continuous peaks. There is no verified RAM/vCPU/storage safety margin, minimum physical disk or production concurrency limit.
3. **Next precise diagnostic:** test-only isolation of *v2* building into its own fresh process while the *v1* signed reader remains active in another cooperating process, then existing atomic switch and normal signed v2 admission, with phase-separated builder vs reader process RSS/HWM, CPU, filesystem bytes, cleanup and old-reader denial counts. No crash kill, no weakened SHA/ledger/CAS/timeout, no automated source deletion or real data. First 200-row regression CI, then separately owner-confirmed 200k main-only workflow. State clearly if the experiment still cannot establish simultaneous in-flight request continuity or reliable container/disk maxima.
4. Only after that measurement: propose resource *hypotheses* and safety margins for separate ordinary finite workload verification; keep sustained writer fairness, real trust/custody, live customer identity/entitlement, transport/least privilege, actual data scale, rights and Azure selection as explicit open gates.

No changes to source inventory or data overview: generated synthetic experiments only.
