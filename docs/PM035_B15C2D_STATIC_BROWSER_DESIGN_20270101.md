# PM-035 B15c.2a-D – dokumentär väg för isolerad statisk browserverifiering

Bas `849cb0c28cd26d7e90ea108a7b328b7c657eeabc`; [#2840](https://github.com/dahlinrobert-lgtm/Skog/pull/2840) verifierad mergad. Ägaren godkände alternativ D enligt [B15c.2a.1](PM035_B15C2_LOCAL_HOST_PREFLIGHT_20270101.md), max 20 minuter/0 SEK extra, repo-only; ingen browser/runtime/host start, live access, installation, download, workflow eller ny resurs. Tidigare owner-local kategorier är Windows reported, WSL systemfile PRESENT, current-user registration NOT_OBSERVED; inte uttömmande Linuxinventering. Status **DESIGN_CANDIDATE / ACTUAL_HOLD / NOT_RUN**. Ingen ändring av tidigare kontrollgrindar.

## 1. Källfynd: begränsa vad som faktiskt ska renderas

[B15c.1](PM035_B15C1_SYMBOL_ACCEPTANCE_20270101.md) och dess [planner](../skogskoll/tests/fixtures/pm035-b15b-symbols/acceptance_plan.py) pin 13 källor; alla 13 Git-blobbar och SHA-256 kontrollerade mot bibehållna lokala bytekopior. Exakt renderingsinput enligt nuvarande HTML är däremot 10 av dem (HTML + nio SVG), totalt **160083 byte** (152237 SVG + 7846 HTML). Återstående 3 källor (offline-regression + två tidigare adapters) är gransknings-/testberoenden, inte webbläsarens innehåll. Varken browserbinär, systemfont, launcher, kontrollprogram eller scratch/artefakter ingår i denna materialstorlek.

| Relativ renderingsfil i befintlig fixture | Byte | Git-blob på bas |
|---|---:|---|
| `assets/Skogssikt-PM035-B10-A3-kandidat.svg` | 16534 | `0a469cffb56e7a4830d7f2d7e5f9b9c42d64dfe7` |
| `assets/Skogssikt-PM035-B10-H4-kandidat.svg` | 19757 | `3c80fa2bd425f578749db8988fb6d23ddce256b9` |
| `assets/Skogssikt-PM035-B11-B1-kandidat.svg` | 16363 | `f72330fed599bdd4110aca862ee655bee1117f2b` |
| `assets/Skogssikt-PM035-B14-C2-kandidat.svg` | 18195 | `9c91cd7a15c150647ff3c28563ae25b20d347e59` |
| `assets/Skogssikt-PM035-B14-D2-kandidat.svg` | 15515 | `7ad6b506255155cf70745856cead3ca8491b473b` |
| `assets/Skogssikt-PM035-B14-E2-kandidat.svg` | 13078 | `9d5946ae2aee32c85621207695e82f9c9e45b2bf` |
| `assets/Skogssikt-PM035-B14-F2-kandidat.svg` | 11608 | `d5c6730fd7ded7476a03489c784375e3b9638f7b` |
| `assets/Skogssikt-PM035-B14-G2-kandidat.svg` | 15648 | `e1f25faaeb458555c8580896701b0302e24c13b8` |
| `assets/Skogssikt-PM035-B14-I2-kandidat.svg` | 25539 | `cd22023a6989a04030febb7843d68c7b431d613a` |
| `index.html` | 7846 | `86100f12b3a723db039bc93f7c76bee1667228aa` |

Statisk HTML: 7 händelser 2×, 7 legend 1×, 2 beskrivningar 1× = 16 placeringar, lokal relativ SVG, inline CSS, systemfont, inga skripttaggar, extern karta, data eller font-URL i fixture. Meta-CSP: default none, self för img, inline style, connect none. Deklarationen är inte faktisk browser- eller hostenforcement; origin-, policy- och renderingseffekt måste testas. Inga ändringar av grafik, HTML, CSP eller publiceringsval. Ingen ny överföring av renderingspaket i denna review. 10 unika materialfiler är inte ett exakt antal browserrequests: cache, omtag och blockering måste särskiljas.

De äldre [browseradapter](../skogskoll/tests/fixtures/pm035-browser-acceptance.cjs) och [komponent-/fontadapter](../skogskoll/tests/fixtures/pm035-component-font-acceptance.cjs) riktar sig mot andra fixtures och förväntar sig en redan godkänd blank page. De startar inte browser och är inte B15c.2:s faktiska mätadapter. Deras 25 browserfall och 10 font/component-enheter kvar separat. B15c.1 är source-only och 30 nya browserfall NOT_RUN; inga mock-/source-resultat omtolkas.

## 2. Föreslagen D-design: exakta lokala bytes, ingen extern destination

| Väg | Bedömning |
|---|---|
| Vanlig inloggad desktopbrowser / file:// | Inte kandidat för faktisk acceptans: ambient profil, filsystem, egress, file-origin/CSP, oberoende stop och custody ej etablerade. |
| Isolerad browser med loopback-server | Möjlig konceptväg men extra process, port och transport med separat bindning, åtkomst- och teardownbevis; inte enklaste första design. Ingen server/port vald. |
| Isolerad browser med virtuell, exakt lokal route (rekommenderad designkandidat) | Kontrollprogram kan i princip leverera hashpinnade bytes för exakt tio sökvägar i en avgränsad syntetisk origin, utan verklig server eller namnuppslagning. Routeinterception är endast applikationskontroll, inte no-egress. Faktisk runtime/adapter/host inte identifierad; ingen URL vald. |
| Tidigare full acquisition med extern GET/HEAD | Bevaras för tidigare originalruntime-/providerproveniens; ingen ny acquisition föreslås för den statiska designen. Befintliga B2b.2/B2b.3/B3/C/D/E grindar är fortsatt separata HOLD. |

D1 kandidathypotes: om en redan installerad runtime kan verifieras och startas enbart under en oberoende, skyddad kontrollmiljö, kan exakta lokala innehållsbytes levereras via virtuell route. Ny dedikerad B15-mätadapter krävs (inte implementerad); inget är bevisat om browserkapabilitet på ägarens dator. Alternativ lokal transport kräver eget beslut. Kräv extern no-egress för hela W och alla attribuerbara E-/hjälparvägar inklusive browserns bakgrundstrafik, inga riktiga socket/DNS/provideranrop; blockera avvikande eller okänd route inklusive felmetod, query, redirect, fallbacks och credentials. Tillåt inga andra filer, profile/session, externa fonts, uppdateringar, extensions eller produktion. Ingen vanlig privat browserprofil, flagga, CSP eller page-route ensam ger kvalificering.

Detta är en **designseparation av innehållstransport från runtimeanskaffning**, inte en separation av tidigare acceptansgrindar eller godkänd substitution för B3/proveniens. För att välja en befintlig runtime måste distribution/version, exakt binär-/beroendeidentitet, ursprung, rättigheter, custody och säkerhets-/isoleringsgranskning vara separat bekräftade. Om tidigare acquisitionförutsättning inte kan mötas, separat ägarattesterad arkitektur- och grindbedömning som uttryckligen bevarar kontrollmål och verifieringsbevis innan faktisk körning. De mockade 2 GET + 2 HEAD, 256 MiB/16 tasks/1 MiB scratch med övriga syntetiska caps tillhör föregående acquisitiondesign; överför dem inte mekaniskt till browser eller välj nya värden utan separat mät-/budget- och kontrollbeslut.

## 3. Gemensam gränskarta – alla tolv faktiska statusar kvar HOLD

Se [gemensam R/N-review](PM_035_JOINT_BOUNDARY_REVIEW_B2B2B5C_20261229.md), [R-modell](PM_035_RESOURCE_CONTRACT_B2B2B5A_20261229.md) och [N-modell](PM_035_NETWORK_CONTRACT_B2B2B5B_20261229.md). Inget av nedanstående är observerad kapabilitet.

| Gate | Kontrollmål för kandidat och saknad faktisk evidens |
|---|---|
| R01 | Oberoende och skyddad E/watchdog/observer utanför W, exakt host/image/runtime/behörighet, ingen självattest. Första blockeraren; inte nominerad. |
| R02 | Dedikerad, komplett W från bootstrap inkl browser, subprocess, renderers, transport och kontrollhjälpare; oberoende membership/ancestors/admission, ingen escape. |
| R03 | Hårt ändligt aggregerat minnestak med oberoende readback/overlimit. |
| R04 | Effektivt swap-förbud/relevant verifierbar mekanism för hela W. |
| R05 | Hårt sammanlagt process-/trådtak; samtliga browserdescendants. |
| R06 | Ändlig CPU och yttre monotonic deadline från bootstrap till slutstädning; stop vid första okända eller misslyckade faktiska kontroll. |
| R07 | Hård sammanlagd privat scratch S, profil/cache/temp/deleted-open/FD/inode/metadata/overlay inklusive staging. Renderingsbytes är inte scratchbehov. |
| R08 | Separat begränsad E och A, bundna resultat-/trace-/capturekvoter, privata exact-byte receipts/custody utan externa destinationsläckor. |
| R09 | Oberoende kill/reap och verifierad full cleanup av W, scratch och handlers/route, ingen påverkan på andra processer. |
| N01 | Default-deny av alla verkliga vägar och mediators, inga riktiga DNS/peer, inga fallback/omtag; exakt lokal route och komplett request/console-observation. |
| N02 | Tidigare externa TLS/peer/trust-gate inte godkänd via virtuell route. Verifierad lokal runtime/proveniens och avsaknad av verkligt nät måste visas; exakt trust/transport-disposition separat innan scope får ändras. |
| N03 | Oberoende scoped counters och cutoff/latent/teardown (zero-egress designmål, ingen uppmätt bytegräns); browserlogg är inte nätverksattest; separat A-transportbudget. |

Ingen skillnad i modellstatus; ingen faktisk E/W/S/A, host, deadline eller quota vald. Inga värden för browserns CPU, RAM, tasks, lagring, artifact bytes, L3 eller physical wire fastställda. Saknad tillförlitlig mekanism -> HOLD; inte prova för att se om kontrollen håller.

## 4. Planerad B15c.2 mät- och captureseam

B15c.1:s fem viewport/DPR/textskalningsprofiler och sex fall per profil kvar. Föreslagen framtida lokal adapter och outer receipt måste separat binda samma attempt/approval/runtime/fixture-source och före/under/efter-observation. Faktisk CSS viewport, DPR, kolumnantal/overflow, exakt 16 img natural/CSS-size/source/load, etikett/alt/källstatus/separat exempelgeometri, verkligt applicerad textskala och kontrast samt request/console och oberoende egress/cleanup. Root har explicit 16 px systemfont; 2× textstress måste därför mätas och en eventuell kontrollerad textskaleöverlagring specificeras/pinnas separat (ingen ändring av originalbytes, ingen tyst zoomsubstitution). Cacheutfall och nekade requests ska ha separat registrering. Vid första okända/avvikande säkerhets- eller runtimekontroll: stop, återstående fall NOT_RUN, inga retries. 30 fall endast för den isolerade symbolfixturen; inte fungerande kundresa/karta, inte verklig användarstudie eller Source Sans 3 och rättigheter.

Föreslagen privat A: bounded maskinläsbar receipt med exakt case-ID/metrics och provenance, trace samt högst två kandidatskärmbilder (mobile-390 och desktop-1440) från verifierad syntetisk rendering; max bytes/retention/access/capture-crop beslutas innan någon körning, ingen automatisk publicering/överföring. Screenshot är ingen generell tillgänglighets- eller exekveringsattest. Separat exakt PNG-klarering och Mistral-mandat 004 först efter kvalificerad faktisk presentation. Ingen fullskärmsfoto eller privat profil/data.

## 5. Beslut och nästa steg

D repo-only review genomförd, inga externa dokumentationsläsningar, inga host/runtimeprov, nya program, nätverk eller workflowförändringar. 13/13 source identity/hash-kontroller PASS (bytejämförelse, ej runtime), tidigare 50/50 offline historiska, inga nya kodtester. Inga nya faktiska resultat: 12/12 hostgrindar HOLD, 0/30 B15c.2, 0/45 tidigare browser, 0 verkliga användare. Inga nya kostnader initierade; faktisk billing ej mätt.

Rekommendation **D2 dokumentärt kandidatval**, ägaren anger om en redan installerad browser/runtime och en trovärdig separat kontrollmiljö finns (endast typer, inte privata paths/identiteter). Privat vanlig Windows-browser ensam är inte kandidat för faktisk körning. Om E-mekanism inte kan nomineras, fortsätt inte med browserinventering/installation som workaround; välj separat isoleringsdesign eller pausa. Efter trovärdig nominering: exakt separat read-only provenance/control review, därefter separat plan för B15-mätadapter och full granskning av faktiskt runtime-/resource-/networkbevis och ägarattest. Inga nya miljöer eller ändringar genom detta godkännande. B15c.3b protokoll/consent och faktiska observationer, font/accessibility/rättigheter, B15c.4-M efter kvalificerade bilder, B15d ägarbeslut före B16. PM-036 activation, beta/produktion och [#2825](https://github.com/dahlinrobert-lgtm/Skog/issues/2825) unchanged.
