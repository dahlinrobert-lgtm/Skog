# GD9.6e6f.2b.4a.1g2b.4b.3a – UCRT64 dependency metadata observation / HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2672](https://github.com/dahlinrobert-lgtm/Skog/pull/2672) verifierad mergad, main `b3a2b65ea3f4d9749f6b8fe7dde5e8fbb4f7340e`. Robert godkände exakt sex offentliga URL-poster enligt [4b.2](SKOGSSIKT_GD9_6E6F2B4A1G2B4B2_UCRT64_CLOSURE_TRUST_REVIEW_20261229.md), högst 15 minuter och 0 SEK tillkommande kostnad inklusive tidigare tekniska begränsningar; inga nedladdningar, installationer, kompileringar eller omkörningar. Grant förbrukad.

## 1. Utförd dokumentär observation

Ett web-open-anrop med alla sex godkända URL-poster samtidigt (verktygsrapporterad tid 0,9 s, ej total uppgiftstid). 6/6 läsbara extrakt, markerade crawl today. Returned catalogue locations matchade exakt begärda; ingen redirect rapporterad, ingen självständigt verifierad redirectkedja. Inga följdlänkar, sökningar, retry, fallback, login, package-/archive-/signature-/SDK-filer, nyckelimport, install eller build. Underliggande HTTP/cache/redirect/fysiska bytes/billing ej hard-measurable; ingen extra betaltjänst eller resurs initierad. Inte atomär live registry snapshot, originalbytes eller autentiserad attest. Projektets ordinarie Git-läsningar/publicering separata.

| Slot | Exakt begärd och rapporterad URL | Utfall (repo ucrt64) |
| --- | --- | --- |
| D12 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-libwinpthread | Läsbar, 14.0.0.r861.g1ab7bf398-1 |
| D13 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-tzdata | Läsbar, 2026f-1 |
| D05 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gmp | Läsbar, 6.3.0-3 |
| D06 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-isl | Läsbar, 0.28-1 |
| D07 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpc | Läsbar, 1.4.1-1 |
| D08 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-mpfr | Läsbar, 4.2.2-5 |

## 2. Observerade katalogidentiteter

Alla sex poster anger CI som packager, med observerade men ej följda CI-referenser. Publicerat SHA-256 är ett katalogfält, inte beräknat över hämtade arkivbytes. Build-daternas timezone okänd.

| Arkivnamn (prefix mingw-w64-ucrt-x86_64-) | Publicerat SHA-256 | Katalogens build date |
| --- | --- | --- |
| libwinpthread-14.0.0.r861.g1ab7bf398-1-any.pkg.tar.zst | `4524960985a67245d4c7d2c6f4014e1bf329261edd8a254b7718360c5c779ded` | 2026-12-28 13:56:35 |
| tzdata-2026f-1-any.pkg.tar.zst | `dd8af2f770b3241d8c299343c12cd4d7e3b94c47195608158d28788a01575323` | 2026-10-28 13:33:25 |
| gmp-6.3.0-3-any.pkg.tar.zst | `c9b9a57e997e450ce420adc8878aac8a5625b918f40eba399a38b0d2cbc5aa91` | 2026-12-09 17:09:13 |
| isl-0.28-1-any.pkg.tar.zst | `8594e01a253d5a72646c586cf5a1626c1b1c2be7c30060fe67abd9bebe3fe223` | 2026-07-12 21:57:21 |
| mpc-1.4.1-1-any.pkg.tar.zst | `f06556e811c711ce91609484e31d358e4f495811ba29813bf2284a3b236d82ce` | 2026-04-18 00:43:58 |
| mpfr-4.2.2-5-any.pkg.tar.zst | `54a8730cade5b615ad4c8dd8eb7eb3e064d69ad830b047f6b31c5e8c7d7b30ff` | 2026-12-21 07:17:27 |

D12 libwinpthread version 14.0.0.r861.g1ab7bf398-1 har samma versionsbas som tidigare deklarerat winpthreads-constraint =14.0.0.r861.g1ab7bf398. Label comparison endast, inte verifierad pkg-version resolver satisfaction eller actual runtime thread model. D06 isl: publicerad katalogversion/arkiv 0.28-1, samtidigt visas 0.28-2 som Git-version. Ingen Git-länk följd, ny version inte vald, ingen auto-upgrade; skillnaden dokumenteras som separat revisions-/snapshot-gap. Samtliga sex egna versions- och digestfält synliga, inte verifierad coherent snapshot eller full source/build origin.

## 3. Ny deklarerad dependency-delgraf

Prefix enligt ovan. Från [4b.2](SKOGSSIKT_GD9_6E6F2B4A1G2B4B2_UCRT64_CLOSURE_TRUST_REVIEW_20261229.md) 17 namn, 23 edges, åtta observerade katalogidentiteter, nio unresolved. Nya deklarerade direct package dependencies:

| Observerat paket | Deklarerade direct runtime package dependencies |
| --- | --- |
| libwinpthread | inga deklarerade direkta på läst katalogpost |
| tzdata | inga deklarerade direkta på läst katalogpost |
| gmp | cc-libs |
| isl | gmp |
| mpc | gmp, mpfr |
| mpfr | gmp, libgcc |

Sex nya directed edges, en ny distinkt name lead cc-libs (från gmp). **18 distinct names, 29 directed edges, 14 observerade katalogidentiteter, fyra unresolved name leads: cc-libs, gettext-runtime, zlib, zstd.** cc-libs är ett deklarerat dependency-namn; concrete package/provider/alias/versionssemantik okänd, inte bevisad ny installbar fil. Inga antaganden om utgående edges från de olästa noderna. D09–D11 fortsatt olästa. Katalogdelgraf inte SBOM/full transitive closure/installer set eller actual link/load graph. 14/18 endast dokumenterade namn, inte readiness-procent. Inga source/build/optional-dependency- eller security/license conclusions.

## 4. Disposition och nästa steg

Metadataobservation PASS 6/6 läsbara; package/trust qualification HOLD. Tidigare libwinpthread constraint och ISL publicerad/Git-version åtskilda. N2 förblir documentary candidate. B01–B07 fortfarande fem PARTIAL/två MISSING, sex UNKNOWN/åtta NOT_RUN, actual selections null. Historiska N1 pins och separat N2 expected manifest/regression oförändrade, common source acquisition untouched.

Nästa 4b.3a.1 repo-only review: revidera graf och hantera cc-libs concrete provider/alias question, ISL revision drift och risk för fortlöpande katalogexpansion. Bedöm avgränsad senare 4b.3b roster (D09–D11 plus eventuell separat nominerad cc-libs URL; ingen ny URL har lästs eller godkänts) jämfört med övergång till autentiserat snapshot/index, exact resolver/manifest design. Separat owner decision för varje framtida externa scope och tekniska begränsningar. Vid 4b.4 require coherent authenticated immutable snapshot, independently verified trust anchors/revocation/signer binding, actual verified bytes, exact runtime/build/source closure, security/license review, independent builder and reviewer and separately approved limits. Ingen ny signatur-, nedladdnings-, bygg- eller körgrant. 4a.1g2c, Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032 HOLD; physical wire cap och kill/reap/cleanup budget null.

## 5. Kontroller och preflight

8/8 documentary ad hoc consistency checks PASS: sex returned/requested URL matches; crawl markers; six repo/version/archive/digest/date/CI fields match recorded roster; six unique digests distinct from prior eight; libwinpthread label and ISL catalog/Git distinction; 18 names/14 observed/29 unique edges; four unresolved exact names; 41/41 inherited exact Git pins. Kontroller av textkonsistens, inte actual signature, package bytes, provenance eller runtime. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, scope V1, tidigare metadata och plan lästa. 23 observerade open PR sets state/head/update/paginated filenames, nio äldre central-only REVIEW, inga aktuella observerade target overlaps; not atomic or authoritative census. Inkorg tidigare UTKAST/README och noll observerade exact-title open issues. Entire prior main retained, unique handover append. Inga privata data, provider/storage operations, programdownloads, installationer, builds, runtime, cloud/production, policy/source/workflow changes eller new paid resources initierade. Ingen auto-merge.

## 6. Publiceringsomkontroll efter #2673

Publication refresh after verified merge [#2673](https://github.com/dahlinrobert-lgtm/Skog/pull/2673): main `b1eb713819fcd7d402573cdc4775811a5feec518`. Original evidence candidate `e8e8d163076714b24a3d2773532c59ffff553a0e` retained. Metadata grant not repeated; all original findings preserved. Three mandatory status documents reread, 41/41 inherited exact Git pins rechecked, 23 observed open PR sets with nine older central-only overlaps (REVIEW), no current observed target overlap; census not atomic or authoritative. New PM035 run/receipt-gate handover fully preserved. No new runtime or external provider calls. No auto-merge.
