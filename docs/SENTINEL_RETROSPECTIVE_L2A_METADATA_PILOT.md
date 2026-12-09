# Sentinel-2 L2A – retrospektiv metadata-only-pilot

## Aktuell endpointmigrering – 2026-12-09

- Primär endpoint är nya CDSE STAC/OpenSearch-katalogen: `https://stac.opensearch.dataspace.copernicus.eu/v1`.
- Copernicus anger att nya och gamla STAC-API:erna kör parallellt till 12 januari 2027 och rekommenderar test/migrering till den nya tjänsten.
- Före Item Search gör klienten metadata-only GET mot katalogens landing page och `/collections/sentinel-2-l2a`. Båda svaren måste vara giltiga JSON-objekt och collection-ID måste matcha.
- Därefter används samma metadata-only POST-sökning med samma urval, datumfönster och fältbegränsning. Pagination tillåts endast på de två uttryckligen godkända CDSE STAC-värdarna.
- Endpointen kan konfigureras via `COPERNICUS_STAC_API_BASE_URL`, men endast HTTPS och de två godkända Copernicus-värdarna accepteras.
- Preflight hämtar enbart katalog-/collection-metadata. Ingen Item-asset, quicklook, raster eller pixel hämtas. HTML/ogiltigt JSON och felaktig katalogstruktur ger fortsatt fail-closed.
- Offline-test verifierar preflightens två GET-anrop. Liveverifiering återstår efter PR-merge och manuell workflow-dispatch.

## Syfte och avgränsning

Detta är en separat pilot för retrospektiv observationstäckning mot utförda avverkningar. Den återanvänder inte urval, datumankare eller söklogik från den befintliga planerade-avverkningar-piloten.

Populationen hämtas från det verifierade completed-harvest-snapshotet och dess rekonstruerade full/delta-kedja. Innan urvalet görs verifierar befintlig build_sentinel_reference_cohort-logik att kompakt senaste tillstånd, snapshotarkiv, antal, källscope och geometrihashar stämmer överens.

## Urval

- Population: poster med rapporterat Avvdatum och giltig polygon i det verifierade snapshotet.
- Piloturval: 12 poster.
- Metod: sortera populationen kronologiskt och dela den i fyra lika stora tidsstrata. Inom varje tidsstratum väljs tre poster vid 10:e, 50:e och 90:e percentilen av rapporterad avverkningsarea.
- Urvalet är deterministiskt och reproducerbart. Det sprider observationerna över populationens tids- och areaintervall men är inte ett sannolikhetsurval och ger inte nationellt representativa skattningar.
- Händelse-ID:n pseudonymiseras i rapporten med SHA-256 av käll-ID och geometrihash. Råa käll-ID:n och geometrier lämnar inte körningen.

## STAC-fråga

- Endpoint: https://stac.dataspace.copernicus.eu/v1/search
- Collection: endast sentinel-2-l2a.
- Spatialt filter: intersects med den valda originalpolygonen.
- Tidsfönster: 90 dagar före till och med 90 dagar efter rapporterat Avvdatum.
- Datumet är ett rapporterat källfält och inte verifierad exakt förändringstidpunkt. Före/efter räknas därför relativt rapportdatumet, inte relativt en säkerställd avverkningsstart.
- Frågan exkluderar assets och links. Pagination följs endast på den godkända STAC-värden. Redirects följs inte. Tillfälliga HTTP-fel får begränsade återförsök; sidtak, fel eller ogiltiga svar gör körningen failed_closed i stället för att rapportera en ofullständig inventering som komplett.

## Mätetal

Per polygon rapporteras:

- antal STAC-item och unika acquisition-datum;
- första/sista acquisition-datum och antal datum före, på respektive efter rapporterat datum;
- median och största lucka mellan unika acquisition-datum;
- scene-level eo:cloud_cover-sammanfattning och antal scener under 20/40/60 procent;
- footprintskärning per item och unionstäckning per acquisition-grupp, beräknad i EPSG:6933;
- saknad/ogiltig footprintgeometri som unavailable, aldrig som noll eller full täckning.

eo:cloud_cover är scenmetadata, inte molntäcke mätt över den lilla avverkningspolygonen. Footprintöverlapp visar endast geografisk möjlighet att observera polygonen; det säger inget om moln, skugga, snö, pixelkvalitet eller faktisk skogsförändring.

## Säkerhetsgräns

Piloten läser endast STAC Item-metadata och geometrier för footprintmått i minnet. Den gör inte asset-GET, raster-/bildhämtning, quicklook-anrop, pixelanalys, Azure-skrivning, arkivändring, etikettändring eller kundpublicering. Rapporten innehåller inte råa event-ID:n eller polygonkoordinater.

Raster- och assetåtkomst kräver separat uttryckligt godkännande efter granskning av metadataresultatet. Eventuell senare pixelanalys ska vara en separat implementation och separat workflow.

## Körning och verifiering

Workflow: .github/workflows/sentinel-retrospective-l2a-metadata-pilot.yml

- Pull request: endast offline-regressionstester.
- Manuell workflow_dispatch: livefrågan körs endast när confirm_metadata_only=true.
- Artifact: sentinel-retrospective-l2a-metadata-report, retention 30 dagar.

PR-kontroller verifierar kod och offline-testfall men utgör inte en liveinventering. Den manuella körningen #2 (2026-12-09) misslyckades i STAC-svarets JSON-avkodning (`JSONDecodeError`); jobbloggen gav inte tillräcklig diagnostik för att fastställa upstream-orsaken. En korrigerings-PR lägger till sanerad svarskontext utan att logga råa svar. Ingen komplett inventering eller rapportartifact finns från körning #2. En livekörning #4 (2026-12-09) fick också HTTP 200 men `Content-Type: text/html; charset=utf-8` vid första STAC-sidan (247 bytes; SHA-256 finns i AI_HANDOVER och SOURCE_STATUS). Ingen artifact skapades. En separat diagnostisk PR testar explicita JSON/GeoJSON Accept/Content-Type headers och collection-metadata före polygonfrågor. Orsaken till HTML-svaret är ännu okänd. En livekörning får endast beskrivas som genomförd efter att manuell workflow-dispatch har körts och rapportens 12 poster, pagination, status och säkerhetsräknare har granskats. Ingen livekörning startas automatiskt av PR:n.
