# Sentinel – design för oberoende referensdata och negativa kontroller

**Datum:** 2026-12-09  
**Status:** metoddesign och källinventering; ingen referensinsamling eller prestandavalidering genomförd.  
**Utgångspunkt:** main commit `3e0ee41723acba98ceb25d4fb6f6a0827dc25c9d`; Sentinel audit #9, artifact 16274966098.

## 1. Syfte och beslutspunkt

Ta fram en spårbar referenskohort som kan användas för senare, oberoende utvärdering av Sentinel-baserad skogsförändringsdetektion. Den befintliga kohorten med 1 631 poster är en kandidat-inventering, inte facit. Audit #9 rapporterar 1 565 `weak_satellite_derived_label`, 64 `source_unspecified`, 2 `potential_non_satellite_source_unverified`, 0 verifierade oberoende referensposter och 0 negativa kontroller.

Detta dokument definierar källhierarki, urvalsprinciper, etiketter, kontrollområden och spärrar. Det godkänner inte raster-/assetåtkomst, extern datainsamling, arkivändring, Azure-write, kundpublicering eller modellutvärdering.

## 2. Källinventering och evidensvärdering

### 2.1 Skogsstyrelsens utförda avverkningar – kandidatram, inte oberoende facit

Skogsstyrelsens produktbeskrivning anger att lagret bygger på skillnadsanalys i satellitbilder. Sedan 2022 sker detekteringen helt automatiskt; tidigare granskades en del manuellt. Produkten ska ses som vägledande, inte användas direkt för utvärdering eller statistik. Den kan missa oanmälda avverkningar och ytor under 0,5 ha. Fälten `Avvdatum`, `Kalladatum`, `Forebild` och `Efterbild` ger användbar proveniens men gör inte etiketten oberoende av satellitmetoden.

**Beslut:** använd lagret för att hitta kandidater och skapa urvalsram, men inte som positivt facit för Sentinel-prestanda. `Avvdatum` ska bevaras som rapporterat datum och får inte omtolkas till exakt förändringsstart.

Källa: [Utförda avverkningar – produktbeskrivning, 2026-01-13](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf).

### 2.2 Lantmäteriets flygbilder och ortofoton – primär kandidat för oberoende bildgranskning

Lantmäteriet anger att flygbilder över skogsmark normalt uppdateras vart fjärde till vart sjätte år och att pixelstorleken i landsbygd/skog är cirka 37 cm. Det är en annan sensortyp och insamlingskedja än Sentinel-2 och kan därför stödja oberoende visuell bedömning av tydliga avverkningar. Men tidsintervallet mellan flygningar är ofta för långt för ett exakt händelsedatum. Flygbildens faktiska fotograferingsdatum, inte ortofotots publiceringsdatum eller referensår, måste registreras.

Historiska ortofoton är inte automatiskt lämpliga för händelser 2015–2026. GeoLex visar vilka historiska flygbilder som finns och hur bildmetadata identifieras. Tillgång, beställning, API-behörighet och rättigheter ska kontrolleras för den specifika bildprodukten och användningen innan material hämtas eller lagras.

**Beslut:** prioritera ett litet piloturval där det finns två oberoende flygbilds-/ortofototillfällen som tydligt ramar in förändringen. Använd dem för referensetikett och ett intervall `last_unchanged_date`–`first_changed_date`, inte ett påhittat exakt datum.

Källor:
- [Lantmäteriet – Flygfotografering i Sverige](https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsorjningsprogram/flygfotografering-i-sverige/)
- [Lantmäteriet – GeoLex: hitta flygbilder och ortofoton](https://www.lantmateriet.se/geolextips)
- [Lantmäteriet – Historiska ortofoton, produktbeskrivning](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/flyg--och-satellitbilder/e_hist_ortofoto.pdf)

### 2.3 SLU Riksskogstaxeringen – fältbaserad oberoende komplettering, åtkomst ej klarlagd

Skogsstyrelsens kvalitetsdeklaration för avverkningsstatistiken beskriver Riksskogstaxeringens avverkningsstatistik som baserad på fältinventering och redovisar en separat kvalitetsdeklaration. SLU erbjuder forskningsstöd och har en särskild policy för datatillgång samt icke-spridningsavtal. Detta är potentiellt den starkaste oberoende fältbaserade kontrollen, men tillgängliga publika källor fastställer inte att georefererade enskilda observationer, exakta händelsedatum eller polygoner kan lämnas ut för denna användning.

**Beslut:** kontakta SLU och utred om lämpliga fältobservationer kan användas i ett godkänt forsknings-/valideringsupplägg. Innan skriftligt klartecken och dokumenterad åtkomst finns ska Riksskogstaxeringen inte räknas som tillgänglig objektvis referensdata. Aggregerad statistik kan endast användas som rimlighetskontroll på populationsnivå, inte som pixel-/polygonfacit.

Källor:
- [Skogsstyrelsen – Kvalitetsdeklaration Avverkning JO0312 (2025)](https://skogstyrelsen.se/globalassets/statistik/kvalitetsdeklarationer/2025-kvalitetsdeklaration-avverkning.pdf)
- [SLU – Forskningsstöd för Riksskogstaxeringens data](https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/forskningsstod/)

### 2.4 Källor som inte får användas som oberoende facit

- Sentinel-1/2-bildpar, `Forebild`/`Efterbild` eller andra etiketter som härletts från samma Sentinel-bildmaterial som modellen utvärderas mot.
- Skogsstyrelsens utförda-avverkningar som positiv facitkälla, eftersom produktens detektion bygger på satellitbildsskillnader.
- Avverkningsanmälan eller samrådsärende som bevis för att avverkning faktiskt genomförts.
- Frånvaro av en post i ett senare snapshot som negativ etikett.
- Skogliga grunddata/andra fjärranalysmodeller som ensam referens; de är modellerade kunskapsunderlag, inte fältverifierade observationer.

## 3. Föreslagen referensmodell

Varje referenshändelse ska vara en separat, versionsbar post och minst innehålla:

| Fält | Betydelse |
|---|---|
| `reference_id` | Stabilt internt ID, aldrig källans OBJECTID som enda identitet |
| `reference_class` | `positive_harvest`, `negative_stable`, `other_change`, `indeterminate` |
| `source_provider` / `source_product` | Producent och exakt produkt/lager |
| `source_version` / `source_observed_at` | Version och hämt-/observationsdatum |
| `source_acquisition_dates` | Faktiska bild-/fältobservationsdatum |
| `geometry_source` / `geometry_sha256` | Geometriproveniens och kontrollhash |
| `event_start_earliest` / `event_start_latest` | Tidsintervall, null om ej möjligt att fastställa |
| `spatial_confidence` | Bedömd geometri-/gränssäkerhet |
| `temporal_confidence` | Bedömd tidsmässig säkerhet |
| `review_method` | Fältobservation, oberoende flygbildsgranskning eller annan metod |
| `reviewer_count` / `adjudication_status` | En/två granskare och eventuell oenighetslösning |
| `evidence_uri` / `rights_status` | Åtkomstskyddad evidensreferens och rättighetsstatus |
| `exclusion_reason` | Varför posten inte får ingå i utvärderingsmängden |

Originalgeometrier, källidentifierare och ursprungliga datum bevaras. Härledda/reparerade geometrier lagras separat och får aldrig ersätta källgeometrin.

### Etikettregler

- `positive_harvest`: avverkning visuellt/fältmässigt styrkt av en källa oberoende av Sentinel-modellen, med avgränsning och tidsintervall dokumenterade.
- `negative_stable`: samma yta observerad vid tillräckligt nära och jämförbara oberoende observationstillfällen utan synlig avverkning eller relevant förändring under utvärderingsfönstret.
- `other_change`: annan förändring (t.ex. brand, storm, väg, exploatering) som inte ska räknas som avverkning.
- `indeterminate`: moln, skugga, snö, otillräcklig upplösning, osäker tid/geometri eller oenighet. Denna klass exkluderas från binär prestandaberäkning men redovisas separat.

En positiv etikett kräver minst en direkt oberoende evidenskälla. En negativ etikett kräver positiv evidens för stabilitet; den får aldrig sättas enbart därför att ingen avverkningspost hittades.

## 4. Negativa kontrollområden

Negativa kontroller ska väljas oberoende av modellens prediktioner och helst före granskning av Sentinel-resultatet.

1. Skapa urvalsram av skogsmark i samma geografiska och tidsmässiga population som positiva kandidater.
2. Exkludera kända positiva referenshändelser, men använd inte enbart frånvaro i Skogsstyrelsens avverkningslager som bevis för stabilitet.
3. Dra slumpmässiga kontrollpolygoner/ytor i stratifierade block: kommun/region, skogstyp, storleksklass, topografi, säsong och observations-/molnförhållanden.
4. Matcha kontroller mot positiva händelser på relevanta förhållanden utan att välja dem efter modellscore.
5. Granska oberoende flygbilder/fältunderlag före och efter samma utvärderingsfönster. Om jämförbara datum saknas blir kontrollen `indeterminate`, inte negativ.
6. Lägg till separata `other_change`-kontroller för brand, stormfällning, hyggesliknande markberedning, avverkning intill väg och annan störning när dessa kan styrkas oberoende.
7. Bevara urvalsseed, urvalsramens version/hash, strata, urvalssannolikhet och skäl till bortfall. Redovisa kontrollurvalets täckning och exkluderingar.

Kontroller bör vara geografiskt separerade från positiva tränings-/kalibreringsområden så att samma händelse, närliggande polygon eller samma flygbilds-/acquisition-grupp inte läcker mellan utveckling och slutlig utvärdering.

## 5. Förslag till pilot och acceptanskriterier

### Pilotomfattning

- Börja med 20–30 positiva kandidater och lika många potentiella kontroller i ett begränsat område där oberoende flygbilder faktiskt finns.
- Fördela kandidater över flera år, storlekar, skogstyper och säsonger. Undvik att alla kommer från samma Sentinel-acquisition eller samma källa.
- Två oberoende granskare bedömer materialet utan att se Sentinel-modellens utfall. Oenighet går till adjudikering; kvarstående osäkerhet blir `indeterminate`.
- Dokumentera tillgänglighet, faktiska bilddatum, tidsintervall, geometri och rättigheter innan piloturvalet låses.

Pilotstorleken är ett metodtest, inte ett statistiskt tillräckligt prestandaurval.

### Godkännandekriterier innan utvärderingskohort

- Källan är oberoende av Sentinel-modellens input/etikettkedja.
- Produktidentitet, datum, proveniens och användningsrättigheter är verifierade.
- Positiva händelser har granskningsbar förändring och användbar geometri.
- Negativa kontroller har observerad stabilitet över definierat tidsfönster.
- Tidsintervall och rumslig osäkerhet är uttryckliga; inga saknade datum fylls med schabloner.
- Granskarnas blindning och adjudikering är dokumenterade.
- Dubbletter och överlappande händelser/acquisitions är grupperade så att oberoende stickprov inte överskattas.
- Utvecklings-/kalibreringsmängd och låst testmängd separeras geografiskt och tidsmässigt.
- Samtliga exkluderingar och `indeterminate`-poster redovisas.

## 6. Spärrar och säkerhet

- Befintlig audit #9 och originalarkiv är oförändrade.
- Den nuvarande byggaren fortsätter att vara read-only; ny referensdatahantering ska vara en separat modul och får inte skriva tillbaka till completed-harvest-arkivet.
- Ingen asset-/rasterhämtning, Lantmäteriet-beställning, extern tjänsteanropning, Azure-write eller kundpublicering ingår i denna design.
- Åtkomst till flygbilder eller SLU-data kräver separat verifiering av produktvillkor, konto/behörighet, lagring och användning.
- Modellprestanda, tröskelkalibrering och träningsdataurval är spärrade tills en oberoende referenskohort och negativa kontroller har godkänts.
- Teknisk åtkomst, lagringsrätt, bearbetningsrätt, kommersiell användning och kundvisning bedöms separat.

## 7. Nästa konkreta arbetssteg

1. Begär/fastställ tillgängliga flygbildsdatum och rättigheter för ett litet pilotområde via Lantmäteriets GeoLex/Geodatasupport; inga bilder hämtas innan villkoren är klara.
2. Kontakta SLU Riksskogstaxeringen om forskningsåtkomst, georeferering, tidsupplösning och spridningsbegränsningar för relevanta fältobservationer.
3. Välj pilotområde och 20–30 positiva kandidater från befintlig kandidatram; dra kontroller separat och blindat.
4. Implementera därefter ett separat referensregister, valideringsschema och syntetiska tester. Börja inte med att ändra befintlig Sentinel-modell eller audit #9.

## 8. Externa källor

- Skogsstyrelsen, *Utförda avverkningar – produktbeskrivning*, 2026-01-13: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf
- Lantmäteriet, *Flygfotografering i Sverige*: https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsjningsprogram/flygfotografering-i-sverige/
- Lantmäteriet, *GeoLex*: https://www.lantmateriet.se/geolextips
- Lantmäteriet, *Historiska ortofoton – produktbeskrivning*: https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/flyg--och-satellitbilder/e_hist_ortofoto.pdf
- Skogsstyrelsen, *Kvalitetsdeklaration Avverkning JO0312*: https://skogstyrelsen.se/globalassets/statistik/kvalitetsdeklarationer/2025-kvalitetsdeklaration-avverkning.pdf
- SLU, *Forskningsstöd för Riksskogstaxeringens data*: https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/forskningsstod/


## 9. Syntetisk etikettspärr – 2026-12-17

A separate standard-library fixture-only contract (scripts/sentinel_reference_eligibility.py) tests the four classes without changing the existing candidate builder, V2 replay or archives. It accepts only synthetic confirmation, direct independent aerial/field source categories and explicit hypothetical gates for independence, product provenance, rights, actual acquisition dates, same area coverage, temporal adequacy, blinded selection/review and reviewer agreement. Negative stability requires before/after unchanged forest, observations bracketing the complete evaluation interval and separately attested stability across it; absence/no report is insufficient. Positive and other change require matching observed change and a wholly contained interval; this intentionally conservative pilot assumption is not a final temporal criterion. Indeterminate and disagreement cannot be promoted. Invalid enums, dates and non-boolean gates fail closed. No adjudication override in this fixture; disagreements remain indeterminate. The contract does not verify physical evidence or rights, implement the full register or evaluate models; all real-reference/model-evaluation authorization outputs are false. Ten standard-library test methods passed locally; PR CI pending. Next synthetic step: cohort-level duplicate/group/split leakage and denominator accounting. Actual source selection, rights, acquisition-date access and external requests remain separately gated.


## 10. Syntetisk kohortspärr – 2026-12-17

The fixture-only guard audits, rather than chooses, development/calibration/test assignment. Bounded input (1–1,000 rows, 1–16 spatial block IDs, 2–16 acquisition IDs) uses canonical hypothetical event/control-site IDs, evidence IDs, supplied spatial blocks and acquisition IDs in separate namespaces. Exact duplicate row identities are errors; connected components of shared keys are deterministic and transitive, including rejected/indeterminate bridge rows. Any component spanning splits is leakage. Additionally, strict chronological disjoint split-wide spans include evidence dates and evaluation windows; touching intervals are conservatively blocked. Calibration is optional for this fixture. A component contributes one candidate group only if entirely eligible, single-split and homogeneous class; otherwise abstain or report leakage. All row review reasons preserved; other-change groups remain separate and are not stable-negative or positive binary groups. Candidate binary test-group count is null on any cohort blocker (including absence of development/test or either binary class). The returned group count is not an estimate of effective sample size, accuracy, sensitivity or specificity. Real overlap/adjacency, acquisition lineage, canonical identities, population sampling and statistical independence are not established by provided keys. No real data or external I/O, no model evaluation; authorization flags remain false. 23 local test methods passed including ten existing. Next synthetic step: freeze candidate-frame identity, selection/strata provenance, split assignments and exclusion ledger against tampering before real source review or pilot authorization.


## 11. Syntetiskt versionslåst urval – 2026-12-17

The synthetic manifest freezes the whole candidate frame, version and canonical frame SHA256, per-row stratum, 64-bit nonnegative integer seed, explicit group quota for every populated split/stratum, deterministic SHA256 group ranks, inclusion/exclusion ledger, selected/excluded IDs and both full and selected audits. Entire frame audited before ranking: reject cross-split dependencies and temporal violations, including via excluded rows; groups must belong to one stratum. Whole groups ranked from seed/split/stratum/group ID rather than eligibility class/model result, and uncertain groups remain eligible for selection, not automatically for binary denominator. Selection quotas are supplied fixture policy rather than validated probabilistic sampling or an estimate of population representativeness. Canonical ASCII JSON bounded to 8 MiB; expected hash must come from separate trusted custody and exact rebuild from expected inputs must match. Golden synthetic fixture pin is stored in the tests. Pin does not establish signature, trusted time, custody or real preregistration; next synthetic stage is append-only lock/receipt and result binding with replay/substitution tests. Real evidence access, group/stratum construction and statistical design require separate review. 37 local test methods passed; PR CI pending. All real reference/model-evaluation/statistical-independence flags remain false, no source/pixel/production operations.


## 12. Syntetisk låsningshistorik och resultatbindning – 2026-12-17

A separate standard-library in-memory tuple ledger verifies each append against an independently retained current count/head checkpoint, with domain-specific genesis, typed entries, sequence/previous-hash checks and SHA256 receipt. Lock requires exact manifest verification/rebuild and unblocked selected audit, unique lock/run/manifest, and hypothetical model/protocol digests. Result binds the same registered fields and lock receipt plus bounded dummy payload hash; each lock allows a single result, IDs cannot be reused. Verifier checks latest trusted checkpoint and exact claimed payload. Tests cover replay, truncation, substitution, stale checkpoint, malformed fields, duplicate IDs, blocked selection, full 128-entry capacity and continued verification after later appends. 51 local test methods passed; PR CI pending. No model evaluation or real-world authorization; ordering within fixture history is not trusted chronology or proof the payload did not exist before lock. Digests do not verify actual model/protocol artifacts. The caller must protect the trusted checkpoint; alternate self-supplied checkpoints can validate alternate chains. No durable storage, external anchoring, authentication, CAS or crash recovery implemented. Next synthetic step: bounded local transactional persistence with compare-and-swap and crash/replay/concurrency tests; actual source/pilot approvals remain separate.


## 13. Syntetisk lokal transaktionslagring – 2026-12-17

A local SQLite fixture adapter persists only canonical typed lock/result metadata and count/head, retaining previous pure ledger validation. Explicit create-only initialization, no implicit DB creation on open, DELETE rollback journal, synchronous FULL, bounded writer busy timeout and BEGIN IMMEDIATE before expected-checkpoint comparison. Insert and conditional count/head update commit together; consistent read-only verification against caller-held checkpoint. Bounded entry count and serialized length before decoding; exact canonical bytes and chain semantics reverified. Tests exercise real spawned competing writers, busy timeout, exception rollback, process termination before/after commit, exact recovery against prior/predicted externally retained head, reopening/replay/mutation and retained receipts. 64 local test methods passed; PR CI pending. Local process interruption is not power-loss proof. DB path and directory trusted by assumption, not adversarial file/schema defense, signature, authenticated checkpoint or production custody. Store does not retain result payload or manifest bytes; verification uses externally supplied evidence. Next synthetic step: separate checkpoint custody/pending-intent recovery, no adoption of self-reported checkpoint; actual source/pilot approvals remain separate.


## 14. Syntetisk separat kontrollpunktsförvaring – 2026-12-17

The fixture maintains separate trusted-local custody and primary SQLite files. An explicit create-only genesis anchor stores confirmed count/head, completed intent chain and at most one pending intent (prior/predicted successor, kind and unique ID). Preparation audits expected primary chain using existing synthetic transition before persisting pending; apply recomputes and compares the successor, serializes cooperative callers under custody reservation, commits the primary and then atomically confirms custody. Reconciliation checks only prior or prepared successor; prior stays pending for exact retry, valid prepared successor confirms, arbitrary alternate or corrupt primary fails closed. Reads of confirmed history fail while pending; lost lock receipt may be reconstructed once confirmed. CI suite expanded with 14 new methods, 78 passed locally, including real process exits on both boundaries and independent competing preparers. Neither distributed atomic commit nor externally authenticated custody or rollback defense if custody is replaced itself; private local directories and cooperating writers assumed. No trusted clock, power-loss proof, real model authorization or data access. Next: bounded public metadata/rights feasibility for candidate aerial/orthophoto products, no actual imagery/asset requests or orders without separate approval.


### 2026-12-17 – Sentinel independent orthophoto public-source feasibility

PR [#1643](https://github.com/dahlinrobert-lgtm/Skog/pull/1643) merged at `56e65c14d82ed67cfca1ed78e70d76c6f8d2c19c`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50157884099), job 154672568487, verified log 78/78 OK, customer UI and snapshot checks succeeded. [Public-source feasibility review](SENTINEL_ORTHOPHOTO_SOURCE_FEASIBILITY_2026-12-17.md): Ortofoto Nedladdning is preferred candidate, public STAC/COG listing fee-free, but the currently linked personal-data terms (v1.2, 2026-12-04) apply CC BY 4.0 with additional duties, not CC0; older indexed product documentation and fee PDF disagree with base listing on legal review. Actual account permission, applicable terms/review, lawful processing, storage/transfer and derivative/customer rights not verified. Product cadence is not event-specific date evidence; actual per-area acquisition/seam coverage, collection IDs and field semantics unverified. Reserve Flygbilder is a distinct paid product. Proposed metadata-only coverage feasibility <=5 potential positives + <=5 potential controls in one small coastal Norrbotten study area (Luleå/Boden suggested, not selected). No new order, actual catalogue query, asset request, installation, real evaluation, Azure, production or publication. Next: confirm exact product/account rights and legal-review status (or separately approved provider inquiry); then separately authorize bounded capability metadata probe, no imagery or actual AOI search. Original reference inventory zero verified references/negative controls; synthetic custody does not certify external custody. F03/F04, Expat/native HOLD, Norrbotten topology, national reference and 3,747 Satmosaik QA unchanged.


### 2026-12-17 – Geotorget account listing restored; vector entitlement is distinct

PR [#1648](https://github.com/dahlinrobert-lgtm/Skog/pull/1648) merged at `f4a11e04739f057e9d6d97f70ea18a15f79c0dc7`; [customer UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50161936609) successful. Operator reports account listing restored and provides a screenshot showing Belägenhetsadress Nedladdning, vektor; Fastighetsindelning Nedladdning, vektor; Geotorget; Geotorget Nedladdning; Kommun, Län och Rike Nedladdning; Ortnamn Nedladdning, vektor. The listed endpoints are STAC vector and Geotorget download; supplied documentation URL is `https://api.lantmateriet.se/stac-vektor/v1/api.html`. Neither Ortofoto Nedladdning nor STAC image endpoint appears in the supplied listing. This is operator-provided evidence, not an authenticated API probe or proof that no additional entitlement can exist. Do not equate STAC vector permission with Ortofoto Nedladdning / `https://api.lantmateriet.se/stac-bild/v1`. Existing public image-root reachability remains verified; product/account entitlement and applicable rights/review HOLD until specific confirmation. No account identifiers, credentials or screenshot stored in repository; no application, order, asset request or new live source call undertaken. Preserve earlier source status and defer orthophoto-specific real work.


### 2026-12-17 – Synthetic source-neutral blind review and two-vote reconciliation

Added [blind-review fixture](../scripts/sentinel_reference_blind_review.py) and [tests](../tests/test_sentinel_reference_blind_review.py) to the existing PR-only contract CI. Packet exact-schema canonical JSON contains only opaque fixture ID, source category, same-area and two distinct evidence digests, before/after acquisition dates and evaluation window; no expected class, candidate ID, split, or model prediction. External trusted packet pin plus exact rebuild required; two separately supplied distinct assigned reviewer IDs, votes bound to exact packet SHA-256, strict observation enums/booleans and no contradictory asserted stability. Incomplete review remains pending/indeterminate; any vote disagreement remains indeterminate without override. Agreement derives class from observations (not a requested class) and passes the existing source, time-window, stability and explicit hypothetical custodian gates through eligibility; unsupported or uncertain rows abstain. Deterministic receipt binds sorted reviewer assignment, vote digest, custodian gate digest, exact packet pin and outcome; all real-reference and model-authorization flags false. This proves only synthetic schema/reconciliation and not true reviewer identity, actual blind access separation, evidence bytes or independence, signatures, trustworthy time, durable vote submission or external custody. The caller must retain expected reviewer assignment and packet pin separately. 78 baseline + 13 new Python 3.12 standard-library tests passed locally (91 total); hosted PR CI pending. No new packages, real data, model run, Azure or production changes. Next after CI: synthetic frozen selected-row to opaque packet mapping and blind batch completeness/receipt binding, retaining failures/abstentions and preventing packet substitution, duplicate packet mapping, cross-row vote submission or exclusion after observing model outputs; no actual label or evaluation before source approval. Real reference inventory remains zero verified references/negative controls. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and geographic QA of 3,747 Satmosaik records unchanged.


### 2026-12-17 – Synthetic frozen private blind-batch mapping and completeness receipts

PR [#1649](https://github.com/dahlinrobert-lgtm/Skog/pull/1649) merged at `71fa8c68150afcbfd21ab0b8bec920def0f59a5d`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50162863438), job 154690214651, verified log 91/91 OK; customer UI and snapshot checks also succeeded. Added [synthetic blind-batch fixture](../scripts/sentinel_reference_blind_batch.py), [tests](../tests/test_sentinel_reference_blind_batch.py) and expanded existing PR-only contract CI. Exact selection manifest pin and full deterministic rebuild required; private batch plan accounts for every selected row exactly once, with opaque packet identity unique within batch or explicit bounded unavailable reason. Reject excluded/unknown/duplicate rows, duplicate packet IDs, and mismatch of frozen source category/acquisition dates/evaluation window. Private plan binds packet bytes/digest, assigned roster and custodian-gates digest; packet projection remains the prior blind schema (no row ID, expected class, split or model score). Do not expose private plan/receipts to reviewers. Caller-held independent plan pin, exact rebuild and prior two-vote reconciliation reject substituted packets, changed roster/gates, cross-packet vote, duplicates and unexpected submissions. Missing submission yields pending receipt; unavailable, partial, disagreement, agreed abstention and eligible fixture outcomes counted separately, all selected rows retained even when all unavailable; completion means two votes for every selected row, never label quality. Canonical batch receipt binds selection and plan digests, row receipts and status counts, exact receipt pin + deterministic rebuild from expected submissions. No model predictions, metrics, re-selection or changed candidate frame. 91 baseline + 15 new Python 3.12 standard-library tests passed locally (106 total); GitHub PR CI pending. Existing selected candidate labels are hypothetical frame assertions, not actual labels or result truth. No proof of geometry/evidence byte identity, reviewer independence, true access separation, authentication, trusted time, cross-batch global packet uniqueness, durable vote history, anti-rollback or external custody; trusted fixture caller supplies and retains expected inputs and pins. Each reconciliation is a snapshot, not immutable vote ingestion; no promotion of observer-supplied pins. Next after CI: synthetic post-review dependency-group accounting on the exact frozen selected groups and verified batch receipt, retain all missing/abstaining/disagreeing members, suppress binary candidate denominator on unresolved/leaking/mixed groups as appropriate; no performance evaluation or source substitution. Ortofoto-specific entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, model execution, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review frozen-group accounting and dependency guard

PR [#1650](https://github.com/dahlinrobert-lgtm/Skog/pull/1650) merged at `0c653c2ee823c74fc360a9d5766ef1a9f33bc310`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50164122164), job 154694651257, verified log 106/106 OK; customer UI and snapshot checks also succeeded. Added [post-review group fixture](../scripts/sentinel_reference_post_review.py), [tests](../tests/test_sentinel_reference_post_review.py) and expanded existing PR-only contract CI. Requires separately held exact selection, batch plan and blind-batch receipt pins and deterministic rebuild from expected inputs/votes. Retains the exact previously selected dependency groups (whole groups, all row memberships and split/stratum) and accounts for every selected row status; excluded rows cannot enter. Post-review eligible class is from actual fixture vote reconciliation, not the pre-review hypothetical candidate label. One homogeneous fully eligible group counts at most once; other_change counted separately, any unavailable/pending/disagreement/abstention member blocks whole group, mixed eligible classes block whole group. Compare supplied area digest and evidence digest occurrences across distinct frozen groups, including before/after evidence roles and pending/abstaining packets, area and evidence namespaces separate. Shared digest within an already frozen group allowed; new cross-group conflict blocks affected groups and global candidate denominator, report cross-split conflicts explicitly; never merge, split, replace or rerank selected groups after review. Conservative synthetic policy suppresses binary test candidate-group count on any unresolved/mixed/conflicting selected group in any split, missing development/test or missing positive/negative test group; per-partition counts remain descriptive, no statistical sample-size or accuracy assertion. Deterministic private report binds exact selection/plan/batch receipt digests and per-group status counts/membership; independent report pin and exact rebuild verifier. 106 baseline + 14 new Python 3.12 standard-library tests passed locally (120 total); GitHub PR CI pending. Supplied hash equality is not verified physical evidence or geometry, overlap detection, statistical independence, real reviewer identity, cryptographic signature, trusted chronology or anti-rollback. No model metrics, predictions or execution. Next after CI: synthetic pre-evaluation intent binding to a separately retained exact post-review report/receipt and eligible group list, fail closed for blocked report, no actual evaluation or production custody and no claim that pre-review prototype ledger alone authorizes execution. Ortofoto entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review pre-evaluation intent commitment

PR [#1652](https://github.com/dahlinrobert-lgtm/Skog/pull/1652) merged at `30391b19e695dd63e0bd2337fbb57ebb887566cf`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50165171610), job 154698327297, verified log 120/120 OK; customer UI and snapshot checks also succeeded. Added [synthetic post-review intent](../scripts/sentinel_reference_evaluation_intent.py), [tests](../tests/test_sentinel_reference_evaluation_intent.py) and expanded existing PR-only contract CI. Full prior selection, plan, batch receipt and post-review report exact-pin/rebuild chain required from separately held expected inputs, no blocked report/group, no missing positive or negative test group. Canonical private intent binds bounded intent/run IDs, hypothetical model/protocol hashes, exact four upstream digests, all reviewed group IDs/split/stratum/class and row membership, and deterministic fixed scope of all binary test groups one per frozen group; other-change test groups remain separately accounted, development/calibration groups never included in binary test scope. No caller-chosen subgroup, candidate pre-review label, reranking or predictions. Independently retained intent SHA-256 plus byte-for-byte rebuild rejects changes to scope, IDs, model/protocol hashes, reviews/roster or upstream pins even when replacement artifacts are internally consistent but differ from original pinned intent. 120 baseline + 13 new Python 3.12 standard-library tests passed locally (133 total); GitHub PR CI pending. This is a private content commitment, not an actual model lock/authorization, signature, authenticated time or proof that intent predates predictions, actual model/protocol byte verification, one-use/replay protection, persistent ledger or external custody. Never give private class-labelled intent to a real model/reviewer. No integration with pre-review prototype ledger, no model execution or metrics. Next after CI: synthetic label-free scoped result claim and exact group completeness/substitution checks bound to this intent (only dummy fixture payloads, no accuracy or real model execution); separately consider authoritative one-use custody after source gates, not inferred from previous prototype. Ortofoto entitlement/terms HOLD, independently verified reference/negative-control inventory remains zero, F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic opaque result scope and exact dummy result binding

PR [#1654](https://github.com/dahlinrobert-lgtm/Skog/pull/1654) is merged; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50166118705), job 154701670360 log, verified 133/133 tests OK; customer UI and snapshot checks also succeeded. Added [scope/result fixture](../scripts/sentinel_reference_scoped_result.py), [tests](../tests/test_sentinel_reference_scoped_result.py), and expanded existing PR-only contract CI. Private projection rebuilds and independently pins the exact upstream intent chain. Domain-separated HMAC-SHA256 with a caller-held 32-byte synthetic key gives one opaque token per frozen binary test group; the exported scope contains the exact intent digest (binding the run), model/protocol hashes, sorted unique tokens and count, not raw group/row identifiers, class labels, splits, strata, or raw run/intent IDs. Public result builder receives only the scoped contract/pin and exactly one fixed 32-byte dummy value per opaque token; canonical claim binds scope/intent/model/protocol and token-specific payload hashes. Strict bounded canonical scope and exact token set reject missing, extra, duplicate, foreign or wrongly typed values; identical dummy values on different tokens remain permissible. Private verifier reconstructs scope and claim against separately retained pins, key, expected inputs/results; a repinned forged scope, swapped dummy payloads, rehashed mutation, cross-run or changed inputs do not pass against original expectations. 133 baseline + 14 new Python 3.12 standard-library tests passed locally (147 total); GitHub PR CI pending. No actual anonymization/blinding, real model execution, prediction truth/accuracy, trusted chronology, authentication, separate durable key custody or replay/one-use proof. Repeat verification is deliberately not consumption; all actual authorization/verification flags remain false. Synthetic trusted caller must hold key and independent expectations privately. Next after CI: design and rehearse a separately held synthetic one-use post-review intent/scope/claim receipt boundary, covering duplicate use, stale state and crash/recovery without implying real authorization or silently reusing the pre-review ledger. Ortofoto entitlement/terms HOLD; independently verified reference/negative-control inventory remains zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.


### 2026-12-17 – Synthetic post-review one-use result reservation and receipt

PR [#1656](https://github.com/dahlinrobert-lgtm/Skog/pull/1656) merged at `f95a6a5887a005fec34c930e4f4d0b932c676eaa`; [fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50167314808), job 154705860131, log verified 147/147 OK; customer UI and snapshot checks also succeeded. Added [post-review result custody](../scripts/sentinel_reference_result_custody.py), [tests](../tests/test_sentinel_reference_result_custody.py) and expanded existing PR-only contract CI. One independently pinned frozen intent and scope per explicitly create-only private SQLite fixture store, separate from submitted result artifacts and the earlier pre-review prototype ledger. Reservation rebuilt from exact upstream intent/opaque scope before result acceptance; consume and read-only recovery independently rebuild the complete scoped claim and upstream chain. BEGIN IMMEDIATE and null-to-single-claim CAS atomically store claim pin and canonical bounded receipt in one transaction (DELETE rollback journal, synchronous FULL). Repeated identical and competing different submissions fail once consumed; wrong/stale scope, claim, changed upstream or corrupt receipt fail closed. Recovery of a committed result requires the independently held expected claim, returns the same receipt without another consumption, never discovers authority from the store. Local 147 baseline + 11 new Python 3.12 standard-library tests passed (158 total), including competing independent SQLite connections from two threads and actual subprocess termination before and after commit; post-commit response loss recovered and pre-commit transaction rolled back. GitHub PR CI pending. Bounded single-intent test, not a global run ledger, external checkpoint, independently administered storage, adversarial path/rollback protection, power-loss certification, authenticated timing, actual execution lock or proof that real model evaluation occurred. Cooperating callers must use the same trusted fixture path and independently held pins/key/inputs; deletion/recreation, separate paths and malicious replacement of the store are outside this model. Receipt contains only digests and false actual authorization/model/reference flags, not source labels or actual predictions. Next after green CI: consolidate the synthetic end-to-end acceptance/remaining-gap matrix and recheck independent reference-source readiness (existing evidence only; real access/download and real evaluation require separate gates/authorization). Do not extend local custody claims to actual source or model execution; separate external anchoring and identity/timing are still needed before any real one-use execution claim. Ortofoto entitlement/terms HOLD; independently verified reference/negative-control inventory remains zero; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new packages, real source requests, pixels, Azure, production or customer publication.
