# GD9.6e6f.2b.4a.1g2b.1 – exakt release-metadata, byggkvalificering HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2655](https://github.com/dahlinrobert-lgtm/Skog/pull/2655) merged (observation från föregående steg). Main `566b78419b680a13fc777b2329a6a39be6c7de25`. Robert godkände alternativ A, högst tre metadataanrop, 15 minuter och 0 SEK tillkommande kostnad inklusive tidigare redovisade tekniska begränsningar; inga nedladdningar, installationer, kompileringar eller omkörningar. Grant förbrukad. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, föregående observation och scope-specifikation lästa; 41/41 Git-referensblobbar matchar.

## 1. Utförd avgränsad observation

Externa tool-level GET entries, exakt 3/3:
1. `https://api.github.com/repos/niXman/mingw-builds-binaries`: repo ID 446033510, full_name niXman/mingw-builds-binaries, owner.login niXman, public, archived=false, default_branch main, beskrivning MinGW-W64 compiler binaries, homepage tom.
2. `https://api.github.com/repos/niXman/mingw-builds-binaries/releases?per_page=10&page=1`: tio poster på en sida, två GCC 15.2.0-leads. Ingen ytterligare pagination.
3. `https://api.github.com/repos/niXman/mingw-builds-binaries/releases/287813943`: direkt metadata för observerad rev1, vald för dokumentär detalj eftersom den är nyare än rev0 inom samma observerade GCC-version. Ingen annan releasehämtning.

Tre separata GitHub connector-läsningar (verktygsrapporterad tid 0,4 s vardera; ej mätning av hela sessionen). Underliggande HTTP/cache/redirect/bytes och billing inte observerade; inga extra betaltjänster/resurser initierade. Ingen manuell retry, ingen asset-URL hämtad, inga binärer, credentials, install/build/launch eller extern kontakt. Projektets ordinarie Git-läsningar/publicering separata. Inga ytterligare metadataanrop på samma grant.

## 2. Observerade release-identiteter

| Tag | Release-ID | Publicerad UTC | Assets | Immutable |
| --- | ---: | --- | ---: | --- |
| 15.2.0-rt_v13-rev0 | 239561597 | 2025-08-13 06:03:12 | 10 | false |
| 15.2.0-rt_v13-rev1 | 287813943 | 2026-02-18 18:20:33 | 10 | false |

[Revision 1](https://github.com/niXman/mingw-builds-binaries/releases/tag/15.2.0-rt_v13-rev1): author.login niXman, target_commitish main, draft=false, prerelease=false. List- och direktobservation matchar valda identitetsfält, release-text och samtliga tio asset-ID/namn/storlek/digest/state. Inte atomisk versionsbindning; mutable release, target main inte verifierad source commit. GitHub-konto/release-label inte verifierad publisher-nyckel eller signatur; ingen oberoende upstream-crosslink eller publisher-kontroll i detta prov. Inte bekräftat att detta repo eller release producerade historisk GCC-driver.

Revision 1 notes deklarerar bland annat Binutils 2.46.0, mcfgthread 2.3-ga.1, GDB 17.1, Python 3.14.3, OpenSSL 3.6.1, sqlite 3.51.2, expat 2.7.4 och xz-utils 5.8.2. Revision 0 notes deklarerar bland annat MinGW-W64 v13 och Binutils 2.45. Notes är självrapporterade förändringar, inte komplett SBOM, source-to-binary eller dependency closure. Licenser och sårbarhetsstatus inte verifierade.

## 3. Exakta x86_64 asset-leads (metadata, inga bytes)

Fem i686-arkiv utanför den historiska x86_64-targeten, fem x86_64. Alla tio katalogposter state uploaded, positiva storlekar och SHA-256 digest-fält. Följande fem x86_64-arkiv är inte nedladdade eller valda för installation. SHA-256 nedan är publicerad katalogmetadata, inte beräknade hashvärden:

| Asset | ID | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `x86_64-15.2.0-release-mcf-seh-ucrt-rt_v13-rev1.7z` | 358709837 | 103343981 | `dc9aabbc13e3bf1e90d9059e167075893fc3b3738f4a26a288de0527777c9828` |
| `x86_64-15.2.0-release-posix-seh-msvcrt-rt_v13-rev1.7z` | 358709846 | 103355261 | `cd21f5b1fd07ca87aa02c6c48537eb8791a441393ca03f1b88ebce53987512c1` |
| `x86_64-15.2.0-release-posix-seh-ucrt-rt_v13-rev1.7z` | 358709844 | 103193634 | `029bd02b5bce7c10fd9476165b3fe178239fe1838ad62516b5c3e0921bb283cf` |
| `x86_64-15.2.0-release-win32-seh-msvcrt-rt_v13-rev1.7z` | 358709842 | 103389281 | `70b153eb861bfacfee07d2901c9c2382ffdfa0bd2a027a8c00d78db40fae4d7f` |
| `x86_64-15.2.0-release-win32-seh-ucrt-rt_v13-rev1.7z` | 358709845 | 103228838 | `1afa658ae7a86c13ea4a4222a2ea746dc657f7c23dfbdb756f86d9f910ee2749` |

Ingen signatur-/attestationfil bland release-assets i den lästa metadataresponsen (endast tio .7z); detta bevisar inte att signaturer saknas överallt. Inga tag-commit, signeringsnycklar, source manifests, arkivbytes, gcc.exe hash, PE/SDK/backend/loader eller faktiskt länkade moduler verifierade. Historisk driver SHA-256 från 4a.1g2a avser annat objekt; match kan inte härledas ur arkivdigest. Skillnader MCF/POSIX/Win32 och UCRT/MSVCRT behöver jämföras mot historiskt recept/krav, inte godtyckligt välja en variant. Val av en release för detaljgranskning är inte val av asset, toolchain eller owner package.

## 4. Disposition och nästa steg

**Metadataobservation klar; byggkvalificering HOLD.** Konkret release-lead finns, fem x86_64-asset-leads med katalogdigest. B01–B07 fortfarande fem PARTIAL/två MISSING; sex UNKNOWN, åtta NOT_RUN. Scope-spec selected-fält null; ingen historisk reproduktionslikhet, SDK-closure, signatur, oberoende byggkedja eller faktisk Windows-runtime kvalificerad. Ingen ny version eller fallback väljs automatiskt.

Nästa 4a.1g2b.2: dokumentär variant- och proveniensbedömning mot befintliga Git-pins och historiskt recept, särskilt krav på CRT/thread model och publicerings/source-tag/signatur/closure-evidens. Först om ett exakt asset kan nomineras med motiverad kravmatch, förbered separat godkänt evidence-scope och verifierbar publisher/release/source/closure. Om otillräcklig evidens, HOLD; alternativa toolchain-versioner kräver separat ägarval. Ingen ny extern läsning genom denna doc. 4a.1g2c independent build qualification först efter exact immutable isolated candidate, separata reviewer/builder-roller, faktisk verifierbarhet och separat build-grant; därefter missing native Windows seams, 4a.2 separat owner-local synthetic once, 4a.3 actual custody/access, 2b.5/2c/3. GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null. Inga privata data, source/data/workflow/policy/cloud/storage/production changes.

## 5. Kontroller och preflight

8/8 ad hoc dokumentkontroller PASS: repoidentitet, två 15.2.0-leads, exakt release-ID/tagg, list/direct-fältmatch, tio unika positiva asset-poster/digestformat/state, fem x86_64, mutable flag, 41/41 befintliga Git-pins. Inga runtime- eller byggtester. 23 observerade öppna PR sets state/head/updated/filnamn; nio äldre central-only REVIEW (andra workstreams, unik append på färsk main), inga aktuella observerade målöverlapp; census ej atomärt lås, ej auktoritativt komplett. Inkorg: tidigare UTKAST/README, noll observerade exact-title open issues. Hela tidigare main bevaras med unik append; ingen auto-merge. Kontrollera åter före merge.

### Publication HOLD

Omedelbar omkontroll identifierade ny aktiv [#2659](https://github.com/dahlinrobert-lgtm/Skog/pull/2659) med central AI_HANDOVER-overlap; main oförändrad, 24 observerade öppna PR. Kandidat bevaras på separat branch endast med denna doc, utan central skrivning/PR. Efter terminal #2659, ny fresh main/preflight, återanvänd exakt sparad observation, ingen omkörning av de tre förbrukade metadataanropen. Ingen auto-merge.

### Omkontroll efter #2659

#2659 verifierad mergad, fresh main `b6c8e905adf4b86108ea8bfb6edbb7ac79a0e428`, alla tre obligatoriska filer lästa, 41/41 ärvda pins match. 24 observerade PR sets direkt state/head/updated/filnamn; nio äldre central-only REVIEW och ny aktiv #2662 med AI_HANDOVER-overlap. Sparad metadata bibehållen, ingen ny extern läsning eller omkörning. Fortsatt publicerings-HOLD; separat 4a.1g2b.2 dokumentär variantbedömning kan göras oberoende, båda dokumenten bevaras på ny kandidatbranch utan central skrivning/PR. Ingen auto-merge.
