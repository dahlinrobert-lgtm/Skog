# GD9.6e6f.2b.4a.1g2b.4 – ny gemensam byggbaslinje, kandidatnominering och evidence-roster (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2664](https://github.com/dahlinrobert-lgtm/Skog/pull/2664) verifierad mergad, main `28bf026eaeab0bcc15fce4d316c064f5d2ecaab1`. Robert valde B: dokumentär ny-baseline krav- och kandidatnominering, **inte** externa metadataanrop, toolchain-installation, build, runtime eller faktisk baseline selection. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope V1, B-matrix, 4a.1f, 4a.1g2b–b3 lästa; 41/41 Git-referensblobbar match. Tidigare 6/6 och 3/3 grants förbrukade, inga omkörningar.

## 1. Nominering N2-lead (endast utredning, ej vald artefakt)

Föreslå en **MSYS2 UCRT64 x86_64 GCC/MinGW-w64** channel-hypotes som första nya jämförelseväg. UCRT-kompatibilitet är ett designmål baserat på de historiska API-set-importerna, inte ett krav på identisk historisk driver eller bevis för den föreslagna kanalens faktiska CRT. Befintliga katalogobservationer gäller `mingw-w64-x86_64-*` (mingw64); GCC 16.2.0-9 och Binutils 2.47-6 där får inte överföras till UCRT64 som version/hash/pin. UCRT64 och de föreslagna URL:erna är i detta steg **obekräftade destinationshypoteser**, inte hämtade katalogposter. Ingen exakt version, compiler backend, thread model, SDK, package digest, publisher/signing-key, repo snapshot, builder eller reviewer nomineras som verifierad.

N2 syftar till en återanvändbar Windows x86_64 C17/Win32 native boundary för projektets alla källor. Behåll N1 seeds och historisk GCC 15.2.0, driver-/PE-/receipt-pins som separat arkiv; ny expected manifest är separat, inget omskrivet history. Ingen ny provider-/source-specifik reader, ingen ändring av Python shared policy, Windows Job/guarded reader eller live downloader.

## 2. Förslag till avgränsad extern metadataobservation 4a.1g2b.4a (inte beviljad)

Exakt sex primära URL-poster, en gång vardera; inga sökningar eller följdlänkar. Observera endast offentlig text/katalogmetadata. Roster är föreslaget, inte läst eller påstått korrekt aktuellt.

| Slot | Exakt begärd URL | Efterfrågad evidens |
| --- | --- | --- |
| M01 | https://www.msys2.org/docs/environments/ | Official channel/architecture/CRT/toolchain documentation; UCRT64 som designspår |
| M02 | https://www.msys2.org/docs/package-signing/ | Official signing/keyring/trust policy documentation; inte signature verification |
| M03 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gcc | Exact visible package name/version/build/declared deps/digest/source/packager refs |
| M04 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-binutils | Exact visible assembler/linker distribution metadata and declared deps |
| M05 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-headers | Concrete headers provider/version/digest, no virtual aliases substituted |
| M06 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-crt | Concrete CRT provider/version/digest, no virtual aliases substituted |

Föreslagen gräns: max 6 tool-level metadata URL reads, 15 minuter total uppgiftstid, 0 SEK godkänd tillkommande kostnad; separat ägargrant krävs. Ingen package/archive/SDK/signaturfil, login, installation, build, Actions eller programkörning. Ingen retry, pagination, fallback, ny sökning, mirror/asset/source-link eller annan host. Vid avvikande/misslyckad endpoint/okänd budget, stoppa berört prov, HOLD; rapportera observerade entries inkl fel, ingen ersättnings-URL. Verktyget kan inte hard-measure HTTP/redirect/cache/fysiska bytes/billing eller garantera live atomär snapshot; endast om ägaren separat accepterar denna begränsning och verktyget kan redovisa exact URL roster. Om verktyget uppvisar canonical same-host redirect, dokumentera observation, inte som ny manuellt initierad read; inga cross-host redirects avsiktligt. Ingen tidigare 6/6 eller 3/3 observation upprepas.

Här kvalificeras endast om **en enda namngiven kanal har konkret documentary candidate lead**. Även sex positiva metadataobs är inte verifierad signature, immutable repository snapshot, faktisk artifact/digest, publisher trust, complete transitive dependency closure eller build approval. Ingen påstådd licens-/CVE-qualification.

## 3. Efterföljande evidenspaket – separat scope och beslut

Efter 4a.1g2b.4a: frys endast observerade poster som metadata, jämför M01–M06 kanal/target/versions/digests; saknad konkret provider eller mismatch HOLD. Separat proposal för exakt repository snapshot och authenticated package index/manifest, signing-key fingerprint/trust policy (reviewer independently verifies), source build-recipe commit, full transitive runtime/build dependency graph med exact versions/digests, toolchain compiler backend/specs/assembler/linker och headers/CRT/libs/link-inputs. Den tidigare mingw64 dependency-listan är en jämförelsemall, aldrig UCRT64 closure. Även framtida metadata-/signature-/archive access explicit scope; ingen implicit download eller trust-store change.

B01–B07 gemensamma krav oförändrade: B01 pinned full source + include closure, B02 toolchain origin/closure, B03 actual SDK/CRT/include/link closure, B04 immutable isolated environment/recipe, B05 independent exact binary comparison, B06 distribution/signature/custody, B07 separate loaded runtime/normal OS policy. Dokumentera GCC/target/ABI/CRT/thread-model/flags/PE/warnings/behavior delta som **ny baseline** och jämför within-baseline exact outputs; gamla pins kvar. Bevara 4096/144-byte fixtures, source policy, hard wire/lifecycle/no-egress/custody gates. Review roller: producer, independent builder och independent reviewer med separat owner nomination; ingen självattest eller kontakt nu. För framtida build scope krävs exact immutable source/toolchain/SDK/environment/reviewer, verifierbar tids-/kostnads-/process-/resource isolation, approved custody/cleanup och separat owner grant; inte här.

## 4. Status och disposition

B01–B07 5 PARTIAL/2 MISSING, 4a.1f sex UNKNOWN/åtta NOT_RUN; 4a.1g1 valfält null, permission false, actual wire cap och kill/reap/cleanup budget null. N2 kanalhypotes ej verifierad, **HOLD**. Nästa owner-beslut: godkänn eller avstå från de sex föreslagna metadata-läsningarna (exakt roster, budget och teknisk begränsning), inte en build. Därefter 4a.1g2c bara efter full qualification inputs och separate grant; Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD. Ingen faktisk private/data/cloud/storage/production/workflow/policy change; ingen ny kostnad initierad.

## 5. Dokumentkontroll och publicering

41/41 exact Git pins match, 7 evidence rows 5 PARTIAL/2 MISSING; all selected null/permission false, six P UNKNOWN/eight gate NOT_RUN; oförändrade 4096/144-byte fixtures. Kontroll av roster: sex unika ej tidigare använda primära URL:er, fyra UCRT64 package-hypoteser och två dokumenthypoteser; inga actual external reads. 23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras med unik additiv AI_HANDOVER-sektion. Inga runtime/build tests eller auto-merge.

### Publication HOLD

Omedelbar preflight före PR-creation fann ny aktiv [#2665](https://github.com/dahlinrobert-lgtm/Skog/pull/2665) med AI_HANDOVER-overlap; main oförändrad, 24 observerade öppna PR. Kandidatbranch redan sparad och två filåterläsningar matchade före denna HOLD. Ingen PR öppnad; inga main-skrivningar eller nya externa läsningar. Efter #2665 terminal, fresh main/preflight, återanvänd dokumentär roster och unik handover-append på färsk main. Ingen auto-merge.

### Ny publiceringspreflight efter #2665

#2665 verifierad mergad, fresh main `17def6645e37dd6d267f7110a5c2452d348f70b6`, tre obligatoriska main-filer lästa, 41/41 Git-pins oförändrade. Kandidatdoc exakt återläst från 55779b6b3b6ee185c7f95b376e7697c369acb393, endast additiv preflight; sex föreslagna URL-poster och alla begränsningar oförändrade. 23 observerade öppna PR sets state/head/updated och filnamn, nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Hela tidigare main inklusive PM035 external supervisor bevaras med unik handover-append. Ingen ny extern läsning/omkörning; metadata-grant fortfarande ej beviljad. Ingen auto-merge.
