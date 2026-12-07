# Sentinel – MGRS till grid:code och metadatajämförelse

**Datum:** 2026-12-07  
**Status:** Implementerad read-only-diagnostik på PR-branch; offline-CI och manuell livekörning återstår.  
**Underlag:** CDSE queryables artifact från workflow #4 (run 47890404961), STAC Grid Extension och ESA:s CDSE STAC-katalogbeskrivning.

## Verifierad fält- och kodsemantik

CDSE:s live queryables-schema för både `sentinel-2-l1c` och `sentinel-2-l2a` deklarerar `grid:code`, men inte `s2:mgrs_tile`. STAC Grid Extension anger att grid code byggs som `{grid designation}-{grid square code}`, där MGRS-designationen är `MGRS`. ESA:s CDSE-katalogdokumentation beskriver Sentinel-2-kopplingen som ett enda queryable grid code, med exempel `MGRS-56NNG`, medan OData tileId är `56NNG`.

Därmed är den dokumenterade konverteringsregeln:

- MGRS `33VWK` → `grid:code=MGRS-33VWK`
- MGRS `34VDR` → `grid:code=MGRS-34VDR`

Detta belägger kodformatet. Det bevisar ännu inte att varje äldre Skogsstyrelsen-referens semantiskt avser just den tile som parsern extraherar, eller att den historiska CDSE-katalogen returnerar en match. Det måste testas mot faktiska item-metadata.

Källor:
- STAC Grid Extension: https://github.com/stac-extensions/grid
- Grid Extension-specifikationens grid-code-format: https://github.com/stac-extensions/grid/blob/main/README.md
- ESA EO Framework, CDSE STAC-katalog och Sentinel-2 grid code: https://eoframework.esa.int/pages/viewpage.action?pageId=58130904
- CDSE STAC API-dokumentation: https://documentation.dataspace.copernicus.eu/APIs/STAC.html

## Ny diagnostik

`scripts/probe_sentinel_grid_code_metadata.py` gör en jämförande, read-only undersökning för de fem bevarade råreferenserna:

- 5 råreferenser × 2 collections (L1C/L2A) × 2 sökningar = 20 logiska item-frågor.
- För varje collection görs först en datum-bred sökning utan tile-filter.
- Därefter görs en separat sökning med det schema-deklarerade filtret `query: {"grid:code": {"eq": "MGRS-{tile}"}}`.
- Varje fråga begränsas till en UTC-dag och `limit=100`.
- Resultaten jämför Item-ID:n mellan datum-bred och grid-filtrerad fråga. Rapporten sparar även `grid:code`, eventuell legacy `s2:mgrs_tile`, datetime, platform, product type, processing version, published, bbox och geometry.
- Träffar blir aldrig automatiskt `verified`. Datum-breda svar med 100 poster markeras som potentiellt trunkerade.

Workflow `.github/workflows/sentinel-grid-code-metadata-probe.yml` kör offline-tester på PR. Livefrågor kräver manuell dispatch med `confirm_grid_code_probe=true`.

## Säkerhetsgränser

- Fast endpoint: `https://stac.dataspace.copernicus.eu/v1/search`.
- Collection anges separat för varje fråga.
- `assets` och `links` exkluderas från STAC-svaret.
- Redirects följs inte.
- Endast whitelistad item-metadata sparas.
- HTTP 429 får högst två återförsök per logisk fråga, med begränsad `Retry-After`.
- Inga asset-GET, quicklooks, raster, pixelåtkomst, Azure-skrivningar eller kundvisning.
- Ofullständiga körningar skrivs som `partial`, artifact bevaras och workflow-jobbet markeras som misslyckat.

## Nästa steg efter merge

1. Kontrollera offline-CI och granska PR-diffen.
2. Starta den manuella workflowen med `confirm_grid_code_probe=true`.
3. Hämta och granska artifact. Kontrollera om datum-breda svar innehåller kandidater och om `MGRS-{tile}`-filtret ger samma Item-ID:n.
4. Om datum-bred sökning når limit 100 ska resultatet betraktas som potentiellt trunkerat; ingen negativ slutsats får dras.
5. Behåll de fem referenserna som `unresolved` tills identifierarsemantik, Item-ID, acquisition datetime och geospatial täckning mot ursprunglig referenspolygon har verifierats oberoende.

Ingen live item-sökning har utförts av denna PR. Tidigare råreferenser, artifacts och historiska rapporter är oförändrade.
