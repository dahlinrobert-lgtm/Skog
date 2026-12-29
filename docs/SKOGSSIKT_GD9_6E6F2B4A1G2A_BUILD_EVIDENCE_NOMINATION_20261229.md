# GD9.6e6f.2b.4a.1g2a – nominering av källseed och avgränsat kvalificeringsförslag (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2642](https://github.com/dahlinrobert-lgtm/Skog/pull/2642) verifierad mergad. Main `e20a7e0ecbcfa256487fd78812532d1d966b8c6a`. Robert har valt förberedelse utan verklig datakörning. [4a.1g1](SKOGSSIKT_GD9_6E6F2B4A1G1_PACKAGE_SCOPE_SPEC_20261229.md) fastställer minimal scope men ingen faktisk package membership. Detta steg nominerar en *konkret källseed för framtida byggproveniens*, inte owner-paket/toolchain eller tillstånd. Tre main-dokument, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, 4a.1d–g1 lästa. 41/41 inherited Git-blobbar matchar. Merged spec MD `f80b20a65e10fdb2abd07cc23604fbb41fccd471`, V1 JSON `795512ffd63e9082661aaf95e9324a5a2194417e`; 43 exakta referensidentiteter lästa. Inget SDK/package hämtat, ingen release/API observation om extern toolchain här, ingen compilation, workflow dispatch, extern kontakt eller privat data.

## 1. Konkret källnominering N1 (endast source evidence)

Ny SHA-256 kontroll av fyra avgränsade C-källors återlästa GitHub-text, UTF-8 bytes, mot befintlig `SOURCE_PINS` i `scripts/sentinel_reference_laser_windows_build_origin_contract.py`. Byteantal stämmer med de tidigare lästa Git tree size-fälten. Ingen faktisk Windows checkout, preprocessing eller compiler observerad. Beräkning offline i JavaScript på repo-text, med tomsträng/abc standard digest-kontroller.

| Källfil (scripts/) | SHA-256 för läst text | Bytes | Historisk pin |
| --- | --- | ---: | --- |
| sentinel_reference_laser_windows_guarded_reader_job_composition.c | `86c69314afc934a3734ba538124bc6df741d6284821afb43c00ba4659aad4e0b` | 11793 | MATCH |
| sentinel_reference_laser_windows_path_fixture.c | `514887165775766035a3ab5410688aeae6196ba92194bc0e583ae93df3c1098c` | 9228 | MATCH |
| sentinel_reference_laser_windows_reader_fixture.c | `ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45` | 7747 | MATCH |
| sentinel_reference_laser_windows_job_fixture.c | `278b32ff5e855020e30fef7846294268e01dcb03b9d27d8c0e7eecee801a0f83` | 12550 | MATCH |

N1 är guarded reader/Job composition, variant 0, plus quoted includes path, reader och job. Första kandidat för byggproveniens är **befintlig guarded source + det historiska repeat-receptet som referens** (inte ordinary/inventory/AppContainer profiles, inte en distributionsbinär). Repeat-receptet definieras i origin contract som `WINDOWS_FLAGS` (C17, warnings-as-errors, pedantic, O2, fixed random seed, static, timestamp suppression). Detta är statisk evidens, inte ett körkommando eller godkänt recept. Själva nuvarande 4a.1g1 JSON förblir oförändrad; selected runtime/package/reviewer all null. N1 inkluderar inte hela importgrafen, Python-runtime, live downloader, archive validator eller nätverk. Ingen runtime-kvalificering av S01–S12 genom detta.

## 2. Konkret toolchain lead, inte vald distribution

Origin contract har historisk compiler observation (revision `98ebfb0a5231e50cf0e400a44a4c6caae8a80e23`, GCC version 15.2.0, x86_64-w64-mingw32, driver SHA-256 `0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850`). Den är inte publisher pin eller påstående om dagens tillgänglighet. Testets repeat-a/b skapar två fresh output slots med samma compiler; outputs körs inte, men det är **inte två oberoende builders**. Compiler driver hash och PE ordinary imports räcker inte för B02/B03/B05/B06.

Nuvarande Sentinel-workflow har windows-latest, setup-python@v5 3.12 och checkout@v4; ingen immutable image/toolchain distribution closure. Den breda workflowen kör även andra testfaser. Den ska inte dispatchas eller återanvändas som avgränsat byggproveniensprov bara för att ett historiskt test passerat. Ingen assertion om en viss package manager, installation, release, signeringsnyckel eller SDK. Inget val av MSVC/MinGW-distribution utan legitim identitet och faktiska dependency-pins.

## 3. Föreslagen första evidensinsamling — inga builds

A1 fortsätter som rekommenderad väg. För att bryta cirkeln utan att göra ännu en syntetisk repeat: föreslå **4a.1g2b – en avgränsad dokumentär origin/availability-kontroll** efter separat owner-beslut. Mål: namnge en legitim verifierbar distribution/release för GCC-target-leaden eller konstatera HOLD. Inte ett installationstillstånd.

| Moment | Förslag (inte beviljat) |
| --- | --- |
| Underlag | Högst 6 read-only åtkomster till offentliga officiella publisher/release/package-index-sidor, endast text/metadata; inga binärer/SDK/archive download, ingen login eller credential. Exakt URL/host-roster och release identity fastställs inför beslut, inga automatiska redirect/fallback. |
| Tid / kostnad | Högst 15 minuter total uppgiftstid och 0 SEK godkänd tillkommande kostnad som föreslaget tak. Om kostnad/behörighet inte kan bekräftas, avstå. Inte en garanti om faktisk provider-billing. |
| Bevis | Publisher/release/channel identity, public digest/signature evidence om faktiskt dokumenterad, driver/backend/binutils/headers/libs/SDK closure requirements och eventuella luckor; ange endast referenser, inga secrets eller privat paths. |
| Avslut | Ett samlat beslut CANDIDATE_PROPOSED (endast documentary) eller HOLD; inga omkörningar och ingen automatisk uppgradering. Om publisher/metadata inte räcker, förbli HOLD. |

Ingen sådan läsning utförd i 4a.1g2a. Föreslaget tak 6 omfattar även eventuella metadata-accesser för kontrollen, inte fritt antal webbsökningar + sex hämtningar. Om verktyg inte kan redovisa detta eller om anrop behöver gå vidare utanför roster, stoppa. Det är ingen live source acquisition för Skogssikt. Separat budget, exact scope och ägarbeslut måste finnas först.

## 4. Senare isolated build evidence – förslag på avgränsning, inte grant

Först efter 4a.1g2b, en exakt legitim release/closure-plan, identifierad disposable Windows-miljö med immutable identity, oberoende builder/reviewer och kostnads-/identitetskontroll:

- Föreslagen första build-del: två oberoende godkända miljöer, högst **en build per miljö**, ingen retry, inga runtime-launches av producerad binary. N1 och exakt jämförbart deterministiskt recipe, source checkout- och toolchain-pins från separat expected manifest, full closure/actual command/output witness. Båda ska vara genuint oberoende, inte två slots i samma runner eller två godtyckliga versioner; mismatch HOLD. Föreslagna 5 minuter per job och högst 15 minuter total session inklusive preflight/cleanup; faktisk enforceability, hard kill/reap/cleanup budget och bygg-/kostnadsbudget ännu inte kvalificerade. Kostnadstak 0 SEK tillkommande som krav för ett framtida gratisalternativ, ingen automatisk start om det inte kan verifieras. Inga nya resurser. Även build setup/toolchain access kräver eget exakt godkännande.
- Ingen publicering/distribution eller owner-installation. Ingen privat input, credentials eller provider-access. Byggartifacts endast i senare godkänt disposable scope med explicit custody/deletion witness; inga raw logs eller fullfiler i publikt repo. Jämför exact bytes inom bounded receipt; 4 MiB historisk PE comparison bound är ett parserkontrakt, inte disk-/wire-cap.
- Om kvalificerat isolerat alternativ saknas: utred separat privat hosted eller lokal disposable miljö först efter ägardiskussion, ingen fallback, inga policy/AV-undantag. Befintlig arbetsdator ej kandidat.

Reviewer måste kunna självständigt kontrollera B01–B07, separerad från producer, med kompatibel faktisk evidence-access. Build producer, independent builder och reviewer är tre skilda evidensroller (separate producer/witness; en person får inte ensam attestera egen build). Ingen reviewer nominerad eller kontaktad. Mistrals rådgivning är ej teknisk attest. Robert beslutar separat efter scope och reviewer eligibility. Faktisk verifiering av S04–S12, cancellation/egress/owned cleanup och normal OS loading senare; no-egress från avsaknad av socketaktivitet är otillräckligt.

## 5. Uppdaterad ordning

4a.1g1 merged → 4a.1g2a source nomination (denna doc) → **4a.1g2b bounded public origin/availability evidence proposal** med separat ägarbeslut → exakt isolated candidate + reviewer/scope decision → 4a.1g2c independent build qualification med separat ägarbeslut → actual missing Windows-native seams qualification → 4a.2 separat owner-local synthetic once → 4a.3 actual HTTPS systemtrust/identity/egress/private custody → 2b.5/2c/3 separate. GD9.6e5c/d/f GD9.7 och 032 HOLD. Inga historical artifact retries/retention-ändringar, faktisk availability unknown. Behåll 4a.1f six UNKNOWN/eight NOT_RUN, B01–B07 5 PARTIAL/2 MISSING, no authority. Ingen faktisk budgetsiffra beviljad; physical wire cap och kill/reap/cleanup budget null. Inherited logical limits oförändrade. Inga source/data/workflow/policy/cloud/storage/production changes.

## 6. Kontroller

41 inherited pins + två merged 4a.1g1 docs exakt lästa; 4/4 seed text SHA-256 och Git object size jämförelser PASS, två hash sanity vectors PASS. 7/7 ad hoc dokumentkontroller (pins, hashes, seed, historical compiler lead, repeat vs independent, existing floating workflow, inherited holds) PASS. Inga runtime tests eller build rerun, inget nytt publisher-proof. 24 observerade öppna PR sets state/head/updated och file list direkt kontrollerade, nio äldre central-only REVIEW och aktiv #2643 central overlap. Förbered separat kandidatbranch utan central handover-skrivning/PR tills fresh preflight efter terminal #2643; ingen auto-merge. AI-review incoming tidigare UTKAST/README, inga observed exact title-issues.

### Ny publiceringspreflight efter #2643

#2643 verifierad mergad. Fresh main `c1780f0a31354f7d7b2c080927b9d0da37e04d14`: diary advisory reconciliation och additiv handover. 41/41 inherited pins samt två merged spec docs oförändrade, de 4 SHA-256 textobservationerna fortfarande bundna till exakt samma blobs. 23 observerade öppna PR sets state/head/updated och file list kontrollerade, nio äldre endast central-overlap REVIEW, inga aktuella observerade målöverlapp; unik append med hela prior main bevarad. Census ej atomärt lås, ingen auto-merge. All föreslagen extern evidence/budget/qualification fortsatt ej godkänd.
