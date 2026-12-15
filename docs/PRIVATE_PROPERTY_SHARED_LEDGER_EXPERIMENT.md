# Shared ledger experiment – 2026-12-15

Merged #1520 and #1521 establish the measured digest bottleneck and baseline revoke tests. Candidate only: use a deferred SQLite read transaction with a real schema read and require DELETE journal mode inside that transaction. Shared locks permit concurrent readers; a rollback-journal writer must obtain exclusive access to commit. WAL is rejected because it permits concurrent commit. Existing signed CAS and full source/snapshot digest checks remain unchanged. No production adoption or timeout changes.

Four synthetic tests stage two overlapping readers with signed revoke waiting at commit, WAL rejection, revoke-first denial and hash failure without admin mutation. CI pending. This tests the protected lookup interval, not network delivery after transaction release. Trusted local filesystem, cooperating clients and non-replaced ledger are assumptions. Writer starvation, pending writer admission, cross-process crash release, journal-mode transition, generation admission and rotation races require further proof. No performance claim until controlled 20k/200k comparison. No real data or Azure.

Next: verify CI, then cross-process crash and writer-pending tests before benchmarking. Shared handover update deferred to separate reconciled documentation change to avoid conflicts; this report records the next step.
