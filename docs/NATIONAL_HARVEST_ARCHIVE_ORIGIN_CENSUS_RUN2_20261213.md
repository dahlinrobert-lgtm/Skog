# Verifierad nationell arkivursprungsinventering #2 – 2026-12-13

## Beviskedja

- [PR #1383](https://github.com/dahlinrobert-lgtm/Skog/pull/1383) är mergad i main, merge-SHA `cb4274d0a5896070394e79eb90d686ecc7b87a34`. Inventeringskoden är `scripts/harvest_archive_origin.py` på main.
- [Harvest archive origin census #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49122750592) kördes från exakt samma main-SHA, workflow_dispatch, run attempt 1, `completed/success`. Job `test` (#151107558894) passerade syntetiska tester. Job `census` (#151107698969) passerade checkout, offline-rekonstruktion, SHA-bunden inventering och artifact-upload.
- Faktisk ZIP-artifact `16679333365` (`archive-origin-report`) hämtades och öppnades. Byteberäknad ZIP-SHA-256 `d2d89b4b29ab7d1e60d09ad39ab9656d53333b68b59d96a48dc60ff79e4c9b70` matchar GitHubs registrerade digest. Inre `archive-origin-report.json` är 615 bytes, endast aggregerade antal, snapshotfilnamn, verifierad canonical-hash och säkerhetsflaggor. Artifaktens GitHub-retention löper ut 2026-12-14T14:43:02Z.
- `record_count=133809`; `canonical_sha256=9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`, lika med den tidigare granskade nationella baslinjen. Befintlig `restore_state` gör fullständig arkivaudit före inventering; slutlig state och strikt feature-map jämförs exakt.

## Verifierad faktisk förälderkedja

1. **20261128T124344Z.json.gz – full baslinje**
2. **20261129T001104Z.json.gz – delta från föregående**
3. **20261202T180727Z.json.gz – delta till fryst slutläge**

Payloadfilerna `20261024T225743Z.json.gz` och `20261101T120245Z.json.gz` finns bevarade men är **inte förfäder till fryst head** enligt inventeringens rekursiva `base_snapshot`-kedja. Denna rapport visar lagringsursprung för **kvarvarande** poster, inte varje tidigare registrerad händelse eller alla historiska borttagningar.

## Exakt proveniensfördelning för 133809 kvarvarande objekt

| Lagringsursprung | Senaste feature-payload | Senaste lagrade geometri-payload |
|---|---:|---:|
| 2026-11-28 | 131863 | **131893** |
| 2026-11-29 | 2 | **0** |
| 2026-12-02 | 1944 | **1916** |
| **Summa** | **133809** | **133809** |

Den 28 november svarar för **98,57 %** av geometripayloadens ursprung. Ett feature-attribut kan uppdateras i delta utan att geometri lagras på nytt (`geometry_unchanged`); därför är fördelningarna olika. De två grupperna är båda fullständiga, separata partitioner av samma 133809 kvarvarande ID:n.

## CRS-bevisgräns

- `historical_crs_verified=false`, `serving_approved=false`, `source_removal_inference_allowed=false` i faktisk rapport. Inga koordinater eller råfeature-payloads exporteras.
- Detta bevisar **arkivlagringsursprung**, inte att den historiska serverresponsen för den 28 november faktiskt levererades i EPSG:4326. Kod vid dess publiceringscommit `252be51b5b0eb1c9d1f94e4b116e5835b76950d2` begär `outSR=4326` och `f=geojson`, men den faktiska insamlingskörningens exekveringscommit och råa respons-CRS är ännu inte oberoende knutna till den bevarade fullbaslinjen.
- Vid granskningen fanns **inte** `data/national/latest-manifest.json` i publiceringscommitten 2026-11-28 (historiska katalogen innehöll `latest.json.gz` och `snapshots`). En senare manifestsnapshot får inte retroaktivt behandlas som historiskt manifest. Undersök därför ursprunglig Actions-körning och bevarade metadata, eller ett versionsbundet historiskt tjänstekontrakt. Aktuell metadata eller en ny liveförfrågan styrker inte historisk leverans.
- Bevara historik och originaldata; inga automatiska reparationer, meterbaserade index, kundvisning eller borttagningslarm är godkända.

## Nästa steg

1. Identifiera och verifiera **insamlingskörningen bakom fullbaslinjen 2026-11-28** genom historiska GitHub-commits, workflow-loggar eller bevarade insamlingsdokument, och kontrollera exakt körd insamlingskod och eventuellt originalsvarets georeferens. Dokumentera om spår saknas.
2. Avgränsa separat de 1916 geometrier vars lagrade payload härrör från 2 december. För 29 november finns ingen kvarvarande geometri-payload, men dess delta ingår i rekonstruktionen.
3. CRS-fakta och teknisk projektion måste särskiljas. Exakt arkivparitet och två nationella reproducerbara geometristudier uppfyller **inte** serving-gaten.
4. Den här isolerade rapporten kan länkas från de tre gemensamma styrdokumenten i ett samordnat dokumentationspass; inga samtidigt redigerade stora MD-filer ändras i denna PR.

Ingen ny Skogsstyrelsen-hämtning, Azure-skrivning, geometri-replay eller produktionspublicering har genomförts av denna verifiering.
