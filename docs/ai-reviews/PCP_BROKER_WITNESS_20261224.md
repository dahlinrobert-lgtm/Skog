# PM-036-PCP-BROKER-WITNESS-001 — separate one-shot intent and process interruption

Date: 2026-12-24. Owner continued after #2197 merged at
`766f1c64a2392f3b7c7cebe9a94a7cd765451e5c`. Both PR CI checks and main
Snapshot/customer UI CI completed successfully; main Pages also succeeded.

## Architecture fit and scope

Reuses the unchanged #2197 broker custody, #2196 broker and pinned synthetic
source/view/receipt corpus; no changes to their logic. Existing
`project_manager_ai_readiness_custody.py`,
`project_manager_ai_anchor_custody.py` and
`project_manager_ai_witness_authority.py` implement separate readiness
activation/intent/anchor concepts, not broker receipt journal heads. The
new narrow one-shot fixture adopts their independently retained exact
prior/candidate and staged/acknowledged separation without importing or
repurposing their readiness/activation state or authority. Existing
`project_manager_history.py` and Git archive design remain inventory-history
only. No new operational register or second authoritative project state.

Two trusted disposable POSIX directories: one existing broker SQLite file,
one separate witness directory. The caller retains a typed exact intent
(experiment ID, broker genesis, prior and candidate count/digest, command
digest) independently of both directories. A pure plan computes candidate
using existing preview; retain checks exact candidate and exclusively
creates a canonical bounded intent file. All three marker types are bounded
to 4096 bytes; write flush/file fsync and POSIX directory fsync, no overwrite,
migration, repair or retry. Distinct directory does NOT mean distinct admin,
disk or trust domain. Windows is explicitly unsupported by this rehearsal.

The exact command and intent are rechecked before consuming a separate
create-only attempt marker; only then call the existing transactional broker
CAS. A failed/interrupted append leaves the attempt marker intact and no
new attempt is allowed through this wrapper. The underlying broker fixture
remains callable by tests; this is not an enforced OS/authorization boundary.
The caller must ensure worker quiescence. Read-only reconciliation checks
only the two already retained exact pins, not the latest database state:

| Observation | Meaning | Disposition |
|---|---|---|
| candidate_visible | Exact candidate journal replays | HOLD, may explicitly retain observation |
| prior_visible_unresolved | Exact prior journal replays | HOLD, no inference that a previous commit never happened |
| divergent_or_unavailable | Neither pin (or both) observed | HOLD, no retained resolution or new attempt |

Missing, partial, substituted or mismatching intent/attempt markers fail
closed. Explicit observation retention is create-only and binds exact
intent/attempt and result; verification needs the independently retained
expected observation and rechecks the broker. Not an authenticated ack,
automatic finalize or retry. Separate read transactions are not one atomic
view; no conclusion about concurrent callers. Whole-directory rollback,
deletion of attempt marker, hostile filesystem, or rollback of the
independently retained expectations cannot be defended against here.
No actual identity, model-byte/provenance, execution or mutation authority.

## Actual local process termination evidence

23/23 existing local code/test/preflight/source/view blobs matched exact
main. Isolated Linux Python 3.12.16: 169 earlier + 15 new = 184/184 passed.
Compile PASS. The three new process tests spawn a fixed child using only the
synthetic receipt corpus. Parent receives exact checkpoint from a pipe,
observes child alive and attempt marker present, sends process.kill() and
joins, observes nonzero exit, then reopens independent fixture instances.
A bounded 5-second checkpoint/cleanup wait and child 10-second fallback
failure prevent normal fallback execution. No arbitrary child target,
provider, endpoint, credentials or runtime dispatch.

| Local process killed at | Observed journal after exit |
|---|---|
| attempt marker consumed, before SQL INSERT | prior visible, unresolved |
| real INSERT completed, before SQLite commit | prior visible, unresolved |
| real SQLite commit returned, before caller acknowledgement | exact candidate visible |

Each case retains and verifies the explicit observation and rejects
re-attempt. Other tests cover wrong experiment/command/candidate, missing/
partial/altered markers, no observed attempt, exact success and duplicate
observation, altered observation, rollback of database after observed
candidate, divergent successor, and concurrent one-shot consumption.
Actual process kill is stronger than injected Python exceptions, but is
NOT power loss, real service crash recovery, independently administered
durable witness, signed receipt, disk fsync guarantee or general process
containment. No claims of exactly-once real task execution.

No provider calls, PCP installation, network access, production storage,
real replies, API/credentials, permissions, backlog, workflow, source status
or customer changes. No actual usage/cost measurement. Retain all prior
HOLD gates. Next: use the existing GitHub advisory transport and broker
contracts to design the smallest bounded local two-process read/explicit
receipt exchange with verified run/intent scope, budget and stop; compare
with owner-mediated GitHub handoff. Do not add a competing operational
registry. Actual independent actor authentication, protected witness/storage
and provider/API scope, costs, privacy and deployment need explicit
separate owner decision before any live integration.

Publication preflight: exact current base, 23 observed other open PRs with
direct metadata and file lists and empty next page; nine older overlaps
only AI_HANDOVER.md, no recent observed overlap or unavailable known files.
REVIEW (exit 2), no HOLD; unique append on fresh main, prior content
byte-preserved, no automatic merge. Recheck before and after PR opening.
