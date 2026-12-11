# Sentinel STAC – exakt geografisk kontroll och geometrisk storleksserie

## Syfte

Denna uppföljning korrigerar den positiva footprint-kontrollen i den tidigare GET/POST-diagnostiken. Den testar också om den tidigare felande händelsefrågan påverkas av geometrins komplexitet/storlek. Ingen fallback eller produktionsändring ingår.

## A. Geografisk positiv kontroll utan ID-filter

1. Hämta ett känt Sentinel-2 L2A-item via exakt ID-filter.
2. Läs dess footprint och acquisition-datetime i minnet.
3. Skicka footprinten som `intersects` via GET och POST med collection, tidsintervall ±1 sekund och samma fälturval – utan `ids` i vare sig query-parametrar eller POST-body. Denna kontroll använder `limit=50` för att undvika att en enda godtycklig första träff döljer referensscenen.
4. Rapportera om varje metod returnerar just det kända item-ID:t, om itemets `datetime` stämmer med ID-uppslaget och om dess geometri är topologiskt likvärdig med den kända footprinten. ID och geometri används endast lokalt och sparas inte i rapporten.
5. Om referensscenen inte finns bland de 50 returnerade posterna och svaret har en `rel=next`-länk klassificeras kontrollen som `inconclusive_truncated`. Ingen pagination följs. Endast när svaret saknar nästa-länk kan frånvaro klassificeras som `not_found_complete`.

Om ID-lookup inte fungerar eller footprinten saknas körs inga efterföljande geografiska tester. Om exakt ID inte återkommer i båda ID-fria footprint-svaren är den geografiska positiva kontrollen underkänd/inkonklusiv.

## B. Kontrollerad geometrisk storleksserie

Samma ursprungliga sample-index 6, collection, datumintervall, fälturval och `limit=1` används för fyra geometrier:
- originalgeometrin,
- förenkling med 100 m tolerans,
- förenkling med 500 m tolerans,
- förenkling med 2 000 m tolerans.

Varje förenklad variant skapas oberoende från originalgeometrin, i EPSG:6933 med `preserve_topology=true`, och transformeras tillbaka till WGS84. Varje variant skickas via både GET och POST med identisk semantik. Rapporten innehåller koordinatantal, kodad URL-längd, JSON-body-byte, svarsklassificering, feature count, SHA-256 samt arealbevaring i EPSG:6933: originalarea, kandidatarea, areakvot, procentuell areaförändring och symmetrisk differens i procent av originalarean. Inga koordinater eller råa URL-/body-värden sparas.

Utöver de tre historiska livevarianterna görs en separat lokal kalibrering från originalgeometrin med toleranserna 0,1, 0,5, 1, 2, 5, 10, 25 och 50 m. Kalibreringen beräknar endast giltighet, koordinatantal och areal-/symmetrisk-differensmått. Dessa kandidater skickas inte till STAC och ger därför inga extra nätverksanrop. Ingen tolerans godkänns automatiskt; resultatet är underlag för nästa bedömning.

En andra lokal metod jämförs med Douglas–Peucker: precision-grid-reduktion (`shapely.set_precision`) i EPSG:6933 med rutnätsstorlekarna 0,01, 0,05, 0,1, 0,25, 0,5 och 1 m. Den mäter samma giltighet-, koordinatantal- och areal-/symmetrisk-differensmått. Kandidaterna skickas inte till STAC. Jämförelsen visar om koordinatkvantisering kan minska antalet koordinater med mindre geometrisk avvikelse; ingen metod godkänns automatiskt.

## C. Arealbevaring

Alla arealer beräknas efter projektion till EPSG:6933. `area_ratio` är kandidatens area dividerad med originalarean. `area_change_percent` redovisar signerad areaförändring. `symmetric_difference_percent` redovisar hur stor del av originalarean som skiljer sig geometriskt; detta fångar även förskjutningar där arean i sig är nästan oförändrad. Måtten är diagnostik, inte automatiska godkännandegränser.

## Tolkning

- Positiv kontroll godkänd via båda metoderna: footprint + datumfilter utan ID-filter returnerar det kända itemet. Detta är geografisk evidens för just den kända scenen, inte nationell täckningsverifiering.
- Positiv kontroll `inconclusive_truncated`: referensitemet saknas i första sidan men resultatmängden fortsätter; ingen slutsats om frånvaro får dras utan pagination, och pagination är avsiktligt avstängd.
- Positiv kontroll `not_found_complete`: hela den begränsade resultatmängden saknar referensitemet; undersök datum-/geometrisemantik och katalogbeteende vidare.
- Positiv kontroll `matched`: referens-ID, datetime och footprint stämmer; detta är en positiv kontroll för just den kända scenen, inte nationell täckningsverifiering.
- Original misslyckas men en förenklad variant fungerar: evidens för att queryns geometriska komplexitet/storlek påverkar utfallet. Det identifierar inte ensamt om gränsen ligger i klient, gateway eller backend.
- GET misslyckas medan POST fungerar för samma variant: metod-/URL-transportskillnad är sannolik.
- Båda misslyckas på alla nivåer: stor geometri är inte tillräcklig för att förklara felet; undersök Search-svarsväg och mindre query-delar separat.
- Samma feature count är endast paritet för det begränsade `limit=1`-fallet, inte bevis på fullständighet eller geografisk korrekthet.
- `status=complete` betyder att alla försök registrerades, inte att STAC-sökningarna lyckades.

## Anropsbudget och säkerhet

- Högst 11 Item Search-försök: 1 exakt ID-lookup, 2 ID-fria geografiska footprint-kontroller och 8 försök för fyra geometrier × GET/POST.
- Katalog-/collection-preflight tillkommer; dessa är inte Item Search.
- `limit=50` endast för de två ID-fria positiva kontrollfrågorna; `limit=1` för övriga Item Search-anrop. Högst 50 metadatafeatures behandlas per positiv kontroll. Ingen pagination eller redirect följs.
- Endast metadata. Inga assets, raster, quicklooks eller pixlar.
- Item-ID, geometrier och request-/response bodies används endast i minnet.
- Artifact innehåller endast sanerade statusar, antal, byte, parameternamn och hashvärden.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.

## Körning

Manuellt workflow: `.github/workflows/sentinel-stac-geographic-size-series.yml`, på `main`, med `confirm_metadata_only=true`. Granska först om den exakta positiva kontrollen är godkänd och därefter varje GET/POST-par i storleksserien.


## Fine geometry candidates – follow-up to PR #1261

PR branch `feat/sentinel-validate-fine-geometry-candidates` extends the existing bounded metadata-only series with two live candidates selected for further testing from the local calibration: Douglas–Peucker at 2 m and precision-grid reduction at 1 m in EPSG:6933. The original and 100/500/2,000 m comparisons remain unchanged. GET and POST use identical collection, datetime and limit settings for each geometry.

The Item Search budget increases from 11 to 15 attempts: one known-item lookup, two ID-free positive-control searches, and six geometry variants queried with GET and POST. The report stores only sanitized response summaries, coordinate counts and area/shape metrics; candidate coordinates and raw request/response bodies are not persisted. No pagination, asset/raster/quicklook access, archive/Azure writes, production integration or customer publication is introduced.

The 2 m and 1 m candidates are hypotheses for live validation, not approved production geometry methods. A successful STAC response alone is insufficient: compare GET/POST behavior, returned feature counts, area/shape preservation and positive-control status. Any incomplete or transport-failed result remains inconclusive; do not infer no coverage or no change.
