# Skogsstyrelsen Satellitdata 2.0 – livekataloginventering

**Kontrolldatum:** 2026-12-07  
**GitHub Actions-körning:** [Sentinel – ImageServer metadata probe #47864608104](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47864608104)  
**Körningens commit:** `7f30b2d22db32424d347f39328800cfc63d1725d`  
**Artifact:** `sentinel-sks-imageserver-metadata` (SHA-256 `5969d35023613890911aeda8c4acf8ec6106e92ca168820e638e74e139ea7c7a`)  
**Status:** Live metadataanrop verifierade. Ingen rasterexport eller pixelhämtning.

## Sammanfattning

Den autentiserade, read-only-proben nådde Skogsstyrelsens ImageServer och fick HTTP 200 för tjänstemetadata, rasterfunktionsmetadata, katalogantal och full kataloginventering.

- Katalogens count-fråga returnerade **22**.
- Inventeringsfrågan returnerade **22 av 22** katalogobjekt.
- `exceededTransferLimit=false` och `matches_catalog_count=true`.
- Samtliga 22 objekt har `Category=1` (Primary), `ProductName=Analysmosaik` och `Dataset_ID=Primary`.
- Katalogen täcker åren **2004–2025**, med en registrerad mosaik per år.
- Mission-fältet visar SPOT, LANDSAT och Sentinel-2-varianter. Inga Sentinel-1-poster finns i denna kataloginventering.
- Rasterfunktionslistan innehåller **29** funktioner, däribland `Forandringsanalys`, årsvisa `Satellitdata2004`–`Satellitdata2025`, NDVI-funktioner och segmentering.

Körningen läste endast JSON-metadata. `raster_export_performed=false`; inga pixeldata begärdes, inga filer skrevs till Azure och inga kundfunktioner aktiverades.

## Tjänstemetadata

Live-responsen anger:

| Egenskap | Värde |
|---|---|
| ImageServer | `Publikt/Satellitdata_2_0` |
| Beskrivet innehåll | Satellitdata 2004–2025 |
| Datakälla | Mosaic Dataset |
| Pixeltyp | U8 |
| Band | 5 |
| Pixelstorlek | 10 × 10 m |
| Referenssystem | EPSG:3006 |
| Utbredning | xmin 245100, ymin 6111270, xmax 927920, ymax 7672350 |
| Capabilities | Image, Metadata, Catalog, Mensuration |
| maxRecordCount | 2000 |
| maxMosaicImageCount | 20 |
| maxDownloadImageCount | 50 |
| maxDownloadSizeLimit | 2048 |

Tjänstbeskrivningen anger arkiv från 2004 till 2025 och senaste publiceringsdatum 2026-01-21 13:54:09. Publiceringsdatumet är inte ett bevis på att det finns en mosaik för 2026.

Den publicerade tekniska specifikationen beskriver band 1–3 som RED/NIR/SWIR1, band 4 som metadataindex och band 5 som molnmask. Det är produktdokumentationens bandsemantik; den här metadata-proben hämtade inte pixelvärden för att verifiera den.

## Fullständig kataloglista

Alla poster nedan kom från samma fullständiga metadatafråga. `ProductionDate` är källans epoch-millisekundvärde och ska inte utan ytterligare källsemantik tolkas som satellitens acquisition time.

| ImageYear | OBJECTID | Name | Mission |
|---:|---:|---|---|
| 2004 | 22 | Mosaik2004.dim | SPOT |
| 2005 | 23 | Mosaik2005.dim | SPOT |
| 2006 | 24 | Mosaik2006.dim | SPOT |
| 2007 | 25 | Mosaik2007.dim | SPOT |
| 2008 | 26 | Mosaik2008.dim | SPOT |
| 2009 | 27 | Mosaik2009.dim | LANDSAT |
| 2010 | 28 | Mosaik2010.dim | SPOT |
| 2011 | 29 | Mosaik2011.dim | SPOT |
| 2012 | 30 | Mosaik2012.dim | SPOT |
| 2013 | 31 | Mosaik2013.dim | SPOT |
| 2014 | 32 | Mosaik2014.dim | LANDSAT |
| 2015 | 33 | Mosaik2015.dim | LANDSAT |
| 2016 | 34 | Mosaik2016.dim | SENTINEL2A |
| 2017 | 35 | Mosaik2017.dim | SENTINEL-2A |
| 2018 | 36 | Mosaik2018.dim | SENTINEL-2A |
| 2019 | 37 | Mosaik2019.dim | SENTINEL-2A |
| 2020 | 38 | Mosaik2020.dim | SENTINEL-2A |
| 2021 | 39 | Mosaik2021.dim | SENTINEL-2B |
| 2022 | 40 | Mosaik2022.dim | SENTINEL-2A |
| 2023 | 41 | Mosaik2023.dim | SENTINEL-2A |
| 2024 | 42 | Mosaik2024.dim | SENTINEL-2A |
| 2025 | 43 | Mosaik2025.dim | SENTINEL-2C |

Missionsträngarna är återgivna som de levererades. Exempelvis förekommer både `SENTINEL2A` och `SENTINEL-2A`; normalisera inte originalvärdet i råarkivet. En separat härledd normaliserad kolumn kan skapas senare med bevarat originalvärde.

## Rasterfunktioner och förändringsanalys

Proben identifierade 29 rasterfunktioner. Viktigast för metodjämförelsen är:

- `Forandringsanalys`: jämför två bildobjekt och returnerar 8-bitars data. Beskrivningen anger band 1 = differens, band 2 = metadata för äldsta bilden och band 3 = metadata för yngsta bilden.
- Parametrar enligt funktionens live-help:
  - `first`: objekt-ID för äldsta bilden (obligatoriskt).
  - `last`: objekt-ID för yngsta bilden (obligatoriskt).
  - `marktyp`: Skogsmark (standard), Produktiv, Improduktiv eller Allt.
  - `difftyp`: SWIR1 (standard), RED eller NDVI.
- `NDVI_Colour` och `NVDI_NoColour`: NDVI-funktioner; den senare beskrivs som 16-bitars med intervall −1000 till +1000.
- Årsfunktioner finns för 2004–2025.

Detta visar att tjänsten exponerar årsvisa mosaikobjekt och en färdig förändringsfunktion. Det visar **inte** att årsobjekten motsvarar enskilda satellitscener eller att `ProductionDate` är acquisition time. Det visar inte heller vilken mosaik-/scenkomposition som ligger bakom varje årsobjekt.

## Metodkonsekvenser

1. **Använd tjänsten som historisk benchmark, inte som tät operativ tidsserie.** En årsvis mosaikkatalog kan ge lång historik men inte i sig ge sex-/tolvdagarsobservationer.
2. **Sentinel-2 börjar i katalogen 2016.** Åren 2004–2015 kommer från SPOT/LANDSAT och måste behandlas som andra sensorer med andra egenskaper.
3. **Sentinel-1 saknas i denna ImageServer-katalog.** Behåll Copernicus Sentinel-1 GRD som separat kompletterande källa.
4. **Bevara missionens råa stavning.** Normalisering ska ske i härledda fält och versionsmärkas.
5. **Knyt inte `ProductionDate` till acquisition time ännu.** Nästa semantiksteg är att fråga Skogsstyrelsens produktdokumentation/support eller hitta metadata som uttryckligen anger vad fältet betyder.
6. **Testa inte förändringsfunktionen på kunddata eller genom export i denna fas.** Ett senare metodtest måste först ha separat godkännande för raster-/bildhämtning, produktvillkor och ett litet definierat referensurval.

## Begränsningar och nästa steg

- Proben begärde `returnGeometry=false`; ingen kataloggeometri hämtades.
- Katalogens 22 objekt är fullständiga enligt count/feature-avstämningen, men detta är fullständighet för just denna ImageServer-katalog, inte för alla bakomliggande satellitscener.
- Exakta källscener, bilddatum, tile-/gridreferenser och mosaikens urvals-/kompositionsregler är ännu inte verifierade.
- `Forandringsanalys`-funktionens parametrar är dokumenterade i live-help, men dess pixelresultat, värdeskalning, nodatahantering och spatiala beteende har inte testats.
- Kommersiella villkor för analys, härledda resultat, lagring och kundvisning behöver bedömas separat. Teknisk autentiserad åtkomst innebär inte i sig kommersiell nyttjanderätt.

**Nästa konkreta arbetssteg:** gör en read-only semantikgranskning av `ProductionDate`, `ImageYear`, `Mission` och `Dataset_ID`; därefter välj 3–5 Gräsmyr-referensobjekt med verifierade `Forebild`/`Efterbild`-datum och kontrollera om de kan kopplas till ImageServer-objekten eller Copernicus STAC. Ingen rasterexport eller pixelhämtning utan separat godkännande.

## Uppföljning 2026-12-09 – ProductionDate-värden avkodade

Det ursprungliga metadata-artifactet har hämtats och avkodats. Samtliga 22 `ProductionDate`-värden finns i [den separata semantikgranskningen](SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md). 19/22 datum ligger i samma kalenderår som `ImageYear`; tre ligger året efter. Alla är datum vid 00:00 UTC. Fältet är definierat som `esriFieldTypeDate`/alias `Production Date`, men PDF-specifikationen saknar fältdefinition. Tolkningen som mosaik-/produktframställningsdatum är sannolik men inte bekräftad av Skogsstyrelsen. Använd inte fältet som acquisition time.

PDF:ens band 4 ger en dokumenterad proveniensväg: pixelvärdet är `mosaic_index` som motsvarar `Dataset_Sources/Source_Information` i `.dim`-metadata. Ingen sådan mappning eller rasterpixel har hämtats i denna uppföljning. Ingen rasterexport eller `Forandringsanalys` utfördes.
