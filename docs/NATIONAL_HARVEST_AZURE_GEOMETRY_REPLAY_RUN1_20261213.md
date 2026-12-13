# Verifierad nationell Azure-geometrireplay #1 – 2026-12-13

## Beviskedja

- [PR #1375](https://github.com/dahlinrobert-lgtm/Skog/pull/1375) mergad, merge-SHA `0dda380a7c947fb26003c7e9a5ae6452cb25d948`.
- [National harvest Azure geometry replay #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49097693066), run ID `49097693066`, `workflow_dispatch` på `main`, exakt samma head-SHA; `completed/success`, attempt 1. Job `benchmark` ID `151028389405`: installation, regressionstester, dedikerad Azure-reader-login, read-only snapshotnedladdning, nationell replay, aggregate-only artifact och borttagning av temporära filer lyckades enligt GitHub-jobbstegen.
- Faktiska artifact [#16671435754](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49097693066/artifacts/16671435754), filen `geometry-replay.json`, hämtades och öppnades. ZIP SHA-256 `f95de79c2529fed6d80ab53a6fede36ba8a879eccc75b903179cf1f4638e9eb2` jämfördes och matchade GitHubs digest. Angiven artifact-expiry 2026-12-14T11:08:19Z.

## Verifierat rapportinnehåll

- Fryst snapshot `20261202T180727Z`, `source_sha256=b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2`, canonical SHA `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- `source_count=133809`; `projected_count=133799`; `quarantine_count=10`, fördelat `invalid_source=8` och `projected_invalid_topology=2`.
- `identity_partition_verified=true`; `exact_disposition_parity=true`; `geometry_digest_coverage=133799`; `manifest_binding_verified=true`; `same_process_geometry_replay_verified=true`.
- `elapsed_seconds=2789.426` (46 min 29,426 s), `peak_rss_kib_linux=3748056` (~3,574 GiB enligt 1024² KiB per GiB). Tid gäller bearbetningssteget, inte total workflow-väggtid; peak RSS är processens Linux-ru_maxrss, inte fullständig GitHub-runner- eller Azure-kostnad.
- Miljö: Shapely `2.2.0`, GEOS `3.14.1`, Pyproj `3.8.0`, PROJ `9.8.1`. Versionsetiketter registrerades i körningsrapporten; beroenden är inte pinade.
- `historical_crs_verified=false`, `serving_approved=false`, `source_removal_inference_allowed=false`; inga individuella käll-ID:n, koordinater eller geometrier i JSON-rapporten.

## Tolkning och begränsningar

Körningen bekräftar exakt in-memory ID/status/orsaksparitet mellan census och härledning, digesttäckning för accepterade geometrier, samt deterministisk replay inom **samma process** för denna källbyteversion och miljö. En identisk framtida process/annan runner har inte verifierats. Varken WKB-kontrollsummor eller requestens `outSR=4326` ger självständigt bevis för den ursprungliga serverresponsens historiska CRS. Ingen spatial index-/meterbenchmark, kundvisning, produktionsmonitor, geometriereparation, borttagningslarm eller Azure-skrivning godkänns.

## Nästa konkreta arbetssteg

1. Inför separat, sanerad SHA-256-baserad **aggregerad replay-commitment** över sorterade interna dispositioner och projicerade WKB-digests samt explicit källhash/snapshot/versioner/runtime. Den får inte publicera ID:n, digests per ID eller koordinater. Dokumentera att en hash inte är signerad attestering eller historiskt CRS-bevis. Syntetiska testfall ska skilja samma antal med annat ID/orsak/geometri och kontrollera determinism.
2. Efter kod- och CI-granskning avgör om ytterligare nationell replay är proportionerlig (~46,5 min bearbetning); jämför aggregerade commitments mellan **separata** körningar och med matchad runtime. Kontrollera samtidigt fullständighet och fail-closed.
3. Fortsätt separat historisk CRS-proveniensutredning från bevarade originalsvar/versionsbundna tjänstekontrakt. Spärra STRtree/grid-metertest och serving tills proveniens samt användarbeslut är klara.
4. Nästa samordnade dokumentpass kan länka rapporten i `docs/AI_HANDOVER.md`, `docs/SKOGSKOLL_SOURCE_STATUS.md`, och `docs/SKOGSKOLL_DATA_OVERVIEW.md`; undvik parallella edits av dessa stora delade filer.
