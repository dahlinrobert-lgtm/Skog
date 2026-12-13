# Verifierad nationell Azure-geometrireplay #2 – 2026-12-13

## Beviskedja

- [National harvest Azure geometry replay #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49102830410) med workflow_dispatch på `main`, exakt head-SHA `82339c93a7f00c2f75fefd0692c57a054a9a6cdb` (merge PR #1378), `completed/success`, attempt 1; jobb-ID `151044634014` (benchmark), alla steg successful, inklusive regressionstester, läsbehörig Azure-inloggning, read-only snapshotnedladdning, experimentell replay, aggregate-only artifact och borttagning av temporära filer.
- Faktisk rapport `geometry-replay.json` hämtades och öppnades från GitHub-artifact `16673411854`, ZIP-SHA-256 `0e55f3aee09326c2af622bf1884dd08307d09a37c3490848a4a02e6979c7b22c` jämfördes och matchade GitHubs deklarerade digest. Artifact löper ut 2026-12-14T12:02:40Z.
- Käll-snapshot `20261202T180727Z`, export-SHA-256 `b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`, canonical SHA `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.

## Verifierade resultat från rapporten

- Exakt `133809` käll-ID:n, `133799` experimentellt projicerade och `10` karantänobjekt (`invalid_source: 8`, `projected_invalid_topology: 2`).
- `identity_partition_verified=true`, `exact_disposition_parity=true`, `geometry_digest_coverage=133799`, `manifest_binding_verified=true`, `same_process_geometry_replay_verified=true`.
- **Första observerade nationella aggregerade kontrollsumma**, `replay_commitment_version=harvest-replay-commitment/v1`, `replay_commitment_sha256=74db0a9dc3bb102c27b36c7ca36e91bcebb6c79f6e16d95b972fcdeafaf289f2`. V1-commitment binder intern ID/status/orsak och WKB-digests per accepterad geometri plus källhash/snapshot/projektionsversioner och runtime, utan att publicera dessa rader eller geometrier.
- Bearbetningstid `elapsed_seconds=2696.924` (~44 min 57 s). Linux-process peak RSS `3750256` KiB (~3.5765 GiB). Dessa värden är bearbetningsstegets processmått, inte total workflowtid eller molnkostnad.
- Runtime: Shapely `2.2.0`, GEOS `3.14.1`, Pyproj `3.8.0`, PROJ `9.8.1`. Samma versionsetiketter som replay #1, men dependencies är inte versionspinade.
- `historical_crs_verified=false`, `serving_approved=false`, `source_removal_inference_allowed=false`.

## Jämförelse med verifierad replay #1

[#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49097693066), rapport i [RUN1-dokumentet](NATIONAL_HARVEST_AZURE_GEOMETRY_REPLAY_RUN1_20261213.md), gav samma käll-/accepterade-/karantänantal och orsaksfördelning, identitetsparitet, runtime-etiketter, med `elapsed_seconds=2789.426` och `peak_rss_kib_linux=3748056`. Skillnaden i bearbetningstid är -92.502 sekunder (~3.3 %). Replay #1 hade **inte** `replay_commitment_sha256`: varken identisk cross-run commitment eller byteidentisk output mellan separata processer har alltså kunnat visas.

## Nästa steg och spärrar

1. Bevara denna exakta nationella commitment i separat verifierad dokumentation som jämförelsebaslinje; verifiera dess version, käll-SHA, snapshot, runtime och samtliga klassificeringar för varje senare separat körning innan SHA-jämförelsen.
2. En tredje nationell read-only replay får bara startas som uttryckligt, manuellt beslut. Mät då tid/minne och kontrollera att `replay_commitment_sha256` exakt matchar `74db0a9dc3bb102c27b36c7ca36e91bcebb6c79f6e16d95b972fcdeafaf289f2`. Om mismatch: fail-closed, undersök orsaken utan individ-/geometriexport.
3. Separat arbete: lås eller manifestbind geospatiala beroenden innan jämförelse om prov mellan runtimeversioner ska undvikas; behåll gamla artefakter i arkiv/logg enligt befintliga retentionvillkor (den nedladdningsbara artifacten har ett dygns retention).
4. Undersök ursprungliga historiska CRS-evidensen. En replay-SHA är inte CRS-attestering eller serving-approval. Nationell STRtree/grid-metertest, kundvisning, automatiska geometriereparationer och falska borttagningslarm är fortsatt blockerade.
5. Gemensamma statusdokument är inte ändrade på grund av parallella dokumentredigeringar; länka in denna verifierade rapport i en samordnad handover-PR när lämpligt.

Ingen ny Azure-skrivning, källserverhämtning eller kundpublikation genomfördes i denna analys.
