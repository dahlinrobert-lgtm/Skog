# Snapshot CI – public metadata observation (HOLD)
Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA; 2026-12-24.

Separate manually dispatched observation for 40 observed package/version/wheel identities.
Approved preparation and PR only; no dispatch authorization. Existing snapshot workflow,
stable test job, route logic and final worker gate unchanged. This workflow is NOT a
required check and must not be added as one.

## Scope and guard
Only repository owner on main, attempt 1, exact approved revision and explicit
I_APPROVE_METADATA_ONLY confirmation; pinned checkout and artifact action commits.
Job timeout 5 min including setup, outer command timeout 270s + 5s kill grace,
internal budget 240s, at most 85 HTTP requests, 100 MiB total response.
No install, wheel downloads, private data, secrets, alternate providers, redirects,
ambient proxy, production environment or automated start. Source and ledger bytes
are checked before the request. GitHub run attempt guard rejects retries of a run,
but does not prevent a new dispatch; one-shot scope is operational, not a durable lock.
Only explicit owner dispatch after separate review; no automatic retry.
If guard or timeout prevents receipt, report unknown, do not repeat.
Expected job failure exit 2 even when receipt exists; not a production gate.
Only completed HOLD JSON from a dedicated temporary directory retained 7 days.
No raw response logs. Receipt should be reviewed before any subsequent action.

## Evidence
Prior R3: 40 observed versions, published SHA256 for 39 PyPI and 1 upstream only;
actual wheel bytes, complete dependency graph and exact-version advisory review
remain unverified. Separate HTTPS Simple and exact .whl.metadata sidecar, no wheel
fetch, plus OSV querybatch (max 5 batches including first); partial/failed results
remain HOLD and first error stops. Metadata hash, identity, yanked and endpoint
checks fail closed. Strict CDN path/content type may reject otherwise valid replies;
actual hosted endpoint compatibility not tested. No package install or lock
approval. OSV matches still require independent advisory review; metadata alone
does not resolve platform, extras, markers, runtime/bootstrap/natives, or verify bytes.

Source specs:
- https://packaging.python.org/en/latest/specifications/simple-repository-api/
- https://google.github.io/osv.dev/post-v1-querybatch/

Test: python -m unittest discover -s tests -p 'test_ci_snapshot_metadata_observation.py'
Candidate tests use fixture responses; default CLI never executes. No live dispatch.
R4 early/late observation logic tested offline; R5/R6 remain gated on R3.

## 2026-12-25 — diagnostic integration (HOLD)
Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION.

Evidence: [run 51684034200](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51684034200)
failed its revision guard before observation.
[Run 51684289061](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51684289061),
attempt 1 at revision d1211d8f1bce7df83c1480a39b48ff3d5345635a, retained a partial HOLD
receipt. Reviewed locally: five requests, 68,526 response bytes, affine metadata
complete, attrs ValueError, 40 complete OSV results with no returned advisory IDs.
Original ZIP SHA256 ebd4deb030db32967a4116410551ff7ad649ba161d9218956fed0b8be9334c19.
The specific attrs failure cause is unknown. Historical OSV query hash reconstructed
against exact ledger; raw OSV response is not retained and freshness is not verified.
No wheel bytes or security qualification established.

A single package validator now emits a fixed stage (index request/decode/identity,
wheel lookup/digest/yanked, metadata descriptor/URL, sidecar request/digest/fields)
and bounded error category in the existing failure_at object. No raw exception text,
URL, or response body in diagnostics. First error still stops; historical evidence
cannot change the safety flags. Successful output remains HOLD. Core metadata
hash and field validations are shared; no acceptance relaxation, retries, or fallback.
The workflow change is solely replacement of the exact reviewed script SHA256;
ledger, owner/ref/revision/attempt/confirmation, budgets and triggers unchanged.

18/18 targeted local methods pass (13 previous + 5 diagnostic/pin tests with stage
subcases); compile PASS. Offline replay checkpoint previously passed 25/25 methods
including 39 synthetic package completions bound to the exact original retained
receipt. That rehearsal is not a live continuation implementation; no raw artifact
or fixture credential is added here. No new public metadata request, dispatch,
package installation, wheel transfer or private access.

Next: independently review the integrated diagnostics and plan a separate owner-approved
bounded completion candidate, reusing historical affine/OSV only as historical evidence,
up to 78 new metadata GETs for 39 remaining packages and within original combined
response budget. Do not execute it or treat historical zero hits as current security
clearance. Reassess OSV freshness before security acceptance.

## 2026-12-25 — integrated offline completion response rehearsal (HOLD)

Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION. #2249 merged.
Separate inert module and synthetic tests; original collector, ledger and workflow
unchanged. No real transport opener, live CLI, dispatch, wheel fetch or provider request.

The exact old ZIP and inner receipt SHA-256, bounded single member, historical
HOLD flags, first-package identity, 40-row OSV result cohort and reconstructed OSV
query digest must match before replay. The actual retained artifact remains outside
the repository; tests generate synthetic receipts and explicitly patch test pins.
The offline replay subclass inherits the merged transport response checks and
package validator but uses only an in-memory fixture opener; refuses POST, affine,
out-of-scope URLs, duplicate access and more than 78 new requests. Historical and
synthetic results are separately named. First error stops; all deny flags remain
false and status remains HOLD, including a complete replay.

Original 5 attempts and 68,526 recorded response bytes seed the budget. At most
78 new attempts (83 combined, <=85); reserve 524,289 extra bytes for potentially
uncredited fifth sidecar read (one OSV batch + two affine + two attrs requests)
and one extra byte for a new overflow sentinel. Original 100 MiB cap is shared
with this reserve. Completed response bytes are not network wire counters; the
historical elapsed time and uncredited partial read amount are unknown. Actual
wire counting, owner/ref/revision/attempt guards, bounded runtime and exact receipt
custody must be reviewed separately before any live adapter/dispatch.

Local 31/31 methods (18 existing + 13 new); compile PASS. Separately replayed
the exact original retained receipt with 39 synthetic package responses: 78
simulated GET attempts, zero real HTTP requests, 24,169 completed synthetic bytes,
92,695 combined recorded bytes, 524,290 reserved, 616,985 budget-accounted bytes.
No raw historical artifact or receipt payload added in this PR. No new OSV query;
historical zero returned IDs are not current security clearance. No lock/install
approval. Future live adapter/workflow and actual dispatch need separate review
and owner authorization.

## 2026-12-25 — stricter offline completion response boundary (HOLD)

Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION. #2251 merged.
Owner-approved inert boundary candidate PR only. Original collector, continuation
replay, tests, ledger and workflow unchanged; no live opener or dispatch.

Checks exact index/sidecar order by ledger row, GET without payload only, fixed
per-response and combined request/body limits, status/final-URL/content headers
and optional declared length. Reuses merged package validator and historical
receipt custody. Counts every delivered body byte before validation and deadline
checks. A raised or invalid read reserves the requested size; latches first
boundary refusal, stops, no retries. No overflow sentinel is read (an exactly
at-limit response may conservatively fail without room for EOF). A nonconforming
opener returning more than requested is detected and refused after return.
Fixed sanitized stage codes; no raw exception or provider text in diagnostics.

Historical counted bytes plus 524,289 reserve for potentially uncredited fifth
sidecar read. New simulated body accounting is not network wire accounting;
header, buffered and TLS bytes are not qualified. Deadline checked before and
after opening/reading/closing; late bytes still counted, but blocking I/O cannot
be interrupted by this candidate. A future adapter must separately qualify
direct TLS, no proxy/redirect before follow, cancellation/outer deadline,
owner/ref/revision/attempt and receipt custody. No runtime CLI, real opener
factory, live transport qualification, fresh OSV, install or lock approval.

48/48 targeted local methods (31 previous + 17 new), compile PASS. Exact
private historical receipt plus 39 synthetic package responses separately
replayed: 78 simulated requests, 83 combined, 24,169 delivered synthetic bytes,
616,984 budget-accounted bytes, zero real requests. All deny flags false,
HOLD preserved. Raw receipt excluded from repository. Next: separate live
opener and outer process deadline qualification candidate; actual external
observation remains independently authorized.

## 2026-12-25 — offline HTTPS contract and independent outer deadline (HOLD)

Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION. #2254 merged.
Owner-approved PR only; original collector, replay, boundary, ledger and workflow
unchanged. New unconnected HTTPS opener and fixed local POSIX subprocess fixture.
No live continuation CLI/worker, workflow or dispatch wiring.

HTTPS-only director with mandatory certificate and hostname validation, TLS >=1.2,
no proxy/auth/cookie or alternate protocol handlers. Ambient certificate override
and keylog variables refused. Exact pinned remaining ledger package scope, GET
without payload, fixed headers and timeout <=8 s. Reconstructs request from
validated intent rather than trusting mutable host/selector. Redirect responses
301/302/303/307/308 close and refuse before follow; HTTP errors close and latch
refusal. All HTTPS dispatch in tests replaced with synthetic responses; no actual
TLS handshake or provider compatibility claim. The staged opener can only make
network requests if explicitly invoked by future code, not by this PR's workflow.

Sealed synthetic subprocess fixture (success, nonzero exit, or sleep) starts a
separate POSIX session without shell, controlled environment; outer timeout
kills process group and reaps child. Actual local sleep child returned SIGKILL
(-9) at nominal 0.5 s timeout. Startup/scheduling/reap may exceed nominal
deadline; this tests synthetic process termination, not live blocked socket
cancellation, hard elapsed-time guarantee or escaping descendant cases.

61/61 targeted local methods (48 previous +13 new); compile PASS. Separately
replayed exact private historical receipt through merged package/response
boundary and mocked HTTPS dispatch: all 39 synthetic packages, 78 simulated
GETs, 83 combined attempts, 24,169 synthetic delivered body bytes, 616,984
budget-accounted bytes. Zero real metadata requests. HOLD, all deny flags false.
Raw artifact stays outside repository. No new OSV, install or lock approval.
Next: sealed integrated worker and owner/ref/revision/attempt/receipt custody
guards offline; live transport, wire accounting, independent live deadline and
actual external observation separately gated.

## 2026-12-25 — sealed synthetic worker and claimed context contract (HOLD)

Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION. #2273 merged.
Owner-approved PR only; original collector, replay, boundary, opener, ledger
and workflows unchanged. Fixed claimed synthetic context (repository, owner,
actor and triggering actor, main, event, attempt 1, exact fixture revision,
synthetic-only confirmation and historical run/revision/ZIP/receipt/ledger
bindings); mismatch/missing/extra fields denied before spawning a child.
Not authenticated GitHub event claims or real owner authorization.

Bounded parent source pins, private staging, worker self-consistency hash
(not independent self review), packet digest and child pre-import digest check.
Optional exact historical archive checked by merged loader in both parent and
child; absent archive explicitly fixture-only budget, not historical custody.
Raw prior artifact excluded from repository. Isolated Python -I -B child, no
shell, limited environment, separate POSIX session, bounded result file and
schema/packet/count/deny-flag checks. Timeout kills/reaps process group;
late/nonzero/malformed outputs not accepted. No retries. Mock HTTPS dispatch
and socket connect tripwires are not OS-level network isolation. Synthetic
process deadline is not a hard live deadline; spawn/reap and network blocking
remain unqualified. The integrated supervisor duplicates a narrow prior
fixture wait/kill sequence; consider a shared helper after review.

71/71 local methods (61 previous +10 new), compile PASS. Separately staged
the exact private historical receipt in parent and child: 39/39 synthetic
packages, 78 simulated GET attempts, 83 combined, 24,169 synthetic delivered
body bytes and 616,984 budget-accounted bytes. Zero real metadata requests.
HOLD; all deny flags false, including owner_authenticated, live_tls_verified,
wire_bytes_verified and external_observation_authorized. No live worker,
workflow activation, dispatch, fresh OSV, install or lock approval.

Next: separately approved hosted synthetic qualification with exact owner,
event and revision binding, without provider requests or raw historical
artifact transfer. Actual external observation separately gated.

## 2026-12-25 — inactive hosted synthetic qualification candidate (HOLD)

Work-ID CI-SNAPSHOT-REPRODUCIBILITY-001-METADATA-COMPLETION. #2275,
#2276 and #2277 merged. Existing collector, ledger, active observation
workflow and source fixtures unchanged. Owner approved publication only.
Candidate YAML lives under .github/ci, not .github/workflows; no trigger
or dispatch is enabled by this change.

Future candidate: manual workflow_dispatch only, exact repository, owner,
actor and triggering actor, main, attempt 1, exact approved revision and
synthetic-only confirmation. Read-only contents permission, pinned checkout
and artifact actions, exact sparse checkout and SHA-256 validation of 12
inputs before import. No dependency installation. Five-minute job limit,
150-second test process timeout plus five-second kill grace. Fixed five
existing modules (71 tests), zero skipped/failures/errors/expected failures/
unexpected successes required for synthetic success. Single sanitized
bounded HOLD receipt, seven-day retention; no raw historical archive.
Hosted checkout/artifact services would be contacted in an actual run,
not provider metadata endpoints. Attempt 1 is not durable one-shot
enforcement; a new dispatch is possible, and separately gated.

Guard checks runner claims and actual checked-out commit and fixed source
bytes. Local mocked runner claims do not establish independently
authenticated owner identity. Hosted runtime compatibility, live TLS,
wire accounting and actual network cancellation remain unqualified.
Application-level socket tripwires are not OS-level egress isolation.
No production or external observation authorization is granted.

80/80 targeted local tests (71 existing + 9 guard); fixed 71-test cohort
separately PASS under isolated Python -I -B; compile, YAML parse and bash
syntax PASS. All 12 existing code/test/ledger/workflow blobs matched
fresh main 7351f320c74f6714f521bd89325658732dac1417 after #2276.
No workflow dispatch, provider calls, install or new required checks.
Guard test asserts inert path; later activation PR must deliberately
update that assertion and requalify pins and controls.

Next: review and merge inactive candidate, then separate owner-approved
activation PR and at most one synthetic manual run; review receipt before
considering any real metadata request.

## 2026-12-25 — proposed manual synthetic activation (HOLD)

#2278 verified merged at 9e46fb50cb02ec0dccf803da1c34e62091c2396b.
16/16 local relevant input/document blobs matched main. Before activation,
an exact 12-file sparse projection of the merged candidate reproduced
70 passing tests and one error: the observation test reads the existing
manual observation workflow, which the candidate failed to check out.
No provider request was made. Add the existing workflow as the thirteenth
pinned read-only input in both the YAML and the guard, re-pin the guard,
and add a regression executing only the exact workflow-declared sparse
projection in an isolated interpreter. Its omission or tampering is now
refused before test execution. Observation workflow itself unchanged.
Move candidate YAML from .github/ci to .github/workflows only on approval;
update guard path assertion. No push, pull_request, or scheduled trigger.

81/81 local methods (71 fixed cohort + 10 guard); actual local git
non-cone sparse checkout 13/13 files, unrelated sentinel absent, exact
71/71 fixed cohort under Python -I -B with locally simulated GitHub claims
and actual local Git HEAD. HOLD_SYNTHETIC_HOSTED_PASS label refers to this
synthetic fixture only; not a hosted run or authenticated owner. No failures,
errors, skips, expected failures or unexpected successes. All denial fields
false. YAML and shell syntax and compile PASS. Original limits unchanged:
5-minute hosted job, 150-second test process timeout plus 5s kill grace.
One manual run maximum by owner mandate, not enforced across new run IDs.
Future owner approval must explicitly cover activation PR and at most
one manual synthetic run; separate actual external observation decision.
No provider calls, private data, install, dispatch, or workflow activation
has been performed while preparing this local candidate.

Publication recheck after verified #2279 merge to
532e935ee9f4adb1f0dbff5a64c89537d0997f7e: only PM-036 documentation
and central handover changed; 16/16 original relevant local blobs match.
81/81 tests rerun PASS (including exact projected 71-test cohort),
compile/YAML/bash PASS. Owner explicitly approved activation PR and at
most one separate manual synthetic run after merge and green checks.
No dispatch at publication. Fresh preflight 23 open PRs observed, nine
older handover-only overlaps reviewed; no current overlap or base drift.
Preserve existing main handover and recheck before merge. No automatic
merge or change to repository-wide Actions settings.

## 2026-12-25 — hosted synthetic qualification completed; retirement (HOLD)

Owner approved exactly one initial synthetic dispatch and separately approved
one new dispatch after the first failed. Both were attempt 1 (distinct run IDs).
No additional dispatch or re-run authorized or performed by this change.

- Run 51811474218, job 160177263234, completed failure. Owner/triggering actor
  claims matched. Confirmation correct, approved SHA
  5856f8536d2dab36c8187e9c92c780c36ce16196 differed from actual head
  ec3a04e5963cb4b522771e8723a8167b11ea6e67 after unrelated #2281 merge.
  First required revision step failed (exit 1); checkout, SHA checks, tests
  and artifact upload skipped. Zero tests executed, no receipt. Expected
  fail-closed revision gate, not evidence of synthetic test failure.
- Run 51811842999, job 160178437044, workflow 468202394, completed success
  at exact approved head ec3a04e5963cb4b522771e8723a8167b11ea6e67.
  Job start 16:06:30Z to 16:06:40Z, 10 seconds (run created 16:06:22Z,
  completed 16:06:40Z, 18 seconds including queue). All steps successful;
  all 13 SHA-256 input checks OK. Artifact 17858547143, 562 bytes,
  SHA-256 fcb349fdaa5e9ac3f3b818729b5241b1f4c54c1e4b81265ecc66be58f06bcc58:
  downloaded and independently verified exact ZIP bytes and single JSON
  member. Status HOLD_SYNTHETIC_HOSTED_PASS, exact revision/run/attempt and
  claimed context; 71 tests run, zero failures/errors/skips/expected failures/
  unexpected successes; synthetic_tests_passed true, all authority/live/
  security/custody denial flags false (including artifact_bytes_verified in
  the worker receipt; external ZIP check is separate, not a rewritten receipt).
  Raw ZIP/log not committed. GitHub context claims are not independently
  authenticated owner identity. No real provider requests in the fixed
  synthetic suite; no live-network/TLS/wire/accounting or OS-egress proof.

Hosted synthetic qualification PASS, external observation HOLD. The successful
job logged a Node.js 20 deprecation warning: pinned checkout
11d5960a326750d5838078e36cf38b85af677262 and upload-artifact
ea165f8d65b6e75b540449e92b4886f43607fa02 targeted Node 20 but GitHub forced
Node 24. Future review of action runtime, release evidence and exact pins is
separate; no blind upgrade, dependency install or lock approval here.

Owner approved retirement PR. Move the exact executed YAML out of
.github/workflows into .github/ci/snapshot-metadata-synthetic-qualification-retired.yml
as an inert historical fixture (SHA-256
c72d982f28335819a7dea9f1b4d3b17e5815c064fc44c53bcaf98d8674555754).
Byte-for-byte unchanged; historical workflow ref in guard unchanged.
Retirement test asserts active and old inert candidate paths absent plus
exact archived YAML digest, 13 source pins and sparse projection. Fixed
71-test cohort unchanged; 81/81 targeted local tests PASS including nested
exact sparse cohort 71/71; compile, archived YAML and bash syntax PASS.
No changes to original observation workflow, ledger, guard, permissions,
existing CI checks or repository-wide settings. GitHub registration state
and active file absence must be checked after merge; no claim of current
retirement before merge. No provider requests, dispatch or auto-merge.

Fresh main 50c91649f4c7e68bcf7901ae6d7da43fd850b9e3 after #2282;
16/16 original relevant local blobs match. 23 open PRs directly observed,
nine older handover-only overlap reviewed, no current observed overlap.
Two synthetic dispatches only as observed, both terminal. Next: verify
retirement after merge, then offline action-runtime/CI architecture review
and separate bounded external metadata-observation decision. Private laser,
geographic/raster and Sentinel work still separately gated.
