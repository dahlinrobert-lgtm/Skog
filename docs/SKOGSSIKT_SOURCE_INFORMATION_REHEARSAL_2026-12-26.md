# PM-025 – käll-, licens- och aktualitetsinformation: offlineprov

Work-ID: PM-025-SOURCE-INFORMATION-001 (arbetsrubrik inom PM-025-D, ingen ny PM-post). Datum 2026-12-26. Status: syntetisk testkandidat; ingen integration, publik sida eller kundvisningsrättighet. Fortsättning på [Skogsradar-granskningen](SKOGSSIKT_SKOGSRADAR_COMPETITIVE_REVIEW_2026-12-26.md) efter verifierad merge #2364, main `b3b12feecad9af3933107e60257107d96eb80b98`. Main-checks customer-ui-tests, build, report-build-status och deploy success enligt GitHub; det bevisar inte kunddataserving.

## 1. Befintliga kontrakt och inventering på pinad main

Återanvänd [attribution/proveniensspecifikationen](attribution-and-provenance-spec.md), [produktbehörighetsmodellen](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md), [rättighetsmatrisen](rights-and-restrictions-matrix.md), [källstatus](SKOGSKOLL_SOURCE_STATUS.md) och [dataöversikt](SKOGSKOLL_DATA_OVERVIEW.md). Källregistret `data-platform/config/sources.yml` blob `0d9135d808f518a96d06c910eeae01b91a3beabb`: befintlig validator `data-platform/scripts/validate_source_registry.py` (blob `5aaf88bf4abf2e507e6c871b8afd11eb832a04d7`) körd offline på exakt återlästa bytes. Schema 2, **56 källor, 4 med proveniens/attribution, 19 med operational status**; strukturell PASS, inte juridisk eller driftverifiering.

| Befintlig source_id (källnyckel) | Proveniensblock / attribution | Operations / customer_display_status |
|---|---|---|
| skogsstyrelsen.harvest_notifications | saknas | finns / pending_product_layer_check |
| skogsstyrelsen.volume.omdrev3 | finns / recommended | saknas |
| lansstyrelsen.actions_in_water | finns / required | saknas |
| naturvardsverket.protected_areas | finns / pending_dataset_review | saknas |
| lantmateriet.fastighetsindelning_nedladdning_vector | saknas | finns / conditional |
| lantmateriet.fastighetsindelning_direkt | saknas | finns / pending_written_or_ordered_scope |

Tre av källorna (volym, åtgärder i vatten, skyddade områden) är sedan tidigare proveniensspecifikationens piloturval. Avverkning och två olika fastighetsprodukter kompletterar urvalet för V1 och rättighetsgräns. Detta är registerobservationer, inte nya rättighetsbeslut. Exakt produktgranskning och villkor styr där nyare/mer specifikt underlag skiljer sig från registret. Saknad struktur innebär inte frånvaro av underliggande rättighetsbesked eller ett generellt rättsligt förbud.

## 2. Föreslagen projektionsmappning, inte nytt källregister

| Uppgift i testkort | Befintlig källa/kontrakt | Regel innan faktisk publicering |
|---|---|---|
| source_key och separat dataset_id | source_id i sources.yml; dataset_catalog i produktmålbild | Exakt produkt/lager och scope granskas; observationens source_id är en annan identitet. |
| Produkt, producent, distributör | name, provider, provenance.dataset_identity/producer_name/distributor_name | Fyll inte automatiskt i saknad producent, distributör eller produktidentitet utifrån myndighetsnamn. |
| Licens, länk, scope, kontrollens datum | rights.licence/licence_url/evidence_checked_on, provenance.attribution_scope/reviewed_on, rättighetsunderlag | En generell licens och villkorad bedömning får inte bli ett exakt tillstånd; saknad/okänd status är okänd. |
| Attribution och bearbetning | rights.attribution, provenance.attribution_status/text; manifestets processing | Preliminär kredit inte godkänd attribution; kartbakgrund/underlag separat. |
| Kundvisning | operations.customer_display_status och framtida exact-use dataset_publication_policies | Separat backendgrind, inte UI eller entitlement. |
| Källans eget datum | leverantörens publicerings-/versionsmetadata | Får aldrig ersättas med hämtningstid eller rights.evidence_checked_on. |
| Senaste försök / senaste kompletta observation | auktoritativ komplett snapshot/manifest och kör-/täckningsevidens | operations.last_verified eller cadence är inte bevis för en komplett hämtning. Partial/fel får inte uppdatera bevarad complete; scope, tidsperiod, källidentitet och evidens måste bindas separat. |
| Aktualitet | ålder vid explicit utvärderingstid och beslutad källspecifik gräns | Ingen uppfunnen SLA; saknad complete ger okänt, senast känt komplett är inte automatiskt full nationell täckning. |

## 3. Syntetisk komponent och gräns

[Fixture](../skogskoll/tests/fixtures/pm025-source-information.mjs) och [regression](../skogskoll/tests/pm025-source-information.test.mjs): ren projektion från sluten, syntetisk input med sex fasta källnyckel-/fiktivt dataset-ID-bindningar. Registrets källnycklar används, övriga provvärden är fiktiva. Rättighetsfält har normaliserade fixture-statusar, inte en automatisk översättning av alla registerförekomster. Endast en fiktiv HTTPS-länk under example.invalid som text; ingen aktiv länk eller I/O. Separera källdatum, rättighetskontrolldatum, UTC-tider, geografiskt scope, försökstillstånd, senaste kompletta observation och provets aktualitetsgräns. Avvisar extra/uppdiktade fält, fel scopebindning, ologiska/felaktiga eller framtida tider, motsägande rättigheter och främmande URL. Preliminär attribution visas inte som klar. Hela resultatet är testmarkerat, `customerDisplayAuthorized=false` även med simulerat godkänd status. Text-only DOM med h2/dl/dt/dd; avvisad input rensar tidigare visning och visar neutralt fel. Inga produktionsfiler importerar komponenten.

**Begränsningar:** inget autentiserat eller oberoende snapshotbevis, ingen verklig registeradapter, ingen cross-record writer-/monotonighetskontroll, ingen tidskälla utöver fixture, ingen auktoritativ granskningshändelse eller giltighetsverifiering och ingen generell URL-/textsanering för verkliga data. Inmatade syntetiska facts kan fabriceras. Tidskonsistens i ett kort är inte bevis för tidigare komplett körning; faktisk integration ska använda verifierad bevarad complete-version från auktoritativ kedja. Ingen riktig browser-/WCAG-/layoutacceptans, ingen kunddata, ingen export/avisering, inga produktions- eller releasebeslut.

## 4. Verifiering

- Exakt pinad källregisterblob: strukturell offlinevalidator PASS; 56/4/19, sex exakta källnycklar kontrollerade.
- Node v24.24.0: 19 nya testmetoder, 36 tidigare PM-025 regressioner (55/55) PASS. Testet avvisar bland annat först partial, failed/stale, fel datum, fel Nedladdning/Direct-bindning, okänd/preliminär rättighet, simulerad approve utan verklig authority, URL och DOM-injektion/återställning. Syntax PASS.
- Kommando: `node --test skogskoll/tests/pm025-source-information.test.mjs skogskoll/tests/pm025-watch-area-status.test.mjs skogskoll/tests/pm025-watch-area-lifecycle.test.mjs`.
- Exakt main-kod kopierad till isolerad testyta och git-blobverifierad. Befintligt UI-workflow använder redan `skogskoll/tests/*.test.mjs` på Node 22; ingen workflowändring. Hosted CI på nya PR-head återstår. Ingen full-suite lokal körning.
- Källregister, SOURCE_STATUS/DATA_OVERVIEW, rättighetsmatris, produktmodell, kundapp och workflows oförändrade.

## 5. Fortsatt ordning efter merge och CI

1. Bind ett separat offlineprojektionsutkast till exakt källregisterrevision och ett kontrollerat litet urval av redan dokumenterade produkt-/lagermetadata. Hantera saknad provenance/operations och motsägelser utan att fylla luckor. Inga live-källanrop.
2. Bind senaste komplett jämförbar observation och senaste försök till verifierad snapshot-/manifestkedja, exakt käll-/scopeidentitet, tids- och fullständighetsbevis. Inga falska status-/borttagnings-/larmresultat.
3. Separat metadata-allowlist och säkerhets-/rättighetsgranskning före publik metadata eller kundintegration. Faktisk attribution per produkt och lager; visa inte interna endpoints, credentials, rådata eller privata evidensreferenser. 
4. Integrera först efter separat beslut i egen PM-035-layout, med verklig browseracceptans och tillgänglighetsgranskning. Karta, app, webb och eventdetalj kan återanvända samma godkända projektion; export/rapport separat rättighetsgrind.
5. Egna användarvillkor, integritet och löpande marknadsevidens i PM-038 fortsätter enligt befintlig prioriteringsmodell. Ingen automatik eller nytillagd resurs.

Ingen ny provider-/Azure-/Supabase-/GitHub Actions-dispatch, installation, kostnad eller produktionsändring.
