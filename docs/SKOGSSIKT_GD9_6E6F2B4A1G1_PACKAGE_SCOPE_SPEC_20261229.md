# GD9.6e6f.2b.4a.1g1 – minimal gemensam Windows-paketspecifikation (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2639](https://github.com/dahlinrobert-lgtm/Skog/pull/2639) verifierad mergad. Main `d2154ce5dae2524bc4c54cbb4a286c76ba1e47fc`. Robert har godkänt förberedelse utan verklig datakörning. [4a.1g](SKOGSSIKT_GD9_6E6F2B4A1G_PACKAGE_ROUTE_DECISION_20261229.md) rekommenderar A1: återanvänd befintlig native source och gemensam acquisition-seam. Denna specifikation har en exakt **repo-referensmängd och avgränsad seed**, inte en komplett byggbar eller vald ägarbinär. Ingen build, hämtning av SDK/package, installation, extern kontakt, workflow eller faktisk körning. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage och 4a.1d–g lästa. Maskinläsbar specifikation: [V1 JSON](SKOGSSIKT_GD9_6E6F2B4A1G1_PACKAGE_SCOPE_SPEC_V1.json).

## 1. Exakt källreferens, ny beroendeobservation

- Referenscommit `d2154ce5dae2524bc4c54cbb4a286c76ba1e47fc`, Git root tree `9648ea4a25a4a52ba0998dd7f5eadd4c5132dbcd`, scripts tree `b172ea314c060cc5b21f3cda0809f6505f462d8b` (ej truncated). 36 inherited pins, 4a.1g doc och fyra nya explicit identifierade Python-referenser = 41 unika Git blobs. 26 scripts tree entries dokumenterar Git object byte count, mode 100644 och blob-identitet från tree, inte påstådd checkout-bytehash. Git source identity skiljs från faktiskt build checkout och publisher.
- Native fixture seed är **guarded_reader_job_composition.c + dess tre direkta quoted includes**: path, reader, job. Existing ordinary variant 0 är referens (inte valt recept eller executable), compile-time 1/2 och repeat är separata profiler och ej owner candidates. `scripts/.gitattributes` anger LF för dessa C-filer. Faktisk checkout/genererade inputs och transitive external headers/libs är inte verifierade.
- 17 utvalda statiskt observerade local include/import edges i JSON, inte ett komplett transitive runtime-träd. Tre C-includes och 14 valda Python-importer. Scripts tree har inget `__init__.py`; det ger varken interpreter- eller import-resolution-bevis. Ingen import, execution, package-resolve eller compile utförd.

Ny konkret gräns: `source_acquisition_metadata_mappers.py` importerar `build_download_plan` från `lantmateriet_bounded_readonly_download.py`, som dessutom har `_download_one`, `execute_ephemeral_download_plan` och CLI `main`, samt importerar coverage audit och archive validator. Därför är inte hela mappen eller importgrafen ett säkert syntetiskt distributionspaket bara för att mapperns planeringsfunktion är pure. Den saknade `diary_aiv_metadata_rehearsal.py` är direkt referens från både AIV HTTPS och POSIX pipe. Dessa fyra filer pin-lästa nu; de två Lantmäteriet underliggande modulerna använder bl.a. stdlib csv/sqlite3/zipfile. **Ingen faktisk nedladdningskod, POSIX transport, arkivextraktion eller komplett Python-runtime medtas som godkänd paketering här.** För en framtida A1-bindning måste den gemensamma planeringssemantiken återanvändas med avgränsat inert gränssnitt, inte duplicera policy eller aktivera downloader. Valet om code extraction/import isolation kräver senare implementation/design review. Inte en ändring av nuvarande Lantmäteriet pipeline.

## 2. Föreslagen minimal paketgräns

| Komponent | Scope i senare syntetisk kandidat | Status nu |
| --- | --- | --- |
| C01 | Fixed owned path/file/metadata identity | Befintlig seed, ej körpaket |
| C02 | One-shot lease + Windows Job/pipe cancellation | Native binding saknas |
| C03 | HTTP plaintext/IPC bounded framing under samma parent-budget | Native binding saknas |
| C04 | Gemensam policy och source-specific metadata/phase planning, endast fixed synthetic cases | Importgränsen saknas |
| C05 | Oberoende verifierad no-egress och normal OS isolation | Binding/bevis saknas |
| C06 | Fixed fixture + receipt och independent witness | Binding/bevis saknas |
| C07 | Exact artifact/build/distribution verifier | Kvalificering saknas |

V1 mappar C01–C07 till alla tolv S01–S12 från 4a.1e, utan att ge någon faktisk package membership. Värden för selected source tree (byggkandidat), runtime, toolchain, SDK, immutable environment, publisher/signature policy, package SHA-256, independent builder/reviewer, phase plan och grant är null. Ingen implicit interpreter, SDK, signeringsnyckel, binär eller kommando väljs. Exkludera generic arbitrary executable/URL, live downloader, POSIX supervisor, credentials, actual sources/private data, archive extraction, hosted report artifacts och okvalificerad runtime. Inga nya konkurrerande readers. En minimal native implementation kan inte sägas komplett enbart med de fyra C-seed files: S04–S08 och S09–S12 behöver faktisk binding och separat kvalificering.

## 3. Leveransformat för B01–B07 (föreslagna slots)

| B | Konkret förväntat underlag i senare separat kvalificering |
| --- | --- |
| B01 | Independent expected tree + actual checkout bytes, genererade inputs och preprocessor-resolved closure; seed är referens, inte faktisk build input manifest |
| B02 | Verifierat release/package origin och exakta binaries för driver/backend/specs/assembler/linker/helpers |
| B03 | Exakt resolved header/SDK/lib/startup/link-map manifest med ursprung, inte lista från include-syntax |
| B04 | Immutable environment/action/runtime/recipe identity, actual invocation and outputs; inte floating labels eller dagens rapportartifact |
| B05 | Independent builder med separat trust chain och faktisk jämförelse mot vald binary/bytepin; mismatch => HOLD |
| B06 | Legitimate publisher/channel och signature/trust-policy för exakt candidate; ingen implicit self-signed distribution |
| B07 | Faktisk loaded dependency closure och normal OS loading/AV, independent witness i separat miljö; owner-observation först senare |

Inherited 5 PARTIAL/2 MISSING, noll full; samtliga actual evidence slots null, reviewer UNKNOWN. B01–B07 inte ersatta av ett Git-blobmanifest. Recipeprofiler från 4a.1d är endast referens. Inga build commands, nya installationsinstruktioner eller artificiella signaturer.

## 4. Granskarens scope och tydligt stopp

Ingen reviewer är nominerad. Föreslagen lämplighetsprövning: tekniskt kunnig i Windows process/Job/IPC, toolchain/publisher trust och independent reproducibility, kan kontrollera exakta artifacts och loaded modules i normal policy, kan observera cancellation/no-egress/cleanup med separat expected pins, och kan avstå på UNKNOWN. Deklarera separation från producer/byggare, scope, faktiska accessmöjligheter och eventuella intressekonflikter; Mistrals rådgivning eller ChatGPT:s egen dokumentation är inte teknisk attest. Ingen extern kontakt eller publicering av underlag nu.

**Stopp vid denna spec:** exakt legitim kandidat, isolerad miljö, faktisk budget och oberoende reviewer saknas. Innan 4a.1g2 kan prövas behöver Robert separat besluta om ett preciserat disposable build-provenance scope efter nomination. Första föreslagna 4a.1g2-del är en build/provenance qualification, inte owner-session eller live test. Max build attempts/minuter/kostnad ännu null (inte obegränsat tillstånd), 0 retries, 0 verkliga provider requests/privata filer, ingen workflow-dispatch godkänd. Specifik kandidat/reviewer, körmiljö och exakta tids-/kostnadstak måste fastställas innan ett nytt ägarbeslut efter risk- och scope-bedömning. Ingen automatisk fallback; om nytt underlag inte finns, behåll HOLD och återgå till oberoende arbete. Ingen forcering pga historiskt 2027-01-04 expiry, availability unknown.

4a.1g1 scope spec → 4a.1g2 separat material qualification först efter nomination + nytt ägarbeslut → 4a.2 separat owner-local synthetic once efter full preflight → 4a.3 actual HTTPS systemtrust/identity/egress/private custody → 2b.5/2c/3 separata, GD9.6e5c/d/f GD9.7 och 032 HOLD. Sex P01–P06 UNKNOWN, åtta gate observations NOT_RUN. Inherited limits exakt oförändrade (4096 B vardera HTTP/pipe header, 256 KiB logical body, 4 responses/1 MiB aggregate, reject sentinel separat, 60s parent candidate, 4 KiB receipt), kill/reap/cleanup budget och physical wire cap null; inga observerade runtime counters. Inget live/production/owner grant, source/data status, cloud/storage/workflow/policy change eller ny kostnad.

## 5. Verifiering

41 exakta pins (36/36 inherited, route doc samt fyra nya läsa source blobs), 26 selected script tree entries, 17 explicit include/import edges, sju komponenter mappar tolv S-krav, 13/13 ad hoc documentary checks PASS + 13/13 valda negativa mutationer avvisade (pin, tree mode, executable, edge, membership, fabricated B-evidence, P/gate PASS, false wirecap, self reviewer, cost, authority, excluded-runtime). JSON roundtrip PASS. Kontroller jämför just denna dokumentkandidat med lästa pins, fasta förväntningar och föregående limits/fixture contract. Ej full SBOM, runtime, provenance validator eller faktisk build. Ingen tidigare runtime-suite omkörd.

PR preflight: 24 observerade öppna PR sets direkt state/head/updated och file list kontrollerade; nio äldre central-only REVIEW och aktiv #2640 i AI_HANDOVER. Kandidatbranch utan AI_HANDOVER-skrivning/PR tills #2640 terminal eller ny samordning. Full prior main bevaras; fresh preflight efter merge, inget atomärt lås, ingen auto-merge. AI-review incoming tidigare UTKAST/README, inga observed exact title-issues.

Färsk omkontroll: #2641 också öppnad med aktiv central handover overlap, #2640 fortfarande öppen och main oförändrad. Båda behöver terminal/samordnad disposition före ny publiceringspreflight. Ingen central skrivning nu.

### Ny publiceringspreflight efter #2640 och #2641

Båda verifierat mergade. Fresh main `5f7dc04866e02cf859d3c0ab2963925e41c44f5b`: separat diary review intake, privacy P0.5a text/JSON och additiv central handover. 41/41 Git-blobbar reread exact, aktuell scripts tree identisk med ursprungspinnen `b172ea314c060cc5b21f3cda0809f6505f462d8b`; 26 script entries och 17 selected edges kontrollerade igen. Specifikationens ursprungliga reference_commit/root tree behålls som historisk exakt pin, inte aktuellt valt build tree. 13/13 documentary checks och 13/13 valda negativa mutationer återkontrollerade PASS. JSON-kandidaten oförändrad. 23 observerade öppna PR sets state/head/updated och filnamn direkt kontrollerade, nio äldre central-only REVIEW; inga aktuella observerade målöverlapp, census ej atomärt lås. Unik central append, full prior main retained. Ingen build/runtime, faktisk qualification, provider/privat data eller ny kostnad; ingen auto-merge.
