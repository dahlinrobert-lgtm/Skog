# Harvest CRS authority and durable approval architecture review

Status: REVIEW DESIGN ONLY — NOT IMPLEMENTED, NOT APPROVED. The project owner remains the sole person authorized to approve eventual live source requests. No network, Azure deployment, or source-monitor modification follows from this design.

## Verified baseline and boundary

- PR #1400 merged into main at `b41339f54ecfb1e19309c761e67d19398238e564`. [SQLite rollback study #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49140661028) passed six offline tests on exact merge commit, attempt 1 (job 151164587815), with no artifacts.
- Local SQLite survives normal process restart but cannot independently attest owner identity or resist a restored earlier database snapshot. Caller-provided "prior state" is mutable and untrusted. Sequential dual-connection tests do not establish true concurrent, cross-host behavior.
- Prior provenance/geometry/budget/decision tests are synthetic and **do not** prove source-origin authenticity, historical CRS, legal rights to customer display, or that a national inventory is complete.
- The authoritative production approval model must be evaluated against the established separate `skog-infrastructure-control` security workstream. No decision to reuse or change that architecture is made in this document; assess its F-03 owner authentication and F-04/F-06 durable authority gates in its own current main documentation first.

## Required trust boundaries before designing a real consumer

1. **Independent owner identity:** A cryptographically verified identity assertion tied to the sole owner and exact proposed operation; approval cannot be created by caller-supplied JSON fields, GitHub workflow input alone, or a request digest without authentication.
2. **Exact request binding:** Immutable request ID/digest, approved endpoint and layer, exact OBJECTID set, two allowed formats, EPSG:4326, max two bounded attempts, operator, destination, evidence-retention and rights policy. Any change requires a *new* decision. Denial always blocks.
3. **Atomic durable claim:** An independent store with a monotonic state transition from authorized to consumed *before* any transport, reject duplicates across concurrent workers/hosts, survive crash and restore, and support revocation/expiry. A local file or object copy is insufficient proof; document the consistency and disaster-recovery behavior of the chosen service.
4. **No bypass on crashes:** A failed or uncertain HTTP attempt consumes its budget. Never automatically retry, switch format or host, or count errors as empty source results. All partial runs remain inconclusive and must not affect published snapshots or history.
5. **Separation of roles:** GitHub CI may construct deterministic manifests and run offline tests, but cannot independently create owner authority and execute unreviewed live requests. Verify issuance, storage and enforcement as separate independently testable boundaries.
6. **Evidence privacy and provenance:** Capture timestamp, actual transport target/status/content type, exact response-byte digests, source/layer metadata and observed CRS, while excluding secrets, owner credentials, raw geodata and OBJECTIDs from public CI logs/artifacts. Private retention, deletion policy and legal rights require separate owner approval.
7. **Production gate remains closed:** `live_budget=0`, `live_authorized=false`, `source_attested=false`, `historical_crs_verified=false`, `serving_approved=false` until externally verified and explicitly approved. No first-baseline historical alerts and no removal on incomplete runs.

## Mandatory independent checks and next concrete action

Before implementing any live consumer, read latest main from **both** `dahlinrobert-lgtm/Skog` and `dahlinrobert-lgtm/skog-infrastructure-control` to identify the current owner assertion schema, failure-injection results, durable authority design, environments, available plan-level reviewer protections and attack surface. Produce a read-only cross-repository assessment with exact evidence links and unresolved gates (particularly replay across rollback, approval issuance and atomic claim). Do not assume the security workstream's F-03 synthetic tests authorize a separate Skog endpoint. Obtain a fresh explicit owner approval for actual pilot scope and evidence handling before network or storage actions.

Any subsequent implementation should first use a completely isolated no-cloud, fail-closed synthetic consumer and negative tests of forged/expired/changed/replayed assertions. No production transport is to be wired until that gate is independently accepted.
