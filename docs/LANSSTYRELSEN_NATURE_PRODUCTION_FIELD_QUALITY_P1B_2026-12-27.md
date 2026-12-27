# LST-P1b — typed field, quality and production acceptance register

2026-12-27. [#2545](https://github.com/dahlinrobert-lgtm/Skog/pull/2545) verified merged at `04d941b746e6f56f32da8f7f14e4e1a6b127b82e`. [P1a](LANSSTYRELSEN_NATURE_PRODUCTION_READINESS_P1_2026-12-27.md) remains the initial documentary inventory. **Documentary contract PASS, both products production HOLD.** No source or private reads, historical payload access, new query, authority contact, public data update, production integration or customer display. This is not a legal decision, production evaluation or fresh data census.

## Fixed register and inspection

[JSON v1](LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json) has 12 repository evidence pins (5 collector-code, 2 historical Git-metadata, 2 historical rights, P1a and 2 synthetic reports), exact reviewed main and five distinct collector/projection views. Each field path records a proposed normalized type, code basis (identity input / source projection / passthrough / metadata-required / collector-generated), proposed missing behavior, proposed display lane, check and `current_population=unknown`. Count is field-path occurrences across views, not unique provider fields, observed rows or proof of non-nullability. Dynamic ObjectID property is explicitly a selector rather than a literal source field. Types are design expectations, not empirical observations. Register is scoped, not an exhaustive listing of arbitrary source columns.

| Product / view | Field paths | Interpretation |
|---|---:|---|
| Diary state | 21 | Scoped case identity and source projection plus local observation/hash metadata |
| Diary interval snapshot | 13 | Explicit interval, query, run and source provenance; overlap |
| Diary case/handling detail | 17 | Higher-risk separate metadata lane; no customer detail projection |
| Life2Taiga archive | 13 | ArcGIS feature attributes, geometry, source envelope |
| Life2Taiga GeoJSON | 9 | Filtered map projection and separate generation time |
| **Total** | **73** | All actual field populations unknown |

Diary: 17 internal, 21 restricted, 13 derived-candidate field paths. Life2Taiga: 13 internal, 2 restricted, 7 derived-candidate field paths. Derived-candidate means "may be used in a minimized independently approved derivation", **not** release permission. Separate minimal customer target allowlists: 10 diary, 8 Life2Taiga. No raw fields are declared customer-approved. [Inspector](../scripts/lansstyrelsen_production_field_register.py) reads only the fixed JSON (hard read bound 64 KiB, SHA-256 `94e3fc1ae4b56adc961ff4e210e0ecc263adee5a664d8d006c54a050520ac90a`, 39,643 bytes); duplicate-key, exact schema, typed counts, distinct IDs, source-evidence scope, historical-vs-current separation, sensitive lanes and unknown/HOLD assertions. It does not import collectors or examine actual source rows; structural inspection is not validation of source data, authentication, privacy enforcement or a real release gate. Tested adversarial mutations via structural checker; exact byte pin required by public decoder. No externally supplied result can grant authority; summary always HOLD, all allowed flags false.

## Field use by customer surface — proposals only

| Potential V1 output | Diary | Life2Taiga |
|---|---|---|
| Change/timeline category | Independently evaluated derived nature-care category; broad water activity alone insufficient | Reviewed layer-specific symbology vocabulary; no completed-action inference |
| Date and freshness | Source date labelled In/Upp-datum until semantics clarified; separately decision/observation date; no inferred registration/modified/action clock | Archive observation, separate GeoJSON generation; layer editingInfo not a feature clock; action date unknown |
| Geography | Verified county/municipality only, no parcel or precise map pin; postal place not a municipality | Approved and qualified derived polygon, verified county and source area; preserve missing geometry |
| Status | Controlled mapped source vocabulary if evidenced, uncertain/unlinked otherwise | Source project record, not proof of legal status or execution |
| Attribution and provenance | Controlled source label, coverage/freshness, observation and uncertain/unlinked status | Controlled layer label, coverage/freshness, observation and uncertain/unlinked status |
| Explicitly excluded | Raw title, name/contact, sender/recipient, case/handling IDs, unrestricted columns, raw identifying links, attachments, point/parcel inferred from place | Raw attributes or raw geometry export, sensitive fields, inferred event/action chronology, automatic diary linkage |

Important code seams (pins in register):
- State collector source projection reads decision date/municipality/sender from raw `columns`; record key is scoped to diary/county label plus number. Interval collector independently projects rows, stores matching intervals, aggregates phrases and may retain the first encountered row at duplicate key; agreement of duplicate content is not proven by this. Case detail parser may fallback to target fields, skip blank handling numbers, and merges previously observed values; missing fields/rows are not deletion evidence.
- Archive checks required metadata **names** (globalid/objectid/symbology/area_ha), GlobalID identity and expected/returned ObjectID set. Null geometry is retained. The GeoJSON fetcher requests outSR 4326, skips non-object geometries and deduplicates on ObjectID/fallback ID; its count cannot be assumed equal to archive feature count. The emitted EPSG:4326 label is not an independent CRS validation. `current.json.gz` is rewritten only on baseline/change; separate run report may be newer. Source polygon does not establish completed action, dates or national coverage.

## Acceptance matrix (before P1c)

Twelve gates per product, 24/24 unresolved. The following are **proposed** minimum fail-closed eligibility rules, not a measured SLA or authorization. Unknown is never a zero, success or absence. An approved sample alone can qualify only its defined scope, not full production.

| Gate | Evidence to collect / acceptance test | Failure handling |
|---|---|---|
| Authority | Product-specific current permitted method, purpose, retention, rights and privacy/owner scope; separate customer/export grant | HOLD before any actual read; diary historical favorable bounded response and Life2Taiga unresolved layer rights are not interchangeable |
| Custody | Exact original bytes/identity, immutable provenance, independent authorized readback/replay | HOLD, no modification or migration |
| Scope | Exact county × query × interval or exact layer/schema/version; all selected runs bound | Quarantine scope drift; don't aggregate incomparable frames |
| Coverage | Expected/returned pages, terminal, counts and IDs reconciled; explicit successful empty separate from missing/failure | Any unexplained gap, duplicate or mismatch HOLD; no empty replacement baseline |
| Identity | Every admitted row has valid scoped identity; zero unresolved conflicts; count identical overlap separately | Quarantine conflicting versions; preserve original, no silent overwrite |
| Dates | Every displayed date labelled by verified semantics; raw vs parseable vs ambiguous separately | Unknown or exclude date; no substitute observation time for action date |
| Geography | Every displayed location has verified granularity/CRS and validity; cross-check projection omissions | No diary point/parcel inference; null/invalid geometry retained in originals and excluded from map |
| Semantics | Independent review of category/status vocabulary; preregister precision/recall/abstention/disagreement criteria (D2.5 separate) | Review/abstain; no unwarranted completion, legal or proximity linkage |
| Privacy | No raw restricted fields in customer output/logs/exports; reviewed minimization and sensitive location handling | Quarantine projection, no release |
| Freshness | Owner-approved TTL/source support and measured scope-specific age; distinguish source and observed time | Stale/gap/unknown labels; no invented SLA or inferred deletion |
| Continuity | No first-baseline alerts, no deletion/closure from incomplete/absent data, exact recovery and rollback | Retain previous verified state, no notifications |
| Release | Independent exact-surface review plus owner release decision and current rights/custody/method/privacy | HOLD; technical testing not release authority |

P1c metric protocol to freeze **before** any actual sample, and only after separate authorization:
1. Bind source/lane, exact historical candidate(s) and dates or supported read method, expected counts/IDs, sampling strata, seeds/selection/denominators, allowed fields, transport/resource limits, purpose/privacy, independent reviewer and explicit stop rules. Do not fetch new data here. C1a.2/3 are historical Git metadata only; C1c actual-byte gates remain HOLD. No sample size/byte allowance/TTL asserted or authorized yet.
2. Count selected/attempted/successful/failed scopes, declared/returned pages and source IDs, unique identities, exact duplicates, conflicting same-key values and rejected rows independently. For each expected field report assessed rows, absent, explicit null, blank, wrong type, valid normalized and non-assessable; mutually exclusive categories must reconcile to assessed denominator. No imputed values. Distinguish invalid source and projection omissions. Count history/source UTC gaps separately from no-change observations.
3. For dates report parse and confirmed semantics separately; for polygons count valid CRS, null geometry, invalid/unsupported geometry, successful transformed and excluded (with denominators); compare exact archive/GeoJSON identities only under comparable scope. Don't infer position for diary records or execution dates for either product. Report unknown when no qualified rows.
4. For semantic eligibility use independent sampled labels, confusion counts, review rate, unknown/abstentions, disagreements and denominators; freeze thresholds before inference. No real sample or independent reviewer obtained here; no claim that D2.4 development scores generalize. Report aggregate quality only, never raw personal data or identifying examples in PR.
5. For initial sample, 100% of rows admitted to a **specific** candidate surface must satisfy that surface's identity/coverage/provenance/field-eligibility requirements; zero unresolved conflicts, zero restricted customer fields, zero initial or incomplete-run alerts. Separately report coverage/rejection rates and exclusions rather than presenting qualified subset as full inventory. Any unknown essential gate retains HOLD. Rates/acceptance for candidate category quality, freshness and scale must be independently set before the sample; this document does not supply release numerical thresholds or a source SLA.

Historical denominators are deliberately bound to Git metadata: diary 20 success outputs/60 entries/60 distinct blobs/702,678,205 unique metadata bytes, Dec 15 gap and Dec 16 failed diagnostic; Life2Taiga 27/81/79/10,140,964, Dec 1/14 gaps. Not current record counts, actual private custody or billed storage. At P1b freshness limit null, present coverage/availability/field population/custody unknown and all raw/real/customer/notification flags false.

## Next work

- **D2.5**: predeclare a new untouched synthetic evaluation and independent review, keep quality HOLD if independent review unavailable. No provider requests.
- **P1c-preflight**: work-desk documentary preparation may set sampling plan and evidence checklist, but actual sample requires separate scoped owner approval plus C1c custody/method/privacy/rights and bounded transport; do not activate. Life2Taiga layer terms separately unresolved.
- **D1.4**: conditional durable non-destructive compaction, anchors and hard bounds; no real migration. P1d release and DERIVATIVE-C/RELEASE-D remain HOLD; no source/data overview status change from this documentary work.

12 new offline unit methods PASS, 160 prior local regression methods PASS (84 diary, 69 observation, 7 action leads), total 172/172 and compileall PASS. No CI/workflow selection change or hosted acceptance claim.
