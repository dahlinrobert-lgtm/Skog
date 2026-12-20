# Skogssikt v1 – testmiljö för verklig Auth och kundens läs-API

Datum 2026-12-20. Förslag, **HOLD**. Granskad GitHub-revision:
`2e6948829cc4aaa34c4a7482464a2176069581dd` (merge av #1998).
Ingen miljö, hemlighet, identitet, migration eller testdispatch godkänns av dokumentet.

## 1. Vad vi vet och miljöval

- [#1998](https://github.com/dahlinrobert-lgtm/Skog/pull/1998), [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652509881),
  [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652509887) och
  [DB CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50652509938)
  success på PR-head. [Multi-session #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651798489)
  verifierade verklig PostgreSQL/konkurrens i disponibel fixture. Det var inte Supabase Auth.
  HTTP-fixturen använder verkliga syntetiska Ed25519-signaturer men inte GoTrue/PostgREST.
- Historisk [Auth-runbook](SKOGSKOLL_SUPABASE_AUTH_SETUP.md) och AI_HANDOVER
  dokumenterar `skogskoll-test` (historisk projektref `jdfekakdxmltaccslrkp`)
  med verkliga testkonton/bevakningar, tidigare syntetiska worker-rader och privat reference-data.
  Ägarens tidigare login/skapa/lista/update/cirkelkarta är begränsad historisk evidens.
  Inga aktuella projekt-, deploy-, kostnads-, region-, data- eller behörighetsuppgifter har hämtats nu.
  Projektet är alltså **inte** en bevisat tom/disponibel körmiljö.
- [Schema](../skogskoll/db/schema.sql) och [006](../skogskoll/db/migrations/006_explicit_api_grants.sql)
  bevarar owner-RLS och explicit grants; worker service-role läser poll_runs/scan_sessions
  och utför avgränsade RPC. Inget produktionsklart feed-RPC finns.
  [Mapping](SKOGSSIKT_V1_FEED_PERSISTENCE_API_MAPPING_2026-12-19.md) gäller fortsatt.

**Rekommendation:** A = en begränsad read-only inventering av historiska
`skogskoll-test` för återanvändbar Auth/RLS-evidens och riskbedömning. B = för
nya feed-/revocation-prov välj i första hand en ny, disponibel lokal Supabase-stack
med riktiga Auth- och PostgREST-komponenter, endast artificiella konton/records.
Skapa inte om eller nollställ det hostade testprojektet. En ny hostad testresurs
är alternativ endast efter separat kostnads-/region-/dataflödes-/behörighetsbeslut.
Inget som importerar verkliga rader, befintliga testkundidentiteter eller bucket.
Varken Supabase CLI, Docker eller psql/postgres är tillgängliga i den kontrollerade
lokala exekveringsmiljön; inga installationer utförda.

## 2. A – exakt kataloginventering, föreslagen ägargodkännandegrind

En körning av [auth-test-catalog-preflight.sql](../skogskoll/db/diagnostics/auth-test-catalog-preflight.sql)
mot exakt historisk projektref efter ny ägarbekräftelse av aktuell identitet och
miljö i Supabase Dashboard / redan godkänd connector. SQL själv kan inte attestera
att servern är rätt Supabase-projekt. Ingen discovery eller fallback mot annan ref.
Första steg efter CI: ägaren godkänner **en SELECT-baserad katalogkontroll**;
ingen konto-, sessions-, observation-, bevaknings-, storage- eller annan datarad läses.
Queryns read-only-transaktion innehåller en rapport-SELECT och rollback,
lokal statement timeout 10 s, lock timeout 2 s, pg_catalog search path.
Förslag för klienttimeout/max väntan 30 s, max 32 KiB rapport, ett försök,
ingen retry. Serverns statement timeout är inte en hård end-to-end wiregräns;
SQL Editor behöver manuell stoppgräns och ingen rå loggexport.

Rapport: tre fasta roller (present, superuser/bypassrls, medlemskap i service_role),
nio fasta relationer (existens, typ, RLS-flaggor, policyantal, effektiv CRUD/övriga
table grants och kolumnprivilegier per roll), åtta exakta namngivna worker-RPC-signaturer
(existens, SECURITY DEFINER och EXECUTE per roll), endast katalogexistens/kolumnnamnskontroll
av auth.sessions (id/user_id), read-only-flagga. Returnerar inga OID:n, users, e-post,
sessions-ID, tokens, SQL-definitioner eller rådata. Saknad relation/roll = null/false,
inte bevisad deny. Status alltid HOLD. Queryn verifierar inte policysemantik,
samtliga privilegier/memberships, alla funktioner/overloads, exposed schemas, views,
sessioners livslängd, PostgREST-schema-cache, default ACL eller faktiska anrop.

Ordinarie disponibel DB-CI får exekvera exakt detta script och kontrollera fast
rapportkontrakt mot befintlig fixture med [CI-checkern](../skogskoll/db/tests/check-auth-test-catalog-fixture.py).
Den minimala auth.uid/GUC-fixturen saknar auth.sessions avsiktligt. CI är
inte ett test av liveprojektet. Lokalt endast statisk granskning/Python-kompilering,
hosted SQL-verifiering återstår. Ingen inventering har körts i skogskoll-test.

Separat efter A: vid behov godkänd read-only dashboardgranskning av rätt projektref,
plan/region, Auth email/anonymous policy, JWT-algoritm/issuer/audience/livslängd,
redirect/testorigin, Data API exposed schemas och default grants, befintliga
deploy-routes – inga appdata, användarlistor, hemlighetsvärden eller ändringar.
Rapportera saknat/otillgängligt som okänt. A visar inte att projektet kan användas
för feedprov och innebär inte tillstånd att göra denna bredare kontroll.

## 3. B – disponibel faktisk Auth + PostgREST + feed

Föreslagen körning efter separat plan-/resursbeslut:
- Lokal isolerad stack på granskad testhost eller disponibel GitHub-runner;
  exakt CLI/komponentversioner, gateway/auth/API/DB/SDK-image-digests och
  releasebundle i separat manifest. Granska registry/leveranskedja och host fit;
  inget obestämt latest eller automatiskt download/install. CLI v3 har ändrat
  beteende och self-host defaults har ändrats; separat verifikation av versionen.
- Unik testnamespace, endast privat container-network/loopback vid behov,
  aldrig publik port, inget ärvt Supabase URL/key/CLI login/link, inga production
  secrets, inga externa e-postutskick, ingen DNS/CDN/extern källa under körning.
  Fast resource/time/egress/loggräns, förhandsgodkänt image-pull-scope och
  körplats, separat ägarbeslut. Säker cleanup för endast testinstansens ägda
  resurser, före/efter-census; utebliven cleanup = HOLD/ingen retry.
- Två artificiella konton A/B skapade via verklig Auth i isolerad realm, egna
  områden (radius/polygon) och en minimal syntetisk release med två relevanta
  och en avlägsen händelse, tyst baseline. Exakt schema-/migrations- och feedkandidat-
  revision, syntetiska produkt-/scope-/rights-revisioner, inget verkligt käll- eller
  kundunderlag. Inga permanenta ändringar av skogskoll-test.
- Auth-issued JWT med exakt issuer/audience/alg/keyset och verifierad sub/session_id,
  kort avgränsad expiry; aldrig användarvalda claims eller user_metadata som
  rättighet. Sessionstatus och aktuella rättigheter/area revision kontrolleras
  per list/detail. Logout revokerar refresh-token, redan utfärdad access-token
  kan vara giltig till expiry: testa gammal token separat och kräv egen
  servergrind för aktuell session vid skyddad feed. En existerande auth.sessions-rad
  är inte ensam bevis för timeout/aktivitet. Ingen klientläsning av auth.sessions.
- Kundväg endast publishable key + verklig användar-JWT; inte service_role
  eller workeradapter. Förslag: smal API-yta med explicit grants, egna
  test-only interna tabeller/schema ej exponerade, invoker som normalfall,
  ingen ny SECURITY DEFINER som genväg. Om intern läsning kräver privilegierad
  helper, separat design/review med minimal owner, explicit auth.uid/scope/check,
  fast search_path och deny PUBLIC/anon; direkt RPC får inte kringgå session-/
  rightsgrind. Ingen kundexponerad raw table eller view som bypassar RLS.
  Implementationsval efter faktisk auth-stack-konfig och separat godkännande.
- List/detail på exakt pinnad release: återanvänd mappingens event-ID,
  cursor/version, owner/rättigheter, map/history/feed-projektion; 200/400/401/404/
  409/503, no-store. Kasta hela svaret vid okänd/stale dependency. Inget
  godkännande för nuvarande historisk feed-persistens/classifier i produktion.

### Obligatorisk observerad acceptans

| ID | Fall | Krav |
|---|---|---|
| A01 | A och B normal Auth samt sessionsrestore | Två separat verifierade sub/sessioner; korrekt egen scope efter restore |
| A02 | Anon, expired, manipulerad/fel issuer eller audience | Avvisas; inga data eller intern diagnostik |
| A03 | Logout A och användning av gammal access-/refresh-token | Refresh/återinloggningsbeteende observerat; skyddad feed nekas omedelbart efter observerad sessionrevocation; B opåverkad |
| A04 | A:s/B:s egna bevaknings-CRUD, cross-owner SELECT/UPDATE/DELETE/INSERT och owner byte | Egna operationer lyckas; främmande värden aldrig synliga eller förändrade; postcondition även om 0 rader/status 2xx |
| F01 | Kundfeed/list/detail och direkt RPC | Samma scope/event-ID för kartan, historiken och flödet; ingen bypass via direkt endpoint |
| F02 | Främmande område/detail, anon, raw tables, worker RPC, service-role i klient | Ingen exponering; inga interna rader, ingen hemlighet i klient/logg |
| F03 | Cursor replay/scope/expiry och ny release | Oförändrad page idempotent, ingen dublett, stale/foreign nekas |
| F04 | Aktuell rättighet revokeras eller område avaktiveras | Efter observerad commit nekad gammal page/detail, annan ägare opåverkad när det gäller område; events bevaras |
| F05 | Backend/revision/session-lookup fail eller okänd status | Unavailable/deny, aldrig cache eller falsk tom success; no-store |
| C01 | Slutkontroll | Inga nya hostade resurser/ändringar; bekräftad avslutning och städning av exakt ägd disponibel miljö |

Positivt svar måste innehålla avsedda syntetiska fixture-ID:n; negativt prov
måste visa frånvaro och vid write avstämd oförändrad state, inte bara HTTP-status.
Spara endast test-ID/status, versions-/revisioner, aggregerade counts, kodade
felkategorier och cleanup-resultat, aldrig access-/refresh-token, e-post, privata
ID/koordinater eller rå respons. Bokför faktisk körning separat från testdesign.
Noll av dessa livefall är verifierade nu. Browseracceptans 0/8 kvarstår som egen
grind. Inte full produktionsklassifierare, nationell CRS/topologi eller datarättigheter.

## 4. Dokumentär grund (kontrollerad 2026-12-20)

- [Local Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started)
  och [CLI v3 ändring](https://supabase.com/changelog/supabase-cli-v3).
- [Data API-gräns och grants](https://supabase.com/docs/guides/api/securing-your-api),
  [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).
  Default grants förändras för nya objekt; anta inte att gammal eller ny miljö är likadan.
- [Sessions](https://supabase.com/docs/guides/auth/sessions) och
  [sign-out](https://supabase.com/docs/guides/auth/signout).
- [Officiell changelog](https://supabase.com/changelog.md): uppmärksamma CLI v3,
  ändrad self-host gateway/issuer-konfiguration och Data API:s exposure-gräns.
  Inga versioner av faktisk stack är verifierade eller utvalda här.

Beslutspunkt A: separat godkännande av exakt en katalogkontroll efter grön CI.
Beslutspunkt B: därefter separat ägarval av körplats/isolering, versionspinnad
bundle, exakta testkonton och kostnads-/rehearsal-scope. Inget automatiskt gå-vidare.

## 2026-12-20 – V1 Auth fas A: projektidentitet verifierad, stopp INACTIVE före SQL (HOLD)

[#2008](https://github.com/dahlinrobert-lgtm/Skog/pull/2008) mergad `876ab815e4384cff9dd636a699c6479a2a997b7b`. [DB CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653931816/job/156301457956) success med exakt loggmarker `PASS: fixed catalog-only report on disposable fixture; actual Auth not present, HOLD`; [main DB CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50655715977), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50655715887) och [source probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50655715911) success. SQL blob `fc8ac016b23c6a0c9663b6f96ec20b8b53f73dfc` oförändrad på main. Robert gav separerat godkännande för verifiering av exakt historisk projektidentitet + en SQL-katalogkontroll via befintlig integration. Ett Supabase get_project för den redan dokumenterade ref returnerade exakt matchande id/ref och namn `skogskoll-test`, status **INACTIVE**. Identiteten verifierad men projektet inte redo för SQL enligt connector-kontraktet; orsak till status (t.ex. paus) eller kostnad ej verifierad.

Fail-closed stopp före SQL: 1 metadata-GET, 0 SQL-anrop, ingen rapport från databas, inga app-/Auth-/storage-rader eller tokens lästa. Ingen reaktivering/wake, ny resurs, discovery, retry, konfiguration eller dataändring. Godkänd preflight avslutad vid stoppet; ingen automatisk uppföljning. Faktiska grants/RLS/sessioncatalog i hostat projekt fortsatt okända i denna kontroll. Tidigare begränsade bevis kvarstår historiskt; inget nollresultat eller påstådd live-PASS.

Nästa ägarbeslut: rekommenderat lämna befintligt testprojekt orört och förbered offline pin-/host-fit-design för ny lokal disponibel Auth/PostgREST-stack enligt [testmiljöplan](SKOGSSIKT_V1_AUTH_TEST_ENVIRONMENT_PLAN_2026-12-20.md) (inga installations-/provisionerings-/köråtgärder utan separat godkännande). Alternativt ägarstyrd granskning av reaktiveringens villkor/kostnad och separat beslut före eventuell reaktivering och ny read-only-kontroll. Customer release HOLD; SOURCE_STATUS/DATA_OVERVIEW oförändrade.


## 2026-12-20 – B1 lokal förberedelse vald (HOLD)

Robert har valt B, endast offline förberedelse utan installation/resursändring. Se [lokal stackkandidat och host-fit](SKOGSSIKT_V1_LOCAL_AUTH_STACK_PREPARATION_2026-12-20.md) för exakta upstream-källpinnar, kvarstående image-digests/closure, resursförslag och blockerande befintliga hostade endpoint/CDN-beroenden. Åtta syntetiska offline-tester PASS lokalt; ingen faktisk host-, Auth-, PostgREST- eller browserverifiering. Nästa: B2 separat read-only hostrapport och offentlig provenance/kompatibilitetsgranskning före B3; ingen installation/acquisition/körning eller hosted reaktivering utan separat beslut. Alla releasegrindar HOLD.
