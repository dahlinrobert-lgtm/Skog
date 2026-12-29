# GD9.6e6f.2b.4a.1g2b.4b.2 – UCRT64 delgraf och trust/snapshot-gap review / HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2671](https://github.com/dahlinrobert-lgtm/Skog/pull/2671) verifierad mergad, main `e1e811a10fc75c0b860d4831a54373cf3b914341`. Repo-only review av [4b.1](SKOGSSIKT_GD9_6E6F2B4A1G2B4B1_UCRT64_TRUST_PRIORITY_METADATA_20261229.md), [4b](SKOGSSIKT_GD9_6E6F2B4A1G2B4B_UCRT64_TRUST_DEPENDENCY_PLAN_20261229.md) och [4a](SKOGSSIKT_GD9_6E6F2B4A1G2B4A_UCRT64_METADATA_OBSERVATION_20261229.md). Inga nya externa metadataanrop. M01–M06 och T01/T02/D01–D04 förbrukade, inga retry-grants. N2 förblir documentary candidate.

## 1. Sammanhållen observerad paketnamnsdelgraf

Prefix i tabellen: mingw-w64-ucrt-x86_64-. Versionsvillkor endast där uttryckligen observerade. Åtta version/digest-katalogidentiteter har dokumenterats i två tidigare kvitton; de är inte ett autentiserat gemensamt snapshot.

| Observerad paketidentitet | Deklarerade direct runtime package dependencies |
| --- | --- |
| gcc 16.2.0-9 | binutils, crt, gmp, headers, isl, libgcc (=16.2.0-9), libstdc++ (=16.2.0-9), mpc, mpfr, windows-default-manifest, winpthreads, zlib, zstd |
| binutils 2.47-6 | gettext-runtime, zlib, zstd |
| crt 14.0.0.r861.g1ab7bf398-1 | headers |
| headers 14.0.0.r861.g1ab7bf398-1 | inga deklarerade direkta runtime package deps på tidigare katalogpost |
| libgcc 16.2.0-9 | libwinpthread |
| libstdc++ 16.2.0-9 | libgcc (=16.2.0-9), libwinpthread, tzdata |
| winpthreads 14.0.0.r861.g1ab7bf398-1 | crt, libwinpthread (=14.0.0.r861.g1ab7bf398) |
| windows-default-manifest 20260815-2 | inga deklarerade direkta runtime package deps på tidigare katalogpost |

17 distinct names, 23 distinct directed edges, 8 observed version/digest entries, 9 unresolved. libwinpthread har tre inkommande edges och ett explicit versionsvillkor; pkgrel och egen version/hash okända. tzdata har en edge från libstdc++. zlib/zstd två var från GCC och Binutils; gettext-runtime en från Binutils. gmp/isl/mpc/mpfr vardera en från GCC. Inga antaganden om utgående edges från ännu olästa noder, faktiska compiler/link inputs, version satisfaction under package-manager semantics, optional deps, source/build deps, provider aliases eller faktisk installer-/runtime closure. 8/17 är endast kända dokumentära namn (föränderlig nämnare), ingen readiness-procent. Tidigare matchande labels och kataloghashes utgör varken binärhashar, signature verification eller säkerhetsbedömning.

## 2. Föreslagen separat 4b.3a – sex metadata-URL-poster

Prioritering (planeringsbeslut, inte kompatibilitetsbedömning): två nytillkomna runtime leads först för att följa tidigare observerat exact constraint och C++-runtime edge; därefter de fyra kvarvarande GCC-only namnen gmp/isl/mpc/mpfr som sammanhängande grupp för evidence discovery. De tre Binutils-relaterade namnen inklusive de två delade compression dependency leads skjuts till separat review; deras säkerhetsrelevans nedprioriteras inte. D05–D11 behåller tidigare slot-identiteter; D12/D13 är nya destinationshypoteser, inte observerade URL:er.

| Slot | Exakt föreslagen URL (inte öppnad här) | Tidigare observerad incoming edge |
| --- | --- | --- |
| D12 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libwinpthread | libgcc, libstdc++, winpthreads |
| D13 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-tzdata | libstdc++ |
| D05 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gmp | gcc |
| D06 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-isl | gcc |
| D07 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpc | gcc |
| D08 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpfr | gcc |

Separat ägarbeslut efter merge av denna dokumentation: max sex tool-level URL-poster, en batch, max 15 minuter totalt, 0 SEK tillkommande kostnad. Metadata/text-only; inga sökningar, följdlänkar, retry, fallback, pagination, login, package-/archive-/signature-/SDK-filer, nyckelimport, install, build eller Actions-dispatch. Inga M01–M06/T01–T02/D01–D04 upprepningar. Ny uttrycklig acceptans av tidigare tekniska begränsningar: faktiskt HTTP/redirect/cache/fysiska bytes/billing kan inte hårdmätas via verktyget, och katalogobservationen är inte atomär live registry snapshot. Ingen medveten cross-host redirect; rapportera observerad canonical encoding/same-host redirect eller fel. Om budget/roster inte kan följas, HOLD före läsning.

Returnera requested/returned location, läsbarhet, repo, package name, version, archive filename, publicerat SHA-256, build date/packager om synligt, direct dependency constraints och eventuella nya name leads. Saknad/mismatch/otillgänglig post ger HOLD, ingen ersättningsläsning. Bevara libwinpthread constraint exakt; inget antagande om pkgrel/epoch eller automatisk uppgradering. Om alla sex är läsbara betyder det endast observation, inte closure. Nya edges får inte utöka aktuell grant. Alla svar från redan skickad gemensam batch får bedömas; inga efterföljande anrop.

## 3. Senare 4b.3b – avskild återstående scopehypotes

| Slot | Exakt hypotetisk URL | Tidigare observerad incoming edge |
| --- | --- | --- |
| D09 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zlib | gcc, binutils |
| D10 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zstd | gcc, binutils |
| D11 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gettext-runtime | binutils |

D09–D11 ej godkända nu eller automatiskt efter 4b.3a. Ny repo-only graph review, eventuell ny roster om nya name leads uppstår, separat owner grant för antal/tid/kostnad och begränsningar. Ingen garanti att nio katalogposter räcker. Designbeslut om stopp efter observerade name leads: vid återkommande expansion eller version drift, välj hellre separat kvalificering av sammanhängande autentiserat index/snapshot än obegränsad rolling-catalog traversal. Ingen sådan hämtning här.

## 4. 4b.4 – krav på autentiserad snapshot och publisher binding (design, inte genomförande)

| Krav | Tillgänglig dokumentär evidens | Saknad evidens / separat kvalificeringsgrind |
| --- | --- | --- |
| Kanal och exact snapshot | UCRT64 metadata lead, åtta individuella katalogidentiteter | Immutable identifier/time/repository index och dess authentication/integrity policy, independent source identity, coherent package set; ingen implementation eller distributionsplats vald |
| Trust bootstrap | T01 beskriver huvud-/packager keys och life-cycle; T02 utkast | Full trusted key fingerprints via oberoende granskad kanal, distribution policy, revocation och giltighet vid relevant signing time; inga key imports |
| Signer och bytes | CI packager labels, publicerade SHA-256, ej följda CI-länkar | Exakta index-/arkivbytes, signaturmaterial, signer binding till betrodd nyckel, digest verification, explicit checks av signature coverage och revocation; inga bytes här |
| Dependency resolution | 17 namn/23 edges, tre uttryckligen observerade constraint relations (GCC→libgcc, GCC→libstdc++, libstdc++→libgcc) på 16.2.0-9 plus winpthreads→libwinpthread constraint | Coherent snapshot resolver, aliases/provides, full runtime/build/source/optional policy, package version semantics, exact declared and actual closure; ingen package manager invocation |
| Source/build/runtime | Historiska N1 fixtures och pinned recipes, N2 separata lead | Full source tree + build recipe, exact toolchain/SDK/backends/headers/helpers/link inputs, independent builder och reviewer, signed distribution evidence, loaded modules/OS/AV samt execution envelope; separat scope |
| Security/licensing | Tidigare katalogadvisories för Binutils/libgcc/libstdc++; inga oberoende kontroller | Exact version/patch/security review, dependency license assessment och suitability; ej vulnerability-free eller legal clearance |

Föreslagen framtida manifeststruktur (icke-auktoriserande): repository/channel/architecture, immutable snapshot identity, authenticated index byte hash och signed-coverage record, signer fingerprint och trust-policy reference, observation timestamp och reviewer, per package name/version/epoch/pkgrel/archive/digest/signature/source identity/dependency constraints samt resolved graph och avvisade aliases; record independent verification results separat från claimed metadata. Fält för faktisk selection/permission kvar null/false. Inga gissade snapshot-URL:er eller nyckelpins, ingen faktisk signaturkontroll; först nomineras exakt läs- och verifieringsmetod i repo-only design och separat owner decision. Kataloghash får aldrig bli trust anchor. N1 historical base ersätts inte; N2 separat expected manifest och regression först när evidence finns.

## 5. Kontroller och disposition

9/9 documentary ad hoc consistency checks PASS: 17 names/8 observed; 23 unique edges; exact nine unresolved coverage; disjoint six/three slots; no overlap with 12 consumed URL slots; prior GCC constraints and new exact constraints retained; five PARTIAL/two MISSING B-matrix; all scope selections null and permissions false; 41/41 Git pins. B01–B07 fortfarande fem PARTIAL/två MISSING, sex UNKNOWN/åtta NOT_RUN. All actual execution HOLD. Inga tests av runtime/build eller faktisk signaturverifiering i detta steg. 4a.1g2c, Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null. Common source acquisition orörd.

Three mandatory current main docs, AGENTS, project rules/backlog/roadmap/decisions, PR preflight, storage, inbox och referenced evidence lästa. 23 observerade open PR sets (state/head/update/paginated filenames), nio äldre central-only REVIEW, inga aktuella observerade target overlaps; not atomic or authoritative census. Inbox tidigare UTKAST/README och noll observerade exact-title open issues. Entire prior main retained, unique handover append. Inga nya externa metadata reads, privata data, provider/storage operations, programdownloads, installationer, builds, runtime, cloud/production, policy/source/workflow changes eller new paid resources initierade. Ingen auto-merge. Next: separate owner choice 4b.3a exact six metadata-only roster.
