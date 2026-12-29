# GD9.6e6f.2b.4a.1g2b.4b.1 – UCRT64 trust och prioriterad dependency-metadata / HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2669](https://github.com/dahlinrobert-lgtm/Skog/pull/2669) verifierad mergad, bas `5ea0ca2f3a5fc5f85e2521fca970b9d26ebc1828`. Robert godkände exakt sex offentliga metadata-URL-poster enligt [planen](SKOGSSIKT_GD9_6E6F2B4A1G2B4B_UCRT64_TRUST_DEPENDENCY_PLAN_20261229.md), högst 15 minuter och 0 SEK tillkommande kostnad inklusive tidigare redovisade tekniska begränsningar; inga nedladdningar, installationer, kompileringar eller omkörningar. Grant förbrukad.

## 1. Utförd dokumentär observation

Ett web-open-anrop med samtliga sex godkända URL-poster samtidigt (verktygsrapporterad tid 1,0 s, ej total uppgiftstid). 6/6 läsbara extrakt, markerade crawl today. D02 rapporterades med canonical percent-encoding av plus-tecknen på samma host; ingen självständig redirectkedja verifierad. Ingen ny sökning, följdlänk, retry, fallback, login, paket-/signatur-/SDK-fil eller build/install. Underliggande HTTP/cache/redirect/fysiska bytes/billing ej hard-measurable; ingen extra betaltjänst eller resurs initierad. Inte atomär live registry snapshot, originalbytes eller autentiserad attest. Projektets ordinarie Git-läsningar/publicering separata.

| Slot | Exakt begärd URL | Utfall |
| --- | --- | --- |
| T01 | https://www.msys2.org/dev/keyring/ | Läsbar, dokumenterad keyringstruktur och ändringshistorik. |
| T02 | https://www.msys2.org/wiki/Signing-packages/ | Läsbar, uttryckligen utkast om signering och pacman trust; ingen verifierad signatur. |
| D01 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libgcc | Läsbar, ucrt64, 16.2.0-9 matchar tidigare deklarerad GCC constraint. |
| D02 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libstdc++ | Läsbar, ucrt64, 16.2.0-9 matchar tidigare deklarerad GCC constraint. Returned URL: https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libstdc%2B%2B. |
| D03 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-winpthreads | Läsbar, ucrt64, 14.0.0.r861.g1ab7bf398-1. |
| D04 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-windows-default-manifest | Läsbar, ucrt64, 20260815-2. |

## 2. Trust-evidens: dokumenterad modell, inte verifierad nyckel

T01 listar tre huvudnycklar och två packager-nycklar, fulla fingerprints, uppger signering av packager-nycklar med minst tre huvudnycklar. Changelog uppger avaktiverade nycklar, inklusive tre 2026-12-08; detta visar att livscykel måste beaktas, inte aktuell självständigt verifierad revocation status. T02 är uttryckligen ett utkast; beskriver separata pacman-keystore-regler, keyring-medlemskap och huvudnyckelgodkännande samt paketsignering. Dokumentär trust-policy-lead stärkt trots tidigare M02 inaccessible; M02 varken återläst eller omklassificerad. Ingen fingerprint vald/importerad, ingen nyckel-/signaturfil läst, signer identity eller CI publisher binding ej verifierad. Inte tillräckligt för att bootstrappa trust från samma kanal eller etablera authenticated manifest. Oberoende verifiering av exakta trust anchors, revocation/rotation, signer binding och snapshot krävs innan faktisk arkivåtkomst.

## 3. Fyra observerade katalogidentiteter

Publicerade SHA-256-värden, inte beräknade över arkivbytes. Alla fyra poster anger CI som packager, med observerade CI-länkar ej följda. Build-daternas timezone okänd.

| Arkivnamn (prefix mingw-w64-ucrt-x86_64-) | Publicerat SHA-256 | Katalogens build date |
| --- | --- | --- |
| libgcc-16.2.0-9-any.pkg.tar.zst | `26166b44c58f27b1425f58ef7d774dde170716cf1b2e4efd37e827a96e6fe8c7` | 2026-12-24 15:46:42 |
| libstdc++-16.2.0-9-any.pkg.tar.zst | `a5f84e7ef4c3509d92ece3600c8bea4330a4d49ca85050391e51d24205c21005` | 2026-12-24 15:46:42 |
| winpthreads-14.0.0.r861.g1ab7bf398-1-any.pkg.tar.zst | `4f4848b870a50bef0e27f1d9782784f4e4b1adf4ba64bbabf29fafc92c1f9ffc` | 2026-12-28 13:56:35 |
| windows-default-manifest-20260815-2-any.pkg.tar.zst | `89628e74280d03c8a49e6addebc1b7a9ead85629754f0fb7df36d66dcc035730` | 2026-12-27 19:20:11 |

GCC/ libgcc/ libstdc++ version labels align; no validated immutable coherent snapshot. D03's version label matches earlier CRT/headers label; source revision not verified. D03 is not D03's separately named runtime dependency libwinpthread. D04 metadata lists default-manifest.o; actual selected resource/link inputs and thread model remain UNKNOWN. D01/D02 catalog lists CVE-2023-4039 with reported fix date threshold; no independent advisory, patch or license evaluation performed. No vulnerability-free claim.

## 4. Uppdaterad observerad runtime package name-delgraf

Prefix enligt ovan. Tidigare 15 noder/17 edges, fyra version/digest-observationer, 11 unresolved. Nya deklarerade edges:

| Från | Direct dependencies |
| --- | --- |
| libgcc | libwinpthread |
| libstdc++ | libgcc (=16.2.0-9), libwinpthread, tzdata |
| winpthreads | crt, libwinpthread (=14.0.0.r861.g1ab7bf398) |
| windows-default-manifest | inga deklarerade direkta runtime package dependencies |

17 distinct names, 23 directed edges, åtta observerade katalogidentiteter, nio unresolved names: gettext-runtime, gmp, isl, libwinpthread, mpc, mpfr, tzdata, zlib, zstd. Sju tidigare deferred leads plus två nya (libwinpthread, tzdata). Exakt D03 dependency constraint återges utan att anta pkgrel eller faktisk match. Build dependencies, provider aliases, optional dependencies, source recipes, actual runtime load graph och full transitive closure ej härledda. Katalogdelgraf inte SBOM, installer set eller validerad link-map.

## 5. Disposition och nästa steg

**Metadataobservation PASS 6/6 läsbara; package/trust qualification HOLD.** N2 är en kandidat, inte ett installerbart eller godkänt paket. B01–B07 fortfarande fem PARTIAL/två MISSING, sex UNKNOWN/åtta NOT_RUN, actual selections null. Historiska N1 pins och separat N2 expected manifest/regression oförändrade; common source acquisition untouched.

Nästa 4b.2: repo-only sammanställning av uppdaterad dependency-delgraf, trust/authenticated snapshot- och signer-gap; prioritera exakt senare roster efter beroenden/risk och budget, separat ägarbeslut innan någon ytterligare extern metadataåtkomst. Nio återstående runtime name leads är inte automatiskt godkända; även ytterligare leads kan uppstå. Undvik att successiva rolling-catalog reads misstolkas som verifierad closure. Före 4a.1g2c behövs sammanhängande authenticated manifest, verifierade keys/signatures/archive bytes, pinning och full source/build/dependency closure, säkerhets-/licensbedömning, oberoende reviewer/builder och separata godkännanden för faktiskt arbete. Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null.

## 6. Kontroller och preflight

8/8 dokumentära ad hoc checks PASS: sex returned entries; crawl markers; fyra repo/version-label matches med staged expected strings; fyra unika 64-hex digestfält; två återgivna version constraints i nya metadata; 17 unika nodes/23 unika directed edges; nio unresolved inklusive två nya; 41/41 inherited exact Git pins. Kontroller av textobservationens konsistens, inte tekniskt runtime-godkännande. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope V1, tidigare metadata och plan lästa. 23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras genom unik additiv AI_HANDOVER. Ingen runtime/build/install, private data, source/data/workflow/policy/cloud/storage/production change eller extra kostnad initierad. Ingen auto-merge.

## 7. Publiceringsomkontroll efter #2670

Publication refresh after verified merge [#2670](https://github.com/dahlinrobert-lgtm/Skog/pull/2670): main `86d8ac938f6a416561e24495ae48df83b3e1801f`. Original evidence candidate `0457ab847e32c8234c0c6ce240859c6094174898` retained. Metadata grant not repeated; all original findings preserved. Three mandatory status documents reread, 41/41 inherited exact Git pins rechecked, 23 observed open PR sets with nine older central-only overlaps (REVIEW), no current observed target overlap; census not atomic or authoritative. New PM035 handover fully preserved. No new runtime or external provider calls. No auto-merge.
