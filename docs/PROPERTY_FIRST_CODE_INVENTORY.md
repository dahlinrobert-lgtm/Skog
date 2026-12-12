# Fastighetscentrerad MVP – första kodinventering

2026-12-12. Baslinje: main efter PR #1321. Avgränsad statisk granskning, inga nya körtester.

## Kod och gap
- scripts/property_lookup_pilot.py (blob b79eb9cdf54fdb2b9a7e06f39c925ee535aa449b): Gräsmyr, koordinatprov mot intern Min karta-endpoint, kandidatlista, inte auktoritativ beteckningssökning. scripts/test_property_lookup.py är manuell nätverksprobe, inte offline-test. Ingen återanvändning av endpoint i kundprodukt.
- scripts/match_forest_events_to_cadastral_areas.py (806b90206518d9cf3f61b8e90c571f7287b9dffc): GPKG/arkivläsning, semantic_exclusion, match_event_features, registerenhetsreferensgruppering och arealfördelning. Event→fastighet, inte beteckningsindex. Subthreshold hanteras separat; kontrollera att rå positiv area bevaras i ny sökmodell. tests/test_match_forest_events_to_cadastral_areas.py innehåller syntetiska polygoner och flerreferenstester.
- scripts/cadastre_spatial_matching_pilot.py (0dff0beb41b23ce3d41cd640518c39f895ff4552): fryst 1631-eventbaseline, aggregerad rapport, privat review; inte kund-API. Befintliga tester kontrollerar baseline och proveniens.
- skogskoll/index.html (7fdecf6eeff4d2b0d10f0efd6d6675d95a2305ad): fastighetspolygon uttryckligen nästa funktion, officiell API-åtkomst kräver prövning; watch-area repository anslutet. docs/index.html visar äldre preliminära Gräsmyr-resultat, inte kundsökning.
- skogskoll/src/geometry-match.mjs (6b1cd84973e3d744f88555a47a9fca7508f0d541): geometryMatchesWatchArea, lokal preview; inte auktoritativ arealmotor.
- skogskoll/db/schema.sql (821639306dfe699f1f94897c89a4e40ce9aab8a6): watch_areas, source_observations, alert_events, push_subscriptions och ägarpolicyer. Live RLS/CRUD och leverans ej verifierade här.
- skogskoll/src/change-feed-contract.mjs (6aace267d23dba2355564186996d5eafbfe1d761): evaluateSnapshotPair och buildFeedEvents, tyst första baslinje, komplett jämförbart scope, rights evidence, first_seen/changed, inga removal events. Inte komplett spatial kundfeed; baseline-validering och dubblettsemantik behöver separat test.
- docs/SKOGSSIKT_V1_IMPLEMENTATION_AUDIT.md: tidigare inventering av Auth, CRUD, PostGIS RPC, historik och kundfeed. Migrationer och livekonfiguration inte återgranskade i denna etapp.

## Första integrationsprov
Föreslagen avgränsning: offline Python-test med syntetisk beteckning→registerenhetsreferens→samtliga kvalificerade områdesfeatures→match_event_features→lagerindelat resultat. Återanvänd matcher och dess testfixtures efter fullständig granskning av funktionssignaturer, CRS och tröskelregler. Separat syntetiskt identitetsindex är en testadapter, inte produktionsregister. Testa tvetydig beteckning, flerdelad fastighet, flera referenser, liten positiv area, gränskontakt, närhet som separat relation, ogiltig geometri/CRS, partiell källa och rättighetsblockering. Planerade/utförda lager hålls åtskilda med källspecifik datumsemantik. Ingen verklig kunddata, API-anrop eller publicering. Om befintlig matcher inte kan representera rå relation ska gapet visas, inte döljas med en alternativ motor.

Nästa steg: fullständig granskning av matcher och fixtures samt befintlig CI-konfiguration; implementera isolerat E2E-prov på separat branch. Ingen ny molnresurs, inga rättighetsbeslut, F-03–F-06 fortsatt öppna och regional monitor stoppad.
