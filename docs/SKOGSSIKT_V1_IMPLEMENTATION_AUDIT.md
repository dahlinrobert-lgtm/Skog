# Skogssikt v1.0 – kodbaserad kundflödesinventering

**Granskad mot:** `main`, commit `36927c61a8d32af09e1476995790118b37a7c614` (2026-11-30)  
**Omfattning:** Kundfrontend, bevakningsområden, matchning, historik/feed, Supabase-gräns och testtäckning.  
**Ändringstyp:** Dokumentation och arkitekturverifiering. Ingen applikationskod, databas eller driftkonfiguration ändrad.

## 1. Sammanfattande bedömning

Skogskoll har en fungerande lokal prototyp för att skapa, spara, redigera, ta bort och förhandsvisa bevakningsområden. Databasmodell, ägarbaserad RLS, PostGIS-matchnings-RPC och server-side worker-/snapshotgrund finns också i repot och har dokumenterade tester i den separata `skogskoll-test`-miljön.

Kundfrontend är däremot inte ansluten till Supabase. Den använder fortfarande LocalStorage och syntetiska observationer. Ingen verifierad kedja finns från en komplett worker-scan via PostGIS-matchning till en kundsynlig aktivitet eller leverans av e-post/push.

**Slutsats:** återanvänd befintlig UI-prototyp, `watch_areas`, `source_observations`, `source_observation_history`, snapshot-envelope och PostGIS-RPC. Nästa tekniska leverans bör vara en avgränsad, autentiserad bevakningsområdesintegration mot `skogskoll-test`, inte en ny datamodell eller parallell insamlare.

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

### Inte anslutet

Granskning av `skogskoll/index.html` fann ingen Supabase-klient, `createClient`, `fetch()`, Authorization-header eller referens till DB-tabellerna `watch_areas`/`alert_events`. Sidan importerar endast `createLocalMatchPreview` från den lokala modulen. Sökning i repot fann endast worker-konfiguration med `SUPABASE_URL` och `SUPABASE_SERVICE_ROLE_KEY`; ingen frontend-variabel eller anon/publishable key-konfiguration hittades. Den syntetiska worker-smoketestkoden kontrollerar hosten `jdfekakdxmltaccslrkp.supabase.co`, men det är inte en färdig eller verifierad browserkonfiguration.

Områden och preferenser sparas med `localStorage`. Matchningsförhandsvisningen läser lokala mock-observationer. Den skickar inga anrop till Supabase och skapar inga aviseringar.

`toDatabaseArea(area, userId)` i `watch-area-preview.mjs` mappar redan radie till GeoJSON Point + `radius_m`, och polygon till GeoJSON-geometri + null `radius_m`. Den är en ren mappningsfunktion, inte en databasadapter; kundsidan anropar den inte och inget `userId` hämtas från en autentiserad session.

### Status per funktion

| Funktion | Status |
|---|---|
| Skapa radie/polygon i prototypen | Implementerat lokalt |
| Lista/redigera/ta bort lokala områden | Implementerat lokalt |
| Geometrivalidering i prototyp | Implementerat, grundläggande |
| Mappa område till DB-format | Ren funktion + enhetstest |
| Autentisering och session | Saknas/inte verifierat i kundfrontend |
| Spara/hämta egna områden i Supabase | Saknas i kundfrontend |
| Kundkarta som visar sparat område | Inte ansluten |
| Kundfeed från riktiga observationer | Inte ansluten |
| E-post/push | Inte anslutet |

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

**Vad denna granskning verifierar:** testernas existens och vad de är skrivna att kontrollera, samt dokumenterade tidigare resultat från `skogskoll-test`.

**Vad denna granskning inte verifierar:** att testerna kördes på den aktuella main-committen, att autentisering fungerar i en riktig webbläsarsession, att kundens CRUD fungerar mot Supabase, eller att hela worker→matchning→feed→leverans fungerar live. GitHub Actions kunde inte startas via den tillgängliga åtgärden i denna granskning.

## 5. Minsta säkra integrationsordning

### Steg A – autentiserad bevakningsområdespersistens (nästa implementation)

1. Bekräfta att testprojektets URL är `https://jdfekakdxmltaccslrkp.supabase.co` (hosten finns i den syntetiska worker-smoketesten) och bestäm hur URL + publik anon/publishable key ska tillföras Pages-klienten utan hemligheter i Git. Ingen service-role-nyckel i klienten. Ingen anon/publishable key hittades i repot.
2. Verifiera auth/sessionflöde i `skogskoll-test`.
3. Lägg till ett litet klient-/repositorylager för `watch_areas`; återanvänd `toDatabaseArea` och befintlig tabell/RLS.
4. Koppla befintliga skapa/lista/redigera/pausa/ta bort-kontroller till CRUD.
5. Behåll lokal prototyp endast som uttryckligt demo-/fallbackläge; blanda aldrig lokala testområden med riktiga kundområden.
6. Lägg till integrationstester för ägare A/B, CRUD, ogiltig geometri, session som saknas/upphör och nätverksfel.

Acceptans: inloggad användare kan skapa, läsa, uppdatera, inaktivera och ta bort egna områden i testinstansen; annan användare kan inte läsa eller ändra dem; inga service-role-hemligheter finns i klientkod eller byggartefakter.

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
