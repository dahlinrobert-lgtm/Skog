# Skogsstyrelsen Satellitdata 2.0 – katalogdatum och proveniensgranskning

**Kontrolldatum:** 2026-12-09  
**Typ:** Read-only metadataanalys av redan hämtat GitHub Actions-artifact.  
**Tjänst:** `Publikt/Satellitdata_2_0/ImageServer`

## Underlag och reproducerbarhet

- Workflow: [Sentinel – Skogsstyrelsen ImageServer metadata probe #9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104).
- Artifact: [sentinel-sks-imageserver-metadata](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104/artifacts/16078679375), ID `16078679375`.
- ZIP-storlek: 3 322 byte; GitHub Actions SHA-256: `5969d35023613890911aeda8c4acf8ec6106e92ca168820e638e74e139ea7c7a`.
- Extraherad JSON: 21 795 byte; SHA-256: `04ccd53e4662c52170613b3f4b39934706c5c1decfd53168554f08abec04ae67`.
- JSON-genereringstid: `2026-12-07T16:18:18.942822Z`.
- Tjänsten returnerade HTTP 200. Katalogfrågan gav 22 poster och inventeringen gav 22/22 med `exceededTransferLimit=false` och `matches_catalog_count=true`.
- Alla 22 poster har `Category=1` (Primary), `ProductName=Analysmosaik` och `Dataset_ID=Primary`.
- `raster_export_performed=false`. Ingen rasterexport, pixelhämtning eller Azure-write ingick i denna analys.

## Fältsemantik som faktiskt är verifierad

ImageServerns fältdefinitioner anger:

| Fält | ArcGIS-typ | Alias | Verifierat innehåll |
|---|---|---|---|
| `ImageYear` | `esriFieldTypeSmallInteger` | Image Year | Ett årtal, 2004–2025; ett katalogobjekt per år |
| `ProductionDate` | `esriFieldTypeDate` | Production Date | Epoch-millisekundvärde som kan avkodas till ett datum |
| `Mission` | `esriFieldTypeString` | Mission | Textvärden som SPOT, LANDSAT och Sentinel-2-varianter |
| `Dataset_ID` | `esriFieldTypeString` | Dataset_ID | `Primary` för samtliga 22 objekt |
| `Name` | `esriFieldTypeString` | Name | Årsvisa `.dim`-namn, exempelvis `Mosaik2025.dim` |

Den tekniska beskrivningen från Skogsstyrelsen (2023-08-17) dokumenterar årsvisa satellitdata från 2004 och framåt, 10 × 10 m upplösning, samt att års-rasterfunktionen `SatellitdataXXXX` väljer data för ett specifikt år. Dokumentet definierar inte `ProductionDate`, `ImageYear` eller `Mission` som katalogfält.

## Samtliga katalogdatum

Alla epoch-värden har konverterats från millisekunder sedan Unix epoch till UTC. De levererades med klockslag 00:00:00 UTC.

| ImageYear | OBJECTID | Mission (råvärde) | ProductionDate UTC |
|---:|---:|---|---|
| 2004 | 22 | SPOT | 2005-02-01 |
| 2005 | 23 | SPOT | 2005-11-03 |
| 2006 | 24 | SPOT | 2006-12-05 |
| 2007 | 25 | SPOT | 2008-03-04 |
| 2008 | 26 | SPOT | 2008-10-15 |
| 2009 | 27 | LANDSAT | 2009-10-06 |
| 2010 | 28 | SPOT | 2010-10-19 |
| 2011 | 29 | SPOT | 2011-12-06 |
| 2012 | 30 | SPOT | 2012-12-18 |
| 2013 | 31 | SPOT | 2013-11-07 |
| 2014 | 32 | LANDSAT | 2014-11-17 |
| 2015 | 33 | LANDSAT | 2015-11-18 |
| 2016 | 34 | SENTINEL2A | 2016-12-02 |
| 2017 | 35 | SENTINEL-2A | 2017-10-24 |
| 2018 | 36 | SENTINEL-2A | 2019-01-15 |
| 2019 | 37 | SENTINEL-2A | 2019-12-05 |
| 2020 | 38 | SENTINEL-2A | 2020-11-16 |
| 2021 | 39 | SENTINEL-2B | 2021-11-19 |
| 2022 | 40 | SENTINEL-2A | 2022-11-27 |
| 2023 | 41 | SENTINEL-2A | 2023-12-06 |
| 2024 | 42 | SENTINEL-2A | 2024-12-16 |
| 2025 | 43 | SENTINEL-2C | 2025-12-19 |

## Resultat och tolkning

- 22 av 22 katalogobjekt har ett ifyllt `ProductionDate`.
- 19 datum ligger i samma kalenderår som `ImageYear`.
- 3 datum ligger i kalenderåret efter `ImageYear`: 2004 → 2005-02-01, 2007 → 2008-03-04 och 2018 → 2019-01-15.
- Samtliga datum är lagrade vid 00:00 UTC; inget klockslag för satellitpassage eller exponering finns i fältvärdet.
- Tjänstens beskrivning säger att den tillhandahåller molnfria mosaiker från Lantmäteriets Saccess-arkiv. Katalogobjekten är därmed årsvisa mosaikprodukter, inte en inventering av alla enskilda källscener.

**Bedömning:** Mönstret är förenligt med att `ProductionDate` avser produktion/framställning av årsprodukten eller en katalogprodukt och inte ett individuellt satellitförvärv. De tre datumen i efterföljande kalenderår visar att fältet inte säkert kan användas som acquisition date för `ImageYear`. Detta är en välgrundad hypotes utifrån fältnamn, alias, årsobjektens struktur och värdemönster – inte en verifierad definition från Skogsstyrelsen.

`ImageYear` bör tills vidare behandlas som årsangivelsen för respektive mosaikobjekt, inte som en exakt observationstidpunkt. `Mission` bör behandlas som katalogens råa missionsetikett. Det finns inget belägg i den granskade specifikationen att värdet är en fullständig lista över samtliga källscener eller satelliter som bidrar till alla pixlar i mosaiken. Bevara därför råa värden; normalisera inte stavningsskillnader som `SENTINEL2A` och `SENTINEL-2A` i rådata.

### Rimlighetskontroll mot bildreferenser i utförd-avverkning-underlaget

En begränsad lokal kontroll av datumsträngar i källfälten `Forebild` och `Efterbild` visar bland annat följande exempel. Jämförelsen ställer datum som är inbäddade i bildreferenser mot katalogens `ProductionDate` för motsvarande ImageYear:

| Datumtoken i bildreferens | Katalogens ProductionDate samma år | Skillnad |
|---|---|---:|
| 2016-07-21 | 2016-12-02 | 134 dagar |
| 2017-07-01 | 2017-10-24 | 115 dagar |
| 2018-06-24 | 2019-01-15 | 205 dagar |
| 2022-09-05 | 2022-11-27 | 83 dagar |
| 2024-05-28 | 2024-12-16 | 202 dagar |

Datumtokenen är avlästa ur identifierare i källfälten; de har inte i denna kontroll verifierats mot varje ursprunglig scenmetadataresurs. Exemplen är en rimlighetskontroll, inte en identifiering av att just dessa scener ingår i den årsvisa mosaiken. De visar ändå varför katalogens `ProductionDate` inte ska användas som ersättning för de källspecifika bilddatumen.

I ett av de granskade källparen finns en Sentinel-2B-referens för 2017, medan katalogens årsobjekt för 2017 har `Mission=SENTINEL-2A`. Eftersom pixel-/scenproveniens inte har hämtats kan detta inte klassas som en konflikt. Det understryker att katalogens `Mission` inte får antas vara en fullständig scenlista.

## Kopplingen till tekniska PDF:ens metadataindex

Skogsstyrelsens tekniska beskrivning anger att band 4 är ett metadataindex: pixelvärdet motsvarar `mosaic_index` i `.dim`-metadatafilen under `Dataset_Sources/Source_Information`. Detta ger en dokumenterad metodväg för att spåra rasterpixel till källmetadata.

Det som ännu inte har hämtats är själva `.dim`-källmetadata eller pixelvärden för band 4. För att identifiera källscen, förvärvsdatum och sensor per plats behöver man få tag i mappningen från `mosaic_index` till `Source_Information`. Att läsa band 4 via ImageServer skulle innebära en raster-/pixelbegäran och ingår inte i denna read-only katalogmetadataanalys.

## Nästa steg

1. Begär skriftlig definition från Skogsstyrelsens produktägare/support av `ProductionDate`, `ImageYear` och `Mission`, inklusive om `ProductionDate` är produktionsdatum för mosaiken.
2. Begär en metadata-only väg till `.dim`-filernas `Dataset_Sources/Source_Information` och mappningen mellan `mosaic_index` och källscenmetadata. Fråga om denna metadata kan tillhandahållas utan rasterexport.
3. Bekräfta om `Mission` anger primär sensor, dominerande sensor, en godtycklig katalogetikett eller något annat.
4. Klarlägg separat villkor för intern analys, lagring av härledda resultat och kommersiell kundvisning.
5. Gör ingen raster-/pixelbegäran eller kör `Forandringsanalys` förrän separat uttryckligt godkännande finns för ett avgränsat metodtest.

## Källor

- Skogsstyrelsen, *Satellitdata_2_0 – teknisk specifikation*, 2023-08-17: https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-satellitdata-2---teknisk-beskrivning.pdf
- Skogsstyrelsen Satellitdata 2.0 ImageServer: https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Satellitdata_2_0/ImageServer
- Livekataloginventering: [docs/SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md](SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md)
- SLU/NFI-katalogkoppling: [docs/SLU_NFI_IMAGESERVER_CATALOG_MAPPING_2026-12-09.md](SLU_NFI_IMAGESERVER_CATALOG_MAPPING_2026-12-09.md)
