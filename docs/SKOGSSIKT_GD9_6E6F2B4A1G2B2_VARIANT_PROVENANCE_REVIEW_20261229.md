# GD9.6e6f.2b.4a.1g2b.2 – dokumentär CRT/thread-variant och proveniensbedömning (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. Main `b6c8e905adf4b86108ea8bfb6edbb7ac79a0e428`. #2659 verifierad mergad. [Sparad releaseobservation](SKOGSSIKT_GD9_6E6F2B4A1G2B1_EXACT_RELEASE_METADATA_20261229.md) från exakt kandidatcommit b0f858d3a9fde5fa6244306bfa4f965aeec793e4; 3/3 tidigare godkända externa anrop förbrukade, inga nya. Tre obligatoriska huvudfiler, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope-spec lästa, 41/41 reference Git blobs match. Ingen program-/arkivhämtning, build, install, faktisk Windows-aktivitet, testkörning av binary, privat data eller extra kostnad initierad.

## 1. Historisk jämförelseevidens, inte publisher proof

Exakt befintlig `scripts/sentinel_reference_laser_windows_build_origin_contract.py` blob 109b82a54ee12332640df39007652532084791cf: `REFERENCE_VERSION=15.2.0`, `REFERENCE_TARGET=x86_64-w64-mingw32`, historisk GCC driver SHA-256 `0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850`. `REFERENCE_IMPORTS` innehåller åtta `api-ms-win-crt-*` API-set-namn och kernel32.dll (77 thunks totalt), dokumenterad #2106 observation; detta är en tydlig **UCRT-jämförelseindikator**, inte bevis för exakt CRT-distribution, fysisk DLL eller publisher/SDK. `WINDOWS_FLAGS` är C17, warnings-as-errors, O2, fixed random seed, static, timestamp suppression; ingen explicit CRT- eller thread-model flagga.

Exakt PE-kontrakt blob 66327f923fa7936f12177f33c07b92fd90703a18 avvisar bland annat unsupported import layouts; ordinary import census fångar inte full transitive/dynamiskt loaded closure. Exakt testfil blob 3f3e8cb881cb3baea140d98400574d4951771ea6 använder historiskt C:\mingw64\bin\gcc.exe, -dumpmachine, -dumpfullversion, compiler digest och repeat witness. Ingen explicit thread-model observation i origin witness. Fyra N1 C-seeds lästa (pinned), Windows API/Job/reader/path fixture; inga direkta pthread.h/threads.h/mcfgthread include directives i dessa fyra. Detta är inte bevis för att relevant runtime/thread library saknas, eller full preprocessing/ABI closure. Ingen faktisk compiler query här. Workflow blob 8c17a4312b5fd0889d0f230f492680fb55f78e49 och historisk handover lästa; floating hosted route inte en kvalificerad independent builder.

## 2. Variantdisposition

Alla fem x86_64 release rev1-leads delar versions-/arkitektur-/SEH-label. Etiketter är enbart katalogmetadata; inga bytes eller compiler-config lästa.

| Asset-ID | Label | Historisk jämförelse |
| --- | --- | --- |
| 358709837 | mcf-seh-ucrt | UCRT-lead; thread model UNKNOWN |
| 358709846 | posix-seh-msvcrt | Lägre prioritet för historisk UCRT-jämförelse; faktisk kompatibilitet UNKNOWN |
| 358709844 | posix-seh-ucrt | UCRT-lead; thread model UNKNOWN |
| 358709842 | win32-seh-msvcrt | Lägre prioritet för historisk UCRT-jämförelse; faktisk kompatibilitet UNKNOWN |
| 358709845 | win32-seh-ucrt | UCRT-lead; thread model UNKNOWN |

**Tre UCRT-leads kvar för historisk jämförelse, två MSVCRT-leads deprioriterade, inte tekniskt avvisade.** MCF/POSIX/Win32 kan inte rangordnas med den befintliga evidensen. Varken det statiska receptet eller avsaknad av direkta thread-headers fastställer en viss thread model. Samma version/target/driver-hash eller PE-importmönster (om det senare matchar) är inte heller full source-to-binary eller dependency provenance. Release rev1 valdes för dokumentär detalj, inte för att den bevisats vara historisk distribution. Inget exakt asset nomineras; ingen automatisk variant- eller versionsfallback.

## 3. Saknad evidens och beslutsgrind

1. Historisk compiler configuration/thread model, CRT/SDK/startup/link inputs och faktisk distribution behöver särskild dokumenterad observation; om saknas förblir historisk identitet UNKNOWN. Ingen ny hosted rerun för att påstå historisk identitet.
2. För en eventuell framtida kandidat krävs verifierbar publisher identity/trust, source tag och commit/build-manifest, exakt asset-ID/size/digest, immutable eller oberoende content-addressed bindning, signerad proveniens och full source/toolchain/dependency closure; GitHub mutable release och katalogdigest är inte verifierad signature.
3. Separat owner-beslut om antingen avgränsad dokumentär evidensinsamling för att lösa ovanstående, ny explicit baseline/variantbedömning, eller defer. Ingen ytterligare extern åtkomst på tidigare förbrukade grant; ingen vald asset, inga nedladdningar eller build-approval.
4. Nästa 4a.1g2c först efter exact qualified candidate, independent isolated builders/reviewer, verifierade limits/budget, separate grant. Missing Windows supervisor seams och 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD. B01–B07 fortfarande 5 PARTIAL/2 MISSING, sex UNKNOWN/åtta NOT_RUN. Wire cap och kill/reap/cleanup budget null. Gemensam source acquisition-policy oförändrad; ingen specialreader eller parallell arkitektur.

## 4. Kontroll och publicering

8/8 dokumentära ad hoc checks PASS: fem unika assets, 3 UCRT, 2 MSVCRT, gemensam target/version/SEH-label, åtta historiska CRT-importnamn, historiska Windows flags, fyra native seed files, inga direkta thread-header-includes. 41/41 Git-pins match; ingen faktisk compile/runtime test eller ny provider observation. 24 observerade öppna PR sets state/head/updated och filnamn, nio äldre central-only REVIEW samt aktiv #2662 med AI_HANDOVER-overlap; census inte atomiskt lås/auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Båda docs bevarade på separat kandidatbranch utan central skrivning eller PR tills #2662 terminal och ny preflight; inga befintliga filer ersatta, ingen auto-merge. Handover och faktisk PR efter omkontroll. Källa/data/workflow/policy/cloud/storage/production oförändrade.

### Ny publiceringspreflight efter #2662

#2662 verifierad mergad, fresh main `7fb1b05d4a44d30d88dc953abceb5ec904614d59`, tre obligatoriska main-filer lästa, 41/41 Git-pins oförändrade. Båda tidigare sparade dokument från kandidatcommit 911a071755b55f274be60cfb9061aa09f5efb061 återlästa; releaseobservation bibehållen exakt, endast denna additiva preflight i variantdoc. 23 observerade öppna PR sets state/head/updated och filnamn, nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Hela tidigare main inklusive PM035 TLS rehearsal och diary pause bevaras med unik handover-append. 3/3 tidigare förbrukade metadataanrop upprepas inte, inga nya externa läsningar/testkörningar. Nästa ägarval: avgränsad dokumentär evidensinsamling, ny explicit baseline/variantbedömning eller defer. Ingen auto-merge.
