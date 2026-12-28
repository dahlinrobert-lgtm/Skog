# Länsstyrelsen diary G2a – complementary geodata evidence inventory

2026-12-28. Reviewed `3eacda4e3732294c0ca36e622587f74b492aa339`; #2569 merged. **Existing repository evidence inventory complete within the named scope; actual service, source bytes, case linkage, operational access and customer display HOLD.** No new provider calls, catalogue search, agency contact, private storage or action/diary records were read. Repository evidence only, not current legal or service verification. Search results were discovery hints (indexed at a different revision); all cited files read at the pinned main. Neither absence from a search result nor an incomplete inventory proves absence from an authority database.

## Findings: Åtgärder i vatten (AIV)

The [earlier pilot review](source-rights-reviews/2026-11-02-actions-in-water-pilot.md), section 9, records actual historical service-metadata observations from 2026-11-02; this is more specific than the G1 registry summary.

| Surface | Historical evidence | Decision |
|---|---|---|
| Official read MapServer | `https://ext-geodata-acc.lansstyrelsen.se/arcgis/rest/services/atgarderivatten/lst_aiv_read/MapServer`; point 0, line 1, polygon 2; EPSG:3006; JSON/GeoJSON/PBF, query/pagination support reported, MaxRecordCount 2000 | Candidate for exact metadata refresh only; not a current authorization or proof of service stability |
| Separate search MapServer | `lst_aiv_search/MapServer`, vPunkt 0/vLinje 1/vPolygon 2 | Distinct surface; do not combine IDs/schema/rights or treat it as fallback |
| Public web search, file exports, WMS and other API | Older review identifies formats and public search; third-party Swagger/CC0 lead not authoritative for read service | Separate product/interface checks; do not transfer rights or ingest attachments |

Historical recorded shared fields: `ProjektId`, `AtgardsInsatsId`, `FaktiskAtgardId`, `Guid`, names, `LanIds`, `KommunIds`, `Haro`, `Varo`, `FaktiskAtgardFardigstalld`. Layers reportedly lacked attachments. Actual field types, nulls, domains, exact names for other attributes, unique constraints, scope and stability across layers/versions, change timestamps/tombstones, full coverage, version/producer per record and diary-ID mapping remain **unknown**. A completion-related field is not independent proof of work performed; retain source status and unknowns, no invented semantics. No explicit diary number is established by the documented field list; do not declare that one does not exist. Project, initiative, actual action and geometry must be separate identities; GUID is not proven durable nor a diary number. Distinct geometry types may be legitimate multiple objects, not duplicates; same local ID in different layers is not a join.

Historical rights basis: 2026-11-01/02 reviewed public open-data terms described free copying, processing and distribution with attribution to Länsstyrelsen, acknowledging joint HaV system. Registry conditional green, not a blanket CC0 or layer-specific grant, not automatic collection permission. Retain [exact review](source-rights-reviews/2026-11-02-actions-in-water-pilot.md), product/endpoint, attributed provider and any contributing actor, acquisition conditions, version, rights receipt and separate field/privacy/secrecy/derived-output/publication assessment. No new rights decision here.

### Existing collector: not ready to run under a bounded metadata mandate

The [existing pilot script](../data-platform/scripts/collect_actions_in_water_sample.py) matches the documented read endpoint and three layers. Its presence does not contradict a registry connector still marked to be implemented; an executable pilot is not a qualified production connector. Static review found:
- 3 requests per layer (9 total): count, native JSON query and independent GeoJSON query, default 5 and max 100 feature count requested per layer. Response bytes read without a size cap; caller timeout is per request, no aggregate deadline, default redirect behaviour. No exact stable ordering or ID binding across the two query responses; the same first N rows need not be returned.
- Both feature queries request `outFields=*` and actual geometry. They exceed a metadata-only scope, may obtain unnecessary fields, and are not an approved privacy-minimized sample. Requested limit != validated number of returned rows.
- Native JSON is parsed and reserialized before writing (not original wire-byte custody), then separately requested WGS84 is recorded as derived. SHA-256 binds saved serialized bytes, not original response. CRS labels and geometries are not independently validated, and no exact correspondence check between native/GeoJSON.
- Directory and layer files written incrementally before final manifest; absence of final manifest is not a complete observation. No durable atomic admission, identity/version pin, independently validated field schema, lifecycle/tombstone or coverage proof.
- No execution, modification or dispatch of this script here. Do not use it as an approved pilot; a new inert path should implement bounded evidence acquisition and atomic quarantine before any real sample. Historical documentation describes proposed sample runs; no successful actual run or saved sample was established by this inspection.

## Ranked evidence and readiness

| Candidate | Spatial / temporal meaning and coverage | Historic rights / custody and access | Case link & gate |
|---|---|---|---|
| AIV (registry `lansstyrelsen.actions_in_water`) | Actual-action/initiative/project candidates, P/L/A, national scope described; watercourse/lake/coastal focus, not all land or nature work; ongoing updates described, exact coverage and changes unknown | Conditional historical attribution-based review, exact layer/terms/privacy/current metadata pending; no pinned sample here | Highest-priority actual action candidate. Scoped action ID may support same-source history only after stability demonstrated; no confirmed diary ID. |
| Case-linked official action decision/map/register | Case-specific location when explicit geometry or site described; extent and lifecycle depend on document | No exact additional product, field, regular access, or custody established. Prior diary correspondence covers displayed metadata not all documents or unattended collection; per-document restrictions and map/third-party assessment | Highest potential direct source; candidate discovery from existing lawful case-specific evidence only, no broad document fetch. |
| `naturvardsverket.protected_areas` | Named object geometry/decision status, national service described; nightly update historically reported, exact layer freshness and coverage unknown; decision not performed work | Central service terms unknown historically, per-layer owner/rights required; no fresh bytes or authority | Context/reference only by default; exact product/ID, name aliases, municipality, decision/validity/current version needed. Any case-specific decision linkage independently reviewed. |
| `lantmateriet.ortnamn` | National text-placement point, EPSG:3006, weekly update described; historic national 990073-row inspection; not site centre, boundary or action | Exact product `ortnamn/ortnamn_se`, historical CC BY 4.0 with required attribution; product doc 2025.02, terms LM2025/009266 v1.0; authorized STAC, recorded private prior custody not current byte proof | Context only. `kommunkod` string with versioned crosswalk, no stable identity from `lopnummer`/row index, no unapproved new STAC download. |
| `lansstyrelsen.vb_valuable_nature_areas` | Västerbotten service: incomplete inventories over time; not performed work | Service UUID 32f86036-487e-4362-883b-8bd1ba8d9c3d, WMS/REST; layer-specific licence/coverage/producer pending | Context only; no inferred case link. |
| `lansstyrelsen.norrbotten_gi_wetland_analysis` | Landscape planning density/analysis of wetlands; region/source coverage and cadence unresolved | Exact catalogue records for GI Andelsanalys alla våtmarker / värdefulla våtmarker pending | Context only; not restoration site or event. |
| `lansstyrelsen.gi_vg_small_waters` | Västra Götaland specific regional small-water value cores, not national | Historical exact UUID b58be26d-ab66-4dd3-9894-fe2b8eb9fdf1_C, CC0 specific product; no extension to other GI | Context only; no action link. |
| Catalogue: LstF Skyddsvärda träd – genomförda åtgärder | Regional Jönköping candidate for actual tree actions, historical metadata names action/date/IDs; stability unresolved, coverage not national | 2026-11-01 catalogue review reports `isOpenData=false`, K2 and restricted access. No row, object-ID or coordinate retrieval now; neither prior metadata probe nor count supplies rights | **Restricted HOLD**; no fresh probe, actual geometry, linkage or publication absent separate written clearances. |
| Catalogue: LstF Bränningslandskap Eldskäl; LstC Inventerade lövskogar vitrygg; LstM Karttjänst Betesförmedling | Planning, inventory and mediation respectively; not executed burns, management or grazing | Exact product rights, layer scope and current updates not established | Context only, lower priority. |
| Life2Taiga | Potential action records | Existing owner pause and purpose/rights/custody gates | **HOLD**, no follow-up here. |

Catalogue discovery evidence is from [earlier inventory](data/lansstyrelsen-geodatakatalog-inventory.md) including its caveats about partial results, not a new complete census. No need to search all catalogue phrases again or to conflate the two authorities' registers.

## G2b – next offline synthetic contract

Design isolated, standard-library synthetic action/diary linkage with three separate entities (diary case, action and source geometry observation), plus explicit relation receipt. Freeze independent expected outcomes before exercising:
- Authority namespace + exact case identifier/year and scoped source/version/identity binding; independently confirmed semantics and explicit relation evidence, not a guessed mapping from AIV IDs. Require unique receipt and verified coverage of that receipt; missing/common-format-only ID remains HOLD.
- Exact shared case ID can be an asserted relation but not necessarily a single actual action; preserve one-to-many/many-to-one and independent geometry identities. Conflicting, duplicate, stale, partial, ambiguous or mismatched identities hold, including cross-authority same number and same ID in separate layers. A confirmed relationship is not an admission of geometry quality or status.
- Date/topic/nearby geometry/place-name/municipality-only coincidences are candidate hints, never auto-link; named protected area and label point are references only. Separate site geometry, named-area context, uncertain and unlocated outputs. Geometry provenance, exact version, CRS and precision semantics remain independent; no production coordinates or personal data in fixtures.
- Preserve immutable source observations and join receipts, link revisions rather than overwrite; quarantined or incomplete runs cannot remove historical links, and first baseline cannot generate retrospective alerts. Independently validate restricted fields/case confidentiality, rights and attribution per joined source. No customer release.

## Optional G2a.1 – bounded technical metadata refresh proposal (not authorized)

If owner chooses to verify the historical AIV schema, stage an inert exact-host client before any access. Only the historical read MapServer root and /0, /1, /2, each GET with `f=json`. Proposed ceiling four requests total, 256 KiB per response, 1 MiB aggregate, 60s total including transport, no redirect, retry, auth, fallback, discovery or `/query`, no counts or feature rows. Validate exact response URL/status/media type/schema, enforce caps before storing, record original-byte digest and retrieval time in approved private custody (or HOLD if unsuitable); public documentation only sanitized schema/metadata. Do not claim fixture caps are provider limits. Separate explicit owner approval of scope, method, no added cost and destination, after implementation and testing. This is technical metadata only: exact access/terms, external official rights metadata and case-link privacy may require separately approved review; no blanket legal clearance or operational grant.

G3 only after independent scope, representative frozen sample/labels, rights and custody, exact fields minimal, geometry/ID validation, measured coverage and separate owner-go. No old script reuse without remediation. G4 only after acquisition, semantics, accuracy, rights and privacy gates. D2.2e.2 automatic-route owner decision, D2.5 blind taxonomy and Life2Taiga remain independent.

## Pinned repository evidence

All files below read at reviewed main. Blob identifiers bind the repository material, not third-party source authenticity or fresh official metadata. The three required central status files were read; no change here to actual source or data status. These pinned files are documentary/static evidence, no runtime or live tests.

| Path | Git blob SHA |
|---|---|
| `data-platform/config/sources.yml` | `0d9135d808f518a96d06c910eeae01b91a3beabb` |
| `docs/source-rights-reviews/2026-11-02-actions-in-water-pilot.md` | `1d4a31b2e6719e8d6809f60a7eae7f64ddcfd243` |
| `docs/source-rights-reviews/2026-11-02-geodata-lansstyrelsen-vindbrukskollen-naturvardsverket.md` | `a0e229bbfa587c753a86509726bc24ae336ebfe7` |
| `docs/source-rights-reviews/2026-11-30-lantmateriet-ortnamn.md` | `305895f11b379a604754be3f720bcea5a91f9f9b` |
| `docs/source-rights-reviews/2026-11-02-lansstyrelsen-kungjort.md` | `742bf122e699d88a4b036ce6e70bb8ba2045d1bf` |
| `docs/LANSSTYRELSEN_DIARY_METHOD_EVIDENCE_D2_2E1_2026-12-28.md` | `0ebbe075c5ba67ec0476bcd9f1981a95e315f5a1` |
| `docs/lansstyrelsen-commercial-use-review-2026-11-01.md` | `13f709e758a18a8bd4a000c4db41ae0f4de649f5` |
| `docs/data/lansstyrelsen-geodatakatalog-inventory.md` | `00d5c7f8bb8aaa84e20b47e5822ead789faca55e` |
| `data-platform/README.md` | `63924e6a9c354b16885b8801411470d9e9cf1375` |
| `docs/LANSSTYRELSEN_DIARY_GEOCODING_G0_2026-12-28.md` | `cfbb941063dc657d80dfae169dd82971e0dc8226` |
| `docs/LANSSTYRELSEN_DIARY_GEOCODING_G1_2026-12-28.md` | `4e37c6b527ee95d82a9bd064ee6efad09f75adb7` |
| `data-platform/scripts/collect_actions_in_water_sample.py` | `13d809b19d577398e7440d9dcfe1ff084bd6c7ac` |
