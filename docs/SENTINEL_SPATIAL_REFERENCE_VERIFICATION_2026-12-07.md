# Sentinel – spatial reference verification

**Status:** Implementerad på separat PR-branch; offline-CI och manuell livekörning återstår.  
**Omfattning:** Fyra representativa Skogsstyrelsen-objekt och fem Sentinel-2 L1C STAC Item-kandidater från den tidigare kompletta metadatajämförelsen.

## Källurval

Originalpolygoner hämtas direkt från Skogsstyrelsens utförd-avverkningstjänst (MapServer lager 1) med exakta OBJECTID: 2624694, 2702676, 3781831 och 2839353. Körningen kräver exakt dessa fyra ID:n, utan dubbletter eller saknade objekt.

Fem CDSE-kandidater hämtas med en enda STAC Item Search mot collection `sentinel-2-l1c`, med explicit ID-lista. Sökningen exkluderar `assets` och `links`. Kandidaterna är de fem L1C Item-ID:n som återkom i den fullständiga grid-code-metadatajämförelsen den 7 december 2026.

## Spatial metod

- Originalpolygonernas och STAC-footprints geometrier bevaras i rapporten som GeoJSON med SHA-256.
- Area beräknas efter projektion från EPSG:4326 till lika-area CRS EPSG:6933.
- För samtliga 4 × 5 kombinationer beräknas skärningsarea, polygonens täckningsgrad av scenfootprint, scenens täckningsgrad av polygonen samt IoU.
- Ogiltiga geometrier repareras inte. Deras jämförelser markeras och måtten lämnas null.
- Spatial överlappning är endast beskrivande evidens; den verifierar inte ensam betydelsen av äldre källidentifierare och ändrar aldrig status till `verified`.

## Körning och skydd

Workflow `.github/workflows/sentinel-spatial-reference-verification.yml` kör offline-tester på PR. Livehämtning kräver manuell `workflow_dispatch` med `confirm_spatial_verification=true`. Standardvärdet är false.

Endast två metadatafrågor görs: en ArcGIS feature query och en CDSE STAC Item Search. Redirects följs inte. Inga asset-GET, quicklooks, raster, Azure-writes eller permanenta källskrivningar utförs. Rapporten laddas upp som ett 30-dagars GitHub Actions artifact.

## Begränsningar

Detta urval omfattar fyra representativa polygoner, inte samtliga 318 polygonobjekt som delar de fyra bildparen. Spatial täckning av scenens tile-footprint är inte samma sak som pixelvaliditet, moln-/skuggfri täckning eller att avverkningen kan observeras i scenen. Tidssemantik och råreferensens fullständiga identifierarbetydelse måste bedömas separat.

## Nästa steg

1. Granska PR-diffen och offline-CI.
2. Efter merge: kör workflowen manuellt med explicit bekräftelse.
3. Granska rapportens fyra originalgeometrier, fem Item-geometrier, geometrihashar och 20 spatiala jämförelser.
4. Behåll alla fem källreferenser som `unresolved` tills spatiala resultat och tids-/identifierarsemantik har bedömts tillsammans.
