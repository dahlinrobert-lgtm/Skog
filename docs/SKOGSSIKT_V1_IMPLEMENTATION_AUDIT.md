# Skogssikt v1.0 – kodbaserad kundflödesinventering

**Granskad mot:** `main`, efter PR #829 (merge commit `7e7619431a8ea90f411a200986a31a77716b1475`) den 2026-11-30  
**Omfattning:** Kundfrontend, Auth/CRUD, bevakningsområden, worker/ingestion, matchning, historik/feed, rättigheter och testtäckning. Se även [verifierbar v1.0-specifikation](SKOGSSIKT_V1_SPECIFICATION.md).  
**Ändringstyp:** Dokumentation och arkitekturverifiering. Ingen applikationskod, databas eller driftkonfiguration ändrad.

## 1. Sammanfattande bedömning

Skogssikt har nu ett kundflöde med Supabase Auth och ett repository för autentiserad CRUD mot den befintliga `watch_areas`-tabellen. Ägargränsen bygger på Auth-sessionen och befintlig RLS. PR #828 är mergad; Customer UI tests #634 och source probe #324 passerade på PR-head. PR #829 har därefter uppdaterat dokumentationen.

Detta är en teknisk grund, inte en verifierad livekundtjänst. Supabase Dashboard-konfiguration, live Auth, e-postbekräftelse, faktisk CRUD och isolering mellan två riktiga konton återstår. Bevakningsområdenas "Visa i kartan" är ännu en statusplatshållare; ingen riktig kundkarta finns.

Kundens dag-för-dag-flöde är ett tomt/frånkopplat skal. Lokal syntetisk matchningspreview och lokala aviseringspreferenser finns kvar, men ingen riktig kundfeed, historisk matchning eller e-post-/pushleverans är ansluten.

Serverbaserad ingestion, append-only observation history, snapshot-envelope och en service-role-begränsad PostGIS-RPC finns. Worker-körvägen är manuell och opt-in, inte schemalagd. RPC:n matchar nuvarande observationer men skapar inte kundhändelser. Den historiska feeden kräver en server-side läsmodell som återanvänder befintliga historik- och snapshotstrukturer.

**Lanseringsspärr:** källstatusrapporten anger 0 källor uttryckligen godkända för kundvisning. Skogsstyrelsens avverkningsanmälningar väntar fortfarande på lagerkontroll. Inga verkliga avverkningsanmälningar får visas eller aviseras innan exakt produkt/lager har dokumenterat godkännande.

## 2. Kundfrontend – verifierat nuläge

Granskade filer:

- `skogskoll/index.html`
- `skogskoll/src/watch-area-preview.mjs`
- `skogskoll/src/geometry-match.mjs`
- `skogskoll/assets/css/tokens.css`
- `skogskoll/assets/css/app-shell.css`
- `skogskoll/tests/customer-ui.test.mjs`
- `skogskoll/tests/watch-area-preview.test.mjs`
- `skogskoll/tests/geometry-match.test.mjs`

### Finns i kundsidan

- Formulär för radiebevakning och GeoJSON Polygon/MultiPolygon.
- Validering av koordinater, polygonringar och radie (100–100 000 meter i DB-mappningen).
- Lokal CRUD-liknande hantering: skapa, lista, redigera, visa och ta bort bevakningsområden.
- Lokal lagring av aviseringspreferenser.
- Syntetiska testobservationer och lokal matchningsförhandsvisning.
- Dag-för-dag-flöde med tydlig tom-/frånkopplad status.
- Kundnavigation utan länkar till interna Skog-sidor.
- Delade CSS-token och app-shell-stilar har redan införts.

### Anslutet efter PR #828

- Supabase JS `2.86.0` laddas från versionspinnad ESM-import.
- Kundklienten använder projektets publishable key; ingen service-role-nyckel finns i klienten.
- E-post/lösenordsregistrering, inloggning, sessionsåterställning och utloggning finns.
- `createWatchAreaRepository` hanterar list/create/update/delete mot `watch_areas`.
- `user_id` hämtas via `auth.getUser()`; RLS är den auktoritativa ägargränsen.
- Kundens sparade bevakningslista hämtas från databasen efter inloggning.

### Fortfarande inte anslutet eller liveverifierat

- Dashboardinställningar för Email-provider/signup, Site URL, redirect allowlist och e-postbekräftelse har manuellt verifierats 2026-11-30; se `SKOGSKOLL_SUPABASE_AUTH_SETUP.md`.
- Live signup/login/session/CRUD mot `skogskoll-test` och tvåkontos-RLS är fortfarande inte verifierade.
- Kundkarta: "Visa i kartan" visar endast ett statusmeddelande.
- Kundfeed: dag-för-dag-vyn visar ett tomt läge; ingen feed-API eller server-side läsmodell finns.
- Historik: lokal syntetisk preview, inte verkliga historikposter.
- E-post/push: lokala önskemål, ingen leverans.
- Pausa/återaktivera bevakning: databasen har `enabled`, men kundgränssnittet saknar en färdig kontroll.

Lokal matchningspreview och lokala preferenser ska hållas åtskilda från serverlagrade bevakningsområden. Demoobjekt får aldrig blandas in i kundens riktiga lista eller feed.

### Status per funktion

| Funktion | Status |
|---|---|
| Skapa radie/polygon i prototypen | Implementerat lokalt |
| Lista/redigera/ta bort lokala områden | Implementerat lokalt |
| Geometrivalidering i prototyp | Implementerat, grundläggande |
| Mappa område till DB-format | Ren funktion + enhetstest |
| Autentisering och session | Implementerat i klientkod; liveinställningar ej verifierade |
| Spara/hämta egna områden i Supabase | Repository + UI-koppling implementerad; live CRUD ej verifierad |
| Kundkarta som visar sparat område | Inte implementerad; statusplatshållare |
| Kundfeed från riktiga observationer | Inte implementerad; tomt flöde |
| E-post/push | Inte anslutet; lokala preferenser endast |

## 3. Databas och integrationsgränser

Granskade `skogskoll/db/schema.sql` och migrationerna 004 och 006 samt befintlig arkitekturdokumentation.

### Bevakningsområden

`public.watch_areas` innehåller `user_id`, `name`, `geom`, `radius_m`, `enabled`, `created_at` och `updated_at`. RLS-policy begränsar CRUD till rader där `auth.uid() = user_id`. Migration 006 ger `authenticated` CRUD-privilegier; `anon` får inga tabellprivilegier.

Detta är tillräcklig grund för att ansluta den befintliga prototypens områdehantering. Klienten måste använda en riktig autentiserad Supabase-session. `user_id` ska härledas från sessionen och skyddas av RLS, inte betraktas som ett betrott värde från formuläret.

### Matchning

Migration 004 tillhandahåller `skogskoll_match_observations(watch_area_id, since)`, en read-only, `service_role`-begränsad RPC:

- Radie: `ST_DWithin` med geography och meter.
- Polygon/MultiPolygon: `ST_Intersects`.
- Endast aktiva bevakningsområden och aktiva observationer med geometri.

RPC:n returnerar matchande nuvarande `source_observations`. Den skapar inte events eller alerts och är inte exponerad för `authenticated`. Det är korrekt att behålla den som server-side matchningsprimitiv; webbläsaren ska inte få worker-/service-role-behörighet.

### Historik och aktivitetsflöde

Befintlig modell skiljer på `source_observations` (current state) och append-only `source_observation_history`. Historikens eventtyper omfattar `baseline`, `inserted`, `changed` och `unchanged`; unchanged skapar inte ny historikrad. Snapshot-envelope är separat från kundhändelse och håller `customer_visibility` fail-closed som `not_assessed` när rättighetsevidens saknas.

Viktig integrationslucka: matchnings-RPC:n läser nuvarande observationer, inte historikradernas geometri vid respektive observationstid. Den räcker därför inte ensam för ett historiskt aktivitetsflöde. En kundfeed behöver en server-side läsmodell/RPC som kopplar historikens relevanta händelser till kundens aktiva bevakningsområden och bevarar händelsetid, första upptäckt, källans datum, snapshot-/run-evidens och rättighetsgrind. Den ska härledas från befintlig historik och inte skapa en parallell sanningskälla.

### Alert events

`alert_events` har `user_id`, `watch_area_id`, `source_observation_id`, kanal, eventtyp, leveranstid/status och unikhetsregel per användare/område/observation/kanal/eventtyp. Authenticated har endast SELECT enligt migration 006.

Tabellen är i nuläget en kanal-/leveransorienterad alertmodell, inte ett komplett aktivitetsflöde: den har ingen separat läs-/oläststatus eller komplett kundhändelsepayload, och samma logiska händelse kan representeras av en rad per kanal. Ingen worker har verifierats skapa dessa rader från matchningsresultat. Återanvänd den för leveransstatus när leveransflödet byggs, men behandla den inte utan vidare som kundens enda feedmodell.

## 4. Tester och verifieringsgränser

Befintliga testfiler täcker:

- `customer-ui.test.mjs`: navigation, kundsidans feed-placeholder och att kartförhandsvisning inte öppnar intern Skog-karta.
- `watch-area-preview.test.mjs`: lokal matchning samt mappning av radie/polygon till DB-format och avvisning av vissa ogiltiga värden.
- `geometry-match.test.mjs`: lokal geometrisk förhandsmatchning.
- `watch-area-matching.sql`: PostGIS-matchning i databastest.
- `api-grants-rls.sql`: behörigheter och ägarisolering.
- `smoke-atomic-ingestion.sql`: atomisk worker-/snapshotpersistens.

Workflow `.github/workflows/skogskoll-source-probe.yml` kör `node --test skogskoll/tests/*.test.mjs`, SQL-strukturkontroller och syntaxkontroll av kundsidans inline-script, utöver read-only källprober.

**CI verifierad för PR #828:** Customer UI tests #634 och Skogskoll source probe #324 avslutades `success` för PR-head `50bdaed4d7e33ce13f5111e0ab80a98f83bfebb0`. PR #828 mergades i commit `7f23a8f2ef9e591ac0e950894340e798f28d0131`.

**Verifieringsgräns:** dessa CI-resultat och mockade repositorytester bevisar inte live Auth, Dashboard-konfiguration, e-postbekräftelse, live CRUD eller tvåkontos-RLS. Befintligt SQL-test kontrollerar grants, ägarbaserad läsning och nekad främmande INSERT i en transaktion, men inte fullständigt tvåkontos UPDATE/DELETE i den hostade miljön. Worker-/DB-tester och dokumenterade tidigare smoke-resultat är inte bevis för en aktiv schemalagd ingestion eller kundfeed.

## 5. Minsta säkra integrationsordning

### Steg A – slutför liveverifiering och kundens områdeshantering

PR #828 har implementerat auth och CRUD i koden. Nästa steg är inte att skapa ett nytt repository eller en ny tabell, utan att verifiera den befintliga integrationen:

1. Dashboardinställningarna är manuellt verifierade; använd `SKOGSKOLL_SUPABASE_AUTH_SETUP.md` som registrerad konfiguration.
2. Genomför live signup/login/confirmation/logout och faktisk list/create/update/delete i `skogskoll-test`.
3. Testa två separata användare: A får inte läsa, uppdatera eller ta bort B:s bevakningar; testa även främmande INSERT och omvänd riktning.
4. Komplettera UI och tester för paus/återaktivering via befintligt `enabled`-fält, flera bevakningar, session som saknas/upphör, nätverksfel och delete utan träff.
5. Behåll lokal syntetisk preview separat och märk testläget tydligt.

Acceptans: live auth och CRUD fungerar i testmiljön, ägarisolering är bevisad med två konton, och inga service-role-hemligheter exponeras i klient eller browsertrafik.

### Steg B – kundfeedens läsmodell

1. Specificera feedens fält och semantik mot `SKOGSKOLL_CHANGE_FEED_CONTRACT.md`.
2. Återanvänd `source_observation_history`, `snapshot_envelopes`, `watch_areas` och befintlig PostGIS-funktion där de passar.
3. Utred server-side historisk geometri-/tidsmatchning och rättighetsgrind innan feed-RPC skapas.
4. Skilj `baseline` från senare `inserted`; tyst baslinje.
5. Ingen frånvaro eller delta-`removed` blir kundhändelse utan separat evidens.
6. Lägg till tester för A/B/A, ändrad geometri, flera områden per observation, dubbletter, scope-/snapshot-inkomparabilitet och nekad kundvisning.

### Steg C – aviseringar (senare och separat grind)

Koppla inte e-post/push förrän feedens händelser är verifierade, rättigheter bedömda och idempotent leverans/retry testats. `alert_events` och `push_subscriptions` är databasgrund, inte bevis för fungerande leverans.

## 6. Rättighets- och lanseringsgrind

Snapshot-envelope för avverkningsanmälningar sätter fortfarande `customer_visibility=not_assessed` och `rights_evidence_ref=null`. Teknisk åtkomst, fullständig snapshot och PostGIS-matchning är inte ett rättighetsbesked. Ingen kundvisning eller kundavisering av denna källa ska aktiveras innan bedömning för exakt produkt/lager, lagring, bearbetning, historik, attribution och distribution är dokumenterad.

## 7. Arkitekturpassning

| Behov | Beslut |
|---|---|
| Spara bevakningsområden | Återanvänd `watch_areas` + RLS; bygg endast klientintegration |
| Geometrisk matchning | Återanvänd migration 004/PostGIS på serversidan |
| Källhistorik | Återanvänd `source_observation_history` |
| Snapshot-/fullständighetsbevis | Återanvänd `snapshot_envelopes` och befintlig worker |
| Kundens aktivitetsflöde | Ny läsmodell/RPC kan behövas; bygg först efter kontrakts- och historikmappning |
| E-post/push | Återanvänd `alert_events`/`push_subscriptions` som grund; leveransmotor saknas |
| Insamling | Återanvänd befintlig worker; ingen parallell collector |



## Supabase Auth och kundflöde – uppföljning 2026-11-30

En separat utvecklingsgren implementerar Supabase Auth och CRUD för kundens bevakningsområden. Kodändringen återanvänder befintlig `watch_areas`-tabell, migration 006 och ägar-RLS; ingen parallell tabell eller insamlingspipeline skapas. Klienten använder en publik publishable key och härleder `user_id` från Auth-sessionen.

Detta är ännu inte en verifierad liveintegration. Auth-provider, signup, e-postbekräftelse och redirect-URL måste kontrolleras i Supabase Dashboard. Två separata testkonton måste sedan bevisa att användare A inte kan läsa, ändra eller ta bort användare B:s bevakningar. Ingen källmatchning, historikvisning eller kundavisering aktiveras.


## Efter merge av PR #828 – status 2026-11-30

PR #828 är mergad i `main` (merge commit `7f23a8f2ef9e591ac0e950894340e798f28d0131`). GitHub Actions för PR-head avslutades med success: Skogskoll customer UI tests #634 och Skogskoll source probe #324.

Detta verifierar automatiserade tester och source probe, men inte Supabase Auth-konfiguration i Dashboard eller live-CRUD/RLS med två separata användare. Dessa livekontroller är fortsatt obligatoriska före kundpilot. Kundvisning av avverkningsanmälningar och kundaviseringar är fortsatt avstängda.


## 7. Uppdaterad v1.0-specifikation (2026-11-30)

Den sammanhållna, verifierbara kravbilden finns i [SKOGSSIKT_V1_SPECIFICATION.md](SKOGSSIKT_V1_SPECIFICATION.md). Den skiljer mellan:
- befintlig kundkonto-/bevakningsområdesimplementation,
- worker och källornas fullständighet,
- historisk matchning och kundfeed,
- rättighetsgrind för exakt produkt/lager,
- kart-, historik- och aviseringsfunktioner,
- lanseringsacceptans och ordningsföljd.

Viktigaste beslutet är att ingen riktig avverkningsanmälan får visas i kundflödet innan källstatus och snapshot-envelope har uttryckligt godkännande. Den nuvarande källstatusrapporten anger noll godkända källor för kundvisning.
