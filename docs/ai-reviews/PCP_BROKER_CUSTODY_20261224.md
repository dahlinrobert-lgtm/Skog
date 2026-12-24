# PM-036-PCP-BROKER-CUSTODY-001 — disposable offline journal rehearsal

Date: 2026-12-24. Owner requested continuation after #2196.
Base: c1a989896c737881715ec57f472520e9044ce1ad (#2196 merged).
Snapshot and customer UI CI for that merge were successful. #2195 remains
advisory text-match evidence only; PCP and production authority remain HOLD.

## Scope and evidence contract

- Reuse the unchanged #2196 broker and its exact #2192/#2194 source/view
  checks, owner consent, actor slots, TTL, revocation and receipt reviewer.
- One exclusively created SQLite database in a caller-owned disposable
  directory. No real receipts: a closed corpus of five known synthetic
  byte strings (matching metadata, unknown, mismatched challenge, malformed,
  and a matching byte variant). Exact receipt bytes are retained only for
  these fixtures, as hex in canonical records. No model or provider call.
- Journal genesis binds broker genesis and corpus digests; each bounded
  record binds its predecessor, exact command, deterministic result and
  stop state. At most 16 audit records, 4096 bytes each. A repeated or
  conflicting admitted command is an audit event, not an additional broker
  receipt; malformed/out-of-corpus commands, stale pins and invalid clocks
  fail without an append. Audit clock is supplied synthetic time.
- Open/replay needs externally retained exact count and SHA-256. Full
  bounded replay checks rows, schema, canonical bytes, semantics and pin.
  No trust-on-first-use, no selecting the latest database state as a pin,
  no overwrite, silent recovery, migration or automatic retry.
- Pure read and preview open read-only transactions; append recomputes
  candidate under BEGIN IMMEDIATE and permits only one exact CAS commit.
  Caller may retain the preview candidate separately before writing.
  An injected exception after INSERT but before commit rolls back;
  after commit with acknowledgement discarded, old pin cannot reopen.
  Reopen only under the previously retained exact candidate, not an
  inferred or database-derived replacement. Both matching receipt records
  and owner-bound revocation/terminal stop survive new fixture instances.
- All result status/authority flags stay HOLD/false. Synthetic owner and
  actor contexts are not authentication. Owner stop binds exact genesis,
  disables further reads/appends, and has no reset within this fixture.

## Verification and limits

Python 3.12.16: 148 existing + 21 new = 169/169 offline tests successful.
21/21 existing local code/test/preflight/source/view blobs matched exact
main before changes. Tests cover exclusive initialization, missing file,
pure read/preview, exact bytes and restart, replay/conflict, UNKNOWN/REJECT,
actor denial, revocation, terminal stop and incorrect stop context,
rollback clock/pin, candidate mismatch, arbitrary receipt refusal,
configuration mismatch, truncation/gap/altered result/noncanonical rows/
schema change, injected precommit exception, discarded postcommit
acknowledgement, concurrent CAS and finite audit budget.

This is NOT authenticated durable custody. The pin is separately retained
in test variables, not a signed or independently administered durable
witness; SQLite and pin storage are not one atomic commit. The tests
reopen connections and instantiate a fresh broker; they do not prove
power-loss, process-crash, adversarial SQLite-file, filesystem/OS or
multi-host recovery. The file and its directory are trusted disposable
test material. A replay verifies deterministic consistency with a retained
pin, not model identity, real provenance, actual independent model reads
or execution. No new dependencies, production DB, actual PCP install,
provider credentials, network, real messages, customer data, workflows,
permissions, source status, or backlog changes. Do not use this fixture as
an operational service or store actual replies in it.

Next: evaluate a separately retained synthetic witness/intent protocol
and recovery under process termination in a disposable local environment,
with explicit HOLD on ambiguous acknowledgement or divergent evidence.
Before any actual separate actor or provider integration, require explicit
owner approval of identity, storage, privacy, least privilege, budget,
revocation and audit boundaries. No new live call or deployment approved.

Publication preflight: exact current base, 23 observed open PRs with direct
state/head/file inventory and empty next page; nine older overlaps only
in AI_HANDOVER.md, no recent observed overlap or unavailable known files.
REVIEW (exit 2), no HOLD; unique append to fresh main, prior sections
byte-preserved, no automatic merge. This is an observation, not a lock or
proof of absence of concurrent PRs. Recheck before and after publication.
