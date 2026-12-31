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
