# Nationell projektionscensus #3 och historisk CRS-proveniens – 2026-12-13

## Körning och verifierat resultat

[PR #1359](https://github.com/dahlinrobert-lgtm/Skog/pull/1359) mergad, merge commit `46bcab6425dcc4dac67925537d1e8e3f176e69e2`. Manuell [National harvest Azure projection census #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49039267186), GitHub run ID `49039267186`, kördes från exakt den merge-committen och avslutades `completed/success`: syntetiska tester, dedikerad Azure reader, read-only snapshotnedladdning, kontroll av snapshot/manifest/hash, census och aggregate-only artefaktuppladdning passerade.

Rapportartefakt [#16644883133](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49039267186/artifacts/16644883133) laddades ned och ZIP-innehållets `projection-census.json` granskades. GitHubs ZIP-SHA256: `78327aff87b468ee998a0c21490bc72109c5af66821475611e25f6fbf90c81c0`. GitHub rapporterade utgångstid 2026-12-13T23:35:15Z; de verifierade aggregerade talen bevaras nedan.

Fryst källsnapshot `20261202T180727Z`, export-SHA256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`. `record_count=133809`, `unique_source_id_count=133809`; `projected=133799`, `invalid_source=8` (Self-intersection 6, Nested shells 1, Hole lies outside shell 1), `other_rejected=2`. `diagnostic_version=projection-rejections/v2`; parent `invalid_projected_geometry=2`, med underkod **`projected_invalid_topology=2`** och inga andra rapporterade efterkontrollkoder. Kontrollordningen avbryter vid första fel; det innebär inte att senare kontroller testats på dessa två objekt. Min/max projicerad/geodetisk areakvot `0.9991721491950173` / `1.0034055619324649`. `historical_crs_verified=false`, `serving_approved=false` i faktisk JSON. Ingen automatiserad reparation.

## Historisk CRS-proveniens – vad som faktiskt kan beläggas

Arkivmanifestet på `main`, `data/national/latest-manifest.json`, redovisar `snapshot_id=20261202T180727Z`, `status=complete`, `workflow.run_id=46935593703`, `workflow.run_attempt=1`, 133809 ID/features, två stabila inventeringar, 0 saknade ID efter retry och 0 dubbletter. **Samtliga 536 batchdiagnostikposter anger `response_format=geojson`**; `missing_id_retry_count=0`. Detta är bevis för den lagrade insamlingsdiagnostiken, inte en kopia av de ursprungliga serverresponserna.

Den ursprungliga [GitHub Actions-körningen 46935593703](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935593703) (2 december 2026) är `completed/success`, `workflow_dispatch` på `main` och commit `31390905d01382e312617d69bf9fabe43e07b5af`; båda jobben `test` och `archive` avslutades success. På **exakt denna historiska commit** visar `scripts/monitor_national.py` att varje ordinarie featurebatch begär `outSR="4326"` och `f="geojson"`; fallback till `f="json"` behåller `outSR=4326`. Insamlingen begär också `outSR=4326` vid enskild ID-retry. Historiska workflowet `.github/workflows/national-monitor.yml` körde just `python scripts/monitor_national.py`, följt av arkiv-PR. Den historiska insamlingskodens Git-blob SHA-1 är `20ac69986977ea690a553356a1bdc76a4eae7f65`, samma som aktuell insamlingsfil vid granskningen.

Återställningskoden `scripts/restore_national_archive.py` återspelar arkivkedjan och skriver till en separat export utan reprojektion. Det finns alltså en verifierad kedja **historisk request-parametrisering → insamlingsmanifest → arkivrestore → SHA-bunden Azure-analyskopia → experimentell projektion**.

**Begränsning:** Den bevarade batchdiagnostiken innehåller inte råa responsers `crs`/`spatialReference` eller källleverantörens ursprungliga CRS-metadata. Historisk respons-CRS och fullständig käll-CRS för varje koordinat kan därför inte bevisas oberoende enbart med den här kedjan. `source_crs_assumption="EPSG:4326"`, `historical_crs_verified=false` och serving-grinden ska fortsätta gälla. Koordinatintervall och areakvoter är stödjande rimlighetskontroller, inte fullständiga proveniensbevis.

## Nästa konkreta arbetssteg

1. Fastställ om bevarade originalresponser eller versionsbundet tjänstekontrakt från **2026-12-02** ger oberoende bevis för respons-CRS. Undvik att anropa Skogsstyrelsens server för historiskt bevis och använd inte dagens metadata som historiskt facit.
2. För de två `projected_invalid_topology`: gör separat offline, aggregerad och sanerad topologisk underdiagnostik (fasta Shapely-felkoder, inga identifierare, koordinater, geometrier eller exception-meddelanden), endast om den tillför beslutsunderlag. Reparera inte originalgeometrier; dokumentera eventuell härledd testgeometri och versionskontrakt separat.
3. Fortsätt inte med nationell STRtree/grid-metertest, kundvisning eller fastighetsbuffert mot den frysta källan innan CRS-proveniens och explicit karantän-/paritetskontrakt är godkända. Regional produktionsmonitor och larm förblir spärrade.
4. Nästa samordnade dokumentationspass får länka denna fristående rapport från `docs/AI_HANDOVER.md`, `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md`, utan samtidiga överlappande redigeringar i dessa stora filer.
