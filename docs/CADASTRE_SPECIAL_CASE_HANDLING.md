# Hantering av specialfall vid geometrisk fastighetsmatchning

**Status:** generell gransknings- och presentationsregel för den befintliga read-only-matchningen. Regeln gör inte anspråk på juridisk fastighetsbestämning.

## Grundprincip

En avverkningspolygon kan beröra flera fastighetsområden. Matchningen ska beskriva den faktiska geometriska relationen, inte välja en juridiskt eller kommersiellt primär fastighet. Alla kvalificerade referenser och deras proveniens ska bevaras.

## Beslutsregler

1. **Behörig kandidattyp.** Endast konventionella 2D-polygoner av typen `fastighetsområde` med en icke-tom `registerenhetsreferens` får ingå bland vanliga fastighetskandidater. Semantiska undantag (bl.a. `outrett`, `shared_property`, `fishery`, 3D-objekt, saknad referens och oklassificerade objekt) redovisas separat. De får inte tilldelas som vanliga fastighetskandidater.
2. **Flera källfeatures, samma referens.** Behåll varje källfeature med paket, lager, FID och källattribut. Gruppera dem till en fastighetskandidat per unik `registerenhetsreferens`. Beräkna kandidatens unika överlapp genom union av skärningsgeometrier endast i minnet. Slå inte ihop eller skriv om källgeometrierna.
3. **Flera olika referenser.** Om två eller fler olika kvalificerade referenser har positiv överlapp över analysgränsen blir status `multiple_matches_review`. Behåll samtliga kandidater och redovisa överlapp i m²/ha och andel av händelsepolygonen per referens. Välj aldrig automatiskt en vinnare, inte ens när en kandidat står för nästan hela arealen.
4. **Små positiva överlapp.** Den nuvarande tekniska analysgränsen är 0,01 m². Den är en beräkningsparameter, inte en officiell gränstolerans. Överlapp över analysgränsen ska behållas i granskningsresultatet även om den är liten. En eventuell presentationsgräns (tidigare föreslagen 1 m²) får endast påverka hur en liten träff framhävs i UI – aldrig radera källträffen eller ändra kandidatstatus utan separat beslut. Träffar på eller under analysgränsen räknas som subtröskel; boundary-touch med noll area redovisas separat.
5. **Andelar normaliseras inte.** Redovisa varje referens andel av hela händelsepolygonen. Tvinga inte summan till 100 %. Om källpolygoner för olika referenser överlappar ska överskjutande överlapp redovisas separat; andelarna är varken sannolikheter eller en juridisk arealfördelning.
6. **Yta utanför kvalificerade kandidater.** Den får inte beskrivas som säkert oregistrerad mark. Den kan bero på geometriska luckor, subtröskelträffar eller semantiskt exkluderade objekt.
7. **Ogiltig geometri eller osäker CRS.** Stoppa analysen fail-closed. Reparera, förenkla, deduplicera eller transformera inte källgeometrier i tysthet. Analys sker i EPSG:3006 efter verifierad CRS-hantering.
8. **Ofullständigt underlag.** Ett avbrutet eller partiellt källuttag får inte ge status `unmatched` eller användas för att dra slutsats om frånvaro. Bevara separat körstatus och samtliga redan observerade träffar.

## Rekommenderad resultatform

Per avverkningspolygon ska rapporten innehålla:

- källans feature-ID och attribut/proveniens;
- händelsepolygonens beräknade area;
- en rad per unik kvalificerad fastighetsreferens med unik skärningsarea och andel av händelsearean;
- antal och proveniens för källfeatures bakom varje referens;
- semantiska undantag, subtröskelträffar och boundary-touch separat;
- union av alla kvalificerade kandidatöverlapp, area utanför denna union och eventuell överlappsexcess mellan olika referenser;
- tydlig status: `matched`, `multiple_matches_review`, `subthreshold_overlap_only`, `boundary_touch_only`, `unmatched` eller separat ofullständig körstatus.

## Tolkning av det verifierade Råneå-exemplet

Den read-only-analys som gjorts av två Skogsstyrelsen-polygoner mot Lantmäteriets kommunala GeoPackage visar varför regeln behövs: en polygon kan huvudsakligen ligga inom en fastighet men samtidigt ha mindre positiva överlapp med flera angränsande fastigheter. Även en mycket liten tredje skärning ska hållas åtskild från huvudöverlappet. Exakta fastighetsbeteckningar, objekt-ID:n och geometrier från den privata granskningen ska inte kopieras till publika dokument eller tester.

## Befintlig implementation och begränsning

`scripts/match_forest_events_to_cadastral_areas.py` implementerar redan kärnreglerna: behörig objekttyp, semantiska undantag, separat featureproveniens, gruppering per registerenhetsreferens, in-memory-union per referens, `multiple_matches_review`, separat subtröskel/boundary-touch och onormaliserade andelar. Denna regel dokumenterar hur resultaten ska tolkas och presenteras; den inför inget automatiskt juridiskt val.

Källor: `docs/CADASTRE_SPATIAL_REVIEW_ANALYSIS_2026-12-09.md`, `scripts/match_forest_events_to_cadastral_areas.py` och dess regressionstester.
