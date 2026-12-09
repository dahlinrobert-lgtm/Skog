# Sentinel och bildtolkning – metod- och datakällsinventering

**Kontrolldatum:** 2026-12-07  
**Status:** Read-only dokumentationsinventering. Ingen rasterhämtning, bildexport, pixelanalys, modellträning, Azure-write eller produktionsändring har utförts.

## 1. Viktig slutsats om Skogsstyrelsens AI-arbete

Skogsstyrelsens årsredovisning 2023 beskriver AI-arbete med satellitbilder, ortofoton och drönarbilder samt en lokal miljö för modellträning. Myndigheten skriver uttryckligen att AI i deras försök inte gav några större fördelar för att upptäcka avverkningar jämfört med traditionella metoder, men att AI kan hjälpa till att hitta gallringar. Träningsdata byggdes genom visuell tolkning eller annan information.

Detta är en viktig metodsignal, men inte en fullständig teknisk beskrivning av deras produktionsmodell för lagret Utförda avverkningar. Vi ska därför inte beskriva lagret som en AI-tolkning av flygbilder. Den publicerade produktbeskrivningen för Utförda avverkningar säger att lagret bygger på satellitbilders skillnadsanalys. AI-arbetet i årsredovisningen omfattar flera bildtyper och flera skogliga uppgifter, och kan inte utan ytterligare belägg kopplas direkt till varje utförd-avverkning-objekt.

**Konsekvens:** Skogsspan ska benchmarka traditionell förändringsanalys först för slutavverkning och separat undersöka AI/klassificering för gallring och svårare förändringar. AI ska inte antas vara bättre bara för att det är AI.

Källa: Skogsstyrelsens årsredovisning 2023, s. 84–85: https://www.skogsstyrelsen.se/globalassets/om-oss/var-verksamhet/arsredovisning/arsredovisning-2023.pdf

## 2. Skogsstyrelsens Satellitdata 2.0 – verifierad teknisk specifikation

Skogsstyrelsens tekniska beskrivning (2023-08-17) dokumenterar ArcGIS ImageServer:

`https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Satellitdata_2_0/ImageServer`

Verifierade specifikationsuppgifter:

- Årsvisa satellitdata från 2004 och framåt.
- 10 × 10 meters upplösning.
- Band 1 RED, band 2 NIR, band 3 SWIR1.
- Band 4 metadataindex som motsvarar `mosaic_index` i metadatafilen.
- Band 5 molnmask; pixelvärde 1 betyder molnfritt och 255 betyder molnigt.
- Rasterfunktion `NDVI_NoColour` beräknar NDVI.
- Rasterfunktionen `Forandringsanalys` jämför två tidpunkter och returnerar 8-bitars data: band 1 differens, band 2 metadata för äldsta bilden och band 3 metadata för yngsta bilden.
- Förändringsfunktionen tar `first` och `last` som bildobjekt-ID, `marktyp` (Skogsmark, Produktiv, Improduktiv eller Allt) och `difftyp` (SWIR1, RED eller NDVI).
- `SKS_Lov` finns som rasterfunktion för att plocka fram grovt löv i kombination med diameterskiktet i Skogliga grunddata.

Källa: Skogsstyrelsen, *Satellitdata_2_0 – teknisk specifikation*, 2023-08-17: https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-satellitdata-2---teknisk-beskrivning.pdf

### Bedömning för Skogsspan

Detta är en mycket relevant jämförelsekandidat eftersom tjänsten redan erbjuder ett myndighetsdefinierat förändringsmått med SWIR1, RED och NDVI. Den kan användas som:
1. referensimplementation att förstå och benchmarka,
2. potentiellt datakälla för begränsade jämförelser,
3. möjlig källa till bild-/mosaikmetadata som kan hjälpa oss förstå bildpar.

Men den är årsvis beskriven och är inte automatiskt likvärdig med en scen-för-scen-tidsserie från Sentinel-2 STAC. Den dokumenterade tekniska specifikationen bevisar inte i sig att tjänsten exponerar exakta acquisition timestamps, fullständiga källscen-ID:n, bildparens användbarhet för varje polygon eller att tjänsten får användas för alla kommersiella ändamål. Dessa frågor måste kontrolleras mot aktuell tjänstemetadata och produktvillkor innan användning.

Under denna inventering gick det inte att hämta tjänstens live ArcGIS JSON-metadata via webbåtkomsten. Endpoints och rasterfunktioner ovan är därför verifierade mot den publicerade PDF-specifikationen, inte genom ett färskt liveanrop till ImageServer.

### Kompletterande jämförelsekälla: Årliga förändringsbilder

Skogsstyrelsen har också en separat produkt, **Årliga förändringsbilder**, som inte ska blandas ihop med Satellitdata 2.0 eller lagret Utförda avverkningar. Produktbeskrivningen (2023-06-20) anger:

- Årsvisa differenser mellan mosaiker från två på varandra följande år.
- Variablerna Röd (10 m), SWIR1 (20 m) och NDVI (10 m).
- Tillhörande metadata beskriver datum för före- och efterbild.
- Metadatafält: `DN`, `ImageDate` (bilddatum), `Mission` (satellit), `GridRef` (ursprunglig satellitscen) och `Instrument`.
- Den första leveransen omfattade årspar 2004–2005 till 2015–2016 samt 2017–2018 till 2021–2022; produktbeskrivningen från 2023 säger att den underhålls årligen när nya mosaiker finns.
- Rasterdata är komprimerade till 8 bitar, vilket innebär förlust av digitala nivåer. Produktbeskrivningen anger att Sentinel-2-data är fritt tillgängliga och att mosaikerna kan återskapas med hjälp av metadata.

Detta är särskilt intressant för vår referensgranskning: `ImageDate`, `Mission` och `GridRef` kan ge en verifierbar väg från en förändringsbilds geometri till ursprunglig satellitscen och datum. Det kan hjälpa oss förstå bildurval och källscener bakom förändringssignalerna. Men produkten är årsvis och dess metadata är inte automatiskt identiska med `Forebild`/`Efterbild` i Utförda avverkningar. En sådan koppling måste bevisas via ID-/datum-/tile-matchning.

Källa: Skogsstyrelsen, *Årliga förändringsbilder – produktbeskrivning*, 2023-06-20: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-arliga-forandringsbilder---produktbeskrivning.pdf

Skogsstyrelsens aktuella REST-översikt anger dessutom att ett separat API för molninformation i Sentinel-2 används för att underlätta val av bilder i förändringsanalyser. Det bör inventeras tillsammans med ImageServern, eftersom molnandel och täckning är avgörande för faktisk observerbarhet per polygon. Översikten anger att Skogsstyrelsens producerade geodata som huvudregel är CC0 om inget annat anges, men exakt produkt/lager och tjänstevillkor ska ändå kontrolleras. Källa: https://www.skogsstyrelsen.se/rest

## 3. Befintligt Sentinel-stöd i Skog-repot

Kontrollerat mot GitHub `main` den 2026-12-07:

- `scripts/monitor.py` frågar Copernicus Data Space STAC för `sentinel-1-grd` och `sentinel-2-l2a`.
- Katalogsökningen följer `rel=next`-pagination, sparar `acquired_at` och `published_at` separat och lagrar kompakta scenmetadata.
- Den befintliga sökningen är begränsad till Gräsmyr-konfigurationen i `config/area.json`, med 10 km radie och historikfönster som standard 550 dagar. Den är en katalogmonitor, inte en pixelbaserad analys.
- `data/scene_index.json` innehåller 400 scenposter: 200 Sentinel-1 GRD och 200 Sentinel-2 L2A. Registrerade acquisition dates sträcker sig från 2026-04-15 till 2026-11-30 i den kontrollerade main-versionen.
- `scripts/analyze_changes.py` jämför planerade anmälningspolygoner med Skogsstyrelsens utförd-avverkning-arkiv genom geometriöverlapp och tidsmässiga rimlighetsfilter. Den är diagnostik för referenshändelser, inte bildtolkning av Sentinel-raster.
- `scripts/analyze_harvest_scan_intervals.py` jämför utförd-avverkning-polygoner med metadata för laserskanningsomdrev. Den är inte en flygbilds- eller Sentinel-klassificerare.
- `data-platform/config/sources.yml` har redan en Copernicus Sentinel-källpost med kommersiell användning av Sentinel-data markerad som tillåten, med förbehåll för gällande villkor, attribution, kvoter och att andra portalprodukter bedöms separat.

Det finns därmed en fungerande katalog-/metadataingång, men ingen verifierad komplett rasterbaserad förändringsanalys eller tränad avverkningsmodell i den granskade koden.

## 4. Flygbilder och ortofoton

Riktad kodsökning i main hittade ingen implementerad ortofoto-/flygbildsconnector, ingen bildbank med ortofoton och ingen tränad modell för avverkningsklassificering. Befintliga referenser till ortofoto är huvudsakligen dokumentationsomnämnanden. Skogsstyrelsens AI-årsredovisning visar att myndigheten har arbetat med ortofoton, men ger inte i sig åtkomst till deras träningsdata, modellvikter eller produktionspipeline.

Följande måste utredas innan flygbilder blir ett analysunderlag:
- exakt leverantör, produkt, täckning och bilddatum,
- geometrisk upplösning och radiometrisk kvalitet,
- om historiska bildversioner finns,
- användningsrätt för intern analys, modellträning, härledda resultat, lagring och kommersiell kundvisning,
- hur bilddatum och ortorektifiering dokumenteras.

Lantmäteriets eller annan leverantörs tekniska åtkomst får inte tolkas som automatisk rätt till modellträning eller kundvisning. Ingen flygbild har hämtats i denna inventering.

## 5. Rekommenderad metodmatris

Den separata produkten Årliga förändringsbilder ska tas med som historisk benchmark och som metadataingång till bilddatum/scenreferenser. Den är inte en ersättning för tätare Sentinel-2-tidsserier.

| Metod | Primär användning | Styrka | Viktig risk/begränsning | Prioritet |
|---|---|---|---|---|
| Sentinel-2 spektral differens (SWIR1, RED, NDVI/NDMI/NBR) | Slutavverkning | Fysikaliskt begriplig och mätbar förändringssignal | Moln, snö, säsong, skuggor och blandade pixlar | 1 |
| Skogsstyrelsen Satellitdata 2.0 `Forandringsanalys` | Benchmark för myndighetens metod | Färdig funktion med SWIR1/RED/NDVI och metadataindex | Årsvisa mosaiker; live-metadata, tidsupplösning och rättigheter måste verifieras | 1 |
| Sentinel-1 GRD tidsserie | Kompletterande förändringssignal | Fungerar oberoende av optiska moln | Fukt, snö/tjäle, vind, infallsvinkel och speckle påverkar signalen | 2 |
| Regelbaserad kombination | Robust beslutssignal | Transparent och lätt att felsöka | Kräver kalibrerade trösklar och giltig observabilitet | 2 |
| Random Forest / gradient boosting på pixel- och objektsmått | Klassificering av förändringskandidater | Fungerar med begränsad träningsmängd och förklarbara variabler | Träningsdataurval och geografisk läckagebias | 3 |
| CNN/segmenteringsmodell på ortofoto eller satellitbildspar | Gallring och komplexa objekt | Kan använda spatial kontext och högre detalj | Kräver många, varierade och licensmässigt användbara etiketter | 4 |

Prioriteringen är en plan för experiment, inte ett resultat eller beslut om slutlig produktionsmodell.

## 6. Första reproducerbara experimentet

Föreslagen ordning:

1. Slutför metadata-/semantikverifieringen av `Forebild` och `Efterbild` i utförd-avverkning-lagret mot officiell Sentinel-2 STAC. Kontrollera exakt produkt-ID, collection, acquisition datetime, MGRS-tile och geospatial täckning.
2. Välj ett litet stratifierat urval av referenspolygoner med olika storlekar, skogstyper, årstider och `KallaDatum`-kategorier. Behåll även undantagsfall.
3. Bygg en referensetikett med tre nivåer: manuellt verifierad avverkning, sannolik referens och osäker/ej bedömbar. Skogsstyrelsens `Avvdatum` ska vara källrapporterat datum med proveniens, inte automatiskt exakt starttid.
4. Hämta endast de nödvändiga Sentinel-observationerna efter separat godkänd och avgränsad rasteråtkomst. Börja med två eller tre bildpar per polygon, inte en nationell rasterbatch.
5. Beräkna enkla, reproducerbara pixelmått: giltig pixelandel, moln-/skugg-/snöandel, median och spridning för RED, NIR, SWIR1, NDVI, NDMI och NBR, samt differenser mellan före- och efterobservation.
6. Jämför samma fall med Skogsstyrelsens `Forandringsanalys` (SWIR1, RED, NDVI) när live-tjänstens metadata, bildval och rättigheter har verifierats.
7. Testa därefter Sentinel-1 tidsseriemått och en enkel klassificerare. AI/CNN får komma senare när etiketter och tränings-/testuppdelning håller.
8. Utvärdera med geografiskt och tidsmässigt separerade testfall. Rapportera precision, recall, falska positiva per 100 km²/100 polygoner, arealavvikelse, minsta detekterbara areal och fördröjning till första giltiga signal. Redovisa resultat per säsong, skogstyp och storleksklass.

Undvik att samma avverkningshändelse eller närliggande bildtile förekommer både i träning och test. Annars riskerar resultatet att överskatta generaliseringsförmågan.

## 7. Säkerhets- och proveniensgrindar

- Ingen rasterhämtning, bildexport, modellträning, Azure-write, schemaläggning eller kundvisning ingår i denna inventering.
- Skogsstyrelsens årsredovisning och tekniska PDF beskriver metoder/tjänster; de ger inte automatiskt Skogsspan rätt att använda myndighetens interna träningsdata eller modell.
- Copernicus Sentinel-data har separat öppen datapolicy. Den policyn omfattar inte automatiskt andra produkter eller tjänster som finns på Copernicus Data Space.
- Bevara källbildens scen-/objekt-ID, collection, acquisition time, publicering/tillgänglighetstid, processing baseline, assetversion och checksumma där tillgängligt.
- Varje analysresultat ska knytas till algoritmversion, parameteruppsättning, polygonversion, maskversion och referensdataversion.
- Saknad/otillräcklig bild ska klassas som `insufficient_observation`, aldrig som ingen förändring.
- Första baslinjen får inte generera historiska larm. Nya metoder får skapa nya versionsmärkta resultat; de får inte skriva över äldre observationer.

## 8. Källor

- Skogsstyrelsen, *Årliga förändringsbilder – produktbeskrivning* (2023-06-20): https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-arliga-forandringsbilder---produktbeskrivning.pdf
- Skogsstyrelsens REST-tjänsteöversikt (kontrollerad 2026-12-07): https://www.skogsstyrelsen.se/rest
- Skogsstyrelsen, *Satellitdata_2_0 – teknisk specifikation* (2023-08-17): https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-satellitdata-2---teknisk-beskrivning.pdf
- Skogsstyrelsen, *Årsredovisning 2023*, s. 84–85: https://www.skogsstyrelsen.se/globalassets/om-oss/var-verksamhet/arsredovisning/arsredovisning-2023.pdf
- Copernicus Data Space, STAC-dokumentation: https://documentation.dataspace.copernicus.eu/APIs/STAC.html
- Copernicus Data Space, API-översikt: https://documentation.dataspace.copernicus.eu/APIs.html
- Skogsstyrelsen, *Utförda avverkningar – produktbeskrivning* (2026-01-13): https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/utforda-avverkningar---produktbeskrivning.pdf


## 9. Liveinventering av Satellitdata 2.0 ImageServer (2026-12-07)

Den tidigare inventeringen baserades på publicerad PDF eftersom live ArcGIS JSON då inte kunde hämtas. Detta är nu supersederat av den autentiserade, read-only-proben [#47864608104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104). Count och full inventory matchar: 22/22 poster, ingen transfer-limit.

Katalogen innehåller en primär Analysmosaik per år 2004–2025. Mission-fältet visar SPOT 2004–2008 och 2010–2013, LANDSAT 2009 och 2014–2015 samt Sentinel-2 2016–2025. Råa missionvärden inkluderar både `SENTINEL2A` och `SENTINEL-2A`; bevara originalsträngarna.

Live metadata anger 10 m, fem band, U8 och EPSG:3006. 29 rasterfunktioner returnerades. `Forandringsanalys` har live-help för `first`, `last`, `marktyp` (Skogsmark/Produktiv/Improduktiv/Allt) och `difftyp` (SWIR1/RED/NDVI). Tjänsten har årsvisa mosaikfunktioner från 2004 till 2025.

Viktiga begränsningar:
- `ProductionDate` är ett ArcGIS date-fält men dess semantik är inte fastställd som acquisition time.
- Katalogen listar mosaikobjekt, inte verifierade enskilda scener eller MGRS-tile-/produkt-ID:n.
- Ingen kataloggeometri, rasterpixel eller export hämtades.
- Katalogens fullständighet gäller just ImageServerns katalog och bevisar inte fullständighet i ursprungliga satellitarkiv.
- Sentinel-1 saknas i denna tjänstekatalog och hanteras fortsatt separat via Copernicus STAC.

Fullständig objektlista, service metadata, funktionssemantik och nästa steg finns i `docs/SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md`.

## 10. Uppföljning: datumsemantik och källproveniens i Satellitdata 2.0 (2026-12-09)

Det ursprungliga katalogartifactet har analyserats i [ProductionDate-granskningen](SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md). 22/22 katalogobjekt har datumvärden. Nitton `ProductionDate` ligger i samma kalenderår som `ImageYear`, tre i efterföljande år; alla har tid 00:00 UTC. Fältet är ett ArcGIS Date-fält med alias `Production Date`, men den tekniska PDF:en ger ingen formell definition. Mönstret talar för produkt-/mosaikdatum snarare än enskilt satellitförvärv; detta är fortfarande en hypotes.

PDF:ens band 4 (`MosaicIndex`) är enligt specifikationen en pixelbaserad `mosaic_index` som pekar mot `Dataset_Sources/Source_Information` i `.dim`-metadata. Det är nästa proveniensspår för att knyta en plats/pixel till ursprunglig källbild. Ingen pixelbegäran gjordes i denna uppföljning. En metadata-only export av källmappningen bör efterfrågas först.
