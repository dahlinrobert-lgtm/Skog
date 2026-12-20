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

## Hosted success – experiment attempt #4 (merged PR #1943)

[Experiment #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618969888)
and [ordinary test job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618969830/job/156192032169)
both succeeded on PR merge revision `298b4ce8cb06c2209017b23ce2f3c7cb64e66d58`.
PR #1943 is merged (main merge commit `eca36cc6d4951b992444d8a1fc53be65bcf504b8`).
Downloaded all eight ZIPs including summary 17363622229; their SHA-256 digests
match GitHub metadata and ZIP CRC checks passed. Independently replayed the
unchanged comparator on the seven original JSON reports; output equals hosted
summary exactly. Each cohort: 4411 discovered, 4315 unique IDs, 96 repeated
occurrences, 4408 started, 4407 success, 4161 subtest_pass, 2 skip, 12978
total events, exact outcome parity PASS. Ordinary unittest log: 4408 tests,
170.524s, OK (skipped=2), same revision.

| Configuration | Max test runner (s) | Max full job (s) | Sum full jobs (s) |
| --- | ---: | ---: | ---: |
| Serial benchmark | 222.83 | 287 | 287 |
| 2 shards | 101.14 | 157 | 310 |
| 4 shards | 50.61 | 105 | 402 |

Compare job 32s. Full experimental wall time 488s; current benchmark is
sequenced baseline → shards → compare, not a production critical path.
Hypothetical parallel-stage critical paths (excluding baseline, queue and
future overhead) 189s for 2, 137s for 4. Four shards reduce runner test
latency 77.3% versus instrumented serial, but full job work rises.
This single successful parity cohort does not establish a stable speedup.
The ordinary unittest runner is faster than instrumented serial; do not
substitute benchmark speedup for legacy workflow speedup.

## Dependency-download cache trial (candidate)

Reuse existing experimental workflow, baseline/shard comparator and the
same dependency constraints; no new parallel source of truth for production.
Introduce `.github/ci/snapshot-requirements.txt` as a trial manifest
with identical ordered package specifications to the ordinary inline pip
command, and add an offline stdlib regression comparing them. The experimental
baseline and shards use setup-python pip cache keyed by this manifest and
always install all requirements into the fresh environment. No installed
environment, test output, artifacts or skipped test execution is cached.
Compare job and its fail-closed checks unchanged. Full checkout retained;
legacy workflow unchanged (blob `58cf80a95f103a17cd0d5590d6bec03a5ac0aa47`).
No production/data changes.

Validation: 14/14 local benchmark and manifest tests, static YAML/manifest
contract PASS. Full hosted suite and cache performance pending. Record actual
cache restore/save and hit/miss, setup + install durations together (not
installation alone), package fingerprint, full test parity, job and runner
minutes. Baseline precedes shards so it can populate the cache; a previously
existing matching cache or runner differences limit cold/warm causal claims.
Compare against no-cache attempt #4, repeat if necessary; do not promote if
cache total setup/installation adds latency or parity fails. Trial cache
manifest triggers experimental PR; ordinary check still triggered by changed
regression test. If later migrating legacy to the manifest, adapt the parity
regression to the new shared contract.

## Hosted cache trial – merged PR #1946

[Benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50620245340)
and [ordinary test job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50620245434/job/156196033626)
succeeded on PR merge revision `cce9d19c991567c87e16f46a93398fb8730c351b`.
#1946 merged at `8a82c3bc470d08e08a3e5f651c7e0cc5c837f317`.
All eight artifact ZIPs, including summary 17363524870, downloaded; GitHub
SHA-256 digests and ZIP CRC validated. Unchanged comparator independently
replayed on seven reports: exact equality with hosted summary. 4412 discovered,
4316 unique, 96 repeated occurrences, 4409 started, 4408 success, 4161
subtest_pass, 2 skip, 12980 events. Ordinary unittest: 4409 in 159.876s,
OK (skipped=2). Benchmark test runner serial 215.468s; two shards max
101.760s/sum 195.439s; four max 52.889s/sum 196.288s. Four-process test
latency reduction 75.5% vs instrumented serial, not end-to-end speedup.

Cache log: baseline restored a non-primary 96 MiB cache, saved the current
key; all six shards restored the primary ~206 MiB cache. Setup+install
measured as timestamp difference from setup-python step start to next
download-artifact (shards) or profiling step (baseline), including restore
and installation. No-cache shard observations (s): 15.383, 17.181, 17.576,
18.359, 18.838, 19.446, median 17.968; cache shard observations 16.833,
17.429, 18.418, 18.746, 20.336, 20.431, median 18.582. Baseline 17.290s
without cache vs 18.279s with cache, excluding post-job cache save. Different
revision, runners and one additional test limit causal inference, but observed
combined elapsed did not improve. Do not promote pip cache; deactivate it in
next experiment while retaining shared requirements and mandatory installation.
This is a performance choice, not a correctness failure. No cache deletion.

Checkout timestamps for cached trial: shard checkout 25.9–67.6s; compare
25.788s (previous no-cache compare 27.509s). Compare itself took roughly
0.33s from compare CLI start to artifact upload start; full compare log
span ~29.1s. Full approx job log spans baseline 269s; two shards max 157.5s
and four max 141.5s (one checkout outlier); compare 29.1s. They exclude queue
and may differ slightly from GitHub job duration. Ordinary log span 216s.

## Checkout trial – isolated comparator only

Complete recursive Git tree census from main 8a82c3b (3058 entries, not
truncated): data 1105 blobs / 892154806 bytes, docs 423 / 70463416,
scripts 551 / 4596249, tests 443 / 2931669. These are logical tracked
blob sizes, not compressed transfer sizes. Full repo test fixture dependency
census remains incomplete: no data/docs/assets excluded from baseline,
all six shards or ordinary workflow. No coverage reduction by assuming
large files are unneeded.

Reuse the existing experimental compare job, which only reads seven
downloaded JSON reports, uses the stdlib comparator script and writes a
summary. The compare job alone uses non-cone sparse checkout for
`/scripts/ci_snapshot_benchmark.py` and runs it directly with Python
isolated mode (`-I`); no import from repository packages or data is needed.
Keep checkout action version, same revision, permissions, prerequisite
guard, artifact validation, report comparator and upload settings.
Deactivate pip cache in baseline/shards, retaining full checkout, same
requirements and all tests. Legacy workflow and benchmark script unchanged.
No production/data changes or new workflow.

Local checks: 15/15 focused regression tests, including standalone CLI
with only script and fixture JSON, positive and negative outcomes. Static
YAML contract PASS. Created a synthetic Git repo, set the exact non-cone
sparse path and verified only the script was present, then replayed actual
#1946 JSON archives via `python -I` from that checkout: summary exactly
matched hosted result. This validates local independence and sparse
pattern, not hosted checkout timing or GitHub partial-clone behavior.
Hosted checkout + exact full-suite comparison pending. Measure actual
compare checkout and job elapsed; no permanent change until verified.
For full worker checkout, continue fixture dependency census before any
exclusion. If not safe, retain full checkout and focus on independent
parallel scheduling and fail-closed aggregation. 

## Hosted sparse comparator – merged PR #1948

[Benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50621437188)
and [ordinary test job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50621437136/job/156199774085)
succeeded on PR merge revision `2c22eb733c9dfd8ae92964455a81afe9fc9ce18c`.
#1948 merged at `9602dd509d28e0e1fa24c20981c406f9ed5b0eaf`.
All eight artifact ZIP hashes and CRCs verified, including summary 17364661214;
original comparator local replay exactly equals hosted summary.
4434 discovered/4338 unique/96 repeats/4431 starts/4430 success/4167
subtest_pass/2 skip, exact 1/2/4 parity. Ordinary 4431 in 186.717s,
OK (skipped=2). Inventory changed from prior trial; no assumption about
why the full difference occurred. Instrumented serial 200.493s, two-shard
max 101.137s/sum 195.051s and four max 51.157s/sum 185.273s.

Compare sparse checkout observed in hosted git log (`--filter=blob:none`),
checkout to setup-python 1.100s versus 25.788s in #1946 (95.7% shorter);
compare job log span 4.523s versus 29.082s (approx. 84% shorter).
Baseline/shard full checkout preserved. Log spans exclude queue:
serial 283.809s, two max 151.287/sum 301.090s, four max 106.898/
sum 390.590s, ordinary 235.723s. Indicative hypothetical steady-state
critical path 111.421s for four workers plus compare (excluding queue and
any eventual aggregation overhead), not actual permanent gate timing.
Four worker runner work is higher than ordinary serial. Full fixture
dependency census remains incomplete; retain full checkout for all workers.

## Independent scheduling candidate – historical timing hints only

Reuse benchmark script, whole-module partition and exact comparator.
Freeze an advisory timing profile `.github/ci/snapshot-timing-profile.json`
from SHA/CRC-verified #1948 baseline artifact 17364227021, source revision
2c22eb7, containing only 422 module names, discovered occurrence counts and
ceil of measured per-module milliseconds (min 1). Canonical JSON fingerprint
6abedd682fe170cc85cd95a82af68ff0e4a8d846b6034599d4a86db1325119a8.
This is not a test-selection list or a cached result. Every worker discovers the
current complete suite independently. Existing weights scale with current
occurrence counts; unknown modules get an estimate from the historical
weighted mean per occurrence; removed modules are not included. Integer
weights and deterministic whole-module greedy assignment; exact discovered
IDs, repeated occurrences and fixtures retained. Malformed profile fails
closed. Weight distribution using previous inventory: 2 × 99874ms or
4 × 49937ms estimated, not measured current durations.

Remove only shard dependency on baseline and baseline artifact download.
Baseline and all six workers can be scheduled independently; baseline still
fully runs on this experiment, legacy ordinary gate unchanged. Every report
and summary binds the canonical profile hash. Comparator independently
recomputes assignments using current reference inventory and same profile,
checks same revision/environment/discovery and exact event/occurrence
multisets, rejects missing/duplicate/extra shards and mismatched profile.
Old baseline-driven mode retained for archived replay and fallback experiments.
Compare stays fail-closed on prerequisite status and sparse checkout now
includes exactly script and profile. No cache, no production or data changes.

Local verification: 18/18 focused unittest regressions (new/grown/removed
modules, invalid profile, wrong profile hash/revision/environment/assignment/
outcomes, missing reports). Synthetic CLI: six 2/4 shards completed before
the serial reference existed, 5 current modules incl 3 absent from historical
profile, exact parity PASS. Static YAML contract PASS, original #1948 archive
comparison still exact. Full hosted independent trial and measurement pending.
Measure worker ready/start overlap, max/sum elapsed and runner work; experiment
still waits for serial reference, so do not equate experiment wall time with
future permanent gate. Next, qualify a standalone aggregator (complete
inventory/assignments/worker outcomes, mandatory gate and serial fallback)
and protected branch rules before replacing existing serial check. Full worker
fixture census can remain deferred if retaining full checkout; no exclusions
until separately verified.

## Hosted independent workers – merged PR #1949

[Benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50622613925)
and [ordinary test job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50622613987/job/156203429776)
succeeded on PR merge revision `8bf078cdf42a82c4e59b83f8d08f63b0433f2589`.
#1949 merged at `f743792887776a4b01e90a22eb12683c406f19b8`.
All eight original artifact ZIPs verified GitHub SHA-256 and CRC; original
comparator with committed profile independently reproduced hosted summary
17364961191 exactly. 4437 discovered / 4341 unique / 96 repeats / 4434
starts / 4433 success / 4180 subtest_pass / 2 skip. Ordinary 4434 tests
200.127s, OK (skipped=2). Missing-start difference is exactly three tests
in a skipped setUpClass fixture; no unexplained omission in observed run.
Instrumented serial 196.752s, two-shard max 103.980/sum 183.696s, four
max 53.148/sum 183.618s. All six worker log starts 12:03:47.263–
12:03:59.172 UTC, baseline 12:03:48.775; all six workers finished before
baseline, demonstrating independent scheduling. Job log spans (not billed
minutes or queue-inclusive durations): baseline 250.763s, ordinary
247.393s, two max 155.067s/sum 282.499s, four max 106.500s/
sum 381.172s, compare 5.153s. Compare checkout 1.248s. Four-worker wall
span earliest to last worker finish 108.086s. A future four-worker
gate of similar duration may approach 113s without queue/extra
aggregation overhead; no permanent gate time verified.

## Standalone completeness candidate (experimental)

Extend existing stdlib benchmark script and workflow, no new production
workflow. A separate `qualify` job depends on the shard matrix only and
can execute before baseline; it downloads only worker reports, checks
2 and 4 cohorts independently against explicit workflow revision and the
committed profile, and publishes two qualification summaries separately
from exact baseline comparison. Existing compare (which still proves
observed serial parity) and ordinary workflow remain unchanged.

Each worker must be successful; exact index set, cohort size, canonical
profile hash, environment, revision, full discovered inventory and expected
whole-module assignment must match. All selected occurrences accounted for
independently: per-test start ordinals, terminal success/expected failure/
skip or actual subtest skip; invalid/failing outcomes, missing starts or
terminal outcomes and unexpected fixture events fail closed. Explicit setup
fixture skips can account for unstarted occurrences only for exact selected
class/module scopes with no starts, no overlap or duplicate scopes and a
valid reason hash. Partial or ambiguous fixture skips (including teardown
skips) conservatively fail rather than assume coverage. Repeated occurrences
never deduplicated. Both current known skip events supported, including
three not-started methods under one class fixture skip. This is a
completeness check within trusted CI reports, not a proof of future serial
parity or authentication against malicious code altering both tests and
reporter. Exact parity experiment and ordinary gate still required for this
trial. Explicit serial fallback must be preserved in any future promotion
and not automatically turn failed worker checks green.

Local validation: 23/23 focused regression tests; reject failed/missing/
duplicate/extra worker, revision/environment/profile/assignment mismatch,
bad/duplicate/missing events, unknown or overlapping fixture scope,
repeated occurrence loss. Valid class/module/subtest skip fixtures pass.
Static YAML contract and shell prerequisite negative checks success/failure/
cancelled/skipped/empty passed. Actual six #1949 original reports replayed
without any serial file in isolated CLI directory: 4437 accounted, 4434
started, 3 fixture-skipped for both 2/4, `complete=true`,
`serial_parity_asserted=false`. Missing-event mutation denied no output;
original exact comparator still reproduces original summary. Hosted
qualification and exact parity pending.

Branch protection GET returned 403 (integration), rules/branches endpoint
not allowed. Exact required-check contexts/ruleset constraints unknown;
no permission or protection changes. Before permanent workflow change,
obtain owner evidence (branch protection/rulesets) or readable API and
verify unchanged named required check path and branch triggers. Plan
explicit serial switch/fallback and no auto-pass on failed/skipped/cancelled
worker. Keep full worker checkout; broader fixture dependencies still
not fully inventoried. 

## Hosted standalone completeness – merged PR #1950

[Benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50623577273)
and [ordinary test job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50623577244/job/156206440377)
succeeded on PR merge revision `48ab677092d2f35b2fed56db4de71829d9543db3`.
#1950 merged at `d293aa9a7c303ee3de25c8707dc98c8e0e7f746b`. All nine
original ZIPs verified GitHub SHA-256 and CRC; original exact comparator
and both standalone qualifications independently reproduced hosted artifacts
17364359463 and 17365605674 exactly. 4442 discovered / 4346 unique / 96
repeats / 4439 starts / 4438 success / 4197 subtest_pass / 2 skip.
Both cohorts independently account for all occurrences: 4439 started,
3 explicit fixture-skip occurrences, complete=true, serial_parity_asserted=false.
Ordinary 4439 tests, 185.968s, OK (skipped=2). Instrumented serial
218.637s, two-shard max 115.145s/sum 218.785s, four max 49.481s/sum
185.910s. Approximate job log spans (not billed minutes, exclude queue):
ordinary 236.057s, baseline 290.208s, two max 188.219s/sum 342.626s,
four max 98.764s/sum 369.254s, qualify 4.996s, compare 6.149s.
Qualify finished 12:16:40.211 UTC, baseline 12:18:07.864 UTC (87.653s
later). Four-worker wall interval from earliest runner log to latest cleanup
109.757s; with similarly short gate ~115s excluding future queue overhead.
Full experiment still includes baseline and both cohorts, so do not equate
workflow completion with four-worker-only gate latency.

## Promotion rehearsal and explicit serial route (candidate)

Before changing the authoritative ordinary workflow, stage a temporary,
narrow-trigger shadow workflow `.github/workflows/snapshot-store-promotion-rehearsal.yml`
with a distinct workflow and job name (no collision with existing
`Snapshot storage tests / test`). Reuse existing runner, profile, requirements
manifest, qualification script and proven sparse gate. This separate rehearsal
is necessary to measure the four-worker-only critical path and demonstrate
intentional serial switching without altering ordinary PR acceptance; remove
or archive after promotion. No push or schedule. PR trigger only the rehearsal
files; workflow_dispatch supports explicit serial (default) or parallel.
On PR, four workers independently discover all tests, gate needs workers and
serial (serial intentionally skipped). Manual serial runs full unmodified
`python -m unittest discover -s tests -v` with identical requirements, all
workers intentionally skipped. Test-worker checkouts stay complete.
Gate always runs when Actions permits; validates two exclusive allowed status
tuples using small stdlib script:
parallel = (serial skipped, workers success), serial = (serial success,
workers skipped). Every other combination, missing mode/status, unexpected
value, failed/cancelled worker or both routed jobs running denies. No
continue-on-error, auto-fallback, rerouting of failure or parallel artifact
dependency for serial. Parallel route subsequently runs actual complete
cohort qualification with current GITHUB_SHA and same profile. A manual
serial run is evidence, cannot override a failed PR check. The eventual
permanent fallback needs explicit reviewable mode choice or workflow
revert, not a bypass; design pending branch-rule evidence.

Local 25/25 focused tests, including all 144 mode/status combinations (two
allowed) and five CLI exit cases, static workflow and exact legacy serial/
dependency equivalence checks PASS. Isolated three-file gate with original
#1950 four worker reports qualifies all 4442 occurrences; both exclusive
mode CLI paths pass and serial success + parallel failure denied.
Existing legacy and benchmark YAML byte-identical; no production/data/
credential change. New PR parallel route hosted test pending; after merge,
manual serial dispatch needed (no dispatch capability in integration).
Branch detail reports protected=true but legacy protection summary disabled
and contexts empty; detailed protection endpoint 403 and rules endpoint
unavailable. Not evidence of absence of required rulesets. Robert agreed
to provide read-only screenshots of Settings → Rules → Rulesets and
Settings → Branches. No protection change or permanent promotion until
exact active rules/checks verified. 

## Hosted parallel promotion rehearsal – merged PR #1951

[Parallel rehearsal](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50624690102)
and [ordinary serial workflow](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50624690045)
succeeded on PR merge revision `72e746753491f60ee261a371fc88c5a8f679455f`.
#1951 merged at `b3aba86ef7be9fb26359d5c1f396b0e27273d5da`.
Four workers and candidate gate succeeded, serial intentionally skipped.
All five original ZIPs passed listed SHA-256 and CRC; independent local
qualification matched hosted report exactly: 4444 discovered occurrences,
4348 unique, 96 repeats, 4441 started, 3 explicit fixture skips, zero
unexplained. Legacy 4441 tests in 194.795s, OK (skipped=2). Approximate
log spans: legacy 250.825s; workers 90.486/111.871/98.085/98.214s,
gate 3.720s. Earliest worker log to gate end 127.131s (49.3% shorter
than legacy log span); sum worker plus gate 402.376s (60.4% more runner
log time). Not billed minutes; excludes initial queue. Candidate is not
yet the authoritative check, and permanent route selection adds overhead.

Owner supplied screenshots: active Protect main ruleset targeting default
main, empty bypass list, restrict deletion, block force pushes and require
PR enabled. Lower screenshot confirms Require status checks to pass is unchecked in
Protect main, as are deployment, code scanning, quality and coverage rules.
Settings > Branches screenshot still pending; API classic protection summary
is disabled with no contexts, but do not infer other rulesets are absent.
[Manual serial rehearsal #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50625258360)
succeeded on main b3aba86ef7be9fb26359d5c1f396b0e27273d5da: serial success,
workers skipped, candidate gate success. Serial log 4441 tests in 201.529s,
OK (skipped=2); gate log explicitly verifies exclusive route.
No branch rules or production infrastructure changed.

## Permanent workflow candidate (draft, HOLD before merge)

Preserve workflow name and `test` job ID and existing PR/push path filters;
extend filters to the five actual shared CI inputs. Add a strict, versioned
`.github/ci/snapshot-route.json` with `parallel` as proposed default.
A sparse stdlib-only route selection validates the config and exposes only
one of two literal modes; missing/invalid/duplicate/extra fields fail.
Four whole-module workers use full checkout, existing profile, dependency
manifest and exact qualification; alternatively the sole serial job runs
the exact original full unittest command with the same 13 installation
constraints. The always-running named `test` gate requires successful
route selection and exclusively successful selected route, then complete
same-revision reports for parallel. No automatic fallback, no permissive
failure handling. An intentional rollback is a reviewed PR changing the
versioned route to serial (or reverting this workflow), never an alternate
manual run used to clear a failing PR. Original benchmark and rehearsal
remain unchanged until permanent hosted verification.

Local 27/27 focused regression tests, including all 144 route/status
combinations, strict config and CLI, frozen legacy dependency constraints
for both install routes, exact gate adversarial fixtures; compile and
static original path/name/command/exclusive-route checks PASS. No full
repository test run locally; exact hosted benchmark and permanent
candidate PR checks required on current revision. Do not mark ready or
merge until owner status-check/branch settings evidence, the completed
serial rehearsal and candidate hosted results are verified, and latency
vs runner use is accepted. Verify again after merge on main; measure the
added routing job overhead. Only then retire the temporary PR rehearsal
and move to the other PR-workflow inventory.

## Permanent gate merged and verified – #1952

#1952 merged at `5a96dbc21a2d94b76cb110fdbbbd8ec4b2750e99`.
[PR permanent check](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50625955754)
and [exact benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50625955777)
success on PR merge revision `0b65bd468fb45a528ca4a4d06cb62bcbfcacf145`.
All 14 ZIP artifacts SHA-256 and CRC checked. Replayed exact comparator
and both benchmark qualifications plus permanent gate qualification,
each identical to hosted JSON. Additionally replayed original exact
comparator with benchmark serial + two-worker reports + actual permanent
four-worker reports: exact test identities/occurrences and outcomes PASS.
4446 discovered / 4350 unique / 96 repeats / 4443 starts / 3 explicit
fixture skips, zero unexplained. Serial benchmark 4443 in 175.244s,
OK (skipped=2). Permanent PR route and gate success, serial skipped,
four runner logs 82.618/101.358/112.233/81.270s, route 4.787s, gate 4.017s.
Wall from route log start to gate cleanup 139.660s, total log spans
386.283s. Earlier ordinary serial log span 250.825s: -44.3% waiting,
+54.0% summed runner log seconds; same-revision instrumented benchmark
serial 226.956s: -38.5% wall. Not billed usage, initial queue excluded.
Owner explicitly prioritizes latency over aggregate runner log time
provided quality remains unchanged.

[First main push](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50626395911)
confirmed success, exact final gate `test`, four workers success, serial
intentionally skipped, all five ZIPs digest/CRC verified and local
qualify reproduced hosted report exactly: 4446/4350/4443/3, complete=true.
Main run route 2.487s, workers 111.651/117.707/106.687/95.178s, gate 4.178s,
wall 142.952s (43.0% below previous ordinary serial span), total 437.888s
(74.6% above previous ordinary serial). Variability is real; no fixed SLA.
Main new check proves standalone completeness, not a simultaneous serial
reference on that push. Exact serial parity was demonstrated on PR above.

Snapshot rollout verified. Retire only automatic PR trigger of the
temporary promotion rehearsal; preserve manual dispatch and all jobs for
diagnostics and Git history. Keep exact benchmark PR trigger on CI engine
changes and manual dispatch, and existing permanent serial route.
No production workflow, trigger, data or branch-protection change in
cleanup beyond removing the redundant rehearsal PR trigger.
Local 27/27 focused regression and parsed YAML equality after removing
only pull_request PASS. Owner Protect main screenshot shows no required
status checks; classical branch summary disabled/empty contexts. Settings
> Branches screenshot still not supplied; no claim that other rules
cannot apply, no rule changes. Cleanup PR review still required.

Proceed with [PR CI inventory](PR_CI_INVENTORY_20261220.md).

## Updated remaining stages

1. Permanent Snapshot rollout and exact PR parity verified; keep monitoring
   runtime variation and correctness. Retain the serial rollback and exact
   benchmark on engine changes. No change to branch settings.
2. Merge reviewed cleanup of automatic promotion rehearsal; preserve manual
   diagnostic workflow. Full worker checkouts remain until separately proven safe.
3. Seven-day PR workflow inventory completed; next candidate: UI dependency
   and checkout proof with same tests, revision and runtime. See linked inventory.
4. Review remaining frequent PR workflows in measured priority order;
   never weaken their safety contracts.
