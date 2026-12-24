# Skogssikt – säkerhets- och RLS-granskning

**Granskad:** 2026-12-01  
**Kodbas:** GitHub `main`, med styrdokument och relevanta SQL-/Edge Function-filer hämtade från repot.  
**Liveunderlag:** Supabase-testprojektet `skogskoll-test` (`jdfekakdxmltaccslrkp`), PostgreSQL 17.12.  
**Granskningstyp:** Read-only kodgranskning, liveinventering och Security Advisor. Ingen SQL, migration, policy, grant, secret eller Edge Function ändrades.  
**Begränsning:** Ingen separat produktionsmiljö kunde identifieras i den anslutna Supabase-projektlistan. Detta är inte en penetrationstestning eller ett formellt säkerhetsgodkännande.

## 1. Sammanfattande bedömning

Den befintliga applikationsdatabasen har en i huvudsak korrekt grundläggande separering mellan kunddata och workerdata:

- De tre kundtabellspolicyerna begränsar bevakningsområden, aviseringsposter och push-prenumerationer till aktuell användare.
- `anon` saknar direkta grants till kundtabellerna.
- `authenticated` har CRUD på `watch_areas` och `push_subscriptions`, samt endast SELECT på `alert_events`.
- De interna observations-, historik-, scan- och snapshot-tabellerna saknar direkta grants till klientrollerna.
- Samtliga åtta `skogskoll_*`-RPC:er är exekverbara av `service_role`, inte av `anon` eller `authenticated`. RPC:erna är SECURITY DEFINER med fast `search_path=public, extensions`.

**Kritisk avvikelse:** `public.spatial_ref_sys` har RLS avstängt samtidigt som `anon` och `authenticated` har SELECT, INSERT, UPDATE och DELETE. Supabase Security Advisor klassar detta som kritiskt. Tabellen innehåller PostGIS-koordinatsystemmetadata, inte kundernas bevakningsområden, men skrivbehörigheten innebär en risk för integriteten i geografiska operationer och måste utredas före kundlansering.

Det finns också publikt exekverbara SECURITY DEFINER-funktioner från PostGIS/plattformen, lösenordsskydd som inte är aktiverat och mindre hårdnings-/testluckor. Dessa ska hanteras separat från de åtta worker-RPC:erna; de är inte samma behörighetsproblem.

## 2. Verifierat nuläge

### 2.1 Supabase-projekt

- Projektet `skogskoll-test` är `ACTIVE_HEALTHY`, PostgreSQL 17.12, region `eu-west-1`.
- En Edge Function finns: `search-ortnamn`, status `ACTIVE`, version 1, `verify_jwt=true`.
- Databasen innehåller nio Skogssikt-applikationstabeller med RLS aktiverat.
- `public.spatial_ref_sys` har RLS avstängt.
- PostGIS är installerat i schemat `public`.
- Supabase migrationslista visar endast `20261130223123 create_private_reference_data_bucket`; den är inte en fullständig redovisning av alla befintliga schemaobjekt och ska inte användas som enda schemahistorik.

### 2.2 Kundtabeller och RLS

Liveinventeringen visade följande tre applikationspolicies:

| Tabell | Policy | Tillåten operation | Radvillkor |
|---|---|---|---|
| `watch_areas` | `owners manage own watch areas` | ALL | `auth.uid() = user_id` i USING och WITH CHECK |
| `alert_events` | `owners read own alerts` | SELECT | `auth.uid() = user_id` |
| `push_subscriptions` | `owners manage own push subscriptions` | ALL | `auth.uid() = user_id` i USING och WITH CHECK |

Grants som verifierades live:

- `authenticated`: SELECT/INSERT/UPDATE/DELETE på `watch_areas` och `push_subscriptions`; SELECT på `alert_events`.
- `anon`: inga direkta grants på dessa tre kundtabeller.
- `authenticated` och `anon`: inga direkta grants på interna observationer, historik, scanstatus eller snapshotregister.
- `service_role`: endast direkta SELECT-grants på `poll_runs` och `scan_sessions` bland de granskade interna tabellerna. Worker-mutationer sker via avgränsade RPC:er.

De sex interna tabellerna med RLS aktiverat men utan policies är avsiktligt stängda. Supabase Advisor visar detta som informationsnivå; i kombination med avsaknad av klientgrants är det inte i sig en avvikelse som ska åtgärdas genom att lägga till policies.

### 2.3 Worker-RPC

Livekontrollen av `has_function_privilege` bekräftade för samtliga åtta funktioner:

- `skogskoll_start_scan`
- `skogskoll_commit_page`
- `skogskoll_finish_scan`
- `skogskoll_fail_scan`
- `skogskoll_recover_stale_scan`
- `skogskoll_match_observations`
- `skogskoll_register_snapshot`
- `skogskoll_pending_snapshot_scans`

Resultat: `anon=false`, `authenticated=false`, `service_role=true`. Deras `search_path` är fast. Detta är korrekt och ska bevaras.

Särskilt viktigt: `skogskoll_match_observations(watch_area_id, since)` kontrollerar att området finns och är aktiverat, men gör inte en användarägarverifiering inne i RPC:n. Det är acceptabelt endast under nuvarande service-role-gräns och med betrodd serveranvändning. Den får inte öppnas direkt för `authenticated` eller återanvändas som kund-RPC utan en ny, explicit ägar- och publiceringskontroll.

## 3. Säkerhetsfynd och rekommenderad hantering

### S1 – Kritisk: RLS avstängt och breda grants på `public.spatial_ref_sys`

**Verifierat live:**
- `relrowsecurity=false`.
- `anon` och `authenticated` har SELECT, INSERT, UPDATE och DELETE.
- Tabellägare är `supabase_admin`.
- Supabase Security Advisor rapporterar `RLS Disabled in Public` med severity `critical`.

**Risk:** En anonym eller inloggad API-klient kan enligt nuvarande grants ändra eller ta bort koordinatsystemmetadata. Det kan påverka resultat och tillförlitlighet i geografiska operationer. Tabellen är inte en kundtabell och innehåller inte användarnas bevakningsområden, men skrivåtkomsten är onödigt bred.

**Rekommendation:** Utred först vilka PostGIS-operationer i appen och databasen som kräver åtkomst till tabellen. Ta därefter fram en separat, testad minsta-privilegium-åtgärd: ta bort onödiga INSERT/UPDATE/DELETE från klientrollerna och behåll endast den läsåtkomst som faktiskt behövs, alternativt använd RLS med en avsiktlig läspolicy. Att enbart slå på RLS utan policy kan blockera legitim läsning. Flytt av PostGIS från `public` till annat schema är en separat, mer omfattande förändring och ska inte blandas ihop med den första åtgärden.

**Status:** Kodåtgärden är mergad i PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) som migration 007. Den är inte tillämpad i Supabase; det dokumenterade liveförsöket avvisades med `42501 must be owner of table spatial_ref_sys` eftersom tabellen ägs av `supabase_admin` som del av PostGIS-extensionen. Dagens read-only inventering bekräftar att RLS är fortsatt av och grants kvarstår. Ingen SQL har körts i denna uppgift.

### S2 – Varning: PostGIS `ST_EstimatedExtent` är SECURITY DEFINER och körbar för klientroller

Supabase Security Advisor identifierar tre överlagringar av `public.st_estimatedextent` som SECURITY DEFINER och exekverbara för både `anon` och `authenticated`.

**Risk:** Funktionen kan returnera uppskattade geografiska utbredningar för angivna tabell-/kolumnnamn. Det kan avslöja spatial metadata som inte är avsedd som kund-API. Den är inte en del av Skogssikts avsedda kund-API.

**Rekommendation:** Kontrollera om någon frontend eller annan legitim klient behöver dessa överlagringar. Om de inte behövs, föreslå att EXECUTE återkallas från `PUBLIC`, `anon` och `authenticated`, efter verifiering i en testmiljö. Flytta eller ändra inte PostGIS-funktionerna utan beroendeanalys.

**Status:** Öppen. Ingen behörighet har ändrats.

### S3 – Varning: `rls_auto_enable()` är SECURITY DEFINER och har EXECUTE för klientroller

Supabase Security Advisor identifierar `public.rls_auto_enable()` som SECURITY DEFINER och exekverbar för `anon` och `authenticated`. Livekatalogen visar att funktionen är kopplad till det aktiverade event trigger-namnet `ensure_rls` och har `search_path=pg_catalog`.

Funktionen har returtypen `event_trigger`, alltså är den avsedd att köras av PostgreSQLs DDL-event trigger-mekanism och inte som en vanlig kundfunktion. Advisor-varningen ska därför inte beskrivas som bevis för att en vanlig REST/RPC-klient kan köra dess DDL-logik.

**Rekommendation:** Behåll event trigger-funktionen och dess avsedda DDL-skydd. Granska om EXECUTE kan återkallas från `PUBLIC`, `anon` och `authenticated` utan att påverka event trigger-körningen. Verifiera i testprojektet innan ändring.

**Status:** Öppen. Ingen behörighet har ändrats.

### S4 – Varning: tre triggerfunktioner saknar fast `search_path`

Advisor identifierar:
- `guard_skogskoll_scan_session()`
- `guard_skogskoll_snapshot_metadata_immutable()`
- `guard_skogskoll_snapshot_envelope_immutable()`

Livekatalogen visar att de är vanliga triggerfunktioner (inte SECURITY DEFINER) och att deras `proconfig` saknar fast `search_path`. De har standard-EXECUTE för klientroller, men triggerfunktioner kan inte anropas som vanliga funktioner; de körs av sina triggers.

**Rekommendation:** Hårdgör funktionerna med ett fast `search_path`, lämpligen `pg_catalog` om kodens beroenden bekräftas, och återkalla onödig EXECUTE från `PUBLIC`/API-roller. Ändringen ska testas tillsammans med befintliga trigger- och snapshottester. Detta är en hårdningsåtgärd, inte ett konstaterat direkt kunddatautlämnande.

**Status:** Kodåtgärd mergad i PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875), men inte driftsatt. Ingen live-SQL har körts.

### S5 – Varning: läckta lösenordsskydd är avstängt

Supabase Security Advisor rapporterar att Auth-inställningen för kontroll mot kända komprometterade lösenord är avstängd.

**Rekommendation:** Aktivera skyddet i Supabase Auth-inställningarna efter att ha kontrollerat eventuell påverkan på befintligt lösenordsflöde. Detta är en miljöinställning, inte en SQL-migration.

**Status:** Öppen. Ingen Auth-inställning har ändrats.

### S6 – Arkitekturbeslut: service role kan inte användas som generell genväg till kundtabellerna

Migration 006 återkallar direkta grants till `service_role` på `watch_areas`, `alert_events` och `push_subscriptions`; endast de avsedda direkta worker-läsningarna på `poll_runs` och `scan_sessions` är beviljade. Att service role kringgår RLS innebär inte att den automatiskt har SQL-grants.

**Konsekvens:** En framtida Edge Function som använder service-role-klient kan inte förutsätta att den kan läsa eller skriva kundtabeller direkt via REST. Lägg inte till breda grants för att lösa detta.

**Rekommendation:** För kundens egna CRUD fortsätt i första hand med användar-JWT och RLS. För funktioner som kräver server-side entitlement och datasetpolicy ska exekveringsmodellen väljas uttryckligt: användar-JWT till en strikt RLS-/RPC-väg, eller service role bakom en smal serverfunktion/RPC med explicit användaridentitet, ägarskapskontroll och policykontroll. Dokumentera tillitsgränsen och testa direktanrop, cross-user och fail-closed. En SECURITY DEFINER-kundfunktion måste härleda eller verifiera identiteten på ett sätt som inte kan styras av klientens godtyckliga `user_id`.

**Status:** Öppet designbeslut. Ingen implementation.

### S7 – Hög prioritet före kundfeed: worker-matchnings-RPC saknar intern ägarkontroll

`skogskoll_match_observations` tar ett `watch_area_id` och returnerar observationer för det området. Den kontrollerar inte `auth.uid()` eller ägarskap. Nuvarande EXECUTE-grant är korrekt begränsad till `service_role`.

**Rekommendation:** Öppna aldrig denna RPC direkt för kundroller. Kundfeed ska använda en separat kundorienterad läsmodell/RPC som först verifierar användarens ägarskap och därefter entitlement, exakt datasetpolicy, geografiskt scope och dataminimering. Alternativt får en betrodd Edge Function utföra samtliga kontroller innan intern matchning anropas; detta ska då ha integrationstester som bevisar ordningen.

**Status:** Säker med nuvarande grantgräns; blockerande krav för framtida kundfeed.

### S8 – Dataintegritet: `alert_events` binder inte ihop användare och bevakningsområde i databasschemat

Tabellen har separata FK till `auth.users` och `watch_areas`, men ingen sammansatt constraint som bevisar att `alert_events.user_id` äger det angivna `watch_area_id`. SELECT-policyn filtrerar på `user_id`. Kundrollen kan inte skriva tabellen, så detta är främst en framtida worker-/serverintegritetsrisk.

**Rekommendation:** Innan worker börjar skapa alertposter, se till att `user_id` alltid härleds från det ägarverifierade bevakningsområdet och överväg en sammansatt FK/unik nyckel som garanterar relationen i databasen. Testa även att en felaktigt konstruerad alert inte kan koppla användare A till användare B:s område.

**Status:** Öppen före alertimplementation.

### S9 – Testlucka: RLS-testet täcker inte främmande UPDATE/DELETE

`skogskoll/db/tests/api-grants-rls.sql` testar:
- SELECT-isolering genom att användare A ser en rad, inte två.
- att A inte kan INSERT:a ett område eller en push-prenumeration med användare B:s `user_id`.
- grants och nekad direkt åtkomst till interna tabeller.

Testet innehåller däremot inte uttryckliga försök från A att UPDATE:a eller DELETE:a B:s rader. Policyn `FOR ALL` ser korrekt ut, men testtäckningen bör bevisa samtliga CRUD-operationer.

**Rekommendation:** Lägg till tvåkontosförsök för UPDATE/DELETE på `watch_areas` och `push_subscriptions`, inklusive kontroll att B:s rader är oförändrade. Lägg till negativt test för alert-events INSERT/UPDATE/DELETE och behåll testerna transaktionella med rollback.

**Status:** Testförbättring föreslagen; inga tester har ändrats eller körts i denna granskning.

## 4. Edge Function `search-ortnamn`

### Positivt verifierat i kod och deployment

- Livefunktion är ACTIVE version 1 med `verify_jwt=true`.
- Deployad `index.ts` och delade handlern hämtades från Supabase. Koden motsvarar GitHub-versionens logik; deploymentens importväg är anpassad till den deployade filstrukturen.
- Funktionen kontrollerar användarsession via Auth endpoint innan privat Storage läses.
- Service-role-nyckeln används server-side för läsning ur privat bucket `reference-data`; den skickas inte till klienten.
- Bucket och index-/filvägar är fasta; kommunen är låst till 2580.
- Request body, querylängd och resultattak valideras. Resultat begränsas till 12.
- Manifest, filstorlek, SHA-256, gzip/JSON, postantal och kommunkod kontrolleras.
- Fel i indexet returnerar 503, inte ett falskt `no_results`.
- Attribution från Lantmäteriet följer med svaret och cachekontrollen är `no-store`.

### Kvarstående risker och verifieringsbehov

1. **CORS:** `ORTNAMN_ALLOWED_ORIGINS` har inte verifierats i live secrets. En tom allowlist avvisar browser-origin-anrop och är fail-closed, men innebär att integrationen inte fungerar från kundsidan förrän exakt origin är beslutad och konfigurerad. Wildcard ska inte användas.
2. **Rate limiting:** Ingen applikationsbaserad rate limit finns i handlern. Lägg till skydd innan endpointen exponeras brett; autentisering ensam hindrar inte en inloggad användare från att skicka många anrop.
3. **Resursgränser:** Komprimerad filstorlek kontrolleras mot manifest, men det finns ingen explicit övre gräns för dekomprimerad storlek eller antal poster utöver manifestets värde. Lägg till absoluta gränser innan större index laddas.
4. **Nätverksfel:** Auth-/Storage-fetch har inga explicita timeouts och Auth-fetch ligger utanför den generella felhanteringen. Lägg till timeout och kontrollerad felrespons.
5. **Entitlement och publiceringspolicy:** Endpointen kräver autentiserad användare men kontrollerar inte en produkt-entitlement eller en separat versionsbar datasetpolicy. Kund-UI:t anropar den inte. Innan bred kundanvändning ska det beslutas om ortnamnssökning är en grundfunktion eller skyddad feature och publiceringsvillkoren för exakt index/dataset ska finnas dokumenterade och verkställas server-side.
6. **Live E2E:** Giltig användarsession, verklig Storage-read/sökrespons, tillåten origin, nekad otillåten origin, rate limit och felbeteende har inte verifierats genom live-anrop i denna granskning.

**Bedömning:** Nuvarande JWT-/privat-Storage-gräns är en rimlig testprototyp. Den är inte färdig för bred kundexponering förrän ovanstående drift- och produktgrindar är hanterade.

## 5. Rekommenderad åtgärdsordning

1. **S1:** Migration 007 finns mergad och har isolerade PostGIS-tester. Lös extensionägarhindret med Supabase-support/plattformsstödd metod; kringgå inte ägarskapet och upprepa inte samma DDL via postgres-rollen.
2. **S2–S5:** Granska och hårdgör exponerade PostGIS-/plattformfunktioner, triggerfunktionernas search_path och Auth lösenordsskydd. Separera miljöinställningar från SQL-migration.
3. **S6–S7:** Besluta kund-API-exekveringsmodell. Behåll worker-RPC:erna service-role-only; designa en ägarbunden kundväg.
4. **S8–S9:** Förbättra alert-relationens integritet och tvåkontos-RLS-testning innan aviseringar byggs.
5. **Ortnamn:** verifiera CORS/secrets utan att exponera värden, lägg till rate-/resursgränser och genomför live E2E innan UI-koppling.
6. **Entitlements/policy:** implementera inte betalning eller kundfeed förrän entitlement och dataset-publiceringspolicy finns och testas fail-closed.

## 6. Genomförda kontroller och vad som inte gjorts

**Genomfört:**
- Hämtat aktuella styrdokument från GitHub `main`.
- Lästs igenom entitlement-design, produktinventering, kundflödesrevision, grundschema och migrationerna 002–006.
- Lästs RLS-/granttest och Ortnamn-handlerns tester.
- Liveinventerat Supabase-projekt, tabeller/kolumner/FK, Edge Functions, migrationer och Security Advisor.
- Kört read-only SQL-frågor mot katalogerna för policies, grants, RPC-exekvering, event triggers och PostGIS-schema.

**Inte genomfört:**
- Ingen SQL-DDL/DML, migration eller policyändring.
- Ingen secret-läsning eller secret-ändring.
- Inga live-anrop med kund-JWT.
- Inga nya automatiserade tester och ingen CI-körning i denna dokumentationsgranskning.
- Ingen penetrationstestning eller granskning av separat produktionsmiljö.

**Slutsats:** Kundtabellernas nuvarande RLS-/grantgräns och worker-RPC-gräns ska bevaras. Den kritiska `spatial_ref_sys`-avvikelsen behöver prioriteras, men åtgärdas först efter PostGIS-beroendeanalys och separat godkännande. Ingen kundfeed, entitlement-implementation eller bred kundpublicering bör byggas ovanpå en odefinierad service-role-väg.


## 7. Uppföljning av S1 – föreslagen migration 007 (2026-12-01)

PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) innehåller en separat migration som aktiverar RLS på `public.spatial_ref_sys`, skapar en SELECT-policy för `anon`, `authenticated` och `service_role`, återkallar tidigare privilegier från PUBLIC och dessa roller och beviljar endast SELECT. Testet provar `ST_Transform` under samtliga tre roller och kontrollerar att anon inte kan UPDATE:a tabellen. Databasworkflowen kör migrationen i en isolerad PostGIS 16-container.

Detta är ännu endast kod i en öppen PR. SQL-testet är inte lokalt kört eftersom lokal PostgreSQL-/container-runtime saknas. Inga ändringar har gjorts i Supabase. Efter gröna CI-kontroller och merge ska migrationen granskas och köras separat i testprojektet, följt av liveverifiering. Ingen automatisk deployment eller produktionsåtgärd ingår.


## 7. S1-uppföljning – migration 007 mergad

PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) mergades 2026-12-01 21:10:58 UTC i commit `ea885a8fe34f5ee8ca65f8a1b56434e937c87b7b`. Migration `skogskoll/db/migrations/007_spatial_ref_sys_read_only.sql` aktiverar RLS, skapar en SELECT-policy för `anon`, `authenticated` och `service_role`, återkallar tidigare tabellprivilegier från PUBLIC och dessa roller och beviljar endast SELECT. Testet `skogskoll/db/tests/spatial-ref-sys-security.sql` verifierar grants/policy, nekad UPDATE från anon och `ST_Transform` under de tre rollerna. Workflowen tillämpar migrationen och kör testet i PostGIS-container.

PR-headens fyra kontroller avslutades success. Merge-commitens kontroller var fortfarande in progress vid senaste kontroll. **Ingen migration har körts i Supabase** och ingen livekonfiguration har ändrats. Nästa steg är att invänta gröna main-kontroller och därefter, efter separat godkännande, tillämpa migrationen i `skogskoll-test` och verifiera faktisk livefunktion. S2–S9 kvarstår som separata fynd.


## 8. S1 live-verifiering – blockerad av PostGIS-extensionens ägarskap (2026-12-01)

PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) och dokumentations-PR [#876](https://github.com/dahlinrobert-lgtm/Skog/pull/876) är mergade. Merge commit för #876 är `3c3a268d8d5d6316c0a5f42ece974ac62278e93d`; `build`, `customer-ui-tests`, `deploy` och `report-build-status` är verifierade `success`.

Ett separat försök att köra migration 007 i testprojektet `skogskoll-test` (`jdfekakdxmltaccslrkp`) den 2026-12-01 avvisades med `ERROR: 42501: must be owner of table spatial_ref_sys`. Ingen migration tillämpades. Efterkontroll visade fortsatt RLS av, ingen policy och SELECT/INSERT/UPDATE/DELETE för `anon`, `authenticated` och `service_role`. Migration 007 registrerades inte i projektets migrationslista.

Orsaken är verifierad i katalogerna: `public.spatial_ref_sys` ägs av `supabase_admin`, är medlem i PostGIS 3.3.7-extensionen och dess ACL har `supabase_admin` som grantor. MCP-anslutningen arbetar som `postgres`, vilken inte är superuser och inte är medlem i `supabase_admin`. Därför kan `postgres` inte aktivera RLS eller återkalla/ändra ACL för tabellen.

**Beslut:** ingen ägarändring, `ALTER EXTENSION ... DROP`, eller annan kringgång av extension-/plattformsskydd ska göras. S1 är fortfarande öppen och risknivån kvarstår.

**Nästa steg:** öppna ett supportärende hos Supabase och begär en plattformsstödd metod att ta bort skrivbehörigheter och/eller aktivera RLS på extension-ägda `spatial_ref_sys` utan att bryta PostGIS extension membership. Om Supabase inte stöder detta, utred en alternativ begränsning av exponering/åtkomst och dokumentera residualrisk innan kundlansering.

## 9. S1-status efter ny liveinventering 2026-12-12

Read-only liveinventering via Supabase-integration bekräftar fortsatt:
- `public.spatial_ref_sys` har RLS avstängt.
- `anon` och `authenticated` har SELECT/INSERT/UPDATE/DELETE.
- Supabase Security Advisor rapporterar fortsatt `RLS Disabled in Public` som critical.
- Projektets migrationslista visar endast `20261130223123 create_private_reference_data_bucket`; migration 007 är inte registrerad som tillämpad.

PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) och dokumentations-PR [#876](https://github.com/dahlinrobert-lgtm/Skog/pull/876) är mergade. Migration `skogskoll/db/migrations/007_spatial_ref_sys_read_only.sql` är den granskade kodlösningen: RLS + SELECT-policy för API-/workerroller, revoke av alla tidigare privilegier och endast SELECT-grants. Testet `skogskoll/db/tests/spatial-ref-sys-security.sql` verifierar read-only och `ST_Transform`.

Den tidigare appliceringen i `skogskoll-test` misslyckades med `42501: must be owner of table spatial_ref_sys`. Tabellen ägs av `supabase_admin` som del av PostGIS-extensionen; den anslutna `postgres`-rollen kan inte ändra den. **Beslutet kvarstår: ingen ägarändring, extension-drop eller annan kringgång.** Begär plattformsstödd lösning från Supabase eller utred en separat begränsning av åtkomst/exponering. Ingen liveändring har genomförts i denna uppgift.


## 10. SEC-C1 – S9 tvåkontos CRUD och oförändrad kundstate, avgränsad offlinekandidat (2026-12-24)

**Arbets-ID:** SEC-V1-C1-RLS-CRUD-001. Robert bad börja SEC-C (kundinloggning och åtkomst). Main `2c00c565dd4f0bbd45506a03401981bec716d142`; tre obligatoriska statusdokument, styrdokument, AI-granskningsinkorg och relevanta PM-015/PM-025-/V1-Auth-/releasekontrakt hämtade från main. Ingen ny PM-uppgift eller parallell säkerhetsarkitektur. Inga nya liveanrop, hemligheter, kostnader, installationer, behörigheter, produktions-/schemaändringar eller extern kontakt. Befintlig SEC-B-kandidat och full/live-grindar hanteras separat.

### Befintlig evidens och avgränsad ändring

- S9 är sedan tidigare känt testgap, inte ett nytt konstaterat dataläckage. [Schema](../skogskoll/db/schema.sql) deklarerar ägar-RLS för bevakningar, alerts och push; [006](../skogskoll/db/migrations/006_explicit_api_grants.sql) ger authenticated CRUD för watch/push och läsning av alerts, bevarar workergränsen. Ordinarie [DB-CI](../.github/workflows/skogskoll-db-test.yml) använder disponibel PostGIS med simulerad auth.uid från GUC. Både schema och migrationer lämnas oförändrade.
- Befintliga syntetiska browser-/workspaceprov har två konton, logout, rensning, rights revocation och sen respons vid kontobyte; v1-disposable membership-release har ett främmande UPDATE-prov, men ersätter inte full A04-matris i ordinarie DB-CI. Läsning av befintlig testkod, inte nya körresultat för dessa vägar.
- Enda exekverbara ändringen: [api-grants-rls.sql](../skogskoll/db/tests/api-grants-rls.sql), tidigare blob `d395b26228becdef92af73651b28b6b319295cf3`. Samma syntetiska fixtures, grantskontroller, service_role-smoke, begin/rollback behålls. För både A och B: egen exakt SELECT (watch, push, alert); främmande UPDATE/DELETE måste påverka 0 rader (watch/push); försök ändra ägare på egen rad samt INSERT för främmande ägare måste ge insufficient_privilege; positiva egna INSERT/UPDATE/DELETE med separata tillfälliga rader och exakt statekontroll; egen alert INSERT/UPDATE/DELETE måste ge insufficient_privilege (explicit syntetiskt alert-ID för INSERT). Separat tom principal under authenticated: inget synligt, UPDATE/DELETE 0 rader, INSERT nekas. Privilegierad fixture-owner snapshot av alla tre kundtabellernas fullständiga JSONB-rader före/efter, sorterat på ID, måste vara exakt lika inklusive alertdata som skulle påverkas av cascade. Rollback av datarader; sekvensökningar är inte återställningsbevis och testet är endast för disponibel DB.
- Lokal körning av exakt befintligt Node static-sql-check-kommando på original och kandidat: båda `Static database guardrails passed.` Separata Python-assertions: ursprunglig fixtures-/grantsprefix och worker-suffix byteidentiska; begin/rollback, balanserade blockmarkörer, riktade kontrollsträngar, owner-snapshot efter role reset och driftfria kontrollpunkter PASS. Endast strukturell/statisk verifiering, inte SQL-parser eller exekvering; psql/postgres/pg_config/docker saknas i aktuell exekveringsmiljö. 0 verkliga SQL-körningar. Ingen ny CI-trigger/workflow eller dispatch; nästa naturliga steg är befintlig ordinarie PR/main DB-CI med faktisk SQL-testexekvering och revision-/jobbevidens. S9 inte stängd på denna kandidat; verklig Auth ej verifierad.
- Officiell dokumentär grund: [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html), [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security). GUC är en teststub, inte JWT-/sessionverifikation. RLS USING kan göra främmande UPDATE/DELETE till 0 rader; WITH CHECK testas separat, och postcondition är inte bara HTTP/SQL-status.

### SEC-C utvecklingsordning (samordnad med PM-015 och PM-025-C/D)

1. **C1 / S9 – kundseparation i befintlig DB-CI:** denna testkandidat; efter PR/main verifiera exakt revision, båda DB-jobben och PASS-notis i körlogg; review eventuella avvikelser privat. Ingen ändring av schema eller riskdisposition utan separat analys.
2. **C2 – syntetiskt kund-API/session:** inventera redan existerande klient- och gatewayfixtures mot A02/A03/A04 och F02/F04/F05, prioritera konkret saknat negativt fall (stale session, sen respons, deny-before-read, fel/resursgrind) utan duplicering. Positiv och negativ state-/scope-verifiering samt ingen hemlighet i logg; verklig Auth fortsatt separat.
3. **C3 – faktisk Auth/PostgREST, disponibel testmiljö:** återanvänd [V1 Auth B1/B2/B3 och A01–A04/F01–F05/C01](SKOGSSIKT_V1_AUTH_TEST_ENVIRONMENT_PLAN_2026-12-20.md), [host-/metadata-B2](SKOGSSIKT_V1_LOCAL_AUTH_HOST_AND_METADATA_B2_2026-12-20.md). Historiskt skogskoll-test INACTIVE i dokumenterat avgränsat prov, ingen reaktivering/förnyat GET/SQL. Ny installation, imageinhämtning, stackstart och verklig tvåkontosacceptans förutsätter exakt godkänd miljö, resurs-/proveniensgrind och separat ägarbeslut. Ingen S1–S8-disposition genom C1.
4. **C4 – V1 releasegrind:** verklig sessions-/kundseparation, rättighets- och endpoint-acceptans, loggminimering/cleanup och kundresa på vald miljö, utan automatisk release. Medlems-/betalningsförutsättningar bevaras, betalningsintegration parkerad.

**Publicering:** första preflight på main `2c00c565dd4f0bbd45506a03401981bec716d142` (24 observerade öppna PR, direkt state/head/updated_at, paginerade filvägar, tom sida 2, upprepad första sida lika; ingen auktoritativ census-fullständighet påstås) HOLD exit 3: aktiv #2206 överlappar endast central handover, nio äldre handover-överlapp. Endast test och scoped dokument sparas separat; ingen PR eller central handoverändring publiceras under HOLD. Nästa: efter #2206 merge/stängning hämta färsk main och relevanta blobbar, upprepa granskning/preflight, lägg till unik handovernote och publicera endast om grinden tillåter; efter publicering kör ordinarie post-publication review. Ingen auto-merge.

**Omkontroll efter #2206:** #2206 direkt verifierad mergad, ny bas `05c05a6c590a0a47c9ff1fe48194532155739e99`. Tre obligatoriska statusdokument och styrdokument hämtade från main, AI-review sökning 0 öppna observerade och incoming oförändrad. Compare mot tidigare bas: enbart central handover och oberoende PM-035-design/fixtures, inga mål-/beroendefiländringar. Exakt tidigare SQL-kandidatblob `37bdea6427781718008f81e617e6ad4c38317747`. Ny lokal körning av original/kandidat exakt befintligt Node static-sql-check PASS båda, separata Python strukturella assertions PASS; inga psql/postgres/pg_config/docker tillgängliga och ingen SQL-exekvering. Fresh preflight 2026-12-24T19:07:39Z: 23 observerade öppna PR, direkt state/head/updated_at, paginerade filvägar, andra listsida tom och upprepad första sida lika, census inte auktoritativt komplett; nio äldre överlapp endast central handover, ingen aktuell överlapp eller saknad känd fillista. REVIEW exit 2: unik handovernote på färsk main med all tidigare text bevarad; äldre PR lämnas orörda, faktisk konfliktfrihet för dem ej påstådd. Ny separat branch med exakt testblob + scoped doc och handover; ursprunglig HOLD-branch bevarad. Ny kontroll omedelbart före och post-publication review efter PR-creation, ingen auto-merge eller dispatch. Nästa: ordinarie disponibel DB-CI på PR/main, exakt revision och PASS-notis, ingen live Auth.

## 11. SEC-V1-C2-SESSION-API-001 – SEC-C1 bevis och syntetisk sessions-/API-gräns (2026-12-24)

**SEC-C1 / S9 – disponibel DB-CI verifierad efter #2207.** Merged revision `4df5557ae659c9944f514c155626071e600f136f`; [PR DB CI 51650004404](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51650004404) och [main DB CI 51650331065](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51650331065), båda completed/success, båda jobb success. PostGIS-jobb 159653354791 respektive 159654460957: faktisk checkout `08e7fc5ca3fde23dab413525a72a5397f2cba9bc` respektive merge-revisionen; SQL-blob `37bdea6427781718008f81e617e6ad4c38317747` och workflow-blob `7f08a76e4bff7f102eda12217635b80548375a9a` matchar båda. Båda loggar: `PASS: two synthetic principals CRUD, foreign mutations denied, missing principal denied, exact customer rows unchanged; actual Auth not present`, rollback och katalogpreflight PASS med actual Auth not present/HOLD. Main kund-UI och source-probe success på samma merge (51650331116, 51650331184). C1:s avgränsade SQL-testgrind verifierad; S9 inte slutstängd, GUC-stub inte verklig Auth.

**SEC-C2 – utökad offline-negativacceptans.** Befintlig HTTP-fixture kontrollerar syntetisk signerad token och session både före dataläsning och efter läsning; klienten har generationsgrind, privat sidackumulering och max 20 sidor. Befintliga positiva ägar-/cursor-/rättighetstester bevaras. Enbart fyra nya testmetoder i befintliga `skogskoll/tests/sqlite/worker-membership-and-page-fixture.test.mjs`, inga ändringar i implementationsfixtures, produktionskod eller workflows:
- List/detail: frånvaro, utgången, inaktiv, okänd, kastande och icke-boolesk session (12 delfall). 401 eller 503 med enbart status enligt orsak; noll revision-, policy- och geometriläsningar före nekad session; positiv andra kund.
- List/detail: utgång/återkallelse/okänd/kastande session under geometriläsning (8 delfall), faktiskt nådd geometriläsning men inget resultat skickas, positiva Bob-kontroller och ursprunglig Alice-data oförändrad efter återställd syntetisk klocka. Ingen fysisk dataändring.
- Redan konstruerat 200-svar för list/detail fördröjt över kontobyte till Bob eller logout (4 delfall); gammalt svar superseded, exakt ny snapshot bevarad, ingen fortsatt förfrågan med gamla credentials.
- Maxgräns: exakt 20 kompletta syntetiska sidor accepteras med korrekt projektion och 20 anrop; 20 sidor med fortsatt cursor ger unavailable utan delresultat eller 21:a anrop.
  
Lokal verifiering med Node 24.24.0, ursprunglig testfil 27/27, kandidat 31/31, syntax PASS. Fyra separata tillfälliga mutationer i isolerade lokala kopior: utebliven före-auth, utebliven efter-auth, uteblivna klientgenerationsgrindar och höjd sidgräns till 21; respektive nya test misslyckades som förväntat. Originalfixtures återställda och 31/31 återkört. In-process syntetiska data, inga installationer, inga externa Auth-anrop, ingen fysisk release, nätbaserad revocation-/send-barriär, verklig cache eller produktionsgräns påstås verifierad. HTTP no-store/Vary kontrolleras av befintlig helper. Ingen verklig token eller kunddata. Befintliga A02/A03/A04 och F02/F04/F05 kompletteras på fixture-nivå, inte liveacceptans.

**Publicering:** #2208 mergades medan preflight samlades; ny main `3eeb1341fb5775b52f4eb2ed0f1a996229bb649b`, compare visar endast central handover och oberoende satellitfiler, inga test-/beroendefiländringar. Tre obligatoriska statusdokument hämtade igen; source/data blobbar oförändrade, ny handover bevaras i sin helhet. Preflight 2026-12-24T19:16:22Z: REVIEW, 23 observerade öppna PR, nio äldre endast överlapp central handover, ingen observerad aktuell överlapp, ingen saknad känd fillista; census inte auktoritativt komplett. Unikt tillägg på färsk main; äldre PR lämnas orörda, faktisk konfliktfrihet för dem ej påstådd; ingen auto-merge. Kontrollera åter före och efter PR-publicering.

**Nästa:** verifiera ordinarie kund-UI/DB-CI på exakt PR- och mainrevision (inklusive att rätt testfil körs); därefter C3 avgränsad faktisk Auth/PostgREST-plan med befintliga B1/B2/B3-grindar, miljö/proveniens och separat ägarbeslut före installation, reaktivering, live-/nätverksprov eller testkostnader. C4 releaseacceptans och tidigare SEC-B/SEC-D/SEC-E/SEC-F samt live-HOLD kvar. Betalningsintegration fortsatt parkerad.

## 12. SEC-V1-C3-B2-RAW-METADATA-001 – SEC-C2 CI verifierad; C3 offline förberedelse (2026-12-24)

**SEC-C2 fixture-grind verifierad efter #2209.** Mergad `303ef542d48de9e1e54cf02b3af60cc69e1f82ec`. [PR kund-UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51651473320) job 159658308985 och [main kund-UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51651782905) job 159659339679 båda completed/success. Loggad checkout `80b2903b0eeffde75b645a9a2bb077d1d2558386` respektive merge-SHA; testfil `e0ef233bca0ef4f5590a6601fe0bfdf26c5b75e9` och kund-UI-workflow `64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70` lika vid båda exakta revisioner. Båda kör uttryckligen `node --test skogskoll/tests/sqlite/worker-membership-and-page-fixture.test.mjs`: 31/31, alla fyra nya SEC-C2-namn (28–31) ok. Övrig Node-suite 198/198 båda; source probe 51651473275/51651782927 success. DB-run ej observerad för #2209:s PR/main (inga DB-ändringar, tidigare #2207-bevis §11 kvar, ingen ny dispatch). Verklig Auth, distributed revocation och S9 live kvar HOLD.

**SEC-C3 / B2**: återanvänd befintlig lokal isolerad kandidat och [B2](SKOGSSIKT_V1_LOCAL_AUTH_HOST_AND_METADATA_B2_2026-12-20.md#2026-12-24--sec-c3--b2-rå-json-grind-offline-hold). Åtgärda en uttryckligt dokumenterad parserlucka i offline metadata-checkern: avvisa dubbla/escape-ekvivalenta JSON-nycklar per objekt även vid giltig raw digest/size, avvisa BOM och >64 nivåer, behåll strikt UTF-8 och JSON.parse-grammatik, fasta felkoder. Sex nya testmetoder; Node 24.24.0 original 18/18 (metadata 10 + host-fit 8), kandidat 24/24 (metadata 16 + host-fit 8), syntax PASS, tre isolerade tillfälliga mutationer upptäckta och återställd 24/24. Ingen ändring av host-fit, kandidatpinnar, produktionskod eller workflows; ingen full OCI-schema-/provenance-/license-/layerbytesaudit. Ingen verklig Auth, hostobservation, registry-GET, installation, reaktivering, kunddata eller kostnad. Nästa efter PR/main-verifiering: ägarbeslut för B2:s enstaka manuella read-only hosttabell, därefter separat metadata-transport-/provenancegranskning och B3 bundle (HOLD). A01–A04 0/4, F01–F05+C01 0/6, browser 0/8, C4 och alla tidigare live-/releasegrindar kvar.

**Publicering:** bas `303ef542d48de9e1e54cf02b3af60cc69e1f82ec`; 2026-12-24T19:23:33Z preflight HOLD exit 3: 24 observerade öppna PR, aktuell #2210 överlappar bara central AI_HANDOVER, nio äldre handover-överlapp, census ej auktoritativt komplett; direkt paginerad listning stabil, andra sidan tom, filvägar verifierade. Kandidatens kod, test och avgränsade dokument bevaras på separat branch utan central handoverändring eller PR under HOLD. Efter #2210 merge/stängning hämta färsk main/relevanta blobbar, upprepa tester/preflight och komplettera handover i samma publicerings-PR först om tillåtet; efter publicering ny review, ingen auto-merge.

**Omkontroll efter #2210:** verifierad merge `f92317159d86e424b895495b53396562297ec4a2`; ny main `9d5660c07ba6ff1fa567242cb2f1664f1b78eb39` (även oberoende PM-035/satellitändringar). Compare från `303ef542d48de9e1e54cf02b3af60cc69e1f82ec` visar inga ändringar i C3-test, beroenden, B2 eller säkerhetsdokument; source/data oförändrade. Kandidatens kodblobbar `4e45b9d24ca53493d1855b7034f80fce27b80ac4` och `8efc3a1d873ffaef6e460373816803c0fdc2caa1` återanvänds exakt från bevarad HOLD-branch (head `b380bbdf7100695c969cc627223f00880a227bcf`). Ny lokal körning Node 24.24.0 original 18/18, kandidat 24/24, syntax PASS. Preflight 2026-12-24T19:38:23Z REVIEW exit 2: 23 observerade öppna PR, direkt state/head/updated_at, paginerade filvägar, andra listsida tom, upprepad första sida stabil; nio äldre central-only överlapp, ingen observerad aktuell eller saknad känd fillista, census ej auktoritativt komplett. Unikt tillägg på färsk main bevarar historik, äldre PR orörda, faktisk konfliktfrihet för dem ej påstådd. Ny pre/post-publication review; ingen auto-merge eller dispatch. Nästa: verifiera ordinarie PR/main kund-UI CI med exakta testnamn/revision, därefter separat ägarbeslut för B2:s manuella hosttabell. Ingen installation, live- eller resursåtgärd.

**Omkontroll efter #2213:** vid sista kontrollen 19:39:14Z uppstod #2213 (aktiv central handover-överlapp); HOLD exit 3, ingen PR öppnades, kandidatbranch `178aad9a86fdb9435da7c36bb71d0d0e61b88e85` bevarad. #2213 verifierad mergad `1f3e3e294e7387da09846dd033e0ba72ddedc57b`; ny main `0e25478979a7698b822948c4d52e7099b322925d`. Compare från `9d5660c07ba6ff1fa567242cb2f1664f1b78eb39` visar central handover och oberoende PM-/satellit-/AI-dokument, inga ändrade C3-test, beroenden, B2 eller säkerhetsdoc; tre obligatoriska dokument återlästa, source/data oförändrade. Exakta tidigare kodblobbar återbrukas; original 18/18, kandidat 24/24, syntax PASS på Node 24.24.0. Preflight 2026-12-24T19:58:45Z REVIEW: 23 observerade öppna PR, nio äldre endast central handover, ingen aktuell observerad överlapp eller saknad känd fillista; direkt paginerad listning stabil, andra sidan tom, census inte auktoritativt komplett. Unik handovernote på ny main bevarar all tidigare text; äldre PR orörda, faktisk konfliktfrihet för dem ej påstådd. Ny kontroll före och efter publicering. Ingen auto-merge eller dispatch.

## 13. SEC-V1-C3-B2-HOST-OBS-001 – #2216 CI-grind verifierad, manuell värdrapport väntar (2026-12-24)

[#2216](https://github.com/dahlinrobert-lgtm/Skog/pull/2216) verifierad mergad `2706f982c2812ade9b4b4f08eabe5bb91d9d8b45`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51657456096) job 159678263992 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51658300579) job 159680999505 båda completed/success; loggad checkout `28193c327c139b3d3064a8a60133882e98de0147` respektive marge-SHA ovan. UI-workflow `64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70`, checker `4e45b9d24ca53493d1855b7034f80fce27b80ac4` och testfil `8efc3a1d873ffaef6e460373816803c0fdc2caa1` lika vid båda exakta checkouts. Båda loggar: Node-suite 204/204, fail 0; sex nya namngivna metadata-testfall 88–93 direkt observerade ok (rå duplicate root/child/config/direct, escaped-equivalent/nested, distinct names/whitespace, UTF-8/BOM/invalid grammar, exact depth, candidate HOLD). Source probe 51657456148/51658300726 success. Ingen faktisk registrymetadata, image digest/provenance, Auth, hostobservation eller livekörning; DB-run ej observerad #2216. Offline C3.1 verifierad; C3.2 fortsätter enligt B2 §1 oförändrat.

**Nästa separata ägarbeslut:** en manuell read-only värdtabell (privat Windows, max 5 min, 1 gång, inga kommandon/admin/nedladdningar eller start av Docker/WSL, inget nätverksprov eller identifierare). Ägarvärden är observation, inte verifierad runtime/nätisolering. Historiska 16 logiska CPU/~31,7 GiB RAM/Windows Home/WSL saknades är inte aktuell rapport. Värdgrind, support/licens, metadata transport/provenance, B3/B4/B5/B6/B7 och C4 fortsatt HOLD. Separat beslut före någon extern metadatahämtning eller installation; ingen live-revak eller kunddata.

**Publicering:** bas `2706f982c2812ade9b4b4f08eabe5bb91d9d8b45`, 2026-12-24T20:06:58Z preflight HOLD exit 3: aktiv #2217 central handover-överlapp, 24 observerade öppna PR (nio äldre central-only, direkt paginerad listning stabil, andra sidan tom, filvägar kända, census ej auktoritativt komplett). Endast avgränsade evidensdokument sparade separat; ingen PR eller central handover under HOLD. Ompröva efter #2217 eller vid senare godkänd hostrapport och bevara färsk main. Ingen auto-merge eller dispatch.

## 14. SEC-V1-C3-B2-METADATA-RECEIPTS-001 – B2 dokumentär kvittogrind (2026-12-24)

C3.2: Robert godkände tidigare en manuell, read-only observation av privat dator men är på arbetsgivarens dator och valde att fortsätta oberoende dokumentärt arbete. Ingen observation av arbetsgivarens eller privata dator gjord; inga värden insamlade. Ägarbeslutets scope ändras inte och värdrapporten väntar tills privat host. Tidigare #2216 CI-bevis i §13 från HOLD-branch (commit 225b1ec7681b645ab959f78063b737384ffa9a49) bevaras; compare från `2706f982c2812ade9b4b4f08eabe5bb91d9d8b45` visar central handover och oberoende PM-/satellitarbete, inga berörda säkerhets-/test-/beroendefiler. 

**Offline kandidat:** befintlig `local-auth-image-metadata.mjs` utökas med ren `checkMetadataReceipts` (inga URL/host, nätverks-/fil-/klockanrop, tokens eller runtime). Den reducerar en avgränsad syntetisk följd för exakt samma fyra referenser i kanonisk serviceordning: root, vid index endast vald linux/amd64 child, config; 8–12 poster, inga extra/retries/fallback. Logiska targetsträngar binder root till exakt referens och child/config till förväntad descriptor-digest, typ och size; råbytes-SHA-256 och befintlig strikt JSON/metadata-/plattform-/aggregate-budgetkontroll återanvänds. Fasta fält, endast egna enumerabla datafält i vanliga poster, GET/200, explicit redirect=false/credentialed=false/identity, 1 MiB/post och max 12 MiB totalt, monotona ej överlappande tider max 20 s/post och 5 min från syntetisk nollpunkt. Fasta felkoder/hållgrindar; positiv kvittokonsistens har fortfarande transportVerified=false, provenanceVerified=false, layerBytesVerified=false, release HOLD och executionAuthorized=false. Fält är påståenden från syntetisk källa; inte verifierat nätverk/klocka/TLS/host/headers, full OCI-schemaaudit eller verklig transportkontroll, inte en JS-sandbox för aktiva Proxy-objekt. Ingen token/redirect-transport är specificerad eller godkänd; ingen faktisk registry-GET, installation, kunddata eller kostnad. 

Sju nya testmetoder i befintlig `local-auth-image-metadata.test.mjs`: 8/12 och blandad kvittoföljd, fel ordning/target/service/steg/retry, transport/extra-/dolt fält/getter, tid (20 s/300 s oberoende gränser och overlap), body/length/type/digest/descriptor, befintlig plattform/aggregate budget samt fast sanitiserad fail-shape. Node 24.24.0, original 24/24 (metadata 16 + host-fit 8), kandidat 31/31 (metadata 23 + host-fit 8), syntax PASS. Tre temporära lokala kontrollmutationer (utelämnad targetbindning, redirectgrind, höjd totalgräns till 300001 ms) upptäckta; återställd kandidat 31/31. Initialt tidsmutationsprov fångades inte då en annan tidsgrind samtidigt stoppade testfallet; testet separerades så övre totalgränsen nu isoleras, mutation fail som förväntat. Ingen produktionskod, workflow eller kandidatdigest ändrad.

**Publicering:** bas `464c0fbd54ad6c1918551ca3a94116a3c0421025`, 2026-12-24T20:55:52Z preflight HOLD exit 3: aktiv #2223 överlappar AI_HANDOVER, nio äldre endast central handover, 24 observerade öppna PR, andra sidan tom, upprepad lista och direkt metadata stabil; census ej auktoritativt komplett. Endast test/kod och avgränsade evidensdokument sparas separat; ingen PR eller central handover under HOLD. Ompröva efter #2223. Nästa: ordinarie PR/main kund-UI CI med exakt testbevis efter publicering; därefter fortsatt dokumentär transport-/provenance-design (anonym auth-token/redirect-host, host/licens och budget separat) samt separat privat värdrapport när Robert är vid privat dator. B3/B4/B5/B6/B7 och C4 fortsatt HOLD.

**Omkontroll efter #2223:** verifierad merge till `673b8b1f316748d9fea4a945b37c431eeb2e50fd`. Compare från `464c0fbd54ad6c1918551ca3a94116a3c0421025` visar central handover och oberoende satellitfiler, inga ändringar i C3-test, beroenden, B2 eller säkerhetsdoc; tre obligatoriska dokument återlästa, source/data oförändrade. Exakt sparade kodblobbar `e6d82efba33607f90b53a42bcb5e994399299b14` och `b22ed8030b035e9279222bf88c383f47bbee21b1` från bevarad HOLD-branch (head `031bd43177fd376864a42a973bc776df822e7af3`). Node 24.24.0 ny lokal körning original 24/24, kandidat 31/31, syntax PASS. Preflight 2026-12-24T20:58:32Z REVIEW exit 2: 23 observerade öppna PR, nio äldre endast central handover, ingen aktuell observerad överlapp eller saknad känd fillista; direkt paginerad listning stabil, andra sidan tom, census inte auktoritativt komplett. Unikt tillägg på färsk main bevarar historik, äldre PR orörda, faktisk konfliktfrihet för dem ej påstådd; ny pre/post-publication review, ingen auto-merge eller dispatch. Privat värdrapport uppskjuten, ingen jobbdatoråtgärd.

## 15. SEC-V1-C3-B2-ORIGIN-PLAN-001 – #2224 CI verifierad, syntetisk origin och challenge-intent (2026-12-24)

[#2224](https://github.com/dahlinrobert-lgtm/Skog/pull/2224) verifierad mergad `6b3811697914b288ca09fb7e413f7d945e61f432`; [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51665999747) job 159706539439 och [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51666882787) job 159709400551 båda completed/success. Loggad checkout `fccb88f7ed85d9061e8da7865dbe19547aa7e088` respektive merge-SHA. UI-workflow `64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70`, checker `e6d82efba33607f90b53a42bcb5e994399299b14`, test `b22ed8030b035e9279222bf88c383f47bbee21b1` lika på båda. Node 211/211, fail 0, samtliga sju nya namngivna kvittotester 94–100 direkt ok i båda loggar. Source probe 51665999761/51666882943 success. Ingen DB-run observerad för #2224, tidigare DB-bevis kvar. Offline kvittogrind verifierad, ingen faktisk metadata, origin eller transport.

**Kandidat:** `checkSyntheticRegistryRoutePlan` i befintlig metadata-checker återanvänder verifierad syntetisk kvittokedja (8–12 poster) och binder varje route-claim till service/steg/target/responseDigest i samma ordning. Endast exakt rå URL-likhet för kanonisk root (tag)/platform (digest)/config (descriptor-digest) med fyra dokumentära referenser och helt påhittad `registry.fixture.invalid`; ingen URL-normalisering eller suffixmatch, ingen layerroute, GET/ingen redirect eller credential. Separata strukturerade challenge-intents (0–4, högst 1/service) endast Bearer, exakt påhittad `https://token.fixture.invalid/token`, audience `registry.fixture.invalid`, scope `repository:<exakt kandidat-repo>:pull`; inga tokens eller credentialed receipts tillåtna. Inga verkliga endpointval eller providerbeteenden påstås verifierade, ingen raw WWW-Authenticate-parser, URL-exekvering, tokenväxling, TLS/DNS/redirectimplementering, signatur-/provenancebevis, nätverk/fil/klocka eller JS-sandbox för aktiva Proxy-objekt. Syntetiska fasta originsträngar får inte bytas mot live utan separat review; output även vid consistency originVerified=false, transportVerified=false, provenanceVerified=false, tokenExchangeAuthorized=false, release HOLD, executionAuthorized=false. Fasta sanitiserade felkoder.

Sju nya testmetoder i befintlig testfil: direkt/index, cross-origin och icke-kanoniska URL-varianter (userinfo/port/case/escape/traversal/query/fragment/fel repo/tag), response digest/reorder/fel layer-/configroute, full kvittokedja och transport/shape/accessor, challenge realm/audience/scheme/pull-scope (push/wildcard/flera repo), duplicate/okänd service/tokenfält samt fixed sanitized HOLD. Node 24.24.0 original 31/31 (metadata 23 + host-fit 8), kandidat 38/38 (metadata 30 + host-fit 8), syntax PASS. Tre temporära lokala kontrollmutationer (utelämnad originjämförelse, responseDigest-bindning och exakt pull-scope) upptäckta; återställd kandidat 38/38. Ingen ändring av produktionskod, workflows eller kandidatpinnar. 

**Publicering:** bas `6b3811697914b288ca09fb7e413f7d945e61f432`, 2026-12-24T21:08:05Z preflight HOLD exit 3: aktiv #2225 enbart central handover-överlapp, nio äldre handover-överlapp, 24 observerade öppna PR, direkt paginerad listning stabil, tom andra sida, kända filvägar, census ej auktoritativt komplett. Endast test/kod och avgränsade evidensdokument sparas separat; ingen PR eller central handover under HOLD. Ompröva efter #2225, bevara färsk main. Nästa: ordinarie PR/main kund-UI CI med exakta testbevis, fortsatt separat dokumentär verklig transport-/provenance-/licens-/budgetgranskning och privat read-only värdrapport när Robert är vid privat dator. Varken privat eller jobbdator observerad; ingen faktisk registry-GET, installation, Auth, reaktivering, kunddata eller kostnad. B3/B4/B5/B6/B7/C4 och live-grindar kvar HOLD.

**Omkontroll efter #2225:** verifierad merge till `7aad7b8ae966a7ee1ccb958db2a7cae042fa4728`; compare från `6b3811697914b288ca09fb7e413f7d945e61f432` visar central handover och oberoende PM-035-filer, inga C3-test-, beroende-, B2- eller säkerhetsdoc-ändringar. Tre obligatoriska dokument återlästa, source/data oförändrade. Kandidatens exakta kodblobbar `34e2059927f6c145c796ea243c49c515ff63e84a` / `d372fbc3b4210111e2319853a48ef3ef2a9a51ea` från bevarad HOLD-branch (head `ac852245d2ac2f4a26db96a1d2433b7f424c032c`). Ny lokal körning Node 24.24.0 original 31/31, kandidat 38/38, syntax PASS. Preflight 2026-12-24T21:09:22Z REVIEW exit 2: 23 observerade öppna PR, nio äldre endast central handover, ingen aktuell observerad överlapp eller saknad känd fillista; direkt paginerad listning stabil, tom andra sida, census inte auktoritativt komplett. Unikt tillägg på färsk main bevarar historik; äldre PR orörda, faktisk konfliktfrihet för dem ej påstådd; ny pre/post-publication review, ingen auto-merge eller dispatch.


## 16. SEC-V1-C3-B2-UPSTREAM-PROVENANCE-001 – #2226 CI verifierad och dokumentär källgranskning (2026-12-24)

[#2226](https://github.com/dahlinrobert-lgtm/Skog/pull/2226) verifierad mergad `8cf0e4fa6995cdac7d347c17d99b787a6aa4a07f`. [PR UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51667551456) job 159711620444, [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51667689209) job 159712063245; [PR source](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51667551426) job 159711620425, [main source](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51667689231) job 159712063917: samtliga completed/success. Loggad faktisk checkout `70ccaf0ea9a0bfa62fa4ab5c4cd0e94bc554dfbe` respektive merge-SHA; checker `34e2059927f6c145c796ea243c49c515ff63e84a`, test `d372fbc3b4210111e2319853a48ef3ef2a9a51ea`, UI-workflow `64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70`, source-workflow `3725fcb3df6c25c9775ae25df663359741a1b43` lika på båda exakta checkouter. 218/218 Node, fail 0 och alla sju nya namngivna syntetiska origin-/challenge-plan-testfall 101–107 direkt ok i alla fyra loggar. Ingen DB-run observerad #2226; tidigare DB-bevis kvar. Syntetisk origin-/pull-scope-grind verifierad offline, inte verklig transport.

**B2 dokumentär granskning:** se [B2, senaste källgranskning](SKOGSSIKT_V1_LOCAL_AUTH_HOST_AND_METADATA_B2_2026-12-20.md). Exakt tidigare pinat offentligt upstream taggobjekt/commit/Compose återläst; fyra av fyra valda service/referens-par matchar, upstream Compose deklarerar totalt elva image-rader och får fortsatt aldrig köras oförändrad. Tre av fyra exakta kandidatkälltaggar hittade (Envoy, Auth, PostgREST) med käll-LICENSE från respektive fast commit; DB:s två begränsade versionstaggförsök gav 404, källkoppling ej verifierad. Sju Git-blob SHA-1 beräknade över returnerade UTF-8 bytes inklusive Git-blob-header och matchade; fyra av fyra kandidat-taggar matchade i lokal kontroll, fyra digest null, provenanceVerified=false oförändrat. Detta är dokumentär källidentitet och licenstext, inte etablerad publisher-/imageprovenance, image-SBOM/licens/CVE, signatur, byggkedja eller rättighetsbedömning. Ingen verklig registry-GET, tokenväxling, image/layer/paket, host-/runtimeobservation, SQL/Auth, reaktivering, kunddata eller kostnad. Inget test eller produktionskod ändrat.

**Nästa utvecklingssteg:** avgränsa den verkliga metadata-transportens dokumentära origin/TLS/redirect/challenge/token-/budgetkrav, utan att använda registry; lös källkoppling för DB och verifieringsplan för source-to-image/SBOM/licens, utan att byta image eller använda en alternativ tagg som fallback. Privat värdrapport när Robert är vid privat dator. Separat ägarbeslut före varje live metadataåtkomst/installation/acquisition. B2/B3/B4/B5/B6/B7/C4, S9 live, A01–A04 0/4, F01–F05+C01 0/6, browser 0/8, release HOLD.

**Publicering:** bas `8cf0e4fa6995cdac7d347c17d99b787a6aa4a07f`, 2026-12-24T21:14:03Z preflight HOLD exit 3: aktiv #2227 endast central handover-överlapp; 24 observerade öppna PR, nio äldre endast central handover, direkt metadata/fillistor och upprepad paginerad listning stabil, tom andra sida, census ej auktoritativt komplett. Avgränsade evidensdokument sparas separat, ingen PR eller central handover under HOLD. Ompröva efter #2227 och färsk main; inga andra PR ändras.

**Omkontroll efter #2227:** verifierad merge till `c5df27d60eac1e792e7ea515c1fc840ceae82fa5`; compare från `8cf0e4fa6995cdac7d347c17d99b787a6aa4a07f` visar central handover och oberoende satellit-/laserarkivfiler, inga berörda säkerhets-, test-, workflow- eller kandidatmanifestfiler. Tre obligatoriska dokument återlästa; source/data oförändrade. Exakt sparade evidensdokument från HOLD-branch head `1623ea99c685fa909c8470e10a0559162cccf8a7` bevaras, endast denna omkontroll tillagd. Fem aktuella kod-/test-/workflow-/manifestblobbar matchar tidigare exakta pinnar; återkörd lokal Python-kontroll 7/7 Git-blob SHA-1, 4/4 Compose-ref matchande, 0/4 digestpinnar, provenanceVerified=false, 11 upstream image-rader. Ingen ny registry-GET eller kod-/test-/workflowändring. Preflight 2026-12-24T21:19:50Z REVIEW exit 2: 24 observerade öppna PR, nio äldre endast central handover, ingen aktuell observerad överlapp eller saknad känd fillista; direkt paginerad listning stabil, tom andra sida, census ej auktoritativt komplett. Unikt tillägg på färsk main bevarar tidigare dokumentation; äldre PR orörda, faktisk konfliktfrihet för dem inte påstådd; ny pre/post-publication review. Ingen auto-merge eller dispatch.
