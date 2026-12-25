# CI-SNAPSHOT-REPRODUCIBILITY-001 — Node.js 24 offline parity (HOLD)

Approved scope: local offline comparison only; no installation, active workflow
change, new GitHub Actions run, provider request or PR publication.
Initial main e32f60ee750832676144c5ad6a200ae1789b9dc3 (#2283); refreshed
main d773f3fe97a64e59242a32a0d2830a940d65e523 (#2284).
Compare shows unrelated PM-035 docs and assets/tests only; seven existing
code/config/workflow/test blobs match both revisions. Baseline workflow Git
blob 91b7e85572fd036599acdad845add5e696461191.

Only 11 uses lines changed: 4 checkout, 4 setup-python, 2 upload-artifact,
1 download-artifact. Exact candidate tags (not a latest/security guarantee):
checkout v5.1.0 fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09;
setup-python v6.0.0 e797f83bcb11b83ae66e0230d6156d7c80228e7c;
upload-artifact v6.0.0 b7c566a772e6b6bfb58ed0dc250532a479d7789f;
download-artifact v7.0.0 37930b1c2abaa49bbe596cd826c3c89aef350131.
Exact action.yml blobs captured in manifests/. All four candidate manifests
declare node24, old executed refs node20. Checkout v5.0.0 rejected because
its manifest lacks existing allow-unsafe-pr-checkout control; v5.1.0 retains
the input with default false, release explicitly backports control. No claim
that manifests alone prove behavior or absence of vulnerability.
Setup-python candidate adds optional pip-version with no default, unused.
All common input default/required fields and output names matched. Existing
download pattern and merge-multiple default false, upload overwrite and
include-hidden-files false matched. Archive id-specific path semantics can
differ across artifact major releases; this workflow uses wildcard pattern
not artifact IDs. Actual hosted extraction/provenance remains unqualified.

Exact raw substitution plus duplicate-key-rejecting YAML comparison restored
all old action refs and demonstrated semantic equality. Triggers, read-only
permissions, credential persistence false, Python 3.12, four worker matrix,
serial fallback, final gate, artifact names/paths/retention, installation
commands and requirements file unchanged. 14 negative mutations refused.
Both route gates tested across combinations. Local synthetic ZIP projection
emulates named directories and executes existing qualification CLI; complete
four-worker synthetic cohort accepted; missing worker rejected. No action
JavaScript actually run. 10/10 new local parity tests and 23/23 existing
benchmark tests PASS, all shell blocks bash -n, compile PASS. Existing
PyYAML used locally, not added to repository CI or requirements. No complete
full suite run, no hosted runtime/performance/security or package lock claim.
Historical hosted run 51810616887 test job 160175802596 observed runner
2.338.2 and Node20-to-24 forced warning; not proof for future runner compatibility.

## Inert review publication

Owner approved the inactive review PR only. Both YAML files, public action
manifest snapshots and offline test live outside .github/workflows and
outside root tests/. Active snapshot-store-tests.yml is untouched.
No change to automatic workflow definitions, triggers, required checks
or dependencies. The explicit local test uses existing PyYAML; it is not
added to unittest discovery nor installed in CI. From repository root:

    python -m unittest discover -s .github/ci/snapshot-node24-parity -p test_snapshot_node24_parity.py -v
    python -m unittest discover -s tests -p test_ci_snapshot_benchmark.py -v

10/10 + 23/23 rerun against the exact fresh baseline in review layout.
The local test requires active baseline still equal to archived baseline;
any future activation PR must deliberately update the assertion.
Manifest snapshots are the exact public action.yml at each Git SHA listed
in manifests/*-pins.json; upstream MIT notices in licenses/ are byte-exact
at both old and candidate refs (and rejected checkout ref). Upstream
sources: https://github.com/actions/checkout, https://github.com/actions/setup-python,
https://github.com/actions/upload-artifact, https://github.com/actions/download-artifact.
No upstream JavaScript, packages, secrets, or run artifacts included.
Actual candidate action execution and hosted transfer remain unverified.
No latest-release or security clearance claim. Separate decision required
for the next synthetic hosted qualification or controlled rollout.
Actual external observation remains HOLD.

## Controlled production migration candidate after #2293

Main `4c9911f44dcbce752c2633dbba96b88a343aaf64`: #2293 verified merged, manual synthetic
qualification no longer in .github/workflows. Run 51818274592 verified
5/5 jobs, independent ZIP and original HOLD receipt readback. The four
exact candidate action pins were exercised on hosted synthetic jobs
(checkout/setup-python/upload/download), not the full production suite.
Historical review wording above is retained, not a current claim.

Proposed active workflow = exact existing candidate.yml blob
`0f19ccacf1db627df7ad634a69946dce7ab3dbe2`. Original baseline blob
`91b7e85572fd036599acdad845add5e696461191` retained. Only 11 uses
lines differ, four checkout, four setup-python, two upload, one download.
No changed route, triggers, job names, permissions, requirements, package
installation command, credential persistence, test inventory/discovery,
timing profile, gate or artifact contract. Offline parity assertion now
requires promoted candidate bytes instead of old baseline. Existing
artifacts and historical synthetic evidence remain unmodified. 30 relevant
blobs verified against main (13 workflow/code/config/evidence + 17
manifest/pin/license files). Local 10 parity +23 benchmark +11 retirement
qualification =44/44 methods PASS, py_compile and bash syntax PASS.
No full production suite executed locally; no dependencies installed.
No active GitHub workflow changed yet.

### Historical performance reference (read-only metadata)

Three recently observed successful PR runs of the old workflow, parallel
route, same baseline YAML, route file, requirements, timing profile and
benchmark source blob. Not same revisions or resolved dependency/runtime
versions; success-only sample and no controlled A/B experiment.

| Run | Run timestamp span (s) | Summed executed job seconds |
|---|---:|---:|
| 51813464100 | 194 | 555 |
| 51811845809 | 191 | 534 |
| 51810137978 | 229 | 574 |

Median 194 s and 555 job seconds; not billing, not promise of acceleration.
Track candidate PR gate, exact four-worker cohort, revision, receipt,
test inventory/denominator and package fingerprint if available, then post-
merge run on same workflow. Compare only equivalent suites/runtimes and
describe confounders. Hosted Node24 synthetic test time not comparable.
Do not rerun failed jobs automatically or weaken cohort gate.

### Publication and rollback

Separate owner approval for publication: ordinary pull_request CI will
exercise the real existing parallel suite and existing pip requirements
installation (plus other normal PR checks); successful merge triggers
normal push/main CI. No additional manual dispatch, new dependencies or
provider/private-data collection. Parallel snapshot route nominal timeout
sum 70 job-minutes (route 5, four workers 15 each, gate 5); not an overall
repository/billing limit, serial timeout unchanged. If candidate PR fails,
hold merge and inspect evidence; no fallbacks silently enabled. If after
merge a verified regression occurs, propose separate revert PR restoring
exact baseline workflow and corresponding local parity assertion; no force
reset, check relaxation or automatic replay. Further release decisions and
external metadata observation remain HOLD.


## Production migration closeout after #2296 (2026-12-25)

[PR #2296](https://github.com/dahlinrobert-lgtm/Skog/pull/2296) verified merged at `c74b47469ed972bfba1adf8e6584f16d97bf19ca`. The PR CI tested merge revision `f91fc266ccc25aaff5e7e2f108b98fcbc3af2000`; both Git commit trees equal `43d8f5967ef289713ea02553d63b00e7a9f7c9d8` with identical parents. The active workflow remains exact candidate blob `0f19ccacf1db627df7ad634a69946dce7ab3dbe2`. No additional workflow/configuration/code changes proposed.

| Ordinary run | Trigger | Route / workers / gate | Discovered | Unique IDs | Run | Fixture skips | Complete |
|---|---|---|---:|---:|---:|---:|---|
| [51829146955](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51829146955) | PR | 1 + 4 + 1 success | 5798 | 5702 | 5795 | 3 | true |
| [51829715348](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51829715348) | push | 1 + 4 + 1 success | 5798 | 5702 | 5795 | 3 | true |

Both serial jobs skipped by the selected parallel route; both customer UI runs (51829146923 and 51829715341) completed successfully. Both gate log receipts independently read; revision matches the corresponding tested tree/commit, profile SHA-256 `6abedd682fe170cc85cd95a82af68ff0e4a8d846b6034599d4a86db1325119a8`, 4 shards, serial_parity_asserted=false. Python 3.12.16 observed in both gate logs. 5/5 live-listed artifacts per run (4 worker + qualification), digest metadata present; PR qualification ID 17865961079, main ID 17866215944. Artifact ZIP contents not independently downloaded/replayed for this closeout; actual gate log results, not just artifact name inference. Counts are test occurrences, not line/branch coverage or distinct IDs. Exact per-test membership equivalence across historical revisions is not separately asserted.

### Timing comparison

Run timestamp span = updated_at minus created_at for completed run; summed job seconds = successful job completed_at minus started_at, excludes skipped serial; includes ordinary setup/transport; not billing. Read back the three prior gate logs: first two historical runs have same profile, 5798/5702/5795/3 counts, Python 3.12.16 in gate; third has 5780/5684/5777/3, so separate from like-count comparison.

| Run | Discovered / executed | Run span (s) | Executed job seconds |
|---|---:|---:|---:|
| 51813464100 old PR | 5798 / 5795 | 194 | 555 |
| 51811845809 old PR | 5798 / 5795 | 191 | 534 |
| 51810137978 old PR (different denominator) | 5780 / 5777 | 229 | 574 |
| Comparable prior median (first two) | 5798 / 5795 | 192.5 | 544.5 |
| 51829146955 Node24 PR | 5798 / 5795 | 184 | 556 |
| 51829715348 Node24 main | 5798 / 5795 | 210 | 597 |

PR span -4.4%, job seconds +2.1%; main span +9.1%, job seconds +9.6% vs comparable median. Different revisions/events, possibly different runners/queues/resolved packages; no controlled A/B or package fingerprint equality verified. Neither sustained speed gain nor persistent regression established. Keep qualified pins with unchanged gates; no cost-savings claim. Observe routine CI on future relevant PRs as normal maintenance, no special dispatch/rerun or new synthetic layers required. If a repeatable regression or failure appears, investigate and propose exact archived baseline workflow plus matching parity assertion as a separate reviewable revert, not relaxed gates. Node24 migration technically qualified; closeout pending documentation merge/owner acceptance. Broader external metadata observation remains HOLD, no new authority or scope.

Publication preflight after #2297: fresh main `f298adb56e0a4d4c679ec94be4c40e3f1dbc7e65`; compare to #2296 merge shows only PM-036 README and central handover changes; this runbook unchanged. Direct REST open list 23, complete known changed filenames, nine older handover-only overlaps REVIEW, no active observed overlap. Append-only documentation, no new tests or execution (code unchanged); no automatic merge.

Renewed publication preflight after #2298, #2299 and #2300 merged: fresh main `aa4a108ef72f0af1228c20d84198ee77fef098c2`; Node24 runbook unchanged, new handover append preserved. Direct REST open list 23, complete known changed filenames; nine older handover-only overlaps REVIEW, no active observed overlap; no HOLD. Exact prior closeout evidence retained, docs-only append, no additional tests or dispatch. Owner review/merge only.
