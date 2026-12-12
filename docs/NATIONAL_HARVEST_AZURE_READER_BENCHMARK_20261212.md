# Nationellt avverkningsarkiv – Azure reader-only serving benchmark #2

Datum: 2026-12-12 UTC. **Verifierad körning:** [GitHub Actions #49031900794](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49031900794), `completed/success`, `workflow_dispatch` på `main` SHA `805282b7ed07082a172de8f05599218d7989d38e`. Artefakt [#16640289553](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49031900794/artifacts/16640289553), `national-harvest-azure-serving-benchmark-49031900794`, ZIP SHA-256 `53a3fc294cb7face025f6c599e44938c8912809d75a593d3b47a4084187ef75b`. Rapporten kontrollerades direkt ur nedladdad artefakt, inte enbart utifrån workflowets gröna status.

## Vad körningen faktiskt bevisar

- Dedikerad GitHub OIDC Azure-reader loggade in, laddade ner exakt de tre förväntade objekten under `stskogkolldata/skogsstyrelsen-national-harvest/analysis-exports/20261202T180727Z/` och verifierade manifest, restore-rapport, JSON-byteantal, exportens SHA-256 och canonical SHA-256.
- Fryst källa: snapshot `20261202T180727Z`, **133 809 objekt**, JSON **319 998 857 byte**, SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`, canonical SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Fullständig schema-/geometriinventering genomfördes. Rapportstatus är **`census_complete_benchmark_blocked`**; benchmarkstatus **`not_run`**. Workflowets success avser alltså en lyckad, korrekt stoppad read-only inventering, **inte** en godkänd serving-prestandabenchmark.
- 114 249 Polygon, 19 560 MultiPolygon, 8 ogiltiga, 0 saknade/tomma/felaktigt parsade geometrier. 133 809 unika käll-ID:n, 0 saknade eller duplicerade ID:n.
- `Lannr` och `Lan` har värden på samtliga 133 809 rader, men länspartitionering är inte testad mot auktoritativa länspolygoner.
- Inga STRtree/grid 10/25/50 km/full-scan-jämförelser gjordes; ingen partitioneringsstrategi vald. Endast aggregerad rapport, inga rågeometrier, attributvärden eller käll-ID:n i artefakten. Ingen Azure-skrivning eller källändring.

## Extra korrekthetsgrind: koordinatsystem och enheter

Inventeringens samlade koordinatintervall är **x 11,138–24,117 och y 55,378–68,456**. Detta är förenligt med longitud/latitud i grader, **inte** typiska SWEREF 99 TM-koordinater i meter. Detta är stark diagnostik, men varken källans CRS-metadata eller en exakt transformation har ännu verifierats för denna JSON-export.

`scripts/benchmark_national_harvest_serving.py` beskriver fortfarande i benchmarkutdata en **antagen EPSG:3006**, och använder rutstorlek 10 000/25 000/50 000 i koordinatenheter. **Kör inte eller tolka någon metermätt grid- eller buffertbenchmark på exporterade koordinater innan CRS och transformation till ett verifierat meterbaserat arbets-CRS är fastställda.** GeoPackage-reserven som i annan inventering är EPSG:3006 bevisar inte automatiskt att just denna JSON-export är det. Den befintliga benchmarken blockerades i denna körning redan av ogiltiga geometrier.

## Nästa tekniska arbetssteg

1. Kontrollera JSON-exportens proveniens och den faktiska geometri-CRS:n från källkod/metadata. Verifiera transformkedjan och avstånds-/arealenheterna oberoende med kontrollerade geografiska testfall.
2. Återanvänd befintlig read-only [invalid geometry diagnostics](../.github/workflows/national-harvest-invalid-geometry-diagnostics.yml) och [normalization parity study](../.github/workflows/national-harvest-geometry-normalization-study.yml). Dokumentera typ av geometriavvikelse och `make_valid`-effekt; ersätt inte original eller välj automatisk reparationspolicy utan analys.
3. Bygg vid behov en **temporär, härledd** analysrepresentation med versionerad CRS-transformation och explicit beslutade polygonreparationer. Bevara 133 809 ursprungsposter, identiteter och historik oförändrade. Separera problematiska objekt/varianter från granskade data i stället för att tyst exkludera dem.
4. Kör ny read-only benchmark på verifierat meterbaserat dataset, jämför STRtree/grid mot komplett genomsökning och kräv exakt matchparitet före något val av indexering.
5. Undersök därefter motsvarande separat analyskopia för **utförda avverkningar** i Azure. Den existerande OneDrive-reserven av detta lager är **inte** i sig bevis på en verifierad Azure-serving-kopia.
6. Skydda gränserna för historik, källfullständighet, rättigheter och kundpublicering. Ingen produktionsmonitor, kundavisering, extern serverlast eller molnprovisionering får aktiveras av denna studie.

## Kända begränsningar

Detta är en daterad privat analyskopia, inte en livefeed, aktuell nationell komplethetskontroll eller tillstånd för kommersiell kundvisning. GeoPackage-reservens källdata och JSON-analyskopia kan ha olika observationstidpunkter och innehåll. Rapportartefakten har endast ett dygns retention; detta dokument bevarar verifierade aggregat och länkar men inte rådata.
