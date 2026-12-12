# Nationellt avverkningsarkiv – liveinventering av tjänsteruntime och målarkitektur

**Inventeringsdatum:** 2026-12-12  
**GitHub-underlag:** `main`, efter merge av PR [#1289](https://github.com/dahlinrobert-lgtm/Skog/pull/1289)  
**Supabase-underlag:** read-only liveinventering av enda anslutna projektet `skogskoll-test` (`jdfekakdxmltaccslrkp`), PostgreSQL 17.12, `ACTIVE_HEALTHY`, region `eu-west-1`.  
**Status:** Inventering och arkitekturbeslut genomförda. Ingen Azure-resurs, Supabase-schema/policy/secret, kundkod eller kundvisning har ändrats.

## 1. Beslut i korthet

**Skogskoll har ännu ingen produktionsruntime som läser det nationella Azure-arkivet.** Den befintliga kundappen är en statisk GitHub Pages-sida med Supabase Auth och RLS-skyddad CRUD för bevakningsområden. En enda Supabase Edge Function är deployad, men den används för ett separat Luleå-testindex för ortnamn. Den nationella Azure-kopian är inte ansluten till denna funktion eller kundappen.

Rekommenderad målarkitektur för framtida nationell dataläsning:

1. Behåll Supabase som identitets- och kunddatagräns i nuvarande testarkitektur.
2. Skapa ett separat, versionsmärkt **curated serving-lager** i en ny privat Azure-container. Råarkivet förblir oförändrat och används aldrig direkt av kund-API:t.
3. Kör kundnära data-API i **Azure Functions** (eller, om geospatiala beroenden/resursbehov kräver det, Azure Container Apps) med en separat system-assigned Managed Identity.
4. Tilldela runtime-identiteten endast `Storage Blob Data Reader` på serving-containern. Ingen läsbehörighet till råarkivet, ingen skriv-/delete-/RBAC-/containerhanteringsbehörighet.
5. API:t tar emot Supabase-användarens JWT, validerar sessionen mot Supabase Auth och hämtar användarens bevakningsområde med samma användar-JWT så att befintlig RLS gäller. Använd inte service-role-nyckeln som generell kundbehörighet.
6. Matchning och filtrering sker server-side. Kundvisning är fortsatt avstängd tills publiceringspolicy och dataskyddsgrind är godkända.

Detta är ett arkitekturbeslut för fortsatt design, inte ett beslut att skapa resurser eller driftsätta API:t. Azure Functions Managed Identity är förstahandsvalet eftersom en Supabase-hostad Edge Function inte kör i en Azure-resurs och därför inte kan tilldelas Azure Managed Identity direkt. Långlivad Azure-klienthemlighet i Supabase Edge Function rekommenderas inte.

## 2. Verifierad runtime idag

### 2.1 Kundwebb

- Kundappen finns i `skogskoll/index.html` och publicerad kopia `docs/skogskoll/index.html`; GitHub Pages är presentations-/frontendmiljön.
- Klienten använder Supabase JS `2.86.0`, projektets publishable key och Supabase Auth.
- `skogskoll/src/watch-area-repository.mjs` kräver `auth.getUser()` och använder `public.watch_areas`. Databasens RLS-policy är den auktoritativa ägargränsen.
- Kundappen innehåller fortfarande TESTLÄGE. Händelseflöde, riktig nationell datainläsning, kundhistorik och larm är inte anslutna.
- Ingen Azure-credential eller service-role-nyckel finns i frontendkoden.

### 2.2 Supabase-projekt

Projektinventeringen via ansluten Supabase-integration visade endast ett projekt:

| Egenskap | Livevärde |
|---|---|
| Projekt | `skogskoll-test` |
| Status | `ACTIVE_HEALTHY` |
| Region | `eu-west-1` |
| PostgreSQL | 17.12 |
| Edge Functions | 1 aktiv: `search-ortnamn`, version 1, `verify_jwt=true` |
| Storage bucket | `reference-data`, privat |
| Identifierad produktionsmiljö | Ingen separat miljö i projektlistan |

`search-ortnamn` är begränsad till Luleå/kommunkod 2580 och indexversion `20261130-lulea-test`. Funktionen autentiserar användaren före privat Storage-läsning och använder en server-side Supabase service-role-secret för det avgränsade ortnamnsindexet. Den läser inte Azure och kundappen anropar inte funktionen. Den ska inte återanvändas som nationell avverkningsläsare utan en separat design.

### 2.3 Ingestion-worker

- `skogskoll/scripts/run-scan.mjs` är en uttryckligt opt-in, manuell worker. Den är inte ansluten till ett schemalagt workflow.
- Den använder `skogskoll/src/supabase-adapters.mjs` för direkt ArcGIS REST-inhämtning och Supabase REST/RPC.
- Den kräver `SKOGSKOLL_ENABLE_INGESTION=YES`, explicit `baseline|incremental`, `SUPABASE_URL` och server-side `SUPABASE_SERVICE_ROLE_KEY`.
- Den läser Skogsstyrelsens ArcGIS-endpoint direkt. Den använder inte Azure-analyskopian.
- Den befintliga `skogskoll_match_observations`-RPC:n är service-role-only. Den kontrollerar att området finns och är aktivt, men inte användarägarskap inne i RPC:n. Den får därför inte öppnas för klientroller eller anropas som kund-API utan en separat ägar-/publiceringskontroll.

### 2.4 Faktiskt databasinnehåll

Live radantal vid inventeringen:

| Tabell | Rader |
|---|---:|
| `watch_areas` | 0 |
| `source_observations` | 2 |
| `source_observation_history` | 3 |
| `snapshot_envelopes` | 4 |
| `poll_runs` | 4 |
| `scan_sessions` | 4 |

Det finns ingen nationell avverkningspayload importerad i Supabase. Azure-analyskopian innehåller 133 809 features, men den är fortfarande en separat privat analyskopia.

### 2.5 Migrationer

Supabase `list_migrations` rapporterade endast `20261130223123 create_private_reference_data_bucket`, medan livekatalogen innehåller fler applikationstabeller och RPC-funktioner. Den exponerade migrationslistan är därför inte en fullständig schemahistorik. Före schemaändring ska repo-migrationerna och livekatalogen jämföras; ingen migration ska skapas utifrån antagandet att liveprojektet är tomt eller saknar tidigare objekt.

## 3. Live-säkerhetsfynd som påverkar kundruntime

### Kritisk avvikelse: `public.spatial_ref_sys`

Supabase Security Advisor rapporterade `RLS Disabled in Public` med kritisk allvarlighetsgrad. Livekontrollen bekräftade:
- RLS är avstängt på `public.spatial_ref_sys`.
- `anon` och `authenticated` har SELECT, INSERT, UPDATE och DELETE.
- Tabellen är PostGIS-koordinatsystemmetadata, inte en kundtabell, men skrivbehörigheten kan påverka integriteten i geografiska operationer.

En färdig, granskad kodåtgärd finns redan i main: PR [#875](https://github.com/dahlinrobert-lgtm/Skog/pull/875) mergade migration `skogskoll/db/migrations/007_spatial_ref_sys_read_only.sql`. Den aktiverar RLS, skapar en uttrycklig SELECT-policy för `anon`, `authenticated` och `service_role`, återkallar övriga privilegier och beviljar endast SELECT. Testet `skogskoll/db/tests/spatial-ref-sys-security.sql` verifierar läsning, nekad UPDATE och `ST_Transform` under de tre rollerna.

**Migrationen är inte live i Supabase.** Dokumenterad körning 2026-12-01 misslyckades med `42501: must be owner of table spatial_ref_sys`: tabellen ägs av `supabase_admin` som del av PostGIS-extensionen, medan anslutningen arbetar som `postgres`. Dagens read-only liveinventering bekräftar att RLS fortfarande är av och att de breda skrivgrantsen kvarstår. Migrationslistan visar inte version 007.

Återförsök inte samma DDL via den nuvarande MCP-/postgres-anslutningen och kringgå inte extensionägarskapet. Nästa steg är en plattformsstödd lösning via Supabase-support eller en dokumenterad alternativ begränsning av åtkomst/exponering. Ingen SQL har körts i denna uppgift.

### Övriga Advisor-varningar

- Publikt exekverbara SECURITY DEFINER-funktioner rapporterades för `rls_auto_enable()` och tre `st_estimatedextent`-överlagringar. `rls_auto_enable()` är en event-trigger-funktion; Advisor-varningen är inte i sig bevis för att dess DDL-logik kan anropas som en vanlig kund-RPC.
- Läckta lösenordsskydd i Supabase Auth är avstängt.
- PostGIS ligger i `public`.
- Tre triggerfunktioner rapporteras med mutable `search_path`.

De åtta `skogskoll_*`-worker-RPC:erna är separat verifierade som `SECURITY DEFINER` med fast `search_path=public, extensions` och EXECUTE endast för `service_role`. Den avsiktliga workergränsen ska bevaras. Se även `docs/SKOGSSIKT_SECURITY_REVIEW.md`.

## 4. Varför ett curated serving-lager behövs

Den råa Azure-analyskopian är cirka 320 MB JSON och innehåller källattribut och geometrier för 133 809 features. Den är lämplig som integritetsverifierat analys-/återställningsunderlag, inte som direkt API-payload för varje kundförfrågan.

Ett separat serving-lager behövs för att:
- minska mängden data och antalet attribut som tjänsten kan exponera;
- skilja råarkivets bevarande från kundfunktionens aktuella datamodell;
- skapa en spatialt sökbar/partitionerad representation så att API:t inte behöver läsa hela JSON-objektet för varje anrop;
- kunna publicera en komplett, versionsmärkt release atomiskt och avvisa partial/failed-versioner;
- kunna återkalla eller byta serving-version utan att ändra råarkivet eller dess historik.

### Föreslagen dataförädling

`privat råcontainer` → `read-only transform/audit` → `minimerat, versionsmärkt serving-dataset` → `privat serving-container`.

- Rådata, manifest och kontrollsummor bevaras oförändrade.
- Serving-fält väljs genom en explicit allowlist. Källans tekniska ID behövs internt för proveniens/deduplicering men ska inte automatiskt exponeras i kundsvaret.
- Geometri ska behållas privat för server-side matchning. Exakt geometri i kundsvaret, generalisering, klippning och exponering av ärendebeteckning avgörs först efter dataskydds- och produktbedömning.
- Datasetversion, källsnapshot, antal, schema, geometri-/fältpolicy och SHA-256 ska finnas i manifest.
- Partitionering (t.ex. geografiska tiles eller annan spatial nyckel) och indexformat ska väljas efter benchmark med representativa bevakningsområden. Välj inte H3/geohash/GeoParquet som produktionsstandard innan läs- och dedupliceringskostnad har testats.
- Serving-container ska vara separat från råcontainer. Prefix i samma container ger inte automatiskt RBAC-isolering.

## 5. Rekommenderad runtime och identitet

### API-runtime

Förstahandsval: Azure Functions HTTP API i Sweden Central eller annan godkänd EU/EES-region, med system-assigned Managed Identity. Azure Container Apps är reservval om geospatiala bibliotek, minnesbehov eller längre körningar passar bättre än Functions.

- Kör inte Azure-läsningen i den befintliga Supabase Edge Function.
- Supabase Edge Function körs i Supabase-hostad Deno-miljö och kan inte få en Azure Managed Identity tilldelad som en Azure-resurs.
- Skapa inte en långlivad Azure client secret i Supabase Edge Function som genväg. Om en extern OIDC-federering senare övervägs krävs verifierad issuer/subject/audience och liveprov; ingen sådan Supabase-till-Azure-federering är verifierad i nuläget.
- Separera Azure Functions host storage från dataarkivet, så att hostens driftbehörigheter inte behöver ges till dataarkivkontot.

### Managed Identity och RBAC

| Principal | Scope | Tillåtet | Förbjudet |
|---|---|---|---|
| Framtida Azure Function system-assigned MI | Endast ny serving-container | Läs/lista publicerad serving-version | Råcontainer, upload, overwrite, delete, container-/policy-/RBAC-hantering |
| Befintlig GitHub OIDC reader | Befintlig råcontainer | CI inventory, audit och readback | Kundruntime |
| Befintlig GitHub OIDC writer | Befintlig råcontainer | Avgränsade manuella create-only-arkivflöden | Kundruntime |

Tilldela `Storage Blob Data Reader` på serving-container-scope först när containern finns och dess innehållspolicy är beslutad. Den rollen omfattar hela den containern, vilket är acceptabelt endast om den innehåller just det avsedda serving-materialet. Ge inte runtime-identiteten läsning till råcontainern `skogsstyrelsen-national-harvest`.

## 6. Autentisering och kundbehörighet

Föreslagen requestkedja:

1. Webbläsaren skickar Supabase user access token till Azure API. Publishable key är inte en hemlighet; user token måste behandlas som känslig autentiseringsuppgift.
2. API validerar token och användare mot Supabase Auth `/auth/v1/user` (alternativt verifierar Supabase JWKS lokalt först när projektets signing-key-konfiguration är verifierad).
3. API hämtar bevakningsområdet via Supabase REST med samma användar-JWT och publishable key. Befintlig RLS ska säkerställa `auth.uid() = user_id`; API:t får inte använda service-role för att kringgå ägarpolicyn.
4. API kontrollerar funktionstillgång och separat datasetpubliceringspolicy för ändamålet `customer_display`.
5. Azure Managed Identity läser endast den publicerade serving-versionen.
6. Spatial matchning görs server-side. API:t returnerar minsta godkända kundrepresentation, aldrig råarkiv eller nationellt dataset.
7. Saknad/ogiltig token, okänt område, ägarskapsfel, saknad policy, saknad serving-version eller korrupt manifest ger fail-closed svar. Ingen nationell fallback.

CORS ska tillåta endast de faktiskt använda kundorigins. CORS är inte autentisering eller ägarskapskontroll.

## 7. Föreslagna API-gränser

Första endpointen kan vara `GET /v1/forest/feed?watch_area_id=...` med begränsad datumfiltrering och paginering. Exakt kontrakt ska beslutas separat.

API:t ska:
- hämta område och verifiera ägarskap via användarens JWT/RLS;
- begränsa antal resultat, svarsstorlek och tidsintervall;
- kontrollera publiceringspolicy för exakt datasetversion och ändamål;
- returnera källa, relevant datumsemantik, status och attribution;
- inte exponera intern `source_id`, OBJECTID, ärendebeteckning, fullständiga råattribut, andra kunders data eller interna scan-/run-diagnostik om inte separat beslut uttryckligen godkänner det;
- cache-nyckla på användare/område, datasetversion och policyversion; ingen delad cache får kunna blanda kunder.

Kundfeed, historik, export och aviseringar är olika ändamål och kräver separata policykontroller. Godkännande för lagring eller intern analys betyder inte automatiskt kundvisning.

## 8. Negativa och positiva verifieringstester före drift

1. Giltig användare + eget område + godkänd policy ger endast avgränsade matchningar.
2. Saknad, ogiltig, utgången eller felaktigt signerad JWT ger 401.
3. Område som ägs av annan användare ger 404/avslag utan att avslöja om det finns.
4. Okänt eller saknat område ger avslag; aldrig nationell fallback.
5. Runtime-MI kan läsa serving-container och nekas råcontainer/andra containrar.
6. Runtime-MI nekas upload, overwrite, delete, containerhantering, policyändring och RBAC-ändring.
7. Fel/partial serving-manifest, hashfel, schemafel eller ofullständig release ger 503 och ingen kunddata.
8. Kundsvaret innehåller endast allowlistade fält; intern källidentitet och rå payload förekommer inte i loggar.
9. Cache-isolering testas mellan två separata användare och områden.
10. Ändrad policyversion eller återkallad publicering stoppar svar även om data finns i cache.
11. Första baslinjen skapar inte retroaktiva kundlarm; partial/failed källkörning ger inga frånvarohändelser.
12. Belastningstest mäter p50/p95, minne, Blob-läsningar och kostnad för representativa radie-/polygonområden.

## 9. Öppna grindar och nästa arbetssteg

| Grind | Status |
|---|---|
| Nationell råkopia och integritet | Verifierad för snapshot `20261202T180727Z` |
| Produktspecifik CC0-bedömning | Dokumenterad för kopiering/återanvändning |
| Faktisk kundruntime | Inventerad; ingen nationell runtime finns |
| Curated serving-kontrakt och fältallowlist | Ska utformas |
| Serving-container och releaseflöde | Inte skapade |
| Azure Functions API och Managed Identity | Inte skapade |
| RBAC och negativa Azure-tester | Inte utförda |
| Supabase RLS-/Auth-avvikelser | Öppna; separat åtgärdsplan krävs |
| Dataskydd/indirekt identifiering och DPIA-behov | Öppna |
| Kundvisning | Avstängd |

**Nästa konkreta arbetssteg:** utforma ett separat serving-datasetkontrakt med fältallowlist, versionsmanifest, spatial partitioneringsstrategi och kundsvarets geometri-/identifieringsnivå. Kör därefter benchmark på den befintliga nationella analyskopian utan att skriva till råarkivet. Först när kontraktet och dataskyddsgrinden är godkända ska serving-container, Azure Functions och Managed Identity provisioneras.

## 10. Underlag

- `docs/AI_HANDOVER.md`
- `docs/SKOGSKOLL_SOURCE_STATUS.md`
- `docs/SKOGSKOLL_DATA_OVERVIEW.md`
- `docs/NATIONAL_HARVEST_SERVICE_READER_SECURITY_REVIEW.md`
- `docs/SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md`
- `docs/SKOGSSIKT_SECURITY_REVIEW.md`
- `skogskoll/INGESTION.md`
- `skogskoll/src/supabase-adapters.mjs`
- `skogskoll/src/watch-area-repository.mjs`
- `supabase/functions/search-ortnamn/index.ts`
- `supabase/functions/_shared/search-ortnamn-handler.mjs`
- [Supabase Edge Functions](https://supabase.com/docs/guides/functions)
- [Supabase Edge Function authentication](https://supabase.com/docs/guides/functions/auth)
- [Azure Blob authorization with Microsoft Entra ID](https://learn.microsoft.com/en-us/azure/storage/common/storage-auth-aad-msi)
- [Azure Functions managed identity connections](https://learn.microsoft.com/en-us/azure/azure-functions/manage-connections)
