# Sentinel historical year controls #2 – stopp före Sentinel-2-perioden

**Datum:** 2026-12-12. **Källa:** [Workflow #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49021476214), PR [#1317](https://github.com/dahlinrobert-lgtm/Skog/pull/1317).

## Faktiskt verifierat

- PR #1317 mergad, merge commit `215a45a7e66c46ec69f1d4bc18033e57bddcecd6`.
- Offlinejobbet lyckades med 5 av 5 tester.
- Livejobbet misslyckades på steget `Compare original window, adjacent years, June 2024 and known acquisition`. CLI skrev `status: failed_closed`, exit code 2 och `item_search_requests_attempted: 0`. Sanerad artifact saknades eftersom steg för validering/uppladdning hoppades över. **Exakt feltyp loggades inte**, och det tidigare talet noll är en default vid undantag, inte en oberoende nätverksräknare.
- Verifierad tidigare pilotrapport dokumenterar **sample index 6 = 2013-08-05** och **sample index 9 = 2019-07-21**, se [AI_HANDOVER.md](AI_HANDOVER.md), avsnitt om Sentinel pilot #25. Det bekräftar att föregående diagnostik använde en 2013-händelse, långt före Sentinel-2:s driftsperiod.
- Aktuell kod `run_historical_year_controls` avvisar uttryckligen år före 2016 **innan** katalog-preflight/Item Search. Därför är den främsta kodbaserade förklaringen en korrekt fail-closed-grind för ett olämpligt testurval. Exakt undantag i den misslyckade körningen kunde inte avläsas, varför orsaken klassificeras `code-path-correlated`, inte loggbevisat undantag.
- Historiska tomma datumfrågor för urval #6 motsvarar ett fönster runt 2013, alltså inte ett prov av tillgängliga Sentinel-2-scener. Resultaten får inte användas för att dra slutsatsen `no_imagery`, `no_change` eller inget avverkningsutfall.

## Avgränsad korrigering

1. Ändra den manuella årsdiagnostikens `--sample-index` från **6** till **9**. Det behåller den befintliga, verifierade deterministiska 12-polygonskohorten och använder en post-Sentinel-2-händelse från 2019. Även CLI-default ändras till 9, medan gamla urval och referensdata bevaras oförändrade.
2. **Behåll** fail-closed-valideringen mot år före 2016. Modifiera inte historiken, källankare eller urvalsalgoritm för att kringgå skyddet.
3. Vid undantag rapporterar CLI enbart säker `error_type` och `item_search_requests_attempted=null` när exakt nätverksantal inte kan fastställas; hävda inte noll utifrån default. Workflowet validerar även fail-closed-rapporter innan uppladdning och laddar upp sanerad artifact vid misslyckad körning när säkerhetskontrollen passerar.
4. Lägg till tester för 2013-avvisning innan STAC-preflight samt korrekt CLI-default och fail-closed-rapport.

## Verifiering och nästa arbetssteg

Efter att den separata korrigerings-PR:en fått gröna kontroller och mergats:

- Kör ett **nytt** manuellt [Sentinel STAC historical year controls](https://github.com/dahlinrobert-lgtm/Skog/actions/workflows/sentinel-stac-historical-year-controls.yml) på main med `confirm_metadata_only=true`. Återkör inte tidigare workflowförsök med gammal kod.
- Granska artifact för sex tidsfönster: 2019 års urvalsfönster, 2018/2019/2020, juni 2024 och känd scen ±1 sekund. Kräv giltig ID-fri positiv kontroll i GET/POST innan vidare slutsatser.
- Därefter avgör vi om geografisk metadata och faktiska före-/efterpar för **de fem planerade avverkningspolygonerna** kan prövas separat.

**Fortsatta spärrar:** Ingen pixel-/asset-/rasterhämtning, inga automatiska förändringslarm, ingen kundvisning eller ändring av nationella arkivet/Azure/Supabase. Regionala produktionsmonitorn förblir stoppad. Arkivpiloten ligger fortfarande på 8/9.
