# GD9.6e6f.2b.4a.1g2b.3 – jämförelse historisk och ny gemensam byggbaslinje (beslutsunderlag HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2663](https://github.com/dahlinrobert-lgtm/Skog/pull/2663) verifierad mergad, main `5dd0695b16aa8e8c2c8e217a2e06d36515d09f7e`. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, 4a.1g1 scope V1, B01–B07 matrix, 4a.1f acceptance V1 och föregående release-/variant-/origin-/source-nomination docs lästa från main. 41/41 Git-referensblobbar match. Detta är repo-only jämförelse, inte val av ny toolchain. Tidigare 6/6 och 3/3 externa metadataanrop förbrukade, inga upprepningar eller nya externa läsningar.

## 1. Två vägar till samma produktmål

Målet är en allmän, verifierbar Windows-native supervisor och gemensam source-acquisition boundary, inte en specifik kompilator eller en enskild datakälla. [Historisk release](SKOGSSIKT_GD9_6E6F2B4A1G2B1_EXACT_RELEASE_METADATA_20261229.md), [variantbedömning](SKOGSSIKT_GD9_6E6F2B4A1G2B2_VARIANT_PROVENANCE_REVIEW_20261229.md) och [offentlig origin-observation](SKOGSSIKT_GD9_6E6F2B4A1G2B_PUBLIC_TOOLCHAIN_ORIGIN_OBSERVATION_20261229.md) är bevarad evidens.

| Kriterium | A: historisk 15.2.0 | B: ny explicit baseline |
| --- | --- | --- |
| Mål | Försöka identifiera faktiskt historiskt compiler-/CRT-/thread-sammanhang | Kvalificera en exakt ny legitim toolchain från verifierbara inputs |
| Känd version/distribution | Historisk target/driver hash; två MinGW-builds 15.2.0 releases, tre UCRT-leads i rev1 | Tidigare observerad MSYS2 GCC 16.2.0-9 och Binutils 2.47-6, endast katalogmetadata; ej automatiskt vald version eller kanal |
| Publisher/signatur/closure | Ej verifierad; rev1 mutable, historisk distribution och thread-model UNKNOWN | Ej verifierad; verifierbar kandidat måste först identifieras, inklusive konkreta headers/CRT och full closure, inte rolling alias |
| Reproducerbarhet | Historisk driver/import-match högvärdig om uppnådd, men ej tillräcklig för oberoende build | Ny exakt reference manifest och oberoende byte-jämförelse inom den nya baslinjen; historisk byte-identitet inte ett kvalifikationskrav |
| Regression | B01–B07 och alla oförändrade säkerhets-/runtimekrav | Samma krav, PLUS explicit version/ABI/recipe-delta, warning/behavior/PE comparison och ny baseline review |
| Front-end/källor | Ingen ändring | Ingen ändring |
| Osäkerhet | Historisk identitet kan förbli omöjlig att styrka | Ny leveranskedja kan vara otillräcklig och kräver nya bevis; inte påstått säkrare, snabbare eller billigare |

**Rekommendation B som utredningsriktning (inte godkänd ny baseline):** prioritera verifierbar ny byggkedja och återanvändbar produktförmåga framför att kräva en historisk byte-match som saknar verifierad distribution. Behåll A som jämförelsereferens; historiska pins, tidigare receipts/resultat och originalkontrakt får inte skrivas om. Ägaralternativ C: defer och prioritera oberoende kundarbete. Ingen automatisk fallback eller versionsuppgradering vid HOLD.

## 2. Oförändrade beviskrav och särskild ny-baseline regression

[Evidence matrix](SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_V1.json) för båda vägarna:

| ID | Krävs för kvalificering | Inherited status |
| --- | --- | --- |
| B01 | Exact source revision, generated/include closure, normaliserade checkout-bytes | PARTIAL |
| B02 | Publisher-linked toolchain pin, driver/backend/specs/assembler/linker/helpers | PARTIAL |
| B03 | Exact headers/SDK/CRT/startup/import/static libs och faktiskt link/input-val | PARTIAL |
| B04 | Immutable environment, låst komplett recipe och faktisk command/input witness | PARTIAL |
| B05 | Två separata trusted builders, oberoende jämförelse av exact output från samma valda baseline | MISSING |
| B06 | Publisher/distribution/signature trust, exact asset/digest och verifierad custody | MISSING |
| B07 | Faktisk resolved/runtime/dynamic closure och normal OS/AV-policy (separat runtime gate) | PARTIAL |

Ny baseline ska ha egen identitet, separata expected pins och receipts. Reuse befintliga N1 source seeds, verifierings-/policykontrakt och syntetiska 4096/144-byte fixtures utan försvagning. Ändringar av C17/flags, Windows target, ABI, CRT/thread model, compiler warnings, static/import libs, timing och PE-importer kräver dokumenterad delta och separat granskning. Förväntad ny PE/hash kan inte kopieras från historisk 15.2.0 eller retroaktivt uppdatera äldre referens; jämför inom respektive baseline. Historisk avvikelse redovisas (inte automatiskt fel för B); oväntad avvikelse inom vald ny baseline HOLD. Inga ändrade fixtures eller beslutspolicy för att få PASS. Oberoende build/normal loading/no-egress, deadline/kill/reap/cleanup, framing, faktisk loaded closure och custody förblir separata bevis, inte en konsekvens av en lyckad compiler comparison.

B01–B07 oförändrat 5 PARTIAL/2 MISSING, scope selected-fält samtliga null och permission-fält false. 4a.1f acceptance V1 har sex P UNKNOWN och åtta gate_observations NOT_RUN (4a.1g1 scope-spec har separat sju generiska observation entries NOT_RUN; ingen schemaändring eller statusuppgradering). Hard wire cap och kill/reap/cleanup budget null. Inga valda source-tree/runtime/toolchain/SDK/builder/reviewer eller grants.

## 3. Nästa konkreta owner gate

- A: separat bounded dokumentär historisk identitets-/signatur-/closure scope; välj endast om historisk match ska vara prioriterad, inte ospecificerad sökning.
- B (rekommenderad): godkänn **endast ny-baseline dokumentär krav- och kandidatnominering**. Förbered exakt evidensroster för en legitim distribution (MSYS2 kataloglead är en möjlig utgångspunkt, inte selected). Inkludera package/repository snapshot, verifierbar signing trust/manifest, exact transitive dependency map, version-change/reviewer/isolation/limits proposal. Inget nytt externt API-anrop genom denna rekommendation; separat exact roster och owner godkännande före sådana läsningar. Om scope eller evidence saknas, HOLD utan fallback.
- C: defer; fortsätt oberoende produktarbete, bevara samtliga HOLD.

Efter ägarval och dokumentär kandidat/closure-plan: exakt pin, separat begränsad evidence grant, independent reviewer/builders och verifierade resursgränser innan 4a.1g2c. Därefter shared Windows-native supervisor qualification, 4a.2 separat owner-local synthetic once, 4a.3 actual HTTPS systemtrust/identity/egress/custody, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 fortsatt HOLD. Ingen särskild reader för enskild källa, inga privata data, installationer, byggkörningar, workflow-dispatch, policy/AV-ändringar, data-/storage-/production mutations eller extra kostnad initierad.

## 4. Publiceringskontroll

41/41 inherited exact Git pins match; strukturellt lästa 7 build evidence rows 5 PARTIAL/2 MISSING, scope selected/permission oförändrade, 4a.1f sex preflight och åtta gate observations fortfarande UNKNOWN/NOT_RUN. Kontrollerna är dokumentära, inga nya build/runtime tests eller externa metadataobservationer. 23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras med unik additiv AI_HANDOVER-sektion. Ingen auto-merge.
