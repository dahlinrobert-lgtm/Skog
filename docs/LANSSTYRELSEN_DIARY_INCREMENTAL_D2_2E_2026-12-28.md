# D2.2e — diary-only supported method, rights and current workflow census

2026-12-28 (Europe/Stockholm). Reviewed main `e7d2a9633b67670eca5b18ebccb7a9dcda28ff73`, #2563 verified merged. **Documentary review PASS, acquisition/method/privacy/production HOLD.** Owner diary-first; Life2Taiga stays paused. No new source or authority contact, no original mail read, no new legal opinion, no real payloads or source logs, workflow dispatch/pause, data PR merge or customer release.

## 1. Existing evidence and decision

| Evidence at reviewed main | What the existing record supports | What it does not establish |
|---|---|---|
| [7 Dec diary clarification](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md), previously verified against owner mail | Publicly displayed information, ordinary restrained human access, local saving/comparison, no special contractual reuse terms reported even for commercial reuse | New unattended-automation approval, request/rate thresholds, data export/API, historical reach, SLA, privacy/legal basis, attachments, raw customer display |
| [21 Dec collection policy](LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md) | Proposed limited two-phase method, stop on blocked/rate-limit/server error, preserve historic evidence | Operating permission or implemented common stop/lease |
| [Older per-record assessment](source-rights-reviews/2026-11-02-lansstyrelsen-kungjort.md) and [rights matrix](rights-and-restrictions-matrix.md) | Distinguish metadata, original decisions, text and third-party attachments; conditional treatment | Blanket CC0 licence for all diary material |
| [Source registry](../data-platform/config/sources.yml), `lansstyrelsen.public_diary`, Git `0d9135d808f518a96d06c910eeae01b91a3beabb` | Development, history/access partial, conditional per record, customer display pending; target 1.5 optional/planned | `web_search_or_api` is a registry label, not evidence of supported API. JSON/HTML/PDF format labels do not establish an export service. No change of product roadmap or register status here. |
| [P1b fields](LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_QUALITY_P1B_2026-12-27.md) | 51 diary field-path occurrences across 3 views, 17 internal/21 restricted/13 candidate derivation; 10 proposed minimal customer fields | Actual population, privacy clearance, geolocation, customer raw fields, approval |

The November geodata commercial review concerns other distinct products, not a diary export licence. The 7 Dec clarification is the strongest diary-specific evidence found in this scoped repository review; retain its positive statement, do not widen it beyond publicly displayed metadata. Original correspondence is not re-read now, no assertion about newer correspondence or an exhaustive search of all provider material. No need to ask the same reuse question again as a prerequisite to this documentary review. Method and privacy gates remain separate. R-01 and R-05 remain open controls in the project risk register; no new conclusion of legal compliance.

## 2. Current route census (static configuration and separate enablement metadata)

[Fixed JSON census](LANSSTYRELSEN_DIARY_WORKFLOW_CENSUS_D2_2E_V1.json): 20 filename matches from the pinned 301-entry workflow directory, all 20 exact YAML Git blobs matched, plus 20 individual read-only GitHub workflow metadata observations on 28 Dec: all returned state `active`. This is not a census of every indirect invocation in the repository or outside it; state active means enabled at GitHub workflow level, not that any schedule ran, source access succeeded or that access is permitted. Scheduled-run-list metadata endpoint refused by connector; recent execution/request totals not established, recorded null. No run logs/raw artifacts read, no polling or task scheduling.

14 direct diary acquisition routes, all manual-dispatch capable; 2 have schedule, 3 push triggers, 2 PR validation paths. Six direct routes declare concurrency (two shared archive group outside PR, four other individual groups); eight lack explicit job/workflow group in reviewed YAML. No common hard wire limit, shared lease or authority gate. Date/time below UTC per YAML. All filename links are relative to the reviewed repository.

| Direct diary route | Configured acquisition trigger and scope | Group / job timeout |
|---|---|---|
| [diary-search](../.github/workflows/lansstyrelsen-diary-search.yml) | 04:17 daily, main path-push, manual; all counties default schedule/push; two phrases; PR validation excludes collection | archive / 30 min |
| [case-handling-history](../.github/workflows/lansstyrelsen-case-handling-history.yml) | 05:43 daily; manual restore-only default true, otherwise 50 case fallback, limit 0 all eligible; details/handling metadata | own / 45 min |
| [monthly-snapshots](../.github/workflows/lansstyrelsen-monthly-snapshots.yml) | manual month/phrase, 1–2 northern counties, A/B; PR validation excludes collection | archive / 90 min |
| [national-diary-discovery](../.github/workflows/lansstyrelsen-national-diary-discovery.yml) | manual 3-county group or isolated Blekinge, month/phrase or day-only; diagnostics only | own / 90 min |
| [action-discovery](../.github/workflows/lansstyrelsen-action-discovery.yml) | manual A/B, northern counties, unbounded-by-date title phrases | own / 35 min |
| [unbounded-diagnostics](../.github/workflows/lansstyrelsen-unbounded-diagnostics.yml) | manual Blekinge two title phrases without date filters | own / 45 min |
| [nature-action-discovery](../.github/workflows/lansstyrelsen-nature-action-discovery.yml) | manual national six phrases per selected nature category, no date filter | none / 90 min |
| [diary-all-county-validation](../.github/workflows/lansstyrelsen-diary-all-county-validation.yml) | manual or matching push paths, actual all-county browser search, default vattenverksamhet | none / 60 min |
| [diary-form-debug](../.github/workflows/lansstyrelsen-diary-form-debug.yml) | manual or matching push paths, live form GET inspector; push input behavior not exercised | none / 10 min |
| [diary-form-probe](../.github/workflows/lansstyrelsen-diary-form-probe.yml) | manual live form navigation, no search assertion | none / 10 min |
| [diary-probe](../.github/workflows/lansstyrelsen-diary-probe.yml) | manual live form GET inspector | none / 10 min |
| [case-detail-probe](../.github/workflows/lansstyrelsen-case-detail-probe.yml) | manual case pages, default 12; diagnostic body text may be present | none / 15 min |
| [date-filter-probe](../.github/workflows/lansstyrelsen-date-filter-probe.yml) | manual registration-filter diagnostics | none / 15 min |
| [monthly-partition-probe](../.github/workflows/lansstyrelsen-monthly-partition-probe.yml) | manual registration partitions/pagination diagnostics | none / 25 min |

Setting a job timeout, a case cap or a county/phrase count is not limiting real HTTP requests. Separate code `search_lansstyrelsen_diary.py` uses requests.Session GET + public form POST; not identified as a direct execution entry point in these YAMLs, not an authorized API or fallback. Existing browser retries navigation/pager issues; case collector retries 429/selected 5xx (up to three attempts). Neither conforms to the stricter proposed fail-closed D2.2d gate. Don't alter or run any of the paths. The current policy/implementation mismatch is a finding, not a claim that specific runs violated terms. Owner decision on existing scheduled (2) and push-triggered (3, one overlapping) acquisition paths should be prioritized; no automatic continuation endorsement, increase, pause, deletion or schedule modification.

Six other matched workflows: local processing/audit `diary-history-audit`, `lansstyrelsen-diary-geocoding-pilot`, `lansstyrelsen-diary-protected-area-match-tests`, `lansstyrelsen-burn-event-timeline` (uses existing diary and Life2Taiga material, not direct diary fetch); `lansstyrelsen-diary-geocoding-integration` downloads Naturvårdsverket protected-area polygons and builds map projection; `lansstyrelsen-geodatakatalog-probe` queries distinct catalogue/protected-tree metadata, including on matching PRs. These are separate source/derivative risks, not diary query/lease accounting. No Life2Taiga work here. Existing data PRs #1073/#466/#947/#949 and historical policy #1072 remain untouched.

## 3. Existing keywords (configuration versus actual historical use)

- Ordinary daily configured two phrases: **naturvårdsbränning**, **vattenverksamhet**. Historical D2.2 documents their use and earlier interval scope; 42 county/phrase combinations for 21 counties × 2, not request counts.
- A/B monthly, northern action and national group defaults: A = skogsbilväg, vägbyggnad, ledningsdragning, schaktning, utfyllnad, massupplag; B = vattenverksamhet, markavvattning, dikesrensning, trumma, våtmarksanläggning, omgrävning av vattendrag.
- Separate manual nature discovery configured categories (each six phrases): wetlands = våtmarksrestaurering, återvätning, dikespluggning, hydrologisk restaurering, igenläggning av diken, våtmarksanläggning; forest = naturvårdande skötsel, frihuggning, veteranisering, skapande av död ved, restaurering lövskog, skötselåtgärder skog; watercourses = biotopvård, vattendragsrestaurering, flottledsåterställning, utrivning vandringshinder, fiskväg, lekbotten; meadows/pastures = ängsrestaurering, betesrestaurering, naturbetesmark, slåtter, hamling, restaurering betesmark.
- These are exact configured phrases, not proof all ran, worked or are approved; don't add any source phrases. D2.5 frozen evaluation remains unscored pending independent reviewer.

## 4. Candidate method decision and minimization

| Candidate | Expected advantage (hypothesis, not measured) | Gate |
|---|---|---|
| Documented official machine-readable metadata export/change feed | Potentially less search overhead and better scope, explicit identifiers | Preferred if exists and accepted; none verified in reviewed repository. Ask for supported mechanism, not guessed endpoints. |
| Explicitly accepted restricted phrase + registration period export/search | Minimize unrelated records relative to broad date-only | Existing month+phrase code is technically plausible, but automation terms, boundary and consistency unknown. Conditional only. |
| Date-only registration slice | Fewer phrase combinations, offline classification | May collect unrelated personal metadata; no verified resource saving, not modified-since; keep disabled for new use pending minimization and method review. |
| Full historical unbounded browser search/details | Could discover old matches | More uncertain scope/load and disclosure, no default expansion, HOLD. |
| Existing historical state only | Offline quality and storage study needs no new diary access | Separate P1c identity/custody and content/privacy grant; prior B after Life2Taiga A not bypassed. |

From P1b use only minimized candidate fields needed for purpose: scoped authority/case ID, original source-date label and observation timestamp, reviewed derived category, verified coarse geography if present, provenance/coverage and uncertainty. Raw title may contain personal data; use restricted internal lane only after purpose/legal basis, assess linkage/retention/access and source corrections; exclude names, parties, contact details, unneeded free text, document body, attachments, exact map pin/property and full-text index from proposed first customer lane. No customer fields yet approved; no inference of completed action from title or inferred location from municipality. Preserve admitted history; handle legal correction/retention separately, never infer deletion from absence. No first-baseline historical alerts. Storage delta is orthogonal to source acquisition and cannot recover unobserved changes.

## 5. Precise unresolved questions and proposed owner sequence

If existing documented source reply or supported method cannot answer the following, seek a separate owner decision before a short follow-up in the existing diary thread (not Life2Taiga and not another general commercial-reuse inquiry). No draft/send or contact in this PR.

1. Is there an official machine-readable metadata-only export, subscription or explicitly permitted collection method for a small nature-oriented search scope, including a supported way to retrieve incremental changes and periodic reconciliation?
2. Which fields and county/registration scopes can be requested, what do In/Upp-datum, ordering, stable identity, date inclusivity, correction/removal and version/current-state semantics actually mean? Are pagination and consistent snapshot/fences supported?
3. If an automated method is accepted, which access conditions, request/byte/time limits, cadence, concurrency, retry/stop and notice procedure are required? No numerical real budget proposed until a supported method is known.
4. Is there a minimized output excluding unrelated records, names/free text and documents/attachments? Identify appropriate responsible contact if privacy/retention/redistribution treatment needs separate review. Do not equate method approval with legal basis/customer display.

Owner priority choice: (a) review current 2 scheduled and 3 push acquisition triggers and decide a separately reviewed guarded pause/continued configuration disposition before any workflow modification; (b) separately approve a bounded evidence search for existing diary correspondence/official method documentation, then only if still unanswered approve a short method-focused inquiry; (c) no new provider call until D2.2f route qualification and exact finite grant. This step does not make owner decisions, change cron, cancel jobs or imply existing workflows are permitted. Current route state not fresh data availability. Offline D2.5b1 reviewer preparation and diary-only P1c documentary redesign may proceed while method decision pending. D2.2f conditional; actual source/production/release HOLD.

## Verification

Three main docs read, #2563 verified merged, 20 YAML blob IDs matched directory listing and 20 workflow state observations. JSON uniqueness, route class counts, trigger/group/timeout and status fields checked against retrieved YAML metadata, all unknown actual request/execution values and authority flags retained. Repository-only documentary assessment; no executable code changed, no new runtime tests needed or claimed. Historical run observations from D2.2, not freshly replayed. Source/data overview unchanged because no confirmed source data/architecture change. Central handover to be updated additively after newer overlapping PR #2562 is terminal and fresh main preflight; 23 older PR path sets reviewed, nine central REVIEW. No auto-merge.
