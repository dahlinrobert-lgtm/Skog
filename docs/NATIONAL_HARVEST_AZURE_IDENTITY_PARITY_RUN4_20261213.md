# Verifierad nationell Azure-identitetsparitet – projektionscensus #4 (2026-12-13)

## Beviskedja

- [PR #1365](https://github.com/dahlinrobert-lgtm/Skog/pull/1365) `feat(test): integrate quarantine identity parity into national census` är mergad, merge commit `f2f2cd6149a6b4bb82d07e1f9091f8c751984999`.
- [National harvest Azure projection census #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49042243547), run ID `49042243547`, körde exakt merge-SHA `f2f2cd6149a6b4bb82d07e1f9091f8c751984999`. GitHub-status `completed/success`; job `benchmark` och dess steg för syntetiska tester, dedikerad reader-login, read-only snapshotnedladdning, snapshot/manifest/hash/restore-verifiering, census och aggregate-only artefaktuppladdning passerade.
- Faktiska GitHub-artefakten [#16646281306](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49042243547/artifacts/16646281306) hämtades och `projection-census.json` avlästes. ZIP SHA-256 `2fe3877780a846e737771082ee9d8c00485e13bb8f488b6f2e721702f47f3e00` matchar GitHubs registrerade digest. Artefaktens angivna utgångstid 2026-12-13T23:58:16Z; permanenta aggregerade resultat finns nedan.

## Verifierat aggregerat resultat

Fryst source snapshot `20261202T180727Z`, export-SHA256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`. `record_count=133809`; `unique_source_id_count=133809`.

`identity_partition.version=harvest-quarantine/v1`, `source_count=133809`, `projected_count=133799`, `quarantine_count=10`, `quarantine_reasons={"invalid_source":8,"projected_invalid_topology":2}`, `identity_partition_verified=true`.

Den verifierade validatorn kräver en exakt disjunkt uppdelning av source-ID:n (alla täckta, ingen dublett, inget främmande eller överlappande ID). Alla ID:n hålls i minnet och ingår **inte** i publicerad aggregatrapport; inga käll- eller geometrifiler publicerades som artefakter.

Originalinvaliditet `Self-intersection=6`, `Nested shells=1`, `Hole lies outside shell=1`; `other_rejected=2` med `projected_invalid_topology=2`; `diagnostic_version=projection-rejections/v2`. Min/max projicerad/geodetisk areakvot `0.9991721491950173` / `1.0034055619324649`. Siffrorna reproducerar census #3; inget tyder på förändrat snapshot.

## Gränser och spärrar

- `source_removal_inference_allowed=false`; karantän är **inte** bevis för källborttagning, och får aldrig utlösa kundlarm.
- `historical_crs_verified=false`, `serving_approved=false`, `source_crs_assumption=EPSG:4326` – historiska requestparametrar och 536/536 GeoJSON-batcher är belagda, men originalserverresponsernas CRS-proveniens saknas fortfarande. Se [CRS-utredningen](NATIONAL_HARVEST_AZURE_PROJECTION_CENSUS_RUN3_CRS_PROVENANCE_20261213.md).
- Detta är en **in-memory census-kontroll**, inte en persisterad härledd datasetleverans. Source-/exporthash kontrolleras av befintligt workflow, men partitionen är inte en separat lagrad signerat/versionsbunden geometriprodukt. Kundsökning, STRtree/grid-metertest på den här källan, produktionsmonitor och aviseringar förblir blockerade.
- Originaldata och Azure-behörigheter ändrades inte; läsoperationer från befintlig privat analyskopia, ingen automatisk geometrireparation.

## Nästa konkreta arbetssteg

1. Fortsätt separat, read-only inventering av historiska originalresponser eller versionsbundet tjänstekontrakt från **2026-12-02**; begärda `outSR=4326` och dagens endpointuppgifter får inte ersätta oberoende responsbevis.
2. Utforma en **offline, versionsbunden härledd testrepresentation** som binder export-SHA, snapshot-ID, transformation-/diagnostikversion och exakt per-ID-disposition utan att ändra källarkivet. Håll faktiska ID:n/geometrier i privat/in-memory kontext. Implementera inte molnlagring eller kundserving utan separat godkännande.
3. Definiera fullständighets-, fail-closed-, replay- och karantänstabilitetsgrindar (inklusive identitets- och geometriändring över snapshots) innan framtida meterbaserat indexbenchmark får köras.
4. Nästa **samordnade** dokumentuppdatering får länka denna rapport i `docs/AI_HANDOVER.md`, `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md`; undvik parallella edits av de omfattande gemensamma dokumenten.
