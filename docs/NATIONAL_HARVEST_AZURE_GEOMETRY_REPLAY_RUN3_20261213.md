# Verifierad nationell Azure-geometrireplay #3 och separat-körningsparitet – 2026-12-13

## Beviskedja

- [PR #1380](https://github.com/dahlinrobert-lgtm/Skog/pull/1380) är mergad, merge-SHA `c1c591bd23a504391e7ae1f55ce7d75cfc07ea28`. Baslinjegrinden `scripts/harvest_replay_baseline.py` är därmed i den kod som kördes.
- [National harvest Azure geometry replay #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49114646926) hade workflow_dispatch på `main`, exakt samma head-SHA `c1c591bd23a504391e7ae1f55ce7d75cfc07ea28`, attempt 1, `completed/success`. Job `benchmark` ID `151082057911`: installation, regressionstest, dedikerad reader-login, läsning av exakt Azure-snapshot, nationell experimentell replay, enbart aggregerad rapportuppladdning och borttagning av temporära originalfiler lyckades enligt GitHub-jobbstegen.
- Rapporterad artifact `16679551189` (`national-harvest-geometry-replay-49114646926`) hämtades och öppnades direkt. ZIP SHA-256 `677c2d4ef52c45c28c7753a70f8fe9859752cf60ecec2832769aba2255f320d9` beräknades från nedladdade bytes och matchade GitHubs registrerade digest. Inre `geometry-replay.json` innehöll 1340 bytes och inga ID-listor, koordinater eller rågeometrier. GitHubs artifact-retention sträcker sig till 2026-12-14T14:29:38Z.

## Verifierad separat-körningsparitet

- Baslinje: [nationell replay #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49102830410), verifierad i [RUN2-dokumentet](NATIONAL_HARVEST_AZURE_GEOMETRY_REPLAY_RUN2_20261213.md), med `baseline_run_id=49102830410`.
- **Exakt samma aggregerade commitment i två skilda nationella GitHub-run:** `replay_commitment_version=harvest-replay-commitment/v1`; `replay_commitment_sha256=74db0a9dc3bb102c27b36c7ca36e91bcebb6c79f6e16d95b972fcdeafaf289f2`. Körning #3 deklarerar dessutom `cross_run_baseline_verified=true`, och koden i `main` jämför commit, identitetsparitet, käll- och canonical-hash, karantänklassning, säkerhetsflaggor och runtime mot frysta konstanter från #2 innan den skapar success-rapport.
- Samma snapshot `20261202T180727Z`, `source_sha256=b992c98560f33c6a040237e54a8183125e2956b4bd1b4f7d78191bcd417b59e2` och `canonical_sha256=9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`.
- Exakt `133809` käll-ID:n, `133799` experimentellt projicerade geometrier och `10` karantänobjekt (`invalid_source:8`, `projected_invalid_topology:2`); `identity_partition_verified=true`, `exact_disposition_parity=true`, `geometry_digest_coverage=133799`, `manifest_binding_verified=true`, `same_process_geometry_replay_verified=true`.
- Samma rapporterade biblioteksversioner i #2 och #3: Shapely `2.2.0`, GEOS `3.14.1`, Pyproj `3.8.0`, PROJ `9.8.1`. Paketen är **ännu inte versionspinade** och hela exekveringsmiljön är inte signerad eller externt attesterad.
- `historical_crs_verified=false`, `serving_approved=false`, `source_removal_inference_allowed=false`; projektionens CRS-antagande är inte självständigt historiskt bevisat. Inga kund-/kartfunktioner, meterindex, produktionslarm eller geometriereparationer har godkänts.

## Driftobservation – ökad bearbetningstid

- Run #2: `elapsed_seconds=2696.924` (~44 min 57 s), `peak_rss_kib_linux=3750256` (~3,5765 GiB).
- Run #3: `elapsed_seconds=4104.745` (~68 min 25 s), `peak_rss_kib_linux=3746948` (~3,5734 GiB).
- Skillnaden är `+1407.821` s (~23 min 28 s; +52,20 %) i Python-stegets uppmätta bearbetningstid, trots identisk intern resultat-commitment och samma rapporterade geospatiala runtimeversioner. Processens peak RSS var nästan oförändrad. **Orsaken är inte utredd**; detta är inte bevis för någon särskild miljö-, nätverks- eller algoritmregression. Tiderna är inte hela workflowets körtid eller fakturerad molnkostnad.

## Nästa konkreta arbetssteg

1. Bekräfta PR-CI för denna isolerade dokumentation och merga efter granskning. Vid kommande samordnad statusuppdatering, länka dokumentet i `docs/AI_HANDOVER.md`, `docs/SKOGSKOLL_SOURCE_STATUS.md` och `docs/SKOGSKOLL_DATA_OVERVIEW.md`; stora delade MD-filer ändras inte här eftersom samtidiga förändringar orsakar svåra mergekonflikter.
2. **Ingen fjärde nationell replay behöver startas nu.** Granska befintliga GitHub-jobbtider och versions-/runner-metadata från #2/#3; designa sanerad, fasuppdelad offlineinstrumentering (manifestinläsning, census, härledning och jämförelse) utan enskilda objekt-ID:n/koordinater. Undvik att öka upprepade fullnationella traverseringar utan beslutad nytta. Optimera först efter explicit bevisad flaskhals.
3. Separat historisk CRS-utredning: bevarade originalsvar eller exakt versionsbunden kontraktskedja för data i frysta arkivet. Det finns ännu inte oberoende bevis för varje historiskt serverlevererad geometris CRS. Ingen nationell STRtree/grid-metertest, serving eller publik fastighetsmatchning före godkänd CRS- och karantänpolicy.
4. Bind vid behov framtida jämförelser till kontrollerat installerade bibliotek och betrodd runnerproveniens; identisk SHA bevisar byteidentisk representation under versions-/källbindning, inte jurisdiktion, äganderätt eller datakällans ursprungliga koordinatsystem.
