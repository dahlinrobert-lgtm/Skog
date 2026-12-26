# Skogskoll – produktversioner och releaseplan

**Dokumentdatum:** 2026-11-30  
**Status:** Föreslagen produktplan; releaseplaceringarna är planeringshypoteser och inte lanseringslöften.
**Omfattning:** Kundproduktens funktioner, moduler och källornas avsedda releaseplacering.

## 1. Syfte och avgränsning

- **Skog** är dataplattformen för källor, insamling, originaldata, snapshots, historik, analys, validering och rättighetsevidens.
- **Skogskoll** är kundprodukten som använder utvalda och godkända dataflöden för bevakning, händelseförståelse och aviseringar.
- En källa i Skog-registret ingår inte automatiskt i någon kundrelease.
- Teknisk åtkomst eller en fungerande snapshot innebär inte automatiskt rätt till kommersiell användning, historisk lagring, bearbetning, kundvisning eller distribution.
- Versionerna 1.0–1.5 är en ordningsföljd för planering, inte datum, full nationell täckning eller färdig rättighetsprövning.

## 1.1 Behörighets- och publiceringsarkitektur

Den föreslagna målarkitekturen för produktkatalog, stabila ID:n, moduler, funktioner, abonnemang, entitlements och separata datarättighetsgrindar beskrivs i [SKOGSSIKT_PRODUCT_ACCESS_MODEL.md](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md). Produktmodulerna nedan är planeringsklassificering och får inte användas som ensam runtime-behörighet eller som godkännande för kundvisning.

## 1.2 Beslutad lanseringskanal – webb före separat app (2026-12-17)

Produktägaren har beslutat att Skogssikt ska lanseras som webbversion före en eventuell separat mobilapp. Den avsedda publika kundadressen är `https://skogssikt.se`.

- Första kundversionen (v1.0) ska vara en responsiv webbapplikation som fungerar i webbläsare på dator och mobil.
- En separat installerbar PWA eller native-app för iOS/Android är inte ett krav för första lanseringen. Sådana alternativ utvärderas efter att webbversionen är lanserad och stabil och när användarbehov motiverar det, enligt [webbarkitekturen](SKOGSKOLL_WEB_ARCHITECTURE.md).
- Domänen är ett beslutat lanseringsmål, inte bevis på domänägande, konfigurerad DNS, driftsättning eller aktuell tillgänglighet. Före publik lansering ska domänkontroll, DNS, HTTPS, autentiseringsflöden och befintliga release-, säkerhets- och datarättighetsgrindar verifieras. Hostingval och faktisk aktivering kräver separat beslut.

Se även [v1.0-specifikationen](SKOGSSIKT_V1_SPECIFICATION.md). Beslutet innebär ingen ändring av nuvarande publicering, DNS/MX, rättigheter eller drift.

## 2. Produktprinciper

1. **Gemensam kärna, stegvis profilbreddning.** v1.0 riktas i första hand till skogsägare. Plattformen ska kunna stödja jakt/vilt, naturintresserade och en möjlig bilåkarprofil utan separata produkter.
2. **Bevakningsflödet är produkten; kartan är stöd.** Kundvärdet är att upptäcka, förstå och följa relevanta händelser och förändringar.
3. **Moduler uttrycker kundvärde, inte en lista med kartlager.** Varje modul behöver ett konkret användningsfall och en begriplig upplevelse.
4. **En källa registreras en gång och kan stödja flera moduler.** Återanvändning uttrycks genom moduler och verifierade källrelationer.
5. **Primär och kompletterande roll hålls isär.** Kompletterande källor kan ge geolokalisering, berikning, validering, kontextualisering, klassificering eller bättre matchning. En källa kan ha rollen both.
6. **Källprioritet är inte releaseberedskap.** A/B/C beskriver produktmässig betydelse, inte operativ kvalitet eller juridiskt klartecken.
7. **P0–P3 behålls.** P0–P3 styr utvecklingsordning; target_release styr avsedd kundversion. Dimensionerna får inte ersätta varandra.

## 3. Gemensam produktkärna – v1.0

v1.0 ska vara en komplett bevakningstjänst, inte en fullständig kart- eller analysplattform.

### Kärnfunktioner

- Konto och säker hantering av användarens data.
- Skapa ett eller flera bevakningsområden.
- Stöd för egen ritad/importerad geometri om fastighetsuppslag inte kan användas.
- Välja händelsetyper och relevansregler.
- Samlat aktivitetsflöde med källspårbarhet.
- Geografisk matchning med förklaring till varför en händelse matchar.
- Historik för första observation, senare ändringar och källans tidsuppgifter.
- Karta som geografiskt stöd till händelsen.
- E-postavisering och kontrollerat pushstöd när användaren valt det.
- Visning av källa, senaste kontroll, täckning och kända begränsningar.
- Säker autentisering, behörighetskontroll, övervakning och återställningsförmåga.

### Första innehållsmodul – Skog

- Skogsstyrelsens avverkningsanmälningar är den första obligatoriska källan i den föreslagna v1.0-modulen.
- Samråd är planerat som en valfri/kompletterande händelsetyp.
- Genomförda avverkningar kan ingå när jämförbarhet, klassificering och geometri är verifierade.
- Lantmäteriets Fastighetsindelning Direkt är ett önskat kärnstöd men får inte bli ett tekniskt eller kommersiellt antagande. Manuell geometri ska finnas som reserv.
- v1.0 får inte markeras klar innan hela kedjan från komplett källa till korrekt matchning, historik och kontrollerad avisering har verifierats.

## 4. Föreslagen versionsordning

| Version | Modul | Kundvärde och huvudinnehåll |
|---|---|---|
| 1.0 | Kärna + Skog | Bevakningsområden, avverkningsanmälningar, Samråd, historik, aktivitetsflöde och aviseringar |
| 1.1 | Jakt och vilt | Älgdata, ÄFO-geometrier, Viltdata och relevanta jaktområden |
| Ej numrerad | Modul ej beslutad | NVR:s individuella viltolyckor – separat framtida releasespår |
| 1.2 | Natur och miljö | Life2Taiga, skyddade områden, våtmarker, torvkarta och regionala naturvärden |
| 1.3 | Trafik och säkerhet | NVDB vägnät/viltolycksfrekvens, polisens händelser, platsreferenser och eventuell bilåkarprofil |
| 1.4 | Fördjupad analys | Sentinel, SIS, skogliga grunddata, NMD, korsmatchning och rapporter |
| 1.5 | Myndighetsbeslut | Länsstyrelsens diarier, Kungjort och eventuella andra offentliga beslutsflöden |

Ordningen kan ändras efter användarvärde, beroenden, kvalitet, driftkostnad och rättigheter. En modul får skjutas upp utan att källposten raderas.

### Förtydligande av produktfokus – förslag 2026-12-18

Ägarens föreslagna kundordning är renodlad skogsbevakning först, därefter jakt/vilt och älgdata, naturvård och sist trafik inklusive viltolyckor. Det överensstämmer i huvudsak med befintliga 1.0–1.3. Övriga kundmoduler ska inte vara lanseringskrav för skogsmodulen; tekniska stödspår och befintlig datainsamling styrs fortsatt separat av P0–P3. Analys och myndighetsbeslut kvarstår som tidigare planeringshypoteser.

Ägarbeslut 2026-12-18: NVR:s individuella viltolyckor får ett separat framtida releasespår; versionsnummer, tidsordning och modultillhörighet är ännu inte beslutade. NVR ingår inte som krav i 1.0, 1.1 eller 1.3. Den äldre maskinläsbara planeringsklassningen wildlife/1.1 i sources.yml och tabellen nedan är en historisk placeholder, inte gällande kundreleasebeslut. Schema och klassningsfält lämnas oförändrade tills en giltig ny placering har beslutats; använd inte placeholdern för att publicera NVR. NVDB:s aggregerade data kvarstår separat i wildlife + traffic/1.3. Ingen ändring av rättigheter, teknisk status, insamling eller historik. Se [aktuell lanseringsinventering](SKOGSSIKT_V1_WEB_LAUNCH_READINESS_2026-12-18.md).

### Version X – långsiktiga bevakningsmoduler (ägarnotering 2026-12-26)

**Status:** Idéportfölj, inte beslutad utvecklingsstart. Version X är ett arbetsnamn för en framtida, ännu onumrerad kundversion. Den är inte ett värde för `target_release`, ett lanseringslöfte eller en ändring av v1.0–1.5, P0–P3 eller första kompletta kundresans prioritet.

| Tilltänkt modul | Kundvärde och preliminärt innehåll | Begränsning |
|---|---|---|
| Naturens kalender / personlig årstidsbevakning | Följa en vald plats: lövsprickning, lövutveckling mot sommarnivå, snösmältning, första snö, höstfärger och lövfällning; jämföra år och få valbara notiser. | Växtsignal är inte direkt observation av enskilda löv. Snöindex med 20 m-band får inte påstås ge äkta 10 m snöprecision; dold snö, moln, skuggor och observationsluckor kan ge okänt. |
| Väg- och markbevakning | Tjällossning/återfrysning, lerighetsrisk särskilt på mindre vägar och skogsbilvägar, markfukt/vattenmättnad, upptorkning, översvämmade vägpartier och prognostiserad risk för försämrad bärighet. | Smala vägar är ofta mindre än en satellitpixel; modellerad risk är inte observerad vägstatus, verifierad framkomlighet eller bärighetsgaranti för ett visst fordon. |
| Vattenbevakning (närliggande idé) | Islossning, igenfrysning, förändrad vattenutbredning och översvämning. | Skilj observation från prognos; faktisk säkerhet eller farbarhet på is kan inte härledas enbart från satellitbilder. |
| Landskapsbevakning (närliggande idé) | Större markarbeten, exploatering, byggnation och infrastruktur; följ utveckling över tid där tillräcklig yta och kontrast finns. | Grund, stomme och färdig byggnad är inte säkert urskiljbara med Sentinel; inga löften för enskilda småhus. |

**Möjlig metod och återanvändning (ej kvalificerad):** Undersök återanvändning av befintlig Sentinel-/snapshot- och förändringsanalys, geografiska bevakningsområden, historik, karta, flöde och aviseringar. För naturbevakning: Sentinel-2:s vegetations- och snösignaler i tidsserier, med 10 × 10 m som möjlig visnings-/bevakningsruta där underlaget medger det. För väg/mark: potentiell kombination av Sentinel-1/2, meteorologiskt underlag (SMHI), jordarter (SGU), höjd-/terrängdata, NVDB och tillgängliga rapporterade restriktioner eller fältobservationer. Källornas faktiska åtkomst, upplösning, aktualitet, kvalitet och rättigheter måste verifieras separat.

**Framtida förstudiegrind:** jämför kundnytta, datatäckning, observationsintervall, osäkerhet, validering mot oberoende referensdata, kostnad och arkitekturpassning. Skilj registrerad, observerad, modellerad, prognostiserad och okänd status; visa observationstid och osäkerhet i kundvyn. Ingen ny parallell dataplattform föreslås. Ingen modulaktivering, datainsamling, kundavisering, källregisterändring, kostnad, rättighets- eller produktionsändring är godkänd här. Ny förstudie och eventuell utvecklingsstart kräver separat prioriterings- och ägarbeslut.

## 5. Källornas produktklassificering

| Fält | Tillåtna värden / betydelse |
|---|---|
| product_priority | A, B, C: produktmässig betydelse |
| product_role | primary, complementary, both |
| product_modules | En eller flera av core, forest, wildlife, nature, traffic, analysis, authority, partner |
| target_release | Major.minor, exempelvis 1.0; null när ingen release planeras |
| release_criticality | required, optional, not_planned |
| release_status | planned, in_development, technical_pilot, rights_pending, ready_for_release, released, deferred, not_planned |

### Tolkningsregler

- product_priority är inte samma sak som release_criticality.
- target_release är planerad placering, inte ett datum eller löfte.
- release_status: planned betyder att produkten avser att ta in källan; det betyder inte att den är tekniskt eller juridiskt redo.
- deferred behåller en tänkt version men markerar att arbetet är uppskjutet.
- target_release: null tillsammans med not_planned-värden betyder att posten behålls i källinventeringen men inte ingår i aktuell produktplan.
- Befintliga status-, operations-, rights-, provenance- och compliancefält fortsätter vara auktoritativa för respektive teknisk och rättslig dimension.
- Paraplyposter, leveransplattformar och partnerkontakter kan ha target_release: null utan att tas bort ur registret.

### Full klassificering av de 53 registrerade källposterna

| Käll-ID | Prioritet | Roll | Modul | Version | Releasekritikalitet | Releaseplanstatus |
|---|---:|---|---|---:|---|---|
| `skogsstyrelsen.volume.omdrev3` | B | complementary | analysis | 1.4 | optional | planned |
| `skogsstyrelsen.harvest_notifications` | A | primary | forest | 1.0 | required | planned |
| `skogsstyrelsen.samrad` | A | primary | forest | 1.0 | optional | planned |
| `skogsstyrelsen.statistics` | C | complementary | analysis | 1.4 | optional | planned |
| `sakfraga.decisions` | C | primary | authority | – | not_planned | not_planned |
| `lansstyrelsen.public_diary` | A | primary | authority | 1.5 | optional | planned |
| `naturvardsverket.protected_areas` | B | complementary | nature | 1.2 | optional | planned |
| `lantmateriet.open_data` | C | complementary | core | – | not_planned | not_planned |
| `lantmateriet.property_reference` | B | complementary | core | 1.0 | optional | planned |
| `lantmateriet.ngp` | C | complementary | core | – | not_planned | not_planned |
| `smhi.open_data` | C | complementary | nature, traffic | – | not_planned | not_planned |
| `copernicus.sentinel` | A | both | forest, nature, analysis | 1.4 | optional | planned |
| `sgu.geodata` | C | complementary | analysis | – | not_planned | not_planned |
| `sveaskog.data` | C | both | partner | – | not_planned | not_planned |
| `skogsstyrelsen.burned_areas` | B | primary | nature | 1.2 | optional | planned |
| `skogsstyrelsen.rewetting_agreements` | B | primary | nature | 1.2 | optional | planned |
| `lansstyrelsen.lifetaiga_actions` | A | primary | nature | 1.2 | optional | planned |
| `slu.peat_map.v1` | B | complementary | nature, analysis | 1.2 | optional | planned |
| `skogsstyrelsen.standortsindex_sis` | B | complementary | analysis | 1.4 | optional | planned |
| `sca.data` | C | both | partner | – | not_planned | not_planned |
| `naturvardsverket.nmd2023` | B | complementary | nature, analysis | 1.4 | optional | planned |
| `naturvardsverket.vmi_vector` | B | complementary | nature | 1.2 | optional | planned |
| `sgu.soil_types_25_100k` | C | complementary | analysis | 1.4 | optional | planned |
| `sgu.soil_depth_model` | C | complementary | analysis | 1.4 | optional | planned |
| `sgu.groundwater_occurrences` | C | complementary | nature, analysis | 1.4 | optional | planned |
| `lansstyrelsen.vindbrukskollen_land` | C | complementary | analysis | – | not_planned | not_planned |
| `lansstyrelsen.actions_in_water` | B | primary | nature | 1.2 | optional | planned |
| `lansstyrelsen.ebh_external` | B | complementary | nature | 1.2 | optional | planned |
| `lansstyrelsen.gi_vg_small_waters` | C | complementary | nature | – | not_planned | not_planned |
| `lansstyrelsen.gi_vb_barrskog` | B | complementary | nature | 1.2 | optional | planned |
| `lansstyrelsen.life2taiga_burns` | A | primary | nature | 1.2 | optional | planned |
| `lansstyrelsen.vb_valuable_nature_areas` | B | complementary | nature | 1.2 | optional | planned |
| `lansstyrelsen.norrbotten_gi_wetland_analysis` | B | complementary | nature | 1.2 | optional | planned |
| `lansstyrelsen.vb_forest_value_tracts_west` | B | complementary | nature | 1.2 | optional | planned |
| `lansstyrelsen.windbrukskollen` | C | complementary | analysis | – | not_planned | not_planned |
| `scb.open_data` | C | complementary | analysis | – | not_planned | not_planned |
| `kolada.api` | C | complementary | analysis | – | not_planned | not_planned |
| `trafikverket.open_data` | C | complementary | traffic | – | not_planned | not_planned |
| `boverket.climate_database` | C | complementary | analysis | – | not_planned | not_planned |
| `msb.geodata` | C | complementary | traffic, nature | – | not_planned | not_planned |
| `kungjort.municipal_documents` | C | primary | authority | 1.5 | optional | planned |
| `lantmateriet.fastighetsindelning_direkt` | A | complementary | core | 1.0 | optional | planned |
| `skogsindustrierna.data` | C | both | partner | – | not_planned | not_planned |
| `nvr.wildlife_collisions` | A | primary | wildlife (äldre placeholder) | 1.1 (äldre placeholder) | optional | planned (se separat, onumrerat releasespår ovan) |
| `lansstyrelsen.elk_harvest_statistics` | A | primary | wildlife | 1.1 | optional | planned |
| `lansstyrelsen.elk_afo_boundaries` | B | complementary | wildlife | 1.1 | optional | planned |
| `trafikverket.miljoweb_landskap` | B | complementary | nature, analysis | 1.4 | optional | planned |
| `trafikverket.nvdb.wildlife_collision_frequency` | A | complementary | wildlife, traffic | 1.3 | optional | planned |
| `trafikverket.nvdb.road_network_lastkajen` | B | complementary | traffic | 1.3 | optional | planned |
| `lansstyrelsen.elk_management_areas` | C | complementary | wildlife | 1.1 | optional | deferred |
| `viltdata.kill_statistics` | B | primary | wildlife | 1.1 | optional | planned |
| `lansstyrelsen.fire_ban` | B | primary | traffic, nature | 1.3 | optional | planned |
| `polisen.events_official_api` | B | complementary | traffic | 1.3 | optional | planned |

### Kandidatspår som ännu saknar egen post i sources.yml

| Källspår | Föreslagen modul/version | Roll | Öppna frågor |
|---|---|---|---|
| Rovbase | Vilt v1.1, kandidat | Primär historisk källa | Kvalitetsvalidering, koordinatsystem, rättigheter och återkommande uttag ej verifierade |
| Brottsplatskartan | Trafik v1.3, kandidat | Primär händelsekälla | Separat insamlings- och historikspår från Polisens officiella API |

De två återstående kandidatspåren ingår inte i de 54 klassificerade registerposterna. Ortnamn är registrerad separat som `lantmateriet.ortnamn` för Core v1.0 som kompletterande platsreferens. Den exakta produkten har granskats enligt CC BY 4.0 med obligatorisk attribution. SCB:s 2026-crosswalk matchar samtliga 290 kommunkoder i den kontrollerade Ortnamn-källfilen. Sökindex, server-API och kundintegration är ännu inte produktionsintegrerade.

## 6. Kompletterande källrelationer och beroenden

- NVDB vägnät supports vägmatchning.
- Ortnamn supports/enriches platsbeskrivningar i polisens och andra händelseflöden.
- NVDB Viltolyckor contextualizes NVR och andra vilt-/trafikhändelser med aggregerad risk per vägsegment.
- Fastighetsgeometri supports koppling av observationer till bevakningsområden/fastigheter.
- Sentinel validates/contextualizes förändringssignaler; satellitförändring är inte automatiskt bevis för en specifik händelse.
- ÄFO-geometri supports visning av Älgdata per förvaltningsområde.
- NMD och andra naturreferenslager enrich/contextualize observationer men får inte presenteras som direkt observerade händelser.

Relationerna är föreslagna tills exakt käll-/lagerkoppling och metod har verifierats. Polisens kommun-/länscentrerade koordinater får inte matchas mot närmaste väg som om de vore olyckspositioner. NVR:s individuella händelser, NVDB:s aggregerade frekvensdata och Polisens notiser ska ha separata identiteter och historik.

## 7. Gemensam lanseringsgrind för varje version

En modul/version är inte ready_for_release förrän följande är dokumenterat och verifierat:

1. Användarbehov och konkret användningsfall.
2. Teknisk kedja: källa → komplett hämtning → validering → normalisering → matchning → användarvy → eventuell avisering.
3. Täckning och aktualitet: geografiskt scope, uppdateringstakt, senaste kompletta snapshot och kända luckor.
4. Historik: stabil identitet, jämförbara observationer, bevarade original och korrekt hantering av frånvaro.
5. Rättigheter: teknisk åtkomst, kommersiell användning, historisk lagring, bearbetning, kundvisning och distribution bedömda separat.
6. Kvalitet och osäkerhet: observerat, registrerat, modellerat, beräknat och prognostiserat hålls isär.
7. Säkerhet och integritet: behörigheter, personuppgifter, sekretess och användardata hanteras korrekt.
8. Drift och återställning: övervakning, felhantering, backup och restore testade.
9. Användbarhet: kärnflödet fungerar på mobil och dator och begränsningar är synliga.
10. Dokumentation: källstatus, releasebeslut, evidens och nästa steg uppdaterade.

Ofullständiga körningar får aldrig orsaka falska borttagningar. Första baslinjen får aldrig generera historiska larm. Kundaviseringar får inte aktiveras enbart för att release_status är planned.

## 8. Besluts- och ändringsregler

- Ändring av target_release ska motiveras av användarvärde, beroenden, teknisk beredskap eller rättighetsläge.
- Ny källa registreras en gång; återanvändning uttrycks via moduler och verifierade relationer.
- Källposter raderas inte bara för att de saknar planerad release.
- Källornas tekniska status och rättighetsbedömning får inte härledas från produktprioritet.
- Produktbeslut dokumenteras här och relevanta registerändringar i sources.yml.
- Releaseplanen omprövas vid produktöversyn och när väsentlig evidens tillkommer.
- P0–P3 i den tekniska roadmapen fortsätter gälla parallellt.

## 9. Nästa konkreta arbetssteg

1. Bekräfta v1.0:s obligatoriska användarflöde och den första skarpa händelsetypen.
2. Verifiera vilken del av Fastighetsindelning Direkt som behövs och behåll manuell geometri som reserv.
3. Slutför källornas rättighets- och kundvisningsgrindar för v1.0.
4. Kör hela händelsekedjan med test-/pilotdata innan verkliga kundaviseringar aktiveras.
5. Behandla v1.1–v1.5 som planeringshypoteser tills respektive modul passerat lanseringsgrinden.


### Versionskanaler (ägarriktning 2026-12-24; separat från produktversionsordning)

Ägaren förtydligar att endast icke-skarpa prototyper finns idag; framtida beta och skarp ska kunna existera samtidigt, med möjlighet till en tredje privat releasekandidat (RC) för tester, kontroller och kvalitetsgranskning. Se [PM-035 versionskontrakt och uppdaterad plan](PM_035_VISUAL_DIRECTION_20261223.md#versionskanaler--beta-möjlig-releasekandidat-och-skarp-2026-12-24). RC som logiskt fryst revisionsbundet granskningssteg rekommenderas; en permanent separat RC-driftmiljö är ännu inte beslutad. Produktversioner 1.0–1.5 och tidigare webb-först-beslut ändras inte. Samma godkända artefakt föreslås befordras från RC till skarp efter separat kvalitet-, rättighet-, säkerhet-, drift- och ägargrind; ny revision kräver ny granskning. Beta ändrar inte skarp drift. Inga domäner, miljöer, kunddataåtkomster, publiceringar eller nya release-/driftmandat här.
