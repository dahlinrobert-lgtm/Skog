# Sentinel STAC – transportkontraktsdiagnostik

## Syfte

Den tidigare metadata-only-diagnostiken jämförde POST och GET men kunde inte skilja mellan ett fel i requestkontraktet, ett fel i CDSE:s nya SFEOS-backend eller ett fel i anslutnings-/edge-lagret. Den nya diagnostiken samlar därför kontraktsevidens innan någon transportstrategi ändras.

## Verifierat externt underlag

Den nya CDSE-katalogens landing page på `https://stac.opensearch.dataspace.copernicus.eu/v1/` kontrollerades 2026-12-10. Den annonserade två `rel=search`-länkar till samma `/v1/search`-resurs: en med `method=GET` och en med `method=POST`. Landing page annonserade även en `rel=service-desc`-länk till OpenAPI-beskrivningen.

CDSE:s publicerade information anger att den nya katalogen använder SFEOS (stac-fastapi-elasticsearch-opensearch), och att den nya och befintliga STAC-katalogen kör parallellt till 2027-01-12. CDSE anger även separata gränser för burst och antal anrop per minut. Detta gör en begränsad kontroll mot den äldre katalogen relevant, men en sådan kontroll är endast jämförelseevidens och inte en automatisk fallback.

Källor:
- [CDSE: New SFEOS STAC catalogue endpoint (2026-10-16)](https://dataspace.copernicus.eu/news/2026-10-16-new-sfeos-stac-catalogue-endpoint)
- [CDSE STAC product catalogue documentation](https://documentation.dataspace.copernicus.eu/APIs/STAC.html)
- [STAC API migration guide](https://documentation.dataspace.copernicus.eu/notebook-samples/geo/migration_of_opensearch_to_stac_guide.html)

CDSE:s STAC-dokumentation beskriver GET och POST för Item Search samt GET-parametern `fields` med minustecken för exkluderade fält. POST använder JSON i request body. Den nya diagnostiken kontrollerar även den faktiska OpenAPI-beskrivningen som katalogen själv annonserar; den antar inte att dokumentation för den äldre katalogen automatiskt bevisar samma implementation i nya backend.

## Vad som har lagts till

- `scripts/probe_sentinel_transport_contract.py`: fristående, metadata-only diagnostik.
- `tests/test_probe_sentinel_transport_contract.py`: offline-regressionstester för kontraktsläsning, requestprofil, felklassificering och säkerhetsgränser.
- `.github/workflows/sentinel-stac-transport-contract-diagnostics.yml`: PR-körning av offline-tester samt separat manuell livekörning som kräver `confirm_metadata_only=true`.

Diagnostiken:
1. Läser katalogens landing page och Sentinel-2 L2A collection.
2. Registrerar annonserade Search-länkar, HTTP-metoder och värd/sökväg.
3. Hämtar den annonserade OpenAPI-beskrivningen och sammanfattar endast `/search`-operationer, GET-parameternamn och POST-media types.
4. Kör samma tre tidigare utvalda metadatafrågor (sample 6, 9 och 11) via de metoder som katalogen faktiskt annonserar.
5. Mäter endast requestens storlek och struktur: JSON-bodyns byteantal, kodad GET-URL-längd och parameternamn. URL, query-parametervärden och geometrier sparas inte.
6. Klassificerar anslutningsfel med undantagsklasskedja och eventuella numeriska errno-värden. Råa undantagsmeddelanden sparas inte.
7. Gör en enda POST-kontroll mot den äldre STAC-katalogen med sample 6, efter motsvarande katalog-/collection-preflight.
8. Pacerar liveanropen med minst 1,1 sekund mellan HTTP-anropen för att hålla sig under CDSE:s dokumenterade 60 anrop/minut för oautentiserade anrop.

## Hur resultaten ska tolkas

- Om annonserade metoder och OpenAPI-operationer skiljer sig åt är det en kontraktsavvikelse att utreda, inte skäl att automatiskt byta metod.
- Om GET-URL:ens kodade längd är stor och anslutningsfel uppstår kan storleken vara en hypotes att pröva, men inte bevis för orsaken.
- Om felkedjan visar DNS-, TLS-, proxy-, timeout-, reset- eller remote-close-klasser blir transportfelet mer precist klassificerat. Det identifierar inte automatiskt vilken mellanliggande komponent som orsakat felet.
- Om den äldre katalogens POST fungerar samtidigt som nya katalogens POST misslyckas stärks hypotesen om en skillnad i den nya backend-/edge-vägen. Det bevisar inte att den äldre katalogen ska användas i produktion.
- `status=complete` betyder att diagnostikstegen producerade en rapport. Det betyder inte att Item Search lyckades.

## Säkerhetsgräns

- Endast katalog-, collection-, OpenAPI- och Item Search-metadataanrop.
- Inga asset-, raster-, quicklook- eller pixelanrop.
- Inga redirects följs.
- Inga råa request- eller response bodies, event-ID:n, geometrier, query-URL:er eller assetlänkar sparas.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.
- Befintliga Sentinel-resultat och produktionsflöden ändras inte.

## Status efter PR #1234

Implementation, offline-tester och workflow är mergade till `main` via commit `a53ea67f13f0a80b70d7817cb5107726808edba6`. PR-kontrollerna passerade: 4 transportkontrakttester, 856 Snapshot storage tests och 116 Customer UI tests.

**Återstår:** manuell livekörning av `Sentinel STAC transport contract diagnostics` med `confirm_metadata_only=true`. Rapporten ska granskas innan någon slutsats om endpointfel, transportstrategi eller produktionsintegration dras.
