# SGU / Bergsstaten mineral rights — source feasibility MRR-001

Date: 2026-12-31. Status: DOCUMENTATION VERIFIED / MACHINE TRANSPORT HOLD. Candidate only, not an activated Skogssikt source. Owner requested investigation, not production collection. Base investigated: `0aab20b862e0726b7a3235ec71ccbff8eb065f1b`; refreshed publication base `b3ed73e41e81bf579d9cc7e611c10c745de832a6` (Samråd-only merge, no overlap).

## Official evidence

- [SGU product description](https://resource.sgu.se/dokument/produkter/mineralrattigheter-beskrivning.pdf), document v1.1 (2024-11-27), product v1.0: daily update, CC0 1.0, polygonal vector data; stored CRS EPSG:3006; historical information from the mid-1980s, digitally from 2000. This does not establish a complete historical daily archive.
- [OGC API Features landing](https://api.sgu.se/oppnadata/mineralrattigheter/ogc/features/v1), [collections](https://api.sgu.se/oppnadata/mineralrattigheter/ogc/features/v1/collections), [conformance](https://api.sgu.se/oppnadata/mineralrattigheter/ogc/features/v1/conformance). Public catalogue and layer metadata reachable via research retrieval; declared GeoJSON, CRS, filtering/queryables and CQL2 support, not runtime-validated.
- National GeoPackage ZIP is documented at https://resource.sgu.se/data/oppnadata/mineralrattigheter/mineralrattigheter.zip (not downloaded). WMS is a display alternative, not the proposed snapshot transport.
- Swagger UI reachable through research retrieval; raw OpenAPI JSON retrieval not established. No inference of service outage. No /items, actual features, linked exploration files or ZIP retrieved. No request from the intended ingestion runner; no proof of authentication requirements, paging, volume, export hour, rate limits or machine transport.

## Catalog scope (13 actual collection IDs)

| Family | OGC collection IDs |
| --- | --- |
| Exploitation concessions | bearbetningskoncessioner-ansokta; bearbetningskoncessioner-beviljade; bearbetningskoncessioner-forfallna |
| Land designation | markanvisningar-bk-ansokta; markanvisningar-bk-beviljade |
| Diamond exploration | ut-diamant-ansokta; ut-diamant-beviljade; ut-diamant-forbud |
| Metal/industrial minerals exploration | ut-metaller-industrimineral-ansokta; ut-metaller-industrimineral-beviljade; ut-metaller-industrimineral-forbud; ut-metaller-industrimineral-forfallna |
| Expired oil/gas/diamond exploration | ut-olja-gas-diamant-forfallna |

Start with the four metal/industrial mineral exploration collections as one lifecycle scope; expand only after review. GeoPackage names may use underscores rather than the API IDs.

## Date semantics (documented, not measured population)

| Layer type | Source date fields |
| --- | --- |
| Application | appl_date, export_date |
| Granted exploration / exploitation concession | appl_date, dec_date, validfrom, validto, export_date |
| Granted land designation | appl_date, dec_date, export_date |
| Exploration prohibition period | validfrom, validto (prohibition interval), export_date |
| Expired exploration | validfrom, validto (original validity), export_date |
| Expired exploitation concession | appl_date, export_date; no expiry date documented |

appl_date = receipt of application, dec_date = decision, validfrom/to = layer-dependent interval, export_date = extraction date, not last modification. Never invent absent dates. Store retrieval time and source effective dates separately; export_date is provenance, excluded from semantic-change comparison, not a cursor. Future end date is a scheduled milestone, not proof of actual expiry. Source observation and actual legal event date must remain distinguishable.

## Identity, history and privacy

- permitid is documented as unique system ID and typed as text. Validate uniqueness/missing values and stability within/cross collections; no assertion of global or cross-type stability. licenceid and diarynr are supplementary evidence, not automatically interchangeable. conc_name may refer to several concessions; do not join by name or geography alone.
- Preserve collection membership and source status; test transitions across layers, including prohibition versus expiry. Keep complete original permitted source history and distinct semantic versions; do not interpret a transition as unrelated removal/addition if a validated identity binds them.
- First complete baseline produces no historical alerts. Partial, empty/unexpected, failed or mismatched scope cannot imply deletions. Require a reconciled complete inventory before disappearance classification; disappearance alone is not a legal revocation. Verify geometry CRS/coordinate order and canonicalization separately from source preservation.
- owners may contain personal information. CC0 is not a personal-data or customer-publication approval. No owner fields in proposed minimized pilot, no raw payload in public GitHub; linked exploration files (including URLs and file-size fields) not collected/followed. Any permitted raw data requires separate custody/privacy decision. No customer rendering, production schedule, new source registration or secrets at this stage.

## Next gate: MRR-002 proposed one-shot metadata only

Separate owner approval for execution. Intended GitHub runner: up to seven fixed HTTPS GETs to the SGU OGC root, collections, conformance and queryables of the four metal/industrial collections, only after verifying exact metadata paths. Maximum five minutes total, 512 KiB per response, no added cost, redirects, retries, credentials, /items, files, follow-on links or persistence of raw responses. Stop on transport or envelope failure; record bounded status, content type, size, schema/collection matching and capabilities (no raw payload). Establish runner reachability and documented service shape, not feature completeness.

After MRR-002: separate approval for count-only if supported without features; then bounded minimized real-data identity/date/geometry assessment, comparison of API pagination and national GeoPackage cost/completeness, two reconciled baselines and proposed 30-day observation pilot. Only after validated completeness/identity, privacy/custody and operational cost gates consider an activated daily source and customer event integration.

## Repository disposition

Read main AI_HANDOVER, source status, data overview, source configuration, snapshot handover and current coordination rules. New candidate is not registered as operational. Central status/data overview/index and CI/config are unchanged deliberately. Handover routed to other.md. Preflight observed 24 open PRs, no exact-path overlaps, REVIEW solely for unverified inventory completeness; no publication authorization from preflight. Review PR only, no auto-merge.


## MRR-002a — offline transport and schema contract (2026-12-31)

MRR-001 verified merged in [#2750](https://github.com/dahlinrobert-lgtm/Skog/pull/2750), merge/base `6b725a62390f9bff69f66c0f03a1887761604bbf`. Official catalogue HTML and the four linked queryables HTML pages rechecked; all four exact queryables path stems verified (metadata only, not service-runner JSON). The candidate uses fixed GET paths for root, /collections, /conformance and those four /queryables; JSON content negotiation via Accept, actual machine negotiation not established. No follow-on links, /items, credentials, proxy integration, redirects, retries, ZIPs, payload persistence or owner values. Conservative schema checks for expected collection IDs, declared core, permitid string and per-layer date/date-time fields; unfamiliar representations cause HOLD, not a claim that the source is invalid.

New isolated `scripts/sgu_mineral_rights_metadata.py` and `tests/test_sgu_mineral_rights_metadata.py`: default TLS validation, one HTTPS GET per fixed index, HTTP 200/JSON media/identity encoding, bounded body reads below 512 KiB (cap reached => HOLD), duplicate-key/invalid-JSON rejection, aggregate report and stop at first failure. No CLI, no dispatch, schedule, source-registry change, state mutation or production integration. Injected transport and fake HTTPS only in tests. Body cap is not a full network/wire cap; HTTP library may buffer, DNS/TLS/socket reads have different limits. Monotonic 240s soft deadline plus per-socket inactivity timeout is NOT a hard process deadline. Future host gate must enforce an external wall-clock timeout within the five-minute job budget, avoid credential injection, pin the exact tested code, validate owner dispatch and first run attempt, and verify sanitized output. One first run attempt is not globally single-use; owner must not repeat; separate authorization for any retry.

Local Python 3.12.16: `python -B -m unittest discover -s tests -p test_sgu_mineral_rights_metadata.py -q` 15/15 PASS; both files py_compile PASS. No real network call from code, no hosted test/runner evidence yet. Next MRR-002b: pinned manual-only runner and host/approval contract, offline tests before separate explicit approval to execute at most seven metadata GETs. MRR-002 execution and all real data remain HOLD. No changes to shared CI, source register or centralized status/index. AI review inbox check partial (zero observed open title issues; directory listing not established); no known relevant blocker.


## MRR-002b — pinned manual host and approval contract (2026-12-31)

Verified [#2751](https://github.com/dahlinrobert-lgtm/Skog/pull/2751) merged at `0034ba6cd0f4755361144be649cc8995554495e1`; refreshed base `7672eee2ff9a0e76d248a6adcb02b622ae4c9c17` (unrelated algdata handover update, four MRR inputs unchanged). New isolated workflow `.github/workflows/sgu-mineral-rights-metadata.yml` and runner `scripts/sgu_mineral_rights_runner.py`. PR trigger only fake-transport/host tests; no schedule or push live job. Manual metadata job requires main, exact repository and owner actor/triggering actor, first attempt, explicit confirmation and approval commit matching dispatch SHA before checkout. Checkout exact event SHA, no credential persistence. Source SHA256 `88e0883e659339065d7e15f0ea97c374d888d8e611f5bcf4549912fd5390cc41`, runner SHA256 `6ad180870480af3ad8c5f2206be834c03edd843aa7482f6e33a43cefacfd0124`; both checked before execution, pinned source bytes independently checked then executed in memory. Ubuntu runner system Python 3.12 required; no package installation. Existing checkout v4 convention (tag not immutable third-party action pin). Only read-only Contents permission; child environment cleared via env -i, static gate inputs only, isolated Python. No token intentionally passed to source process; not a network sandbox or proof of host isolation.

Five-minute job timeout; GNU timeout 235s TERM plus 5s kill grace (up to 240s process envelope, subject to runner enforcement), independent of source soft deadline/socket inactivity. Body cap remains below 512 KiB per response, not total wire bytes; no raw payload, redirects, retries, /items, ZIP, feature or owner values, artifacts, output commit or source activation. Strict aggregate output allowlist, one flushed sanitized row after each completed response; a killed run can retain earlier rows but cannot attest completion. Stop at first HOLD or invalid row; missing final PASS => HOLD. Concurrency serializes jobs with cancel-in-progress false; it does not prevent duplicate manual dispatches. run_attempt=1 rejects reruns of same run, not new runs. Gate is GitHub context binding, not independent authorization or global single-use token.

Local Python 3.12.16: `python -B -m unittest discover -s tests -p 'test_sgu_mineral_rights_*.py' -v` 26/26 PASS (15 retained + 11 new), exact source bind, wrong pin, all gate mutations, actual shell precheckout synthetic cases, report sanitization and partial retention, actual GNU timeout test against sleep, compile and YAML parsing PASS. No real SGU calls, no manual dispatch; hosted offline tests and real runner capability remain unverified. No production/source registration or customer change.

Next MRR-002c: verify merged workflow and hosted offline test evidence, present exact current main commit and request separate explicit owner approval for one manual main dispatch with confirmation=true and approval_commit_sha matching that SHA; at most seven metadata GETs, max five-minute job, no extra paid resource, no retries or parallel run. Owner must not launch again without separate decision. If main changes before dispatch, recheck and obtain renewed specific approval. If any failure, record sanitized existing evidence only, do not repeat or silently change endpoint/headers/schema. Actual costs and hosted enforcement remain unmeasured. MRR-003 onwards HOLD. AI review inbox check partial, zero observed open title issues, five separate review PRs observed, incoming enumeration unverified; no observed MRR-specific blocker.


## MRR-002c — approved one-shot stopped before source access (2026-12-31)

Verified [#2754](https://github.com/dahlinrobert-lgtm/Skog/pull/2754) merged at `5b0ec54ecd18786741031c7b3d0ebb69d5a14433`. [PR CI 52968613883](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52968613883): offline job 163998799751 success, log 26 tests; metadata job skipped. Source and runner SHA256 pins independently rechecked against main before approval. Owner explicitly approved one bounded manual invocation; **approval consumed, no rerun authorized**.

[Manual run 52970363621](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52970363621), workflow run number 2, job 164004576887 failure. Job metadata and retained log checked: owner gate success, checkout success of approved `5b0ec54ecd18786741031c7b3d0ebb69d5a14433`, immutable checkout/hash/version step failure, actual metadata probe step skipped, offline job skipped. Log image ubuntu-26.04; step ran with set -e and reached Python assertion `sys.version_info[:2] == (3, 12)` (Traceback + AssertionError, exit 1), following revision and sha256sum checks, so those preceding checks passed. Exact actual Python version absent; do not infer it from image. No SGU request from probe (0 of 7), no metadata rows, no source availability/schema/completeness result. GitHub operations only; actual incurred runner minutes/cost not independently measured.

Disposition: **HOLD, host version contract mismatch**, not a source transport failure. Original safety gate worked. Previous locally and hosted passing offline tests did not bind the system interpreter used by the manual job. No source, workflow, endpoint, date schema, header, timeout, rights or schedule changed here; no rerun, source request or other live action. Next MRR-002d candidate: explicit supported runner-image selection (evaluate ubuntu-24.04, not assumed proof of Python version) and test the same interpreter path, exact 3.12 gate, pins and timeout in a PR-only no-network-source job; log only bounded host capability and preserve all other gates. Verify hosted job actual interpreter/version before proposing a fresh exact one-shot owner approval. Do not silently relax Python requirement or run the live job. MRR-003 onwards HOLD. AI review inbox check partial, zero observed open title issues and five separate review PRs, directory listing completeness unknown; no observed MRR-specific blocker.


## MRR-002d — fixed host/interpreter qualification candidate (2026-12-31)

Verified [#2757](https://github.com/dahlinrobert-lgtm/Skog/pull/2757) merged at `25a75588d4c7250c3908a9bd4d397976d4bfd5b1`. [GitHub-hosted runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) documents ubuntu-24.04 as supported standard runner label. Candidate sets both PR-only offline and owner-gated manual jobs to ubuntu-24.04; label is not immutable image digest or proof of installed Python. No new package, paid resource, provider or version relaxation.

New shared offline `scripts/sgu_mineral_rights_host_check.sh` used in both jobs: verify both existing SHA256 pins, fixed executable availability, clean environment, exact /usr/bin/python3 with isolated Python 3.12 gate, emit only numeric Python version and fixed messages. Wrong bytes or interpreter => HOLD; actual fixed /usr/bin/timeout with TERM/kill grace rehearsed against sleep, no SGU access. PR tests use the same fixed system interpreter and clean environment (non-isolated unittest imports required); manual step retains exact event SHA guard and executes same host check before source process. Manual source process now explicitly uses /usr/bin/timeout and /usr/bin/env, existing 235s+5s budget and /usr/bin/python3 -I -B unchanged. Both source and runner files byte-identical to #2754 pins. No change to source URL, endpoints, headers, schema, seven-GET limit, body cap, owner gate, first attempt, schedule or output. No automatic dispatch or retry.

Local Python 3.12.16: `python -B -m unittest discover -s tests -p 'test_sgu_mineral_rights_*.py' -v` 29/29 PASS (26 retained + 3 new). Actual local /usr/bin/python3 is 3.13.5: shared check verified code pins, printed exact version and intentionally rejected; no false PASS. Mutated source pin rejected before interpreter. Both job labels/same shared check and fixed interpreter statically verified. Bash syntax, YAML parse and test compile PASS. Local positive 3.12 host-check branch not asserted (system mismatch); hosted PR must positively show Ubuntu 24.04, actual system Python 3.12.x, pin and timeout check, 29 test results and skipped manual metadata job. Local tests don't establish hosted image availability or enforcement. No live SGU GET, no source metadata or costs measured. MRR-002d awaits hosted evidence and merge, then MRR-002e requires new exact owner approval for one bounded metadata-only dispatch; previous approval remains consumed. MRR-003 onwards HOLD. AI review inbox partial, zero observed open title issues, five separate review PRs, directory listing completeness unknown; no observed MRR-specific blocker.


## MRR-002e — actual SGU metadata-only transport PASS (2026-12-31)

Verified [#2759](https://github.com/dahlinrobert-lgtm/Skog/pull/2759) merged at `10b5220ac6f82003e4ccdbd0c2ea8a25e2079b76`; [PR CI 52971490270](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52971490270) offline job 164008309018 verified ubuntu-24.04, Python 3.12.3, both pins, host qualification, 29/29 tests and metadata job skipped. Owner explicitly reapproved exact main `86a6c11efda34f9a6f47c2a1c878d30b955e4498` (unrelated algdata handover merge #2760, MRR files unchanged).

[Manual run 52972832070](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/52972832070), workflow run number 4, metadata job 164012741721 success, offline job skipped. Retained sanitized log confirms owner gate, exact checkout SHA, ubuntu-24.04, Python 3.12.3, host pins and qualification PASS. Seven sequential index rows all HTTP 200 and result PASS, terminal attempted_indices=7, passed=7, result=PASS, source_activation=false. Mapped against exact pinned PATHS and DATES, no raw response replay:

| Index | Metadata target | Media type | Body bytes | Verified aggregate |
| --- | --- | --- | ---: | --- |
| 0 | root | application/json | 3187 | landing links present |
| 1 | collections | application/json | 54233 | 13 collections, required four present |
| 2 | conformance | application/json | 1713 | 19 declared classes, core present |
| 3 | ut-metaller-industrimineral-ansokta/queryables | application/schema+json | 1748 | permitid string; appl_date, export_date |
| 4 | ut-metaller-industrimineral-beviljade/queryables | application/schema+json | 1984 | permitid string; appl_date, dec_date, validfrom, validto, export_date |
| 5 | ut-metaller-industrimineral-forbud/queryables | application/schema+json | 1959 | permitid string; validfrom, validto, export_date |
| 6 | ut-metaller-industrimineral-forfallna/queryables | application/schema+json | 1974 | permitid string; validfrom, validto, export_date |

Total reported response-body bytes 66,798 (65.23 KiB), largest 54,233, all below configured 512 KiB per-response admission limit; not wire-byte, storage or feature-volume measurement. First completed row 13:26:21.0418507Z, final row/summary 13:26:24.6664767Z; metadata step environment log 13:26:20.0829219Z, not independent exact process elapsed metric. No retries, redirects, /items, raw body storage, features, owner values, files, source registration, customer release or collection schedule observed/authorized. No source credentials supplied in this successful scope; broader authorization, availability over time, actual provider limits, runtime cost and collection-wide coverage unproven. Code checks presence/types/formats of required schema fields, not actual values, identifier uniqueness/stability, geometry or effective dates. 19 conformance classes are declarations, not exhaustive tested capabilities.

Disposition: **MRR-002e PASS for the exact bounded metadata-only scope**, prior MRR-002c historical HOLD remains; approval consumed, no rerun. MRR-003a next: offline documentary review of count-only capability and response contract, including whether exact numberMatched can be obtained without any feature objects and whether scope/filters can be safely verified; do not assume limit=0 supported or fall back to items if count response not supported. Prepare fixed bounded plan and fake responses, then separate owner decision before any real count request; if no trustworthy count-only mechanism, HOLD and assess alternative documented bulk metadata routes. Storage, pagination, real identity/date/geometry assessment, two completed baselines and daily pilot remain separate gates. No operational source change, so central source/data status and stable index remain unchanged; candidate evidence in this document and workstream handover. Review inbox partial: zero observed open title issues, five separate review PRs, directory listing completeness unknown; no observed MRR-specific blocker.
