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
