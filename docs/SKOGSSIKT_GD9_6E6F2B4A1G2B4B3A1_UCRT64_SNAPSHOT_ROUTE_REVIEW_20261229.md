# GD9.6e6f.2b.4a.1g2b.4b.3a.1 – UCRT64 stopp för rolling catalogue och vägval till snapshot / HOLD

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2674](https://github.com/dahlinrobert-lgtm/Skog/pull/2674) verifierad mergad, main `a64022b92489af6f4c016fbdeaec5c641192b938`. Repo-only review av [4b.3a](SKOGSSIKT_GD9_6E6F2B4A1G2B4B3A_UCRT64_DEPENDENCY_METADATA_20261229.md), [4b.2](SKOGSSIKT_GD9_6E6F2B4A1G2B4B2_UCRT64_CLOSURE_TRUST_REVIEW_20261229.md) och tidigare kvitton. Ingen ny extern läsning eller grant. 18 URL-poster förbrukade i tre separata batcher (17 läsbara, M02 inaccessible), varav 14 package catalog identities. Inga retries.

## 1. Bevara evidens och skilj dependency-namn från installerbara paket

18 distinkta name nodes, 29 directed declared runtime edges, 14 observerade version/digest-katalogidentiteter (14 distinkta publicerade SHA-256 fields), fyra unresolved: cc-libs, gettext-runtime, zlib, zstd. Detta är inte SBOM/full closure eller installer set; antalet kan öka eller minska vid riktig resolver/provider resolution.

| Lead (prefix mingw-w64-ucrt-x86_64-) | Observerad incoming edge | Status |
| --- | --- | --- |
| cc-libs | gmp | Nytt opaque dependency-name; konkret package/provider/alias, version och eventuella alternativa providers okända. |
| gettext-runtime | binutils | Ej läst; exact version/digest/outgoing edges okända. |
| zlib | gcc, binutils | Ej läst; exact version/digest/outgoing edges okända. |
| zstd | gcc, binutils | Ej läst; exact version/digest/outgoing edges okända. |

Tre konkreta gaps:
- cc-libs: bevara rått dependency-namn och originating edge; anta inte att det är ett separat arkiv, alias för en viss GCC-release eller trivialt resolved. Kräv same-snapshot declarations (name, provides, conflicts, replaces, version semantics), deterministiskt val med dokumenterad rationale och oberoende granskning; vid flertydighet HOLD.
- ISL: tidigare observerad katalogidentitet 0.28-1 med egen publicerad digest vs separat visad Git-version 0.28-2. Ingen version valts, ingen auto-upgrade och ingen senare Git-revision läst. En recipe revision är inte nödvändigtvis en publicerad package identity; mismatch/drift ska registreras separat och kvalificeras från sammanhängande index. Inget krav att välja högsta version.
- libwinpthread: observerad 14.0.0.r861.g1ab7bf398-1 delar versionsbas med deklarerat constraint =14.0.0.r861.g1ab7bf398. Ingen verifierad resolver satisfaction/epoch/pkgrel-semantik; kräver rätt package-manager semantics och coherent snapshot, inte strängjämförelse.

## 2. Vägval inför nästa etapp (rådgivande)

| | A – sista avgränsade 4b.3b katalogbatch | B – snapshot-first, rekommenderas |
| --- | --- | --- |
| Ny extern metadata | Fyra URL-poster efter separat grant | Ingen nu |
| Möjlig nytta | Fler läsbara katalogfält, bättre name graph | Direkt design av återanvändbar verifierbar manifest/closure-metod |
| Begränsning | Förblir rörlig katalog, risk för ytterligare edges, alias och version drift | Kräver först exact source identity, trust, snapshot availability, transport/size/cost budget och separat verified-byte-gate |
| Stopp | En batch, ingen automatisk uppföljning oavsett resultat | Ingen extern åtkomst eller installation innan separat godkänd metod och budget |

**Rekommendation B:** 18 tidigare URL-poster, ny provider/alias-fråga och ISL revision divergence visar att ytterligare en rolling-catalog batch inte kan avgöra final package closure. Det är mer ändamålsenligt att förbereda coherent authenticated snapshot/manifest nu. A kan fortfarande väljas för ett avgränsat informationsbehov, inte som en prerequisite för B. Ägaren väljer efter merge; ingen ny grant här. Inget arbete i andra parallella spår pausas.

### Alternativ A – exakt hypotetisk roster (inte öppnad eller godkänd)

| Slot | Exakt hypotetisk URL | Avgränsning |
| --- | --- | --- |
| D09 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zlib | Tidigare deferred lead |
| D10 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-zstd | Tidigare deferred lead |
| D11 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-gettext-runtime | Tidigare deferred lead |
| D14 | https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-cc-libs | Ny URL-hypotes; inget antagande att konkret sida/arkiv finns |

Ny separat owner grant: max fyra tool-level URL-poster i en batch, max 15 min och 0 SEK tillkommande kostnad inklusive tidigare begränsningar; metadata/text-only, inga följdlänkar/sökningar/retry/fallback/pagination/arkiv/signaturer/SDK/login/install/build. HTTP/cache/redirect/fysiska bytes/billing kan inte hard-measured; inte atomär snapshot. Ingen medveten cross-host redirect. Inga upprepningar av de 18 förbrukade URL-posterna; även om cc-libs URL inte är åtkomlig, inget ersättningsförsök. Nya name leads registreras men ingen ny batch automatiskt, även om fyra läsbara. Efter A: övergå till B-design, inte fler rolling-catalog batches.

## 3. Alternativ B – 4b.4a repo-only manifest/snapshot acceptansdesign

Ingen distributions- eller snapshot-URL, nyckelpin, candidate version, installer set eller exekveringsmetod vald här. Följande avgränsade work products föreslås för nästa steg efter ägarval:

| Del | Leverans och fail-closed beslut |
| --- | --- |
| Input contract | Dokumentärt schema för channel/repo/architecture, immutable snapshot identity (eller HOLD om publisher inte erbjuder verifierbar historik), exact index object names, observation context, index byte hash och signed/covered object relationships. Distinguish claimed vs independently verified fields. |
| Trust bootstrap | Definiera oberoende review av public distribution trust anchors, signer identity, full fingerprints och key lifecycle; explicit revocation/giltighetstid, signature-policy per object. Ingen auto-import av nycklar eller trust-store change. Samma obetrodda index får inte själv skapa trust. |
| Resolver contract | Exakta raw dependency specs och package names/provides/conflicts/replaces, architecture, epoch/upstream version/pkgrel, unique selection/rejected alternatives, same-snapshot membership för varje resolved edge; unknown version comparison eller ambiguity → HOLD. Runtime/build/source/optional policy separata. |
| Identity and custody | Bind varje package artifact name, digest, signature coverage/source identity till exact index entry, bevara originalbytes oberoende av derived manifest. Faktisk index/arkiv/signatur-filåtkomst, hash/signature checks och durable custody kräver egen grant. No data uploads by design. |
| Evidence states | Särskilj CLAIMED_METADATA, VERIFIED_INDEX, VERIFIED_PACKAGE, RESOLVED_GRAPH och QUALIFIED_BUILD/RUNTIME; senare status får aldrig produceras från tidigare metadata ensam. N1 historical pins orörda, N2 expected manifest/regression separat. |
| Bounded transport | Innan extern access: nominera exakta objekt/destinationer, max antal anrop, hard byte cap, deadline, disk/process/cleanup, observerade tekniska förmågor och budget; saknad hård gräns → HOLD eller nytt explicit begränsat ägarbeslut enligt policy, aldrig tyst bypass. Ingen ny scope här. |
| Independent evidence | Reviewer skild från builder, exact source/build recipe/dependency closure, environment/SDK, signature/distribution/load/OS/AV/security/license review; separate acceptance before build or owner runtime. |

Föreslagna negativa dokumentära/syntetiska testfall för framtida manifest-validator (inga tester implementerade eller körda här): mixed snapshot, unknown provider cc-libs, duplicate providers, missing dependency, version mismatch (inkl epoch/pkgrel), wrong channel/arch, ISL Git label som arkivlabel, missing index signature coverage, stale/revoked/unknown key, digest mismatch, metadata-only claimed verification, unbounded transport, grant false. Positiv syntetisk graph closure kan inte attestera verklig distribution. Data- och programflöde ska återanvända befintliga common source acquisition boundaries, ingen specialreader skapas.

## 4. Kontroller och status

9/9 documentary ad hoc consistency checks PASS: 18 names/14 observed; 29 unique edges; four unresolved exact names covered once by A; 18 unique prior URL slots and four disjoint hypotheses; 14 unique published hashes; cc-libs/ISL/libwinpthread limitations retained; B-matrix five PARTIAL/two MISSING; all scope selections null/permissions false; 41/41 inherited exact Git pins. Kontroller av textkonsistens, inte actual resolver, build eller signature. Sex UNKNOWN/åtta NOT_RUN, actual selections null. All execution HOLD: 4a.1g2c, Windows supervisor, 4a.2/4a.3, 2b.5/2c/3, GD9.6e5c/d/f GD9.7 och 032. Physical wire cap och kill/reap/cleanup budget null. Inga actual source / data / workflow / policy changes, privata data, provider/storage operations, programdownloads, installationer, builds, runtime, cloud/production, new paid resources eller nya externa metadata reads.

Three mandatory current main docs, AGENTS, project rules/backlog/roadmap/decisions, PR preflight, storage, inbox och referenced evidence lästa. 23 observerade open PR sets (state/head/update/paginated filenames), nio äldre central-only REVIEW, inga aktuella observerade target overlaps; not atomic or authoritative census. Inkorg tidigare UTKAST/README och noll observerade exact-title open issues. Entire prior main retained, unique handover append; no auto-merge. Next after merge: owner choice B (recommended) repo-only 4b.4a design, or A 4b.3b exactly four metadata URL posts with explicit grant; no automatic continuation.
