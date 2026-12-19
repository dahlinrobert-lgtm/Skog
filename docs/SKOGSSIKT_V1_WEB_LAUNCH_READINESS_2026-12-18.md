# Skogssikt v1.0 – webb- och lanseringsinventering

Datum: 2026-12-18. Kontrollerad mot `main` `6855e66d50f06a795c96c1eb6e7c04d817962946`. Status: read-only inventering och föreslagen arbetsordning, inte lanseringsbeslut.

## Produktavgränsning

PR [#1671](https://github.com/dahlinrobert-lgtm/Skog/pull/1671) är mergad: responsiv webb först, avsedd kundadress https://skogssikt.se. Ägarens nya förslag är skog först, därefter jakt/vilt och älg, naturvård och sist trafik inklusive viltolyckor. [Releaseplanen](PRODUCT_RELEASE_ROADMAP.md) har redan den huvudsakliga ordningen. Renodla v1.0 till core + forest; andra kundmoduler ska inte blockera första releasen. Utveckling av insamling, referensdata, säkerhet och analys får fortsätta enligt befintlig teknisk prioritet P0–P3 när den stödjer kärnan.

Befintlig registerplacering för NVR-individuella olyckshändelser är wildlife/1.1, medan NVDB:s aggregerade viltolycksfrekvens är wildlife + traffic/1.3. Ägarens efterföljande beslut 2026-12-18: NVR-individuell olycksdata får ett eget framtida releasespår, med ännu ej beslutat versionsnummer eller modul. Den äldre NVR-registerplaceringen är en placeholder tills nytt beslut; ingen omklassning av källregistret nu. NVDB:s aggregerade trafikdata kvarstår separat. Behåll separata identiteter och historia. V1.4 analys och v1.5 myndighetsbeslut är tidigare hypoteser och inte avbeställda eller tidsatta.

## Verifierat nuläge och återstående acceptans

| Område | Kontrollerad evidens | Återstår |
|---|---|---|
| Kundwebb | [skogskoll/index.html](../skogskoll/index.html) innehåller Skogssikt-navigation, dag-för-dag-skal, Auth, bevaknings-CRUD, kartinitiering; [app-shell.css](../skogskoll/assets/css/app-shell.css) har brytpunkt 760 px och responsiva flödeskontroller; HTML har viewport. Separat Pages-kopia finns under docs/skogskoll/. | Verkliga mobil- och desktopprov (320/375/768/1440 px, keyboard, touch, overflow, formulär, kartlayout); kontrollera käll-/publiceringsparitet och separera test från kundrelease. Kodbevis är inte visuell verifiering. |
| CI | [Main push CI 50178624808](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50178624808), completed/success på kontrollerad SHA. [Workflow](../.github/workflows/skogskoll-customer-ui-tests.yml) kör Node 22 och skogskoll/tests/*.test.mjs. | Rålogg/testantal ej granskade här; CI är inte browser-/liveverifiering. |
| Auth/RLS | [Auth-runbook](SKOGSKOLL_SUPABASE_AUTH_SETUP.md) dokumenterar ägarens tidigare liveprov av signup, e-postbekräftelse, login, skapa/lista, uppdatering och namnvalidering. Historisk read-only inventering visar RLS och grants. | Session restore, fullbordad delete, två separata testkonton och nekad cross-owner SELECT/UPDATE/DELETE; autentiseringsinställningar, redirect/CORS, återställning och säker miljögräns. Ingen ny liveprobe i denna inventering. |
| Kundkarta | Leaflet-kod finns; runbook dokumenterar tidigare lyckat liveprov av cirkel efter #843. | Polygon/multipolygon, borttagningssynk, fel/nätverksbortfall och mobiltest; kartunderlagets produktionsvillkor/kapacitet; kart-/flödesparitet för verkliga händelser. |
| Skogskällor | sources.yml anger avverkningsanmälningar forest/1.0 required och kundvisning pending_product_layer_check; Samråd forest/1.0 optional och pending_layer_check. | Verifiera exakt produkt/lager, rättigheter, fullständighet, jämförbarhet, datakedja från befintlig auktoritativ snapshot till kundläsmodell; bevara tyst baslinje och fail-closed. |
| Kundfeed | HTML visar uttryckligen frånkopplat läge utan verifierade snapshots, lokala tester är syntetiska. [Change-feed-kontraktet](SKOGSKOLL_CHANGE_FEED_CONTRACT.md) och [produktåtkomstmodellen](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md) är befintliga byggstenar. | Server-side owner-/rättighetsfilter, historisk geometri/tid, snapshotproveniens, verifierad verklig matchning och kontrollerad kundvisning. Ingen ny parallell collector eller historik. |
| Referensdata/fastigheter | Befintlig manuell cirkel/polygonreserv och separata privata fastighets- och ortnamnsspår; produktionsintegrering ej bevisad av denna inventering. | Fortsätt separata säkerhets-/rättighetsgrindar; fastighetssökning är önskad funktion men inte en förutsättning för första tekniska pilot. |
| Avisering och kommersiell drift | Lokala preferenser visar att inget skickas i testläge; produktåtkomstmodell är föreslagen, inte verifierad runtime entitlement. | Opt-in, outbox, idempotens, retry, avregistrering, transaktionell SMTP, integritetstexter, support, övervakning och backup/restore. Betalning/pris är separat beslut. |
| Domän och hosting | #1671 beslutar skogssikt.se som mål. Äldre [#566](https://github.com/dahlinrobert-lgtm/Skog/issues/566) använder skogsspan.se och Pages-kandidat; det tidigare domännamnet är inte aktuellt mål. Pages settings API nekades av connectorn; ingen aktuell domän-, DNS- eller TLS-kontroll. | Ägaren bekräftar registrarkontroll av rätt domän; inventera DNS read-only, verifiera produktionshosting, certifikat, canonical URL, Auth redirect/CORS och privata resurser. Ändra inte MX, DNS, repo visibility eller publicering automatiskt. |

## Hostingalternativ (ingen ny resurs)

- GitHub som kod/PR/CI behålls. Pages finns som dokumenterad prototypväg. GitHubs [Pages usage limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) utesluter användning för drift av kommersiell SaaS/onlineföretag och avråder från känsliga transaktioner. Därför inte rekommenderad drift för betalande kundapp eller inloggning; använd lokal/offline fixture för nästa browsertest, inga riktiga lösenord där.
- Azure Static Web Apps som första produktionshostingkandidat: [översikt](https://learn.microsoft.com/en-us/azure/static-web-apps/overview/), [egna domäner](https://learn.microsoft.com/en-us/azure/static-web-apps/custom-domain). Statiska tillgångar, GitHub-integration, preview, eget domännamn och TLS stöds. Utred endast isolerad kundfrontend, behåll Supabase/PostGIS och dess Auth som befintlig komponent; byt inte identitetsmodell. Automatisk deploy från PR/push måste uttryckligen konfigureras efter separat godkännande.
- Alternativ att jämföra: separat statisk hosting hos annan kommersiellt lämplig leverantör eller Azure App Service om serverbehov motiverar det. Bedöm kostnad, EU/EES/dataflöden, loggning, CDN, tillgänglighet, CSP/headers, hemligheter, deploy/rollback, Auth/CORS samt gräns mellan publikt marknadsinnehåll och kundapp. Inga priser, resurskvoter eller behörigheter påstås verifierade.
- Produktionsartefakt ska endast innehålla uttryckligt tillåtna kundfiler – inte hela docs/, interna analysvyer, källarkiv eller testhemligheter. Ingen registrering eller livekontakt med datakälla behövs för fixture-test. Kontrollera publika befintliga repo-/Pages-artefakter och historik separat; robots.txt utgör inte åtkomstskydd.

## Prioriterad arbetsordning

1. **Nästa konkreta implementation (offline):** återanvänd befintlig HTML/CSS och kund-UI-tester; isolerad browserfixture utan nätverksanrop till Supabase, karttile-CDN eller livekällor. Kontrollera flöde, karta (stub), bevakningsform och navigation vid angivna viewportbredder. Verifiera inga oavsiktliga anrop, horisontell overflow eller interna navigationer; syntetiska poster tydligt testläge. Planera eventuell packagerings-allowlist utan att ändra aktuell Pages. Granska resultat innan designombyggnad. Om browsermotor/dependency krävs, granska versioner och installation separat.
2. Slutför testmiljö/owner-isolation enligt runbook, först efter separat live-testgodkännande och på en lämplig testorigin; två testkonton med syntetiska områden, inga riktiga kunduppgifter.
3. Reconcile befintligt avverkningsarkiv/manifest till snapshot-envelope och feed-läsmodell. Källrättigheter, jämförbarhet, servergrindar, tyst baseline och inga falska borttagningar.
4. Integrera verklig kundfeed och kart-/historiksynk endast efter godkända käll- och runtimegrindar; behåll manuell geometri, utvärdera privat fastighetssökning separat.
5. Besluta hosting efter kostnad/region-/säkerhetsgranskning och verifierad domänkontroll; först därefter separat godkända testresurser, TLS, redirects, SMTP och preview/release/rollback. Aviseringar, support och eventuell betalning först efter relevanta grindar.
6. Verifiera komplett releasechecklista och genomför separat ägarbeslut om extern pilot och lansering. Inga jakt-/natur-/trafikmoduler som obligatoriska v1.0-gates.

Ingen kod, infrastruktur, källstatus, rättigheter, abonnemang, DNS, produktionspublicering eller användarkonto ändrat av inventeringen. Ingen ny browserkörning eller live-test utförd.


## Uppföljning efter #1674 (2026-12-18)

Se [offline-browserfixture](SKOGSSIKT_OFFLINE_BROWSER_FIXTURE_2026-12-18.md). Main-CI 50180444220 success; ny syntetisk testkod finns på separat PR. Browsermotor saknas i lokal miljö; 0/8 skärmkombinationer exekverade. Käll- och Pages-kopia skiljer sig i Auth-validering och körs separat när browserförutsättningen är löst. Ingen drift- eller produktionskod ändrad.

## Uppdaterad föreslagen acceptansplan efter #1787 (2026-12-18)

Skilj delspåret säker webbläsarverifiering från produktens hela lansering. Detta är en planeringsuppdelning, inte färdigprocent, leveransdatum eller utökat mandat.

| Kvarvarande huvudgrind | Kontrollerad status / nästa bevis |
|---|---|
| 1. Verifieringsmiljö och webbläsarleveranskedja | GPG 14/14, R3 4/4, owner Windows 9/10 + separat junction 5/5; syntetiska trust/ABI/C-harness 122/122 lokalt efter A7. SDK, säker aktuell runtime, oberoende proveniens, metadata och exakt browserkandidat återstår; se [F1R-runbook](SKOGSSIKT_WINDOWS_VERIFIER_ACQUISITION_20261218.md). Ingen real trust eller hämtning godkänd. |
| 2. Responsiv kundwebb | 0/8 verkliga browserfall, syntetisk fixture och boundary tests finns. Validera 4 bredder × 2 HTML-kopior, publiceringsparitet och tillgänglighet. |
| 3. Auth, RLS och kundkarta | Historiska avgränsade liveprov finns; separat godkänd testorigin, session restore/delete, tvåkontosnekanden, polygon/mobil och återställning återstår att verifiera. |
| 4. Skogssnapshot till kundfeed | Auktoritativ källa och fullständig käll-/rättighets-/snapshot-/matchningskedja med tyst baslinje, serverfiltrering och kart-/flödesparitet kräver evidens. Ingen ny parallell collector. |
| 5. Drift, domän och kundskydd | Besluta hosting/kostnad/region, verifiera skogssikt.se DNS/TLS, säker produktionsartefakt, övervakning/backup/restore, integritet/support; avisering och betalning om de ingår i vald pilot. Separata ägarbeslut före resurs-/DNS-/driftändringar. |
| 6. Extern pilot och lanseringsbeslut | Checklista, avgränsad acceptans och ägarens uttryckliga beslut; inget automatiskt go-live. |

Alla sex slutgrindar har ännu återstående bevis, även om delimplementationer och tidigare begränsade pilotprov finns. Ingen försvarbar total procent eller kalenderuppskattning förrän scope, beroenden, resurser och liveacceptans är verifierade. Grupperingen är inte en sekventiell tidsplan: skogsdata-, rättighets- eller UX-arbete kan fortsätta parallellt där befintligt mandat medger. V1 är core/forest/web-first på skogssikt.se; jakt/vilt, naturvård, trafik och separat NVR-release är inte obligatoriska v1.0-gates. Fastighetssökning önskad men separat enligt tidigare beslut. Inga nya käll- eller driftändringar.


## 2026-12-19 – sammanfogad syntetisk kundresa (Node, ej browser)

Efter mergad [#1859](https://github.com/dahlinrobert-lgtm/Skog/pull/1859) och ägarens val av nästa arbetsområde: verifiera en avgränsad kundresa med befintliga kontrakt utan ny klient, collector eller databas. [Syntetisk integrationstest](../skogskoll/tests/synthetic-customer-journey.test.mjs) använder befintlig in-memory Auth/CRUD-fixture, verkligt klient-repository, snapshot-envelope-adapter, change-feed-kontrakt och lokal geometrisk matchpreview. Syntetisk källa `synthetic:harvest-notifications`, .invalid-endpoint och fixture-only rättighetsreferens – inga verkliga käll-/kunddata och ingen verklig rättighetsklarering. Ingen browser kördes; 0/8 browserfall ändras inte.

| Led i kundresan | Offlinebevis | Återstående verkligt bevis |
|---|---|---|
| Inloggning och bevakningsområde | Stub-login, två områden, skapa/lista/ändra/ta bort och nekad listning efter logout via verkligt repository | Browser, session restore, tvåkontos-RLS, paus/återaktivering och återhämtning i separat godkänd testmiljö |
| Första insamling och nästa dag | Adapter med avstämda syntetiska counts, tyst första baslinje, två nära händelser och en avlägsen; partiell mellanleverans ger inget och ersätter inte avsiktligt bibehållen baslinje i fixturen | Auktoritativ planned-harvest-manifestkedja, faktisk fullständighet och beständig baslinje |
| Rättigheter och jämförbarhet | Båda snapshoträttigheter krävs; tom/saknad/ändrad jämförelsemetadata blockerar; inga frånvarohändelser | Verkligt produkt-/lagerbeslut, serverkontroll, persisted canonical identity och oberoende datavalidering |
| Kundflöde, karta och historik | Test-only join från event till syntetisk punkt, lokal matchpreview, stabil source-id/content-hash och tids-/snapshotproveniens; långt utanför och oförändrat objekt visas inte som matchande nya händelser | Ingen verklig feed-läsmodell, kart-/historikrendering, owner isolation eller persistent event-id är bevisad |
| Aviseringar | Ingen avisering eller extern tjänst används | Opt-in, outbox, idempotens, retry, avregistrering och leverans före aktivering |

**Observerad regression:** före ändring passerade tre av fyra nya testmetoder, men adapterproducerade envelopes med olika endpoint/query klassades som jämförbara. Befintligt `change-feed-contract` skärpt: om `comparability_key`, `endpoint` eller `query_definition` finns på någon sida krävs giltiga och identiska värden på båda. Gamla envelopes utan alla dessa fält bibehåller tidigare kontrakt; okänd historisk jämförbarhet blir inte bevisad. Lokalt 35/35 riktade Node-tester passerade efter korrigering, varav 4 nya. Hosted full UI-CI återstår. Ingen ny testdependency eller workflowändring; befintlig Node-glob fångar testet.

Nästa: efter CI/merge granska vilken del av befintligt auktoritativt planned-harvest-manifest som kan mappas till envelope i helt syntetiskt/offline adapterprov, med exakta produkt-/scope-/identity-pins och rättighet HOLD. Browser/F1R och verklig tvåkontos-RLS kvarstår enligt separata godkännandegrindar. Ingen livekörning, ny åtkomst, Azure, kostnad, kundfeed eller notifiering.


## 2026-12-19 – Kundresans verifieringsstatus: nationellt arkiv till envelope

[#1861](https://github.com/dahlinrobert-lgtm/Skog/pull/1861) mergad `8dacd7b1367ee299062657107186ff475064731a`; efter dokumentkonfliktlösning är [UI-CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50515547829) och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50515547831) completed/success. Kundresans återstående verifiering prioriteras inom arbetsplanen; inga andra spår omprioriteras.

[Offline-kandidat](../skogskoll/src/national-archive-envelope-adapter.mjs) binder manifest, befintlig restore_state-rapport och snapshot-specifik historisk proveniens. 10 nya testmetoder, totalt 35/35 riktade Node-tester lokalt inklusive befintliga envelope/feed-tester. Positiv syntetisk teknisk jämförbarhet; inkomplett/okänd/saknad evidens och versionsbyte stoppas. Rights HOLD även för tekniskt komplett par; verkliga feed-kontraktet ger inga kundhändelser. Befintligt manifest `20261202T180727Z`, 133809 poster, kontrollerades lokalt som metadata utan restore-rapport; korrekt HOLD (matching_read_only_restore_required); ingen payload lästes eller återställdes. Manifestet innehåller inte full historisk endpoint/query/identity-version; dagens källkod är inte sådan attest. Historisk read-only restore är separat tidigare evidens, inte en ny körning här. Se [kontrakt](SKOGSKOLL_CHANGE_FEED_CONTRACT.md).

Nästa: avstäm exakt historisk producer-revision och återställningsrapport för daterad arkivhead, rekonstruera/pinna query/schema/identity endast om belägg finns; verifiera därefter offline normalisering av stabila record-ID/content-hash och datumsemantik med syntetiska records. Ingen kundrättighet ändras; beständig baslinje, serverfiltrering, browser 0/8, verklig tvåkontos-RLS, kart-/historiksynk och aviseringar kvarstår. Ingen live/Azure/kostnad eller ny datainsamling.


## 2026-12-19 – Historisk källproveniens och strikt record-normalisering

[#1864](https://github.com/dahlinrobert-lgtm/Skog/pull/1864) mergad `cf6f74abfea6f96ea4cc3df02b77f0b467ce8287`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50528926052) och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50528926055) success på löst head. [Historisk logg-/manifestavstämning](NATIONAL_ARCHIVE_OFFLINE_RESTORE.md) ger verifierbar producerrevision och matchande restore-rapport. Lokalt metadata-only envelope för 133809 poster från 2 dec tekniskt komplett, rights HOLD, ingen ny payloadhämtning. Ny [offline record-normaliseringskandidat](../scripts/national_archive_record_normalizer.py) med 10/10 syntetiska lokala testmetoder, återanvänder Python-producer-hash, avvisar oklara/dubbla ID och innehållsmismatch; source-datum null. Ingen faktisk recordcensus, geometri-/CRS-topologi, stabil extern identitet, datumsemantik eller rättighet att visa kunddata verifierad. Nästa: syntetisk records-to-envelope/feed-kedja med explicit normaliseringsversion/receipt, därefter avgränsad offline census vid separat scope; server/beständig baslinje, tvåkontos-RLS, browser 0/8, verklig feed och aviseringar kvarstår. Ingen live/Azure/kostnad eller nya rättigheter. Nya Python-tester körda lokalt; befintlig workflow ej utökad.


## 2026-12-19 – Syntetisk records-to-envelope/feed-bindning

[#1867](https://github.com/dahlinrobert-lgtm/Skog/pull/1867) mergad `85cdc318607f8455bc25186949813b9191b4e454`; [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50529708168) och [snapshot storage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50529708203) success på löst head. Ny Node-only offline-bindning `skogskoll/src/national-archive-record-binding.mjs` med Python-normaliseringsreceipt från `scripts/national_archive_record_normalizer.py`. Exakt snapshot/time/state-hash/count/version, strikt sorterade unika positiva kanoniska numeriska ID, SHA-256 och null-datum; row-digest omräknas med Python-kompatibel canonical JSON för den begränsade ASCII-radstrukturen. Kandidatversionerna binds till schema/identity och befintlig comparability key räknas om. Fel avvisar hela resultatet; båda sidor binds innan befintligt feed-kontrakt anropas. Receipt är trusted input; digest är konsistenskontroll, inte signatur/autentisering eller Node-verifiering av råpayload. Verklig Python-normalisering via subprocess enbart på syntetiska fixtures; 41/41 riktade Node-tester (6 nya), 10/10 Python-regressioner lokalt. Positiv feed-test använder uttryckligen syntetiska testkopior med godkänd rättighetsstatus; första baslinjen tyst, ny/ändrad/saknad klassificeras utan falsk borttagning. Ordinarie bound feed alltid rights HOLD (not_assessed/null), även om caller skickar approved. Ingen browser/runtime wiring, workflowändring, persistens, ny datainsamling eller live/Azure/kostnad.

Nästa: avgränsa offline recordcensus (ID/format/duplikat, geometri/CRS/topologi, datumsemantik) och definiera fail-closed evidens/testfixture innan separat godkänt scope för faktiskt arkiv. Verklig recordcensus, andra jämförbara snapshot, rättigheter, beständig baslinje/serverfilter, verklig tvåkontos-RLS, browser 0/8, kart-/historiksynk och aviseringar kvarstår.
