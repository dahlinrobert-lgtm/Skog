# Fastighetssökning – avverkningsöversikt, återupptaget 2026-12-19

## Ägarmål och beslut

Ägaren vill återuppta sökning på fastighetsbeteckning för att hitta polygoner med utförd avverkning och planerad/pågående avverkning på vald fastighet och fastigheten intill. Detta är en återprioritering av den befintliga fastighetscentrerade MVP:n, inte en ny databehörighet, ändring av rättighetsstatus eller godkännande av realdata, provisionering eller kundpublicering.

Kundflöde: kommun/trakt/block/enhet → explicit vald fastighetsidentitet → samtliga giltiga delområden → egna och grannfastigheter med gemensam gränslängd → oberoende källpolygoner. Endast positiv skärningsarea är träff; gränstangering redovisas separat. Hörnkontakt och närhet/buffert (tidigare ägarval max 500 m) är separata urval och ingår inte implicit i grannläget. Behåll neutral yta och andel, ingen juridisk fastighetsbestämning, ingen totalsummering av samma event över olika fastigheter. Aktuellt liveunderlag efter verifiering, inte historisk fastighetsutveckling.

| Produktkategori | Semantik |
|---|---|
| Planerad/anmäld avverkning | Källpolygon i avverkningsanmälan, inte bevis på påbörjad eller genomförd åtgärd. |
| Utförd avverkning | Källans rapporterade indikation och datumsemantik; inte automatiskt markverifierad. |
| Pågående avverkning | Okänt i nuvarande offlineflöde: ingen verifierad separat pågående observation ingår. Ingen slutsats från anmäld, satellitindikator utan validering eller frånvaro av utförd polygon. |

## Kontrollerad nulägesbaslinje

- [Fastighets-MVP](PROPERTY_FIRST_MVP_PRIORITY.md), [kodinventering](PROPERTY_FIRST_CODE_INVENTORY.md), [kvalitetsregler](CADASTRE_PROPERTY_GEOMETRY_SEARCH_RULES.md), [kundintegration](../skogskoll/docs/PROPERTY_SEARCH_INTEGRATION.md).
- Main `scripts/property_first_offline.py` blob `f46f6b4cac5057019065e6dd09bc9a2217ced603` innehåller befintliga search_property, search_property_surroundings, search_selection_v1, watch-kontrakt; verifierad kodgranskning. Syntetisk enpaketsmodell, komplett grannscope är en förutsättning, inte nationellt bevis. Kundens sökruta är fortsatt platshållare (main `skogskoll/index.html` blob `7fdecf6eeff4d2b0d10f0efd6d6675d95a2305ad`).
- Befintlig realdata Luleå/Boden-matchning omfattade 1 631 **planerade avverkningsanmälningar** (nationell `cutting_notifications`, kommunattribut 2580/2582) och 53 324 områdesfeatures i tidigare pilot, inte utförd avverkning eller full geografisk täckning. Nationell avverkningsanmälan och Gräsmyrs utförda lager har olika scope; jämför inte implicit. Använd redan behöriga arkivkopior, inte ny belastning på Skogsstyrelsen.
- [Privat pilotberedskap](PRIVATE_PROPERTY_PILOT_RESOURCE_AND_READINESS_20261216.md) och #1613: syntetisk resursstudie avslutad, privata Bodenpaketet ägarverifierat lokalt; verklig dataöverföring, skyddad runtime/isolering, rättigheter och F03 kontrollväg blockerar realdatapilot. Ingen ny generell resurs-/kvotinventering eller 200k-test här. OAPIF och Nedladdning är separata produkter; tidigare Nedladdning-bifall är inte OAPIF-godkännande. Bevara befintliga private serving- och sourcegrindar.

## Detta steg (staged, ej live)

`search_harvest_overview_v1` i befintliga offlinefilen anropar search_selection_v1 med property eller adjacent, utan ny spatialmotor. Per fastighet lagerstatus, presence och befintliga event-ID/areas; boundary_contact_only, positiv area (även raw tiny med avrundad nollarea), no_positive_area_in_complete_fixture_scope och unknown skiljs. Pågående alltid unknown/not_supported; aldrig påstådd pågående avverkning från anmälan. Inga nya polygonexporter eller kundsvar, ingen nätverkskontakt; fixture rights-markör och customer_publication=false är avgränsning, inte säkerhetsauktoritet eller verkligt licensbeslut. Partiellt scope, tvetydighet, rättighetsgrind, overlap_review bevaras. Befintliga analyser, watch och produktionsklient ej ändrade. Fem nya syntetiska regressioner i befintlig testmodul, inklusive två fastigheter/två lager, delad polygon, uteslutning av hörn/närhet, gräns/inga träffar, partial/rights, tvetydighet och icke-fixture markör, tiny area/överlapprisk. Lokal py_compile OK; Shapely saknas i agentmiljö, inga paket installerade, inga lokala spatiala körtester påstås. Befintlig PR-CI för Lantmäteriet GeoPackage validation tests har rätt filtrigger och testmodul; hosted CI verifierad i efterföljande avsnitt.

## Uppdaterad konkret arbetsordning

1. Kontrollera PR-CI och de fem nya regressionerna, merga först efter grön kontroll. Visa exempel från syntetisk testmiljö; inga verkliga fastighetsuppgifter.
2. Avgränsa den privata verkliga pilotens data och tillåtna scope (Boden eller Luleå/Boden, inte hela Sverige); verifiera exakt fastighetspaket och jämförbara snapshots för planerade respektive utförda polygoner, inklusive tät grannscope över kommungräns. Om saknad täckning: visa okänt, aldrig falsk frånvaro. Utred faktisk verifierbar pågående observation separat om ägaren menar aktivt arbete just nu.
3. Fortsätt kontrollkedja enligt befintlig readiness/F03; inga manuella bypass, ingen rådata i GitHub, ny Azure-provisionering, faktisk import/serving eller nätverkskontakt innan respektive granskning och separat godkännande. Efter godkänd miljö: verklig avgränsad read-only pilot mot redan erhållet underlag, metadata/aggregat och proveniensgranskning, QA utan kundpublicering.
4. Efter verifierad pilot och behörigheter: anslut privat autentiserad endpoint och sökrutan, visa egna respektive direkt angränsande fastigheter, källpolygoner i karta, källdatum/täckning och neutral area/andel. Kundrelease, rättigheter, CRS och behörighetsisolering kräver separat verifiering. Första baslinjen får inte ge historiska larm; aviseringar senare, ej del av detta steg.

Källstatus/dataöversikt oförändrade (ingen ny källdata, rättighet eller driftändring). PM-027:s ordinarie timrapportverifiering fortsätter separat, inget extra anrop/schematrigger från detta arbete.


## 2026-12-19 – verifierad #1827 och avgränsad pilotkandidat

PR [#1827](https://github.com/dahlinrobert-lgtm/Skog/pull/1827) mergad, merge SHA `528770343c19448c20e11f700af3d985119bd366`. PR-head `39471d7811939ace0958f4cde23ed715c2ea8981`: [GeoPackage CI #192](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50483190113) success, rålogg job 155769525252: 227 tester OK, samtliga fem harvest-overview-regressioner namngivna OK. [Snapshot storage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50483190105) och [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50483190120) success. Detta är PR-head-evidens, inte en verklig privat pilot eller ny main-geometrikörning.

### Befintligt underlag (repo-metadata, inte ny payloadläsning)

| Underlag | Verifierbart tidigare underlag | Återstående innan pilot |
| --- | --- | --- |
| Boden, leveranskommun 2582 | [Pilot-QA](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md); historisk ZIP 16 967 303 B, SHA-256 `bbd90f391e31e240c86dfc0ee0ac6717e0dc83daf90d44317e5559c5f2a90693`; tidigare ägarcensus av privat lokal kandidat enligt readiness. | Kontrollera aktuell privat custody, byteidentitet, schema, identitets- och områdesfullständighet för vald fastighet när godkänt. |
| Luleå, leveranskommun 2580 | Historisk ZIP QA: 28 033 470 B, SHA-256 `f3c7ff06256a5f810737253ee921476de3b045f8966fdf4b5a46fedce075e1f9`. | Nuvarande lokal tillgänglighet/custody ej verifierad; ingen ny hämtning. Två paket bevisar inte alla grannars geometrier. |
| Planerade – tidigare matchningsbaseline | Nationalmanifest `data/national/latest-manifest.json` observerat på main, `20261202T180727Z`, 133 809 poster, två överensstämmande ID-inventeringar. Tidigare matchning #6: 692 Luleå + 939 Boden. `prepare_national_harvest_event_pilot.py` väljer via Kommunnr ur cutting_notifications; inte spatial fullständighet och inte utförd avverkning. Azure-analyskopians geometri/CRS-grind kvar enligt benchmark. | Inte aktuellt kundunderlag den 19 december; använd inte attributurval för negativ slutsats över fastighetsgräns. |
| Planerade och utförda – gemensam tidigare lokal observation | Status- och dataöversikt dokumenterar lokal read-only restore-audit 2026-12-12T16:16:45.583958Z (#1312/#1313), 134 807 planerade och 1 385 498 utförda referensrader, båda matchade baslinjehash. Samma observation, inte två daterade leveranser. | Rekommenderad kandidat för jämförbar intern P0 när godkänd miljö och faktisk privat tillgång fastställts; separat lageridentitet/id, CRS, datumsemantik, geografisk täckning och geometry-QA måste verifieras. Inga nya nationella restore-körningar eller kopieringar nu. |
| Utförda – Gräsmyr | Befintlig driftpilot 10 km, separat scope. | Får inte användas som bevis för komplett Boden/Luleå eller nationell täckning. |
| Pågående | Ingen verifierad separat observationskälla i denna sökmotor. | Unknown kvarstår, inte slutsats från anmälan eller utförd indikation. |

Första privata P0-kandidat: **Boden, en uttryckligt vald fastighet**, egna geometrier först; Luleå/Boden utvidgning endast efter faktiskt verifierad custody och scope. Ingen beteckning eller källfeature valdes här. Samtliga delområden och källrelationer måste ingå; kommunattribut är inte geografiskt täckningsbevis. Tidigare paket-QA påvisade kommunöverskridande objekt, specialområden och flerdelade registerenheter. För grannskap krävs separat komplett geografiskt kandidatunderlag över varje delområdes gräns, samt fullständiga grannars delområden. Om det inte går att styrka ska grannskapet uttryckligen vara okänt, även om enskilda grannar syns i ett paket.

### Ny fixture-implementation (CI återstår)

`search_harvest_overview_v1` kräver separat explicit `adjacent_scope_complete=True` för angränsande urval i syntetisk testmiljö. Default/None/False: om den valda fastighetens eget underlag är komplett enligt befintlig fixturegrind, utvärderas endast den egna fastigheten; svaret är partial, `adjacent_scope_status=unknown`, `requested_selection=adjacent`, `selection=property`. Tom grannlista är då inte ett negativt resultat. Eget scope, källa/rättighetsgrind, CRS och provenance oförändrade; explicit komplett grannscope med blandade paket blockeras fortfarande av befintlig enpaketsmotor. Overlap-review redovisas som review_required; separat eget urval som not_requested. Ingen realistisk coverage verifierare eller produktionsadapter, och fixtureflaggan får aldrig användas som realdataauktoritet. Tre nya regressioner, befintliga fem anpassade till explicit scope. Lokal py_compile passerade; spatial CI återstår (Shapely inte installerat lokalt).

**Nästa konkreta arbetssteg:** verifiera nya PR-CI: den gamla och nya testgruppen grön; därefter fastställ en real P0-inputplan för de tre privata redan erhållna fil-/snapshotkandidaterna (Boden, planerad, utförd) utan att hämta om något. Bekräfta faktisk privat tillgänglighet, tillåtna ändamål och målmiljöns readiness/F03 med ägaren före eventuell separat godkänd bytevalidering/read-only pilot. Prioritera egen fastighet och positivt/okänt grannresultat; ingen nationell no-hit-slutsats, ingen kundendpoint, ingen ny Azure-resurs, källkontakt eller publicering. Avsluta inte P0/P1-grindarna genom att köra realdata via fixture-adapter.


## 2026-12-19 – #1829 verifierad och exakt Boden-inputplan

[Inputplan](PROPERTY_BODEN_P0_INPUT_PLAN_20261219.md) binder tre tidigare dokumenterade ZIP-kandidater, kontroll av ägarens nuvarande fysiskt lokala tillgång och separat ändamåls-/readinessbeslut före bytevalidering. #1829 PR-CI: geometri 230/230 inklusive alla åtta harvest-overview-tester, snapshot och UI success. Main UI success, main snapshot pågick vid kontroll; ingen ny main-geometrikörning på merge-SHA. Utförd GPKG-medlem 7546355712 B (>6 GiB arbetsbudget) + 2 GiB reserv överstiger 8 GiB kvot; ingen full utpackning i planerad domän. Rekommenderar etappvis egen/planerad först efter grindar, utförd avvaktar verifierad separat resurs/custodylösning; ingen omdefinition av P0, inga nya kvoter. F03 #277 merged, OPEN/3/8, P0/P1 NO-GO. Nästa: ägarstatus (endast lokal/moln/okänt, original kvar och privat ändamål), sedan resurs-/målmiljöbeslut, ingen ny hämtning eller faktisk datakörning.


## 2026-12-19 – #1831 verifierad och ägarvalt stagingalternativ

Ägaren valde separat privat temporär staging och oförändrad 8 GiB work; lokal tillgång osäker. [Inputplan §5](PROPERTY_BODEN_P0_INPUT_PLAN_20261219.md) föreslår 16 GiB staging inkl 2 GiB reserv (inte quota-/kostnadsgodkännande), endast exakt GPKG-medlem på staging. 7/7 lokala arithmetic-only regressioner, CI återstår, inga realdata eller runtime-auktorisationer. Nästa fastställ faktiskt tillgängliga privata kandidater och verifierbar målmiljö/ändamål/custody; fortsatt P0/P1 NO-GO.


## 2026-12-19 – Azure-rotation är produktionsmålet

Se [gemensam integrationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md). Ägarens förtydligande: återanvänd befintligt 27-gruppsmanifest och Azure versionsväxling samt separata planerad/utförd snapshot-/arkivflöden. Boden grupp 1. Lokala ZIP/P0 staging är endast eventuell daterad QA/fallback; ingen ny permanent lokal databas eller separat insamlingsmotor. Aktuell rättighets-, readback-, fullständighets-, F03-/readiness- och retentiongrind kvar; ingen aktiv nationell Azure-release eller completed nationwide snapshotserie påstås. Prioritera verifierbar rotationskedja och PM-033, inte upprepade lokala filinventeringar. Inaktiv kalenderkontroll 7/7 lokalt; CI återstår.

## 2026-12-20 – versionsbundet syntetiskt handoff som parallellt utvecklingsspår

[#2007](https://github.com/dahlinrobert-lgtm/Skog/pull/2007) verifierad mergad med green GeoPackage/Snapshot/UI. F03 publisher-wait och custody B unavailable består; ingen faktisk rotation, P0/P1 eller release godkänd. [ARM-plan §16.2](PROPERTY_AZURE_ANCHOR_CENSUS_PLAN_20261220.md#162-nästa-tekniska-kandidat--versionsbundet-snapshot-handoff-endast-offline) anger föreslagna acceptanskriterier för en självständig syntetisk handoff: exakt fastighetsgeneration, separata observerade planerad/utförd snapshotpins och scoped fullständighet före befintlig sökfunktion, ingen implicit latest/no-hit från partiell eller okänd input. Återanvänd befintlig V1/release/snapshotstruktur, ingen ny insamling eller produktionsauktorisation. Implementation och test återstår; inga faktiska datakällor eller miljöer ändrade.
