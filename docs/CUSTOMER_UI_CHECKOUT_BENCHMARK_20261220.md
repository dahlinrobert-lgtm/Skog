# Customer UI checkout benchmark – evidence-first experiment (2026-12-20)

Task CI-UI-001. Owner approved continuing PR CI optimization after #1953.
#1953 merged at c555c915eb65c82ae0ee049719a967db6698ef47; [UI PR check](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627068325)
succeeded. Snapshot workflow unchanged. Current source tree census at that
revision (all root/subtree Git tree listings untruncated): 2968 ordinary tracked
blobs, 972024972 bytes. data/ holds 1105 blobs, 892154806 bytes (91.783%).
Retaining all non-data tracked files leaves 1863 blobs, 79870166 bytes.
Git blob size, not actual transfer, disk usage after Git metadata, or timing.
Latest main advanced to cd4e7026a77a65ae43febb691d79a5a8e0b2edcc during
preparation; compare showed independent Sentinel test/workflow and doc changes
only. Required main docs reread and ordinary UI YAML blob unchanged
e66473616113d1d5ba55fb771d5edc9b258ed30b. Current candidate branch based on
that latest main, static census values remain explicitly tied to earlier hash.

## Dependency review

Read 103 source/test files: customer JS, SQLite and browser fixtures,
disposable DB runner, six national archive tests and their direct scripts.
Actual local reproduction fetched 154 tracked code/fixture files with exact
Git blob SHA verified. Source and published page under docs/skogskoll both
required; three national archive JSON evidence documents required;
data/national archive path strings are fixture metadata and test-generated
temporary archives in the reviewed paths, not proof of a complete
dependency closure. A first minimal local replay exposed missing Supabase
shared search modules, then a missing disposable DB workflow YAML; both
are actual dependencies outside skogskoll/. Conservative candidate
therefore retains every tracked path except data/ (including .github,
supabase, docs, all scripts/tests, config, requirements, data-platform).
No production data downloaded, modified, or removed from Git.
No claim that static review alone proves absence of other dependencies.

## New temporary benchmark

Distinct, narrow PR trigger and manual dispatch, not the ordinary UI check.
Matrix full and sparse on identical GITHUB_SHA, same Ubuntu/Node 22 setup,
same HTTP/1.1 checkout transport, no persistent checkout credentials. Sparse
non-cone patterns /* and !/data/. Census validates all tracked materialization
before/after tests and checks actual revision. Keep both cohorts and comparison
fail-closed; no continue-on-error. Measure checkout interval separately in
logs. Script SHA-256 binds exact ordinary YAML
ea52e2d1d09e251e117a339c147a21c350ca670a5c195c7b345fa7b283189b2e.
Extract 24 unchanged one-line test commands, execute with Bash -e/pipefail,
capture actual outputs and require all pass. This is intentionally a frozen
experiment: any change to ordinary YAML blocks until reviewed/rebound.
Parser requires complete flat Node TAP identities/ordinals and matching
summary, and Python unittest verbose reported identities/matching count/OK.
Unexpected nesting, skip, failure, missing/duplicate summary, missing command,
revision/runtime mismatch or differing identity/outcome blocks. Records
per-command sequence including repeated labels. This proves *reported*
test identity/outcome parity, not unreported Python subtest identities,
assertion-level parity or future dependency closure. Per-cohort actual
materialization and report compared; reversible negative control removes
one real docs/skogskoll/index.html fixture from ephemeral checkout, requires
the customer UI test to fail with ENOENT on that path, restores exact bytes.
No change to the original check, workflows, data, settings or triggers.
Full checkout remains authoritative.

## Local verification and limitations

Six new regression tests PASS, including actual Git non-cone sparse checkout
fixture with omitted data and missing non-data path rejection; parser/count,
identity, provenance, runtime and workflow drift negative mutations.
Static parsed workflow checks and Python compile PASS. Original hosted main
job 156215182638 log (50626395846): parsed all 24 test commands, 197 Node
+ 376 Python reported passes = 573. Local reduced fixture reproduction
with Node 24 (explicit TAP reporter via NODE_OPTIONS, not hosted Node 22)
and Python 3.12: 23/24 commands, 559 reported passes exactly equal prior
hosted identities/outcomes for those commands; actual missing published
fixture negative control PASS. The Chrome metadata GPG test command fails
locally under unavailable GPG agent (synthetic signature generation exit 2,
agent_unavailable). No skip or relaxation added; both hosted cohorts must
execute the original command with SKOGSSIKT_TEST_SKIP_GPG_AGENT unset and
pass. Initial minimal reconstruction missing Supabase and workflow dependencies
corrected; no full/local CI success claim.

Next: await actual full, sparse and compare hosted runs; verify all three
artifacts and independently replay compare against exact revision; verify
ordinary UI check and Snapshot check on same PR. Measure checkout and
whole job latency before any permanent promotion. If no comparable
speedup or a test/report fails, investigate without weakening the gate.
Repeat representative measurements; consider separately reviewed permanent
change preserving required check name/triggers and conservative fallback.
Longer-term: potential tighter closure, only with new evidence. Other
PR candidates remain as ranked in [PR CI inventory](PR_CI_INVENTORY_20261220.md).

## First hosted experiment verified – #1956

#1956 merged at `6be225a2f22f4e69db6d5c9947d4f657c3c74d36`.
[Benchmark #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50628264462)
completed successfully on PR merge revision `2567455a90b190719bda6757a5732c6c81eb805b`.
Both full and sparse cohorts and exact reported comparison passed.
[Ordinary UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50628264406)
and [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50628264414)
also succeeded on the PR; [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50628834394)
and [main Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50628834402)
succeeded after merge. All three original ZIPs passed listed SHA-256 and
ZIP CRC, independent original comparator reproduced exact hosted JSON.
Both cohorts executed all 24 original commands and reported 573 passing
test occurrences (including previously locally blocked GPG signature test),
same reported identities/outcomes, real missing-file negative control.
Runtime equal: ubuntu26 image 20261214.36.1, x86_64 Linux, Node v22.24.0,
Python 3.14.4. Full 2973 tracked/materialized files, 972079341 bytes;
sparse 1868 materialized, 79924535 bytes, zero of 1105 data files.
Not unreported subtest/individual assertion evidence or proof for future
revisions.

Measured checkout interval full 50.853813340s (job 156221032079), sparse
3.706115486s (job 156221031798): -47.147697854s, -92.7%. Job log span
71.420s vs 21.746s (-69.6%, excludes initial queue), comparison 3.483s.
Test commands themselves 13.472082213s vs 15.047528438s; improvement is
checkout, not test omission. Materialized byte reduction 91.78%, not
network/billed volume. One paired trial; variance, normal PR wait time
and ordinary workflow promotion still unverified.

## Repeat trial candidate

Temporary experimental matrix extended to two independently scheduled
full/sparse pairs (four jobs total) on identical PR merge revision.
Checkout interval recorded in each report with exact trial number in
addition to existing logs; two pairs and exact cross-trial reported test
identity/outcome comparison. Require exactly four named artifacts (one
report.json each), exact runtime across all reports, exact within-mode
tracked/materialized census, same revision, full command sequence, no
missing/duplicate/extra trial, positive finite checkout measurements.
Metric `sparse_faster_in_both` records performance separately, not a way
to override quality gates. Preserve original comparison for historical
replay, all 24 commands, original negative control, HTTP/1.1 and checkout
patterns. No permanent workflow/trigger/data/permission change; experiment
still narrowly PR triggered and manual only otherwise. Two repeat pairs
selected to assess variability without adding steady-state runner cost.
9/9 local regressions PASS, parsed workflow matrix/fail-closed/static
contract and compile PASS; new code still reproduces first hosted summary
exactly. Synthetic clone of original reports labelled two trials exercised
new comparison successfully, not a new independent measurement.
Await hosted four jobs, comparison plus ordinary UI and Snapshot; verify
five ZIPs and replay, inspect timings. If benefit reproducible, stage
separate reviewed permanent rollout with conservative full fallback and
unmodified named check/triggers/test commands; then verify main and retire
automatic benchmark trigger. No permanent change until evidence.


## Repeat hosted trials verified – #1957

[#1957](https://github.com/dahlinrobert-lgtm/Skog/pull/1957) merged.
[Benchmark #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629242444)
succeeded on PR merge revision `fac0f63aba560ab79fe99b111c10ed1dbed2c4a0`.
All five artifact ZIP SHA-256/CRC validated, exact independent replay of
hosted summary using original comparator. All four cohorts executed the same
24 commands with 573 reported passing occurrences, exact reported identities,
multiplicity, outcomes and negative controls; no skipped command, not hidden
subtest/individual assertion evidence. Equal runtime across all four:
Node 22.24.0, Python 3.14.4, ubuntu26 image 20261214.36.1. Full checkout
2973 tracked/materialized files, 972091607 bytes; sparse 1868 materialized,
79936801 bytes, zero of 1105 tracked data files.
[PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629242488),
[PR Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629242482),
[main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629533173)
and [main Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50629533165)
all succeeded. Main inspected at `53c5d9c4755441a1b6cce7da11e432488fb0375d`.

| Paired trial | Full checkout s | Sparse checkout s | Full job log span s | Sparse job log span s |
|---|---:|---:|---:|---:|
| #1956 first | 50.853813340 | 3.706115486 | 71.420 | 21.746 |
| #1957 trial 1 | 13.522260449 | 4.036551945 | 34.706 | 21.776 |
| #1957 trial 2 | 27.843753661 | 3.506827247 | 44.848 | 22.454 |

Mean checkout 30.740s to 3.750s (-87.8%); mean job log span 50.325s to
21.992s (-56.3%). Log span excludes initial queue. Test command times
13.922 vs 14.559s, 13.943 vs 15.988s for repeated pairs; savings attributable
to checkout, not skipped tests. Three pairs are not a guaranteed speedup
for all PRs, network transfer or billing evidence.

## Permanent candidate (stage for review, not yet hosted verified)

Ordinary workflow preserves existing name, job ID, PR/push branch/path
filters (add guard and its test as dependencies), Ubuntu, Node 22, same
24 original test steps including GPG environment, read-only permissions
and HTTP/1.1. Exactly one checkout route selected by job-level literal
`UI_CHECKOUT_MODE: sparse`; full rollback is a reviewed change of that
literal to `full`, no automatic fallback/skip/second job. Both routes use
persist-credentials false as in the successful benchmarks. Sparse retains
all tracked paths except root data/ using tested non-cone patterns.
Before any test validate mode, exact GITHUB_SHA and actual presence/absence
of every tracked file according to route. Bad revision, unknown route or
missing required file fails the job. No fixture/data change, no branch-rule
change; existing tests still fail if a future data dependency is required.
No production storage, secrets or network sources touched.

Experimental comparator now recognizes exact old, proposed sparse and
explicit full YAML digests (review/rebind on other workflow drift) and
preserves the original 24 command sequence. The two guard blocks are not
test commands; they are separately executed by the ordinary check.
Historical default comparison binding retained. 12 local regressions PASS
including actual Git sparse/full switch, invalid mode/revision and missing
file failure, immutable command digest, explicit full fallback and report
binding. Parsed YAML verifies original steps unchanged, preserved paths,
exclusive modes and HTTP configuration. Full hosted ordinary route as
configured is not yet verified (benchmark full route previously passed).
Next: await ordinary sparse UI check, Snapshot and all four benchmark
cohorts + comparator on promotion PR; inspect guard log and exact test
sequence/outcomes; do not merge on a failure. After owner merge verify
main push UI and Snapshot, then retire automatic experimental PR trigger
in separate review, preserve manual evidence/replay. Inventory next ranked
PR workflows, no blanket test/path exclusions.

## Permanent sparse checkout verified on #1959 and main

[#1959](https://github.com/dahlinrobert-lgtm/Skog/pull/1959) merged at
`cc0a96117d7b8561a92653b78886490193f57fa9`.
[PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630142899)
and [PR Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630142902)
success; [paired benchmark #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630142971)
all four cohorts and comparator success on PR merge revision
`328c6edd46f6c994d69325c8680ef78a6199ab75`. All five original archive ZIPs
matched GitHub artifact SHA-256 and CRC; independently replayed exact
summary with the promoted comparator and YAML, local Git blob hashes
matched main. Equal runtime Node 22.24.0, Python 3.14.4, ubuntu26 image
20261214.36.1. Both pairs 24 original commands, 573 reported passing
occurrences, exact ordered reported identities/outcomes and negative
control. Full 2975 tracked/materialized files, 972145066 bytes; sparse
1870 materialized files, 79990260 bytes, zero of 1105 tracked data files.
Pair 1 checkout 28.004660518s → 4.017536755s; pair 2 25.941902518s →
3.694314450s. Five paired trials total: mean checkout 29.233278s →
3.792269s (-87.0%). This is checkout interval, not guaranteed PR elapsed
time, network transfer or billing.

[Main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50632501915)
and [main Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50632501910)
both success, Snapshot route/4 workers/final test successful, serial
intentionally skipped. Ordinary UI guard logs on PR and main confirm
exact revision, sparse route, 1870 of 2975 tracked files materialized,
zero materialized data files. Independently parsed all ordered reported
Node/Python identities from both ordinary jobs: 573 each, exactly equal
to benchmark report, no missing occurrence. Ordinary job log spans
24.368s PR and 19.619s main (excludes initial queue).
Reported test identities/outcomes are not unseen subtest/individual
assertion evidence or proof for future dependencies. Full ordinary fallback
route remains explicit reviewed literal change, locally verified; full
benchmark route hosted verified, ordinary full configuration not separately
run on GitHub.

## Retire automatic experiment (candidate)

Only the narrow pull_request trigger of the temporary benchmark is
removed, leaving workflow_dispatch and all four workers, compare,
permissions, timeout, report artifacts, fail-closed checks unchanged.
Ordinary UI and Snapshot workflows, scripts, tests and original data
unchanged. Parsed old/new YAML confirms exact semantic equality except
removed PR trigger; 12/12 existing local regressions PASS on exact
main source blobs. Keep manual experiment available, including reviewed
workflow SHA binding. Existing branch rules unchanged; active main
ruleset contains deletion, non-fast-forward and pull request rules,
branch summary classic protection disabled and no required status
contexts. Detailed classic protection endpoint denied (403); no rule
changes. Await review and verify PR and main ordinary checks after merge,
and ensure temporary benchmark is not triggered automatically.

Next candidate per inventory: Private property synthetic transport.
[Recent successful sample](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618970169/job/156192032867):
job log span 29.446s, checkout start to setup-python 27.303s, two
original unittest commands 18 + 35 reported tests (0.011s + 0.255s).
Current workflow uses full checkout and Python 3.12; direct tests and
initial transitive imports reviewed (synthetic transport, versioned
index, reference catalog, offline API/search, municipal/national
publication and inventory envelope). This is an initial sample, not
complete dependency closure. Review full transitive test/fixture
dependencies and compare exact full/sparse workflows on identical
revision before any permanent optimization. Preserve both commands and
all current triggers and security/failure semantics.
