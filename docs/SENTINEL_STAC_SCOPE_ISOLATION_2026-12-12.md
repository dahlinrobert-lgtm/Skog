# Sentinel STAC – run #28 och isolering av geografiska filter (2026-12-12)

## Bevisunderlag

- Källa: [Sentinel STAC geographic size series #28](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49018707990), artifact sentinel-stac-geographic-size-series, artifact-id 16635342314, GitHub-digest sha256:1785b19f10d03d8316923a560fdd5535a6f2b5f83235661fa3c2d3a624125272.
- Jobben offline-tests och live-metadata-diagnostic har båda conclusion=success.
- Rapportens status=complete avser **15/15 utförda diagnostiska försök**, inte att samtliga geometrier returnerat giltiga träffar.
- Katalog: stac.opensearch.dataspace.copernicus.eu/v1, collection sentinel-2-l2a. Positiv geografisk kontroll via GET och POST: båda ger matched, 11 träffar var, referensitem/datetime/footprint matchar, inga rel=next-länkar. Svarens bytehashar skiljer sig men metadata för referensitemet matchar.
- Stor händelsepolygon 704 koordinater: GET transport_error (RemoteDisconnected), POST http_200_non_json (HTML, 246 byte). Dess 2 m Douglas–Peucker-geometri 104 koordinater, −0,322542 % area, 1,276425 % symmetrisk differens: GET/POST gav giltig FeatureCollection med 0 träffar. Det är **inte evidens för att inga scener finns**.
- 1 m precision-grid-geometri 680 koordinater, +0,048317 % area, 0,574446 % symmetrisk differens: både GET och POST gav http_200_non_json.
- Grova 100 m/500 m/2 000 m-geometrier gav 0 träffar men förlorade 50,35/76,50/76,50 % av arean. De är olämpliga för polygonbevakning och ska inte väljas som standard.
- Säkerhetsräknare: 15/15 Item Search; 0 asset-/raster-/quicklook-/pagination-/redirect-/Azure-anrop, ingen persistens av råa ID:n/geometrier/bodies eller kundpublicering.

## Konsekvens och nästa isolerade test

Fortsätt **inte** direkt till fempolygon-före/efter-pairing eller pixelhämtning enbart baserat på att run #28 är grön. Den positiva kontrollen bevisar att en liten känd scen kan återfinnas geografiskt, men den målfråga som fallerar gäller ett **retrospektivt utförd-avverkning-referensfall**, inte de fem planerade polygonerna. Följande tre varianter skiljer problemet med geografisk selektion från tidsfönstret:

1. Samma Sentinel-2 L2A collection och **samma befintliga daterange** utan spatialt filter (datetime_only).
2. Samma collection/daterange med **WGS84 bbox från originalgeometrin** (bbox_datetime).
3. Samma collection/daterange med befintliga **2 m-förenklingens intersects** (simplified_2m_datetime).

Varje variant körs med GET och POST i exakt samma filtersemantik, limit=1, exkluderade assets/links, högst sex Item Search-anrop totalt, ingen pagination. Detta är ett **filter-/transportexperiment**, inte en komplett sceninventering. feature_count=0 och/eller rel=next får inte omvandlas till no_imagery/no_change. Ett FeatureCollection med träffar på bbox men 0 på intersects avgränsar skillnaden, men bevisar inte ensamt om den ligger i geometri, faktisk överlappning eller katalogindex.

## Körning efter PR-merge

1. Kontrollera PR:s fokuserade offline-CI och eventuell Windows-reproduktion.
2. Öppna [Sentinel STAC geographic scope isolation](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-geographic-scope-isolation.yml) och välj main.
3. Kör manuellt med confirm_metadata_only=true. Workflowet startar aldrig externa anrop vid vanlig PR-CI.
4. Granska sanerad artifact sentinel-stac-geographic-scope-isolation. Kontrollera resultaten för samtliga sex försök, om GET/POST båda faktiskt var JSON, samt has_next_link och säkerhetsräknare. status=complete betyder endast att alla sex försök har registrerats.
5. Dokumentera utfallet och avgör om geografisk målfråga behöver fortsatt felsökning eller om ett separat, begränsat STAC-metadataprov med **de fem planerade anmälningspolygonerna** kan göras på ett verifierat sätt.

Ingen asset-/pixelhämtning, Azure-/Supabase-write, förändring i nationell arkivhistorik, produktionsmonitor eller kundpublicering ingår i denna PR. Framtida pixelpilot kräver separat explicit beslut och bedömning av teknisk åtkomst, kostnad/kvoter och kommersiella rättigheter.
