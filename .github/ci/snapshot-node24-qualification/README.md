# CI-SNAPSHOT-REPRODUCIBILITY-001 — isolated Node24 synthetic qualification candidate (HOLD)

#2285 verified merged at aaf06203c7a49f4e0448827067bbcfbc76b4ba82.
Seven relevant baseline/fixture/guard blobs match. Existing 10/10 offline
parity and 23/23 benchmark regression methods rerun PASS. New local 9/9
qualification tests PASS (including negative runner claims, missing,
extra, swapped, oversized and modified artifact bytes, mismatched revision/
run, source tamper, invalid index, overwrite and symlink rejection);
compile and parsed YAML/bash syntax PASS. Real local Git non-cone sparse
checkout exactly 3 inputs, unrelated sentinel absent, 4 separate local
worker invocations and gate with synthetic runner claims completed; 4 payload
SHA256 and five declared synthetic event occurrences, zero actual production
test executions. These are mock reports, not a 5-test real run or full suite
parity. Exact actual benchmark completeness gate executed against fixtures.
No GitHub dispatch, action JavaScript, dependency installation or provider
requests. The existing active CI workflow and its checks are unaffected.

Inert YAML in .github/ci, never .github/workflows until separately approved.
One future workflow_dispatch, main and exact approved revision, owner and
triggering actor claims, attempt 1 (not a durable cross-run cap), exact
synthetic confirmation. Candidate uses the exact four action SHAs reviewed
in #2285: checkout v5.1.0, setup-python v6.0.0, upload-artifact v6.0.0,
download-artifact v7.0.0. Four independent matrix worker jobs and one gate
job each timeout 5 min; total nominal job timeout cap 25 job-minutes (not a
billing cap, queue/setup/cleanup not a guaranteed wall-clock deadline).
Worker and gate Python command timeout 60s plus 5s kill grace.
Three exact source SHA-256 checks before setup-python/guard; no persisted
checkout credentials; contents read-only. Python 3.12 setup action is part
of qualification and may obtain the runtime if absent on hosted runner;
no pip/package installs, explicit future approval must cover this potential
runtime setup and GitHub's checkout/actions/artifact services. No actual
provider calls, private data, raw archives or secrets. Hosted artifact
download itself occurs before Python verifies contents.

Four tiny, deterministic, separately named snapshot-worker-0..3 artifacts
and one sanitized HOLD receipt, 7-day retention. Pattern download, exact
per-worker directory/member inventory, size cap and byte equality against
regenerated revision/run/index-bound fixture; verify with existing benchmark
qualify before receipt. A success only qualifies the synthetic path on
actual hosted execution, not full production parity, security review,
performance/cost, environment or raw ZIP digest custody. Readback and
independent artifact digest verification separate. No claim of OS egress
isolation, actual provider traffic/TLS/wire validation or independent owner
authentication. Distinct from previous metadata 71-test qualification.
Initial offline results do not authorize actual rollout.

Next separately approved publication of inert candidate, then separate
activation PR and at most one manually approved synthetic execution. Retire
after terminal run and verify exact receipt/logs; then separately decide on
limited production CI rollout. Existing external observations remain HOLD.

Publication layout: test lives under .github/ci/snapshot-node24-qualification
so the existing local PyYAML dependency is not silently required by
ordinary full unittest discovery. Explicit local command:

    python -m unittest discover -s .github/ci/snapshot-node24-qualification -p test_snapshot_node24_qualification.py -v

9/9 rerun PASS in planned layout. User approved inert publication only.
#2286 observed open and overlapping central handover; HOLD publication
until terminal and fresh main/checks. No branch or PR opened yet.

Fresh publication recheck after verified #2286 merge to
8a6e4c619f306e84e114d91b699f080d8a2bdb5d: unrelated PM-035 docs and
synthetic UI files only; 7/7 relevant existing blobs match main. 9/9
explicit qualification methods rerun PASS, compile/YAML/bash PASS.
23 open PRs directly observed, nine older handover-only overlap reviewed,
no current overlap or base drift at preflight. Existing active workflow,
benchmark, parity candidate unchanged; inactive path only. No activation,
dispatch or auto-merge authorized at this stage.

Activation candidate after #2287 (local only; approval pending):
main dfe23b90503df799b0da0a1226689c809a6b4e98 verified, seven relevant
blobs match including previous inert qualification and unchanged active
snapshot-store-tests.yml. Move qualification YAML from .github/ci into
.github/workflows, change first comment only, and update explicit offline
test path and historical YAML byte digest assertion. Qualification 10/10,
parity 10/10, benchmark 23/23, compile and YAML/bash PASS. No real hosted
run, no publication, no production action change. Separate owner approval
required before activation PR and at most one manual dispatch after merge
and fresh main review; no automatic triggers. Retire on terminal run.
