# Sentinel V2 – owner one-shot activation candidate (2026-12-19)

**PREPARATION ONLY. No approval file, live command or supplier request authorized.** The owner previously explicitly excluded real API requests and continues preparation. This is a staged candidate and review checklist, not an instruction to run it with live confirmation.

## Verified predecessor

[#1802](https://github.com/dahlinrobert-lgtm/Skog/pull/1802) merged at f8fa4318bcd8c8ceb1ad8aeab00a0f29da4c999b. [Linux and Windows reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50410125935): job 155534152115 logs 359/359 OK; job 155534151595 Windows logs 13/13 OK. UI 50410125875 and snapshot 50410125899 green. Windows evidence is hosted synthetic process cleanup, not owner Windows/live DNS/TLS. Prior [composed rehearsal](SENTINEL_LASER_COMPOSED_OFFLINE_REHEARSAL_2026-12-19.md), [transport](SENTINEL_LASER_HTTPS_TRANSPORT_STAGE_2026-12-19.md) and [root plan](SENTINEL_LASER_TWO_ROOT_METADATA_CONTRACT_2026-12-19.md) retain authority.

## Candidate and scope

The [activation candidate](../scripts/sentinel_reference_laser_activation_candidate.py) composes the prior fixed HTTPS exchange and spawn supervisor with local process receipt correlation (fresh nonce, exact contract/index/service, fixed reason/status and authority flags). At most two attempted worker dispatches, in fixed tree-height then scan-date order, first failure stops second, no retry. The report's request_attempts_upper_bound counts dispatch attempts conservatively, not measured wire requests. A result only describes root metadata schema; does not establish historical versions, data validity, AOI, dates, eligibility, customer use, or independent reference labels (0/0).

Exact roots unchanged:
- https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json
- https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer?f=json

Direct HTTPS, platform trust, hostname/certificate checks, TLS >=1.2, 15 s worker deadline per root with separate best-effort cleanup, one GET per root at most, max 262144 declared/returned JSON body bytes; no credentials, query, AOI, redirect, retry, proxy integration, alternate host, compressed or chunked body, raster or asset. Unsupported framing fails closed. No general OS egress isolation or hard realtime guarantee; transport may buffer protocol bytes and platform trust/environment matters.

Candidate default exits 2. Live-capable code can only be reached through the reviewed CLI after explicit confirmation, owner Windows isolated Python, exact private code directory and dependency pins, matching local approval record/digest with expiry no more than 2h ahead, fixed intent ID, and create-only consumed marker before dispatch. No approval record supplied. Marker remains even upon failure or crash; no retry or deletion. Local marker is non-adversarial single-custody protection, not global immutable ledger or proof against an owner/administrator recreating files; file/ancestor checks are best effort on a trusted local machine, no claim of adversarial TOCTOU or crash-durable filesystem semantics. Local approval is a deliberate owner action and hash binding, not a cryptographically signed identity assertion. The private code could be invoked programmatically outside CLI; do not do so. No live CI trigger.

## Reviewed code pins for future owner runbook (not activation instructions)

All four source blobs were read back at exact commit `c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b`. When explicitly authorized in a future turn, stage exactly these four files in a unique private fixed-drive local directory named scripts (with parent root), without other contents, no packages. The future PowerShell runbook must independently verify SHA-256, fixed-drive ancestor chain, no reparse/offline/recall, exact isolated Python 3.12 and no employer proxy/VPN, and default inert preflight before writing any approval file. The candidate independently verifies dependency hashes and binds its own digest to the approval record.

| File under scripts/ | SHA-256 |
|---|---|
| sentinel_reference_laser_activation_candidate.py | 00c492e217089c7463c55ec1a83048b491d63a73ff74e1450706956c2204e700 |
| sentinel_reference_laser_composed.py | fd4d268e164ef7751643130a3d40707b4509adf95fe237921c9cc2106da3c390 |
| sentinel_reference_laser_https_transport.py | fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9 |
| sentinel_reference_laser_service_metadata.py | c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080 |

Future approval record is local only under LOCALAPPDATA/Skogssikt/LaserMetadataOneShot, fixed intent laser-two-root-metadata-20261219-v1, expiry UTC within 2h, exact code/dependency SHA-256 and explicit owner confirmation, no secrets. A create-only consumed marker in the same fixed custody path precedes dispatch; if a marker exists, stop. Do not copy approval or execute live command now. Future runbook must not bypass a stop or reuse a consumed intent. No root calls until separate owner authorization and merged/verified candidate. Return only sanitized result or fixed stop reason, not raw source bytes or URLs with parameters.

## Test evidence and remaining gate

[12 new tests](../tests/test_sentinel_reference_laser_activation_candidate.py) cover approval digest/schema/expiry/duplicate keys, exact code pins, create-only marker, fake spawned worker, first-stop/order/partial receipt, mutation and inert CLI. Local isolated Python 3.12.16: 69/69 laser tests passed (12 new, prior 57). Full hosted suite floor 371; Windows targeted 13 prior +12 activation tests pending. Fake worker deliberately exercises orchestration without real HTTPS; live worker has not been executed. Exact code pins verified through GitHub readback, not native owner execution.

After merge/green Linux/Windows CI: obtain separate explicit authorization for one attempt at exactly the two metadata roots, at most one GET each and stop on first failure; issue commit-pinned PowerShell owner preflight/approval/one-shot block only then. No repeated inventory, raster/tile/AOI/query, original file, hydration, Azure, native/XML, packages, publication or evaluation. Fixed 5+5, 2022–2025, 60/360 and all source-rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. No request now; historical coverage remains unverified.


**Windows CI correction for #1805:** [initial reference run 50411241163](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50411241163): Linux 371/371, Windows composed 13/13, activation 11/12; `test_code_pins_and_extra_file` stopped at `code_digest` (job 155537930871). A fresh local Git checkout with `core.autocrlf=true` reproduced CRLF byte changes for all four pinned scripts; scoped `scripts/.gitattributes` (`text eol=lf`) restored exact bytes for all four. This is checkout evidence, not direct inspection of the failed runner files. Existing byte hashes, source files, candidate commit and approval controls remain unchanged. The regression test now rejects CRLF-modified bytes and accepts restored original bytes; local activation 12/12 OK. Reference CI rerun pending; no live request or approval change.
