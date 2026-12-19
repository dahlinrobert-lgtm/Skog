## 2026-12-19 – Avgränsad streaming- och HTTP-läsbudget

[#1846](https://github.com/dahlinrobert-lgtm/Skog/pull/1846) mergad `cbc634da4e2938e27b2bfb16e06be505cf39f7a5`. Första wire-CI 50507986882 hade 299/300 och ett fake-response.read()-fel, korrigerat utan sänkt testkrav. [Korrigerad GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50508193244) job 155846374440: 300/300 OK, 10/10 verkliga SDK-wire-metoder inklusive tre interna body-GET-försök på samma ETag och noll PUT vid läsfel. UI 50508193240/Snapshot 50508193238 success. azure-core 1.41.0 och azure-storage-blob 12.31.1.

Ny separat offline-only `scripts/lantmateriet_pinned_read_budget.py`: per-session explicit godkänd object name, SHA-256, ETag, size (max 80 MiB), HEAD exakt en gång, sequential GET ranges max 1 MiB, max requests/reserved bytes/max tre försök per exakt range. Trusted injected transport måste reservera *före varje dispatch*, även SDK-intern retry; reserverar hela range även vid partiellt/felaktigt svar (ingen refund), oväntad metod/revision/range eller överskriden budget stänger sessionen. Streaming SHA-256, exakt storlek/range/ETag, endast digest receipt, ingen aktivering eller återanvändning. **Inte** ersättning för tidigare strict transport som kräver full bytes. Requested-range reservation är inte extern wire-byte/headers/billing-mätning eller skydd mot illvillig transport/oversized HTTP-svar; minnesmätning är Python tracemalloc, inte process-RSS. Gränser är testkandidater, inte godkända driftgränser.

9 nya stdlib-testmetoder, 4 nätverksfria faktisk SDK-pipelinetester med injicerad #1846 response harness, DNS/socket/requests spärrade. Lazy synthetic 74 293 248-byte fixture (endast byte-scale från historisk pilot, inga fastighetsuppgifter), exakt 72 anrop inkl HEAD, 74 293 248 reserverade range-byte, max chunk 1 048 576 byte, lokal tracemalloc peak 1 049 825 byte. Lokalt 25/25 (9 nya + 16 tidigare core), py_compile/YAML OK. Faktisk SDK-suite väntar CI (saknar lokalt SDK); ska verifiera samma 72-anropsbudget, Python peak under separat preliminär 16 MiB testgräns, nytt GET debiteras fullt och transportstopp före nästa försök när byte-/request-budget slut. Ingen extern data/Azure/auth, ingen aktuell drift- eller behörighetsändring.

**Nästa:** verifiera nya CI-resultat, bounded response body/HTTP byte- och tidsbudget inklusive malformade/oversized svar, minnes/RSS-profil vid flera kommuner och avgränsad custody (immutable version-ID över verifiering/CAS, inte bara ETag på läsning). Därefter beständig one-use approval/unknown reconciliation utan omskrivning. Grupp-1 dry-run, Bodenpilot, nationell release, retention och schedule fortsatt separata grindar. PM-033-C och avverkningsarkiv oförändrade.

## 2026-12-19 – Nätverksfri faktisk SDK HTTP-pipeline

[#1844](https://github.com/dahlinrobert-lgtm/Skog/pull/1844) mergad `1c8ce929af5b27f8237e68642d562dc994eb5ef8`. [GeoPackage CI #199](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50507261360) job 155843482441: 290/290 OK inklusive 13 nya SDK-shaped fake- och QA-kedjetester. UI 50507261448 och Snapshot 50507261372 success. Loggen visar azure-core 1.41.0 och azure-storage-blob 12.31.1.

**Källkodsgranskning:** Azure SDK tag `azure-storage-blob_12.31.1`, [StorageStreamDownloader._initial_request / _download_chunk](https://github.com/Azure/azure-sdk-for-python/blob/azure-storage-blob_12.31.1/sdk/storage/azure-storage-blob/azure/storage/blob/_download.py), har egen body-stream retry-loop (tre totalförsök) utöver pipeline retry options. Detta betyder att retry_total=0 inte ensamt garanterar en enda GET vid läsfel. Versionens [Azure core transport](https://github.com/Azure/azure-sdk-for-python/blob/azure-core_1.41.0/sdk/core/azure-core/azure/core/pipeline/transport/_requests_basic.py) och [redirect policy](https://learn.microsoft.com/en-us/python/api/azure-core/azure.core.pipeline.policies.redirectpolicy) granskade. Ingen slutsats om verklig service eller ny SDK-version från detta.

Ny **test-only** `tests/test_lantmateriet_pinned_sdk_wire.py`: faktisk ContainerClient med credential=None, reserverad .invalid-host och injicerad HttpTransport, RequestsTransportResponse över in-memory bytes. DNS/socket connect/requests Session.send spärrade inom varje test; ingen riktiga credentials, nätverk eller Azure. Wire registrerar metod, värd, objekt, query och faktiska headers; endast HEAD/GET och single PUT på syntetisk pekare tillåts. 10 testmetoder: create/update If-None-Match/If-Match, GET-range/revision, race 409/412, ospecifik 409, 503, lost ACK, redirect, revision race, byte-cap, och stream-body fel med förväntade tre GET på samma primär/ETag, noll PUT. SDK-version loggas; ändrat beteende ska ge testfel och ny bedömning. Inert SDK-kandidat kompletteras med permit_redirects=false/redirect_max=0. Lokalt 16/16 tidigare stdlib core samt py_compile/YAML parse OK; ny wire-suite behöver CI:s Azure SDK (saknas lokalt). Ingen aktiv adapter, feature eller drift ändrad.

**Nästa:** verifiera wire-CI, skilj retry-fri pointer PUT från läsningarnas interna retries, besluta/testa explicit läsbudget och bounded streaming för större paket. Verifiera oföränderlig versionsbunden manifest/package custody över aktivering, autentisk one-use approval, beständig unknown-journal/reconciliation utan omskrivning. Grupp-1 dry-run, Bodenpilot, nationell release, retention och schedule fortsatt separata grindar. PM-033-C och avverkningsarkiv oförändrade.

## 2026-12-19 – Isolerad SDK-kandidat och sammanbunden syntetisk QA-aktivering

[#1841](https://github.com/dahlinrobert-lgtm/Skog/pull/1841) mergad `1f2d28240573f08ec22b9788e1580fdae4508b17`. [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505613254) job 155838360110: 277/277 OK inklusive 16 strict-activation tests; UI 50505613245 och Snapshot 50505613246 success.

Ny separat **offline-only** `scripts/lantmateriet_pinned_sdk_candidate.py` över injicerad SDK-shaped klient: begränsade objektnamn/storlekar, HEAD följt av GET på exakt ETag (IfNotModified), samma revision och exakt byteantal; endast HEAD 404/BlobNotFound är absence, GET-404 efter HEAD är fel; create IfMissing/* respektive update IfNotModified/exakt ETag, en upload_blob invocation, retry_total/connect/read/status=0, retry_to_secondary=false, max_concurrency=1, kvittens-ETag och kärnans post-write readback. 409/BlobAlreadyExists (create) eller 412/ConditionNotMet klassificeras endast inom antaget tillförlitligt single-request-kontrakt; övriga write-fel inklusive timeout är unknown/HOLD. Starka quoted ETag, inga list/delete/overwrite av paket, ingen klientkonstruktion eller live wiring. Microsoft SDK-dokumentation: https://learn.microsoft.com/en-us/python/api/overview/azure/storage-blob-readme och https://learn.microsoft.com/en-us/python/api/overview/azure/core-readme.

Ny `tests/test_lantmateriet_pinned_sdk_candidate.py`: 11 SDK-shaped fake tests och två sammansatta testfall som återanvänder #1839:s schemaenliga GPKG/GEOS QA och create-only publiceringsfake med två versioner och självkonsekvent manifestbyte. Ingen verklig SDK-pipeline eller service simuleras på HTTP-nivå ännu; kwargs utgör inte bevis för faktisk retry/redirect/PUT-semantik, bounded wire streaming eller immutable custody. Lokalt 16/16 tidigare stdlib core tests, py_compile och YAML parse OK; nya 13 testmetoder kräver repo-CI:s SDK/GEOS-beroenden (saknas lokalt). CI aktiverad via befintlig testworkflow. Ingen verklig Azure, rättighet, schema, retention, kund eller avverkningsarkiv ändrad.

**Nästa:** verifiera nya CI-testutfall och bygg verklig SDK-pipeline med nätverksfri injicerad HTTP-transport: observera HEAD/GET headers, exakta If-None-Match/If-Match, primärendpoint, en faktisk PUT även vid 409/412, timeout/5xx och ingen dold retry/redirect/block-upload. Fram till dess är SDK-kandidaten inte godkänd för live och conflict-antagandet får inte användas produktivt. Därefter verifiera immutable/versionsbundna läsningar över aktiveringsgränsen, autentisk one-use approval, beständig unknown-journal/reconciliation utan omskrivning. Grupp-1 dry-run, Boden, nationell release, retention och schedule fortsatt separata grindar. PM-033-C oförändrad.

## 2026-12-19 – Strikt opt-in för godkänd kommunversion och föregångare

[#1839](https://github.com/dahlinrobert-lgtm/Skog/pull/1839) mergad `75cb3feceb888fc6290c71150f7f6031ffa70ba8`. [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504857192) job 155836031582: 261/261 OK, samtliga tio nya metoder (nio fulla kedjetester + strukturfixture). PR UI 50504857126/Snapshot 50504857043 och main push UI 50505107937/Snapshot 50505107906 success. Faktisk GEOS-kedja på syntetiska WKB, delad fake-container, ingen verklig Azure.

Ny separat, **inert** `scripts/lantmateriet_pinned_activation.py` (stdlib, injicerat transportkontrakt, ingen Azure SDK/klient/auth/CLI/schedule eller koppling till befintlig liveadapter). Obligatoriska externt tillförda pins: exakt kommun, delivery-ID, manifest-SHA-256 (råbytes), QA-kandidat-SHA-256 (kanonisk JSON), package-SHA/positivt byteantal och explicit saknad föregångare (create-only) eller tidigare delivery-ID/pointer-SHA/ETag. Bounded snapshot read manifest 256 KiB, pointer 16 KiB, paket högst 80 MiB (befintlig preliminär kommunram). Strikt JSON duplicate/nonfinite-reject, komplett single-package manifest, QA-kandidat identitet/pin/incomplete manifest/false authorization flags, byteparitet. Föregångare måste exakt matcha, samma bytes med ny ETag räcker inte. Ingen automatisk create→overwrite eller ombasering, högst ett transport-write-anrop; definitiv noncommit-konflikt särskild, annan write-exception eller readback avvikelse (inklusive identiska bytes med annan ETag) unknown/HOLD, ingen intern retry. Observerat receipt har live_readiness_verified=false. 16/16 lokala stdlib fake-tester: distinkta versioner/historik, replays, self-consistent substitution, QA-pin/identity-bindning, korrupt paket, ändrad ETag, create/update race, lost ACK/readback, duplicate/nonfinite JSON och invalid pins. CI utökad.

**Viktiga gränser:** godkännandets autenticitet/färskhet och one-use journal är inte implementerade; tillförda pins är betrodda antaganden, inte ägarautentisering, verklig kvalitetsattestation eller rollback-säkerhet mot en ny felaktig approval. Core har inget persistent unknown-hold, ingen out-of-function retrykontroll; caller måste stoppa/reconcile. Transportens atomiska bytes/ETag snapshot, verifierad 404, noncommit-klassificering, backend/SDK retry=off och CAS-kontrakt är ännu bara testinterface, inget livebevis. Immutable manifest/package och versionbunden readback mellan verifikation och pointer-CAS kräver separat verifiering; ingen global atomisk release eller skydd mot extern mutation påstås. Befintlig Azure pointeradapter och tidigare probe/workflows oförändrade.

**Nästa arbetssteg:** verifiera CI; bind den strikta kärnan till #1839:s verkliga syntetiska QA/manifestfixture och bygg isolerat SDK-adapterkontrakt för exakt conditional GET, create-only/If-Match, revisionssvar, explicit no retry, 404/409/412 och unknown timeout med injicerad fake (inte verklig Azure). Därefter verifiera immutable/versionsbundna läsningar och beständig approval/unknown reconciliation utan automatisk omskrivning. Grupp-1 dry-run, riktig kommunimport, full 290-release, retention och schedule fortsatt separat. PM-033-C och avverkningsarkiv oförändrade. Ingen källa, Azure, kostnad, rättighet, kund eller retention ändrad.

## 2026-12-19 – Syntetisk QA → immutable delivery → CAS-kedja

[#1837](https://github.com/dahlinrobert-lgtm/Skog/pull/1837) mergad `21201a92b91d7ff998159a6af0496f100e001ef9`. [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504018593) job 155833398355: 251/251 OK, sju nya QA-kandidatmetoder verifierade. PR Snapshot 50504018594/UI 50504018586 och main push Snapshot 50504475385/UI 50504475366 success.

Ny **test-only** `tests/test_lantmateriet_qa_publication_chain.py` bygger små syntetiska SQLite/GPKG ZIP-fixtures enligt repo-schema, riktiga WKB point/line/polygon/multipolygon, alla sex geometrilager plus outrett attributrelation (7 rader). Använder reserverad syntetisk kommunkod 9768 endast i lokal fake, inte verkliga fastigheter. Lokalt stdlib-strukturtest 1/1 OK, py_compile OK; fullständiga nio kedjetester kräver repo-CI:s geometri- och Azure SDK-beroenden som saknas lokalt. Kedjan använder riktig audit_archive (GEOS), municipal_qa_candidate, publish_delivery och publish_active_municipal_version via gemensam befintlig CAS fake utökad med stream/readall och målstyrt readback-fel. Kandidatmanifestet förblir complete=false; test-only komplett manifest binder hela QA-kandidaten med SHA-256 och exact package bytes; observerad readback/digest före fake CAS. Distinkta fixture-generationer, idempotent retry, invalida geometrier, lokal byteändring, package/manifest readback failure, pointer-readback av paket, CAS failure, simulerad konkurrensvinnare och avvisad incomplete kandidat. Tidigare paket/manifest och pekare kontrolleras; vid manifest-readback-fel kan redan skapat immutable manifest finnas men får inte räknas som godkänt. Ingen verklig Azure-klient, autentisering, ny källa, data/publication, retention eller schemaändring.

**Begränsning/next:** komplett manifest skapas enbart i testharness, inte produktionsfunktion. Testets kontroller före fake-CAS är inte ett atomiskt live-krav: befintlig pointeradapter accepterar remote manifestets egen metadata, saknar externt förväntad manifesthash och specificerad godkänd föregångare som krav i API; den gör create-first följt av ETag på då läst pekare. Detta bevisar inte skydd mot self-consistent substitution/stale kandidatreplay eller förändring mellan kontrollerna. Nästa: verifiera ny CI, implementera separat strikt opt-in/ny säker aktiveringsgrind för exact approved manifest/QA pin och förväntad tidigare pekaridentitet/ETag, utan automatisk rebase/retry. Rehearsa manipulerat manifest med konsekvent metadata, gammal kandidat, konkurrens före/under CAS och okänt post-write-resultat; nationell release/27-gruppsschedule, rättigheter, grupp-1 dry-run och verklig kommunversion kvar bakom separata grindar. PM-033-C och avverkningsarkiv oförändrade.

## 2026-12-19 – Azure ETag-probe återfunnen, nästa QA-bindning

[#1836](https://github.com/dahlinrobert-lgtm/Skog/pull/1836) mergad `b16ff17c40cebbefb62c90fbe0e369481e4d7683`. [GeoPackage CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50503249972) job 155831027298: 244/244 OK, samtliga sju kalenderkontroller. [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50503249929), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50503249947) och main push 50503479244/50503479245 success.

**Korrigerat historiskt evidensläge:** tidigare syntetisk Azure kommunpekarprobe [#2, run 48642434768](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48642434768) återfunnen i avgränsad repo-census av workflow_dispatch 2026-12-10..19 (132 returnerade körningar, tre sidor 50/50/32; workflow-ID 448922785/448948791, ingen match för grupp-1 dry-run i dessa sidor). Run completed/success på main `d0258142b2429a06dbafdc9a0ab7ed01d46b3ebf`, job [149495372054](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48642434768/job/149495372054), faktisk JSON-rad 2026-12-10T20:40:20Z: delivery published, manifest_created, newly_uploaded_packages=1, pointer_create_and_retry, etag_conditional_write, stale_etag_rejected, competing_write_preserved, final_pointer_restored = true. Tre syntetiska objekt behölls, kod 9768; detta är historisk testbevisning, inte aktuell behörighetsverifiering eller faktisk kommunimport. Ingen ny probe behövs endast för att återställa detta evidens. Avsaknad av grupp-1-match i census bevisar inte att ingen körning någonsin gjorts.

**Ny inert QA-kandidat:** `scripts/lantmateriet_municipal_qa_candidate.py` binder en redan privat tillförd ZIP-bytebuffer (max 80 MiB, deklarerad expanded max 1 GiB, max 64 ZIP-medlemmar, exakt en GPKG) till förväntat byteantal/SHA-256, privat temporär kopia, injicerad betrodd auditor med befintligt audit_archive-resultatkontrakt, struktur/geometrystatus, sex exakta geometrilager, samstämmiga feature counts och totalsumma, noll decode/empty/invalid/type mismatch; non-simple linjer är diagnostik. Efter QA kontrolleras samma bytes. Endast sanerade summeringar, candidate manifest complete=false/status=qa_candidate_only; Azure-adaptern kan inte acceptera kandidatmanifestet. 7/7 lokala stdlib-testmetoder med stub-auditor; inte verklig GPKG-validation, ingen live/SDK-körning i detta test. Gränserna är preliminära för en kommun, inte generell nationell importbudget. Kommun-ID/pin är tillförda och måste i senare steg bindas till autentisk STAC/leveransidentitet; auditorn är betrodd dependency, inte säkerhetsattestation eller skydd mot illvillig lokal process. Bytejämförelse bevisar slutläge, inte att filen aldrig varit temporärt ändrad. Ingen aktivering, källkontakt, Azure-write, rättighets- eller retentionändring.

**Nästa:** CI och verklig syntetisk ZIP/GPKG-fixture med befintlig audit_archive; bind exakt QA/manifestsbytes och proveniens till befintlig publish_delivery/readback/CAS med en gemensam fake-container, inklusive misslyckad QA/readback, version/konkurrens och bevarad tidigare pekare. Grupp-1 dry-run först efter separat käll-/rättighetsgodkännande; riktig kommunversion och aktiv release separat. Ingen schemaläggning eller gallring. Fastighets-MVP bygger fortsatt på Azure-rotation och befintliga avverkningsarkiv, PM-033-C och planerade last-known-good oförändrade.

## Förtydligande 2026-12-10 – 27-gruppers kommunrotation till Azure

Den planerade månadsrytmen är redan fastställd i [27-gruppsmanifestet](LANTMATERIET_27_GROUP_ROTATION_MANIFEST.md) och dess [kommunkods-CSV](../data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv): 290 kommunpaket är deterministiskt fördelade på 27 storleksbalanserade grupper. Grupp N körs planerat kalenderdag N; dag 28–31 är reservfönster för omkörning/återhämtning. Grupperna innehåller 10 eller 11 hela kommunpaket vardera. Det är alltså en rotation av kommunvisa ZIP-leveranser, inte en rotation av enskilda fastigheter och inte en slumpmässig 10-procentsuppdatering.

För Azure innebär ersätta kommunens data en versionsväxling, inte overwrite av en befintlig ZIP-blob: varje ny, komplett och validerad ZIP publiceras create-only under ett nytt versions-/delivery-ID med manifest och SHA-256. Först därefter får kommunens aktiva versionspekare uppdateras. Misslyckad, partiell eller felaktig hämtning/validering lämnar föregående aktiva version oförändrad. Tidigare original och leveransobjekt skrivs inte över. En nationell release ska fortsatt peka på exakt en godkänd version för var och en av de 290 förväntade kommunerna; en enskild dags batch är inte i sig en ny komplett nationell release.

**Status:** 27-gruppsmanifestet är ett versionshanterat planeringsunderlag (PR [#961](https://github.com/dahlinrobert-lgtm/Skog/pull/961), mergad), inte en aktiverad schemaläggning. Azure create-only/readback är liveverifierat med syntetisk ZIP och manifest, men den riktiga 290-kommunersimporten, Azure-baserad kommunversionspekare/nationell release och driftsschemat är inte implementerade/verifierade. Gruppbalansen är baserad på ZIP-storlek; faktisk extraktions-, QA- och lagringsbelastning per grupp återstår att mäta. Rättighets-/GDPR-/retentiongrindarna i manifestet gäller fortsatt.

---

## Uppdatering 2026-12-06 – verklig Azure create-only-probe godkänd

GitHub Actions-körning [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47703995155) slutfördes med `success` på `main` commit `208eb5e7db40dc782dac0be9ca8174a37feaea84`. Den körde den faktiska `publish_delivery`-adaptern mot Azure Storage med den dedikerade Lantmäteriet-identiteten i containern `lantmateriet-fastighetsdata`.

Verifierade utfall från jobbloggen:

- OIDC-login lyckades och Azure-prenumerationen matchade den förväntade prenumerationen.
- Första publiceringen skapade en syntetisk ZIP: `newly_uploaded_packages=1`, `manifest_created=true`, `package_count=1`, `status=published`.
- Readback verifierades av adaptern för både paket och manifest: metadata med SHA-256/byteantal samt nedladdat innehåll jämfördes mot källan. Pakethash: `9f4605f4f048c2fd44a5dc0b341893532fbc8619925b1129235c6806f8cd3ff4`. Manifesthash: `ba25d3a8cb3fb3dd1672a14bb160c763faacb57edc4ede5140662c25ef94579f`.
- Manifestet skapades efter paketet.
- Identisk retry skapade inget nytt paket och inget nytt manifest: `newly_uploaded_packages=0`, `manifest_created=false`, samma manifesthash.
- Exakt två persistenta objekt redovisades och lämnades kvar för audit: `deliveries/synthetic-run-47703995155/packages/synthetic.zip` och `deliveries/synthetic-run-47703995155/manifest.json`. Ingen listning, delete, overwrite eller cleanup ingick.

**Slutsats:** verklig Azure create-only-upload, readback och idempotent retry är verifierade för en syntetisk leverans via den faktiska adaptern. Detta visar inte produktionsberedskap för massimport: 290 kommunpaket är fortsatt utanför piloten. Volym-/parallelltester, immutability/WORM-verifiering och separat rättighetskontroll för kommersiell lagring och kundvisning återstår. Ingen produktionsworkflow eller kundpublicering aktiveras av denna probe.

# Lantmäteriet – create-only Azure Blob-importadapter

**Status:** Lokal adapter med syntetiska fake-client-tester och ett offline SDK-kontraktstest i CI; inte ansluten till Azure och inte produktionsaktiverad.

## Implementation

- `scripts/lantmateriet_azure_blob_import.py` tar emot en redan validerad lokal leveranskatalog och en injicerad Blob-containerklient. Modulen skapar inte Azure-anslutning eller autentisering.
- Kräver manifeststatus `complete`, `complete=true`, matchande leverans-ID, komplett fillista, storlek och SHA-256 för varje paket.
- Avvisar saknade filer, extra olistade filer, dubletter, osäkra relativa sökvägar och avvikande lokala checksummor innan någon uppladdning.
- Skriver paket med `overwrite=False`. Konflikt (409/412) accepteras som idempotent retry endast om befintlig metadata och nedladdat innehåll matchar förväntad SHA-256 och storlek.
- Manifestet skrivs sist, efter att alla paket skapats eller verifierats. Ett avbrott kan lämna olistade immutable paketobjekt, men ingen manifestpost som felaktigt markerar leveransen komplett.
- Ingen container-listning, blob-listning, container creation, delete eller overwrite-fallback finns i modulen. Azure-RBAC-rollen måste dessutom ha en ABAC-condition som nekar `Blob.List`, eftersom DataAction `blobs/read` annars omfattar listning trots att adaptern själv aldrig anropar den.

## Test

```bash
python -m pip install -r requirements-lantmateriet-azure.txt
python -m unittest tests.test_lantmateriet_azure_blob_import -v
```

Tester använder en lokal fake-container och syntetiska bytes. De täcker create-only, identisk retry, konflikt med befintligt objekt, partial leverans, checksummeavvikelse, extra filer och att manifest skrivs sist. Ett separat offline-kontraktstest importerar den installerade Azure Storage Blob-SDK:n, kontrollerar att adaptern skapar SDK:ns ContentSettings och att BlobClient.upload_blob erbjuder **kwargs för SDK:ns upload-inställningar (SDK v12 exponerar inte alla som explicita signaturparametrar). Testet skriver ut exakt SDK-version. Ingen nätverksanslutning eller Azure-autentisering används.

## Aktuell status efter OIDC-test #4

- **CI och lokal logik:** fake-client-tester och offline Azure SDK-kontraktstest är kopplade till `.github/workflows/lantmateriet-gpkg-tests.yml`. Koden verifierar create-only, idempotent retry, konflikt, readback av metadata/innehåll och manifest sist.
- **Container och identitet:** privat container `lantmateriet-fastighetsdata`, dedikerad Entra-appregistrering `skogskoll-lantmateriet` och federerad credential `lantmateriet-main` är etablerade.
- **RBAC/ABAC:** custom role `Skogsspan Lantmateriet Blob Writer` (ID `76b62011-4b1f-48f1-a03c-fa556d4a8897`) är tilldelad service principal `ef30cf06-9d72-49f9-b3f1-256882a442ba` på exakt container-scope via assignment `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2`. Condition version `2.0` nekar `Blob.List`. Den direkta tilldelningsinventeringen hittade denna enda tilldelning; gruppbaserade/ärvda alternativa behörighetsvägar är inte fullständigt uteslutna.
- **OIDC/read-only live-test:** GitHub Actions-körning [#4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405) passerade OIDC-login, subscription, nekad containerenumerering, nekad Blob.List i målcontainern, nekad listning i annan container samt positiv read av syntetisk canary.
- **Viktig återstående kontroll:** read-only-testet verifierade inte Blob write, SDK:ns faktiska create-only-condition på Azure-servern eller readback genom den riktiga adaptern. Det är nästa isolerade teststeg.
- **Ingen produktionsimport:** inga av de 290 kommunpaketen har laddats upp genom denna adapter. Ingen produktionsworkflow eller kundpublicering är aktiverad.

## Nästa steg: isolerat syntetiskt create-only-test

Ett separat manuellt workflow `.github/workflows/lantmateriet-azure-synthetic-upload-probe.yml` ska använda den dedikerade identiteten och skapa exakt två beständiga syntetiska blobbar per unikt workflow-run-ID: ett litet ZIP-paket och dess manifest. Det kör adaptern två gånger för att verifiera första create-only-publiceringen och identisk idempotent retry. Workflowet ska aldrig lista, skriva över eller radera objekt. Det kräver en explicit `confirm_synthetic_write=true`-bekräftelse. Workflowet får inte köras förrän användaren uttryckligen godkänt denna beständiga syntetiska Azure-write.

## Uppdatering 2026-12-06

PR #1018 är mergad. Offline SDK-kontraktstestet verifierar SDK:ns ContentSettings och upload_blob:s **kwargs-stöd; post-merge CI är grön. Detta ersätter tidigare punkt 1 ovan. Faktisk Azure Storage-skrivning och serverbeteende är fortfarande overifierade och kräver separat uttryckligt godkännande för en isolerad testresurs.


## Uppdatering 2026-12-06 – verifiera varje nyskrivet blobobjekt

Importadaptern verifierar nu även varje objekt som just har skapats i Azure innan den rapporterar uppladdningen som lyckad. Efter en create-only-upload hämtas blobegenskaper och objektinnehåll tillbaka; metadatafältet SHA-256 och byteantal samt den nedladdade strömmen jämförs mot den lokala källfilen. Samma readback-kontroll görs för leveransmanifestet efter att det skapats. Om readback misslyckas avbryts publiceringen; ett eventuellt redan skapat paketobjekt lämnas utan manifest och kan hanteras idempotent vid en senare körning.

Syntetiskt test täcker att den nya upload-vägen har rätt innehåll och kontrollmetadata. Detta är fortfarande endast fake-client-testning plus offline SDK-kontraktstest. Ingen verklig Azure Storage-upload eller server-side condition har verifierats. Readback kräver blob read-behörighet, vilket ingår i den föreslagna custom-rollen.

**Aktuell pilotgräns:** ingen produktionsworkflow eller Azure-anslutning läggs till i denna ändring. OIDC-autentisering, custom role-tilldelning och positivt/negativt test av container-scope måste vara klara innan en Azure-testupload. Ingen befintlig originalblob skrivs över eller raderas.


## Uppdatering efter OIDC-test #4 – förberedelse för write-probe

OIDC- och read-only-behörighetskontrollerna är liveverifierade i körning #4. Den verkliga create-only-uploaden är ännu inte körd. Den separata write-proben är manuellt utlöst, kräver explicit bekräftelse och behåller sina två syntetiska objekt för audit; den gör ingen automatisk cleanup. Se workflowfilen och nästa steg ovan.


## 2026-12-10 – Azure-kommunpekare: första adapter under PR

Branch `feat/lantmateriet-azure-municipal-pointer-20261210` innehåller en första Azure-baserad kommunpekare i `scripts/lantmateriet_azure_municipal_pointer.py`. Den läser och verifierar befintligt create-only-leveransmanifest och kommunens ZIP via SHA-256/byteantal innan den publicerar `municipalities/<kommunkod>/active.json`.

Första pekaren skapas create-only. Senare växling använder Azure ETag + `IfNotModified` (compare-and-swap) och readback; konkurrerande ändring ska ge fail-closed. Adaptern listar eller raderar inte blobbar och skriver aldrig om ZIP-/manifestobjekt. Syntetiska tester och GeoPackage-testworkflow har utökats. PR-CI återstår.

**Gräns:** detta är ännu inte liveverifierat mot Azure och ingen kommunversion har aktiverats med den nya pekaren. Ingen nationell releasepekare, 27-gruppsschedule, full ZIP-hämtare, GPKG-valideringskedja eller kundläsare ingår. Behörighet för att uppdatera en befintlig pekarblob med villkorad ETag-skrivning måste verifieras separat innan liveaktivering.


## 2026-12-10 – Azure-kommunpekare: ETag-probe förberedd

PR-grenen `feat/lantmateriet-azure-municipal-pointer-live-probe-20261210` utökar fake-client-testerna med två kritiska fall: villkorad ETag-skrivning som avvisas ska lämna befintlig pekare byte-identisk, och en konkurrerande skrivare som vinner ska inte skrivas över av den förlorande skrivaren. Ett nytt manuellt workflow `.github/workflows/lantmateriet-azure-municipal-pointer-probe.yml` förbereder en riktig Azure-probe via den dedikerade OIDC-identiteten.

Workflowet kräver dispatch från `main` och `confirm_synthetic_pointer_write=true`. Det skapar ett nytt syntetiskt paket, manifest och en kommunpekare under ett reserverat syntetiskt kommunkodsintervall 9000–9999, verifierar create-only och ETag-villkorad retry, testar att en stale ETag nekas och återställer därefter den ursprungliga syntetiska pekaren. Tre objekt blir kvar för audit; ingen listning eller cleanup sker. Befintliga kommunpaket och pekare utanför syntetiska kodintervallet berörs inte.

**Behörighetsstatus:** customrollen innehåller Blob read/write och är dokumenterad som tilldelad på container-scope med ABAC som nekar Blob.List. Read-only OIDC-run #4 verifierade namngiven read och nekad listning. Det bevisar inte att Azure accepterar ETag-villkorad Blob write för denna identitet. Den nya workflowkörningen är därför fortsatt spärrad bakom uttryckligt godkännande; ingen live-write har utförts i denna ändring.


## 2026-12-10 – PR #1242 mergad; Azure ETag-probe redo att köras

PR [#1242](https://github.com/dahlinrobert-lgtm/Skog/pull/1242) är mergad i `main` via merge-commit `fa5a02cffa25374f5ea0043d8fd1dab82ea5d092`. Regressionstesterna täcker att avvisad villkorad skrivning bevarar befintlig pekare och att en konkurrerande vinnande skrivare inte skrivs över.

PR-kontrollerna på head `6642f40ea00abf2a6763a7ae15d90e67e5c6845f` passerade: [Lantmäteriet GeoPackage validation tests #48640902530](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48640902530), [Snapshot storage tests #48640902483](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48640902483) och [Skogskoll customer UI tests #48640902701](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48640902701). Post-merge passerade [Snapshot storage tests #48641212326](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48641212326) och [Customer UI tests #48641211933](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48641211933). Alla fem avslutades `completed/success`.

Användaren har godkänt tre beständiga syntetiska Azure-objekt. Workflowet `.github/workflows/lantmateriet-azure-municipal-pointer-probe.yml` är aktivt men ännu inte dispatchat. Den tillgängliga GitHub-integrationen saknar workflow-dispatch-åtgärd; ingen Azure-livewrite eller objektsskapelse har skett. **Nästa steg:** öppna Actions → “Lantmäteriet Azure synthetic municipal pointer probe”, välj `main`, sätt `confirm_synthetic_pointer_write=true` och kör manuellt. Granska create-only, ETag compare-and-swap, stale ETag HTTP 412, bevarande av konkurrerande pekare och readback. 27-gruppsschedule/nationell release förblir inaktiv.
