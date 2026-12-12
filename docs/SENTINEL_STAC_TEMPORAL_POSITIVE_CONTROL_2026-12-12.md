# Sentinel STAC – geografisk scope isolation #2 och nästa tidskontroll (2026-12-12)

## Aktuella verifierade resultat

- PR [#1315](https://github.com/dahlinrobert-lgtm/Skog/pull/1315) mergad i main, merge-commit `378759b84b14ca3ccd0977850f2e2d8dd3a3b0c3`.
- Manuell [Sentinel STAC geographic scope isolation #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49019670723), run-id `49019670723`, `offline-tests` och `live-metadata-only` är `completed/success`.
- Nedladdad och granskad artifact `sentinel-stac-geographic-scope-isolation` (ID `16636680401`), GitHub SHA-256 `a0d92e2cd5cf3b860010dc6ba96cb689b021b9352ddc4011bf9b37c2b50d311e`.
- Det tidigare kompletta *utförd-avverkning*-urvalet sample-index 6 användes, **inte** de fem planerade polygonerna. Samtliga sex Item Search-försök (GET och POST för varje filtervariant) gav HTTP 200, `application/geo+json`, FeatureCollection med `feature_count=0` och `has_next_link=false`:
  - `datetime_only`: GET 0, POST 0.
  - `bbox_datetime`: GET 0, POST 0.
  - `simplified_2m_datetime`: GET 0, POST 0.
- Säkerhetsinvarianter verifierade: 6/6 Item Search, inga asset-/raster-/quicklook-/pagination-/redirect-anrop, inga persistade ID:n/geometrier/request- eller response bodies, inga arkiv-, Azure- eller kundskrivningar.

## Tolkning

Att nollresultat erhålls **utan spatialt filter** innebär att geometriförenkling inte är första relevanta felsökningsvariabel. Det skiljer inte ännu mellan källans valda historiska tidsfönster, STAC:s täckning/index och datumfiltersemantik. `status=complete` betyder enbart att alla sex försök dokumenterades. Ett tomt katalogsvar får aldrig klassificeras som frånvaro av satellitobservationer, stabil skog eller ingen avverkning. Kontroll mot en känd STAC-scen krävs på **samma katalog och tidssemantik**.

## Implementerad nästa read-only-diagnostik

Ny separat kod och manuellt workflow `.github/workflows/sentinel-stac-temporal-positive-control.yml` jämför tre tidsfrågor med samma collection `sentinel-2-l2a`, samma exkludering av asset/links och **utan spatialt filter**:

1. Det befintliga retrospektiva källurvalets tidsfönster (limit 1), två metoder.
2. En separat kontrollmånad 2024-06 (limit 1), två metoder.
3. En känd sentinel-2-l2a-scenes faktiska förvärvstid ±1 sekund (limit 50), två metoder, med intern positiv kontroll av exakta item-ID:t, datum och topologiskt lika footprint. En ren exakt-ID-lookup körs först, vilket ger totalt högst **sju** Item Search-försök.

Referensitemets ID, koordinater och råa förfrågningar/svar loggas eller lagras aldrig. Om ID-lookup saknar giltigt referensitem avbryts tidsjämförelsen fail-closed. Ingen pagination; frånvaro av referensitem vid nästa-sida-länk är inkonklusivt. Rapporten särskiljer `complete` från `temporal_positive_control_status=matched`.

## Nästa steg och spärrar

1. Granska offline-CI och merga PR först vid grönt; inga automatiska nätverksanrop på PR.
2. Kör manuellt [Sentinel STAC temporal positive control](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-temporal-positive-control.yml) på main med `confirm_metadata_only=true`.
3. Hämta artifact `sentinel-stac-temporal-positive-control`; kontrollera båda metoderna för alla tre tidsfönster och att den ID-fria positiva kontrollen verkligen är `matched`, inte bara att workflowet är grönt.
4. Om de två positiva tidskontrollerna kan returnera scener men historiskt urval inte kan det: utred relevant historisk katalog/index eller källankare, därefter kontrollerat litet test med originalbboxes för de **fem planerade anmälningspolygonerna**; ingen slutsats om frånvaro.
5. Ingen pixelåtkomst eller rasterhämtning förrän metadata- och licens-/kostnadsgrindarna är verifierade och ett separat beslut fattas.

Arkivpiloten är fortsatt 8/9 och behöver en andra daterad källleverans för sista steget. Den regionala produktionsmonitorn förblir spärrad. Varken Sentinel-1/Sentinel-2-pixelanalys, Azure-/Supabase-write, kundpublicering eller skogsförändringsklassificering ingår i denna diagnostik.
