# Shared ledger experiment – 2026-12-15

Merged #1520 and #1521 establish the measured digest bottleneck and baseline revoke tests. Candidate only: use a deferred SQLite read transaction with a real schema read and require DELETE journal mode inside that transaction. Shared locks permit concurrent readers; a rollback-journal writer must obtain exclusive access to commit. WAL is rejected because it permits concurrent commit. Existing signed CAS and full source/snapshot digest checks remain unchanged. No production adoption or timeout changes.

Four synthetic tests stage two overlapping readers with signed revoke waiting at commit, WAL rejection, revoke-first denial and hash failure without admin mutation. CI pending. This tests the protected lookup interval, not network delivery after transaction release. Trusted local filesystem, cooperating clients and non-replaced ledger are assumptions. Writer starvation, pending writer admission, cross-process crash release, journal-mode transition, generation admission and rotation races require further proof. No performance claim until controlled 20k/200k comparison. No real data or Azure.

Next: verify CI, then cross-process crash and writer-pending tests before benchmarking. Shared handover update deferred to separate reconciled documentation change to avoid conflicts; this report records the next step.

## Follow-up

#1522 merged as 4535c7c2276219bdaaef369fe7016180f027d97c; all three PR workflows succeeded (authenticated pin 49598298206). Stage a spawned reader killed while holding a real shared ledger lock, then actual signed CAS and post-revoke denial. Separately test pending-writer exclusion using a zero-timeout SQLite transaction and failed commit, then rollback and real signed revoke. The paused lookup is synthetic instrumentation, not a full hash crash or network delivery proof. Pending-writer test uses a diagnostic SQL writer, not a signed CAS at the pending boundary. No runtime changes. CI pending. Next: signed writer crash/rotation and controlled load comparison; shared handover still pending separate reconciliation.


## PR #1524: hanging CI reproduced and bounded test repair (2026-12-15)

Initial PR head `482a50c11b3f72b6d8047251f308f02f91c10de8` was **not verified**. [Authenticated pin workflow #49598900214](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49598900214) was cancelled by the ten-minute job limit: after `SharedLedgerProcessTests.test_hash_failure ... ok` (17:54:03 UTC), the following process-crash test did not complete and the runner cleaned up orphan Python processes. [Snapshot workflow #49598900086](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49598900086) also remained in progress under `python -m unittest discover`. This was a **test-harness hang**, not evidence that the actual ledger safety invariant failed. The exact low-level process synchronization deadlock was not independently isolated.

The crash test previously used `multiprocessing.get_context("spawn")`, cross-process `Event` objects, and a hard-killed child waiting for release. It now uses a fresh `subprocess.Popen` with a one-line readiness pipe, an independent parent-side read deadline (10 s), explicit process kill/wait in `finally`, and no shared `multiprocessing.Event` semaphore. The parent proves the child holds the real shared SQLite lock, kills it, then applies the signed CAS revocation and verifies new reads fail closed. Pinned CI adds a 45-second per-test preflight with `timeout --kill-after=5s`; the rest of the full unit suite continues unchanged. One interim workflow edit had literal backslash-n tokens and was rejected before jobs started; corrected in final head.

At final verified test/CI head `b243f61aa517af242ab847641a39a00a31e4d5b8`:

- [Private property authenticated pin offline #49618443780](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49618443780): **success**. Isolated crash test `ok`; full suite **193 tests OK**, including process crash and pending-writer tests.
- [Snapshot storage tests #49618444119](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49618444119): **success**, **1,690 tests OK** with discovery including crash and writer tests.
- [Private property synthetic transport #49618443762](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49618443762): **success**.

These CI outcomes verify the **test harness and synthetic security cases**, not a production-capacity claim, cross-process distributed lock semantics, or guarantee that future writer starvation is impossible. The earlier stale runs may still need manual cancellation in GitHub UI. No production reader, locking scheme, 5-second transaction timeout, signed CAS, SHA validation, real fastighetsdata, or Azure resources were changed.

**Next step:** after CI remains green and PR #1524 is merged, stage separate test-only signed-administrator *commit/crash* and rotation-vs-reader ordering; then an opt-in bounded 20k/200k synthetic comparison with 1/2/4/8 readers, per-reader fairness and revoke latency. Any faster reader architecture must retain fail-closed and independent custody validation. Update the shared `AI_HANDOVER.md` in a separately reconciled commit to avoid concurrent editing conflicts.


## Staged signed rotation crash experiment (2026-12-15)

PR #1524 merged as `07ee7ae731b961359deb4be1b2d8cb54310eab3d`. Its three final-head checks were recorded green in this document, but its superseded snapshot workflow #49598900086 was still in_progress when inspected later; cancelling that stale run is a separate manual GitHub Actions operation.

This test-only follow-up stages signed administrator rotation with injected subprocess termination immediately before and immediately after the actual SQLite commit, checking pre-commit rollback, post-commit persisted issuer transition, rejection of replayed epoch-0 instruction, rejection of generation-2 admission under the replacement issuer, and old-reader fail-closed behavior. A separate bounded paused read demonstrates an actual shared lock before the crash runs. The cases are **sequential**, and therefore **do not yet establish a live signed-writer commit/crash while the read remains active**. That concurrency boundary and reader fairness must be exercised independently before performance comparisons. Production reader, signed CAS, 5-second timeout, data and Azure are untouched. No CI outcome may be inferred until the PR workflows run.

Next: verify the staged tests via offline CI and inspect failures; then implement a truly overlapping signed writer process and held reader using bounded readiness/exit handshakes without deadlocking, followed by controlled 20k/200k synthetic 1/2/4/8-reader tests only after security gates pass. Reconcile AI_HANDOVER separately with latest main, avoiding concurrent unrelated satellite edits.


## PR #1532 – failed CI and test-only correction (2026-12-15)

Original PR head `3b642ee627e091760b2443e5be202bc413b3265d`: [authenticated pin #49643143784](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49643143784), job 152895230540, failed its bounded signed rotation preflight (2 errors). [Snapshot #49643143770](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49643143770), job 152895230317, ran 1696 tests with the same two errors. [Synthetic transport #49643143991](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49643143991) succeeded. Both failures are the same TypeError: the revoke-only fixture `DigestRevokeOrderingTests.apply` does not accept a replacement key. This is a test harness defect, not evidence of failed locking or signature validation.

Corrected both remaining replay calls to the existing test helper invoking real signed CAS with the replacement public key. Also assert the entire expected committed ledger state (epoch, issuer, revoked set, rotation floor, preserved pin), no mutation on replay or stale-generation rejection, denial before new-generation admission, successful generation-3 admission/lookup, and continued old-issuer denial. Test names explicitly say after_shared_read; no concurrent admin-crash proof is claimed. Locally executed both corrected tests using a temporary checkout of the exact PR-head Python dependency closure plus the correction: 2/2 OK (Python's installed cryptography 50.0.0, not the CI frozen dependency set). Remote CI remains pending; do not merge until the new exact head's checks are green. No changes to runtime code, SHA checks, security timeout, real property data or Azure. Next: verify rerun; then exercise actual concurrent signed writer/crash/rotation and fairness before the controlled 20k/200k load matrix.
