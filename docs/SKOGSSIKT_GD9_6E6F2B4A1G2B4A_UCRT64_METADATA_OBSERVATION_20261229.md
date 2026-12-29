# GD9.6e6f.2b.4a.1g2b.4a – UCRT64 metadataobservation, signeringsgrind HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2666](https://github.com/dahlinrobert-lgtm/Skog/pull/2666) verifierad mergad, main `809dbe71b74a7b1bc8411c3c0ddcdb702191dce5`. Robert godkände exakt sex offentliga URL-poster enligt [N2-nomineringen](SKOGSSIKT_GD9_6E6F2B4A1G2B4_NEW_BASELINE_NOMINATION_20261229.md), högst 15 minuter, 0 SEK tillkommande kostnad och tidigare tekniska begränsningar; inga nedladdningar, installationer, kompileringar eller omkörningar. Grant förbrukad. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope V1 och roster lästa; 41/41 Git-referensblobbar match.

## 1. Utförd observation — 6/6 URL-poster, 5 läsbara, 1 fel

Ett web-open-anrop med alla sex godkända URL-poster (batch, verktygsrapporterad tid 1,3 s, ej total uppgiftstid). Inga sökningar eller följdlänkar, manuella retries, ersättnings-URL:er, arkiv-/SDK-/signaturfilhämtningar, login, build eller install. Underliggande HTTP/cache/redirect/fysiska bytes/billing inte mätbara; inga extra betaltjänster/resurser initierade. Ingen redirect rapporterad för de fem läsbara svaren. Extracts markerade crawl today, ej atomär live registry snapshot, originalbytes eller autentiserad attest. Projektets ordinarie Git-läsningar/publicering separata. Alla sex poster skickades samtidigt, alltså ingen efterföljande åtkomst efter det observerade M02-felet.

| Slot | Begärd adress | Utfall |
| --- | --- | --- |
| M01 | https://www.msys2.org/docs/environments/ | Läsbar, UCRT64 dokumenteras med GCC, x86_64, UCRT och libstdc++; MINGW64 separat äldre MSVCRT-kanal. |
| M02 | https://www.msys2.org/docs/package-signing/ | Internal Error, ej åtkomlig via verktyget. Inte verifierad 404, frånvaro av signering eller alternativ URL. HOLD, ingen retry. |
| M03 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gcc | Läsbar, version 16.2.0-9, repo ucrt64. |
| M04 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-binutils | Läsbar, version 2.47-6, repo ucrt64. |
| M05 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-headers | Läsbar, konkret provider 14.0.0.r861.g1ab7bf398-1, repo ucrt64. |
| M06 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-crt | Läsbar, konkret provider 14.0.0.r861.g1ab7bf398-1, repo ucrt64. |

M01 anger UCRT64 som default sedan 2022-10-29 och documenterar MINGW64 deprecation daterad 2026-03-15; ingen följdlänk läst. Det stöder N2 som **documentary lead**, inte val av fungerande runtime eller godkänd version. M02-fel innebär brist på signerings-/keyring-evidens, inte säkerhetsbedömning av kanalen. Katalogen för Binutils listar vulnerability entries; ingen separat sårbarhets-/patch-/licensbedömning genomförd.

## 2. Fyra observerade katalogidentiteter

Alla fyra archive names och SHA-256 är återgivna från respektive UCRT64-sida; inte beräknade över hämtade bytes, inte signerad manifest eller faktiskt compiler-driver-hash. Samtliga katalogers packager är CI; länkar till build jobs synliga men ej följda. Build-daternas timezone okänd.

| Arkivnamn | Publicerat SHA-256 | Katalogens build date |
| --- | --- | --- |
| mingw-w64-ucrt-x86_64-gcc-16.2.0-9-any.pkg.tar.zst | `6e76f9c6e221d5e00c3a61db8329ab8d12e0a1d2eb191f408815dc5b04f35be8` | 2026-12-24 15:46:42 |
| mingw-w64-ucrt-x86_64-binutils-2.47-6-any.pkg.tar.zst | `56d60dbaafbc1c28cce79d5525c0b9a3c7bf4f2844f1b0ce4749391f1ceb1b2e` | 2026-12-29 01:38:24 |
| mingw-w64-ucrt-x86_64-headers-14.0.0.r861.g1ab7bf398-1-any.pkg.tar.zst | `aff54af5d1a3a82e3e66cdd088f6696e6d5fa024f3ec3cab208d14aa2325ecad` | 2026-12-28 13:30:12 |
| mingw-w64-ucrt-x86_64-crt-14.0.0.r861.g1ab7bf398-1-any.pkg.tar.zst | `026474a40eeefa82fa05277bf737a476f4f1629260f8437974bedfb619b38008` | 2026-12-28 13:47:51 |

De tidigare MINGW64 GCC-/Binutils-observationerna har samma version labels men **andra digestvärden**; inga MINGW64 pins överförda. Headers/CRT konkreta provider-versioner matchar varandra; CRT deklarerar headers som direkt dependency. Det gemensamma korta revisionselementet i versionssträngarna är inte verifierad source commit. Ingen actual SDK-/include-/link closure, binary, artifact signature eller publisher identity verifierad.

## 3. Deklarerad dependency-delgraf

Prefix `mingw-w64-ucrt-x86_64-`. GCC deklarerar 13 direkta runtime package dependencies: binutils, crt, gmp, headers, isl, libgcc, libstdc++, mpc, mpfr, windows-default-manifest, winpthreads, zlib, zstd; libgcc/libstdc++ båda exakt =16.2.0-9 enligt katalogen. Binutils deklarerar tre: gettext-runtime, zlib, zstd. Headers deklarerar inga direkta runtime package deps, CRT deklarerar headers. Bland de fyra lästa katalogposterna återstår **11 distinct name leads** utan version/digest-observation för egna paket: gmp, isl, libgcc, libstdc++, mpc, mpfr, windows-default-manifest, winpthreads, zlib, zstd, gettext-runtime. Detta är inte komplett transitive runtime/build closure, actual link map eller installer set; optional/build deps och source recipes kräver separat evidence. Inga följdlänkar lästa.

## 4. Disposition och nästa steg

**Metadataobservation genomförd (5/6 läsbara); N2 concrete channel/package lead; kvalificering HOLD.** UCRT64 identifierad, fyra katalogidentiteter observerade; M02 otillgänglig. B01–B07 fortfarande 5 PARTIAL/2 MISSING, sex UNKNOWN/åtta NOT_RUN, actual selections null. Inga installations-/exekveringsgrants. Nästa 4a.1g2b.4b: repo-only dokumentär dependency-gap och trust-evidence plan, föreslå **separat** exact owner-approved metadata roster för signing/keyring/source trust och återstående closure utan att repetera M01–M06. Ingen ersättning av M02 genom denna grant; signeringsendpoint måste nomineras och klareras separat. Version-/security-/license-review, signerad authenticated repository snapshot, faktisk byte-/signature verification, full source/build/dependency closure och oberoende reviewer/builder/limits kvarstår. 4a.1g2c separat build gate; Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null. Inga private data, storage, source/data/workflow/policy/cloud/production changes.

## 5. Kontroller och preflight

8/8 dokumentära ad hoc checks PASS: exakt sex roster-return entries, explicit M02 failure, UCRT64 environment, fyra konkreta repo/version/filename/64-char digest, fyra unika digests, headers/CRT version och dependency, GCC 13 deps incl tre observerade, 41/41 Git pins. Checks av observationens konsistens, inte teknisk godkännandekredit. 23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras med unik additiv handover. Ingen auto-merge.
