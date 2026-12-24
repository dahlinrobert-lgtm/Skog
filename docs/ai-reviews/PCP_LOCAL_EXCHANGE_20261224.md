# PM-036-PCP-LOCAL-EXCHANGE-001 — bounded two-client local IPC pilot

Date: 2026-12-24. Owner continued after #2198 merged at
`c8850308dcf11a8265003cd4664ccf1a5f502201`. Snapshot/customer UI CI
successful on PR and main; Pages main also successful. Main source status,
data overview, handover, project rules and PR/AI-inbox checked.
No incoming disposition changed.

## Architecture fit

Existing [GitHub advisory inbox](README.md) and
[owner-mediated handoff](../PROJECT_MANAGER_AI_CONTINUITY.md) remain the
only established actual cross-provider advisory path; earlier two manual
text receipts were owner-forwarded and do not authenticate model identity.
The existing #2196 broker, #2197 local journal and #2198 witness/intent
are reused unchanged. The new module only composes them with a finite local
transport seam; no new service, operational registry, authoritative
project state, GitHub client or provider adapter. Readiness/activation and
inventory-history remain separate. PCP production HOLD remains.

## Scope and actual local exchange

Trusted fresh disposable POSIX directory. Parent represents broker
supervisor, not a model: exclusively initializes prior SQLite journal with
two exact synthetic grants, contexts and consent. Two sequential fixed
spawned child processes represent the synthetic main/reserve actor slots.
They are **not ChatGPT or Mistral**, and do not directly address each other;
the parent mediates both exchanges.

1. Parent performs pure existing broker read with current retained head,
   exact actor/slot/time/operation. It sends one bounded canonical read
   offer over one anonymous unidirectional pipe. Offer binds fixed
   pilot/run/request IDs, prior journal head, actor and exact pinned view
   digest/text. Child checks exact same scope and extracts only four
   metadata fields from delivered pinned text. Matching six-field UTKAST
   receipt is derived from received text, not model reasoning.
2. Child returns a separate bounded canonical explicit receipt on another
   anonymous unidirectional pipe. Envelope binds exact SHA-256 of offer,
   run and slot; exact canonical bytes and existing closed synthetic
   receipt corpus checked. No arbitrary body or untrusted pickle on the
   pipe protocol (Python spawn bootstrap is trusted local).
3. Parent requires normal child exit and EOF after exactly one valid
   response, then constructs one separate existing Submit, stages/consumes
   an exact witness intent using #2198, commits existing #2197 CAS,
   explicitly retains and verifies observation. Only then can next slot
   begin. Two valid matches give two distinct journal receipts, not an
   execution decision. UNKNOWN/REJECT are audited then halt; malformed,
   oversize, extra, wrong-binding, missing or out-of-corpus envelopes
   create no receipt attempt. Ambiguous failed observation halts without
   inferring head, retrying or launching the next slot.
4. Injected synthetic owner stop at slot boundary is committed as existing
   Stop through witness; no further child launch. Does not implement
   live remote revocation or asynchronous kill switch.

Maximum two child launches, one offer and one accepted reply per child,
2048 bytes per canonical frame, 3-second per-child monotonic window and
8-second total target; separate bounded 2-second cleanup wait. No other
worker target, arbitrary source, actual provider request, external dispatch
or retry. Join-before-read with small fixed frames and closed send ends
prevents partial-frame wait after observed child exit; assumes ordinary
POSIX pipe buffers and responsive OS. This is not a hard end-to-end
deadline on process start/send/SQLite/fsync/OS, wire-rate limit, general
IPC security boundary or general process containment. Child scenarios are
closed synthetic test controls. Last confirmed head in a failure report is
historical and may be stale, not current authoritative state. All result
authority flags remain false/HOLD.

## Verification

25/25 existing local code/test/preflight/source/view blobs matched exact
main. Isolated Linux Python 3.12.16: 184 prior + 17 new = 201/201 tests
passed (10.101s on final run); compile PASS. One initial test setup error
(missing disposable broker directory) corrected and full suite rerun.
Successful two distinct spawned clients, exact offer-bound receipts and
persisted witness records; stop before/between/after slots; audit unknown,
reject and malformed receipt; refuse wrong slot/offer, oversize, extra
frame, malformed envelope, unlisted receipt; normal missing reply and
abnormal exit, actual stalled-child kill and observed no new active
children in these tests; preserve first receipt on second failure;
invalid source/scope, duplicate/alternate canonical encoding, exact view
metadata and expired deadline before start. Injected postcommit
observation failure preserves attempted journal candidate, leaves prior
last confirmed head and refuses next launch. No actual model call.

Remaining limits: trusted local fixture worker and supervisor context,
no independent actor authentication, protected witness/storage, external
provider identity, actual usage costs or general network isolation,
Windows/production recovery. Positions and digest echoes are not proof
of independent model reads. No new dependencies, workflows, secrets,
credentials, live PCP, source data, customer, permission or backlog change.

## Next decision — use what is practical now

The owner-mediated GitHub handoff is already usable for low-risk review
drafts through the existing isolated intake, with explicit work ID,
pinned public scope and human approval. Keep it as the actual route while
the exchange remains synthetic. Next compare the actual two user clients'
ability to return a separately bounded receipt using that already
approved interface, without assuming raw-byte/API/POST capability.
Prepare a concrete owner decision for a minimal actual provider pilot only
if automatic transport is justified: actor identity, exact tool/API,
allowed data, least privilege and protected witness, one-shot call count,
hard cost ceiling, timeout/revocation and explicit owner disposition.
Do not start a paid or real live call, grant scope, deploy, schedule or
adopt PCP without separate explicit approval. Avoid creating another
operational registry.

Publication preflight: exact current base and complete observed paginated
list of 23 other open PRs with direct state/head/file inventories. Nine
older overlaps only AI_HANDOVER.md, no recent observed overlap or
unavailable known files. REVIEW exit 2, no HOLD; unique append to fresh
main, prior content preserved; no automatic merge. Recheck before/after
publication. Not an atomic lock.
