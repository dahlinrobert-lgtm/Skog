# Åtgärder i vatten – G2a.1a inert bounded metadata exchange contract

2026-12-28. #2573 verified merged; reviewed main bdb0b89f0893c1310e92654ec9f2344927d4ea63. [G2a source evidence](LANSSTYRELSEN_DIARY_GEOCODING_G2A_2026-12-28.md) and [G2b relation rehearsal](LANSSTYRELSEN_DIARY_GEOCODING_G2B_2026-12-28.md) establish historical technical facts only. **Synthetic contract PASS; actual transport, source schema, authority, original-byte custody, relation, production and publication HOLD.** No new service call, source response, records, credentials, private storage or source-rights change.

## Exact proposed scope (not execution authority)

Historical read MapServer (not search, preview, export or third-party API):
`https://ext-geodata-acc.lansstyrelsen.se/arcgis/rest/services/atgarderivatten/lst_aiv_read/MapServer`

| Order | Method | Path suffix | Query |
|---|---|---|---|
| 1 | GET | root | f=json |
| 2 | GET | /0 | f=json |
| 3 | GET | /1 | f=json |
| 4 | GET | /2 | f=json |

Only exact literals; no query operations/counts, object IDs/rows, geometry coordinates, attachments, auth, redirect, retries, discovery, fallback or alternative host. No API credentials, network imports, executable callback, CLI/live mode or persistence. [Model](../scripts/diary_aiv_metadata_rehearsal.py) accepts four invented exchanges as data; [tests](../tests/test_diary_aiv_metadata_rehearsal.py) construct them in memory. The request plan is a declarative policy, not a requester. Real source responses have not been observed in this step.

## Synthetic checks and receipts

- Four GET observations in fixed order; exact request/response URL, request header tuple (JSON/identity), status 200; stop at first failure, no partial receipt admission. Strict synthetic response header allowlist (content-type, optional decimal content-length, optional identity encoding), reject duplicates, non-JSON, redirect/auth/error status and compressed content. Real HTTP header representation, framing/TLS/redirect enforcement and byte streaming are not implemented.
- 256 KiB body per response, 1 MiB aggregate, 60s total synthetic elapsed including headers/body/EOF, 4096 chunks per response. Count observed chunk bytes and reject before copying an overflowing chunk into accumulator; reported attempted bytes can exceed cap on rejected oversized invented chunk. Predeclared oversized body rejected without processing chunks. Reject incomplete EOF or mismatched content length. Exact ceiling allowed for a complete fourth response; no next request if deadline reached. Byte totals refer to fixture response bodies, not wire/header/transport bytes, and elapsed values are simulated, not a measured real deadline. Entire fixture input is already resident in memory. The limits are proposed client ceilings, not documented provider limits.
- Strict UTF-8/JSON, no duplicate JSON object key, invalid/nonfinite syntax or unexpected schema properties. Root fixture contains explicit three ordered layer descriptors; layers use exact expected id/name/type, EPSG:3006 metadata label, positive reported maxRecordCount, exact field name/type descriptions, unique case-insensitive names, single listed OID field and boolean attachment flag. Field names are invented (InventedOID, InventedAction); no assumption of real provider field existence or stable identity. Unsupported field/schema layout, any unknown property or row structure (features, geometry, coordinates, count, etc.) fails closed. This minimal allowlist is intentionally narrower than a normal ArcGIS response; actual metadata may contain legitimate extra keys or a different CRS representation and would HOLD until separately reviewed, not silently discard or admit actual content.
- Metadata receipt binds original fixture response bytes by SHA-256/size, exact URL, scope and typed metadata projection. Does not output raw body or rows. All four validated or zero returned; no durable custody, source authenticity, signed receipt, retrieval time proof, fields/rights authority or deletion signals. No actual source schema or customer map admitted; all true-authority flags hardcoded false even for synthetic positive result.
- Existing legacy collector untouched and not suitable for this purpose (outFields=*, actual rows, independent native/GeoJSON queries, uncapped response read; see G2a). No modified existing production paths or workflow triggers.

## Verified local tests

Python 3.12.16; 47 prior local script/test blobs match exact reviewed Git main. 17 new test methods PASS, including exact request plan, original-byte digest/size, aggregate four x 256 KiB boundary, 60s exact/overflow, delayed body, wrong status/URL/header, oversized declared/observed body, no partial admission, malformed JSON, layers/CRS/field type and identity, extra fields/rows/coordinates, and caller-supplied request drift. Compile PASS. Combined regression 184 diary + 69 nature + 54 Länsstyrelsen = 307/307 methods passed (17 new). No real endpoint, transport, current schema, wall-clock cap, rights or independent real identity validation. No source status/data overview change.

## Next development order

1. **G2a.1a2 – hard bounded transport and receipt candidate, offline first.** Qualify actual wall-clock deadline, capped streaming with bounded header/body input, exact host/TLS/HTTP framing and redirect/credential/environment isolation, worker supervision, no retries, one-shot admission and approved private original-byte custody; simulate stall/chunk/oversize/error/foreign response using inert local transport. Separate live adapter review required; no network to source. Explicit metadata shape/header variations and strict minimal extraction must be reviewed before actual execution, including handling unknowns without leaking arbitrary fields. Test no raw content in logs/public documentation.
2. **G2a.1b – owner decision for at most one exact four-request metadata-only execution** only after transport/custody/cost/permission preflight and reviewed exact candidate. Fresh separate explicit approval required; no retry or expanded scope. Stop on mismatch or uncertain rights, preserve only approved evidence; current schema and exact case-ID availability unknown. No sample/query/count.
3. **G2c** independent AIV snapshot design and case-linked evidence mapping, exact stable project/initiative/action/geometry identities, field minimization, change signals, coverage/atomic quarantine. If no explicit shared case identifier, standalone AIV action snapshots may still be useful, no forced diary linkage.
4. **G3/G4** real sample separately preregistered/approved, independent accuracy/rights and customer release gates. D2.2e.2/D2.5 and Life2Taiga/restricted tree action stay separate.

Owner review and fresh main preflight; no auto-merge.
