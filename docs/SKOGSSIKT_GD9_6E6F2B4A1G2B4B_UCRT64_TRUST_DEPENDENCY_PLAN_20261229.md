# GD9.6e6f.2b.4a.1g2b.4b – UCRT64 trust- och dependency-gap plan (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2668](https://github.com/dahlinrobert-lgtm/Skog/pull/2668) verifierad mergad, main `60aa1d849439d4ecc78f9d6da35fa7e0fff65d67`. Repo-only dokumentär plan, ingen ny extern grant. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope V1, B-matrix, independent acceptance V1 samt N2 nomination och [metadataobservation](SKOGSSIKT_GD9_6E6F2B4A1G2B4A_UCRT64_METADATA_OBSERVATION_20261229.md) lästa, 41/41 Git-referensblobbar match. Föregående 6/6 URL-poster förbrukade, M02 inaccessible, ingen retry. Ingen faktisk program-/arkiv-/signaturfilhämtning, installation, byggkörning eller privat data.

## 1. Deklarerad ofullständig paketdelgraf

Prefix `mingw-w64-ucrt-x86_64-` i alla rader. Från lagrad observationsdoc: 15 distinct package-name nodes, 17 directed declared edges (13+3+1), fyra katalogposter med version/digest, elva unresolved name leads. Detta är inte SBOM, installer set, actual link-map eller transitive closure. Ingen uppgift om djupled för de elva olästa noderna.

| Från | Deklarerade direct runtime package dependencies |
| --- | --- |
| gcc (16.2.0-9) | binutils, crt, gmp, headers, isl, libgcc, libstdc++, mpc, mpfr, windows-default-manifest, winpthreads, zlib, zstd |
| binutils (2.47-6) | gettext-runtime, zlib, zstd |
| crt (14.0.0.r861.g1ab7bf398-1) | headers |
| headers (14.0.0.r861.g1ab7bf398-1) | inga deklarerade direkta runtime package deps på läst katalogpost |

GCC version constraint libgcc =16.2.0-9 och libstdc++ =16.2.0-9 är observerad förväntan, inte egna verifierade package versions/digests. Prioritera dessa två, winpthreads (thread model remains unknown) och windows-default-manifest (actual link/default inputs remain unknown), följt av sju övriga namn. Egen version/hash för samtliga elva okänd. Headers/CRT matchande version labels är inte verifierad source commit. Ingen prioritering är en teknisk kompatibilitetsbedömning; endast ordning för dokumentär evidence discovery.

## 2. Trust före faktisk artefakt- eller byggåtkomst

M02 signeringsdokument otillgängligt via verktyget, ingen 404 eller avsaknad av signing etablerad. Nya föreslagna destinationshypoteser nedan är inte tidigare lästa eller verifierade; ingen automatisk ersättningsläsning. Officiell dokumentation om keyring och signing kan ge trust-policy-lead, inte verifierad publisher-key. Separera (i) dokumenterad utfärdare/trust model och revocation/rotation, (ii) exact authenticated repository snapshot/index/manifest, (iii) publisher-key fingerprint och signer binding verifierad av oberoende reviewer, (iv) verifierad package archive bytes/digest/signature i senare isolerat, explicit godkänt scope, (v) full build/source/dependency closure och runtime/OS approval. Varken kataloghash, HTTPS, Git identity, CI-link eller självrapporterad metadata ersätter signatur- eller provenance-verifiering. Ingen ny trust-store import/change. Binutils katalog advisories kvar som egen säkerhetsbedömningslucka; ingen CVE-/license-bedömning här.

## 3. Föreslagen första avgränsade evidensbatch 4a.1g2b.4b.1 (ej beviljad)

Sex exact primary URL hypotheses, ej verifierade eller öppnade här; två trust-dokument, fyra prioriterade UCRT64 package pages. Separat owner-beslut, max 6 tool-level URL reads, 15 minuter totalt, 0 SEK godkänd tillkommande kostnad. Om tillgängligt verktyg inte kan registrera exakt roster eller budget okänd, HOLD. Metadata/text-only; inga sökningar, följdlänkar, retry, fallback, pagination, arkiv/SDK/signaturfil, login/install/build/Actions. Tidigare accepterad begränsning till tool-level observation (HTTP/redirect/cache/fysiska bytes/billing ej hard-measurable, ej atomär live registry) behöver ny explicit acceptans. Ingen medveten cross-host redirect; rapportera observerade canonical same-host redirects, fel och eventuellt avbrutna poster, inga ersättnings-URL:er eller upprepning av M01–M06. För en batch skickad samtidigt bedöms alla returnerade poster utan ny åtkomst efter fel.

| Slot | Exakt föreslagen URL | Mål |
| --- | --- | --- |
| T01 | https://www.msys2.org/dev/keyring/ | Keyring trust structure, key lifecycle/revocation documentation |
| T02 | https://www.msys2.org/wiki/Signing-packages/ | Package-signing process documentation, not a verified signature |
| D01 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libgcc | Observed own package version/digest and match =16.2.0-9 |
| D02 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libstdc++ | Observed own package version/digest and match =16.2.0-9 |
| D03 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-winpthreads | Observed own package version/digest and direct deps |
| D04 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-windows-default-manifest | Observed own package version/digest and direct deps |

**Stop/bedömning:** saknad trust-doc eller mismatch = HOLD, inte ny väg. Om antingen versionsbunden libgcc/libstdc++ inte är exakt 16.2.0-9 i egen ucrt64 katalogpost, deklarera version drift/mismatch; ingen auto-upgrade av GCC eller återläsning av dess tidigare metadata. Positiva svar är documentary evidence endast, inte qualifier/closure. Alla nya upptäckta transitive name leads registreras separat utan automatisk följdlänk.

## 4. Återstående delgraf och senare scope (inte godkänd)

Efter batch 4b.1 och ny dokumentär review, sju återstående initiala name leads. Följande roster endast planeringshypotes, inte grant; kräver nytt ägarbeslut om exakt kvarvarande scope, antal, tid och kostnad, och eventuell revidering om nya deps upptäcks.

| Slot | Exakt hypotetisk URL |
| --- | --- |
| D05 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gmp |
| D06 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-isl |
| D07 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpc |
| D08 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpfr |
| D09 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zlib |
| D10 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zstd |
| D11 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gettext-runtime |

Total initial roster 13 nya unika URLs (2 trust + 11 package names), etappvis; ingen läsning nu. Batch 2 får inte automatiskt genomföras ens om batch 1 PASS. Full transitive runtime/build/source closure och optional-dep policy måste härledas från verifierat sammanhängande repository snapshot/manifest, inte en rad rolling catalog observations. Exakta package versions/digests och dependency constraints behöver bindas till samma snapshot. Separate authenticated index/keys/source recipes/actual archive/byte verification and independent reviewer, roles/immutable isolated builders/limits require distinct scope and grants. Inget installer set fastställs.

## 5. Status och verifieringar

8/8 dokumentära ad hoc checks: 15 unika namn, 17 unika deklarerade edges, 11 unresolved, disjoint first four/rest seven partition, två exakta GCC version constraints observerade, CRT→headers, 13 unika föreslagna nya URL-poster, ingen M01–M06 upprepning. 41/41 inherited exact Git pins match. B01–B07 fortfarande 5 PARTIAL/2 MISSING, sex P UNKNOWN/åtta 4a.1f gate observations NOT_RUN, actual selections null. Ingen actual signature, package bytes, full dependency closure eller runtime/build approval. Next 4b.1 separate owner-grant; 4a.1g2c bara efter full qualification inputs och separate grant; Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null. Historiska pins och separat N2 expected manifest/regression oförändrade, common source acquisition untouched.

23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras med unik additiv AI_HANDOVER. Ingen new external read, installer/build/runtime, private data, source/data/workflow/policy/cloud/storage/production change eller extra kostnad initierad. Ingen auto-merge.
