# Private property synthetic transport checkout benchmark (CI-PROPERTY-001)

## Baseline and scope

Owner approved continuing PR CI optimization after [#1960](https://github.com/dahlinrobert-lgtm/Skog/pull/1960), merged `eb073fec2301a5458f0cdbf16db3a05d1c534d92`.
[UI retirement PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633013023)
and [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633124622)
green; only ordinary UI runs returned for both SHAs, no automatic UI
benchmark, Snapshot not selected by existing path filters. Manual UI
benchmark remains configured. Current main three required docs reread.
No changes to branch protection, production data, authorization or rights.

Historical seven-day census: 112 workflow runs, median 45s. [Sample
successful job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618970169/job/156192032867):
job log span 29.446s, checkout start to setup-python 27.303s (92.7%);
two original Python 3.12 unittest commands reported 18 and 35 passes,
0.011s + 0.255s unittest elapsed. Tests exercise fail-closed synthetic
authorization and integration with real synthetic versioned store, including
imported VersionedIndexTests (35 occurrences, not merely 23 methods in
integration class).

## Dependency review and local verification

Recursively inspected two direct test modules, their imported test modules
and transitive source imports: synthetic transport, offline API, search
index, versioned index, reference catalog, resolve_lantmateriet_property,
inventory envelope, municipal publication and national release. Tests use
mock callbacks and temporary synthetic versioned packages; resolver has
file/archive functions but imports do not require real archives in this
suite. Reviewed file access and dynamic imports; all actual local test
dependencies reconstructed with 15 exact source/test blob SHAs (including
tests/__init__.py and shared CI helper), ordinal workflow exact Git blob
a17ad030291fb7613faa22a8fbed0e4f3f8c8bbf. The scripts directory is a
namespace package. Python 3.12.16: original methods 18 + 35 pass; all 53
ordered reported identities exactly match historical hosted job. No claim
of a complete future dependency closure from static review alone.

Conservative candidate retains every tracked file except root data/.
No production data obtained. Local disposable Git repository with
synthetic data file: two full and two non-cone sparse routes; exact 53
reported identities/outcomes in each and cross-trial comparator PASS.
Actual reversible negative control temporarily moves transport source
module, requires real original command to fail with specific
ModuleNotFoundError, then restores exact bytes. Local fixture census 20
tracked files, sparse retains 19; not full repository or measured
checkout performance. Placeholder checkout duration 1s for each local
trial; no speed claim. Four new regression tests PASS (mutation cases
count/identity/revision/runtime/control/route/hash/artifact set, failure
and success restoration, workflow drift), parsed workflow invariants
and exact command extraction PASS. Local runtime not identical to hosted
until confirmed.

## Temporary qualification workflow

Two independently scheduled full/sparse pairs at identical GITHUB_SHA,
same Python 3.12, same Ubuntu image and original commands, read-only
permissions and no dependency install. Both benchmark routes disable
persistent Git credentials (not needed by offline tests); ordinary
workflow still uses its original checkout defaults, names, timeouts,
paths, manual dispatch and commands unchanged. No HTTP transport option
added. Sparse non-cone /* and !/data/. Shared existing UI comparator
helpers validate revision, materialization, strict verbose unittest
identities/counts/OK, provenance, runtime, positive finite checkout
times, cross-trial parity. Original property YAML bound to SHA-256
c0c51b6df59842f616a5417f1d98e0f150784d4a7840d74f79c1cf8c092292fa;
exact command list plus expected 18/35 count, any drift requires review.
Four reports with exact artifact names, same mode-specific census,
ordered test identities/outcomes, negative controls; reject any missing
or unexpected cohorts. Comparison gate requires all four jobs success
before attempting download; compare only checks timing separately, no
quality override. Full/sparse measured checkout interval includes
inter-step overhead; not runner billing or guaranteed PR elapsed time.
Narrow experiment PR paths plus manual dispatch; ordinary property check
not expected on a benchmark-only PR because its existing paths are
preserved. Full reference executes both original commands. Snapshot
and ordinary UI should select new regression test and handover paths,
respectively. No automatic permanent promotion.

Next: inspect hosted four cohorts and comparator, verify all five
artifact ZIP SHA/CRC and independently reproduce summary on exact
revision; verify Snapshot and UI checks if selected. If both pair
measurements support benefit and parity, stage separate ordinary
workflow promotion with explicit full fallback and unchanged tests,
then confirm hosted PR and main/ordinary dispatch as applicable before
retiring automatic experiment. If parity or timing fails, investigate
without weakening tests. Remaining ranked candidates in PR_CI_INVENTORY.

## Hosted qualification verified – #1961

[#1961](https://github.com/dahlinrobert-lgtm/Skog/pull/1961) merged
`27834ac800d1be3f46ad943674cb704c7c94ff7c`; [benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633552077)
all four cohorts and compare success on PR merge revision
`3f18bdf5cc3fe5a6be87113969ca9bfbf2c2e2cc`.
[PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633551998)
and [PR Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633552003)
success; [post-merge UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633875766)
success; [post-merge Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633875809)
was in progress at review. All five ZIP SHA-256 matched artifact metadata,
CRC passed, original comparator exact summary replay with verified Git
blobs. Same runtime Python3.12.16, ubuntu26 image 20261214.36.1. Full
2979 tracked/materialized files, 972173669 bytes; sparse 1874 materialized,
80018863 bytes and zero of 1105 tracked data files. Both commands,
18+35 reported pass occurrences in every cohort, exact ordered identities
and outcomes, real missing-module negative controls. Reported parity
does not establish unseen subtest/individual assertion identities.

| Trial | Full checkout s | Sparse checkout s | Full job log span s | Sparse job log span s |
|---|---:|---:|---:|---:|
| 1 | 29.486850745 | 3.681947506 | 33.021 | 11.186 |
| 2 | 37.161304422 | 3.847195011 | 43.306 | 7.297 |

Mean checkout 33.324078s → 3.764571s (-88.7%); mean job log span
38.1635s → 9.2415s (-75.8%). Log span excludes initial queue; no network
transfer, billing or future PR-time guarantee. Test command totals
0.791→1.990s, 1.221→0.753s. Savings from checkout rather than test removal.
Main advanced to `0c72e1ee0d43d44438af43a8c701573be55edc78` during preparation (unrelated Sentinel
workflow/test/docs changes). Required main docs reread and candidate
source/workflow/test blobs unchanged; 15 earlier reconstructed dependency
blobs unchanged at #1961 merge.

## Permanent candidate (not yet hosted verified)

Preserve name, job ID, Ubuntu, timeout, Python3.12 setup, both original
test steps, original paths and manual dispatch. Add only exact guard
script and its regression test path dependencies. Explicit job-level
`PROPERTY_CHECKOUT_MODE: sparse`; full rollback is reviewed change of
literal to `full`, no automatic fallback or duplicate test job. Validation
rejects invalid mode, selected exact checkout with persist-credentials
false as qualified, same non-cone /* !/data/ patterns; after setup run
existing shared checkout guard against exact GITHUB_SHA and actual
tracked materialization before original commands. No HTTP option added.
No data, authorization, security tests, branch protection changes.
Original property workflow has no push trigger: after owner merge, verify
main configuration and ordinary workflow via next eligible PR or manual
dispatch (not automatic main push). Full ordinary fallback not hosted yet.

Benchmark comparator recognizes exact original, promoted sparse and
explicit full YAML digests; checks original command list and counts,
binds reports to actual digest, rejects mixed/historical reports for
current candidate. Historical original comparator replay remains exact
with new code when old YAML supplied. Six local property regressions
PASS; YAML invariants PASS. Disposable Git fixture with actual full and
sparse checkout (20 tracked, 19 sparse) executed exact production guard
and both original commands, all 53 ordered reported outcomes each equal
hosted benchmark; fixture is not actual full repository or measured
checkout performance. Existing shared guard tests previously established
unknown mode/wrong SHA/missing non-data file rejection. Next: ordinary
property PR check (triggered by modified workflow), UI/Snapshot and
four experimental cohorts + compare green. Inspect guard and test
identities; verify five original artifacts/replay and main before
retiring automatic experiment. Do not merge on a failure.

## Permanent sparse checkout verified on PR and main – #1962

[#1962](https://github.com/dahlinrobert-lgtm/Skog/pull/1962) merged
`243fe608c6db18df4bdfd359f7a8b92890b1d6b8`. [Ordinary PR transport](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634239964/job/156239767659),
[PR benchmark](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634239950),
[PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634239992)
and [PR Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634239943)
all success. Main [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634550406)
and [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634550370)
success. Four benchmark cohorts and compare success on PR merge revision
`c08cc6f118c4678813339139ee16d5651c385bf0`; all five ZIP SHA-256/CRC
verified and independent promoted comparator replay exactly equal to
hosted summary. Python 3.12.16 and Ubuntu image 20261214.36.1. Same exact
18+35 reported pass identities and real negative controls; 2982 tracked,
full 972254503 bytes, sparse 1877 files/80099697 bytes, 0/1105 root data.
Checkout pairs 27.081268785→3.678845655s and 26.576567852→3.634425761s.
Across both qualification revisions (four paired measurements, not one
same-revision four-pair trial), mean checkout 30.076498→3.710603s (-87.7%).

Ordinary PR job log span 6.963s. Owner [main dispatch #120](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634808979/job/156241526757)
success on exact merged main revision; sparse selected, full skipped,
coverage guard success: 1877/2982 files materialized, all 1105 root data
files excluded. Original two commands 18/18 and 35/35 pass, exact ordered
53 reported identities independently compared to previous hosted report.
Log span 6.170s, overall run record 20s; log span excludes queue. No
claim of invisible subtest/assertion parity, billing savings or future
latency guarantee. Ordinary full fallback locally tested; benchmark full
hosted, ordinary full configuration not separately hosted.

Retirement candidate: remove only automatic pull_request trigger from
experimental benchmark; preserve manual dispatch, exact jobs, artifacts,
negative controls and permissions. Parsed YAML equality after removing
only that trigger, six local comparator regressions PASS. Ordinary workflow
and its triggers and fallback untouched. No branch protection, production
data, rights or test code changes. After merge confirm automatic benchmark
absent from PR/main run lists, manual dispatch still configured, ordinarily
selected checks green. No need to re-run transport for docs-only changes.
