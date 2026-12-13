# Versionerad aggregerad replay-commitment v1 (offline)

## Utgångsläge och verifierad evidens

Nationell replay [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49097693066) är verifierad via faktisk GitHub-artifact, se [fristående körningsrapport](NATIONAL_HARVEST_AZURE_GEOMETRY_REPLAY_RUN1_20261213.md) när dokumentations-PR #1377 är mergad. Den gav `133809` originalobjekt, `133799` accepterade geometrier, `10` karantänfall, full ID/dispositionsparitet och samma-process replay. `elapsed_seconds=2789.426` (~46,5 minuter); peak RSS `3748056` KiB (~3,57 GiB). Den äldre rapporten innehåller **ingen aggregerad replay-commitment**.

## Ny isolerad kod och avsikt

- `scripts/harvest_derived_commitment.py`: `harvest-replay-commitment/v1`, domänseparerad SHA-256 över deterministisk kanonisk JSON med snapshot-ID, originalexport-SHA, projektion/diagnostik/partition/geometry-binding-versioner, registrerad Shapely/GEOS/Pyproj/PROJ-runtime, privata ID/status/felorsaksrader och projicerade WKB-digests per ID. Före hash krävs exakt disjunkt partition och att alla, och endast, projicerade ID:n har en giltig SHA-256-geometridigest.
- `scripts/harvest_derived_parity.py` returnerar enbart `replay_commitment_version` och `replay_commitment_sha256` i den redan aggregerade rapporten, aldrig privat ID-lista eller enskilda geometridigests.
- `scripts/harvest_frozen_manifest_replay.py` jämför commitment från oberoende härledning inom samma process med den som rapporterats via census/paritet. Befintlig replay-kontroll behålls.
- Syntetiska regressioner omfattar ordningsoberoende, samma källfil, ändrat geometrihashvärde, karantänorsak, runtime, saknad digest samt främmande ID. CI täcker också nationell census och fryst manifesttest.

**Begränsningar:** En SHA-256-commitment är varken signerad attestering, identitetsskyddande kryptering eller oberoende bevis för korrekt historisk CRS. Identiska aggregerade checksummor i **separata** körningar kan ge byteexakt jämförbarhet för intern representation med angiven runtime, men innebär varken geometri-/kartutgivningsrättighet eller godkänd metermässig indexering. Versionsberoenden är ännu inte pinade; käll-/exportmanifestet är fortsatt ett separat gate.

## Nästa steg och spärrar

1. Verifiera PR-CI och testa att exakt samma privata in-memory representation ger samma SHA över upprepad körning och att manipulerade orsaker/geometridigests stoppas/skiljs åt.
2. Efter merge kan ett kommande manuellt huvudgrenstest generera den första nationella commitment-hashen; kör inte detta automatiskt bara för att ett test passerade – cirka 46,5 min bearbetning i tidigare körning.
3. Besluta om separat tvärkörningsjämförelse med fixerad runtime/beroenden samt mätbara minnes- och tidsgrindar. Bevara inga enskilda ID:n/digests i GitHub-artifact.
4. Fortsätt historisk CRS-proveniensutredning separat. `historical_crs_verified=false`, `serving_approved=false`, `source_removal_inference_allowed=false`; inga nya larm, geometriereparationer, Azure-skrivningar eller kundsökningar.

Inga gemensamma stora statusdokument ändras i denna PR; en samordnad handover-länkning görs efter merge och CI-bevis.
