# GD9.6e6f.2b.4a.1d – byggkedjans evidensmatris (HOLD)

2026-12-28 · INFRA-ONEDRIVE-ACCESS-001. [#2624](https://github.com/dahlinrobert-lgtm/Skog/pull/2624) verifierad mergad. Ägarens tidigare A-val avser förberedelse för privat lokal körmiljö utan verklig datakörning. [4a.1c](SKOGSSIKT_GD9_6E6F2B4A1C_MISTRAL_DISPOSITION_20261228.md) är sanerad rådgivningsdisposition, inte teknisk attest eller grund för ny konsultkörning. Mistrals version/usage/extra kostnad UNKNOWN. Kvalificerad oberoende granskare fortsatt ej utsedd.

## 1. Avgränsning och verifierat underlag

Repo-bas `9dead921c35c8e1f0e0d424e2fafa8078cceac17`. Tre obligatoriska main-filer, AGENTS, projektregler, backlogg, roadmap, beslut, PR-preflight, inkorg, storage, Windows readiness, 4a acceptance och 4a.1 provenance/disposition lästa. [Maskinläsbar matris V1](SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_V1.json) återanvänder samtliga 24 exakta Git-blobbar från #2617 plus fyra nya jämförelsereferenser: den befintliga Sentinel Windows workflow, route-script, dess test och benchmark-helper. 24/24 ursprungliga blobidentiteter matchar aktuellt main; de fyra nya är lästa och identifierade, inte äldre godkända pins. Detta är en statisk, avgränsad referensmängd, inte en full transitive SBOM eller en installerbar kandidat. Ingen ny SHA-256 av källtext rapporteras. Ingen binär, artifact, logg, toolchain eller SDK hämtad; inget kompilerat eller kört. Tidigare hosted success och #2610:s 118 tester är dokumenterade historiska observationer, inte ny testkörning.

## 2. Konkreta redan befintliga byggrecept

Källor: [documentary test](../tests/test_sentinel_reference_laser_ftps_documentary_gate.py), [build-origin contract](../scripts/sentinel_reference_laser_windows_build_origin_contract.py), [workflow](../.github/workflows/sentinel-reference-eligibility.yml), [route](../scripts/ci_sentinel_windows_route.py), [benchmark](../scripts/ci_sentinel_windows_benchmark.py). Matrisen har fem Windows-receptprofiler; flaggor är dokumenterat input, inte kommandon som ska köras på ägarens dator.

| Profil | Verifierat statiskt recept | Begränsning |
| --- | --- | --- |
| Ordinary | C17, Wall/Wextra/Werror/pedantic/O2, Windows static; sex separata fixture translation units. | Varje output egen artefakt, aldrig samma pin som repeat. |
| Repeat | Samma grund, fixed random seed, static, zero PE timestamp; guarded composition, två fresh output slots. | Samma driver/toolchain, ingen oberoende builder; outputs körs inte. |
| Inventory 1 och 2 | Ordinary guarded translation unit, varsin fixed fixture macro 1/2. | Två olika bytes-/fixture-kontrakt; inte fri selector eller owner reader. |
| AppContainer | C17-grund, static samt explicit userenv/advapi32/ole32/ws2_32 library-argument **efter** output i testreceptet. | Biblioteksnamn är inte verifierad bibliotekskedja, dock relevant för nästa evidence review. |

Ordinary/repeat receipts och hashjämförelser i testet mäter compiler-driver och fyra project source-filer, inte full backend/SDK/OS closure. Historiska compiler-observationer i build-origin contract: version 15.2.0, target x86_64-w64-mingw32, hash `0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850`, referens `98ebfb0a5231e50cf0e400a44a4c6caae8a80e23`; ej publisher pin eller påstående om aktuell version. Workflow har windows-latest, Python 3.12, checkout revision equality, major-version Actions tags. Parallell route binder revision/workflowdigest/command identities och runtime tuple (sys.version, machine, ImageOS, ImageVersion); inte toolchain-, SDK- eller loaded-module attest. Serial route bevisar job success när det är valt, inte samma parsed identities. Hosted flags är inga säkerhetsattester, Linux-bevis överförs inte till Windows.

## 3. Explicit source- och beroendegraf

Sju C-källfiler: file contract, reader, job, path, reader/job composition, guarded composition och AppContainer. Fem direkt citerade lokala include-kanter (guarded → path/reader/job; composition → reader/job). Fem målreferenser är lösta inom de sju lästa projektfilerna; de är inte fem unika mål. Tolv unika externa headernamn från statiska include-direktiv: `objbase.h`, `sddl.h`, `stdbool.h`, `stddef.h`, `stdint.h`, `stdio.h`, `stdlib.h`, `string.h`, `userenv.h`, `wchar.h`, `windows.h`, `winsock2.h`. Det säger inte vilka specifika headerbytes som preprocessorn valde eller vilka villkorliga paths som exekverades. Transitiv SDK, bibliotek, implicit runtime/startup objects, default specs, linker resolution och faktiskt laddade DLL:er kräver separat verifiering. Varken static-link flagga eller PE ordinary imports bevisar isolering eller full dynamic closure.

## 4. Gemensam evidensmatris

Återanvänd samma regel för framtida native, interpreter, container och annan source acquisition: verifiera **exakt scope + komponentidentitet + ursprung + bevisreferens + reviewer**; skilj partial/missing från full kvalificering. En utebliven komponent är inte automatiskt N/A. N/A får enbart sättas i senare oberoende bedömning med exakt avgränsad kandidat och dokumenterat skäl. Alla sju dimensioner kritiska för detta scope; ingen enkel poäng eller sammanvägd PASS.

| ID | Dimension | Statisk evidensstatus | Det som saknas | Operativ grind |
| --- | --- | --- | --- | --- |
| B01 | source_inputs | PARTIAL | Full candidate source tree, generated inputs, preprocessed include closure, checkout byte normalization and witness closure. | HOLD |
| B02 | toolchain | PARTIAL | Verified release origin, actual backend, specs, assembler, linker and build helper identities/versions/digests. | HOLD |
| B03 | sdk | PARTIAL | Resolved header file paths within reviewed package, recursive includes, SDK/UCRT/import/static library versions/digests, implicit libs/objects and linker resolution. | HOLD |
| B04 | environment_recipe | PARTIAL | Immutable image, Actions revision pins, exact interpreter and toolchain environment, complete build input and command record for candidate. | HOLD |
| B05 | independent_binary | MISSING | Independent builder with trusted source/build closure; exact candidate bytes/hash comparison; no candidate selected. | HOLD |
| B06 | distribution_publisher | MISSING | Legitimate distribution channel, exact binary version/digest, publisher identity and appropriate signatures/trust policy. | HOLD |
| B07 | loaded_runtime | PARTIAL | Actually resolved OS/API-set/DLL/runtime modules, including dynamic loads of exact nominated binary; normal policy/AV approval. | HOLD |

V1 innehåller för varje rad dessutom observerad evidens, föreslagen verifieringsmetod och reviewer-status. Fem PARTIAL, två MISSING, noll fullständigt verifierade; reviewer unassigned, candidate null. Evidensmatrisen kan återanvändas över GitHub, STAC, andra datakällor och transportsätt genom scoped komponent-/buildreferenser; den gör inga antaganden om deras binaries eller rättigheter. Ingen ny konkurrerande validator, reader, SBOM-producent eller körväg etableras.

## 5. Kontroller och nästa steg

Lokala dokument-/datastrukturkontroller i JavaScript på lästa repoobjekt: 10/10 positiva kontroller (28 unika SHA-formaterade pins, 24 inherited match, 7 C/5 local edges, 12 externa headers, fem recipe profiles, repeat separation, två fixed variants, fyra explicit linker-argument, sju HOLD rows, no promotion) och 10/10 valda negativa mutationer upptäckta (pin utelämnad/bytt, edge/header utelämnad, recipe utelämnad, repeat slot ändrad, variant/link flagga borttagen, felaktig PASS, authority true). JSON roundtrip PASS. Kontrollerna är ad hoc för denna dokumentkandidat, ingen persistenterad verifierare och inte full schema-/provenienstest. Första ad hoc-kontrollens headerförväntan korrigerades från 11 till de 12 faktiskt observerade namnen; mutationstest korrigerades så saknad recipe avvisas utan undantag. Slutlig kontroll passerade. Ingen runtime suite omkörd.

Nästa **4a.1e**: dokumentera konkret gemensam native Windows-supervisor kontraktsbinding mot 2b.3b och befintliga seams; logisk 4 KiB header, 4 × 256 KiB body aggregate och separat reject sentinel är inte hård wire cap. B01–B07 och 4a.1f witness-/acceptansplan förblir HOLD; ingen kompilering, install, distribution eller lokal session. Skillnad förhandskvalificering vs framtida owner-resultat, no-recall vs no-retry, no-egress och bounded deadline/kill/reap/cleanup kvarstår. 4a.2 separat owner beslut först efter faktiskt kvalificerad kandidat/reviewer; 4a.3 actual HTTPS systemtrust/identity/egress/private custody separat, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD. Ingen data/PC/Drive/OneDrive/Azure/Library/provider/credentials/ny kostnad, policy-, workflow-, källstatus- eller data-overview-ändring.

## 6. Publiceringskontroll

Initialt 23 observerade öppna PR med oförändrad head/state/updated jämfört med redan granskade file sets; nio äldre central-only REVIEW. Inbox main directory: tidigare UTKAST och README, inga observerade öppna exakt AI-REVIEW title-issues. #2625 öppnade under arbetet med aktiv central AI_HANDOVER overlap, därför separat kandidatbranch utan central skrivning/PR innan terminal verifierad och ny preflight. Ingen atomär census eller merge-authorization.

Efter #2625 och #2626 verifierat mergade: ny publiceringsbas `ecb5a2326388368f605bc246319bd64ce7a1ae34`. Compare visar endast oberoende privacy-/diary preview docs/test och additiv handover, ingen ändring av de 28 pin-paths. 28/28 exakta Git-blobbar återhämtade och identiska; alla tre main-dokument återlästa. 23 observerade öppna PR med oförändrade head/state/updated gentemot tidigare direkt granskade file sets; nio äldre central-only REVIEW, inga observerade aktuella målöverlapp. Inbox oförändrad. Unik central append, full prior main retained. Ingen auto-merge.
