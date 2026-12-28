# GD9.6e5 — isolated Azure conditional-write proof nomination and owner gate

2026-12-28. Work ID INFRA-ONEDRIVE-ACCESS-001. **HOLD — plan only, no execution authority.**

## Merged evidence and baseline

Skog #2565 verified merged at `4c9099948f1f4ff3195526a0daa4bed65673f78b`; refreshed main `d71aff0075b92ef6c88ba750320e3c03e440a155` including the later diary D2.2e.1/G0 handover is retained. PM [#170](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/170) verified merged at `4b326b1d5660e83d46fcb17679c87b52123eab33`. All three changed Git blobs matched its reviewed head `b3fcba2d4d9d4e983d9b35687ce7d759f791179c`. [GD9.6e4 report](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/blob/4b326b1d5660e83d46fcb17679c87b52123eab33/docs/GD9_6E4_STORAGE_CONDITIONAL_WRITE_PREREQUISITES_20261228.md) records 67/67 targeted local tests (8 new +59 previous), no-env 61 PASS/6 skips, compileall PASS; previous review observed hosted [Project manager tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/52314678574) and [Synthetic append-only tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/52314678611) success. Hosted per-method execution not established; no new local suite run for this documentation change. SQLite disposable two-connection CAS is not Azure CAS, actual competing provider writers or an authenticated production receipt. Current publisher's serialized workflow is not an atomic ETag update.

## Documentary nomination (no provider requests)

Existing Skog [storage inventory](STORAGE_INVENTORY.md), [handover](AI_HANDOVER.md) and PM #170 were reviewed. Candidate assessment is limited to documentary evidence, not an exhaustive account census or a current assessment of actual grants.

| Documented option | Decision |
|---|---|
| Existing PM publisher and production storage | Excluded: do not target the existing project-manager container or latest.json; no production identity reuse. |
| AZ-04 viltdata container | Excluded: different purpose; documented shared account-scoped contributor grant, not least-privilege proof for this pilot. |
| National harvest archive / prior synthetic WORM rehearsal | Excluded: separate archive custody/policy and overwrite-denial objective, not permission to modify a mutable test pointer. |
| Lantmäteriet property/other source archives | Excluded: other custody, grants, rights and product boundaries. |
| PM-033 smoke candidate #944 | Only a code/runbook precedent. Requires a pre-existing approved dedicated test container; documentation found here does not establish a current appropriate writable target or identity. |
| Owner-nominated existing isolated nonproduction mutable test container | Only acceptable candidate class; actual scope, current grants, isolation, retention, cost and endpoint NOT established. No automatic discovery or creation. |

No migration or repurposing of OneDrive, Google Drive, private PC, production or source archives. No new paid resource. If no suitable existing isolated resource is available, defer this proof; any provisioning or other infrastructure decision is separate.

## Owner gates in order

1. Complete [existing offline visual acceptance](SKOGSSIKT_GD9_6E_MERGED_ACTIVATION_REVIEW_20261227.md) in a permitted browser (synthetic mock, no login). No workplace policy bypass. This has not been reported PASS.
2. Owner may nominate the isolated candidate using only a non-sensitive yes/no and alias here. Exact account/tenant/subscription/principal/container/endpoint, role evidence, one unique object path, API and client revision, permitted run location, approval window and cost/retention evidence must be pinned in a private owner-controlled preflight, not committed publicly; never send credentials. No actual provider census implied. Require current least-privilege grant limited to this nonproduction scope (read and permitted conditional create/update), no broader effective rights or production fallback; verify mutable policy and retention suitability before dispatch. If any value is unknown, HOLD. A read-only live metadata/grant inspection, if necessary, needs its own exact authorization/budget.
3. Review exact inert runner/transport and plan before execution. Establish request/response bindings, no redirects/retries/credential fallback/discovery, streaming cap/timeout and supervisor behavior; separately account for authentication/management calls (no implicit auth or management budget in data-plane approval). If hard limits or safe isolation cannot be demonstrated, do not claim readiness; HOLD pending explicit review. Provider response timeout does not prove a remote write stopped.
4. Only then obtain separate explicit authorization for one attempt on that exact target. Neither this PR nor owner nomination is an execution grant.

## Proposed data-plane proof (not executed)

Target: one unique synthetic-only block blob in the owner-nominated isolated scope, with a preselected unique object name not used by the production publisher (never latest.json). Three exact ASCII byte fixtures with no BOM or trailing newline: `GD96E5-base-v1`, `GD96E5-A-v1`, `GD96E5-B-v1`. Freeze fixture bytes/digests, object identity, documented service API/client revision and exact expected result in the reviewed runner before approval. Azure conditional semantics are the contract previously reviewed in PM #170 (Microsoft Learn concurrency-manage and Put Blob); not evidence of this deployment.

| Step | Exact intended operation | Required result |
|---|---|---|
| 1 | PUT Block Blob, baseline, If-None-Match: * | 201, strong ETag E0; existing name or other result => stop. |
| 2 | GET exact object | 200, exact baseline bytes, same E0; bind original object and observed tag. |
| 3 | PUT A, If-Match: exact E0 | 201, strong distinct E1. |
| 4 | PUT B, If-Match: exact stale E0 | 412 with expected conditional-failure service code; no success or transport ambiguity accepted. |
| 5 | GET same exact object | 200, exact A bytes, same E1; B not accepted. |

All operations sequential: this establishes stale-ETag rejection, not actual concurrent provider writers, independent retention/restore, authenticated full publication provenance or production readiness. No sixth request planned; no list, alternate path, cleanup or extra verification request. Proposed ceiling from #170 remains max 6 (actual plan 5) data-plane requests, max 120 seconds total, 1 KiB request body each, 8 KiB summed response body. Exact runner should deny a sixth dispatch; failure bodies count against aggregate. No retries, redirects, discovery, automatic recovery, cleanup/delete, resource or policy/role changes; no new paid resource (normal operation/storage costs can still occur and require acceptance). Object and retained versions may remain; explicitly approve retention before run. A mismatch, 403/404/409/429/5xx, unexpected 412, transport interruption, timeout, malformed/missing ETag or over-limit result stops immediately, reports HOLD/unknown outcome, retains evidence; no follow-up reads after failure without separate authorization. No unconditional fallback. Sanitized outcome may record counts, elapsed time, fixture hashes and status classes without token, actual scope/path, raw provider errors or sensitive identifiers. Do not equate server acknowledgement with durable independent custody.

## Remaining development order

- GD9.6e4 merged offline. GD9.6e5 nomination plan only; visual acceptance first, exact owner scope and implementation review pending. If no candidate, stay HOLD and continue offline UI/collector provenance work.
- Review collector mode, source-commit/projection/registry provenance, complete prior target custody, bounded immutable artifact publication and a production publisher candidate using actual conditional writes. A successful synthetic proof would qualify only its exact deployment/identity/conditions. Forward-only recovery and no unconditional fallback.
- GD9.6f production integration and publication separate approval; GD9.7 actual transport/recovery and 032 Boden (0/20) HOLD. No migration. No source status/data overview change: no source or architecture change occurred.
