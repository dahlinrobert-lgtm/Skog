# PM-035 / PM-025 – samordning av symbol, händelse, källa och kundresa

Work-ID PM-035-SOURCE-SYMBOL-ALIGNMENT-001. Bas `7494bd70b24b3462f11d5f225e38623c9b325990`, #2400 verifierad merged, probe/customer-ui-tests success. Dokumentärt granskningsunderlag – **ingen integrerad kandidat, ny release, rättighetsprövning eller runtimeauktoritet**.

## 1. Tre skilda bevisdomäner

| Spår | Verifierat här | Inte bevisat |
|---|---|---|
| Kundresa | [D händelsekort](PM_035_BRAND_EVENT_CANDIDATE_20261226.md), [E Min bevakning/Utforska](PM_035_BRAND_WATCH_CANDIDATE_20261226.md): syntetiska labels, first_seen/changed, testsnapshotdag (UTC), ID-paritet, rensning vid otillåten/okänd status, befintlig sök-/bekräftelsegrind och route-only. | Verkligt event, datakälla, källa-/licens-/tidsbindning, browseracceptans. |
| Grafisk identitet | [Flödessymboler](PM_035_FEED_SYMBOLS_20261226.md), [bibliotek](PM_035_SYMBOL_LIBRARY_CANDIDATE_20261226.md), [förfining](PM_035_SYMBOL_REFINEMENT_20261226.md), [PD01–PD07](PM_035_PIXEL_DISTINCTIVENESS_20261226.md): egna kandidater, visuell historik, synlig etikett, fiktiva trädslag/arealer och trösklar. | Symbolens påstående styrks inte av dess grafik; slutlig revisionsbunden acceptans och rättigheter krävs. |
| Källbevis | [Registerprojektion](SKOGSSIKT_SOURCE_REGISTRY_PROJECTION_2026-12-26.md), [källkort](SKOGSSIKT_SOURCE_INFORMATION_REHEARSAL_2026-12-26.md), [attempt/complete](SKOGSSIKT_HARVEST_ATTEMPT_EVIDENCE_2026-12-26.md), [vald dagsobservation](PM025_SNAPSHOT_DAY_OBSERVATION_2026-12-25.md): separata syntetiska kontrakt och exakt registerpin. | Auktoritativ produkt/lager/scope, faktisk observation, komplett attempt-census, autentiserad receipt, publiceringsbeslut. |

D/E har **inte** ett produkt-/lager-ID eller källrättighetsbevis per event. first_seen/changed är jämförelsetyper, inte semantiska domänhändelser. D/E:s event.day är testsnapshotdag, inte leverantörstid. Ingen join på label, typkod, närliggande datum, myndighetsnamn, filnamn eller ikonmotiv. Ingen automatisk konvertering av PM025:s interna provoutput till UI-record.

## 2. Presentationens påståenden och spärrar

Registernycklar och planerade målversioner nedan är observerade i `data-platform/config/sources.yml` blob `0d9135d808f518a96d06c910eeae01b91a3beabb`. Inte ny juridisk bedömning, faktisk täckning eller releaseplacering. [Produktroadmap](PRODUCT_RELEASE_ROADMAP.md) och backloggens tidigare beslut är oförändrade. Kandidatmotiv är inte V1-löften.

| Kandidat / egenskap | Tillåten arbetsbetydelse *efter kvalificering* | Nödvändigt exakt underlag / gräns nu |
|---|---|---|
| Avverkningsanmälan | Registrerad anmälan; utförande ej verifierat. Planerat motiv får inte likställas med tillstånd eller pågående arbete. | `skogsstyrelsen.harvest_notifications`, plan 1.0; register conditional, pending_product_layer_check. PM025 syntetiskt pinned attempt-probe, ej verklig rights eller source date. Första prioriterade evidensscope. |
| Utförd avverkning | Utförd enligt kvalificerad källa, med uppgiftens betydelse och osäkerhet. | Separat produkt/lager Utförda avverkningar enligt källstatus; `Avvdatum` är avverkningsdatum, `Arendear` registreringsår, `KallaDatum` ursprung. Inget separat matchat register-ID i läst register, ingen härledning från anmälans key. Kundintegration HOLD tills exakt identifiering, jämförbarhet, klassificering, geometri och publiceringsgrind. |
| Satellitobservation | Möjlig förändring; inte bekräftad avverkning eller slutlig orsak. | `copernicus.sentinel` plan 1.4 i referensregistret; produkt/processing, datum per observation, avgränsning, kvalitet/klassificeringsvalidering och rättigheter separata. Symbolval/PD-grind återstår. |
| Samråd | Registrerat samråd, inte tillstånd eller utförd åtgärd. | `skogsstyrelsen.samrad` plan 1.0; pending_layer_check, separata punkt/linje/area-lager. Ingen överföring av harvest-receipt. |
| Naturvårdsbränning | Källtyp eller verifierad åtgärdsstatus enligt exakt underlag; inte aktiv brand, säker kontroll eller utförandebevis från symbol. | `lansstyrelsen.life2taiga_burns` plan 1.2; exakt extern lagerlicens okänd i register, skriftlig kontroll. Andra produkter (lifetaiga_actions, burned_areas) får inte slås samman med den. Symbolvariant/grind återstår. |
| Skyddat område / myndighetsärende | Referensområde respektive registrerad sakuppgift, inte ny händelse, beslut om tillstånd eller geografisk precision utan stöd. | `naturvardsverket.protected_areas` plan 1.2, exakt lagerlicens okänd; `lansstyrelsen.public_diary` plan 1.5, per-dokument-prövning. Motiven är designförslag, inte releaseändring. |
| Trädslag / blandning | Kvalificerat trädslag eller andel, mätbas och osäkerhet separat; okänt annars. Generisk gran i händelseikon är inte en artobservation. | Ingen av D/E:s event bär verifierad art eller andel. Ingen automatisk 50/50, ingen inferens från polygon, pixelmotiv eller `volume.omdrev3` utan exakt metod. Fiktiv symbolvy endast. |
| Areal och hektarbollar | Kvalificerad areal i ha med känt scope/mätbas; klass 1 >0–5, 2 >5–10, 3 >10–20, 4 >20 enligt befintligt prov. Klass är inte risk eller bevisstyrka. | Ingen verklig areal i D/E; okänt, obelagt, ogiltigt eller noll i denna klassmodell ger ingen boll. Visa kvalificerad numerisk areal separat, med definierad avrundning innan verklig användning; inte falsk precision. |
| Fastighetsmatch / Min bevakning | Val av eget bevakningsområde, förklaring av geografisk match och användarens status. | Nedladdning vektor conditional inom specifikt ändamål, Direkt pending_written_or_ordered_scope; helt separata produkter. E:s testkatalog och confirmation bevisar ej verklig fastighetsåtkomst. Manuell geometri kvar som reserv. |

## 3. Informationshierarki – enda föreslagna kopplingen

- **Flöde/Start:** kort sakligt händelsenamn, explicit verifierings-/osäkerhetsstatus, kvalificerat område och relevant datum med namngiven innebörd. Ikon är stöd; text är primär. Etiketter och exakta siffror endast när underlaget är kvalificerat. Neutral/ingen ikon vid okänd typ. En ofullständig observation är inte tomt flöde.
- **Detalj:** exakt produkt/lager, producent/distributör/processing om belagt, källans datum, separat hämtning/observation, geografi/scope och källkredit/licens/villkor endast med publiceringsgodkänd metadata. Rättighetsgranskningens datum inte källdatum. Källkortets fiktiva URL är inte en verklig klickbar länk; framtida URL-/textallowlist separat.
- **Aktualitet:** senaste försök (start, slut, status) och senast komplett jämförbart capture hålls isär. Försökets sluttid behöver inte vara capture-tid. PM025:s källkort har en snäv syntetisk tidsmodell (complete kräver samma attempt_at och last_complete_at); attempt-provet har skilda start/slut/captured_at och null freshness/source_date. **Ingen direkt adapter** utan granskat kontrakt för dessa skilda tidsfält, exakt scopebindning och källspecifik beslutad gräns. Ingen påhittad SLA, whole-day eller nationell täckning.
- **Åtkomst:** befintlig backend/policy/owner/entitlement/revocation och exakt dataset-publiceringspolicy före all visning; metadata-policy separat från eventdata, attribution, export och avisering. Om ej auktoriserad: inga data, ikoner, gamla detaljer eller falsk noll. Syntetiska prov får aldrig användas som verklig rättighetsauktoritet.

## 4. Granskningsmatris, inte nya automatiska gates

Alla nedan har status **NOT_RUN** för gemensam kandidat (ingen sådan finns). Angivna delprov är faktiska separata kodbevis, inte integrerad acceptans. Återanvänd BV01–BV08, PD01–PD07 och [gemensamma acceptansplanen](PM021_PM028_PM035_JOINT_ACCEPTANCE_2026-12-25.md); inga nya trösklar eller rekrytering.

| Fall att pröva efter separat godkännande | Förväntad gräns | Separat delbevis |
|---|---|---|
| Anmälan utan utförandebevis; endast first_seen/changed | Ingen utförd-, satellit- eller artsymbol härledd från typkod. | D/E syntetisk presentation; symbolfixture har separat etikett. |
| Äldre komplett, senare partial/fail; saknad complete; baseline | Bevara komplett tid, unknown vid saknad evidens, inget falskt tomt resultat/larm/borttagning. | PM025 källkort, pinned attempt och snapshotadapter; B/D/E fail-closed. |
| Olika lager/scope, saknad attribution, reviewdatum skiljer sig från source date | Ingen främmande match eller rights-inferens; okänt är synligt, ingen publik metadata utan policy. | PM025 källkort/register/attempt. |
| Artsammansättning/areal saknas eller ogiltig; kvalificerad klassgräns | Respektive attribut förblir okänt; siffror och klass överens, ingen riskkod. | Symbolfixture deklarerade trösklar/fiktiva exempel, ej runtimeklassning. |
| Återkallad rättighet/logout, annan ägare; route från Utforska | Rensa gamla detaljer, ingen ny data eller automatisk sökning/skapande; explicit bekräftelse. | B/D/E syntetisk DOM och modell. |
| 320/390 px, zoom, tangentbord, skärmläsare, spontana associationer | Läsbar, textburen betydelse med egen naturnära identitet; inga spelassociationer eller myndighetsanspråk påtvingade. | PD/BV, host-/ägargrind återstår. |

## 5. Faktisk verifiering och fortsättning

54 exakta main-filer (50 Node-/preflightinputs + fyra register-/Pythoninputs) hämtade genom GitHub och lokalt Git-blobverifierade. Dokumenten ovan återlästa separat på samma bas. Lokal serialiserad körning:

- 42/42 PM025 source-information, harvest-attempt-evidence och snapshot-envelope-adapter.
- 23/23 PM035 feed-symbols, symbol-library, symbol-refinement och symbol-review-sheet.
- 52/52 PM035 watch/events/start och status-journey. Tidigare parallella timingavvikelse avhjälps inte i denna docs-PR.
- 10/10 Python registry rehearsal; validator PASS (56 källor, 4 provenance, 19 operations), CLI PASS (6 valda, 0 kundauktoriserade).

127 befintliga testmetoder, inga nya testmetoder. Ingen full-suite, cross-domain integration, browser-/WCAG-/human eller source/provider-/DB-prov. Ingen kod, asset, schema, CI-konfiguration, rättighet, V1-scope, data eller produktionsintegration ändrad.

Nästa: PM025:s redan dokumenterade read-only attempt/coverage-receipt-design och exakt metadataallowlist kvalificeras inom sitt spår; på PM035-sidan välj tillsammans med ägaren exakt symbolrevision och planera ett separat syntetiskt gemensamt fall först när identitets-/tids-/rights-kontraktet är granskat. Vid faktisk browser-/foto-/font-/deltagaraktivitet gäller tidigare separata host- och ägargrindar. Ingen automatisk integration, rekrytering eller aktivering.

Reconciliation: main advanced to `b142ba2cede643ded2f3a211cbee7b12aaf93349` solely through separate [PM-033 delivery-access preparation](SKOGSSTYRELSEN_DELIVERY_ACCESS_20261226.md) and its local probe script. All 54 local inputs and shared handover unchanged; same test evidence. PM033 documents exact planned REST layer 0/completed layer 1 and owner-local metadata-only probe preparation, live acquisition remains HOLD; layer discovery is not a registry/rights binding or observation. No probe, source request or access-path change in PM035.
