# Sentinel STAC – exakt geografisk kontroll och geometrisk storleksserie

## Syfte

Denna uppföljning korrigerar den positiva footprint-kontrollen i den tidigare GET/POST-diagnostiken. Den testar också om den tidigare felande händelsefrågan påverkas av geometrins komplexitet/storlek. Ingen fallback eller produktionsändring ingår.

## A. Geografisk positiv kontroll utan ID-filter

1. Hämta ett känt Sentinel-2 L2A-item via exakt ID-filter.
2. Läs dess footprint och acquisition-datetime i minnet.
3. Skicka footprinten som `intersects` via GET och POST med collection, tidsintervall ±1 sekund, `limit=1` och samma fälturval – utan `ids` i vare sig query-parametrar eller POST-body.
4. Rapportera separat om varje metod returnerar just det kända item-ID:t. ID:t används endast lokalt för verifiering och sparas inte i rapporten.

Om ID-lookup inte fungerar eller footprinten saknas körs inga efterföljande geografiska tester. Om exakt ID inte återkommer i båda ID-fria footprint-svaren är den geografiska positiva kontrollen underkänd/inkonklusiv.

## B. Kontrollerad geometrisk storleksserie

Samma ursprungliga sample-index 6, collection, datumintervall, fälturval och `limit=1` används för fyra geometrier:
- originalgeometrin,
- förenkling med 100 m tolerans,
- förenkling med 500 m tolerans,
- förenkling med 2 000 m tolerans.

Varje förenklad variant skapas oberoende från originalgeometrin, i EPSG:6933 med `preserve_topology=true`, och transformeras tillbaka till WGS84. Varje variant skickas via både GET och POST med identisk semantik. Rapporten innehåller koordinatantal, kodad URL-längd, JSON-body-byte, svarsklassificering, feature count, SHA-256 samt arealbevaring i EPSG:6933: originalarea, kandidatarea, areakvot, procentuell areaförändring och symmetrisk differens i procent av originalarean. Inga koordinater eller råa URL-/body-värden sparas.

## C. Arealbevaring

Alla arealer beräknas efter projektion till EPSG:6933. `area_ratio` är kandidatens area dividerad med originalarean. `area_change_percent` redovisar signerad areaförändring. `symmetric_difference_percent` redovisar hur stor del av originalarean som skiljer sig geometriskt; detta fångar även förskjutningar där arean i sig är nästan oförändrad. Måtten är diagnostik, inte automatiska godkännandegränser.

## Tolkning

- Positiv kontroll godkänd via båda metoderna: footprint + datumfilter utan ID-filter returnerar det kända itemet. Detta är geografisk evidens för just den kända scenen, inte nationell täckningsverifiering.
- Positiv kontroll underkänd: stoppa tolkningen av storleksserien som ett validerat metodparitetstest; undersök först ID-/filtersemantiken.
- Original misslyckas men en förenklad variant fungerar: evidens för att queryns geometriska komplexitet/storlek påverkar utfallet. Det identifierar inte ensamt om gränsen ligger i klient, gateway eller backend.
- GET misslyckas medan POST fungerar för samma variant: metod-/URL-transportskillnad är sannolik.
- Båda misslyckas på alla nivåer: stor geometri är inte tillräcklig för att förklara felet; undersök Search-svarsväg och mindre query-delar separat.
- Samma feature count är endast paritet för det begränsade `limit=1`-fallet, inte bevis på fullständighet eller geografisk korrekthet.
- `status=complete` betyder att alla försök registrerades, inte att STAC-sökningarna lyckades.

## Anropsbudget och säkerhet

- Högst 11 Item Search-försök: 1 exakt ID-lookup, 2 ID-fria geografiska footprint-kontroller och 8 försök för fyra geometrier × GET/POST.
- Katalog-/collection-preflight tillkommer; dessa är inte Item Search.
- `limit=1` på samtliga Item Search-anrop. Ingen pagination eller redirect följs.
- Endast metadata. Inga assets, raster, quicklooks eller pixlar.
- Item-ID, geometrier och request-/response bodies används endast i minnet.
- Artifact innehåller endast sanerade statusar, antal, byte, parameternamn och hashvärden.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.

## Körning

Manuellt workflow: `.github/workflows/sentinel-stac-geographic-size-series.yml`, på `main`, med `confirm_metadata_only=true`. Granska först om den exakta positiva kontrollen är godkänd och därefter varje GET/POST-par i storleksserien.
