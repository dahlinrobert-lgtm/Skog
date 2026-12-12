# Sentinel STAC – tidspositiv kontroll #2 och årsvis historikdiagnostik

**Datum:** 2026-12-12  
**Status:** Livekontroll #2 granskad. Ny avgränsad årsdiagnostik finns på separat PR-branch; ingen ny livekörning genomförd.

## Verifierat från GitHub Actions

- PR [#1316](https://github.com/dahlinrobert-lgtm/Skog/pull/1316) mergad via `811d8cb4831024bf08f60bc48b9ef09e563fba14`.
- Manuell [Sentinel STAC temporal positive control #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49020438022) hade både `offline-tests` och `live-metadata-only` `completed/success`.
- Nedladdad och granskad artifact `sentinel-stac-temporal-positive-control`, artifact-ID `16635479166`, GitHub SHA-256 `e9eebe318ce27ee5572d102214ee1dbd387712ec170ff7ce457242c9e7f74141`.
- Exakt scen-ID-kontroll: GET HTTP 200 FeatureCollection 1 och korrekt referensitem med verifierad footprint.
- **Historiskt urvalsfönster, global Sentinel-2 L2A utan geometri (limit 1):** GET och POST gav HTTP 200 `application/geo+json`, FeatureCollection **0**, ingen `next`-länk.
- **Juni 2024, global utan geometri (limit 1):** GET och POST gav FeatureCollection **1** med `next`-länk. Detta visar endast minst en scen, inte totalmängden eller faktisk täckning i Sverige.
- **Känd scen, acquisition ±1 sekund (limit 50), global utan geometri:** GET och POST gav **50** i första sidan och `next`-länk; exakta referensitemet fanns med och verifierades mot förvärvstid och topologiskt footprint: `positive_control_status=matched` i båda fallen. Resten av katalogen är inte inventerad.
- Säkerhetsinvarianter: 7/7 Item Search, inga assets/pixlar/quicklooks/pagination/redirects, inga råa ID:n/geometrier/bodies sparade, inga arkiv-, Azure- eller kundskrivningar.

## Evidensbedömning

Den geografiskt fria STAC-sökningen fungerar för juni 2024 och för en känd scen i november 2026, samtidigt som ett **annat historiskt tidsintervall** återger 0 även utan spatialt filter. Detta isolerar bort geometrierna som huvudorsak till just nollresultatet. Det visar **inte** att historiska Sentinel-2-bilder saknas eller att någon planerad/utförd avverkning inte inträffat.

Den retrospektiva datakällan är en urvald **utförd avverkning**, inte de fem planerade polygonerna. Datumet kommer från Skogsstyrelsens `Avvdatum`/lokalt rapportdatum med omkringliggande ±90 dagar och är inte automatiskt datum för första observerbara satellitförändring. Eventuell faktisk katalogtäckning måste jämföras mot produktens dokumenterade historiska omfattning; Copernicus beskriver flera Level-2A-baslinjer med olika historiska perioder och en pågående migration till ny STAC-katalog ([Copernicus baseline](https://documentation.dataspace.copernicus.eu/Data/Others/Sentinel2_L2A_baseline.html), [katalogmigrering 2026-12-09](https://dataspace.copernicus.eu/news/2026-12-9-replacement-current-stac-catalogue-api-sfeos-stac-api)). Dessa dokument bevisar inte orsaken till just våra tomma svar.

## Nästa isolerade metodtest

En ny diagnostik `scripts/probe_sentinel_historical_year_controls.py` gör enbart metadata-sökning mot samma STAC-host och collection `sentinel-2-l2a`:

1. Ursprungligt retrospektivt ±90-dagarsfönster (identiskt med #2).
2. Kalenderåret före rapporterat datumår.
3. Kalenderåret för rapporterat datum.
4. Kalenderåret efter rapporterat datumår.
5. Juni 2024 som fungerande månadskontroll.
6. Känd scen inom ±1 sekund, kontrollerad med exakt ID, datum och footprint.

Endast historiskt **år** lagras, inte källens exakta avverkningsdatum, ID, geometri eller råfrågor. 6 varianter × GET/POST + 1 exakt-ID-lookup = **max 13 Item Search**, ingen pagination, vardera historisk fråga `limit=1`; känd tidskontroll `limit=50`. Geografiska filter används inte. Om ett eller flera år visar träffar men ±90-dagarsfönstret saknar scener, undersök tidsupplösning/index och datumfördelning. Om äldre år är tomma, gör separat käll-/katalogtäckningsjämförelse och kontroll mot produktmetadata; dra inga negativa avverkningsslutsatser.

## Nästa konkreta arbetssteg

1. Kontrollera PR:s fokuserade offline-tester och övrig CI.
2. Efter merge: [Sentinel STAC historical year controls](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-historical-year-controls.yml) > Run workflow > `main` > `confirm_metadata_only=true`.
3. Hämta `sentinel-stac-historical-year-controls`, verifiera vad varje år faktiskt returnerar för GET och POST samt `temporal_positive_control_status=matched`. Att ett workflow är grönt är inte bevis på scenkatalogtäckning.
4. Därefter välj en **separat read-only fempolygonpilot för planerade avverkningsanmälningar** med källsnapshot, unika ID-hashar, giltiga geometrier, tidsfönster och kompletta katalogmetadata innan före/efterpar kan väljas.

**Spärrar:** Ingen pixel-/asset-/rasterhämtning, ingen automatisk skogsförändringsklassificering, inga produktionslarm, ingen kundvisning eller Azure-/Supabase-write. Regional produktionsmonitor fortsatt stoppad. Första baslinjen får inte ge historiska larm. Ofullständig körning får aldrig ge falska borttagningar eller slutsatsen oförändrad skog. Arkivpilot kvar 8/9.
