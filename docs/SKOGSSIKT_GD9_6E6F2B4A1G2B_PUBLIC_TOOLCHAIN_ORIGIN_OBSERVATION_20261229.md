# GD9.6e6f.2b.4a.1g2b – offentlig toolchain metadataobservation (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2644](https://github.com/dahlinrobert-lgtm/Skog/pull/2644) verifierad mergad. Main `989b61d505b93120e8b8dd37702f2e89da0bdb8d`. Robert godkände uttryckligen 4a.1g2b: högst sex offentliga metadata-läsanrop, 15 minuter, 0 kr i tillkommande kostnad inklusive tidigare redovisad begränsning till verktygsnivå; inga programnedladdningar, installationer, kompileringar eller omkörningar. Grant förbrukad. Tre main-dokument, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, 4a.1g1 och 4a.1g2a lästa; 41/41 inherited repo pins match. Historisk Windows GCC 15.2.0 x86_64-w64-mingw32 är jämförelselead, inte en bekräftad publisher eller vald kandidat.

## 1. Avgränsad utförd observation

Externa tool-level metadata reads: 6/6 URL-poster i ett web-open-anrop. Inga sökningar, klick på följdlänkar, omkörningar, package/SDK/arkivnedladdningar, login/credentials, build eller installation. Ingen betald extra tjänst eller ny kostnad initierad; faktisk intern tjänsteförbrukning/billing inte separat mätt. Inom godkänt 15 min scope (verktygsanrop rapporterade 1,0 s, ej totaltid). Projektets ordinarie GitHub-läsning/publicering särskilt separerad. Underliggande HTTP-förfrågningar, cache, omdirigeringar och fysiska bytes kan inte mätas med detta verktyg – accepterad begränsning, inte hård wire cap. Fyra MSYS2 URL-poster rapporterade same-host canonical redirect /package/ → /packages/, ingen ny manuell åtkomst. Återgivna sidor är webverktygets hämtade textextrakt (crawl today/yesterday/2 days ago), inte atomär live registry snapshot, originalbytes, signatures eller verifierad artifact. Ingenting hämtat från de omnämnda mirror/CI/source artifact-länkarna.

## 2. Observerade officiella sidmetadata

| # | Begärd URL | Observation |
| --- | --- | --- |
| 1 | [GNU GCC 15-serien](https://gcc.gnu.org/gcc-15/) | Upstream anger 15.2 release 2025-08-08, 15.3 release 2026-06-12. Bekräftar versionens existens, ej Windows binary provenance. |
| 2 | [MinGW-w64 distributioner](https://www.mingw-w64.org/downloads/) | Projektets publika lista beskriver MSYS2 som rolling Windows-väg; tabellen anger 16.1.0, men anger också MinGW-W64-builds och STL:s MinGW Distro med 15.2.0. Distributionsreferenser, inga individuella releases verifierade. |
| 3 | [MSYS2 GCC](https://packages.msys2.org/package/mingw-w64-x86_64-gcc) | mingw64 package 16.2.0-9, package hash nedan. Inte historisk 15.2.0. Canonical redirect inom host. |
| 4 | [MSYS2 Binutils](https://packages.msys2.org/package/mingw-w64-x86_64-binutils) | mingw64 package 2.47-6, package hash nedan. Canonical redirect inom host. |
| 5 | [MSYS2 headers-git](https://packages.msys2.org/package/mingw-w64-x86_64-headers-git) | Virtual package som tillhandahålls av mingw-w64-x86_64-headers; ingen konkret version/hash observerad. Canonical redirect inom host. |
| 6 | [MSYS2 crt-git](https://packages.msys2.org/package/mingw-w64-x86_64-crt-git) | Virtual package som tillhandahålls av mingw-w64-x86_64-crt; ingen konkret version/hash observerad. Canonical redirect inom host. |

Två faktiskt publicerade arkivdigestvärden från de lästa package-sidorna (inte beräknade över nedladdade bytes):

- GCC `mingw-w64-x86_64-gcc-16.2.0-9-any.pkg.tar.zst`: SHA-256 `4ccb5f3e862224030a7a335fa4c92ad5e4cc59aa653ef9b98caf51f09f8abddc`; katalogens build date 2026-12-24 15:49:37. 
- Binutils `mingw-w64-x86_64-binutils-2.47-6-any.pkg.tar.zst`: SHA-256 `ff59f27d0a27337e0f363258a6ccc6bc81b5d2d16c836c84457800bf80fe541c`; katalogens build date 2026-12-29 01:06:18.

Tidszon för katalogens build date ej verifierad. GCC och Binutils sidor anger CI packager-länk; länkar ej följda. Ingen signerad release, signeringsnyckel, package signature, canonical release manifest, archive bytes eller faktiskt gcc.exe hash verifierad. Digest för package archive är inte samma objekt som historisk compiler-driver hash. MinGW-w64-tabellens MSYS2 16.1.0 och konkreta package-index 16.2.0-9 är olika observationer; en rolling lista är inte en immutable versionspin. Binutils-sidan innehåller vulnerability entries; ingen separat säkerhetsbedömning eller CVE-verifiering utförd. Ingen bestämd säker release kan utses.

## 3. Beroende- och jämförelsedisposition

GCC-sidan anger 13 direkta runtime package dependencies: binutils, crt, gmp, headers, isl, libgcc (exakt =16.2.0-9), libstdc++ (=16.2.0-9), mpc, mpfr, windows-default-manifest, winpthreads, zlib, zstd. Binutils anger tre: gettext-runtime, zlib, zstd. Namn här avser samma mingw-w64-x86_64-prefix. Dessa är deklarerade package dependencies, inte alla faktiskt valda compiler/backends/SDK/startup/link inputs/loaded modules och inte verifierad transitive closure. Headers/CRT aliaser ger inte giltiga versioner; inga follow-up reads till konkreta providers godkända nu. Inga påståenden om distributionens faktiska availability för gamla 15.2.0, eller om vilken distribution som producerade historisk C:\mingw64\bin\gcc.exe. 

**Beslut: HOLD för verkställighet och historisk reproduktion.** Dokumentär observation klar; en möjlig distributionsväg bekräftad på översiktsnivå, men aktuell GCC 16.2.0-9 är inte en exact-match 15.2.0. Ingen auto-upgrade eller byte av toolchain. 4a.1g1 selected fields fortsatt null, ingen B02/B03/B05/B06 closure, B01–B07 fortfarande 5 PARTIAL/2 MISSING, sex P UNKNOWN/åtta observations NOT_RUN. Historiska seed-pins, fixture limits och source policy oförändrade. Inget publisher/loaded/runtime approval, no owner session eller private data.

## 4. Konkret nästa ägarval (ingen ny aktivitet genom denna doc)

**A (rekommenderad):** utred en *exakt* historisk 15.2.0 distributionsrelease först. Den lästa officiella MinGW-w64 översikten nämner två 15.2.0-leads (MinGW-W64-builds och STL:s distro). Ingen av dem har identifierats som faktisk historisk distribution. Förbered en separat exact roster och gräns för metadata-undersökning av endast en prioriterad release/channel, verifierbar publisher/signature/digest evidence och full closure; inte upprepa de sex konsumerade anropen. Den får bara genomföras efter nytt ägarbeslut. Om en legitim exact candidate inte kan nomineras, HOLD, inte fallback.

**B:** separat version-change design review för MSYS2 16.2.0-9 eller annan legitim pin. Innebär ny baseline, compiler/SDK/library/recipe closure, risk/compatibility/regressionbedömning och explicit ägarval; ingen likvärdighet med tidigare 15.2.0 eller automatisk release. Även faktisk kandidat- och isolerings-/reviewer-/kostnadsval kräver separat beslut.

**C:** behåll HOLD för historisk reproduktion, fortsätt oberoende produktarbete utan ytterligare källåtkomst. Ingen omkörning, inget falskt raderingspåstående.

Fortsatt ordning: 4a.1g2b observation klar/HOLD → ägarval A/B/C → eventuell ny avgränsad evidence-scope → exact immutable isolated build candidate + independent reviewer/roles and budget decision → 4a.1g2c independent build qualification med separat grant → missing Windows runtime seams qualification → 4a.2 separat owner-local synthetic once → 4a.3 actual HTTPS systemtrust/identity/egress/private custody → 2b.5/2c/3 separate. GD9.6e5c/d/f GD9.7 och 032 HOLD. Physical wire cap och kill/reap/cleanup budget null. Ingen source/data/workflow/policy/cloud/storage/production change. Ingen extra kostnad godkänd.

## 5. Verifieringar

6/6 externa read entries observerade, fyra same-host canonical redirects, 0 manuella retries. 7/7 ad hoc evidence checks (request count, GNU version/date, distribution presence, GCC metadata, Binutils metadata, aliases, prior Git pins) PASS; dokumentkonsekvens, inte technical qualification. 41/41 prior repo pins, 4a.1g2a doc och 4a.1g1 JSON exakta, tre main-docs lästa. 23 observerade PR sets direkt state/head/updated och filnamn kontrollerade; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp; unique append, hela tidigare main bevaras, census ej atomärt lås, ingen auto-merge. AI-review incoming tidigare UTKAST/README och inga observed exact title-issues.

### Publication HOLD

Färsk omkontroll: #2647 öppnad med aktiv AI_HANDOVER-overlap, main oförändrad. Dokumentkandidat bevarad på separat branch utan central skrivning/PR. Efter terminal #2647 ny fresh main/preflight, återanvänd endast denna förbrukade metadataobservation, ingen omkörning av de sex anropen.

### Omkontroll efter #2647

#2647 verifierad mergad, fresh main `13ace09b4e9f7be4fd1336473107fc005b607826`; oberoende diary advisory scope och P0.5b.2 privacy additions bevaras. 41/41 inherited repo pins match, 4a.1g2a doc och 4a.1g1 JSON exakta, tre main-docs reread. 24 observed PR sets direct state/head/updated och file list kontrollerade; nio äldre central-only REVIEW samt ny aktiv #2649 central handover overlap. Dokumentkandidat refäschad på separat branch utan central skrivning/PR. Efter terminal #2649 ny preflight; inga externa metadataanrop gjorda på nytt, ursprungligt engångsgrant fortsatt förbrukat. Ingen auto-merge.

### Ny publiceringspreflight efter #2649 och #2650

#2650 verifierad mergad. Fresh main `3d0d4676665633ca639b2c5f6928e8e76deeadd1`: oberoende diary delta/advisory, privacy P0.5b.3 och P0.6/P0.6A förberedelser bevaras; ingen ändring av källstatus eller realdata-grind. Alla 41 inherited pins match, 4a.1g2a och 4a.1g1 JSON exakta, tre main-docs reread. 23 observerade öppna PR sets state/head/updated och file list kontrollerade; nio äldre central-only REVIEW, inga aktuella observerade målöverlapp. Hela tidigare main bevaras med unik append; census ej atomärt lås, ingen auto-merge. Original 6/6 metadataåtkomster fortsatt förbrukade, inga omkörningar eller nya externa läsningar. Resultat HOLD oförändrat.
