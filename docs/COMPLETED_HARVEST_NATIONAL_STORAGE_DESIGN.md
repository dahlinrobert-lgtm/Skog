## 2026-12-03 – PM-033: preliminär kapacitetsram från 10 000-feature benchmark

### Verifierat underlag

- Completed-harvest stagingbenchmark [run #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) avslutades `success`; artifact [completed-harvest-staging-metrics-46978581087](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) granskades direkt.
- 10 000/10 000 features hämtades i 100/100 kompletta batchar à 100. Urvalet var jämnt fördelat över sorterade ObjectID inklusive ändpunkter. Inventeringen var stabil före/efter: 1 385 484 ID och samma SHA-256.
- Uppmätt payload: 105 132 026 okomprimerade byte och 19 388 607 komprimerade byte (100 597 537 geometri-byte och 4 254 489 attribut-byte).
- Bland de 100 uppmätta batcharna var komprimerad storlek median 152 291 byte, p95 425 762 byte och max 472 957 byte. Okomprimerad storlek var median 772 862 byte, p95 2 427 151 byte och max 2 668 622 byte.
- Endast metrics-artifacten publicerades; featurepayload låg i run-scoped temporär staging. Detta var inte full nationell insamling.

### Skalningsestimat – inte uppmätt nationell volym

Om medelstorleken i detta jämnt fördelade urval antas gälla hela inventeringen om 1 385 484 ID blir en enkel linjär uppskattning cirka **2 686 260 478 komprimerade byte (2,50 GiB)** och **14 565 873 991 okomprimerade byte (13,57 GiB)**. Detta är en extrapolering från 0,72 % av ID-mängden, inte en garanti eller fullständig fördelningsmätning. Storleksvariation mellan geometrier, ObjectID-selektionens representativitet, överföringsfel, retries och temporära mellanresultat kan ändra utfallet.

Befintlig deterministisk partitionsplan för 1 385 484 ID ger 139 partitioner (138 × 10 000 och en sista partition om 5 484) och 13 855 batchar à högst 100. Dessa är planeringsantal, inte bevis på att källan klarar den totala körningen inom en viss tid.

### Försiktig planeringsram

- Använd 2,50 GiB komprimerat som ett preliminärt förväntansvärde för en komplett stagingkörning, inte som hård maxgräns.
- Dimensionera syntetiska kapacitets-/restoretester för minst dubbla extrapolerade volymen (cirka 5 GiB komprimerad payload) som en uttrycklig 2× planeringsmarginal. Det är ett testscenario, inte ett godkänt produktionsutrymme eller en retentionpolicy.
- Räkna inte med en enda 30-minuters workflowkörning. Behåll högst en aktiv partition åt gången tills källans rate limits, runtime och fel-/retrybeteende har mätts. Resume måste använda befintlig oföränderliga run identity, batchreceipts och checkpoint-CAS.
- Innan en verklig fullskalig körning behövs flera oberoende/stratifierade delurval eller ett komplett mindre partitionsprov. Redovisa median, p90/p95 och max per batch/partition och jämför med denna första mätning.
- Separera stagingkapacitet från retention: ofullständiga körningar får inte radera eller ersätta senaste kompletta data. Staging får inte rensas automatiskt förrän retention och återställningskrav är fastställda.

### Grindar som kvarstår

1. Skriftlig bekräftelse att källvillkoren täcker tillfällig fullständig hämtning och staging av hela lagret.
2. Separat beslut om permanent historik, kommersiell användning och kundvisning.
3. Godkänd separat Azure-container, least-privilege containeravgränsad identitet/RBAC, retention, kryptering, nätverksgränser och restore-test.
4. Syntetiskt write/readback/audit/restore-test mot testcontainer innan källdata används.

**Beslut:** kapacitetsramen är endast dokumenterad planering. Ingen full nationell completed-harvest-hämtning, verklig Azure-payloadskrivning, permanent lagring, publicering, latest-uppdatering eller kundfunktion startas. Gräsmyr-piloten är orörd.

---

## 2026-12-02 – PM-033: 10 000-feature stagingbenchmark verifierad

- Run [#13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46978581087) avslutades `success` med `status=complete`. Urvalet var 10 000 features i 100 batchar à 100; samtliga batchar var kompletta.
- Källinventeringen före/efter var identisk: 1 385 484 ObjectID och SHA-256 `beab64d858537563e599eb1e48b72f1d25e2af8840a79f446e62a90317041a96`.
- Temporär staging omfattade 105 132 026 okomprimerade byte och 19 388 607 komprimerade byte. Endast mätetalrapporten laddades upp, inte featurepayload.
- Resultatet avser ett urval om cirka 0,72 % av lagrets ID och är inte en full nationell featureinsamling eller arkivimport. Körningen skrev inga produktionssnapshots, manifest, latest-pekare, permanent historik, kunddata eller larm.
- Nästa tekniska steg är att använda mätningen till en konservativ partitions- och kapacitetsplan, med separat grind för bearbetningsvillkor och permanent lagring.

- PR [#927](https://github.com/dahlinrobert-lgtm/Skog/pull/927) mergad i `main` (merge commit `b35aa380a0dcd0a36f25a419ccefc8e40d216d2e`).
- Benchmarken accepterar nu max 10 000 features i max 100 batchar. Den egna deterministiska urvalslogiken är frikopplad från batchprobens separata maxgräns 1 000.
- PR-CI grönt: [benchmark #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285887), [snapshot storage #740](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285889), [customer UI #797](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46977285942).
- Ingen 10 000-feature livekörning är genomförd. Innan sådan körning måste tillfälliga bearbetningsvillkor bekräftas. Ingen produktionssnapshot, permanent historik, kundvisning eller larm ingår.

## 2026-12-02 – PM-033: utökat tak för temporär stagingbenchmark till 10 000 (PR under arbete)

- Utgångspunkt på main: commit `3d2843c75748f3487b815f6f76f19569669d890f`; den tidigare livebenchmarken verifierade 1 000 av 1 385 484 OBJECTID.
- Separat branch `feat/pm033-10k-staging-benchmark` höjer endast benchmarkens tillåtna sample från 1 000 till 10 000. Batchtaket ligger kvar på 100. Workflowet är fortsatt manuellt och laddar endast upp mätetalrapport.
- Regressionstester tillkommer för att köra exakt 10 000 syntetiska features över 100 batchar samt avvisa 10 001 innan något källanrop.
- **Säkerhets-/rättighetsgrind:** denna kodändring ger inte i sig klartecken att köra större livehämtning. Innan en 10 000-feature livebenchmark startas ska villkoren för den tillfälliga bearbetningen av detta källager vara bekräftade. Ingen livekörning, permanent lagring, produktionssnapshot, manifest, historik, kundvisning eller larm ingår i denna PR.
- Gräsmyr-piloten lämnas orörd.
- Nästa steg: verifiera PR-CI och invänta/fastställ tillfälligt bearbetningsutrymme innan manuell workflow_dispatch med sample 10 000 och batch 100.

# Nationella utförda avverkningar – lagrings- och datamanagementdesign

**Datum:** 2026-12-02  
**Status:** Föreslagen teknisk design – ingen nationell featureinsamling, datamigrering eller ändring av Gräsmyr-piloten aktiverad  
**Omfattning:** Skogsstyrelsens lager för utförda avverkningar (MapServer/1)

## 1. Varför separat lagringsdesign behövs

Den nationella ObjectID-inventeringen innehåller 1 385 484 unika ID. Den verifierade liveproben hämtade geometri och attribut för ett deterministiskt urval om 1 000 objekt, två gånger med identiskt resultat. Den visar att en bounded batch på 100 fungerade för urvalet, men den fastställer inte full nationell payloadstorlek, ändringsgrad, total lagringskostnad eller att hela lagret kan hämtas.

En full GeoJSON-kopia per körning skulle därför vara ett olämpligt standardformat. Det riskerar att skapa stora, nästan identiska filer, onödigt många kopior av oförändrade geometrier och växande Git-historik. Vi ska mäta innan vi väljer lagringsvolym eller kontrollpunktsintervall.

## 2. Arkitektur som ska återanvändas – och vad som inte ska kopieras

Befintliga byggstenar:

- `scripts/completed_snapshot_store.py` har redan full-/deltaformat, gzip, SHA-256-baserad jämförelse, geometriutelämning vid attributändring och återspelning för Gräsmyr-piloten.
- `scripts/monitor_national.py` och dess manifest/audit visar hur en nationell insamling kan redovisa fullständighet, arkivkedja och rekonstruerat nuläge.
- `docs/NATIONAL_HARVEST_ARCHIVE_STORAGE_DESIGN.md` anger målbilden Azure Blob för råarkiv och GitHub för kod samt små manifest/pekare, men dess rättighets- och Azure-grindar gäller fortsatt.

Återanvänd formatidéer, hashning, manifestfält och testprinciper. Koppla inte den nationella insamlingen direkt till Gräsmyrs snapshotkatalog eller dess enda geografiska scope. Ändra inte `snapshot_completed.py` eller befintliga pilotfiler som del av detta arbete.

## 3. Föreslagen datalagringsmodell

### A. Run-scoped staging – aldrig direkt publicering

Varje nationell körning får ett unikt `run_id` och ett separat stagingutrymme. Hämta data i begränsade batchar och skriv löpande till partitionerade stagingfiler i stället för att hålla hela nationella GeoJSON-lagret i minnet.

Varje stagingdel ska ha:
- source/layer-ID, schemafingerprint och exakt scopefingerprint
- run-ID, partition-ID och batchintervall
- förväntade, returnerade, unika, saknade och oväntade ObjectID
- antal features, komprimerade/okompresserade byte och SHA-256
- status och försök/retry-information

Checkpoint får återupptas endast när source, lager, scope, schema, partitioneringsversion och insamlingskonfiguration matchar exakt. Ett checkpoint får aldrig återanvändas över olika körningsscope eller schema.

### B. Delta som normal historik – full kontrollpunkt vid behov

Efter att hela inventeringen har hämtats och avstämts jämförs körningen med senaste kompletta, rekonstruerbara tillstånd:

- nya objekt: full feature med attribut och originalgeometri
- ändrade objekt: ändrade attribut och geometri endast när geometrin faktiskt ändrats
- oförändrade objekt: ingen ny featurepayload
- saknade ID: registreras som källskillnad endast efter fullständig/stabil inventering; får inte ensamt tolkas som avverkning, borttagning eller rättslig statusförändring

Deltat ska innehålla parent-snapshot, parent-hash, scope/schemafingerprint, förväntad slutlig feature-count och kanonisk hash för rekonstruerat tillstånd. Full kontrollpunkt skapas som startbaslinje, vid schema-/scopebyte och enligt en mätbaserad regel för kedjelängd eller delta/full-kvot. Behåll fulla originalkontrollpunkter; gallra inte historik automatiskt.

### C. Partitionering och deduplicering

Använd stabila, deterministiska partitioner för arbetsfördelning och återupptagning. Partitioneringen ska inte ändra den logiska nationella täckningen. Överlapp mellan partitioner ska dedupliceras på källans stabila ObjectID och samtidigt redovisas som diagnostik; dubbletter får inte tyst försvinna.

Första versionen ska deduplicera på feature-ID och använda delta mellan kompletta tillstånd. Inför inte content-addressed feature-blobbar eller generell garbage collection från start. Det ökar indexerings-, återställnings- och referenshanteringskomplexiteten. Utvärdera det först om benchmark visar att vanliga deltan inte räcker.

## 4. Publicering och lagringsplatser

Målbild efter separata rättighets- och infrastrukturgrindar:

- **Azure Blob:** stora, komprimerade, oföränderliga råa baslinjer, kontrollpunkter och deltaobjekt.
- **GitHub:** kod, tester, dokumentation och små manifest/pekare med checksumma, storlek, parent-referens, fullständighetsbevis och kanonisk slutlägeshash.
- **Staging:** tillfälliga run-scoped data som inte exponeras som senaste kompletta läge och som har separat, kontrollerad retention.

Manifestpekaren `latest` uppdateras sist och atomiskt – först efter att alla partitioner är kompletta, payloads har lästs tillbaka och verifierats och hela arkivkedjan kan rekonstrueras. Ofullständig körning får inte ändra senaste kompletta manifest eller arkivkedja.

GitHub ska inte användas som permanent lagringsplats för växande nationella featurepayloads. Befintliga filer och Git-historik får dock inte raderas eller skrivas om som del av denna design.

**Viktig grind:** använd inte Azure för permanent lagring av verkliga Skogsstyrelsen-payloads förrän rätten till sådan historisk lagring är dokumenterad för exakt produkt/lager. Azure-container, separat least-privilege-identitet, RBAC, eventuell immutability/WORM-policy, retention och restore ska verifieras separat. Syntetiska tester får inte blandas ihop med tillstånd att lagra riktiga källdata.

## 5. Säker publiceringssekvens

1. Läs källans ObjectID-inventering två gånger och kräv identisk sorterad ID-mängd/hash.
2. Skapa run-scoped staging och hämta samtliga partitioner/batcher med bounded retries.
3. Kontrollera exakt ID-mängd: inga saknade, oväntade eller dubbla features; validera attributschema och polygongeometri.
4. Skriv och verifiera stagingdelarnas storlek och SHA-256.
5. Jämför mot senaste kompletta tillstånd med identiskt scope/schema; skapa delta eller ny baslinje.
6. Rekonstruera hela tänkta slutläget från arkivkedjan och verifiera antal samt kanonisk hash.
7. Läs tillbaka publicerade objekt och verifiera deras checksummor.
8. Publicera manifest och latest-pekare sist. Om något steg fallerar blir körningen `partial` eller `failed`; senaste kompletta tillstånd lämnas orört.

Ingen borttagnings-/avverkningsklassificering får skapas av en partial/failed körning eller av att ett ID saknas i ett senare uttag. Första baslinjen ska vara tyst och inte skapa historiska larm.

## 6. Benchmark innan format och kostnad låses

Den nuvarande 1 000-feature-proben räcker inte för att uppskatta full lagringsvolym. Före full nationell insamling ska en större, fortfarande read-only och bounded benchmark mäta:

- komprimerade och okomprimerade byte per feature och per batch
- attribut- respektive geometridelens storlek
- gzip-kompressionsgrad
- hash-/serialiseringstid och peakminne
- nätverksbyte, antal förfrågningar, retries och total körtid
- deterministisk jämförelse av två hämtningar av samma urval
- delta/full-kvot och andel objekt med oförändrad geometri när jämförbara kompletta körningar finns

Skala upp urvalet stegvis. Extrapolera inte kostnad från enbart 1 000 features och kalla inte ett urval för nationell fullständighet.

## 7. Acceptanstester före nationell publicering

- avbruten körning kan återupptas med samma fingerprint utan ID-förlust eller dubbelpublicering
- ändrat scope/schema avvisar gammalt checkpoint
- saknad batch, tomt oväntat svar, transfer-limit, dubblett och oväntat ID stoppar publicering
- korrupt eller saknad delta-bas stoppar rekonstruktion
- attributändring med identisk geometri duplicerar inte geometrin i deltat
- identisk körning ger tomt/kompakt delta enligt beslutad policy
- misslyckad readback/checksumma lämnar latest oförändrad
- fullständig rekonstruktion matchar förväntat feature-antal och kanonisk hash
- inga befintliga Gräsmyr-pilotfiler eller historiska original ändras

## 8. Genomförandeordning och öppna grindar

1. Bygg benchmark/staging/checkpoint och lagringsaudit som separata, testbara komponenter.
2. Kör syntetiska tester för återupptagning, delta, korruption och atomisk publicering.
3. Genomför stegvis read-only livebenchmark på representativa urval; spara endast begränsade diagnostikrapporter.
4. Dokumentera rätt till permanent historisk lagring och verifiera separat Azure-container/identitet/RBAC/restore.
5. Först därefter genomför en full nationell insamling med staging och atomisk publicering.
6. Kräv minst två kompletta, jämförbara nationella observationer innan historisk förändringsklassificering eller schemaläggning övervägs.

Ingen nationell payloadimport, kundvisning, kundavisering eller schemaläggning aktiveras av denna design. Kommersiell rätt och kundpublicering är separata beslut.

## 9. Verifierat nuläge och nästa konkreta steg

- ObjectID-inventering: 1 385 484 unika ID vid verifierad livekörning.
- Batchprobe: 1 000/1 000 objekt i vardera av två identiska pass, batchstorlek 100; detta är ett urval, inte full nationell hämtning.
- Befintlig pilot har full-/delta-stöd i `scripts/completed_snapshot_store.py`, men är geografiskt begränsad till Gräsmyr.
- Full nationell payloadstorlek, ändringsgrad, lagringskostnad, Azure-rättigheter och nationell restore är ännu inte verifierade.

**Nästa konkreta implementation:** skapa en isolerad, read-only benchmark/staging-prototyp för completed-harvest som kan skriva batchresultat till run-scoped temporära filer, återuppta endast med matchande fingerprint och rapportera byte/hash/ID-reconciliation. Den ska inte skriva till produktionsarkivet eller uppdatera latest.


## 10. Implementerad bounded stagingprototyp (PR #923, 2026-12-02)

PR [#923](https://github.com/dahlinrobert-lgtm/Skog/pull/923) lägger till en separat benchmarkprototyp. Den hämtar ett deterministiskt, begränsat urval (högst 1 000 objekt) och skriver batchvis gzip-komprimerade JSONL-filer i en run-scoped stagingkatalog. Staging-root måste ligga utanför Git-repot. Checkpointen binder återupptagning till käll-/lagerendpoint, ObjectID-fält, inventeringshash, urval, batchstorlek, fälturval, output-SR och partitionsversion; varje redan skriven batch kontrolleras mot förväntat ID-set och SHA-256.

Rapporten innehåller antal och byte-/hashmått, inklusive separat uppskattning av attribut- och geometristorlek. Workflowet laddar endast upp rapporten, inte featurepayloads eller stagingfiler. Staging i GitHub Actions sker under `runner.temp` och försvinner med runnern.

PR-test på föregående kodcommit passerade; en efterföljande säkerhetsjustering som förbjuder staging inuti repot har en pågående CI-körning. Ingen livebenchmark har ännu körts. Detta är inte en nationell insamlare och skapar inga snapshots, manifest, latest-pekare eller kundlarm. Kör inte livebenchmark förrän villkoren för tillfällig bearbetning av källdata är bekräftade.

**Nästa steg:** efter merge, kör manuellt med sample 1 000 / batch 100, granska mätetalrapporten och bedöm om större representativa urval behövs innan någon full nationell scanner byggs.


## 11. PM-033 – konservativ kapacitets- och partitionsplan (2026-12-02)

### 11.1 Mätdata och grov storleksmodell

Den enda verifierade nationella payloadmätningen är benchmark #13: 10 000 av 1 385 484 inventerade ObjectID, 100/100 batchar à 100. Urvalet var jämnt fördelat över sorterade ObjectID. Det gav 105 132 026 okomprimerade byte och 19 388 607 gzip-byte.

En enkel linjär uppräkning av just detta urval ger följande **planeringsestimat, inte uppmätt nationell storlek**:

- cirka 14,565,873,991 okomprimerade byte (cirka 14.57 GB decimal / 13.57 GiB)
- cirka 2,686,260,478 gzip-byte (cirka 2.69 GB decimal / 2.50 GiB)
- cirka 10.27 KiB okomprimerat respektive 1.89 KiB komprimerat per feature i samplet

Osäkerheten är betydande: urvalet är baserat på sorterade ObjectID, inte ett stratifierat geografiskt urval eller en fullständig fördelning av polygonstorlekar. Objektstorlekar kan vara skeva och korrelerade med ID. Dimensionera därför inte lagring, kostnad eller körtid enbart efter dessa extrapolationer. Lägg minst 2x preliminär arbetsmarginal i kapacitetsdiskussionen tills mer representativa mätningar finns; detta är en planeringsmarginal, inte ett uppmätt behov.

### 11.2 Föreslagen arbetsindelning

- Behåll API-batchstorlek 100 som initialt tak, eftersom detta är den storlek som liveverifierats.
- Dela den stabilt sorterade inventeringen i högst 10 000 ObjectID per arbets-partition. Med inventeringen 1 385 484 innebär det 139 partitioner: 138 med 10 000 och en sista med 5 484 objekt.
- Detta motsvarar högst 13 855 batchanrop om varje batch innehåller 100 ID.
- Varje partition ska få ett deterministiskt ID och fingerprint bundet till source/layer, inventeringshash, ObjectID-fält, partitioneringsversion, partitionens exakta ID-hash, fälturval och output-SR.
- Partitionerna är en arbets- och återupptagningsgräns, inte en publiceringsgräns. Ingen partition får publiceras separat som nationellt latest.
- Kör inte 139 partitioner parallellt som standard. Börja sekventiellt eller med uttryckligen begränsad samtidighet efter separat mätning av källans belastning, svarstider, 429/5xx och retry-beteende.

### 11.3 Körningsmodell och checkpoint

1. Ta två kompletta ObjectID-inventeringar och kräv identiskt sorterat ID-set och SHA-256 innan partitionering.
2. Skapa ett unikt run-ID och ett immutable run-manifest som listar samtliga partition-ID:n, exakta ID-hashar, förväntat antal och fingerprint.
3. Skriv varje batch atomiskt till run-scoped staging; efter skrivning läs tillbaka gzip-filen, kontrollera exakt ordnad ID-lista, antal, byte och SHA-256.
4. Checkpointa endast verifierade batchar. Återupptagning måste kontrollera både fingerprint och filhashar; saknad, extra eller korrupt fil ska stoppa eller återhämtas genom ny hämtning, aldrig markeras färdig.
5. Efter varje partition: verifiera unionen av returnerade ID mot partitionens exakta begärda ID-set och redovisa dubbletter mellan partitioner som fel.
6. Efter samtliga partitioner: gör en ny full inventering och kräv samma ID-set/hash. Stäm av nationellt union-ID-set mot den första inventeringen; missing, unexpected och duplicate ska alla vara noll.
7. Endast därefter kan en separat arkiv-/deltafas övervägas. Ingen publicering, latest-uppdatering eller larm ingår i denna plan.

### 11.4 Timeout, lagring och operativ kapacitet

Nuvarande manuella workflow har 30 minuters job-timeout och kör en benchmark om 10 000 features. En full körning med 13 855 batchar får **inte** läggas in som en enda motsvarande jobbkörning utan separat mätning och timeout-/resume-design. Använd partition-jobb med tydliga gränser och möjlighet att återuppta, men håll samtidigheten låg tills källans kapacitet är uppmätt. Runner-temp är flyktig; det är lämpligt för benchmark men inte tillräckligt för en återupptagbar nationell körning över flera jobb/runners. Varaktig staging kräver en godkänd lagringsplats och rättighetsbedömning innan implementation.

### 11.5 Grindar före implementation och livekörning

- Bekräfta skriftligt att villkoren täcker den tillfälliga fullständiga hämtningen och staging av detta lager; 10k-benchmarken är inte automatiskt ett tillstånd för 1,385m objekt.
- Bedöm separat rätten till permanent historisk lagring, deltaarkiv, kommersiell användning och kundvisning.
- Fastställ varaktig run-scoped staging, retention, kryptering, identitet/RBAC, readback och återställning.
- Bygg syntetiska tester för partitionering, saknade/extra/dubbla ID, korrupt batch, avbruten partition, resume och att ingen partiell körning flyttar latest.
- Gör först en mellanliggande read-only mätning på flera oberoende/stratifierade delurval eller hela mindre partitionsprov, och redovisa storleksfördelning (median, p90/p95, max) i stället för enbart medelvärde.

**Beslut:** detta är en design- och kapacitetsplan. Den startar inte full nationell insamling, skapar ingen permanent lagring och ändrar inte Gräsmyr-piloten.

## 12. PM-033 – isolerad partitions- och reconciliationprototyp (PR #930 mergad)

En ren, syntetiskt testbar komponent `scripts/completed_harvest_partition_plan.py` är implementerad i main via PR [#930](https://github.com/dahlinrobert-lgtm/Skog/pull/930). PR-CI på head `179966342f8f4e2da559e7fcf235b3405fadc9de` passerade för både Snapshot storage tests och customer UI tests.

- Sorterar och validerar inventeringens ObjectID, avvisar tomma inventeringar, negativa/icke-heltal och dubbletter.
- Skapar deterministiska arbetspartitioner med högst 10 000 ID och batchräkning med högst 100 ID per batch. Partitionens ID och fingerprint binds till dess exakta ID-sekvens; planens fingerprint binds till källa/lager, ObjectID-fält, inventeringshash, gränser och partitionsversion.
- Reconciliation kontrollerar saknade, oväntade och dubbla ID per partition, okända partitioner, samtliga partitioners fullständighet samt oförändrad inventeringshash efter körningen.
- Resultatet heter `reconciliation_complete`; det är inte ett publiceringsbeslut. Resultatet anger uttryckligen `publication_performed=false` och `latest_pointer_changed=false`.

**Avgränsning:** komponenten gör ingen nätverksåtkomst eller I/O, skriver inga checkpoints eller payloads, har ingen varaktig staging/resume-provider och skapar inga snapshots, delta, arkivmanifest eller latest-pekare. Den är en syntetisk planerings-/avstämningsprototyp, inte en nationell insamlare.

Syntetiska acceptanstester inkluderar determinism, felaktiga inventeringar, missing/extra/duplicate ID, saknad eller inkonsistent partition, okänd partition, förändrad efterinventering och storlekskontroll för 1 385 484 ID (139 partitioner och 13 855 batchar). Rättighetsgrinden för tillfällig fullskalig bearbetning/staging och separat rätt till permanent lagring kvarstår. Ingen livehämtning eller produktionspublicering får startas genom denna prototyp.


## 13. PM-033: kontrakt för varaktig staging och resume (2026-12-02)

En första backend-neutral kontraktsnivå finns i `scripts/completed_harvest_staging_provider.py`. Den är avsiktligt isolerad från befintlig snapshotmotor och innehåller ingen konkret lagringsimplementation.

### Identitet och batchbevis

- `StagingIdentity` binder ett logiskt `run_id` till källager, planfingerprint, inventeringshash, schemafingerprint och partitionsversion. Workflow-retries ska återanvända samma logiska run-ID; en annan källa, plan, inventering, schema eller partitionsversion får inte återuppta samma staging.
- `BatchKey` identifierar partition och batchordinal. `BatchReceipt` binder payloadens SHA-256, byteantal, featureantal och ObjectID-hash.
- Batch får inte markeras komplett förrän payloaden har lästs tillbaka och storlek/hash verifierats.
- Samma batchnyckel med exakt samma bytes ska vara idempotent. Annat innehåll på en redan committad nyckel ska avvisas (create-only).
- En avbruten skrivning får inte exponera en halv batch eller completion receipt.

### Checkpointprotokoll

- Checkpointskrivning ska vara atomisk och använda compare-and-swap mot föregående checkpoint-hash så att parallella/stale workers inte tyst skriver över varandra.
- Checkpointens identitet är oföränderlig för ett logiskt run-ID. Resume kräver exakt matchning av körningsidentitet och verifierad checkpoint-hash.
- Checkpoint är en återupptagningshjälp, inte bevis på att payload finns. Batchnycklar måste alltid läsas tillbaka och verifieras innan de räknas som färdiga.
- Saknad, korrupt eller identitetsmässigt avvikande batch/checkpoint ger stopp/fail-closed. Det får inte tolkas som tom data eller tillåta publicering.

### Vad som är implementerat – och inte

PR-kandidaten lägger till ett Python `Protocol`, datatyper och verifieringsfunktioner samt en in-memory testfixture. Den skapar ingen filadapter, Azure Blob-resurs, identitet/RBAC, workflowkoppling eller källdata. In-memory-testet verifierar kontraktsbeteenden i en syntetisk modell men bevisar inte atomiska egenskaper hos någon verklig backend.

Nästa fas är att välja en godkänd backend och implementera en separat adapter med backend-specifika atomiska operationer, read-after-write och restore-/avbrottstester. Ingen riktig payload får lagras innan villkoren för tillfällig bearbetning och godkänd lagringsplats är dokumenterade. Permanent historik, kommersiell användning och kundvisning förblir separata beslut. Befintliga snapshots, Gräsmyr-piloten och latest-pekare ändras inte av denna kontraktsfas.



## 14. PM-033: Azure Blob staging-adapter (syntetisk verifieringsfas, 2026-12-02)

En isolerad implementation av `AzureBlobStagingProvider` finns i `scripts/azure_completed_harvest_staging_provider.py`. Den implementerar det backend-neutrala protokollet från PR #932 mot en containerklient som anroparen redan har auktoriserat.

- Batchobjekt använder unika run-/partition-/batchnycklar, block-blob upload med `overwrite=False`, receiptmetadata och create-only-semantik. Identisk retry accepteras endast om både receipt och payloadbytes matchar.
- Checkpoint skapas create-only och uppdateras med ETag-villkorad skrivning (`IfNotModified`) som compare-and-swap. Checkpointidentiteten är bunden till samma run-ID och får inte bytas.
- Läsning kontrollerar receipt, byteantal och SHA-256. Listning begär metadata och exponerar endast batchar med `commit_state=complete`.
- Adaptern skapar inte containern, ändrar inte RBAC, väljer inte lagringskonto och publicerar inte manifest/latest. Den accepterar en redan skapad/auktoriserad container client. Inga secrets, credentials eller resursnamn hårdkodas.

### Verifieringsgräns

Testsviten använder en syntetisk in-memory Azure-liknande containerfixture. Den verifierar kontraktslogik och simulerar create-only/ETag-beteende, men bevisar inte Azure-tjänstens faktiska atomik, konsistens, behörighetsmodell, nätverk eller restore. Ingen Azure-resurs har skapats eller kontaktats och ingen verklig Skogsstyrelsen-payload har skrivits.

Befintlig Viltdata-implementation är endast ett mönster för create-only upload/readback/audit. Den använder en gemensam OIDC-identitet med Storage Blob Data Contributor på Storage Account-scope; detta är bredare än önskat och ska inte återanvändas automatiskt för PM-033. PM-033 behöver separat container och least-privilege-identitet/RBAC, helst containeravgränsad. Rättighetsgrinden för tillfällig fullskalig bearbetning kvarstår.

### Nästa steg

1. Kör PR-CI och granska adapterkod/tester.
2. Om syntetiska tester passerar: genomför en separat Azure-infrastruktur- och identitetsdesign med containeravgränsad RBAC, nätverk, retention, versionering/immutability och restore.
3. Gör ett explicit godkänt syntetiskt write/readback/audit/restore-test mot en separat testcontainer innan någon källdata används.
4. Tillåt inte verklig payload förrän skriftliga villkor för tillfällig staging och godkänd lagringsplats är dokumenterade. Permanent historik, kommersiell användning och kundvisning är separata beslut.


## 15. PM-033: avgränsat Azure-smoketest med syntetiska bytes (2026-12-03)

En opt-in-klient finns i `scripts/azure_staging_synthetic_smoke.py`. Den använder `DefaultAzureCredential` mot en redan skapad, separat testcontainer och skriver endast syntetiska bytes under ett unikt prefix `pm033-synthetic/<run-id>/`.

### Säkerhetsgrindar

- Kräver `AZURE_STORAGE_ACCOUNT_URL`, `SKOG_PM033_AZURE_TEST_CONTAINER` och exakt `SKOG_PM033_AZURE_TEST_APPROVED=YES`.
- Testcontainern måste vara förskapad och identiteten ska endast ha containeravgränsad `Storage Blob Data Contributor` på denna container. Scriptet skapar resurser, ändrar inte RBAC och tar inte bort objekt.
- Ingen käll-URL, Skogsstyrelsen-payload, produktionscontainer, manifest eller latest-pekare används. Scriptet har ingen kodväg för att hämta källdata.
- Testobjekt behålls för audit; välj därför en dedikerad testcontainer med godkänd retention och kostnadsram.

### Testkedja

1. Create-only-skrivning av syntetisk JSONL-liknande payload.
2. Readback av hela blobben samt verifiering av byteantal, metadata och SHA-256.
3. Konfliktskrivning med `overwrite=False` ska avvisas och originalbytes ska vara oförändrade.
4. Avbruten skrivning simuleras genom att stage:a ett block utan att committa blocklistan; det får inte synas som en committed blob.
5. Recovery-copy: läs den verifierade syntetiska batchen, skriv den create-only till ett separat recovery-prefix och verifiera bytes/hash igen.
6. JSON-rapport redovisar endast testmetadata och kontrollresultat, aldrig credentials.

**Viktig verifieringsgräns:** recovery-copy är en applikationsnivå-återläsning/återskrivning, inte ett bevis på Azure soft-delete, versionsåterställning eller WORM-restore. Avbruten blockuppladdning testar att ocommittade block inte är ett synligt blobobjekt; den testar inte nätverksavbrott mitt i SDK:ns commit. Inget live-Azure-test körs av CI.

### Körning

Efter att testcontainern, containeravgränsad RBAC, retention/kostnadsram och operatörsgodkännande är klara:

```powershell
$env:AZURE_STORAGE_ACCOUNT_URL = "https://<storage-account>.blob.core.windows.net"
$env:SKOG_PM033_AZURE_TEST_CONTAINER = "<dedicated-test-container>"
$env:SKOG_PM033_AZURE_TEST_APPROVED = "YES"
python -m scripts.azure_staging_synthetic_smoke
```

Köraren behöver en fungerande `DefaultAzureCredential`-källa (exempelvis Azure CLI-inloggning med rätt testidentitet). Testet ska köras manuellt och rapporten sparas i ärendets granskningsunderlag. Ingen Azure-resurs provisioneras av repot.

### Nästa steg

1. Låt CI köra enhetstesterna för scriptets isolerade kontraktstester.
2. Granska PR och verifiera att inga workflow-triggers, produktionshemligheter eller källanrop har lagts till.
3. Skapa/godkänn separat testcontainer och container-scoped identitet utanför denna PR.
4. Kör det manuella syntetiska smoketestet först efter att infrastrukturgrindarna är uppfyllda.
5. Före verklig payload krävs fortfarande skriftliga tillfälliga bearbetningsvillkor. Permanent historik, kommersiell användning och kundvisning är separata beslut.
