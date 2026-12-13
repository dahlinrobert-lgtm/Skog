# Prospective harvest CRS live-evidence gate — design only

Status: PROPOSED, NOT APPROVED. Scope: Skogsstyrelsen planned harvest ArcGIS layer, not a national recrawl. No workflow, credentials, network calls or storage changes are made by this document.

## Why this gate is needed

Archived national baseline `data/national/snapshots/20261128T124344Z.json.gz` has 133,468 stored GeoJSON-shaped features but does not embed an independently authenticated CRS declaration. The offline checks and synthetic response/geometry tests (PRs #1385–#1395; see `docs/NATIONAL_HARVEST_BASELINE_20261128_PROVENANCE.md`) cannot retroactively attest the CRS or source of the historical snapshot.

## Preconditions: separate owner approval required

1. Confirm technical availability and any source usage limits with current source-owner guidance. Do not treat technical reachability as a commercial right or permission to expose data to customers.
2. Select a *known, stable, small* set of positive integer OBJECTIDs from a read-only approved existing inventory (avoid rediscovery through full national ID enumeration). Require immutable selection manifest with exact ID list digest, source endpoint/layer, selection origin and observation timestamp. No invented IDs.
3. Independently review and approve the exact request budget, destination, retention, privacy, and egress identity **before** sending any request. Default budget 0. Proposed upper limit after separate approval: 2 bounded requests for the exact same OBJECTID set (one ArcGIS JSON and one GeoJSON), no automatic retries, pagination, fallback, parallelism or expanding object-ID discovery. Keep a fixed `outSR=4326` and explicit response `f`; record the full actual query request for attestation.
4. Approval must name an operator and approve how evidence is held. Synthetic request/response digests do not by themselves establish source authenticity. No raw payloads in workflow logs, public Actions artifacts, pull requests, or customer data. A separately approved private short-retention evidence storage path, or in-memory checks with restricted aggregate-only output, is required.
5. The connection path must log bounded request timing, target endpoint, response HTTP status and content type; where possible retain authenticated TLS provenance from the actual client execution and the cryptographic hashes of original response bytes. No secrets/tokens in evidence output.

## Verification, failure classes, and acceptance gates

- Validate same exact ID set/record count; any missing/duplicate/unexpected ID, error field, truncation, HTTP failure, empty positive-control response, format change or timeout is **inconclusive**. It must not be interpreted as no features and must not remove last known-good state or create historical alarms.
- Check **actual** ArcGIS JSON top-level `spatialReference` (`wkid/latestWkid`) rather than inferring it from requested `outSR`. GeoJSON follows a separate response-contract interpretation; record observed format and endpoint/service metadata without claiming GeoJSON contains an explicit CRS declaration.
- Apply independent bounded geometry validation and paired coordinate-equivalence checks. A pair may differ numerically because of the provider's export format/precision, which must be investigated, never silently normalized with a tolerance. Cases outside the current single-exterior/holes-only shape support are classified unsupported/inconclusive, not absent.
- Record request hashes, response hashes, timestamps and explicit fail reasons in a small versioned manifest. The existing `bind_paired_observation` checks caller-controlled metadata; genuine provenance requires trustworthy execution evidence and independently checked source context. Where response timestamps are not server-signed, describe them as client observation times.
- A successful tiny prospective pair demonstrates only that selected objects in that **new** observation can be checked; it does not prove that every item in the 2026-11-28 historical baseline has a known CRS, or justify approval to serve the Azure national archive.
- After an accepted bounded pilot, separately review immutable evidence retention, repeatability, geometry quality, metric CRS transformations, complete national inventory, snapshot promotion, source rights and customer-display policy before considering any production approval.

## Next concrete step

Create a **non-networking, fail-closed synthetic request-budget and approval-gate test** before implementation of a real probe. Keep the approved request budget at **zero** until the project owner expressly approves the exact live scope and private evidence handling. Do not wire this design into the national monitor or Azure service path. No automatic baseline updates, deletes, or historical notifications.

## Offline policy simulation checkpoint

PR #1396 merged at `a7d0b134076beda7007729ffee2709c4820b9a2e`. Next staged fixture uses only example.invalid, at most five synthetic IDs, two ordered simulated attempts, no retries and stop on failure. All outcomes retain live budget zero and live_authorized=false. This is not an authenticated approval consumer, durable replay protection or a real transport gate. Six test methods staged; CI pending. No source requests or storage changes. Next verify manual main workflow `harvest-crs-offline-budget.yml`, then review authenticated owner approval and durable attempt accounting separately. Shared handover coordination remains pending.

## Verified offline request budget synthetic #2 (2026-12-13)

PR #1397 merged to main at `404bc963c1fff23d2714b6e0578bb02b2abaf571`. [Harvest CRS offline budget synthetic #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49139272460) was successful (`workflow_dispatch` from exact main commit, attempt 1); GitHub job 151160161089 explicitly ran six tests, all passed. No artifacts were created. This proves only that the purely local simulated request scope rejects mismatches/retries and retains `live_budget=0`, `live_authorized=false`. It does not authorize requests or track attempts across process lifetimes.

Next separately stage a **synthetic-only, in-memory decision and replay-state study**, immutable exact request digest, deny/approve fixture, one consumable synthetic decision ID, ordered consume/stop events, rejection of duplicate/reordered/conflicting events. The fixture is **not a real owner approval, identity check, signature, durable replay ledger, or transport authorization**. All results retain live budget zero. CI and main manual run must be verified before progressing to a separate durable/authenticated architecture review; keep the two-request live proposal unapproved.

## Verified offline decision replay synthetic #2 (2026-12-13)

PR #1398 merged at `c620365a6fea47041af3d5f4e324466b9123daaa`. [Harvest CRS offline decision ledger synthetic #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49139805995) was a successful workflow_dispatch on exact main merge commit, attempt 1; job 151161853876 passed seven offline tests and emitted no artifact. The in-memory fixture rejects denial consumption, changed request hashes, malformed/duplicate/reordered consume/stop events and nonsynthetic decision/event fields. No authentic owner identity, signature, independent timestamp, cross-run replay state, real call budget, or source attestation was proven.

Next isolated fixture: **local SQLite transaction-bound synthetic replay**. Test unique decision IDs and conditional state transition across close/reopen, deny cannot consume, mismatch and replay fail, and rollback on invalid events. This is a local file fixture, not a shared durable protected service: database rollback/copy/restore, cross-host conflict, trusted clock, owner identity, approval revocation, tamper evidence and production deployment remain unverified. Keep `live_budget=0`, `live_authorized=false`, no real endpoint or Azure write. This offline stage neither approves nor initiates the proposed live pilot.

## Verified local SQLite synthetic replay #2 (2026-12-13)

PR #1399 merged at `d536d35f022f6a0321b5f6931122caa5575883d4`. [Harvest CRS SQLite replay fixture synthetic #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49140205678) was successful (`workflow_dispatch` at exact main merge commit, attempt 1); GitHub job 151163123062 passed eight tests, and produced no workflow artifact. The tests show local unique decision IDs, deny/duplicate/replay/mismatched-request rejection, rollback of failed SQL transition and state persistence across close/reopen. This DOES NOT confer authenticated owner approval, rollback-resistant storage, cross-host consensus, production security or live permissions.

Next stage independent offline **adversarial SQLite rollback and multi-connection observation**. A local file may be restored or manually rewritten; comparing it to a caller-supplied prior state is not trusted tamper evidence. A sequential second-connection replay rejection is not a proof of genuine concurrent process safety. Any future production approval requires external authenticated monotonic state, operator identity, independent decision signature, atomic claim before transport, bounded retries, durable attempt accounting and an explicit rights/retention review. Preserve `live_budget=0`, `live_authorized=false`; do not connect to source or Azure. Shared handover coordination remains pending.

## Verified SQLite rollback and sequential replay observation #2 (2026-12-13)

PR #1400 merged at `b41339f54ecfb1e19309c761e67d19398238e564`. [Harvest CRS SQLite rollback study synthetic #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49140661028) completed successfully as `workflow_dispatch` from exact main merge commit, attempt 1. GitHub job 151164587815 passed six tests (untrusted prior-state witness, invalid witness rejection, sequential second-connection consumption rejection, reverted SQLite state classification, stopped-to-consumed regression, and unchanged-state observation). No artifacts were produced.

This **does not** prove rollback prevention or owner authentication. The local database can be restored or manually rewritten; prior state supplied by the caller is untrusted. Two sequential connections are not a concurrent multi-host proof. No source requests, Azure writes or production authorizations occurred.

Next action: review `docs/HARVEST_CRS_OWNER_AUTHORITY_ARCHITECTURE.md` and coordinate an evidence-based read-only assessment against the already existing `skog-infrastructure-control` owner-approval security workstream before extending any production mechanism. The separate live pilot remains unapproved; `live_budget=0` and `live_authorized=false`. Shared AI handover update remains a coordinated cross-workstream task.
