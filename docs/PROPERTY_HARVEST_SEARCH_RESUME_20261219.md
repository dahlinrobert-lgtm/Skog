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
- Befintlig realdata Luleå/Boden-matchning omfattade 1 631 händelser och 53 324 områdesfeatures i tidigare pilot, inte full nationell täckning. Nationell avverkningsanmälan och Gräsmyrs utförda lager har olika scope; jämför inte implicit. Använd redan behöriga arkivkopior, inte ny belastning på Skogsstyrelsen.
- [Privat pilotberedskap](PRIVATE_PROPERTY_PILOT_RESOURCE_AND_READINESS_20261216.md) och #1613: syntetisk resursstudie avslutad, privata Bodenpaketet ägarverifierat lokalt; verklig dataöverföring, skyddad runtime/isolering, rättigheter och F03 kontrollväg blockerar realdatapilot. Ingen ny generell resurs-/kvotinventering eller 200k-test här. OAPIF och Nedladdning är separata produkter; tidigare Nedladdning-bifall är inte OAPIF-godkännande. Bevara befintliga private serving- och sourcegrindar.

## Detta steg (staged, ej live)

`search_harvest_overview_v1` i befintliga offlinefilen anropar search_selection_v1 med property eller adjacent, utan ny spatialmotor. Per fastighet lagerstatus, presence och befintliga event-ID/areas; boundary_contact_only, positiv area (även raw tiny med avrundad nollarea), no_positive_area_in_complete_fixture_scope och unknown skiljs. Pågående alltid unknown/not_supported; aldrig påstådd pågående avverkning från anmälan. Inga nya polygonexporter eller kundsvar, ingen nätverkskontakt; fixture rights-markör och customer_publication=false är avgränsning, inte säkerhetsauktoritet eller verkligt licensbeslut. Partiellt scope, tvetydighet, rättighetsgrind, overlap_review bevaras. Befintliga analyser, watch och produktionsklient ej ändrade. Fem nya syntetiska regressioner i befintlig testmodul, inklusive två fastigheter/två lager, delad polygon, uteslutning av hörn/närhet, gräns/inga träffar, partial/rights, tvetydighet och icke-fixture markör, tiny area/överlapprisk. Lokal py_compile OK; Shapely saknas i agentmiljö, inga paket installerade, inga lokala spatiala körtester påstås. Befintlig PR-CI för Lantmäteriet GeoPackage validation tests har rätt filtrigger och testmodul; hosted CI återstår.

## Uppdaterad konkret arbetsordning

1. Kontrollera PR-CI och de fem nya regressionerna, merga först efter grön kontroll. Visa exempel från syntetisk testmiljö; inga verkliga fastighetsuppgifter.
2. Avgränsa den privata verkliga pilotens data och tillåtna scope (Boden eller Luleå/Boden, inte hela Sverige); verifiera exakt fastighetspaket och jämförbara snapshots för planerade respektive utförda polygoner, inklusive tät grannscope över kommungräns. Om saknad täckning: visa okänt, aldrig falsk frånvaro. Utred faktisk verifierbar pågående observation separat om ägaren menar aktivt arbete just nu.
3. Fortsätt kontrollkedja enligt befintlig readiness/F03; inga manuella bypass, ingen rådata i GitHub, ny Azure-provisionering, faktisk import/serving eller nätverkskontakt innan respektive granskning och separat godkännande. Efter godkänd miljö: verklig avgränsad read-only pilot mot redan erhållet underlag, metadata/aggregat och proveniensgranskning, QA utan kundpublicering.
4. Efter verifierad pilot och behörigheter: anslut privat autentiserad endpoint och sökrutan, visa egna respektive direkt angränsande fastigheter, källpolygoner i karta, källdatum/täckning och neutral area/andel. Kundrelease, rättigheter, CRS och behörighetsisolering kräver separat verifiering. Första baslinjen får inte ge historiska larm; aviseringar senare, ej del av detta steg.

Källstatus/dataöversikt oförändrade (ingen ny källdata, rättighet eller driftändring). PM-027:s ordinarie timrapportverifiering fortsätter separat, inget extra anrop/schematrigger från detta arbete.
