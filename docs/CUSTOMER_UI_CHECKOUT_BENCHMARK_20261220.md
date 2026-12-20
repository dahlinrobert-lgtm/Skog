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
