# Skogssikt v1 – separat syntetisk kundklient

2026-12-20. **HOLD för faktisk Auth/API, browseracceptans och lansering.**
Fortsättning från [B2](SKOGSSIKT_V1_LOCAL_AUTH_HOST_AND_METADATA_B2_2026-12-20.md):
ägaren har lämnat partiell hostobservation; tillgänglig RAM under föreslagen
gräns, runtime readiness ej verifierad. Pausa lokal installation, inte
produktutveckling. Publicera inga privata hostvärden, identifierare eller
råa skärmbilder. Ingen ny miljö/resurs/kostnad.

## Test-only klient
- [index.html](../skogskoll/tests/browser/customer-journey/index.html),
  [modell](../skogskoll/tests/browser/customer-journey/model.mjs),
  [UI](../skogskoll/tests/browser/customer-journey/ui.mjs), egen lokal CSS.
  Under tests, ingen ändring av produktsidor eller deploymentkonfiguration.
- Två artificiella val A/B med separat befintlig in-memory Supabase-fixture
  och samma befintliga repository; ägarskopade UI-ID:n, inga riktiga
  konton, secrets eller Auth-server. Inget nätanrop, browser storage eller
  hosted SDK. Efter logout rensas alla synliga objekt; återlogin återställer
  bara respektive fixture-namespace. Inte faktisk sessionrestore/RLS.
- Radie/polygon/avlägsen syntetisk geometri, skapa/lista/ändra namn/
  inaktivera/ta bort. Samma befintliga snapshot adapter, classifier och
  approximativa geometry-match; tre fasta dagar: tyst första baslinje,
  partiell snapshot unavailable, senare komplett jämförs mot baslinjen.
  Ingen falsk borttagning. Gemensam syntetisk event-ID-projektion för
  flöde/historik/kartskiss/detail. Avlägsen bevakning kan vara ärligt tom;
  okänt/partiellt skiljs från tomt. Simulerad rättighetsrevocation rensar
  resultat och detail och påverkar inte annan fixture-namespace.
- Kartvyn är schematisk punktlista/grid, inte riktig karta, geografisk
  projektion eller fastighetssökning. Inga verkliga källor, tiles eller CDN.
  CSP default-src none, connect-src none, form-action none, endast
  relativa lokala script/CSS. Text via textContent. Ingen serversession,
  signatur, paginerad persistent feed, action race i verklig backend eller
  faktisk auktorisering. Scope inte produktionsfunktionalitet.

## Verifiering
8 nya Node-metoder, 14/14 riktade lokala tester inklusive tidigare
synthetic-customer-journey och browser-fixture på Node 24.24.0, UI syntax
OK. Ordinarie Node 22 UI CI inkluderar ny testfil via befintlig glob.
Ny [offline_journey.py](../skogskoll/tests/browser/customer-journey/offline_journey.py)
med exakt allowlist av tio test-/källassets på separat .invalid-origin,
GET only, inga forwards eller server; 2/2 boundary-only lokalt PASS.
Opt-in granskad befintlig Chromium/Playwright med sandbox, offline,
service worker block, request/websocket deny och fyra widths är förberedd,
**inte exekverad**; ingen installation/download/manuell dispatch. Den
nya browserharnessens faktiska beteende är därför inte verifierat.
Gamla browseracceptansen 0/8 kvarstår, ny 0/4. Browser C01 och test-only
auth/feed A01–A04/F01–F05 inte liveverifierade.

## Nästa
Efter PR och grön CI: vidareutveckla test-only adapter för kundens
pinnade release/API-sida (återanvänd serverkontrakt, inga privilegierade
kundcredentials), fastighets-/kartfixture och byte av datum/cursor,
utan livekontakter. Utvärdera separat disponibel GitHub-testhost för
faktisk Auth/PostgREST endast efter uttryckligt val av exakt körplats,
versionsdigests/provenance, beroenden, budget/isolering och engångsbeslut.
Lokal Windows-installation pausad; inga ändringar i gammalt INACTIVE
skogskoll-test. Kundrelease, rättigheter och nationell CRS/topologi HOLD.

## Inkrement: klient för signerad syntetisk release

[Release-client](../skogskoll/tests/browser/customer-journey/release-client.mjs)
är en fristående browser-kompatibel testmodul med injicerad in-process
transport, ingen fetch eller faktisk Auth. Återanvänder HTTP-fixturens
Ed25519-session, owner gate, rättighetsgrind, servervaliderade
versions-/scope-/expiry-cursors och SQLite-baseline i testerna.
Samlar högst 20 sidor (max 100 per sida) privat före atomisk synlig
projektion av feed/historik/karta. Exakta svarsfält, område/dag, event-ID,
feature-paritet, no-store, upprepade cursor/event-ID och felstatus
kontrolleras. Avbruten eller felande sekvens visas aldrig som komplett
eller tom success. Ingen gammal synlig fallback vid fel; byte av
session/dag och logout får inte återställa sent äldre svar. Detail
hämtas på nytt och måste matcha redan visat event och feature exakt.
Serverns cursor binder version mellan sidor, men kontraktet saknar
explicit version på sista sidan/detail; klienten kan inte attestera
oförändrad global revision mellan separata detail/list-anrop eller
fortlöpande revocation utan ny serverkontakt. Ingen driftsäkerhetsclaim.

Fem nya integrerade tester i
[worker-membership-and-page-fixture.test.mjs](../skogskoll/tests/sqlite/worker-membership-and-page-fixture.test.mjs)
med signerad syntetisk server, 27/27 totalt i den filen på Node 24.24.0:
tre sidor, samstämmiga projektioner och detail, ärligt tom dag, två ägare,
logout, stale cursor, revocation, trasig paritet/cache/cursor/detail,
fördröjt svar och nyare val. Browsern och HTML-vyn är ännu inte kopplade
till denna servertransport; browseracceptans fortsatt 0/4 + 0/8.

Nästa kärninkrement: browserförhandsvisning som använder detta
kontrakt med explicit läges- och felstatus, sedan fastighetssökning/
kartfixture och historik/change-feed end-to-end. Därefter verifiera
faktisk isolerad Auth/PostgREST, reella datarättigheter och geografisk
precision som separata grindar. Betalning förberedd men parkerad till
efter v1:s kärnfunktioner enligt ägarbeslut. Ingen livekontakt,
ny resurs, installation, manuell dispatch eller produktändring.

## Inkrement: kundens första sammanhängande arbetsyta

Test-only [översikt](../skogskoll/tests/browser/customer-journey/index.html)
med gemensamt val av bevakning och UTC-dag, samtidigt kartskiss, flöde
och historik samt gemensam händelsedetail. Befintliga separata vyer och
CRUD kvar. Synliga resultat och detail rensas under väntan; tyst baseline,
ärligt tomt, unavailable och denied hålls isär. Utloggning kan avbryta
pågående presentation; sena svar får inte återställa gammal state.

[Workspace](../skogskoll/tests/browser/customer-journey/workspace.mjs)
kopplar browser-kompatibla release-client till lokal Request/Response-
transport grundad på befintligt syntetiskt kundresemodell/repository.
Två separata in-memory konton, scope-bundna artificiella SHA256 event-ID
och lokal cursor över exakt fixtureprojektion; hämtar en rad per sida för
att öva atomisk sidinsamling. Detail går via klientens separata kontroll.
WebCrypto används för deterministisk identifierare/digest, **inte** verklig
JWT-signatur, identitetsverifiering eller serverauktorisering. Lokal
tokenmarkör, cursor och data kan manipuleras i browsern; ingen faktisk
säkerhetsgräns. Ingen fetch, storage, nätverk, riktig kartprojektion,
fastighetsdata, Auth/PostgREST, Ed25519-verifiering i browsern eller
deploy. Den separata signerade Node/SQLite-fixturen består oförändrad.

Fem nya [workspace-testmetoder](../skogskoll/tests/customer-workspace.test.mjs)
+ åtta tidigare riktade Node-metoder, 13/13 PASS Node 24.24.0, UI syntax
OK. Exakt browserasset-allowlist utökad till tolv, 2/2 Python boundary
PASS; CSP connect-src none. Opt-in browserharness uppdaterad till fyra
bredder och samtidig översikt/paritet, själva browsern inte körd: lokal
Playwright och launcher finns men deras Chromium-binärer saknas. Ingen
installation, ingen sänkning av sandbox. Browser 0/4 + tidigare 0/8,
hosted CI återstår. Inga produktions-, moln-, käll- eller datarättighets-
ändringar. Betalning fortsatt parkerad.

Nästa kärninkrement: syntetisk fastighetssökning i arbetsytan, urval via
fastighetsbeteckning, neutral geometri/buffert och koppling till bevakning
under befintligt fastighetskontrakt (ingen verklig beteckning eller
Lantmäteriet/Azure-kontakt). Därefter browseracceptans i separat verifierad
miljö och senare faktisk Auth/PostgREST samt datarättighets- och
CRS-grindar. Faktisk lansering HOLD.

## Inkrement: syntetisk fastighetssökning och bevakning

[Testkatalog](../skogskoll/tests/browser/customer-journey/property-fixture.mjs)
och kundens arbetsyta: enbart påhittade TEST-beteckningar/kommuner (tre
registeridentiteter), kandidatlista när samma beteckning förekommer i
flera testkommuner, explicit val, preview med antal delområden och
0–500 heltalsmeter testbuffert, uttrycklig engångsbekräftelse. Originalets
Polygon/MultiPolygon sparas via befintlig in-memory watch-area repository,
inte en buffrad/förenklad ersättningsgeometri. Separata lokala fixture-
metadata per konto/område (version, ID, delområden, buffert); inte ny
databasschema/persistent entitlement eller verklig källproveniens.
Sökresultat, pending preview och gamla event rensas vid kontobyte/
revocation. Inget automatiskt val, ingen juridisk ägande-/gränstolkning.

Syntetiska rektanglar i fiktiv plan metrik (koordinater är artificiella
meter/100000, **inte** verifierad CRS-transform eller svensk geometri).
Punkter: inuti, gränspunkt, närhet med exakt euklidiskt avstånd till
rektangel, eller utanför. 500 inkluderat, 501 nekas som buffert;
originalgeometri oförändrad oavsett närhetsval. Ingen yta/andel för
punktobjekt, inga polygonöverlappsberäkningar eller juridiska besked.
Relationen etiketteras i lokal fixturevy; signerad serverwire har ännu
inte separat relation/proveniens/avståndsfält. Geografisk kartvy och
verklig EPSG:3006-/4326-verifiering kvar. Förberedelsen följer
[geometriregler](CADASTRE_PROPERTY_GEOMETRY_SEARCH_RULES.md) och
[fastighetsintegration](../skogskoll/docs/PROPERTY_SEARCH_INTEGRATION.md)
utan att anta OAPIF-behörighet eller ändra Azure-vägen. Ingen faktisk
fastighetsdata, OAPIF/LM/Azure, ny behörighet, migration eller betalning.

Fem nya [property-workspace-testmetoder](../skogskoll/tests/customer-property-workspace.test.mjs)
+ 13 tidigare = 18/18 Node 24.24.0, UI syntax OK. 2/2 boundary PASS,
13 exakt allowlistade assets. Opt-in browserharness utökad med
kandidatlista, preview, confirm och overview-paritet; faktiskt 0/4
(browserbinär ej tillgänglig tidigare) samt tidigare 0/8, hosted CI
återstår. Test-only seed, ingen runtime deploy. Nästa: förbered
syntetisk kundavisering/in-app inbox med dag-för-dag-deduplicering,
rättighets-/session-/bevakningsgrind och tyst första baslinje;
ingen e-post/push, verklig auth eller betalningsimplementation.

## Inkrement: kundens syntetiska aviseringsinkorg

[Inbox-fixture](../skogskoll/tests/browser/customer-journey/inbox-fixture.mjs)
och kundarbetsytans Aviseringar-vy. En explicit manuell, lokal uppspelning
av de tre fasta testdagarna per artificiellt konto (inte schemaläggning).
Visning/byte av historisk dag producerar aldrig en avisering.
Varje aktivt bevakningsområde får en tyst första komplett baslinje;
partiell dag flyttar inte baslinjen och aviserar inte; nästa kompletta
dag använder befintligt snapshot-/change-feed-kontrakt och matchning.
Ny bevakning efter tidigare baslinje får egen tyst första komplett
baslinje. Upprepad/gammal dag ger ingen dubblett; hoppas inte över dag.
In-memory receipt per area/event, atomisk lokal Map-commit efter
beräkning, läst/oläst separat. Flera bevakningar kan med avsikt få varsin
receipt för samma källhändelse (ingen global dedup mellan områden).
Detta är inte en persistent outbox eller distribuerad exactly-once-garanti.

Inkorgen visar bara poster från eget konto och fortfarande aktiva
bevakningar med syntetisk rättighet. Inaktivering/radering/logout/revoke
rensar synlig åtkomst, inte rå historik; sen respons efter logout kan
inte återställa den. Öppning kontrollerar på nytt modellens scope,
väljer rätt UTC-dag och område, hämtar via browser release-client och
kontrollerar eventdetail mot karta/feed/historik. Manuell markera läst
är separat, ingen automatisk läsmarkering, inget externt meddelande.
Test-only browsertransport, ingen verklig Auth/revocation-barriär,
databas, timer, scheduler, e-post, push, betalning eller produktion.

Fem nya [inbox-workspace-testmetoder](../skogskoll/tests/customer-inbox-workspace.test.mjs)
+ 18 tidigare = 23/23 Node 24.24.0, UI syntax OK. 2/2 Python boundary
PASS, 14 exakt allowlistade assets. Opt-in browserharness uppdaterad
med dag1/partial/dag3, fem receipts för två områden, läsa och öppna.
Faktiska browserkörningar 0/4 + tidigare 0/8, hosted CI återstår.
Nästa: efter PR/CI/merge revidera komplett kundreseacceptansmatris
med alla kärnfunktioner och förbered en isolerad browseracceptans
på verifierad befintlig runtime. Därefter separat faktisk Auth/
PostgREST-testmiljöbeslut och geografiska/rättighetsgrindar. Ingen
installation, livekontakt, driftsättning eller betalningsimplementation.


## V1-JOURNEY-ACCEPT-01 – sammanhängande kundreseacceptans (2026-12-20)

[#2039](https://github.com/dahlinrobert-lgtm/Skog/pull/2039) mergad
`379beb09acdc19b2cb20728458c1a5a3892ccb83`. PR-head
[UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50687197558)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50687197547)
success; även merge-revisionens [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50687718268)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50687718503)
success. Test-only [acceptanstest](../skogskoll/tests/customer-journey-acceptance.test.mjs)
använder samma workspace, repository, release-client och aviseringsmodell; ingen ny
parallell modell. Kandidatbas `46781789e71a712d3917cd64ab16bc9e968f4c74` efter #2040;
comparison från #2039 först fem CI-specifika filer (#2042), sedan endast PM-dokument och handover (#2040). Ingen ändring av berörda kundfiler.

| Acceptanskriterium (i samma körning) | Node-modell | Browser |
| --- | --- | --- |
| 1. Logga in A | PASS | planerad |
| 2. Sök tvetydig TEST-beteckning, välj explicit | PASS | planerad |
| 3. Preview 500 m, två ursprungliga delområden, bekräfta | PASS | planerad |
| 4. Kartskiss, flöde, historik: tre identiska event-ID/projektioner | PASS | planerad |
| 5. Tyst komplett baslinje, partiell unavailable, återställ samma dag | PASS | planerad |
| 6. Manuell lokal uppspelning: inga första/partiella larm, tre receipts; replay dedup | PASS | planerad (terminal dag, ej separat UI-replay) |
| 7. Öppna närhetsreceipt till rätt område/dag/exakt detail, markera läst | PASS | planerad |
| 8. Logout rensar projektioner, kundobjekt, sökresultat och inkorg; gammal receipt nekas | PASS | planerad (DOM-rensning) |
| 9. B tomt, samma testfastighet med andra scope-ID; främmande area/detail/receipt nekas, A egen återlogin | PASS | planerad (UI-isolering) |

Separat negativt test blockerar artificiellt detailtransport medan A öppnar
receipt, byter till B och släpper responsen: superseded, ingen A-projektion
återställs. Injicerad transport, inga riktiga sessioner eller nätverksanrop.
Initialt modelltest använde snapshot före workspace-init; det korrigerades
till await state() motsvarande UI-init, inte ändrad produktkod.

Lokal Node 24.24.0: 25/25 riktade metoder, inklusive två nya; kommando
`node --test skogskoll/tests/customer-{journey-client,workspace,property-workspace,inbox-workspace,journey-acceptance}.test.mjs`.
`python skogskoll/tests/browser/customer-journey/offline_journey.py --boundary-only`
2/2 PASS; Python compile och UI syntax PASS. Ordinarie CI:s Node 22 glob
inkluderar ny testfil; ingen workflowändring. Hosted CI för ny kandidat återstår.

Befintlig opt-in [browserharness](../skogskoll/tests/browser/customer-journey/offline_journey.py)
behåller tidigare scenario och förbereder separat property-first scenario i
ny sida för var och en av 320/375/768/1440 px, samma offline CSP/route allowlist,
sandbox, service worker block och inga externa requests. Kontrollerar
synlig DOM, UX-status, event-ID-paritet, receipt/detail, logout-rensning,
B:s egna ID och A:s återlogin. Browseracceptans faktiskt 0/4 tidigare och
0/4 nytt scenario, äldre 0/8 kvar. Playwright 1.62.0 observerades; dess
förväntade binär saknas och /usr/bin/chromium är launcher till saknad
binär. Ingen installation, browserstart, download eller sänkt sandbox.
Fortsatt HOLD tills verifierad befintlig runtime kan köras isolerat.

Nästa: efter grön kandidat-CI/merge verifiera browser-runtime och kör
båda scenarierna (fyra bredder), därefter separat disponibel Auth/PostgREST
med verklig sessions-/RLS-isolering, sedan verklig kartintegration och
CRS/geometri, godkända källor/datarättigheter, end-to-end-verifiering.
Den syntetiska arbetsytan är inte en säkerhetsgräns, riktig karta,
beständig inkorg, faktisk autentisering eller kundrelease. Betalning
fortsatt parkerad. Ingen produktions-/moln-/källändring, manuell dispatch,
avisering till verkliga mottagare eller ny resurs. SOURCE_STATUS och
DATA_OVERVIEW oförändrade.


## V1-JOURNEY-BROWSER-02 – isolerad körmatris och resultatredovisning (2026-12-20)

[#2044](https://github.com/dahlinrobert-lgtm/Skog/pull/2044) verifierad mergad
`9dbd6d2158feb7058644a064b23b8a58a2bae387`. PR-head
[UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688547356)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688547353)
success; main [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688682245)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50688682157)
success. Run-level evidence, inga browserresultat här.

Nästa inkrement [offline_journey.py](../skogskoll/tests/browser/customer-journey/offline_journey.py)
bevarar de två tidigare scenariernas assertions; gemensam request-/errorgrind
flyttas till varje separat browserkontext. 4 bredder × 2 scenarier = exakt
åtta ordnade fall. Ny kontext för varje fall inklusive separat cookie/storage
scope; property-first återlogin A/B sker i samma kontext inom sitt scenario.
Sandbox, offline, blockerade service workers, request/websocket-deny,
inga downloads, samma 14 assets. Inga nya nätverksmöjligheter eller fallback.
Inga produktionsfiler ändrade.

Rapport `v1-journey-browser-acceptance-2` har en fast rad för varje
(width, scenario), pass/fail/not_run, passed/total och sanerad anledning.
Start är HOLD, noll körda. Vid första fel: fail, resten not_run, ingen
fortsättning eller retry. Case-pass kräver kontextstängning och inga
blockerade routes eller page errors även under stängning. Totalpass
kräver åtta pass samt lyckad browser- och Playwright-cleanup; runtime-
eller cleanup-fel ger HOLD och CLI exit 1 även vid åtta enskilda pass.
Exceptiontext, URLs, paths, DOM och screenshots exporteras inte.
Processkill/extern timeout kan ge utebliven rapport; utebliven rapport
är inte godkänd. Rapporten är lokal testresultatredovisning, inte
autentiserad körattest, proveniens, bevis för systemomfattande egress-
isolering eller rättighets-/releasebeslut. Exakt revision, runtimeidentitet
och isoleringsbevis behöver kontrolleras separat vid faktiskt test.

Lokal Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/offline_journey.py --boundary-only`
**8/8** (2 tidigare boundary + 6 nya mockmetoder): hel matris, varje
felposition, ny kontext, context/browser/Playwright cleanup, launch failure,
request/websocket/page-error inkl. cleanup. Ingen verklig browserstart
eller Playwright-import i mockfallen; compile PASS. Riktade Node 24.24.0
25/25 igen och UI syntax PASS. Hosted ordinarie CI kvar; ingen workflow-
eller testselektionsändring (journey boundary-only är lokalt opt-in).
Actual browser fortfarande 0/8 för customer-journey och äldre 0/8 kvar.
Förväntad Chromium-binär saknas i aktuell miljö, ingen installation,
download, browserstart eller sänkt sandbox.

### Ägarval och förberedelse av disponibel GitHub-testmiljö

Robert valde isolerad tillfällig GitHub-testmiljö som nästa spår, med
separat beslut om exakt runtime och körning. Det är ett planeringsbeslut,
inte tillstånd att hämta, installera eller starta browser, ändra workflow,
dispatche:a jobb eller skapa en resurs. Privat Windows/F03/F1R förblir
separata tidigare HOLD; ingen automatisk fallback eller ersättning.

Föreslagen avgränsad one-shot (inte godkänd för execution):

| Del | Föreslagen gräns / krav |
| --- | --- |
| Körplats | En disponibel GitHub-hosted Linux runner; Ubuntu 24.04 som kandidat, exakt image/revision ännu ej verifierad |
| Kod | Exakt mergad/reviewad commit, endast fixture och 14 tillåtna assets; dependency/asset-manifest och hashreadback |
| Runtime | Fast version och SHA-256 för distributionsartefakter, installerad browser och relevanta dependencies; oberoende proveniens, licens/support/security review; inga flytande tags eller blind installer |
| Identitet | Read-only repoåtkomst under staging; inga secrets, kund-/Azure-/Supabase-credentials, OIDC, skrivbehörighet eller tokens i browserns processmiljö |
| Nätgrind | Separera approved acquisition från körfas; verifierad OS-/processgräns utan extern nätverksåtkomst under browserkörning, befintlig sandbox/CSP/route-deny kvar, inga externa probe-adresser eller egress-inferenser från enbart mock |
| Omfattning | Exakt åtta customer-journey-fall, 1 körning, ingen automatisk retry/fallback eller annan suite, inga riktiga data |
| Resursgräns | Förslag max 10 minuter totalt efter tillgänglig verifierad runtime, avbryt vid timeout; inga nya avgifter/abonnemang, separat kontroll av aktuell kostnadskvot och acquisition-budget innan beslut |
| Rapport | Endast sanerad case-matris, exakt commit, verifierad runtime-/isoleringsevidens, exitkod och cleanupstatus. Ingen screenshot, nätlogg, secrets eller kunduppgift |

Nästa tekniska förberedelse: granska exakt runner-image, installerad eller
separat pinnad Playwright/Chromium-distribution och transitive dependency-
closure; bedöm verifierbar isolering och sandbox i vald miljö. Bind manifest
och körplan till exakt revision, resurs-/tid-/lagringsgräns och ägarbeslut.
Om provenance, stödd sandbox eller network-isolation inte kan styrkas: HOLD,
ingen browserstart, fallback eller ersättning av tidigare kontroll. Först
efter separat godkännande av exakt plan: isolerad browserkörning och
verifiering av rapporten. Ingen ny workflow eller dispatch i denna PR.

Verklig Auth/PostgREST, kartintegration/CRS, källrättigheter, persistent
avisering och release fortsatt HOLD, betalning parkerad.


## V1-JOURNEY-BROWSER-03 – låst syntetisk testbundle och inert runtimeplan (2026-12-21)

[#2046](https://github.com/dahlinrobert-lgtm/Skog/pull/2046) verifierad mergad
`b9d83be56bb6ad199ee07577bf295f110637061d`. PR-head
[UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50693555253)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50693555197)
success; main [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50693737507)
och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50693737417)
success. Run-level evidence, fortfarande 0/8 actual browser (äldre 0/8 också).

### Exakt avgränsad bundle

[Asset-manifest](../skogskoll/tests/browser/customer-journey/reviewed_asset_manifest.json)
binder 14 befintliga ASSETS + offline_journey.py (15 filer, 88 801 byte) till
exakt #2046 merge-revision, bytes, Git blob och SHA-256 per fil. Alla
15 hämtades read-only från pinnad revision och lokalt Git-blob/hash-
verifierades. Statiska relativa HTML/ES-module imports granskade inom
allowlist, ingen ny CDN/SDK eller datakälla; inte en generell parser/proof
av dynamiska dependencies. Inga verkliga data/credentials/repo-root
monteras i framtida test. Frys source revision separat från senare
workflow-/planrevision; eventuella ändringar av assetbytes kräver ny review.

[Offline verifierare](../skogskoll/tests/browser/customer-journey/review_bundle.py)
kontrollerar en uttryckligt vald disposable katalog med exakt 15 filer
och endast förväntade kataloger; avvisar saknade/extra, symlink,
hardlink, oväntad typ/storlek, fel Git-blob/SHA-256, schema-/path-
mutationer. Max 64 KiB/fil, 256 KiB totalt, bounded reads.
Verifieraren är lokal, med betrodd pinnad manifestfil, ingen staging-
automatik, ingen Playwright-import, nätverkskontakt eller execution.
Kontroll av stabil isolerad testkopia, inte atomisk förvaring mot
samtidig filmutation eller autentiserad attest. Ingen åtkomst till
okända katalogers innehåll. Vid byte-match exit 0 och asset_status
verified men **alltid status hold och execution_authorized=false**;
exit 0 får aldrig användas som browserstartbeslut. Handoff till
runtime först efter separat review och reproducerad hashreadback.

Lokal Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_review_bundle.py -v`
8/8 (bl.a. alla 15 bytes, exakt allowlist, extra/saknat, mutation,
länkar och inert plan). Första hardlink-testet kunde inte länka mellan
två filsystem; korrigerat till två filer på samma disposable filsystem.
Oförändrad tidigare boundary/mock 8/8, Node 24.24.0 riktade 25/25, compile
PASS. En faktisk lokal kopia av exakt 15 syntetiska filer verifierad
15/15 med CLI (HOLD), temporärkatalog rensad. Inget browserstartförsök.
Inga workflow- eller testselektionsändringar; dessa Python-sviter är
lokalt opt-in, ordinarie hosted CI återstår.

### Vald kandidat (inte verifierad runtime)

Dokumentärt granskade 2026-12-21: [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners),
[Playwright Python browsers](https://playwright.dev/python/docs/browsers),
[Playwright Python Docker](https://playwright.dev/python/docs/docker) och
[Docker none network](https://docs.docker.com/engine/network/drivers/none/).
Runner-label är inte immutable image identity; Playwright-version måste
matcha browserdistribution. Leverantörsexemplet för Python-image
`mcr.microsoft.com/playwright/python:v1.66.0-noble` är kandidat
(**inte** verifierad tag/digest/support/security-status), paketet ingår
inte automatiskt. Root kör utan Chromium-sandbox och är därför inte
acceptabelt här. Docker none ger separat nätstack; faktiska
isolerings-/sandboxförutsättningar måste verifieras på vald runner.
Ingen artifact/registry/PyPI GET eller download genom detta inkrement.

[Inert runtimeplan](../skogskoll/tests/browser/customer-journey/runtime_review_plan.json)
binder assetmanifest-SHA256, linux/amd64, ubuntu-24.04, Python Playwright
1.66.0 som kandidat, max en körning, åtta fall, 600 s efter verifierad
runtime inklusive cleanup, max 16 KiB sanerad rapport, none-nätkandidat,
obligatorisk sandbox, no retry/fallback. Ej verifierat/NULL: runner-image,
image-manifest-digest, Python distribution och transitive wheel-lock,
browser-binära digest, systemdependency-manifest, seccomp-digest,
provenance/support/security/licens, isolering, kostnad och owner execution.
Acquisition och execution uttryckligen false.

### Föreslagen separat förberedelse och därefter körning

1. Metadata-only efter nytt separat ägarval: exakt review av officiell
   MCR tag/index/amd64-manifest och Python package release metadata
   (inkl dependency wheel hashes och marker/platform). Föreslå
   högst 4 GET för initial tag/index, child och release-metadata, max 2 MiB
   sammanlagt, 30 s/anrop och 120 s total, ingen retry, credentials,
   redirect, layers, wheel eller imagehämtning. Vid saknad/oklar metadata,
   auth challenge eller överskriden gräns HOLD; vidare metadata kräver
   exakt ny scope. Inga faktiska anrop godkänns i denna PR.
2. Efter metadata- och oberoende provenancereview: separat scope för
   acquisition, bytes/lagrings-/kostnadstak, fasta distributionshashar
   inklusive driver/browser/systembibliotek, seccomp och alla wheels,
   oberoende signer/publisher/support/security/licens och immutability.
   Förbered paket endast i isolerad godkänd staging. Okända storlekar
   eller ej verifierbar signer-/releasebindning är blockerare.
3. Efter separat godkännande av exakt runtime: temporär read-only
   bundle (endast testfiler, inga .git, tokens, secrets, host-sockets,
   credentials eller miljöärvning), verifierade runtimefiler och
   disponibel skrivbar temp/profilyta. Verifierad icke-root,
   separat OS-nätstack utan extern egress (none-kandidat), inga
   host network/privileged/SYS_ADMIN eller sänkt sandbox, inga
   otillåtna mounts/caps. Verifiera faktiskt nät/route/process och
   sandbox-policy utan externa probe-adresser innan browserstart.
   Sida/CSP/route-deny, offline och websocket-defence kvar.
4. Vid fullständig godkänd exakt plan och uttryckligt engångsbeslut:
   kör endast befintlig offline_journey.py med granskad absolut
   Chromium-binär i verifierad isolerad miljö. Timeout/max 600 s
   inklusive cleanup, ingen retry eller alternativ browser. Sanerad
   åttaraders rapport (max 16 KiB), faktisk exitkod, runtime/commit
   och isolerings-/cleanup-evidens; saknad rapport, avbruten process
   eller bruten grind = HOLD. Ingen OS-isolering härleds från
   lyckade app-tests. Cleanup av disponibel miljö, ingen ny tjänst eller
   beständig produktion. Max 10 min är föreslaget tak, inte uppmätt
   tids-/kostnadsestimat.

Fortsatt HOLD för runtime, actual browser 0/8, faktisk Auth/PostgREST,
CRS/kartmotor, källrättigheter/persistent inkorg och kundrelease.
F03/F1R oförändrade, betalning parkerad. Ingen workflow/dispatch,
installation, artifact/server/cloud, credential eller kostnadsändring.
SOURCE_STATUS och DATA_OVERVIEW oförändrade.


## 2026-12-21 – Runtime metadata review contract (V1-JOURNEY-BROWSER-04)

[#2052](https://github.com/dahlinrobert-lgtm/Skog/pull/2052) merged at
`0385e330aa594add23a2d2ea3ff8bc4fbd195cc5`; PR and main UI/source probe
successful. Owner explicitly approved the proposed metadata-only scope
(max 4 GET, 2 MiB aggregate, 30 s/request, 120 s total; no credentials,
redirects, retries, program artifacts, installation or browser launch).
The execution environment's allowed-domain policy does not include MCR
or PyPI. **Zero live requests attempted**, no alternate proxy or web
search substituted for the bounded transport. No actual provider facts
or digests observed. Owner approval is scope-specific, not permission
to bypass the environment policy or use a different execution environment.

Pure offline `review_runtime_metadata.py` / `test_review_runtime_metadata.py`
stage a conservative initial observation contract for three sequential
GET responses:

1. `https://mcr.microsoft.com/v2/playwright/python/manifests/v1.66.0-noble`
   Accept exactly OCI index or Docker manifest list. Require a matching
   content digest of the raw JSON and a unique unqualified linux/amd64
   descriptor; other shapes HOLD.
2. Same registry/repository manifests path with the observed and validated
   sha256 digest (not another mutable tag). Require content digest, exact
   descriptor size/bytes, matching schema and config/layer descriptor types;
   reject external URLs or embedded descriptor payloads.
3. `https://pypi.org/pypi/playwright/1.66.0/json` release JSON.
   Require exact package/version, not yanked, declared Python/dependencies,
   candidate Linux x86_64 manylinux wheel filenames, sizes and SHA256
   (not selected or compatibility-verified). No distribution URL followed.

Exactly three supplied artificial observations required; fourth approved
request remains unused. Strict ordering/status/claimed bounds, aggregate
raw body bytes, duplicate JSON key rejection, SHA256 checks and first-error
stop in validation. No HTTP, DNS, subprocess or installation code. No
transport metadata is authenticated: the time/byte checks do not enforce
actual network limits. Output is a bounded sanitized review candidate,
not registry authenticity, independently verified signatures, compatibility,
full dependency closure, actual sandbox or egress proof. Even positive
results always HOLD with acquisition/execution/transport/provenance/closure
flags false. Do not copy fixture hashes into the runtime plan.

Local Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_review_runtime_metadata.py -v`
10/10 test methods, including OCI and Docker fixtures, count/order, all
response positions, scope/time/bytes, HTTP/media/digest/child failures,
ambiguous platform, release/wheel mutations, duplicate JSON and no raw data
in output; positive fixture guards socket/DNS. Existing review_bundle 8/8,
Node 24.24.0 `node --test skogskoll/tests/customer*.test.mjs` 25/25.
No new workflow or selection change, Python tests opt-in. Actual browser
0/8, older 0/8; runtime plan and asset manifest unchanged.

Next: choose an explicitly permitted execution location for the already
approved scope, and separately review its exact transport implementation
and independent hard deadline/byte limits. No credentials, environment
proxy inheritance, redirect/retry, layer/wheel/config payload or fourth
request by default. Stop on first unexpected HTTP, authentication
challenge, schema, transport, or budget error. The validator alone cannot
guarantee these properties. Only after actual registry/release metadata
and independent provenance review consider bounded dependency metadata
follow-up and a separate acquisition decision; no browser execution
until all runtime, isolation, cost and owner execution gates pass.
F03/F1R, actual Auth/PostgREST, map/CRS, source rights, persistent inbox
and release unchanged; payment parked. No cloud, dispatch, install,
external artifact, credentials, cost or production changes.


## 2026-12-21 – Inert sequential metadata transport (V1-JOURNEY-BROWSER-05)

[#2058](https://github.com/dahlinrobert-lgtm/Skog/pull/2058) merged at
`64c43dfeaecb05ac0151654317c72574d493db37`; PR UI/source probe success.
Main observations at preparation: [["Skogskoll customer UI tests","completed","success"],["Skogskoll source probe","completed","success"]].
The previously approved exact metadata scope remains unchanged. This
increment does not invoke it.

Extend the existing pure validator with `review_prefix`: no next request
unless all available prior observations pass their respective checks.
Full `review` still requires exactly three responses. Index descriptor
size must fit the remaining budget before the child is planned; no PyPI
request until the exact child digest, size, schema, config and layers
have passed. An empty prefix derives only the tag candidate. Prefix
information is planning data, never authority.

New `metadata_transport_candidate.py` contains an injected-only sequential
collector and a single-exchange response-framing rehearsal. No executable
entry point, default exchange, DNS, HTTP connection factory, TLS context,
process, workflow or real clock is supplied. Request objects are immutable;
fixed GET only for exact MCR tag, validated SHA256 child path and exact
PyPI release. Connection factory receives only host, port 443 and proposed
socket timeout; exact Accept, identity encoding and close headers. No
redirect, retry, authentication, cookies or proxy implemented. Factory
must independently be reviewed/bound; its behavior cannot be inferred
from this protocol. At most three exchanges, first failure stops.
Response requires HTTP 200, unambiguous bounded headers, exact expected
media type, a single canonical positive Content-Length within remaining
2 MiB raw-body budget and exact child bytes, no transfer encoding,
nonidentity content encoding, redirects or authentication challenge.
Registry digest header required; short/long body rejected; connection
closed in finally. Strict framing may reject valid provider responses
(e.g. chunked or compressed) and remains HOLD rather than relax scope.

Injected nanosecond clock measures each completed exchange (max 30 s,
aggregate 120 s) and rejects reversal/overrun. This is NOT a hard
deadline: a blocking DNS/TLS/read or injected exchange cannot be
interrupted by this module. Header checks occur after header parsing;
HTTP stack may prebuffer bytes. Body count is NOT a total wire-byte
limit or proof of isolation. No actual TLS, system trust, peer, proxy,
process, socket cleanup, network accounting, publisher or runtime
provenance verified. Sanitized report always hold, no next endpoint in
output, no actual transport/acquisition/execution/hard-deadline/network
bytes authority.

Local Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_metadata_transport_candidate.py -v`
11/11 artificial tests (strict prefix stop, fail at each status,
nanosecond time, exact URL/GET, header pre-body rejects, framing,
close/error, sanitized no retry); 10/10 prior review, 8/8 bundle,
Node 24.24.0 `node --test skogskoll/tests/customer*.test.mjs` 25/25.
No socket/DNS in positive rehearsal. Tests opt-in; no CI route change.

Next: proposed previously selected disposable GitHub-hosted Ubuntu
24.04 path for a **metadata-only** worker, not a browser run. Stage
independent per-request child supervisor with hard monotonic deadline,
bounded IPC/output, fixed executable and script hashes, sterile env,
no secrets/token/proxy inheritance, system trust and peer/host validation,
kill/reap and no fallback. Independently validate true aggregate receipt
budget (headers/body/transport buffering as relevant to the approved
limit; if unverifiable HOLD) and actual host egress constraints; do not
infer from Content-Length or a socket timeout. Rehearse supervisor only
with artificial children before proposing exact runner/transport and
separate execution-location decision. No live GETs, registry payload,
package install, Chromium, dispatch, cost, cloud or production action
here. Previous approved scope is not expanded. Actual browser 0/8,
older 0/8; F03/F1R, Auth/PostgREST, map/CRS, source rights, persistent
inbox and release remain held; payment parked.


## 2026-12-21 – Direct-child watchdog rehearsal (V1-JOURNEY-BROWSER-06)

[#2060](https://github.com/dahlinrobert-lgtm/Skog/pull/2060) merged at
`f8000456d9e2d0c63a3577900b673f72dd541af4`; PR and main UI/source probe
successful. #2059 subsequently merged with only project-manager CI
changes; customer files unchanged. Previous approved metadata-only
scope remains unchanged and is not invoked here.

New `metadata_supervisor_rehearsal.py` / `test_metadata_supervisor_rehearsal.py`
run only a fixed SHA256-bound artificial Python program with an
allowlisted symbolic mode, no URL or executable/argv/env supplied by
the caller. Linux/POSIX only; current absolute Python interpreter
resolved, `-I -S -B`, no shell, stdin DEVNULL, closed inherited file
descriptors, cwd /, new session; environment exactly LANG/LC_ALL=C
(positive child independently checks names). Interpreter itself not
independently pinned/attested; no real runtime or TLS context supplied.
No network worker, CLI, automatic retry or fallback. The prior transport
candidate is not wired to this supervisor.

Parent monotonic deadline starts before launch, nonblocking separate
stdout/stderr pipes with selector, bounded read: 128-byte stdout budget
plus at most one overflow sentinel byte, any stderr stops with at most
one byte read. Exact positive fixture output and zero exit required;
closing both streams does not imply process exit. On deadline, overflow,
unexpected stderr or process error: kill live direct child if needed,
wait/reap up to one second and close pipes; cleanup failure separately
held. Raw output and exceptions never reported. Deadline is enforced
by parent for post-launch fixture, not a blocking Popen or OS scheduling
bound; cleanup may extend elapsed time. Only fixed direct child supported,
no descendant/process-tree or external resource isolation proof. The
read cap is in parent IPC, not OS pipe occupancy or network receive
budget. Fixture report always HOLD and hard-deadline/network/transport/
acquisition/execution flags false. This is not a real metadata
transport supervisor or execution authorization.

Local Linux Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_metadata_supervisor_rehearsal.py -v`
9/9 test methods, including actual success, sterile env, hang and
closed-pipe hang, flood, exact boundary, stderr, wrong/nonzero, invalid
scope/pin, synthetic spawn/cleanup failures. Repeat: 9/9 new, 11/11
transport, 10/10 metadata, 8/8 bundle, Node 24.24.0 `node --test skogskoll/tests/customer*.test.mjs`
25/25, syntax PASS. Additional local fixture observations: ok 22 ms,
200-ms deadline hang 202 ms/closed-pipe hang 201 ms, both killed/reaped;
flood 26 ms, 129 bytes read including sentinel, killed/reaped. Measurements
are local observations, not contractual runtime bounds. No workflow
or test selection change; Python opt-in.

Next: define a separately reviewed real worker/supervisor protocol and
immutable interpreter/script seal, strict IPC streaming envelope and
independent hard launch/whole-request/whole-session deadline including
cleanup. Rehearse accounting of all received bytes required by approved
scope (including framing and buffering as relevant), fixed TLS/trust,
peer/egress and no proxy/token, verified direct-child containment and
bounded kill/reap; no positive provider request until these and exact
execution location are reviewed. Previously selected disposable
GitHub Ubuntu 24.04 candidate only, no workflow or dispatch yet. If
network receipt budget or isolation cannot be guaranteed, HOLD.
No live GETs, installs, payloads, browser, cloud, cost or production
action. Actual browser 0/8, older 0/8, F03/F1R, Auth/PostgREST,
map/CRS, source rights, persistent inbox and release held; payment parked.


## 2026-12-21 – Integrated artificial metadata IPC chain (V1-JOURNEY-BROWSER-07)

[#2061](https://github.com/dahlinrobert-lgtm/Skog/pull/2061) merged at
`1cd8a7aa494b715a3d15dc90c7da85cb66008efa`; PR/main UI/source probe
successful. #2062/#2063 subsequently merged; new base, no overlapping
customer code, preserve central handover. Prior metadata-only scope
unchanged and not invoked here.

Extend the existing fixed Linux direct-child watchdog with a second
SHA256-bound **artificial** IPC fixture profile, never arbitrary program,
URL, executable, environment or shell. Only three fixed stages and
allowlisted fault modes; a 64-hex request binding is the only per-request
data supplied to the child. Static synthetic OCI index, manifest and
PyPI release bytes are embedded in the sealed source; no provider
contact. Existing watchdog API/tests unchanged. Fixture child lifecycle
success means exact exit/reap and bounded output, not proof of metadata.
IPC stdout cap 4096 bytes plus one overflow sentinel, stderr one byte;
raw successful frame returned internally only for parent validation, not
included in reports. Previous 128-byte watchdog profile unchanged.

`metadata_ipc_rehearsal.py` couples the existing sequential collector to
the fixed supervised child. Per-session random synthetic nonce plus
stage/method/exact URL/media/expected length/remaining raw-body budget/
timeout SHA256 binding. Four-byte big-endian payload length and canonical
ASCII JSON with exact fields, canonical base64 body and independent
SHA256; require stage and binding match, exact framing (no trailing or
truncated), strict decoded body bounds, valid reaped zero-exit child with
no stderr before frame acceptance. Child echoes the request binding:
not cryptographic authentication, trusted publisher or independent
proof of what it fetched. Full validator still checks metadata before
next request; first error stops, no retry. Observed synthetic per-child
1s and session 3s proposed limits, not the previously approved actual
network 30s/120s budget. Linux selector/kill/reap applies to direct child
after launch; Popen, OS scheduling, cleanup and wire bounds not hard
attested. HTTP response-framing candidate from #2060 remains separately
tested and is not exercised against actual HTTP or TLS here. Report
always HOLD; no actual transport, provenance, network, hard deadline
or acquisition/execution verification.

Local Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_metadata_ipc_rehearsal.py -v`
8/8 new tests (complete 3 real artificial children; binding faults at
each stage; wrong body, truncated/trailing frames; HTTP status fault
after frame; hang/flood/nonzero; session/request/stage mutation and
invalid scope). 9/9 old watchdog, 11/11 transport, 10/10 metadata,
8/8 bundle, Node 24.24.0 customer tests 25/25, syntax PASS. Additional
complete local replay: three valid reaped children, 759/910/735 IPC
bytes; reviewed responses 3, authorization all false. No actual
socket/DNS/browser request; positive fixture parent guarded in tests.
No CI route/selection changes; Python opt-in.

Next: independently seal real-worker interpreter/script, binding and
transport trust; review launch/whole-session/cleanup hard boundary and
actual receipt accounting (headers/body/transport buffering under
approved limit), process containment, system trust, peer/egress, sterile
environment. Stage no-provider negative checks before proposing exact
previously chosen disposable GitHub Ubuntu 24.04 metadata-only run.
Actual registry/metadata, provenance and dependency closure remain
HOLD; no browser until all runtime and owner gates pass.
Actual browser 0/8, older 0/8. No live GETs, installs, payloads, dispatch,
cloud/cost/production action. F03/F1R, Auth/PostgREST, map/CRS, source
rights, persistent inbox and release held; payment parked.


## 2026-12-21 – Source and local runtime byte seal (V1-JOURNEY-BROWSER-08)

[#2064](https://github.com/dahlinrobert-lgtm/Skog/pull/2064) merged at
`13b4f143c56b964b403762a8f6b8ffb0ae95a6d3`; PR UI/source probe success.
Main observations: [["Skogskoll source probe","completed","success"],["Skogskoll customer UI tests","completed","success"]].
Previous approved metadata-only scope unchanged and not invoked here.

New `metadata_runtime_seal.py` / `test_metadata_runtime_seal.py`: exact
four-file flat disposable stage of existing synthetic metadata IPC,
supervisor, transport and validator from #2064 main. Fixed commit,
filename, byte count, Git blob SHA-1 and independent SHA256 pins.
Descriptor-relative Linux no-follow and nonblocking file opens, regular
single-link types, bounded bytes and before/after fd/path identity;
exact allowlist, no directory traversal, final restat of all witnessed
files and stage. Fail closed on missing/extra/link/FIFO/mutation,
including an earlier file changed while reading a later file. This
is byte observation, not an atomic snapshot, trusted ancestors,
read-only mounting, TOCTOU-free launch or future immutability.
No worker launched by the reviewer.

Current Linux interpreter observation only: absolute resolved executable
must match `/proc/self/exe` identity before/after; bounded 64 MiB
regular-file SHA256, size, Python version, platform and architecture.
No executable path or raw bytes in output. External expected pin is
optional; missing = observed_unpinned, malformed = HOLD before source
read, mismatch = HOLD, exact match = byte_match yet still HOLD. Caller
pin comparison is not independent publisher proof; local self-observed
pin in tests only tests equality, not trust. No selected GitHub runner
identity, dynamic libraries, standard library/module provenance or
system trust verified. No process/network activation, no code handoff
to the existing worker; no actual production seal. All immutability,
runtime trust, dependency closure, hard deadline, network bytes,
transport and acquisition/execution flags remain false.

Local Python 3.12.16 Linux x86_64: independent exact disposable source
copy 4/4, 33,134 bytes, observed local Python executable 13,363,368 bytes
SHA256 ffa91f4fb142089dcfe1b2b874ce8641ef1a6f55c2505b8a81ca687ed7b8e796,
runtime observed_unpinned/HOLD. Local observation is not the GitHub
runner pin and must not be copied as such.
`python -B skogskoll/tests/browser/customer-journey/test_metadata_runtime_seal.py -v`
11/11 new (exact source/local process identity, pin equality/mismatch/
invalid, same-size mutation, scope, symlink/hardlink/FIFO, descriptor
and inter-file changes, sanitized errors). 8/8 IPC, 9/9 watchdog,
11/11 transport, 10/10 metadata, 8/8 bundle, Node 24.24.0
`node --test skogskoll/tests/customer*.test.mjs` 25/25, syntax PASS.
No workflow changes; Python opt-in.

Next: define a concrete metadata-only execution environment contract
and no-provider preflight for the previously selected disposable
GitHub Ubuntu 24.04 candidate. Obtain independently reviewed interpreter,
stdlib/linked-library/trust and worker pins; bind reviewed files to
actual launch (avoid TOCTOU), verify direct-child/process containment,
hard launch/session/cleanup and receive budget including framing/
buffering, sterile env, peer/egress policy. Current reviewer is a
building block, not activation. If these conditions cannot be verified,
HOLD; propose exact bounded metadata-only run separately to owner and
do not expand previously approved scope. No live GETs, installs, payload,
workflow/dispatch, Chromium, cloud/cost or production changes. Actual
browser 0/8, older 0/8. F03/F1R, actual Auth/PostgREST, map/CRS, source
rights, persistent inbox and release held; payment parked.


## 2026-12-21 – No-provider runner preflight (V1-JOURNEY-BROWSER-09)

[#2067](https://github.com/dahlinrobert-lgtm/Skog/pull/2067) merged at
`447a3c4c2a07b54f325ef7608fa4c612dab0af50`; PR/main UI/source probe
successful. Prior approved metadata-only scope unchanged and not invoked.

New standalone `metadata_runner_preflight.py` / tests: Linux candidate
Ubuntu 24.04 x86_64, Python 3.12 major/minor, isolated/no-site/no-bytecode/
ignore-env flags, unprivileged effective UID, NoNewPrivs, seccomp filter,
zero effective capabilities; presence only of fixed credential/proxy/
CA/Python/loader environment names (no values, no complete env census).
Read only four fixed local OS/proc files, strict bounded ASCII,
no-follow/nonblocking regular-file opens and bounded reads (16 KiB
os-release, 128 KiB per proc file, one overflow sentinel). Parse release,
process-status and IPv4/IPv6 route rows, publish only booleans and counts
of nonloopback rows; no address/interface/raw content in report. No
network access, DNS, subprocess, trust store, credentials or provider
client in preflight module. CLI no args, report always HOLD; exit 0 only
means emitted. Explicit no-provider observations not proof of actual
runner identity, egress denial, isolation or runtime integrity. Missing,
malformed or unsupported observation cannot enable execution. Even
synthetic all-indicators-match always requires independent evidence.

Local isolated invocation (`env -i LANG=C LC_ALL=C <local absolute Python> -I -S -B metadata_runner_preflight.py`):
complete observation, x86_64 and Python 3.12 match, flags/nonroot/
NoNewPrivs/seccomp/zero effective caps match, named env absent,
nonloopback route counts 0/0. Ubuntu 24.04 release match **false**:
local candidate indicators not met; no replacement candidate inferred.
Zero listed nonloopback routes does not prove network denial. Local
Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_metadata_runner_preflight.py -v`
12/12 new (including actual isolated CLI, forbidden argument, bounded
file read/nonregular, malformed/missing, environment presence and
address sanitization); 11/11 source/runtime, 8/8 IPC, 9/9 watchdog,
11/11 transport, 10/10 metadata, 8/8 bundle, Node 24.24.0
`node --test skogskoll/tests/customer*.test.mjs` 25/25, syntax PASS.
94/94 across targeted local suites. No workflow changes; Python opt-in.

### Proposed separate hosted no-provider observation — not yet executable

After merge and independently reviewed exact run configuration, owner
decision for **one** disposable GitHub-hosted Ubuntu 24.04 job, proposed
max 3 min overall incl checkout and cleanup, no retry/fallback/schedule;
read-only exact merged revision via GitHub checkout only, no unrelated
repository data or credentials exposed to probe, no provider endpoints,
package acquisition/install, services, browser or cloud permissions.
Only fixed reviewed preflight file (7,834 bytes, SHA256
5db70be49a6baf70531b1dd3621a29d7045be40348cee6659118bcacc530b90d)
and existing runtime-seal review if separately pinned/approved. Verify
source before invocation; choose and independently verify absolute
preinstalled interpreter and actual runner image; no PATH fallback.
Run sterile env with isolated flags; capture max 4 KiB sanitized report,
exact exit status, job/commit identity; no raw routes/environment/
credentials, uploads or durable storage. Whole job budget and platform
availability/cost not yet verified; no workflow/dispatch in this PR.
Default runner egress and privileges cannot be assumed safe: if
independent isolation evidence missing, retain HOLD; no policy bypass.
A successful hosted observation would provide actual environment facts,
not authorize provider contact. Review actual source/runtime/stdlib/
libs/trust pins and immutable launch, hard process/session/cleanup/
receive budget, peer/egress and separate exact metadata-only run approval
before any provider contact. Actual browser 0/8, older 0/8.
F03/F1R, actual Auth/PostgREST, map/CRS, source rights, persistent inbox
and release held; payment parked.


## 2026-12-21 – Manual hosted no-provider observation candidate (V1-JOURNEY-BROWSER-10)

[#2069](https://github.com/dahlinrobert-lgtm/Skog/pull/2069) merged at
`2e1a1e1ab70d73e4ba5f0d33650ae114d587dcb9`; PR/main UI/source probe success.
Owner approved exactly one bounded no-provider Ubuntu 24.04 observation
**after reviewed merge** (3-minute job including setup/cleanup, 4 KiB
sanitized report; no providers, installations, secrets, browser or retry).
This is not approval for the previous separate metadata GET scope or
for browser activation. No dispatch performed in this development step.

New manual-only `.github/workflows/v1-metadata-runner-no-provider.yml`:
single standard Ubuntu 24.04 job, timeout 3 min, job guard on exact
repository, main, workflow_dispatch, first run attempt and explicit
RUN-NO-PROVIDER-ONCE choice (default DO-NOT-RUN). No push/schedule/
pull_request trigger, actions/checkout, other external actions,
package installation, services, uploaded artifact, secret reference
or granted GITHUB_TOKEN permissions. Instead of checkout, exact
readable #2069 preflight bytes are embedded and checked for size and
SHA256 at runtime before the only observation; regression test compares
embedded bytes to standalone source. This intentional duplication avoids
checkout/retry and must be kept synchronized by explicit review.
No network call by observation; GitHub platform provisioning/logging
still occurs. Fixed preinstalled /usr/bin/python3.12 or stop, no fallback;
sterile child environment, -I -S -B, 20 s observation and 10 s report
validation timeouts, strict shell status and fixed-file cleanup trap.
No external interpreter/stdlib/image provenance is attested by these
checks. The 3 min GitHub job timeout is a platform control, not a hard
proof of wall-clock queue/cancellation/cleanup. Workflow guard disallows
rerun attempts; it does not prevent a separate new manual dispatch.
The operator must initiate no more than one dispatch after exact review.

Report read capped at 4097 bytes with overflow rejection; separate
strict ASCII JSON validator checks exact schema, unique keys, fixed
labels, types, allowed reasons/counts, consistency and all false gates.
Only compact validated HOLD JSON (max 4096 bytes including newline)
is emitted by the probe wrapper; malformed output/nonzero exits stop.
GitHub ordinary workflow logs may retain the source/command and the
sanitized report; no raw OS/proc data or route addresses published.
The hosted observation is not the metadata transport, runtime trust
verification, process containment or egress attestation.

Local Python 3.12.16: `python -B skogskoll/tests/browser/customer-journey/test_metadata_hosted_workflow.py -v`
6/6 new checks (manual-only gate, exact source pin, shell syntax/bounds,
HOLD report, mutations, malformed/duplicate/oversize rejection).
Existing Python suites 69/69; Node 24.24.0
`node --test skogskoll/tests/customer*.test.mjs` 25/25, total 100/100.
Local existing PyYAML 6.0.3 parsed exact YAML and rendered shell;
no packages installed. Fixed hosted interpreter path unavailable locally;
the full job has not been executed. Actual runner image/version/cost
and execution status remain unobserved, review before dispatch. Public
repository and standard runner selected, no paid runner requested.
No deployment, billing change, providers, browser or cloud action.

Next: after owner merge, verify exact workflow/source bytes on current
main, no unexpected trigger/inputs/permissions, actual repo visibility
and runner cost/scope, and single unused authorization. Stop at any
uncertainty; no retry/fallback. One authorized manual dispatch only,
review sanitized HOLD result and exact run/job/commit evidence; a green
job is not resource isolation/trust approval. No actual provider GET
until separate exact review of runtime, immutable launch, dependency
closure, containment, egress, receive and deadline controls. Actual
browser 0/8, older 0/8. F03/F1R, Auth/PostgREST, map/CRS, source rights,
persistent inbox and release held; payment parked.

Reconciled after #2071/#2072 at `c57bb0f9a46fb4faa505e976f0837d80914a4ce0`.
100/100 targeted local tests rerun; exact YAML render PASS. Review: 43
observed open PRs, 29 older overlaps only in central handover, no recent
observed overlap or missing known file list, authoritative census partial.
Owner requested continuation after #2071 merge; append-only handover.
No automatic merge or dispatch.

Reconciled after verified #2073 merge on `3052e38c9f9e7b72bff47c17bdec9d9d6cd5c41f`; prior candidate preserved. Fresh preflight REVIEW: 43 observed open PRs, 29 older overlaps only central handover, no recent overlap/missing known file list, authoritative census partial. No auto-merge or dispatch.


## 2026-12-21 – Hosted no-provider observation result (V1-JOURNEY-BROWSER-11)

#2074 merged `2abdc57c1e96ec4c50d4932d800c8e3ba7da35f3`; PR UI/source
probe runs 50863599653/50863599733 and main push 50863735081/50863735144
all successful. Owner manually dispatched the reviewed workflow.
Both observed dispatch records are associated with main revision
`3949c936c799f531a9a7f11e97378597f84ed89e` (#2075 merged).
Exact workflow blob `9a5ee7af9c4402f90ca2ec9d66f7ab1642163958` and
source blob `c9ede25bd190e3bb975cb7a11cbea074003377e8` match #2074.
[Run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50869188066)
conclusion skipped, observation job 157011252906 skipped; no actual
observation. Input choice not independently retrieved. 
[Run #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50869213545)
conclusion success; observation job 157011341344: setup, fixed local
indicators and completion all successful; zero artifacts observed.
Platform log labels runner 2.338.2, Ubuntu 24.04.5 LTS, image
20261129.29.1; these are reported labels, not trust attestations.
Log timestamps 18:27:00.5828014Z–18:27:01.6332891Z (about 1.05 s
visible log span, not full queue/cleanup/hard deadline). GitHub minimum
platform token metadata read appears in setup log despite permissions: {};
probe child sterile named-env checks do not prove all credentials absent.
No raw OS/proc data disclosed by observation; platform normal log metadata
exists. No explicit external data provider calls in the reviewed probe;
not an independent network-byte or egress attestation.

Single sanitized report extracted from successful job log, ASCII JSON
with reconstructed final LF: 834 bytes (within 4 KiB),
SHA256 `2f8916132dce0200ebf3b6807d5004447ee11a3dc11e9fbbfa91cef58af2b95e` of that reconstruction (not raw log archive).
Schema and HOLD status checked, all verification/authorization flags
false. Exact observations:

| Indicator | Result |
|---|---|
| Observation complete | true |
| Ubuntu 24.04, x86_64, Python major/minor 3.12 | true / true / true |
| Isolated flags, nonroot, effective capabilities zero | true / true / true |
| Fixed forbidden environment names absent | true |
| NoNewPrivs | false |
| Seccomp filter | false |
| Nonloopback route counts IPv4 / IPv6 | 5 / 3 |
| Candidate indicators match | false |
| Decision | HOLD: candidate_indicators_not_met |

The successful workflow is successful *measurement*, not a passed
isolation/activation gate. Actual standard hosted runner does not meet
the candidate controls as launched; listed route counts are indicators,
not proof of actual egress or of a network breach. No new dispatcher
attempt, retry or fallback; the approved one actual observation is
consumed. No provider acquisition, browser start, installation or cloud
change is authorized. Do not retry standard runner unchanged.

Next: offline design/review of an explicit disposable process/network
containment candidate (unprivileged, NoNewPrivs, seccomp, deny-by-default
egress, loopback-only browser test path; deny by default on unsupported
or indeterminate capability), separate from the provider metadata GET
path which would need an individually reviewed exact destination policy.
Assess fixed interpreter/dependency/image provenance, hard limits,
launch/cleanup and sanitized evidence. No weakening the required checks
or assuming route count proves isolation. No install or activation
through this design; any exact live test requires fresh owner decision
with actual runtime, cost and scope. Actual browser 0/8, older 0/8.
F03/F1R, Auth/PostgREST, map/CRS, source rights, persistent inbox and
release held; payment parked.

Publication preflight on `a28c6e2e96308243d5b8f268c1d95f721e5712e5`: REVIEW, 35 observed open PRs,
21 older overlaps only in central handover, no recent overlap or missing
known filename lists; authoritative completeness unavailable. Unique
append to current main; owner continuation, no auto-merge. Documentation
only, no new code tests (report parsed locally, fixed schema/status and
false gates checked), no workflow changes or further run.

Reconciled after verified #2077 merge on `261e857ab3c24148fe165f427b0abe18a360f750`;
fresh preflight REVIEW: 25 observed open PRs, 11 older overlaps only
central handover, no recent overlap or missing known list; completeness
unknown. Prior evidence preserved; no new run or auto-merge.

Reconciled after verified #2086 merge on `f823c4a4bb074495782c6563dac27f5e1552f3ff`;
fresh preflight REVIEW: 24 observed open PRs, 9 older overlaps only
central handover, no recent overlap or missing known list; completeness
unknown. Prior evidence preserved; no new run or auto-merge.
