# Skogssikt – teknisk design för entitlements, databas och kund-API

**Datum:** 2026-12-01  
**Status:** Designförslag för granskning – inte implementerat.  
**Bas:** `main` commit `1df75aeefc0d577d953f2fcf34a9343b66a7fa7d`, efter merge av PR #867.  
**Relaterade dokument:** [Produktåtkomstmodell](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md), [inventering av kundytor och åtkomstkontroller](SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md).

## 1. Beslut som designen rekommenderar

1. Använd en gemensam produktkatalog och ett gemensamt behörighetssystem för alla planer och moduler.
2. Låt stabila `module.*`- och `feature.*`-ID:n styra produktfunktioner. UI-sidor och sektioner är inte i sig säkerhetsgränser.
3. Separera kundens entitlement från publiceringsrätt för varje exakt dataset och användningsändamål.
4. Behåll befintliga observations-, scan-, snapshot- och historiktabeller som interna dataplattformskontrakt. Skapa ett kund-API som kontrollerar åtkomst och levererar en avgränsad vy; ge inte browsern direktåtkomst till interna tabeller.
5. Börja med användarbaserade abonnemang. Modellera så att organisationer kan läggas till senare, men bygg inte ett fullständigt organisations-/teamssystem i första versionen.
6. Börja utan entitlement-cache och utan betalningsleverantör. Beräkna behörighet server-side från aktiva tilldelningar; optimera först när mätningar visar behov.
7. Låt saknad, okänd, utgången eller motsägelsefull entitlement eller publiceringspolicy ge avslag. Ett fel i policykontrollen får aldrig ge åtkomst.
8. Reklam/sponsring är ett separat kommersiellt val och får inte påverka entitlement till sakinformation, händelseklassificering eller datakällornas publiceringsstatus.

Detta är rekommenderad design, inte ett godkännande av slutliga priser, produktpaket, rättigheter eller databasändringar.

## 2. Arkitektur och tillitsgränser

```text
Webbläsare
  | Supabase Auth JWT
  v
Kund-API / Edge Functions (verify_jwt=true)
  |-- verifiera användare och indata
  |-- kontrollera feature entitlement
  |-- kontrollera dataset-policy för avsett ändamål
  |-- kontrollera ägarskap/geografiskt scope
  |-- skapa auditbeslut
  v
Intern service-/databasåtkomst
  |-- avgränsad fråga eller godkänd RPC
  |-- returnera endast tillåtet kundresultat
  v
Kundens UI

Worker / ingestion
  | service role + befintliga worker-RPC:er
  v
Interna observationer, historik, scan och snapshotdata
```

### Tillitsgränser

- JWT visar vem som anropar; JWT innebär inte att användaren får en betald funktion eller att ett dataset får visas.
- UI-lås är en presentation. Alla skyddade läsningar och skrivningar ska kontrolleras på serversidan.
- Service-role-nyckeln är en hemlighet för servermiljö och får aldrig skickas till browsern eller loggas.
- Worker-RPC:er och kund-API:er har olika ansvar. Kundtrafik ska inte återanvända worker-RPC:er som är avsedda för ingestion.
- Datapubliceringskontrollen ska ske innan data serialiseras till svar, export, avisering eller cache.

## 3. Föreslagen MVP-datamodell

Namn och kolumner nedan är logiska förslag. De ska jämföras med faktisk schemahistorik och Supabase-konventioner före SQL-migration.

### 3.1 Katalog

| Tabell | Nyckelfält | Funktion |
|---|---|---|
| `product_modules` | `module_key` PK, `name`, `status` | Katalog över kundmoduler |
| `product_features` | `feature_key` PK, `module_key` FK, `status`, `metadata` | Funktioner/capabilities |
| `feature_entitlement_rules` | `feature_key`, `entitlement_key`, `requirement_group` | Uttrycker vilka behörigheter som krävs; samma grupp = AND, separata grupper = OR |

Regler ska vara explicita. Undvik implicit arv från modul till alla funktioner. En modul kan vara ett entitlement i sig när det behövs, men den faktiska API-kontrollen ska knytas till de funktioner som anropas.

### 3.2 Planer, abonnemang och tilldelningar

| Tabell | Nyckelfält | Funktion |
|---|---|---|
| `plans` | `plan_key` PK, `name`, `status`, `billing_interval`, `metadata` | Säljbara planer, inklusive eventuell gratisnivå |
| `plan_entitlements` | `plan_key`, `entitlement_key`, `parameters` | Funktioner som planen ger |
| `subscriptions` | `id`, `user_id`, `plan_key`, `status`, `current_period_start/end`, `provider`, `provider_subscription_id` | Abonnemangshistorik för MVP |
| `subscription_items` | `id`, `subscription_id`, `item_key`, `item_type`, `quantity`, `status` | Basplan och köpta modultillägg som separata rader |
| `entitlement_grants` | `id`, `user_id`, `entitlement_key`, `grant_source`, `source_ref`, `valid_from/to`, `revoked_at`, `metadata` | Spårbara effektiva tilldelningsunderlag |

**Viktiga regler:**

- En användare kan ha högst ett aktivt basabonnemang i MVP. Modultillägg är separata `subscription_items`, inte parallella konton eller helt separata abonnemang.
- En entitlement-grant ska bära ursprung, exempelvis `subscription`, `trial`, `admin_compensation` eller `organisation`. Den får inte skriva över eller radera betalningshistorik.
- Extern betalningsreferens ska vara unik per leverantör där den finns. Webhook-event-ID ska lagras separat och ha unik constraint för idempotens.
- Status ska ha definierade tillåtna värden och övergångar. `active` får inte sättas enbart av klienten.
- Pris och valuta hör hemma i produkt-/prisobjekt eller betalningsleverantörens prisreferens; de ska inte ingå i `feature_key` eller `entitlement_key`.
- Behörighetskontrollen ska använda giltighetsintervall och återkallning, inte enbart en boolesk `is_paid`.

### 3.3 Dataset och publiceringspolicy

| Tabell | Nyckelfält | Funktion |
|---|---|---|
| `dataset_catalog` | `dataset_id` PK, `source_key`, `product`, `endpoint`, `layer`, `coverage_key`, `identity_version`, `status` | Exakt identifiering av datamängden/lager/scope |
| `dataset_publication_policies` | `id`, `dataset_id`, `purpose`, `decision`, `valid_from/to`, `evidence_ref`, `attribution_text`, `scope`, `restrictions`, `reviewed_at` | Versionsbar policy per ändamål |
| `feature_dataset_requirements` | `feature_key`, `dataset_id`, `purpose`, `required` | Dataset som krävs för en viss funktion |
| `access_audit_events` | `id`, `actor_user_id`, `feature_key`, `dataset_id`, `purpose`, `decision`, `reason_code`, `created_at`, `request_id` | Spårbarhet för beslut utan att lagra onödiga kund-/fastighetsuppgifter |

Rekommenderade `purpose`-värden är separata och inte utbytbara:

- `internal_processing`
- `historical_storage`
- `commercial_use`
- `customer_display`
- `derived_display`
- `customer_export`
- `alerts`
- `redistribution`

Beslut bör åtminstone skilja mellan `approved`, `conditional`, `blocked`, `pending` och `expired`. Endast `approved` kan ge åtkomst utan ytterligare villkor. `conditional` kräver att varje villkor kan verkställas och verifieras vid användning; annars neka.

Datasetets identitet måste vara mer precis än myndighetsnamn eller `source_key`. Ett dataset kan ha flera lager, produktversioner, geografiska scope eller avtalsvillkor. Befintliga snapshot-envelope-fält (`source`, `product`, `endpoint`, `layer`, `coverage_key`, `identity_version`, `customer_visibility`, `rights_evidence_ref`) är möjliga mappningsunderlag men är inte i sig en aktiv publiceringspolicy.

### 3.4 Principalmodell

För MVP används `user_id` som ägare/mottagare eftersom den befintliga kundappen och `watch_areas` redan bygger på `auth.users`. Undvik en abstrakt principal-tabell om den inte behövs i första leveransen.

Förbered en senare organisationsmodell genom att:
- inte bädda in användar-ID i `entitlement_key`,
- hålla grant-ursprung och mottagare separata,
- undvika att anta att ett abonnemang alltid ska delas mellan flera användare.

När företagskonton blir aktuella läggs `organisations`, medlemskap och principal-baserade grants till genom separat migration och säkerhetsgranskning. Dela inte automatiskt privata fastighetsområden inom en organisation.

## 4. Entitlement-beslut – server-side algoritm

För varje skyddad funktion ska backend utföra följande i en enda gemensam kontrollmodul eller gemensam RPC-tjänst:

1. Validera JWT och fastställ `auth.uid()`. Saknad/ogiltig identitet ger `401`.
2. Slå upp `feature_key`. Okänd eller avstängd funktion ger avslag.
3. Hämta funktionens entitlement-regler. Saknad eller tvetydig regelkonfiguration ger avslag.
4. Beräkna giltiga grants för användaren vid aktuell server-tid. Kontrollera abonnemangsstatus, period, återkallning och grant-ursprung.
5. Utvärdera AND/OR-reglerna explicit. Saknad behörighet ger `403` med stabil, icke-känslig `reason_code`.
6. För varje dataset som behövs: verifiera datasetidentitet, policy för exakt `purpose`, giltighetstid, geografiskt scope, attribution och övriga verkställbara villkor.
7. Verifiera ägarskap och geografiskt scope för bevakningsområdet. En entitlement får aldrig ge tillgång till en annan användares fastigheter.
8. Hämta endast de poster som passerat samtliga kontroller.
9. Registrera beslut och nödvändiga policy-/katalogversioner i auditloggen.
10. Returnera minsta nödvändiga kundrepresentation. Inkludera attribution där det krävs.

Ett positivt beslut för ett ändamål får inte återanvändas för ett annat. Exempelvis innebär `historical_storage=approved` inte att `customer_display` eller `customer_export` är godkänt.

### Exempel på svarskoder

| Situation | HTTP | Stabil orsakskod |
|---|---:|---|
| Ingen/ogiltig session | 401 | `authentication_required` |
| Funktionen okänd/inaktiv | 403 | `feature_unavailable` |
| Entitlement saknas/har gått ut | 403 | `entitlement_required` |
| Dataset saknar publiceringsgodkännande | 403 | `dataset_not_publishable` |
| Policy är utgången eller kan inte läsas | 503 eller 403 | `publication_policy_unavailable` |
| Område tillhör annan användare | 404 | `watch_area_not_found` |
| Tekniskt fel i intern datatjänst | 503 | `data_service_unavailable` |

Läck inte om ett annat användarkonto, fastighetsområde eller skyddat dataset existerar.

## 5. Kund-API – föreslagen uppdelning

Börja med få, tydliga Edge Functions. Exakta namn och payloads ska fastställas vid implementation.

| Funktion | Metod | Ansvar | Åtkomst |
|---|---|---|---|
| `customer-watch-areas` | GET/POST/PATCH/DELETE | Egna bevakningsområden | JWT + RLS/ägarkontroll |
| `customer-feed` | GET | Personligt geografiskt händelseflöde | JWT + feature entitlement + dataset policy + ägarskap |
| `customer-history` | GET | Kundens tillåtna historik | JWT + feature entitlement + dataset policy |
| `customer-alert-preferences` | GET/PUT | Kundens aviseringsval | JWT + ägarskap; leveransfunktion kontrolleras separat |
| `customer-place-search` | POST | Kontrollerad sökning mot Ortnamn | JWT + rate limit + exakt datakällspolicy + attribution |

`customer-watch-areas` kan fortsätta använda befintlig RLS-begränsad tabellåtkomst om befintliga CRUD-anrop är säkra och testade. Feed och history ska inte fråga interna tabeller direkt från browsern.

För första feed-versionen bör API:t:
- ta emot ett bevakningsområdes-ID och begränsade filter/paginering,
- hämta ägarverifierat område,
- kontrollera funktionen `feature.forest.feed`,
- kontrollera publiceringspolicy för alla källor/dataset som ingår,
- göra geografisk matchning på serversidan,
- returnera normaliserade händelseobjekt med källa, tid, status och attribution,
- aldrig returnera interna scan-ID:n, service-diagnostik, opublicerade råattribut eller andra kunders data.

Den befintliga worker-RPC:n `skogskoll_match_observations` är service-role-begränsad och är inte automatiskt ett kund-API. Den kan användas internt efter att Edge Function har verifierat användare, område, entitlement och publiceringspolicy, men detta kräver separat granskning av SQL-funktionens exakta åtkomstväg och dataminimering. Skapa hellre en separat kundorienterad query/RPC om den befintliga workerfunktionen ger för bred data.

## 6. RLS- och privilegieringsmatris

Principen är minsta privilegium. RLS och SQL-grants är två separata lager; båda måste vara rätt.

| Tabellkategori | anon | authenticated | service_role / worker |
|---|---|---|---|
| `watch_areas` | Inga grants | Ägarstyrd CRUD via befintlig policy | Endast nödvändiga serveroperationer |
| `alert_events` | Inga grants | Ägarstyrd SELECT; skrivning endast via betrodd server | Leverans-/workeråtkomst enligt behov |
| `push_subscriptions` | Inga grants | Ägarstyrd CRUD enligt befintligt flöde; granska om klienten verkligen behöver alla operationer | Push-worker |
| Katalogtabeller | Inga grants | Ingen direkt åtkomst i första MVP | Server/API-läsning; kontrollerade adminändringar |
| Planer/entitlements | Inga grants | Ingen direkt skrivning; eventuell begränsad läsning av egen plan via API | Server-/webhookstyrd skrivning |
| Abonnemang och betalning | Inga grants | Ingen direkt skrivning; egen status via API | Verifierade webhook-/adminprocesser |
| Dataset/publiceringspolicy | Inga grants | Ingen direkt åtkomst | Serverläsning; begränsad admin-/deployprocess |
| Observationer, historik, scan och snapshots | Inga grants | Inga grants | Worker/RPC och server-API endast med explicit kontroll |
| Auditlogg | Inga grants | Ingen direkt åtkomst | Append-only serverwrite; begränsad granskarläsning |

Detaljer som måste fastställas före migration:
- Om Edge Functions använder användar-JWT-klient för RLS-frågor eller service-role-klient efter explicit kontroll.
- Om servern ska ha en begränsad SQL-roll för läsning i stället för bred service role.
- Om audit ska vara append-only via RPC och hur retention/åtkomst ska styras.
- Om befintlig `push_subscriptions` CRUD från klienten ska minskas till en smalare RPC/Edge Function.
- Exakta policies för nya tabeller och sekvenser.

## 7. Betalning, moduler och reklam

### Betalningsintegration – senare fas

Betalningsleverantören ska vara utbytbar. Spara leverantörens kund-/abonnemangs-ID som externa referenser, men låt den interna plan- och entitlement-katalogen vara produktens auktoritativa modell.

Webhookflödet ska:
- verifiera signatur innan payload behandlas,
- spara leverantörens event-ID med unik constraint,
- vara idempotent vid upprepade leveranser,
- hantera händelser som kommer i fel ordning genom att hämta aktuell leverantörsstatus eller jämföra sekvens/tid,
- inte aktivera entitlement på klientens bekräftelsesida,
- logga och hantera återbetalning, chargeback, uppsägning och misslyckad betalning med definierade grace-perioder.

Ingen betalningsleverantör väljs i denna design.

### Modulär prissättning

En gemensam abonnemangsbas med `subscription_items` för tillägg ger stöd för freemium, en introduktionsplan och senare modulpriser. Priserna 79 kr/mån och eventuella tillägg är kommersiella hypoteser och ska inte hårdkodas i databasschemat.

### Reklam

Reklam-/sponsringspreferens är separat från `module.*` och `feature.*`. Om vissa planer ska vara reklamfria kan planens kommersiella metadata styra en separat `ad_policy` eller ett dedikerat ad-free entitlement. Annonsvisning får aldrig användas som villkor för sakdata eller påverka händelseflödet. Annonsörer ska inte få tillgång till bevakningsområden eller personliga fastighetsdata.

## 8. Hotmodell och felmoder

| Risk | Skydd |
|---|---|
| Klienten tar bort UI-lås eller anropar endpoint direkt | Server-side entitlement-kontroll för varje anrop |
| Användare ändrar watch-area-ID | Ägarskapskontroll före query; generiskt 404 |
| Betald användare får opublicerat dataset | Separat policykontroll per dataset och purpose; fail-closed |
| Policy saknas, är gammal eller otillgänglig | Avslag; aldrig implicit allow |
| Service-role läcker till browser/logg | Endast Edge Function secrets; secret scanning och loggredigering |
| Manipulerad/upprepad betalningswebhook | Signaturverifiering, idempotensnyckel, state machine |
| Entitlement-cache är inaktuell | Ingen cache i MVP; senare kort TTL + invalidation och max-age |
| Cross-user data leakage i PostGIS-matchning | Ägarskap kontrolleras innan matchning; integrationstest med två användare |
| Otillåten export eller avisering kringgår policy | Samma policyfunktion för feed, history, export, email och push |
| Attribution försvinner i UI eller notifiering | Attribution är del av API-resultat/policy och testas i varje kanal |
| Ofullständig datainsamling ser ut som borttagning | Behåll befintlig scan-/snapshot-integritetsmodell; publicera inte osäkra slutsatser |

## 9. Teststrategi före implementation

### Unit-/policytester

- Aktivt, utgånget, återkallat och saknat grant.
- AND-/OR-regler, modultillägg och överlappande grants.
- `approved`, `conditional`, `blocked`, `pending`, `expired`.
- Purpose mismatch: historik godkänd men kundvisning nekad.
- Attribution krävs men saknas.
- Geografiskt scope matchar inte bevakningsområdet.
- Policyserver/databasfel ger avslag.

### RLS-/API-integrationstester

- Två användare kan aldrig läsa varandras bevakningsområden, händelser eller pushuppgifter.
- Anonym användare kan inte läsa kund- eller interna tabeller.
- Autentiserad användare kan inte läsa interna observations-/snapshot-tabeller direkt.
- Direkt Edge Function-anrop utan entitlement nekas även om UI:t visar funktionen.
- Aktiv entitlement men blockerad datasetpolicy nekas.
- Tillåten entitlement och policy ger endast avgränsade poster för egna områden.
- Feed, history, export och alerts använder samma policyfunktion.
- Service-role-nyckel förekommer inte i byggda klientresurser eller svar.

### Betalningstester – senare

- Dubblettwebhook, fel ordning, misslyckad betalning, uppsägning, återbetalning och chargeback.
- Avslutat abonnemang tar bort framtida åtkomst men raderar inte historik eller originaldata.
- Introduktionspris och befintliga kunders grandfathering påverkar inte stabila entitlement-ID:n.

Alla integrationstester ska använda syntetiska konton och data. Testa inte genom att ändra riktiga kunders abonnemang eller produktionsdata.

## 10. Föreslagen implementeringsordning

| Steg | Leverans | Godkännandekriterium |
|---|---|---|
| 0 | Designgranskning | Tabeller, API-gränser, RLS och policysemantik godkända |
| 1 | Katalogseeds | Stabil modul-/feature-katalog; inga kundlås ännu |
| 2 | Datasetkatalog/policy | Exakta dataset och purpose har evidensbaserad status; okända nekas |
| 3 | Entitlement-tabeller och evaluator | Unit-tester och deny-by-default verifierade |
| 4 | Kund-API för feed/history | JWT, ägarskap, entitlement och publiceringspolicy testade |
| 5 | UI-koppling | Låsta funktioner speglar serverbeslut; ingen säkerhet i UI ensamt |
| 6 | Betalning | Först efter end-to-end-test av hela behörighetskedjan |
| 7 | Pilot | Uttryckligen godkända dataset, syntetiska testkonton och verifierad drift |

### Vad som uttryckligen inte ska göras nu

- Ingen migration eller SQL ska köras i Supabase.
- Inga nya RLS-policies eller grants ska läggas till.
- Ingen befintlig worker-RPC ska öppnas för `authenticated`.
- Ingen betalningsleverantör eller webhook ska anslutas.
- Inga prisnivåer ska hårdkodas.
- Ingen kundvisning av nya datakällor ska aktiveras med stöd av enbart denna design.

## 11. Öppna beslut före implementation

1. Ska första kund-API:t implementeras som Edge Functions med service-role efter explicit kontroll, eller via användar-JWT och strikt RLS där det är möjligt?
2. Ska `watch_areas` fortsätta vara direkt klientåtkomlig via befintlig RLS, eller flyttas till ett smalare kund-API?
3. Vilka v1.0-funktioner ska faktiskt vara fria respektive betalda? Föreslagna ID:n är ännu inte slutligt godkända.
4. Vilka exakta dataset/lager ska ingå i första kundflödet och vilka rättighetsbeslut/evidens finns för respektive `purpose`?
5. Ska reklamfrihet vara en planegenskap eller ett separat entitlement?
6. Vilken betalningsleverantör och vilka regler för grace period, återbetalning och uppsägning ska gälla?

**Rekommenderat nästa steg efter denna design:** genomför en separat hotmodell-/RLS-granskning av föreslagen kund-API-väg och fastställ första datasetets publiceringspolicy. Därefter kan en minimal schema-migration och testsvit tas fram för separat godkännande.
