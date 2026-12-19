## 2026-12-11 – Full nationell offlineåterställning verifierad; PR #1281 mergad

PR [#1281](https://github.com/dahlinrobert-lgtm/Skog/pull/1281) är mergad till main via commit [900ce3ec](https://github.com/dahlinrobert-lgtm/Skog/commit/900ce3ec46daf85f3214750ef9b8b711cc6d1096). Den faktiska end-to-end-körningen [National harvest archive read-only audit #48890411904](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904) avslutades `completed/success` på head `653f1efebe353e75782f6fc338c8657803c541be` (inklusive mergad importfix från PR #1282).

Verifierad återställningsrapport från artifact [16578380303](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904/artifacts/16578380303):
- `status=complete`
- `record_count=133809`
- `canonical_sha256=9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`
- source snapshot `20261202T180727Z`, captured `2026-12-02T18:07:27.261546Z`
- 5 snapshots (2 full, 3 delta)
- `read_only=true`, `source_archive_modified=false`, `azure_writes=0`, `network_requests=0`, `customer_publication=false`.

Auditrapporten i samma artifact anger `status=ok`, 5/5 giltiga snapshotfiler, manifestets gzip-byteantal/SHA-256 matchat och samma rekonstruerade postantal/hash. End-to-end-steget `Restore full national archive offline` och teststegen för archive audit samt offline restore passerade. Customer UI tests #1597 avslutades också `success`.

Artifacten innehåller endast auditrapporter och den kompakta återställningsrapporten (2 941 byte); den fullständiga JSON-exporten behölls temporärt under `RUNNER_TEMP` och laddades inte upp. Rapportens output_path var `/home/runner/work/_temp/national-harvest-restored.json`, som tillhörde den tillfälliga runnern.

**Bedömning:** återställningsförfarandet är nu verifierat mot samtliga faktiska arkivpayloads i GitHub-checkouten och manifestets head. Källdatan är fortfarande observationen från 2026-12-02; detta är en lyckad offlineåterställning, inte en ny livehämtning.

**Nästa konkreta steg:** besluta separat var en långlivad analyskopia ska lagras (lokal analyskatalog, OneDrive eller Azure) och kör därefter en kontrollerad export till just den destinationen. Ingen destination har skrivits till eller valts i denna PR. Originalarkivet i `data/national` ska fortsatt vara auktoritativt och orört.

---

## 2026-12-11 – Offlineåterställning: CLI-importfel i PR #1281 och korrigering

End-to-end-körningen [#48888927173](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888927173) i PR [#1281](https://github.com/dahlinrobert-lgtm/Skog/pull/1281) nådde återställningssteget efter att arkivrevision, enhetstester och benchmark passerat. Direkt CLI-körning misslyckades dock eftersom Python satte sys.path[0] till scripts/, så paketimporten scripts.audit_national_archive inte hittades. Ingen full export skapades och återställningen är inte verifierad mot hela payloadkedjan ännu.

En separat fix-branch lägger till reporoten explicit i importvägen före interna paketimporter och ett subprocess-regressionstest som kör CLI-filen direkt. Testet kräver att importen fungerar och att en tom syntetisk arkivkatalog ger ett strukturerat failed_closed-JSON-resultat i stället för ett importfel. Inga produktionsdata, snapshots, Azure/OneDrive eller kundvisning ändras.

**Nästa steg:** kör PR-CI för importfixen; när den är grön, kör om end-to-end-steget och verifiera faktisk export med 133 809 poster och canonical SHA-256 9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325.

---

## Status efter PR #1280 (2026-12-11)

Återställarskriptet och dess enhetstester är mergade i [PR #1280](https://github.com/dahlinrobert-lgtm/Skog/pull/1280). PR-CI [#48888028265](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48888028265) passerade enhetstesterna och den separata read-only-arkivrevisionen. Det bekräftar integriteten i arkivkedjan och återställarens isolerade logik, men körningen anropade ännu inte själva fulla exportfunktionen mot payloads.

En uppföljningsändring lägger till full offlineexport i temporär runnerkatalog, med kontroll av rapportstatus, filskapande, postantal och canonical SHA-256. Endast rapporten ska sparas i artifact; den fullständiga JSON-exporten ska inte publiceras eller långtidslagras av workflowet.

# Nationell offlineåterställning av planerade avverkningsanmälningar

## Syfte

Återställ ett fullständigt, lokalt analysunderlag från den befintliga daterade full-/deltakedjan när Skogsstyrelsens live-tjänst inte kan nås. Funktionen är fristående från produktionsmonitorn och skapar inga larm, snapshots eller kundpubliceringar.

## Körning

Från repots rot:

```bash
python scripts/restore_national_archive.py \
  --data-dir data/national \
  --output /tmp/skog-national-restore-20261202.json
```

På Windows kan en valfri lokal analyskatalog användas som output. Exportfilen får inte ligga under `data/national`. Befintlig outputfil skyddas; `--overwrite` krävs uttryckligen för att ersätta den.

## Kontrollkedja

1. Kör befintlig `audit_national_archive.audit_archive`, inklusive manifestets gzip-byteantal/SHA-256 och full-/deltakedjans återspelning.
2. Återspela arkivet med `monitor_national.read_archive_rows`; ingen parallell snapshotmotor introduceras.
3. Kontrollera att manifestet är `complete`, anger nationell scope och pekar på exakt återspelad kedje-head.
4. Kontrollera `latest_complete_state`-pekare, canonical SHA-256 och postantal.
5. Skriv först därefter en atomisk JSON-export utanför källarkivet.

Vid fel avbryter verktyget fail-closed. Det hoppar inte över skadade snapshots eller delta och skriver aldrig tillbaka till arkivet.

## Avgränsning och evidens

Arkivets dokumenterade senaste kompletta observation är snapshot `20261202T180727Z`, med 133 809 poster. Det är en observation från 2026-12-02, inte en livebild från dagens datum. Verktyget läser de data som finns i den checkout som körs; det hämtar inte Skogsstyrelsen, OneDrive eller Azure.

`prepare_national_harvest_event_pilot.py` är fortsatt en separat avgränsad Luleå/Boden-pilot. Den nya återställaren exporterar hela rekonstruerade tillståndet och ändrar inte pilotens urvalsregler.

## Säkerhetsgränser

- Ingen nätverksåtkomst eller källhämtning.
- Inga ändringar av `data/national/`, snapshots eller manifest.
- Inga Azure-/OneDrive-skrivningar.
- Ingen larmgenerering, historikändring eller kundpublicering.
- Exporten är ett analysderivat; originalarkivet är fortsatt auktoritativt.


## 2026-12-19 – Historisk proveniensavstämning för kundresans envelope

Read-only granskning av [insamling 46935593703, jobb 143656508570](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46935593703/job/143656508570): checkout `31390905d01382e312617d69bf9fabe43e07b5af`, faktisk körning av monitor_national.py, 133809/133809, 536 transfer-limit-kontroller, två stabila ID-inventeringar, noll unresolved/duplicate/unexpected, snapshot `20261202T180727Z`, delta 2026984 bytes; [#907](https://github.com/dahlinrobert-lgtm/Skog/pull/907) skapad i loggen och mergad. Manifestblob `ba0a90671f0ac33802a8630f54f50f04111fba2d` exakt samma på PR-head `231ea02063779015263bd3b55af908cdb68fb551`, main, audit-artifactets head och faktiskt audit-checkout `87989c3b653ec59db8e9b67b6a8baf30b381b4cf`. Manifest anger run/attempt 46935593703/1. [Historisk producentkod](https://github.com/dahlinrobert-lgtm/Skog/blob/31390905d01382e312617d69bf9fabe43e07b5af/scripts/monitor_national.py) blob `20ac69986977ea690a553356a1bdc76a4eae7f65`, samma blob som aktuell fil; läst på den historiska revisionen, inte antagen från main. Endpoint/lager 0, where=1=1 utan spatialfilter; ID inventory, objectIds-batcher, outFields=*, returnGeometry=true, returnTrueCurves=false, outSR=4326, GeoJSON med ArcGIS JSON-fallback, per-ID GeoJSON retry och slutlig ID-set-verifiering. Producentens feature_id väljer id, OBJECTID, därefter Beteckn; canonical_hash använder sorterade JSON-nycklar och SHA-256. Detta är inte belägg för stabilitet mellan externa revisioner eller datumsemantik.

[Restore-jobb 150355150593](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904/job/150355150593) success; fullständig kompakt JSON-rapport direkt avstämd från dess logg (snapshot, captured, path, count, canonical hash, 5 snapshots/2 full/3 delta, read_only=true, source_archive_modified=false, network_requests=0, azure_writes=0, customer_publication=false). Artifact 16578380303 metadata 2941 bytes, ej utgången; rapporten lästes i logg, ZIP ej hämtad i denna uppföljning. Manifestets gzip-SHA `2a05ac7824b5a012d81e5e6db5b1c9bd8a9771c55ae3bc8395e2d58892dd7d02`, canonical SHA `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Ingen ny payloadhämtning eller omhashning av det historiska arkivet.

Lokalt prövades befintliga #1864-adaptern med verklig manifestmetadata (batch-detaljlistor ej behövda), rapporten från logg och explicit härledda snapshot-pins. Query-definition: `inventory:where=1=1;returnIdsOnly=true;returnGeometry=false;f=json;batch:objectIds;outFields=*;returnGeometry=true;returnTrueCurves=false;outSR=4326;f=geojson_or_json_fallback;single-ID_retry:geojson;final_returnIdsOnly_same_set`. Schema-/identity-labels `producer-state:20ac69986977ea690a553356a1bdc76a4eae7f65` respektive `producer-feature-id:20ac69986977ea690a553356a1bdc76a4eae7f65` är revisionbundna beskrivningar av producentens befintliga beteende, inte nya källversionsnummer. Resultat valid=true/status=complete, exakt captured/id/count, rights=not_assessed/null. Ingen maskinell signaturattest, ingen transaktionell källstabilitet, ingen jämförelse mellan två verkliga snapshots. Pins och receipt är trusted input till adaptern; resultaten avser intern teknisk metadata, inte verklig kundfeed. Strikt record-normalisering har separat version och får inte blandas med producentens fallback-ID-regel. Nästa: syntetisk integrerad records-to-envelope/feed-grind och kontrollerad offline payloadcensus innan verklig jämförelse.


## 2026-12-19 – Aggregerad offline recordcensus (syntetisk)

[#1870](https://github.com/dahlinrobert-lgtm/Skog/pull/1870) mergad `11dadfee2307352702bcafc3e7863a99e60b4040`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530538459) och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530538508) success på löst head. Ny [offline census](../scripts/national_archive_record_census.py) återanvänder normaliserarens exakta validering av trusted restore-rapport, nationellt scope, snapshot/time, count, canonical state-SHA och read-only-flaggor. Hela kohorten summeras i fasta kategorier: id/OBJECTID/konflikt/fallback, duplikatgrupper och extra poster, formatkandidat/malformed properties, Polygon/MultiPolygon ringstruktur (2D, slutning, minst tre distinkta punkter) och global lon/lat-intervallkontroll under antagande; förekomst av CRS-deklaration utan tolkning; Avvdatum/Inkomdatum representationsklasser från GeoJSON properties (ingen ArcGIS attributes-normalisering). Inga råa ID, koordinater, datumvärden, feature-hashlistor eller exempel returneras. Explicit max_records/max_positions; fel/budgetöverskridande ger inget partiellt resultat. Begränsningarna är inte byte-/RSS-/CPU-/nesting-/deadline-grindar: indata redan avkodad, full state-hash före geometry-scan. Census complete betyder att samtliga poster inventerats, inte att kvalitet är godkänd. Bow-tie kan passera ringstruktur; faktisk topologi, CRS/axelordning, datumsemantik och ID-stabilitet mellan snapshots fortfarande not_assessed. Resultat alltid HOLD, customer_visibility=not_assessed, rights_evidence_ref=null; inte kopplat till runtime/feed. 21/21 lokala Python-testmetoder (11 nya, 10 regressioner), 41/41 riktade Node-regressioner, YAML OK. Befintlig customer-UI-workflow kör nu explicit de syntetiska Python-testmetoderna, med paths för normaliserare/census/producer/test; ingen ny workflow eller dependency.

### Acceptans för en senare verklig offline census

- Ägaren måste separat godkänna exakt befintlig lokalt tillgänglig återställning, scope, byte-/minnes-/tidsbudget och hantering av temporär export. Ingen ny hämtning/restore i denna PR. Historisk kandidat är `20261202T180727Z` (133809 poster), canonical state-SHA enligt tidigare restore-evidens; ingen ny observation.
- Läs endast från redan återställd, verifierad state; matcha trusted report och bind version, exakt count och digest. En avbruten eller ofullständig observation är HOLD/saknad, aldrig noll. Spara endast aggregerad rapport efter separat publiceringsbedömning; inga råvärden eller feature-exempel i GitHub/logg.
- Separat teknisk kontroll av CRS/axelordning och faktisk polygonvaliditet (inklusive hål, självskärning, multipolygonöverlappar), utan att automatiskt reparera eller ändra original. Kontrollera datumformat och källdokumentation innan betydelse tilldelas; ingen kunddatumtolkning eller extern ID-stabilitet från ett snapshot.
- Även om census är fullständig och inga strukturella fel konstateras är verklig jämförbarhet, rättighetsbeslut och leveransgrindar separata. Inga kundhändelser genereras.


## 2026-12-19 – Syntetisk planär topologi och snapshotbunden CRS-proveniens

[#1873](https://github.com/dahlinrobert-lgtm/Skog/pull/1873) mergad `419f5aeafa33b1e9eef28c354eb3da9937c5baf7`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50532018354) och [snapshot storage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50532018359) success på löst head. Ny [offline topologikandidat](../scripts/national_archive_record_topology.py) återanvänder `validate_restored_state` och census 2D ringstruktur. Obligatorisk independently reviewed trusted CRS-pin med exakt snapshot/time/state-SHA/count, producer-revision/evidensdigest, OGC:CRS84/lon-lat/GeoJSON/query outSR=4326. Hashmatchning verifierar konsistens, inte evidensauth eller verklig axelordning; 4326-request ensam räcker ej. Explicit CRS/spatialReference på state/collection stoppar, per feature/geometry ger not_assessed; inget tyst överskrivande av CRS. Ambigua antimeridian-/polutbredningar och ej godkänd struktur/format not_assessed. Befintlig pinnad Shapely 2.2.0/GEOS används (utsatt package-version checks, GEOS-version rapporteras, ej binary attestation), endast planär `is_valid`, icke-tom geometri och positiv finit area, ingen transform/reparation/payloadoutput. Aggrerade fasta counters valid/invalid/not_assessed, komplett observation är inte ett kvalitetsgodkännande; enginefel/budgetöverskridande ger inget partiellt resultat. Kontrollerar inom en record, inte överlapp mellan skilda records eller geodetisk topologi; verklig CRS/axelordning fortfarande not_assessed. Max records/visiterade positioner ej hard byte/RSS/CPU/deadline. Rights alltid HOLD, ingen runtime/feed-wiring.

29/29 lokala Python-testmetoder (21 regressioner + 8 nya kontrakttester med privat adapter-fixture). Lokal oberoende system GDAL 3.10.3/GEOS 3.13.1 verifierade 9/9 syntetiska geometrier och aggregering 3 valid/6 invalid/HOLD via testadapter. Shapely saknas lokalt; production-adaptern avvisar utan dependency. Exakta två nya Shapely-testmetoder (nio geometrifall + aggregate) väntar hosted CI; befintlig GeoPackage QA-workflow kör dem med redan pinnade `requirements-lantmateriet-qa.txt`, ingen ny dependency eller workflow. YAML OK. Inget faktiskt arkiv läst.

Nästa: bygg/testa avgränsad lokal resurs- och rapportgrind (input bytes, RSS, deadline, processavbrott, endast aggregate receipt) inför separat ägargodkänt exakt befintligt arkivscope. Verkligt arkiv, källans CRS/datumsemantik/ID-stabilitet, andra jämförbara snapshot, kundrättighet, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår. Ingen live/Azure/ny åtkomst/kostnadsåtgärd.


## 2026-12-19 – Bunden lokal resurs- och rapportgrind (syntetisk)

[#1878](https://github.com/dahlinrobert-lgtm/Skog/pull/1878) mergad `2eff05dd54b37448be37866ec51714ec051338b6`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533365621), [GeoPackage inkl pinnad Shapely](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533365607) och [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533365684) success på löst head. Ny [Linux offline resurskandidat](../scripts/national_archive_record_resource.py) för explicit betrodd redan lokal JSON-export, ingen CLI/default-path/hämtning/restore. Parent kräver exakt expected bytes/SHA, restore snapshot/time/count/state-SHA, positiva explicita policygränser (kandidatmax 1 GiB input, 8 GiB address space, 120 s, 200000 records, 100000000 positioner), optional exakt trusted CRS-pin. Spawn en direkt daemon-child, O_RDONLY/O_NOFOLLOW sista vägkomponent/O_NONBLOCK, fstat före/efter regular file, bounded 64 KiB reads exakt bytes, fil-SHA, strict UTF-8/JSON utan dubbla nycklar eller nonfinite; full state-hash via befintlig census och optional topologi. Inga writes i källan; betrodd lokal katalog, ej sandbox eller ägarbehörighet. Child RLIMIT_AS (hard virtual address space efter spawn, inte fysisk RSS-gräns); /proc sampled child RSS efter worker-ready som tidig stoppsignal och Linux /proc/self/status VmHWM sedan spawn-exec före receipt (ej whole-process-tree/parent/full-lifecycle/hard continuous RSS); numerical threads satta till 1 före optional import. Parent monotonic deadline inkl start, terminate/kill med separat grace och bekräftad direkt-child exit. Ingen retry; OS schemaläggning/cleanup ej hard realtime. Fixed-size shared numeric packet med digest, inga deserialiserade child objects, inga raw IDs/coordinates/date values/paths eller exceptiontext; kontroll av count-summor, identitet/digest, budgets och timely clean exit före aggregate receipt. Digest konsistens, inte autentisering; status COMPLETE betyder fullständig observation, alltid HOLD. Census-only topology=null (inte noll); optional pinned engine conditional, ingen kundfeed. Max positions per census/topologi-steg, inte summan av två scanningar.

35/35 lokala Python-testmetoder (21 regressioner + 14 nya). Verkliga lokala child-tester för byte/filhash/pin, symlink/FIFO, dubblett-JSON, positionbudget, faktisk MemoryError under RLIMIT_AS, RSS-threshold, partial/corrupt packet, crash efter full packet, blockerad exit och SIGTERM-ignore/kill. Syntetiskt skaltest 133809 enkla trianglar, 25201961 bytes, 535236 positioner, child VmHWM 259452928 bytes, sampled child RSS 259293184 bytes, 5675 ms (en separat lokal körning; 133809-fixture även i testsuite). Ej verklig arkivkapacitet, ej topologisk skaltest. YAML OK. Befintlig UI-workflow kör core/resursfixture, befintlig GeoPackage QA-workflow utökad med en sammanfogad pinned Shapely spawn-testmetod (lokalt Shapely saknas, tidigare [pinnad Shapely-spawn CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534457810) success, slutlig CI återstår). Ingen ny dependency eller workflow.

Nästa: ägarbeslut om exakt redan lokalt tillgänglig återställning/scope och körmiljö för verklig census; Linux-kandidat eller separat verifierad Windows-resursgrind om privat Windows används. Godkänn faktiska input byte SHA/size, state-pin, resursbudget och lokal temporär hantering innan en verklig körning. Historisk referens `20261202T180727Z` 133809 poster, inte live; ingen ny hämtning/restore godkänd. Verklig CRS/datumsemantik/ID-stabilitet, andra jämförbara snapshot, rättigheter, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår. Ingen live/Azure/ny åtkomst/kostnadsåtgärd.

CI-korrigering #1882: [Snapshot storage #1898](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534457773) hade 1 failure på 3640 tester (2 skipped): `test_exact_input_aggregate_and_no_write` REJECTED. Reproducerat med resident parent 205783040 bytes och oförändrad child RSS-cap 128 MiB; exit 0 och sampled child ca 19 MB, tidigare ru_maxrss kunde ärva fork-förälderns peak. Nu child `/proc/self/status` VmHWM (sedan exec) och receipt markerar mätbas; sampled RSS börjar först efter worker-ready. Saknad/ogiltig VmHWM stoppar. RLIMIT_AS, RSS-cap, deadline, digest/packet och HOLD oförändrade. Regression håller 160 MiB resident i parent och kräver COMPLETE under samma child-cap; 35/35 riktad lokal suite inkl skala. Ny CI inväntas; tidigare UI och GeoPackage success. Mätningen är fortfarande kernel-reported high-water vid receipt, ej continuous hard RSS eller hela processlivscykeln.

## 2026-12-19 – Förberedd ägarstyrd historisk engångscensus (HOLD)

[#1882](https://github.com/dahlinrobert-lgtm/Skog/pull/1882) mergad `3dd199e7746471456b8b02a224648c34aaa9711b`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50535145595), [GeoPackage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50535145565) och [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50535145532) success. Robert godkände förberedelse av en verifierad engångskörning; faktiskt startbeslut på exakt mergad analysrevision återstår. Ingen verklig payload hämtad eller återställd i detta arbetssteg.

- Enbart befintlig historisk Git-arkivkedja, ingen ny källhämtning: checkout `87989c3b653ec59db8e9b67b6a8baf30b381b4cf` från [tidigare lyckad audit](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48890411904/job/150355150593), snapshot `20261202T180727Z`, 133809 poster, 2 full + 3 delta. Exakt manifest-Git-blob `ba0a90671f0ac33802a8630f54f50f04111fba2d` (275682 bytes), canonical state SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. Fem gzip: 303262056 komprimerade/924402612 expanderade bytes; exakt medlems- och storlekslista, head-SHA, manifest och återställningsrapport kontrolleras; tillfällig exports byte-SHA fastställs vid körning och binds till census. Ingen rå export som artifact.
- Manuell workflow `.github/workflows/national-archive-census-one-shot.yml`: enbart workflow_dispatch, main, exakt aktuell godkänd commit, owner Robert, attempt 1, fras `APPROVE-20261202-CENSUS-ONLY-ONCE`. Ingen dispatch i detta arbetssteg. Standard GitHub-hosted Linux, 15 min jobbtak, minst 10 GiB MemAvailable/2 GiB fri tempdisk, restore child RLIMIT_AS 8 GiB, RLIMIT_FSIZE 1 GiB, RSS 6 GiB och deadline 360 s; därefter census-only RLIMIT_AS 8 GiB, RSS 6 GiB, deadline 120 s, max 1 GiB export/133809 poster/100000000 positioner. Child RSS är samplad + VmHWM, inte hard/continuous RSS. Endast en initial körning avses; samtidighetsgrind och omkörningsspärr finns, men ingen beständig engångsledger som hindrar en ny separat dispatch. Ingen automatisk retry; ägarbeslut krävs för ny körning.
- Temporär export bortstädas; fail closed vid scope-/budget-/digest-/childfel. Enbart aggregerat komplett HOLD-kvitto som artifact i 7 dagar, om körningen lyckas. Repo/workflow använder read-only contents och ingen Azure, ingen källa/live, ingen kundpublicering eller ny betaltjänst. GitHub-runner har vanlig nätverkstillgång, inga nätverksåtgärder i analyskoden; standard GitHub checkout/setup/artifact-trafik, ingen garanterad nollkostnad. Ingen faktisk CRS-/topologi-/datumsemantik/ID-stabilitet/rättighetsbedömning; ingen ny baslinje eller larm.
- 42/42 lokala syntetiska Python-testmetoder (35 tidigare + 7 nya), inklusive verkligt temporärt gzip-restore/census på syntetiskt material, exakt pin, byte-/deadline-/symlinkstopp, städning och uteblivet partiellt kvitto. Båda YAML parse OK; befintlig UI-CI får syntetiska PR-tester, ingen verklig dispatch från PR/push. Hosted CI och verklig kapacitet ännu ej verifierade.

Nästa: ägaren granskar och mergar PR vid grönt CI. Kontrollera exakt mergad main-SHA, runner-/kostnadsbudget och scope, därefter separat uttryckligt startbeslut för en enda manuell dispatch. Kontrollera komplett aggregerat HOLD-kvitto eller rapportera fail closed; ingen upprepning utan nytt beslut. Kundresans övriga verifieringsgrindar kvarstår.

