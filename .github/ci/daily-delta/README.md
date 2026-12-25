# PM-033-DAILY-DELTA-001 — daily observation custody and storage rehearsal

2026-12-25. Offline synthetic candidate only; not a new official archive, data
collection, retention policy or production migration. Follow AGENTS.md.

## Priority and design

Daily history is the product asset. First protect historical successful
observations before changing storage or cadence. For Samråd, automation PR #737
uses a rebuilt history branch; run 2026-12-22 recorded a newly added snapshot in
commit f6d9d910fa14c71ffc10836c62ef38eb5d98cca5, not observed in the later
branch or main inventory. The commit metadata is evidence of an archive gap,
not verified preserved raw bytes. Do not fetch the provider or alter existing
branches to repair it. Inventory historical successful runs, commit/file digests
and known archive locations; recover only verified existing copies under
separate data/custody authorization. Keep unknown/missing observations explicit.

National planned and completed already have feature-delta/checkpoint designs
(scripts/snapshot_store.py, scripts/completed_snapshot_store.py and the national
storage design documents). Existing scripts/harvest_payload_delta.py and
harvest_disk_delta.py factor whole payloads but include a full target reference
list. Reuse those designs, do not introduce a parallel production truth.
The new experimental layout tests whether even the per-day reference list can
be omitted. Logical layers:

- immutable daily receipt: source/scope/schema, observed date/time, completion,
  row count and canonical state digest, previous receipt identity;
- immutable changes: source-stable identity, changed payload references or
  explicit removal, only after complete validated coverage;
- content-addressed attribute and exact original geometry objects; unchanged
  content reused, including when a previously removed object reappears;
- derived current view and date indexes/checkpoints for fast restoration;
  checkpoint references, not duplicate geometry payloads, if validated.

Observation dates are not legal effective dates. Missing days, partial results
and failures are not equivalent to no change. Do not derive deletions from
partial coverage. Source IDs must be qualified per dataset (especially
completed rekeys); do not infer identity from synthetic IDs. Production must
distinguish query scope/CRS/schema/pagination/coverage changes and stable source
identities; report uncertain identity separately. Preserve original bytes and
geometry, null semantics and rights; no destructive migration or retention
change. Actual storage inventory/private report availability unknown here.

## Fixed rehearsal and evidence

Run from the root (stdlib only, existing payload canonicalization):
    python .github/ci/daily-delta/rehearsal.py -v
    python .github/ci/daily-delta/rehearsal.py --benchmark

Python 3.12.16; six local test methods PASS (27.489 s). The fixed 73-day
fixture from Sep 20 to Dec 1 has 21 synthetic rows; one attribute change on
day 37. Restores each complete state and compares to fixture; additionally
tests reordered rows, partial/failure/missing dates, removal, reappearance,
duplicate identities, incomplete and empty attempts, corrupt/missing
references, scope mismatch and missing prior receipt on branch rebuild.
Full-copy rows 1533 vs 22 change events; 22 attribute blobs, 21 geometry blobs.
Sum of actual deterministic gzip-9 sizes of separate daily JSON records:
full 1,032,436 B; existing harvest_payload_delta prototype 98,227 B;
factored 32,035 B (96.9% smaller than full; 67.4% smaller than prototype).
Comparator uses existing snapshot/create_delta/apply_delta and a cumulative
payload pool; this is NOT a benchmark of the actual national feature-delta or
completed stores. The full format also includes day/count/state receipt.
Candidate includes previous receipt hash; distinct receipt shapes add
overhead. This synthetic layout uses simple JSON geometry, not canonical
production WKB, and deliberately refuses empty complete scopes until qualified.

Not a scalable DB implementation: history replay is intentionally quadratic
across successive admissions, no real durable transaction, indexed date
queries, concurrency, storage backend, provider correctness, identity/rekey
resolution, trusted external head witness, signature, cross-admin immutable
retention or rollback protection. A hash chain alone does not detect loss of
its entire suffix without an independently retained expected head. No hosted
test or workflow binding. Container/page/index/checkpoint/backup costs and
actual compression on production data unknown. Results must not be extrapolated.

## Next gates

1. Read-only historical Samråd coverage reconciliation (successful runs against
   observed archive receipts and independently retained prefixes). Design
   append-only publication with create-only/conditional write, verification
   before advancing latest pointer, retained expected head and restore drill.
   Preserve existing archive and known gap evidence; do not activate any source.
2. Compare existing production-format feature-delta vs factored content with
   identical scope, schema, complete rows and verified restoration, including
   checkpoint/index overhead, churn and restore throughput/RSS on bounded
   synthetic profiles, then separately approved existing archive copies.
3. Per-source identity and coverage adapters for planned, completed, Samråd.
   Validate independently retained manifests, retry/idempotency and concurrent
   writer behavior. Only then seek actual storage/rights and operational approval.
4. Production cadence, migration and cutover are separate owner decisions.
   Keep current schedules/HOLDs, original archive and rollback path.
