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
