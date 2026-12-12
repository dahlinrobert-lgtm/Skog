## 2026-12-12 – Uppdaterad liveinventering efter PR #1289

**Underlag:** GitHub main efter PR #1289 samt live read-only inventering av enda anslutna Supabase-projektet `skogskoll-test` (`jdfekakdxmltaccslrkp`). Ingen kod, databas, policy, secret eller kundkonfiguration ändrades.

- Kundwebben är fortsatt en statisk HTML-app på GitHub Pages. Supabase Auth/publishable key används i browsern; bevakningsområden hanteras av `watch-area-repository.mjs` och ägar-RLS.
- Liveprojektet är `ACTIVE_HEALTHY`, PostgreSQL 17.12, region `eu-west-1`. Projektlistan innehöll endast `skogskoll-test`; separat produktionsmiljö är inte identifierad.
- Endast Edge Function `search-ortnamn` finns aktiv (version 1, `verify_jwt=true`). Den läser en privat Luleå-testpartition från Supabase Storage och är inte ansluten till kund-UI eller Azure.
- Ingestion-worker `run-scan.mjs` är manuell/opt-in, direkt ArcGIS → Supabase och inte schemalagd. Den använder server-side service-role/RPC; den läser inte Azure.
- Ingen nationell avverkningspayload finns i Supabase. Live-radantal: `watch_areas=0`, `source_observations=2`, `source_observation_history=3`, `snapshot_envelopes=4`, `poll_runs=4`, `scan_sessions=4`.
- Supabase Storage har en privat bucket `reference-data`; ingen Azure-anslutning eller Azure-reader finns verifierad i Edge Function-koden.
- Live Security Advisor visar kritisk RLS-avvikelse på `public.spatial_ref_sys` (RLS av, anon/authenticated har SELECT/INSERT/UPDATE/DELETE). PR #875 har mergat migration 007 med RLS + read-only SELECT-policy, men dokumenterat liveförsök misslyckades med `42501 must be owner of table spatial_ref_sys` eftersom tabellen ägs av `supabase_admin` som del av PostGIS-extensionen. Dagens liveinventering bekräftar att migrationen inte är tillämpad. Begär plattformsstödd lösning; kringgå inte extensionägarskapet. Se `docs/SKOGSSIKT_SECURITY_REVIEW.md`.
- Supabase migrationslistan rapporterar endast `20261130223123 create_private_reference_data_bucket`, trots fler liveobjekt; migrationslistan är inte en fullständig schemahistorik.

**Målbeslut för nationell läsning:** separat Azure Functions HTTP API med system-assigned Managed Identity och endast reader på en ny privat curated serving-container. Supabase ska fortsatt vara användar-/kunddatagräns; API:t validerar användar-JWT och läser kundens bevakningsområde genom befintlig RLS. Råarkivet ska inte exponeras. Serving-lager, fältallowlist och spatial partitionering måste designas och benchmarkas innan provisionering.

Fullständiga detaljer: `docs/NATIONAL_HARVEST_SERVICE_RUNTIME_INVENTORY.md`.

---

# Skogssikt – inventering av kundytor och åtkomstkontroller

**Inventeringsdatum:** 2026-12-12 (uppdaterad liveinventering; historiska observationer behålls nedan)  
**Underlag:** GitHub `main` vid commit `8c14c7ad5f6cdcb18673c653035f7706bd3b904d` samt read-only-inventering av Supabase-projektet `skogskoll-test` (`jdfekakdxmltaccslrkp`).  
**Status:** Inventering genomförd. Ingen kod, databas, policy, Edge Function eller kundkonfiguration har ändrats.

## 1. Sammanfattning

Skogssikt har en fungerande kundprototyp med autentisering och CRUD för bevakningsområden i en Supabase-testmiljö. Den primära händelseytan, historik och aviseringar är däremot fortfarande frånkopplade eller lokala prototyper.

Det finns ännu ingen implementerad produktkatalog, abonnemangsmodell eller entitlement-kontroll. Det finns inte heller någon fullständig databasmodell för publiceringsbeslut per dataset. De befintliga fälten `customer_visibility` och `rights_evidence_ref` i snapshot-envelope är metadata/proveniens och utgör inte ensamma en kundpubliceringspolicy.

**Viktig miljöavgränsning:** Den anslutna Supabase-organisationen visar ett projekt, `skogskoll-test`. Ingen separat produktionsmiljö kunde identifieras i den anslutna projektlistan. Resultaten nedan gäller därför testprojektet och kan inte användas som bevis för en eventuell separat produktionsmiljö.

## 2. Kundapplikationens ytor

Kundapplikationen är en enda HTML-baserad sida i `skogskoll/index.html`, publicerad som `docs/skogskoll/index.html`. Navigationen använder ankare till sektioner, inte separata routes. Följande UI-ID:n är befintliga HTML-identiteter; de nya namespacade ID:na är föreslagna produktidentiteter enligt access-modellen.

| Föreslaget stabilt ID | Befintligt HTML-ID | Innehåll | Verifierad funktion |
|---|---|---|---|
| `page.customer_app` | – | Kundappens enda sida/appskal | Prototyp |
| `section.activity_feed` | `flow` | Dag-för-dag-flöde, datumval, snapshotstatus | Endast presentationsskal; inga snapshots/händelser anslutna |
| `section.watch_areas.editor` | `watch-areas` | Skapa/redigera radie eller GeoJSON-polygon | Supabase CRUD i testmiljö |
| `section.watch_areas.list` | `saved-areas` | Lista, redigera, visa och ta bort sparade områden | Supabase-data via inloggat konto |
| `section.history` | `history` | Historik, upptäckter och lokal matchningsdemo | Endast syntetiska/lokala testposter |
| `section.account` | `account` | Konto, inloggning, lösenordsåterställning och aviseringsval | Auth-flöden finns; aviseringsval sparas lokalt |
| `section.map` | `map-preview` | Leaflet-karta för valt bevakningsområde | Visar bevakningsgeometri; inga händelselager anslutna |

Sidan visar uttryckligen TESTLÄGE och anger att händelseflöde, riktig datainläsning och larm är avstängda. Det är viktigt att behålla den tydligheten tills produktionsflödet är verifierat.

## 3. Funktioner mappade mot föreslagna feature-ID:n

| Föreslaget feature-ID | Modul | Nuläge | Entitlement-rekommendation |
|---|---|---|---|
| `feature.account.authentication` | `module.core` | Registrering, inloggning, utloggning och sessionshantering finns | Grundläggande kontofunktion; normalt inte separat betald |
| `feature.account.password_recovery` | `module.core` | Kod finns för återställningsbegäran och lösenordsbyte; faktisk e-postleverans och end-to-end-byte behöver verifieras | Grundläggande kontofunktion; normalt inte separat betald |
| `feature.forest.watch_areas` | `module.forest` | Skapa, läsa, uppdatera och ta bort bevakningsområden i testdatabasen | Kandidat för kärnbehörighet, inte en separat liten tilläggsfunktion |
| `feature.forest.watch_area_map_preview` | `module.forest` | Lokal kartvisning av bevakningsgeometri | Ingår naturligt i bevakningsfunktionen |
| `feature.forest.feed` | `module.forest` | UI-skal finns; verifierade observationer levereras inte till kundflödet | Primär framtida produktfunktion; skyddas på serversidan när den aktiveras |
| `feature.forest.history` | `module.forest` | UI-skal finns; riktig kundhistorik saknas | Kan senare delas i grundhistorik och utökad historik efter kundvärdesprövning |
| `feature.forest.match_preview` | `module.forest` | Lokal matchning mot syntetiska observationer | Intern/testfunktion; ska inte exponeras som verklig bevakning |
| `feature.forest.alert_preferences` | `module.forest` | Val sparas lokalt i webbläsaren | Inställningsfunktion; ingen leveranskapacitet följer av detta |
| `feature.forest.email_alerts` | `module.forest` | Inte implementerad som fungerande leverans | Möjlig betalvärdesfunktion efter verifierad händelsekedja |
| `feature.forest.push_alerts` | `module.forest` | Ingen kundkopplad pushregistrering/-leverans verifierad | Möjlig betalvärdesfunktion efter säkerhets- och leveransverifiering |
| `feature.core.place_search` | `module.core` | `search-ortnamn` finns deployad i testprojektet; kundsidan anropar den inte | Referensfunktion; ska inte få entitlement eller kundstatus förrän integrerad och testad |

ID:na ovan är en inventeringsmappning och ett förslag, inte en implementerad katalog eller ett fastställt pris-/paketbeslut. Håll funktions-ID:n oberoende av plan, pris och sidans URL.

## 4. Datakällor och dataset

Befintliga käll-ID:n i `data-platform/config/sources.yml` ska återanvändas. Källans `product_modules` anger planerad produktkoppling, inte faktisk kundåtkomst.

| Befintlig källnyckel | Planerad modul | Kundappens faktiska koppling |
|---|---|---|
| `skogsstyrelsen.harvest_notifications` | `module.forest` | Inte ansluten till kundflödet |
| `skogsstyrelsen.samrad` | Skog/natur enligt källregistret | Inte ansluten till kundflödet |
| `lantmateriet.ortnamn` | `module.core` | Test-Edge Function finns; inget kundformulär eller klientanrop |
| Övriga källor | Enligt respektive `product_modules` | Ingen kundkoppling verifierad i den inventerade kundsidan |

`source_observations.source` lagrar källnyckeln och `source_observations.source_id` identifierar objektet inom källan. Dessa ska inte blandas ihop med nya produkt-/feature-ID:n.

Snapshot-envelope innehåller bland annat `source`, `product`, `endpoint`, `layer`, `customer_visibility` och `rights_evidence_ref`. Detta ger användbar proveniens och metadata men ersätter inte en separat, versionsbar policy som avgör om exakt dataset/lager får användas för ett visst ändamål.

## 5. Supabase – verifierat nuläge

### 5.1 Miljö och funktioner

- Anslutet projekt: `skogskoll-test`, ref `jdfekakdxmltaccslrkp`.
- Status: `ACTIVE_HEALTHY`; PostgreSQL 17.12.
- Ingen annan Supabase-miljö visades i den anslutna projektlistan.
- Edge Function `search-ortnamn`: `ACTIVE`, version 1, `verify_jwt=true`.
- Funktionen är begränsad till Luleå/kommunkod 2580 och indexversion `20261130-lulea-test`; den läser privat Storage server-side och verifierar manifest, filstorlek, SHA-256, gzip/JSON och antal poster.
- Funktionen har inte verifierats med giltig användarsession, verkligt Storage-read/sökresultat eller tillåten CORS-origin i denna inventering. CORS-allowlist och Edge Function secrets har inte kunnat granskas via den tillgängliga read-only-inventeringen.
- Kund-UI:t saknar anrop till `search-ortnamn`.

### 5.2 Applikationstabeller i public

| Tabell | RLS | Syfte och åtkomstbild |
|---|---|---|
| `watch_areas` | På | Kundens bevakningsområden; ägarpolicy för SELECT/INSERT/UPDATE/DELETE |
| `alert_events` | På | Aviseringshändelser; ägarpolicy för SELECT |
| `push_subscriptions` | På | Push-endpoints; ägarpolicy för alla CRUD-operationer |
| `source_observations` | På | Intern normaliserad aktuell observation; inga klientroller/policies |
| `source_observation_history` | På | Intern historik; inga klientroller/policies |
| `poll_runs` | På | Intern körningslogg; service role har SELECT |
| `scan_sessions` | På | Intern paginerings-/scanstatus; service role har SELECT |
| `scan_seen_ids` | På | Intern kontroll av observerade ID:n; inga klientroller/policies |
| `snapshot_envelopes` | På | Intern snapshot-/proveniensmetadata; inga klientroller/policies |

PostGIS-systemobjekt som `geometry_columns`, `geography_columns` och `spatial_ref_sys` är inte Skogssikt-produktentiteter.

### 5.3 RLS, grants och RPC

- Read-only-fråga mot `pg_policies` visade tre applikationspolicies: ägarpolicy för `watch_areas`, läspolicy för egna `alert_events` och ägarpolicy för `push_subscriptions`.
- Samtliga nio applikationstabeller ovan har RLS aktiverat.
- `anon` saknar tabellgrants till kundtabellerna. `authenticated` har CRUD på `watch_areas` och `push_subscriptions`, samt SELECT på `alert_events`.
- Interna observations-/scan-/snapshot-tabeller har inga klientgrants. `service_role` har SELECT på `poll_runs` och `scan_sessions`; worker-mutationer sker via RPC.
- Åtta `skogskoll_*`-RPC-funktioner identifierades. De är `SECURITY DEFINER`, har låst `search_path=public, extensions` och EXECUTE är beviljad till `service_role`, inte `anon` eller `authenticated`. Detta är verifierat via `has_function_privilege`.
- `skogskoll_match_observations` är en intern matchnings-RPC och får inte behandlas som en färdig kund-API. En separat, användarautentiserad och ägarbunden kundfunktion krävs om matchningsresultat senare ska exponeras.
- Supabase-migrationslistan rapporterade en migration: `20261130223123 create_private_reference_data_bucket`. Den faktiska databasen innehåller fler tabeller/RPC än vad den listan ensam beskriver; behandla därför inte migrationslistan som en fullständig historik över alla schemaändringar.

## 6. Saknade delar inför betalning och kundpublicering

Följande finns inte implementerat i den inventerade databasen:

- produktmodulskatalog,
- funktionskatalog och entitlement-regler,
- planer och plan-entitlements,
- abonnemang och betalningshändelser,
- tilldelade/effektiva entitlements,
- organisations-/teamprincipal,
- datasetkatalog och publiceringspolicy per användningsändamål,
- relation mellan funktion och nödvändiga dataset,
- åtkomstbeslutslogg.

Det finns därmed ingen server-side kontroll som i nuläget kan avgöra om en användare får använda en viss betalfunktion. Det finns inte heller en generell server-side publiceringsgrind som läser en godkänd policy för varje dataset innan kunddata lämnas ut.

## 7. Rekommenderad målbild och nästa steg

1. Behåll nuvarande kundappens enda sida och använd namespacade UI-ID:n för meningsfulla sektioner. Skapa inte ett betal-ID för varje HTML-element.
2. Inför först en versionsbar katalog för `module.*` och `feature.*`, utan att hårdkoda pris eller plan i feature-ID.
3. Separera `dataset_catalog` och `dataset_publication_policies` från abonnemang och entitlements. Publiceringspolicy ska vara fail-closed och omfatta användningsändamål, giltighet, evidens, attribution och scope.
4. Utforma kundens händelse-/matchnings-API separat från worker-RPC:erna. Exponera inte service-role och ge inte kundroller direkt åtkomst till interna observations- eller scan-tabeller.
5. Designa RLS och server-side entitlement-kontroll tillsammans. Ett betalt UI-lås räcker inte.
6. Lägg inte till betalningsleverantör eller abonnemangstabeller förrän produktfunktionerna och publiceringskraven har mappats och säkerhetsgranskats.
7. Innan kundflödet aktiveras: verifiera komplett datainsamling, jämförbar historik, källrättigheter och kundvisning per exakt dataset/lager.

**Ingen implementation är godkänd genom denna inventering.** Nästa tekniska leverans bör vara en separat, konkret databas-/API-design med hotmodell och RLS-matris, följd av ett uttryckligt godkännande innan migrations- eller Edge Function-ändringar.
