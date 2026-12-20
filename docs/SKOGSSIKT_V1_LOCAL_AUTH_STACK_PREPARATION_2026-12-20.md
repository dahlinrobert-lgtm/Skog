# Skogssikt v1 – separat lokal Auth/PostgREST-testmiljö, förberedelse B1

2026-12-20. **HOLD – design och syntetisk host-fit-policy, inte installation.**
Ägaren har valt att fortsätta lokal förberedelse utan installation eller resursändring.
Fas A stoppade på INACTIVE före SQL; lämna det historiska skogskoll-test orört.
Utgår från [testmiljöplanen](SKOGSSIKT_V1_AUTH_TEST_ENVIRONMENT_PLAN_2026-12-20.md)
och [API-mappingen](SKOGSSIKT_V1_FEED_PERSISTENCE_API_MAPPING_2026-12-19.md).

## 1. Konkret kandidat, inte körklar bundle

Välj som granskningsbas en **minimal manuellt avgränsad self-hosted Compose-bundle**,
inte automatisk CLI-installation eller upstream quickstart. Officiell
[Docker-guide](https://supabase.com/docs/guides/self-hosting/docker) (kontrollerad
2026-12-20) anger taggen self-hosted/v0.8.6 och beskriver att icke behövda
tjänster kan tas bort. CLI-guiden och [changelog](https://supabase.com/changelog.md)
kontrollerade: CLI v3 har ändrat konfigformat och första start kan hämta
komponenter. Vi använder därför inte CLI som implicit resolver/startmekanism.

Via GitHub lästes enbart offentlig upstream text: [taggobjekt](https://github.com/supabase/supabase/releases/tag/self-hosted%2Fv0.8.6)
`2f8824215af42686d6138e24c123eb2577b04d44` pekar på commit
`d65dacdb74d173f73839c98c09d74ddcc88a6502`
och [docker/docker-compose.yml](https://github.com/supabase/supabase/blob/d65dacdb74d173f73839c98c09d74ddcc88a6502/docker/docker-compose.yml)
har blob `fea4829e6626088bab017816a4f11614ebe89573`. Taggobjektets GitHub
verification.verified var false; det är inte kryptografiskt verifierad leverans.
Avlästa taggar för kandidatens kärntjänster:

| Roll | Referens | Platform-digest |
| --- | --- | --- |
| API-gateway | envoyproxy/envoy:v1.39.6 | okänd |
| Auth | supabase/gotrue:v2.199.0 | okänd |
| Data API | postgrest/postgrest:v14.18 | okänd |
| DB/PostGIS-kandidat | supabase/postgres:17.6.1.136 | okänd |

[Maskinläsbar kandidat](../skogskoll/tests/fixtures/local-auth-stack-candidate.json)
är medvetet ofullständig. Taggar är inte image-digests. Vald preliminär
plattform linux/amd64, ej bevisad på ägarens dator. DB-versionen skiljer
sig från tidigare PostgreSQL 16.4/PostGIS 3.4.3-bevis: extensionversioner,
schema/migrationskompatibilitet, geometri och multi-session behöver ny
observation. Inga registryanrop, image pulls, downloads eller installationer.
Varken exact dependency closure, signatur/provenance, CVE-/licensgranskning
eller kompatibilitet är verifierade. Inget latest, automatisk uppdatering,
runtime build/pull eller fallback.

Upstream Compose **får inte startas oförändrad**: bl.a. wildcard-publicering
av gatewayport, globalt container_name, återstartspolicy och DB-data-bindmount;
gatewaykonfig har flera upstream-routes. Före körning krävs en ny explicit
minimal bundle och granskning av alla transitive mounts, DB-initfiler (auth-
roller, JWT, migrations), gateway-template/entrypoint, health checks,
exponerade schemas och runtime services. Endast Auth + kundens granskade REST-
yta ska nås via gateway. Ta bort/avvisa Studio, Realtime, Storage, imgproxy,
pooler, metadata, Functions, analytics, MCP och övriga routes om de inte
behövs och dependency closure bevisats; inga ändringar i upstream. Minimal-
profilens funktion är ännu inte verifierad. Om lokalt e-postfångststeg krävs
lägg till dess exakta image/bytes/egress-grind före godkännande; aldrig
verklig SMTP. Två artificiella identiteter, ingen extern SSO.

## 2. Host-fit och resursbudget (föreslagna, ej godkänd körning)

Föredragen kandidat är Roberts privata Windowsdator, inte arbetsgivarens
miljö. Tidigare dokumenterad 16 logiska CPU, cirka 31,7 GiB RAM, hypervisor
true och WSL saknades vid dåvarande inventering: historiskt, inte en ny mätning.
Kontrollera först ägarvald host och aktuell kapacitet utan installation/start.
Officiella full-stack rekommendation är minst 8 GB RAM, 4 CPU och 80 GB SSD
(rekommenderad nivå i guiden). Vårt mer försiktiga preliminära lokala
kapacitetskontrakt:

| Kontroll | Föreslagen gräns |
| --- | --- |
| Arkitektur | x86_64, Linux-container på granskad runtime |
| Logiska CPU | minst 4; stackbudget max 4 CPU |
| RAM | minst 16 GiB totalt, 12 GiB tillgängligt; stackbudget max 8 GiB |
| Ledigt utrymme | minst 80 GiB på testdisk |
| Tid | max 20 minuter senare engångsrehearsal inkl. cleanup |
| Ägargräns | privat host; separat ny namespace, ingen befintlig projektbindning |

Gränserna är förslag, inte faktisk uppmätt peak eller leverantörsgaranti.
Separat beslut om disk/logg/image-download-budget och hur resursgränser
faktiskt ska enforceas, runtime-licens och eventuell kostnad före acquisition.
Inget WSL-enable, Docker-start, installation, portändring eller hostinspektion här.

[Host-fit-reduceraren](../skogskoll/tests/fixtures/local-auth-host-fit.mjs)
tar endast manuellt förberedda fält: architecture, logicalCpu, totalRamMiB,
availableRamMiB, freeDiskMiB, privateOwnerHost, virtualizationAvailable,
linuxContainerRuntimeReady, dedicatedLocalWorkdir,
isolatedNetworkPlanReviewed, noExistingProjectBinding. Workdir-fältet avser
verifierad separat avsedd lokal plats (ingen skapandeåtgärd i B1).
Flaggor måste vara uttryckligen true; saknat/okänt stoppas, även med tillräcklig
RAM/CPU. Returnerar fasta blockerlabels; ingen shell, host query, nätverk,
tokens eller egna loggidentifierare. CANDIDATE_FIT är bara en strukturellt
godtagbar rapport, inte attesterat mätresultat. Alltid HOLD och executionAuthorized=false.
Syntetiska strukturtest i ordinarie UI-suite, inte ett host- eller Auth-prov.

## 3. Isolering och faktisk kundväg – krav före nästa kördesign

- Unik disponibel namespace med ägarspecifika resurser; granskade lokala
  read-only bundle-inputs, test-only volym, inga host secrets, Docker-sock,
  hemkatalog, SSH, Azure eller produktionskonfig. Ingen befintlig databas,
  dump, bucket, användare, VPN eller CLI-link. Private internal network/
  blockerad extern egress inklusive DNS, SMTP och HTTP; testa faktisk
  avvisning före fixture. Inga hostports för DB/Auth/REST; endast uttryckligen
  granskat loopback eller helt intern browser/harness. Ingen wildcard-bind,
  adminroute eller proxy till host. Unika syntetiska credentials genereras
  först lokalt efter beslut, redigerade rapporter; kundklient har enbart
  publishable key + egen JWT. Ingen service-role i klient.
- **Viktig befintlig blocker:** [index.html vid granskad commit](https://github.com/dahlinrobert-lgtm/Skog/blob/596711dd719b19196e39cc7c2b4ac58bbc66bc3c/skogskoll/index.html)
  refererar historiskt hostat Supabase-URL, esm.sh med supabase-js 2.86.0,
  unpkg och externa kart-/käll-länkar. Kör inte dokumentet oförändrat.
  Föreslå separat test-only lokal HTML/konfiguration med strikt lokal origin,
  lokalt förhandsgranskat låst SDK (inklusive transitiva moduler, CSS,
  kart-fixture och övriga assets), CSP/request-allowlist och utan externa
  länkar eller source fetch i scenariot. Blockera egress på nätverksnivå
  oberoende av webbläsaren. Ingen ändring av nuvarande kundapp i B1.
- Exakt issuer/audience/JWT verification, local endpoints, explicit grants +
  owner-RLS; ingen GUC-stub som utger sig för faktisk Auth. Verifiera auth.sessions
  och sessiongrind vid logout/revoke/expiry; direkt REST/RPC får inte kringgå
  rättighetsgrind. Intern fixture schema ej exponerat, ingen raw/worker-access.
  Nuvarande repo saknar produktionsklart feed-RPC; separat test-only DB/API-
  kandidat behövs innan verkliga F01–F05-fall. Skapa inte migration här.
- Senare per-run census av exakt namespace före/efter; stopp på okänd
  dependency, bindning, egress, grants, digest, effekt eller cleanup.
  Ingen global prune/reset, ingen retry. Spara kodade test-ID/status,
  versionsbevis och counts, inte tokens, e-post eller råa loggar.

## 4. Nästa arbetsordning – komplett kundresa

| Grind | Leverans / krav | Nu |
| --- | --- | --- |
| B1 | Upstream-kandidat, offline host-fit och säkerhetsdesign | förberedd |
| B2 | Ägarvald host read-only kapacitetsrapport; registry/provenance-plan, exakt plattform och full kostnads-/diskbudget | ej verifierad |
| B3 | Exakta image/platform-digests, init-/gateway-/SDK-/app-hashar, minimal offline bundle och statisk runtime/route-granskning | blockerad av B2/closure |
| B4 | Separat godkänd acquisition/install (bara om behövs), därefter separat engångsstart efter grön CI och test-only API-kandidat | ej godkänd |
| B5 | Faktisk tvåkonto-Auth & RLS: A01–A04, login/restore/logout/revoke, bevakning radius/polygon | 0/4 |
| B6 | F01–F05: baseline, versionerad syntetisk feed/karta/historik, page/detail/foreign/raw/cursor/revoke/availability; C01 cleanup | 0/6 |
| B7 | Lokal faktisk browseracceptans (8 fall enligt befintlig plan), inga CDN eller live-data | 0/8 |

B2 kan börja som separat avgränsad ägarbeslutspunkt: read-only lokal
hostobservation och offentlig pin-/provenance-/kompatibilitetsgranskning utan
hämtning av binärer, images eller att ändra hosten. B3 kräver därefter en
exakt granskningsbar bundle, inte dagens kandidatmanifest. Installation,
acquisition, provisionering, SQL, start, rehearsal och expansion kräver
separata beslut. Alla releasegrindar kvarstår, inklusive verkliga
datarättigheter, nationell CRS/topologi och lanseringsbeslut.

## B2-förberedelse 2026-12-20 (HOLD)

Se [B2 host- och metadata-runbook](SKOGSSIKT_V1_LOCAL_AUTH_HOST_AND_METADATA_B2_2026-12-20.md) för manuell read-only kapacitetsrapport, aktuell support/licensgrind och syntetisk OCI metadata-checker. Ingen faktisk host eller registry verifierad. Nästa separata ägarbeslut: privat hostrapport, därefter avgränsad metadata-/provenancegranskning. Alla kör-/installationsgrindar kvarstår.
