# Shared ledger experiment – 2026-12-15

Merged #1520 and #1521 establish the measured digest bottleneck and baseline revoke tests. Candidate only: use a deferred SQLite read transaction with a real schema read and require DELETE journal mode inside that transaction. Shared locks permit concurrent readers; a rollback-journal writer must obtain exclusive access to commit. WAL is rejected because it permits concurrent commit. Existing signed CAS and full source/snapshot digest checks remain unchanged. No production adoption or timeout changes.

Four synthetic tests stage two overlapping readers with signed revoke waiting at commit, WAL rejection, revoke-first denial and hash failure without admin mutation. CI pending. This tests the protected lookup interval, not network delivery after transaction release. Trusted local filesystem, cooperating clients and non-replaced ledger are assumptions. Writer starvation, pending writer admission, cross-process crash release, journal-mode transition, generation admission and rotation races require further proof. No performance claim until controlled 20k/200k comparison. No real data or Azure.

Next: verify CI, then cross-process crash and writer-pending tests before benchmarking. Shared handover update deferred to separate reconciled documentation change to avoid conflicts; this report records the next step.

## Follow-up

#1522 merged as 4535c7c2276219bdaaef369fe7016180f027d97c; all three PR workflows succeeded (authenticated pin 49598298206). Stage a spawned reader killed while holding a real shared ledger lock, then actual signed CAS and post-revoke denial. Separately test pending-writer exclusion using a zero-timeout SQLite transaction and failed commit, then rollback and real signed revoke. The paused lookup is synthetic instrumentation, not a full hash crash or network delivery proof. Pending-writer test uses a diagnostic SQL writer, not a signed CAS at the pending boundary. No runtime changes. CI pending. Next: signed writer crash/rotation and controlled load comparison; shared handover still pending separate reconciliation.
