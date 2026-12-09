# Skogsstyrelsen ImageServer – metadata för rasterkatalogobjekt

**Datum:** 2026-12-09  
**Status:** Implementerad probe på separat branch; liveanrop till objektens metadataresurs ännu inte verifierat.

## Bakgrund

Skogsstyrelsens tekniska specifikation för Satellitdata 2.0 anger att band 4 är ett metadataindex. Pixelvärdet motsvarar attributet `mosaic_index` på XML-noden `Dataset_Sources/Source_Information` i en `.dim`-metadatafil.

Detta innebär att full proveniens per plats kan kräva både ett pixelvärde från band 4 och en separat metadatafil. Pixelvärdet har inte hämtats och ingår inte i denna uppgift.

Esris REST-dokumentation beskriver däremot en metadataresurs för ett enskilt rasterkatalogobjekt:
`/ImageServer/{rasterId}/info/metadata`. Den returnerar XML-metadata för katalogobjektet. Det ger en möjlighet att kontrollera om katalogobjektets metadata redan exponerar källbildsinformation utan pixelbegäran.

## Implementerad avgränsning

Den befintliga read-only-proben utökas på separat branch för att:

1. Återanvända de redan inventerade katalogposternas `OBJECTID`.
2. Göra högst 50 sekventiella GET-anrop till respektive `/{OBJECTID}/info/metadata`.
3. Inte anropa `exportImage`, `identify`, `getSamples`, raster image, raster file eller pixeloperationer.
4. Inte spara eller publicera fullständig XML. Endast SHA-256, storlek, XML-rot, antal `Source_Information`-noder, attributnamn och en allowlist av proveniensfält extraheras.
5. Utesluta sökvägar, filnamn och URL:er ur rapporten.
6. Begränsa enskild XML-respons till 2 MiB och avvisa DTD-/ENTITY-deklarationer.
7. Bevara objekt-ID och status för varje metadatafråga, även vid HTTP-fel eller ogiltig XML.

Tillåtna värden omfattar bland annat `mosaic_index`, datumfält, mission/sensor, produkt-/scen-/granule-/tile-ID och molninformation när dessa faktiskt förekommer i XML. Saknade fält fylls inte i.

## Testning

Nya enhetstester täcker:
- extraktion av allowlistade källfält,
- att lokala sökvägar och filnamn inte följer med,
- avvisning av DTD-/ENTITY-deklarationer,
- att katalogobjektets metadataendpoint används,
- att proben inte anropar exportImage.

GitHub Actions kör probe-testsviten både på pull_request och push för relevanta filer. Ingen livekörning av den nya endpointen är ännu verifierad.

## Förväntade utfall och tolkning

- **Source_Information finns:** katalogobjektets metadata kan ge en del av källproveniensen utan pixelbegäran. Kontrollera om `mosaic_index` och källbildsdatum faktiskt finns, och om varje nod representerar en källa eller en annan struktur.
- **Metadata saknar Source_Information:** metadataendpointen är inte tillräcklig för källbildsmappningen. Då återstår att fråga Skogsstyrelsen om `.dim`-metadata kan lämnas separat eller om mappningen kräver band-4-pixelvärden.
- **HTTP 403/404 eller annat fel:** ingen slutsats om frånvaro av metadata; endast att endpointen inte var åtkomlig med aktuell tjänst/behörighet.
- **XML utan relevanta fält:** dokumentera faktisk struktur och begär källschema från produktägaren; härled inte saknade värden.

En lyckad metadatarespons bevisar inte rätt att använda rasterpixlar, lagra härledda resultat eller visa dem kommersiellt för kunder. Sådana villkor bedöms separat.

## Källor

- Skogsstyrelsen, *Satellitdata_2_0 – teknisk specifikation* (2023-08-17), särskilt s. 2 och 4: https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-satellitdata-2---teknisk-beskrivning.pdf
- Esri, *Raster Metadata* (ImageServer item metadata): https://sampleserver6.arcgisonline.com/arcgis/sdk/rest/02ss/02ss000000mw000000.htm
- Esri, *Image Service REST API*: https://developers.arcgis.com/rest/services-reference/enterprise/image-service.htm
- Befintlig probe: `scripts/probe_sentinel_sks_imageserver_metadata.py`.
