# Snapshot storage CI – evidence-first optimization (2026-12-20)

Owner approved continuing the optimization plan and inventorying other frequently
run PR workflows **after** Snapshot storage is complete. No production, cloud,
data, credentials, permissions or source status changes are in scope.

## Verified baseline

[Snapshot storage #1987](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50614343409/job/156177604776)
(PR #1927): success; job 253 seconds, checkout 45, install 19, unittest step 184.
Raw log: Ran 4335 tests in 180.010s, OK (skipped=2). The job runs all
`python -m unittest discover -s tests -v`, not only snapshot storage.
Four other successful jobs:
[50557710158](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557710158) 229s,
[50556766452](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556766452) 217s,
[50555303460](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555303460) 226s,
[50553890609](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50553890609) 225s.
Test steps 163–182s in those four jobs. These are historical observations, not the
baseline for a changed test inventory.

## Staged experiment (not a replacement PR check)

- Existing `.github/workflows/snapshot-store-tests.yml` is unchanged. No
  required-check name, trigger, test, assertion, skip, timeout or dependency
  constraint is removed or changed.
- Separate `snapshot-store-benchmark.yml`: PR trigger only for the experiment's
  three code/config files, plus manual dispatch. No recurring schedule. Read-only
  GitHub permissions, no persisted checkout credential, no live data or secrets.
  One full serial profiling job, 2+4 independent runner shards, one comparison
  job. This is intentionally more runner work than ordinary CI; not the final
  optimized job arrangement.
- Same Python version, dependency command and unittest discovery as current gate.
  Whole modules remain together (module/class fixtures and discovery ordering
  within each shard). Exact discovered test occurrence census; repetitions of the same identity within
  its defining module are retained (see correction below). Cross-module
  identity collisions or unsupported suite/discovery errors fail closed. Deterministic greedy balancing
  based on per-test measured duration summed by module; import/module/class setup
  overhead is not fully included in weights. Every shard independently discovers
  the full inventory before selecting assigned modules. No timeout shortening.
- Comparison requires the exact same revision, Python version and pip-freeze
  fingerprint, complete expected shard sets, exact assignments, total start count, per-identity occurrence ordinals
  and multiset of outcomes (including existing skip, expected failure, subtest
  events, class/module fixture skips, and skips' reason hashes). Failed/cancelled/
  missing shards cannot approve parity. Short-lived artifacts contain test
  identities/outcome codes, timings, fingerprints and hashed subtest IDs/reasons;
  no exception payloads, data or credentials. Baseline parity is evidence for the
  observed run, not proof of every order-dependent behavior or coverage metric.
- Timings: report max/sum shard test and command elapsed, serial equivalents.
  Actual job times, queue/setup/checkout/install/artifact overhead and runner
  concurrency must be observed separately from Actions job metadata. Total
  experiment workflow elapsed is NOT expected steady-state PR latency because
  it intentionally waits for baseline profiling before all shards. Actual
  speedup and cost remain unknown pending hosted comparison.

## Local verification

Python 3.12: `python -m unittest discover -s tests -p test_ci_snapshot_benchmark.py -v`
9/9 successful (assignment, exact coverage, duplicate/custom suites, missing or
duplicate shards, mismatched provenance/outcomes, skip and subtest records).
Independent CLI with five synthetic test modules: 20 discovered identities,
15 started tests (class fixture skips), serial and 2-/4-shard exact outcome
comparison PASS; expected failures, skips and subtests included. Python compile
and YAML parse PASS. Full repo suite not run locally; Git HTTPS certificate
validation blocked the local clone, no TLS bypass attempted. GitHub connector
was used for source and evidence. Hosted experimental and legacy CI pending.

## Hosted failure and correction – PR #1943

[Original benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615829141):
baseline job 156182289422 failed before executing tests with
`ValueError: empty or duplicate discovered test identities`. Shards skipped;
comparison job 156182578010 failed closed at its prerequisite gate as designed.
[Ordinary Snapshot job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615829035/job/156182289305)
succeeded: 4380 tests in 164.510s, OK (skipped=2). Verbose output shows twelve
`tests.test_private_property_versioned_index.VersionedIndexTests` methods
nine times each (96 additional appearances versus one occurrence each);
existing imports of that TestCase expose it to unittest discovery.
No repeated test may be deduplicated.

Correction: preserve ordered occurrence lists, exact assignment multisets and
per-identity occurrence ordinals for start and outcome events; class-fixture
events without a started test retain ordinal zero. Keep all occurrences of an
identity within one defining module/shard; reject ambiguous cross-module
identities, missing/excess occurrences and changed outcomes. Report discovered
occurrence count, unique IDs and repeated occurrences separately. No production
or legacy workflow change. Regression: 11/11 local tests, including repeated
identity, cross-module collision, lost occurrence and changed ordinal.
Separate synthetic CLI with repeated imported TestCase: 28 discovered
occurrences, 13 unique IDs, 15 repeats, 23 starts (class fixture skips);
exact serial/2/4 outcome parity PASS. Python compile PASS. New hosted
comparison pending. Main's concurrent handover additions preserved by merge.

## Hosted failure and correction – experiment attempt #2

[Experiment #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50616668883):
baseline job 156184894743 executed successfully through
`test_private_property_admin_cas.AdminCASTests.test_admin_lock_timeout_does_not_consume_intent`,
then the profiling result callback and stop callback raised
`TypeError: 'str' object is not callable`. The real test fixture assigns
`self.id = "a"*64` during setUp for its synthetic ledger. Calling
`test.id()` again after execution begins is therefore unsafe.
Shards skipped and comparison job 156185767040 failed closed at its prerequisite.
[Ordinary Snapshot job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50616668914/job/156184894616)
succeeded: 4406 tests in 163.942s, OK (skipped=2).

Correction: capture each selected TestCase object and its immutable logical
identity before any test/fixture executes, bind it to the active test and
occurrence ordinal; timing and all result callbacks use the bound identity.
For subtests, hash the frozen parent identity with the subtest description
rather than calling the mutable parent's id(). Unstarted fixture-level events
are accepted only from unittest's fixture error holder; unexpected outcomes
or mismatched stop object fail closed. No ordinary test or workflow modified.

Local validation: 13/13 benchmark regression tests including mutation during
setUp, repeated same object, subtest skip and success/failure/error/skip/
expected-failure outcomes; Python compile PASS. Fetched exact failing AdminCAS
test and 22 transitive Python dependencies from PR head b923020 (blob SHA
verified), ran actual 13/13 AdminCAS tests with corrected result recorder,
including multiprocessing, matching all starts and successes to discovered
IDs. Initial stdin-based local harness failed only because multiprocessing
spawn could not reopen stdin; re-ran from a guarded Python file, PASS.
Separate CLI experiment using that exact subset plus synthetic imported and
mutating-ID fixtures: 65 discovered and executed, 52 unique IDs, 13 repeated
occurrences, exact serial/2/4 outcome parity PASS. Local runtime differs from
hosted CI and the full repository suite is not tested locally. New hosted
comparison and any performance claims remain pending.

## Hosted failure and correction – experiment attempt #3

[Experiment #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50617600728):
serial job 156187788670 and all six 2/4-shard jobs succeeded. Compare job
156190068319 failed its exact event comparison. Downloaded all seven original
JSON artifacts (ZIP IDs 17362618149, 17362409809, 17362907165, 17363240284,
17363025892, 17362871301, 17363475112; ZIP integrity and listed sizes matched).
Each cohort: 4411 selected occurrences, 4408 started, 4407 success events,
4161 successful subtest events and 2 skip events; total 12978 events. Exact
selection, starts, main outcomes and skip events match. In each parallel cohort
26 subtest hashes are absent versus serial and 26 replacements present, all
successful subtests, isolated to the same nine parent test methods in eight
test modules. Exact check correctly blocked; no silent normalization.

Source review identifies volatile descriptions: generated pointer bytes and
signed custody values, function/lambda repr addresses, Mock repr, temporary
certificate paths, and synthetic identity request/network objects. Correct
the nine tests' subTest diagnostic labels to explicit stable semantic case
names (36 total subtest cases, including unchanged stable cases in the same
loops). Use strict zip to guard label cardinality; original scenario values,
iteration order, fixtures and assertions are preserved. AST differential
comparison (after removing only label plumbing) proves all eight files
otherwise unchanged. No benchmark comparator, ordinary workflow or production
code change.

Validation: exact nine methods and their source dependencies downloaded from
PR head 11d68c9; two separate local processes each 9/9 methods and 36/36
subtest successes, byte-identical event lists; benchmark regressions 13/13.
Original full artifact comparison reproduced failure. Counterfactual replay
on in-memory copies replaced only 36 hash fields per cohort by freshly
measured case-label identities, bound by parent/occurrence/subtest ordinal
with outcome and other fields unchanged; unchanged exact comparator PASS
for 4411 discovered/4408 started across 1/2/4. This is diagnostic simulation,
not an actual rerun of the full suite. Real new hosted comparison still
required. Original artifacts were not modified.

Observed job durations: baseline 237s; 2-shard jobs 191/157s (max 191,
sum 348); 4-shard jobs 103/104/108/103s (max 108, sum 418). Comparison 31s.
These values show promising latency but not yet a qualified production
speedup; the experiment includes baseline sequencing and extra runner work.

## Remaining stages

1. Review hosted legacy CI and experimental 1/2/4 comparison on the exact same PR
   merge revision; compare legacy unittest log count and skip results with
   experimental serial. Inspect failures, runtime environment and the complete
   report. Never weaken comparison to achieve speed. If order dependencies or
   divergent runtime versions are observed, investigate them before promotion.
2. Measure repeated representative trials; choose a measured balance between
   latency, runner work and stable test outcomes. Estimate steady-state critical
   path and total runner minutes from actual per-job timings, not only test times.
3. Separately test dependency cache (same dependency semantics, cache only
   installation inputs, always run tests) and checkout savings only after
   repo fixture/data dependency census. Keep full checkout until evidence
   establishes safe alternatives.
4. Only after parity and performance are verified, propose a separate PR for
   permanent workflow change preserving the current `Snapshot storage tests / test`
   check as a fail-closed aggregation gate. Validate missing/skipped/cancelled
   prerequisite behavior and protected branch rules. Maintain a serial fallback.
5. After Snapshot workflow is completed and verified, inventory other workflows
   by PR frequency, duration, runner-minute totals, triggers and overlap. Prioritize
   frequent PR checks, without changing their safety requirements.

Preliminary goal 2–3 minutes was an estimate, not a measured result.
