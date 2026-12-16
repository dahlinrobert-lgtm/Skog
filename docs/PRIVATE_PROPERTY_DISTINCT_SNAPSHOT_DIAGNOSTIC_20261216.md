# Distinct synthetic property generations — bounded transition experiment (2026-12-16)

## Status and scope

Staged on a separate PR branch after merged [#1557](https://github.com/dahlinrobert-lgtm/Skog/pull/1557). **Tests and 200k workflow not yet verified by GitHub Actions at staging time.** No production deployment or architecture selection.

This is an isolated generated-only 200-row regression and manually confirmed main-only 200,000-row resource exercise. It reuses existing `SyntheticIndexStore.publish`, full sealed SQLite projection and SHA-256 pin, Ed25519 issuer/pin, shared rollback-journal reader, signed ledger admission, and existing full-byte lookup gates. No changes to those runtime implementations, crypto/CAS/lock/timeout policy, real source data, customer rights, secrets, Azure or network.

The new dataset has **different source records, references, tract signatures and distinct synthetic source provenance hashes**, while retaining two complete municipal members and the same row count. The v2 municipal and national release are independently constructed and validated; merely reissuing v1 with a different signature is insufficient.

## Required invariants and observed phases

1. Admit four independently pinned v1 readers. Check original references, unauthorized denial, private snapshot bytes and source census.
2. Attempt an incomplete v2 (one municipality marked partial). It must reject, leave v1 pointer byte-identical and permit signed v1 reads.
3. Stage fully validated v2 manifest/catalog while injecting a test-only activation failure. v1 remains active and readable, v2 must not become available through the pointer. Construct the sealed v2 SQLite derivative *before* activation using an isolated, validated `current()` substitution in the **test harness only**. Never expose a not-yet-built projection through an active pointer.
4. Use the existing publisher's atomic `os.replace` of the active pointer; verify complete v2 with new original/reference parity and distinct SHA-256 projection.
5. Immediately after activation, verify **four v1 private copies still exist byte-identically**. The first subsequent old-generation signed search must fail closed under the *existing* pin/ledger policy and then clean its custody; old source files are retained.
6. Admit signed generation 3 against v2 in the same test ledger, check unauthorized denial and new reference parity, then close and verify no private copy remains.
7. Assert all temporary staging files and trial workspaces are removed; **do not automatically delete any immutable v1/v2 original**. Source retention/GC requires a separate coordinated reader and retention policy.

Recorded checkpoints: `old_admitted`, `new_incomplete_rejected`, `new_staged`, `after_activation`, `old_denied`, `old_closed`, `new_admitted`, `new_closed`, `temporary_cleaned`. Each records process VmRSS/VmHWM, elapsed wall time, process CPU, logical and allocated file bytes for both versions, source, work and private custody, filesystem free space and environment/cgroup observations. Workspace totals are inclusive, and observations are **not** continuous maxima or container/host memory measures.

**Important distinction:** a private snapshot persisting after pointer activation does not mean an old-generation *new request* remains authorized; it must fail closed. This test does not prove that an independently initiated in-flight request whose full SHA/pointer gate crosses the activation boundary returns successfully. Existing per-request integrity verification may correctly deny it. Such a continuity requirement needs a separate design decision, not a bypass of authorization. Atomic visibility here refers to immutable complete v2 plus pointer replacement and the observed sequential test boundaries; this is not a proof of linearizability under all hostile concurrency, durability across machine power loss, or safe automatic GC.

## Test gates and next action

- PR: run 200-row regression and existing authenticated pin suite with frozen cryptography dependency audit on Ubuntu. Inspect raw logs and any failure before merger.
- Only after PR is green and merged: owner manually dispatches [Private property 200k distinct synthetic generation transition](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/private-property-distinct-snapshot-200k.yml) on `main`, setting `confirm_synthetic=true`. No GitHub Actions API dispatch or hidden execution is assumed.
- Require distinct v1/v2 projection SHA-256, full membership/provenance/parity, fail-closed incomplete/faulted promotion, correct old custody and signed new admission, no missing observations, and successful cleanup. Record *measured* RSS/CPU/storage/free-space checkpoint evidence and explicit limitations.
- Keep four readers as a **synthetic architecture candidate only**. Do not select an Azure runtime, RAM/disk margin, disk retention policy or customer availability SLA from this exercise. True overlapping in-flight request continuity and retention coordination remain separate open gates.

Source inventory and data overview do not change: only generated fixtures and isolated test workflows are added.


## Post-merge 200k verification and next gate (2026-12-16)

The staged/pending status above is historical. [PR #1564](https://github.com/dahlinrobert-lgtm/Skog/pull/1564) merged as `44839c26c10d8808dfde7d0677b69bd9e196a6ed`; [main run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49882725663) completed successfully on exact merged SHA. Raw job `153722414867` confirms frozen crypto 51.0.1, 4/4 small regression methods and distinct 200k synthetic lifecycle. Different original/derived versions, fail-closed incomplete/faulted promotion, atomic switch, old private byte retention, four expected old-pinned denials, one new reference match and cleanup all passed. The peak **observed** total logical file census with two different versions and four old copies was 1192.385 MiB (allocated blocks 1192.434 MiB). Largest cumulative process VmHWM was 1355.840 MiB, but this run constructs/validates v2 *inside the serving process*, not a standalone writer. Therefore it is not a serving or Azure RAM requirement. Full nine-phase tables and caveats: [verified 200k evidence](PRIVATE_PROPERTY_DISTINCT_SNAPSHOT_MAIN_200K_20261216.md). Four readers remain a conditional synthetic candidate. Next: isolate v2 builder in its own fresh process and measure serving/writer overlap as separate process resource envelopes before making sizing assumptions; retain signed security and no automatic original GC.
