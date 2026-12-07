# Sentinel – historisk Copernicus STAC-metadata-probe

**Status:** Implementerad på PR-branch; offline-testning via GitHub Actions inväntas. Ingen live-probe har körts i denna PR.

## Syfte

Slå upp de fem unika råa bildidentifierarna som ingår i de fyra historiska Forebild/Efterbild-paren från Gräsmyr-auditen. Proben ska ge kandidater för fortsatt verifiering, inte själv fastställa att en referens är matchad.

## Implementation

- scripts/probe_sentinel_historical_stac_metadata.py parsar endast explicita datum-/tile-mönster och bevarar alltid råsträngen.
- Söker mot CDSE STAC /v1/search för sentinel-2-l1c och sentinel-2-l2a.
- Begränsar sökningen till en UTC-dag och exakt s2:mgrs_tile när både datum och tile kan extraheras.
- Begär inte assets eller links i STAC-svaret (fields.exclude).
- Följer inte redirects. En redirect blir ett rapporterat avslag.
- Lagrar endast whitelistade item-metadata: ID, collection, datum, plattform, instrument, tile, processnivå, EPSG, molnandel, bbox och geometri.
- En enda träff klassas endast som candidate, flera eller potentiellt trunkerade träffar som ambiguous, noll träffar som unresolved.
- Ingen kandidat klassas automatiskt som verifierad. Fullständig semantik och geospatial täckning mot originalpolygon krävs innan matchning kan godkännas.

## Körning och skydd

Workflow .github/workflows/sentinel-historical-stac-metadata-probe.yml kör offline-tester på pull_request. Det separata metadata-jobbet körs endast via workflow_dispatch och kräver confirm_metadata_probe=true. Offline-enhetstester körs före nätverkssteget. Artefakten sparas i 30 dagar.

Proben gör endast POST-anrop till den fasta STAC-search-endpointen. Den hämtar inte assetfiler, quicklooks eller raster och skriver inte till Azure. Rapporterar explicit noll asset-GET, quicklook-request, raster-request och Azure-write.

## Begränsningar

- De fyra referensparen omfattar fem unika bildidentifierare.
- Tile-/datumparsning är kandidatgenerering, inte bevis på att Skogsstyrelsens råa bildnamn är CDSE Item-ID:n.
- Ingen exakt referenspolygongeometri ingår i den här proben. STAC item-geometri sparas som metadata för manuell/efterföljande jämförelse, men proben kan inte ensam verifiera spatial matchning.
- s2:mgrs_tile-queryable och collectionernas faktiska svar behöver verifieras i den manuella körningen. Fel eller nollträffar får inte tolkas som att satellitobservation saknas.

## Nästa steg

1. Granska PR och låt offline-testerna passera.
2. Efter merge, starta workflow manuellt med confirm_metadata_probe=true.
3. Granska artifacten: HTTP-status, antal kandidater, collection, item ID, sensing datetime, tile och geometri.
4. Om queryable-fältet avvisas, kontrollera collection queryables och justera endast den metadatafrågan; ingen assetåtkomst.
5. Först efter en oberoende matchning mot ursprungspolygon: välj 1–2 polygoner per bildpar för ett separat metodexperiment.
