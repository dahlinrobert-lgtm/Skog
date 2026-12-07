# Sentinel – gruppering av referensbildpar inför STAC-matchning

**Kontrolldatum:** 2026-12-07  
**Underlag:** `data/completed_latest.json` från `main`, snapshot `checked_at=2026-12-02T19:26:31.876283Z`, blob SHA `f02ef60f01fee07968f2736e489f02eef0bab5e4`.  
**Status:** Read-only analys av befintliga attribut. Ingen extern STAC-item har ännu verifierats mot dessa äldre referenssträngar. Ingen raster- eller assethämtning.

## Omfattning och resultat

Snapshoten innehåller 1 631 utförd-avverkning-objekt inom den befintliga Gräsmyr-radien. 375 objekt har minst en `Forebild` eller `Efterbild` som börjar med Sentinel-2-liknande `S2A`/`S2B`-identifierare. 318 objekt har sådana identifierare i både före- och efterfältet.

När objekten grupperas efter exakt `Forebild` + `Efterbild` framträder endast **fyra unika Sentinel-2-bildpar**. Dessa fyra par omfattar samtliga 318 objekt med Sentinel-2-liknande bildreferenser i båda fälten.

| Förebild (råvärde) | Efterbild (råvärde) | Antal objekt | Exempel-ID |
|---|---|---:|---|
| `S2AT33VWKL1C160721102059MS` | `S2B170701102023T34VDR_S2MSI1C_170701102023` | 107 | 2624694 |
| `S2B170701102023T34VDR_S2MSI1C_170701102023` | `S2A180624103022T34VDR_S2MSI1C_180624141219` | 60 | 2702676 |
| `S2A180624103022T34VDR_S2MSI1C_180624141219` | `S2B_MSI_20190721T121512_A012389_T34VDR` | 84 | 3781831 |
| `S2B_MSI_20190721T121512_A012389_T34VDR` | `S2B_MSI_L1C_TL_MPS__20200625T123149_A017251_T34VDR` | 67 | 2839353 |

Exempel-ID:n är endast representanter för bildpar, inte oberoende valideringsobservationer. Ett bildpar kan förekomma i många polygonobjekt, och flera objekt kan ligga i samma geografiska tile. Objekt får därför inte räknas som oberoende bildpar i en senare utvärdering.

## Tolkning av identifierarna

De fyra bildparen innehåller olika historiska namnformer. Vissa strängar har datum-/tile-liknande segment (exempelvis `T34VDR` och `20190721T121512`), medan andra har äldre kompakt format (exempelvis `S2AT33VWKL1C160721102059MS`). De är inte alla uppenbart fullständiga CDSE STAC Item-ID:n.

Copernicus Sentinel-2-produktnamn dokumenterar datatake sensing time, satellitidentifierare, produktnivå, processing baseline/orbit och MGRS-tile. En matchning ska därför inte godkännas enbart på ett datum- eller tile-liknande substring. För varje före- och eftervärde behöver den externa posten verifieras med minst:
- STAC collection (förväntad L1C eller L2A efter kontroll av källnamnets betydelse),
- fullständigt Item-ID och eventuell koppling till granule/tile,
- `properties.datetime` (acquisition time),
- MGRS tile / geospatial footprint,
- sensor/mission,
- eventuell produkt-/processing-version.

STAC-sökningen ska göras mot den officiella CDSE-katalogen med temporal och geografisk avgränsning där det går. Sökresultatets geometri måste jämföras mot referenspolygonen eller dess tile-/områdeskontext. Datum- och tile-matchning utan geospatial kontroll är endast kandidatmatchning.

## Begränsning i befintligt scenindex

`data/scene_index.json` i den kontrollerade main-versionen innehåller 400 kompakta poster, 200 per collection (Sentinel-1 GRD och Sentinel-2 L2A). Sentinel-2-posterna i indexet är från 2026 och representerar den löpande katalogmonitorns senaste begränsade historik. Indexet saknar de historiska datumen 2016–2020 för dessa fyra bildpar och kan därför inte användas som historiskt facit.

Den befintliga `scripts/monitor.py` lagrar `acquired_at` och `published_at` separat för nya STAC-poster. Denna skillnad ska behållas även i historisk matchning; publicering/tillgänglighet är inte samma sak som sensing time.

## Föreslaget reproducerbart metadata-test

1. Använd de fyra unika bildparen som testmängd, inte 318 polygoner som om de vore 318 oberoende bildpar.
2. Gör separata STAC-item-sökningar för varje identifierare. Använd datum och tile som sökbegränsning endast när de kan extraheras utan tvetydighet.
3. Bevara den råa källsträngen oförändrad och lägg till separata härledda fält för parsad mission, sensing time, tile, namnformat och parser-/regelversion.
4. Registrera alla kandidater, även noll träffar och flera träffar. En nollträff får inte tolkas som att en satellitobservation saknas; identifierarens semantik kan vara en annan.
5. Godkänn en matchning först när STAC Item-ID, collection, acquisition datetime och geospatial täckning är förenliga. Behåll osäkra träffar som `candidate` eller `unresolved`.
6. Hämta endast STAC JSON-metadata. Följ inte asset-länkar och hämta inte raster, quicklooks eller andra bildfiler.
7. Efter verifierad matchning: välj 1–2 polygoner per bildpar för en separat metodjämförelse, med geografisk spridning och arealstratifiering. Rapportera bildpar som analysenhet och polygon som underordnad observation.

## Semantiska osäkerheter som kvarstår

- Vad de äldre `Forebild`/`Efterbild`-namnformerna exakt identifierar är inte fastställt.
- Det är inte verifierat om alla Sentinel-2-liknande referenser pekar på L1C, eller om vissa namn representerar internt bearbetade produkter.
- Skogsstyrelsens ImageServer-katalog med årsvisa mosaikobjekt kan inte användas för att identifiera enskilda Sentinel-scener utan metadata som binder mosaikens ursprung till källscener.
- `ProductionDate` i ImageServer är fortsatt inte verifierat som acquisition time.
- Den befintliga `scene_index.json` ger ingen historisk täckning för dessa fyra bildpar.

## Säkerhets- och proveniensgräns

Detta är en deskriptiv gruppering av befintlig snapshot. Inga originalfält eller geometrier har ändrats. Ingen live STAC-matchning är verifierad i denna audit. Ingen rasterhämtning, asset-GET, pixelanalys, modellträning, Azure-write, schemaläggning eller kundvisning har utförts.

**Nästa konkreta steg:** implementera en separat read-only STAC metadata-probe för de fyra unika bildparen, med syntetiska tester för identifierarparsning, noll-/flerträffar, geospatial matchning och avsaknad av asset-GET. Kör därefter endast metadatafrågor mot CDSE i en manuell workflow-dispatch och arkivera resultatrapporten.