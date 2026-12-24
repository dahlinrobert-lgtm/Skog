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
