# PM-035 Q1 – exakt pixelgranskningsunderlag före beta (2027-01-02)

Bas `3af349cc8400ae667f8335287aff2fb15977a03c`; [#2850](https://github.com/dahlinrobert-lgtm/Skog/pull/2850) verifierad mergad. Ägaren bad fortsätta med uppdaterad betaplan. **Q0_CI_PASS / Q1_SCOPE_PROPOSED / RENDER_NOT_RUN / ACTUAL_ACCEPTANCE_HOLD.** Lokal VM fortsatt PAUSED. Inga nya program, browserstarter, hostprober, CI-dispatcher, extern AI-överföring, deltagare eller tillkommande utlägg. [Q0/Q1/Q2/Q3 riskrebase](PM035_B15_VISUAL_QA_RISK_REBASE_20270102.md) oförändrad: detta är förberedelse inför ett separat godkänt visuellt feedbackprov, inte ändrad säkerhetsmodell.

## 1. Q0-CI bekräftat på PR och main

[PR-körning 53216260577](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53216260577), exakt PR-head `8a99c4c1c4484b76ad25bf1f3bdd6a5518737628`, job 164796285281; [main push 53280080229](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53280080229), head samma som denna bas, job 165000543222. Båda customer-ui-tests success; i båda steg 31 "Check PM-035 static symbol source and recognition contracts (no browser)" completed/success, verifierat via job metadata. 50/50 symbol + 16/16 checkout tidigare lokalt verifierade; stegets testantal inte omhämtat ur hosted logg. Inte browserpass. Ingen ny dispatch eller billingmätning.

## 2. exakt källunderlag, ingen ny grafik

Nio redan owner-approved offentliga B15b-pixel-SVG och befintligt statiskt HTML, från `skogskoll/tests/fixtures/pm035-b15b-symbols/` inklusive assets/. 10/10 Git-blobsha och SHA-256 över återlästa UTF-8 bytes kontrollerade mot aktuell main och identiteter i [B15c.2a-D](PM035_B15C2D_STATIC_BROWSER_DESIGN_20270101.md) och B15c.1:s pinnar. Totalt 160083 bytes; antal fyllda 1×1 celler är det faktiska strukturantalet, inte visuellt kvalitetsbetyg eller en semantisk bedömning av yxans/handens celler.

| Fil | Bytes | Git blob | SHA-256 | Fyllda celler |
|---|---:|---|---|---:|
| `Skogssikt-PM035-B10-A3-kandidat.svg` | 16534 | `0a469cffb56e7a4830d7f2d7e5f9b9c42d64dfe7` | `7421254fc4e3068bd3255d443f8d411e7841e68294ae190fb9c4e7fb77909574` | 292 |
| `Skogssikt-PM035-B10-H4-kandidat.svg` | 19757 | `3c80fa2bd425f578749db8988fb6d23ddce256b9` | `38ccf04f004511107aa06bb721188632dec7e475c8c0749b159e9012c8214d9b` | 346 |
| `Skogssikt-PM035-B11-B1-kandidat.svg` | 16363 | `f72330fed599bdd4110aca862ee655bee1117f2b` | `0bf56ad6eb617d482cf4326934b176e380fb6396dde94cc8dfd6b45f5655e17b` | 287 |
| `Skogssikt-PM035-B14-C2-kandidat.svg` | 18195 | `9c91cd7a15c150647ff3c28563ae25b20d347e59` | `cb9731dea19d656840cfb0271ceb92c580d4237ed4dac5004d6d2d5b2393e814` | 321 |
| `Skogssikt-PM035-B14-D2-kandidat.svg` | 15515 | `7ad6b506255155cf70745856cead3ca8491b473b` | `2ad5ef883c95b6b90dd7d41aa872f3ac00ef302bbbe64602b8aa69fcba724413` | 271 |
| `Skogssikt-PM035-B14-E2-kandidat.svg` | 13078 | `9d5946ae2aee32c85621207695e82f9c9e45b2bf` | `7530b75235c48e9d8b32a1a9c113f6313f28755155526a4ed8abdc5bc268b969` | 229 |
| `Skogssikt-PM035-B14-F2-kandidat.svg` | 11608 | `d5c6730fd7ded7476a03489c784375e3b9638f7b` | `c8fe792b61c278ef76d73449427c7517db75f4a48bbed436f3db28dc781145a0` | 203 |
| `Skogssikt-PM035-B14-G2-kandidat.svg` | 15648 | `e1f25faaeb458555c8580896701b0302e24c13b8` | `4aff64f19458012590d38b223abe066d3313c8b948ecbab6978cddc1392408ab` | 275 |
| `Skogssikt-PM035-B14-I2-kandidat.svg` | 25539 | `cd22023a6989a04030febb7843d68c7b431d613a` | `f93da33f843fbcfc7d5f8b879d0435e21715f97700bd53ef9606cae969377d06` | 451 |
| `index.html` | 7846 | `86100f12b3a723db039bc93f7c76bee1667228aa` | `ef6fd2738cbe056a1caa0c2585d20cf1438ca420e23c8e211cb2d754774aa1df` | — |

Alla nio SVG: exakt 36×24 viewBox/width/height och crispEdges, en title samt unika in-bounds 1×1 rect med sexsiffrig RGB-färg. Ingen färgförändring, omritning, generering, antialiasing, resampling, extern referens, runtime eller rendering gjord. HTML läst för sju händelsemotivs ordning samt två separata skogsbeskrivningar; inte webbläsarkörd. Kontroll av källstruktur är inte allmän SVG-/browser-securityattest.

## 3. Q1a – två föreslagna privata pixelkontaktblad, endast efter ägarbeslut

**Rekommenderad snabb första feedback:** exakt rasteravläsning av tillåtna enhetsceller i redan verifierade SVG, inte exekvering av SVG/HTML i en browser. Använd redan tillgänglig lokal agent-Python standardbibliotek, strikt XML-/attribut-/storleks-/pinvalidering före konstruktion, kopiera varje cells ursprungliga RGB till motsvarande pixlar (heltalsskala, ingen bildbearbetning/ny symbol). PNG encode/decode med stdlib, en direkt pixeljämförelse per placering mot oberoende källcell för att verifiera färg och koordinat, transparent/outside cell ersätts endast av vald bakgrund i kontaktblad. Inget behov av ImageGen, extern rasterisering, fonts eller nya paket. Föreslagen metod specifikt för detta material, inte generell SVG-renderare. Vid en avvikande källa, struktur, färg, dimension, filantal, outputstorlek eller verifieringsfel STOP/HOLD, ingen fallback, retry eller delpublicering. Gör ingen browserpreview genom denna scope. Inga outputfiler ännu skapade.

- `Skogssikt-PM035-Q1-symboler.png`: RGB, exakt 576×720 px, nio rader à 80 px. Radordning A3, B1, E2, C2, D2, H4, I2, F2, G2 (HTML:s ordning). Tre 192-px breda kolumngrupper: vit #ffffff (panel), ljus mark #f6f7f2 (fixture-bakgrund), föreslagen vatten #dcecf2 (syntetisk färg, ej karta). Inom varje grupp: 36×24 på (18,28) och 72×48 på (88,16) relativt gruppens/radens övre vänstra hörn. 54 placeringar. Endast pixelmotiven, inga cue-texter i själva bilden. Rad- och kolumnnyckel levereras utanför bilden i chatten. 1×/2× avser bildpixlar, inte verifierad fysisk storlek eller CSS/DPR.
- `Skogssikt-PM035-Q1-yxa-hand-detalj.png`: RGB, exakt 480×192 px med vit bakgrund, två 216×144 utsnitt (6× förstoring av hela A3 respektive H4, vänster/höger vid (12,24)/(252,24)). Ingen ändring av celler, enbart läsbar teknisk förstoring. Inte alternativ symbol.
- Vit/mark/vatten är en designtriage, inte 72-cellstudien; ingen gråskala, ändrad palett, syntetisk karta eller layout-/statusmock i Q1a. 56 placeringar sammanlagt, **ingen deltagare**. Resultat märkta `VISUAL_FEEDBACK_ONLY`, revision, exakt SHA-256 av två PNG, bildstorlek och metod. Högst 2 PNG och högst 2 MiB per fil, högst 10 min/0 kr tillkommande. Spara exakt två verifierade bilder privat i ägarens projektbibliotek, visa i chatten om möjligt, inga nya filer/graphics i GitHub och ingen Mistral-/annan extern överföring. Inga privata data, nätåtkomst för render, browser, installation, cloud resource eller ägardator. Om privat leverans inte går, HOLD för leverans, ändra inte destination. Inte en studie- eller formell tillgänglighetsattest.

## 4. Granskningsfrågor (ägaren + ChatGPT, ingen extern rådgivare nu)

| Ordning | Motiv | Prioriterad designfråga |
|---|---|---|
| 1 | A3 – avverkningsanmälan | Går det att känna igen yxhuvud och skaft tillsammans med stående träd vid 1× och 2×? |
| 2 | B1 – utförd avverkning | Går stocken att skilja från A3 utan etikett? |
| 3 | E2 – satellitobservation | Är observationsmotivet distinkt, utan antydan om säker bekräftelse? |
| 4 | C2 – samråd | Risk för association till godkännande? |
| 5 | D2 – naturvårdsbränning | Risk för förväxling med aktiv brand? |
| 6 | H4 – skyddat naturområde | Går handen att identifiera? Risk för gränstolkning? |
| 7 | I2 – myndighetsärende | Skiljer det sig visuellt från samråd och beslut? |
| 8 | F2 – björk | Trädslag känns igen snarare än en händelse? |
| 9 | G2 – blandskog | Skillnad från enskilt trädslag utan kvantitativt påstående? |

Bedöm kontrast mot de tre bakgrunderna, silhuett, pixelstorlek, visuell vikt och distinkthet. Redovisa OK / FÖRBÄTTRING / OSÄKERT per motiv som subjektiv designfeedback, konkreta iakttagelser vid 1×/2×. Värden för verklig igenkänning/särprägel, kontrastgränser, fysisk display och tillgänglighet kräver senare separata kontroller. Ingen omritning eller autoimplementation. Ägaren avgör vilka ändringar som föreslås i separat kandidat (oförändrade B15b-blobbar).

## 5. Uppdaterad väg mot beta

| Steg | Status |
|---|---|
| Q0/Q0-CI | PASS (source regression och hosted step observed success) |
| Q1a | Exakt scope här; separat ägarbeslut före rasteravläsning. |
| Q1b | Därefter responsiv UX/presentation, läsbar layout, fiktiva källstatusar, separat geometri och legend i mobil/desktop. Endast efter exakt metod- och miljöklarering. Ingen B15c.2 PASS från kontaktblad. |
| B15c.3b | Kandidatprotokoll för igenkänning; consent/custody och kvalificerad stimuli före deltagare. 0 deltagare. |
| Q2/B15c.2 | 0/30 actual, tidigare 0/45, 12/12 actual HOLD. Separat risk- och evidensprövning av verklig browseracceptans (inte VM-workaround). |
| B15c.4-M | Mistral 004 först efter kvalificerade faktiska mobil-/desktop-captures och separat exakt klarering. Om ägaren önskar tidigare kontaktbladsråd krävs separat mandat och egen etikett, inte 004. |
| B15d/B16 | Samlat ägarbeslut efter faktisk acceptans, rättigheter, Source Sans 3 och tillgänglighet; ingen beta-/produktionsaktivering. |

Nästa konkreta ägarbeslut: godkänn exakt Q1a, två PNG, ovan metod och scope, för privat visuell granskning; först då skapas kontaktblad och granskas. Ingen ny host, VM eller konfiguration. Projektets tidigare säkerhetsgrindar och PM-036 activation, beta/produktion och intake #2825 oförändrade. Dok-PR endast, ingen ny grafik, kod, testdispatch eller runtimekörning; 10/10 source blob- och strukturkontroller lokalt, hosted metadata återläst. Inga nya kostnader initierade.


## 6. Q1a – owner-approved exact pixel reading completed (2027-01-02)

[#2851](https://github.com/dahlinrobert-lgtm/Skog/pull/2851) verified merged; owner asked to continue the exact Q1a proposal. Base `c97fabf501c1caf8dbb02b31428473712a4b8e45`. **VISUAL_FEEDBACK_ONLY / SOURCE_PIXEL_CHECK_PASS / PRIVATE_DELIVERY_SAVED / ACTUAL_ACCEPTANCE_HOLD.** Re-fetched all 10 exact source files against main, 160083 bytes; 10/10 Git blob, byte length and SHA-256 matches against section 2; 9/9 strict unit-cell and count checks. Python 3.12.16 stdlib in agent scratch only: exact integer RGB cell mapping, lossless PNG encode/decode, separate regex-based source-cell reference comparison of every output pixel including background and padding, 56/56 placements, 506880/506880 image pixels. Two files, no new SVG/art, no browser/HTML execution, no new dependencies, no owner PC, no study. Both verified local output bytes saved privately in project Library; save receipts matched filenames/byte lengths; saved bytes not independently re-downloaded. No PNG or private path/IDs in GitHub, no Mistral transfer, no new paid resources initiated (actual billing not measured).

| Private output filename | Dimensions | Bytes | SHA-256 |
|---|---:|---:|---|
| `Skogssikt-PM035-Q1-symboler.png` | 576×720 | 12854 | `cfb81fa2219031e5d46633a1d6298d587db953b9ee0a86c861e39f9fad55870e` |
| `Skogssikt-PM035-Q1-yxa-hand-detalj.png` | 480×192 | 1699 | `7ae1d45db3f74138ae14db50a9e0c2d2063cf96efec88a543ade20c1c0456674` |

### Subjective ChatGPT design observations (actual private contact sheets)

| Motif | Disposition | 1×/2× feedback |
|---|---|---|
| A3 | OK | Axe head and shaft distinguishable at 2× and recognizable at 1× with known context; much clearer enlarged. Keep candidate pending owner feedback. |
| B1 | OK | Two separated log parts, distinct from standing A3; 1× less wood-grain detail, silhouette retained. |
| E2 | OK | Blue-gray satellite silhouette distinct from C2/I2; at 1× details compact; text must carry observation uncertainty. |
| C2 | OK | Speech bubble reads as dialogue; no obvious approval mark. Small dots less distinct at 1×. |
| D2 | OSÄKERT | Strong flame/tree silhouettes at both scales; cannot by itself distinguish prescribed burning from wildfire. |
| H4 | FÖRBÄTTRING | Both cupped hands visible enlarged, at 1× can resemble a cradle/abstract curve, at 2× finger/thumb meaning remains less immediately clear; prioritize owner decision about hand candidate or text reinforcement. Not an area-boundary test. |
| I2 | OK | Document outline distinguished from speech bubble, even at 1×; no proof of case versus permit/status understanding. |
| F2 | FÖRBÄTTRING | Pale narrow birch trunk weak against white/light ground; crown remains visible, consider subtle contrast adjustment only in separate candidate. |
| G2 | OK | Two distinct crowns/trees read together, at 1× similar pale birch trunk limitation. |

All three backgrounds were inspected; overall dark outlines and green/brown/blue-gray palette visually coherent, no measured contrast threshold or legal distinctiveness determination, no blinded observation, no physical size or CSS/device validation. Art remains unchanged. Prior Q0 evidence retained. No actual participants, 0/30, prior 0/45, 12/12 actual controls HOLD.

**Next owner decision:** review the two private images. Recommend one focused H4 candidate and optional F2 contrast refinement only if owner requests changes, separately scoped without modifying exact B15b originals; otherwise Q1b documentary responsive presentation scope (mobile/desktop synthetic layout and status/geometry cue review, separate method approval before actual output). B15c.3b human study separate consent/custody and stimulus qualification; B15c.4-M Mistral 004 still separate qualified actual captures/approval. B15d before B16; no beta/production activation. Local VM PAUSED. No code change or new CI dispatch; Q1a source/raster verification is the new test evidence, not actual browser acceptance.


## 7. Q1a.1 – focused private hand and birch refinement (2027-01-02)

[#2852](https://github.com/dahlinrobert-lgtm/Skog/pull/2852) verified merged; owner asked to continue following the proposed two hand alternatives and one birch contrast refinement. Base `4395736d4a67a901c227c00992047ba706b8b244`. **PRIVATE_CANDIDATES_READY / VISUAL_FEEDBACK_ONLY / ACTUAL_ACCEPTANCE_HOLD.** No source replacement, production code, CSS, fixture, workflow, beta exposure, new dependency, installation, owner PC or external AI transfer. No new paid resource initiated; billing not measured.

Re-fetched all 10/10 source blobs/bytes/SHA-256 (160083 bytes; section 2), 9/9 SVG strict unit-cell and count checks. Three separate 36×24 unit-rect design candidates using the exact original per-motif palette only, created in agent scratch by direct authored cell geometry (Python 3.12.16 stdlib); not image model generation or external art. Existing 115 H4 tree cells exactly retained, all H5/H6 changes confined to rows 13–23. F3 cell locations/crown unchanged: six cells changed on left stem edge only, using existing dark bark marking color. G2 original remains unchanged, so its smaller pale birch trunk may warrant a later family consistency review if F3 selected. All three SVGs parsed back with exact cell equality/allowlist; original B15b nine untouched.

| New private SVG | Bytes | SHA-256 | Filled cells | Changed positions vs original |
|---|---:|---|---:|---:|
| `Skogssikt-PM035-Q1a1-H5-kandidat.svg` | 17337 | `29ea085806f14a4c8a4550840cdeaf364af74b0dacd5c5886a67007b8706c384` | 303 | 253 |
| `Skogssikt-PM035-Q1a1-H6-kandidat.svg` | 20508 | `9ed25ca330684aadde4d53ad838dc417e3e6805eecd98c8d051720f13c851ae4` | 359 | 167 |
| `Skogssikt-PM035-Q1a1-F3-kandidat.svg` | 11619 | `f711b41067702d4ee920cb9f98594f0828900388e225f4d652334c7d22640bfa` | 203 | 6 |

Separate private `Skogssikt-PM035-Q1a1-jamforelse.png`: 960×840 RGB PNG, 17187 bytes, SHA-256 `532ecdc443fd9b6e1a6bae12e8f2f47d5b6fe9dc123706fe085999d412e457b8`. Rows H4/H5/H6/F2/F3, columns white/light ground/water, 1× and 2× left and 6× right within each background; 45/45 placements and all 806400/806400 decoded pixels (including background/padding) compared with independent source/candidate cell extraction. All four outputs saved privately in project Library, save receipt filenames/byte lengths matched, no independent re-download. No graphics, private paths or IDs published in GitHub.

Subjective design assessment after viewing exact contact sheet: H5 single open hand under unchanged tree is clearer than H4 and H6 at 1×/2×, though thumb/finger detail still limited at 1×; recommend H5 for owner selection. H6 simplified bilateral cupped hands retains symmetry but may still resemble mittens/curved shapes. F3 dark left stem edge improves visibility while keeping white trunk and bark marks, recommend F3; G2 unchanged. No blind observer, empirical recognition, legal distinctiveness, actual CSS/device/physical-size or accessibility pass. D2 hazard ambiguity still text-supported, not changed here.

**Next owner decision:** select H5 or H6 (or retain H4) and F3 or retain F2; no candidate SVG publication through this doc PR. If owner selects H5/F3, prepare bounded Q1b documentary responsive layout scope and separate candidate publication decision (exact source bytes only if explicitly cleared), with a G2 consistency check/proposal as needed. Q0 historical PASS retained; Q2 actual 12/12 HOLD, 0/30, prior 0/45, zero participants; B15c.3b separate protocol/consent/custody and stimulus qualification, Mistral 004 separate qualified actual captures/owner approval. B15d before B16. Local VM PAUSED, rights/font/accessibility and PM-036 activation, beta/production and intake #2825 unchanged.


## 8. Q1b.0 – owner-selected H5/F3 exact isolated source integration (2027-01-02)

[#2853](https://github.com/dahlinrobert-lgtm/Skog/pull/2853) verified merged at base `4720ac5e7b5995e8ae8ab6a8bdf240d5c27c3c00`. Owner explicitly selected row 2/H5 and row 5/F3 and approved H5/F3 following the request for exact isolated publication. **OWNER_DESIGN_SELECTED / ISOLATED_FIXTURE_CANDIDATE / SOURCE_TEST_PASS / ACTUAL_ACCEPTANCE_HOLD.** No release, no actual browser approval. H6 remains a private alternative, no PNG or other private material published.

New [Q1b isolated source fixture](../skogskoll/tests/fixtures/pm035-q1b-symbols/index.html) with the two exact reviewed SVG bytes under its own assets directory. H5: 17337 bytes, SHA-256 `29ea085806f14a4c8a4550840cdeaf364af74b0dacd5c5886a67007b8706c384`, Git blob `484b2795674b20723e59c8d454956f60546c8766`, 303 cells. F3: 11619 bytes, SHA-256 `f711b41067702d4ee920cb9f98594f0828900388e225f4d652334c7d22640bfa`, Git blob `00a0330fd1f903e72434faf0f0a42dfee83cc63e`, 203 cells. Seven retained public assets referenced by exact explicit sibling-relative paths rather than copied; old B15b fixture, nine assets, four test modules and earlier acceptance plans unchanged. New HTML is the bounded B15b projection with two substituted candidates/IDs, exact remaining seven references, explicit test title/notice and original CSS, 700 px proposed column breakpoint, 16 placements, all fictional source/status strings, separate geometry and distinct descriptions intact. This is source integration, not the full responsive product view or a qualified render bundle. No browser startup, new route/deploy, external font, script, source request or live data.

New [offline test](../skogskoll/tests/fixtures/pm035-q1b-symbols/test_q1b_fixture.py) reuses the exact pinned original validator and exact baseline HTML, checks both candidate SHA-256/Git-blob/byte counts and cell counts, nine legacy asset pins, 16 row mappings, exact allowed HTML projection, and rejects swapped/mutated symbols, unsafe paths/content, status/layout changes. All 19/19 retained source blob identities checked (10/10 source SHA-256/size plus two adapter SHA-256 pins). Initial retained test run lacked the two sibling adapter files in scratch (5 errors; no repo defect); fetched/pin-verified them, reran: 50/50 retained + 8/8 new PASS, Python 3.12.16 stdlib. Commands from respective fixture directories: `python -B -m unittest -q test_fixture.py test_acceptance_plan.py test_recognition_plan.py test_recognition_plan_r.py` and `python -B -m unittest -v test_q1b_fixture.py`. No workflow/CI entrypoint modification/manual dispatch; new eight tests local only, ordinary existing CI may run on PR/push. No new paid resource initiated; actual billing unknown.

**G2 harmonization proposal (not implemented/published):** original F2 trunk x16–19/y14–21 matches G2 birch trunk x24–27/y14–21 at all 32 cells; F3 six changed left-edge cells translate to G2 x24 at y14,15,17,18,19,20 (#e6dfc7 → #514d38). Preserve all other G2 cells, propose separate private G3 only after explicit decision; don't replace/publish G2 here.

**Next Q1b.1:** after merge, private visual layout scope: one mobile 390×844 and one desktop 1440×900 nominal design canvas, flow-first event list, 2× 72×48 in event rows and 1× 36×24 in legend/descriptions, clear text status and separate synthetic geometry; no real map/data, no auth, no source changes or layout rendering before explicit method/scope approval. Start with design-only layout, not browser/device pass. If G3 selected, pin/review exact bytes before separate isolated update. Prior Q0 pass and actual 12/12 HOLD retained; 0/30, prior 0/45, zero participants; B15c.3b protocol/consent/custody and stimulus qualification, separate Mistral 004 qualified capture approval; B15d before B16. Local VM PAUSED. Rights/font/accessibility and PM-036 activation, beta/production and intake #2825 unchanged.


## 9. Q1b.1 – private G3 consistency refinement and next presentation scope (2027-01-02)

[#2854](https://github.com/dahlinrobert-lgtm/Skog/pull/2854) verified merged at `21e01dfe0e6ae3d33af35495a8cf12bd3de21984`; owner continued the proposed private G3 work. Main UI [run 53283362080](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53283362080) completed success, customer-ui-tests job 165010953999 exact existing PM-035 step 31 success (metadata; not hosted test counts). New Q1b eight tests are not yet wired into CI; prior 50+8 local PASS retained, not rerun here. No new dispatch or workflow change.

**G3_PRIVATE_CANDIDATE / VISUAL_FEEDBACK_ONLY / ACTUAL_ACCEPTANCE_HOLD.** Six exact main source blobs fetched and Git SHA verified (G2/F2/F3/H5, Q1b HTML/test), four SVG SHA-256 pins and strict unit-cell structure checked. F2/G2 translated trunk match 32/32, six F2→F3 changed cells projected to G2 x24 at y14,15,17,18,19,20 (#e6dfc7 → #514d38); G3/F3 translated trunk now 32/32. All 275 original cell locations, 269 other RGB cells, title semantics, dimensions and palette retained; only six RGB values and candidate title changed. No source artwork repainted, no change to main or fixture assets. Private G3 SVG: `Skogssikt-PM035-Q1b1-G3-kandidat.svg`, 15648 bytes, SHA-256 `d63d0f309191ff2ac79545c9a0e478ad79b948f5ff2c3ff170cdc6e865ea6cc4`, Git blob `ed046335638e346a5e298a8cb46cdcd5617ae295`. Parse/readback exact. Private comparison `Skogssikt-PM035-Q1b1-G3-jamforelse.png`, 960×504 RGB PNG, 9982 bytes, SHA-256 `34fad1ad6238f1462fa532ec64ef16771cd5502bd6be9147ac91e1688f722a30`; rows F3/G2/G3, three white/light-ground/water backgrounds and 1×/2×/6×, 27/27 placements, 483840/483840 decoded pixels checked against independent source-cell extraction incl background/padding. Both saved privately in project Library, exact receipt names/sizes and local file metadata verified, not independently re-downloaded. Subjective visual feedback: G3 is more coherent with F3 and trunk less faint on light backgrounds; recommend G3, not proven empirical recognition. No SVG/PNG bytes or private IDs/paths in this PR. No new package, browser, owner PC, AI transfer or paid resource initiated (actual billing unknown).

### Next proposed bounded work (separate owner choice)

1. Owner selects G3, and separately clears publication of exact SVG bytes in existing isolated Q1b test scope only; retain G2 and original B15b fixture, rebind only the Q1b candidate reference/test projection and preserve status/geometry contracts. No beta/production activation. 
2. Q1b.2 private layout design feedback, not Q2: two PNG deliverables, a mobile sheet with two nominal 390×844 panels (flow and legend/descriptions; all nine motifs across panels) and desktop 1440×900 (flow + fictional map/legend/descriptions). Use exact nine approved candidate cells (G2 until G3 is approved), 2× event-row/1× legend scales, source/status in clear text, distinct geometry/layers and no quantitative tree composition. Mobile continuation indicated when content extends beyond viewport, no false claim of working scroll. Layout reused from current flow/legend source and existing design principles. Proposed method: author self-contained static SVG layout from exact cells, local generic system-font text, no URL/link/script/image/font import or actual geography; use already-present agent-local Inkscape only after separately approved method and renderer check/version, render exactly two PNG, no new install/browser/network/real session; max 2 MiB each, 15 minutes, 0 SEK additional expenditure, stop if unavailable or validation fails. Private output only, not actual CSS/device/DPR/contrast/accessibility measurement, no Mistral transfer. If no approved method, NOT_RUN. 
3. Mistral 004 remains separate after qualified actual captures; optional earlier design-feedback-only review would require separate exact mandate/underlag. Q2 12/12 actual HOLD, 0/30, prior 0/45, zero participants; B15c.3b protocol/consent/custody and stimulus qualification, B15d before B16. VM PAUSED, rights/font/accessibility and PM-036 activation, beta/production and intake #2825 unchanged.


## 10. Q1b.2 – G3 isolated source integration and private responsive design feedback (2027-01-02)

[#2855](https://github.com/dahlinrobert-lgtm/Skog/pull/2855) verified merged at `4d129ad7f2899c1e51ada5c557f653873bc9c1e0`. Owner continued the previously proposed G3 exact isolated update and private static design-feedback scope; no authorization of beta, production or actual acceptance. **Q1B2_STATIC_DESIGN_FEEDBACK / ACTUAL_ACCEPTANCE_HOLD.**

- 25/25 current source Git blob identities checked, 10/10 source SVG SHA-256/size pins; exact retained G3 private SVG verified against section 9 (15648 bytes, SHA-256 and Git blob unchanged). Existing Q1b sibling fixture only: add exact G3 SVG, rebind G2 reference and notice, update source-only tests; preserve G2 and original B15b fixture, H5/F3 and all other motif cells, status/geometry contracts. 50/50 retained B15b/plan tests + 10/10 Q1b local tests PASS, including exactly six corresponding RGB changes and rejection of stale G2 binding. Commands as section 8; no workflow change/manual dispatch, new tests local only; existing ordinary CI may run.
- Private static layout authored from exact nine cells, two nominal 390×844 mobile panels and 1440×900 desktop, 2× event rows/1× map and legend, distinct status text and fictional separate geometry; tree species separated from events, no quantitative mix. No real data, actual browser/device/scroll session, URL/link/script/image/font import or external AI transfer. Already-present agent-local Inkscape 1.4 rendered exactly two PNG files (exit success; GTK/Pango font-map/recent-manager warnings observed). Generic local system font used, not verified production Source Sans 3. No install or paid resource initiated; actual billing unknown.
- Private Library output: mobile `Skogssikt-PM035-Q1b2-mobil.png`, 780×844, 161054 bytes, SHA-256 `3168277e3a46f5d4fe3d943931fa4cc987a488318f1d5d3f6907aa1b81e87fd2`; desktop `Skogssikt-PM035-Q1b2-dator.png`, 1440×900, 203344 bytes, SHA-256 `a40e5d86ac15addabef7e4a5c28c0ac927dcd4a2a80e194d650ad8c84779cc60`. Both below 2 MiB. 38/38 placements (19 per sheet); 24,144/24,144 decoded filled motif pixels matched original cells at exact nominal integer scales; independent PNG read and visual inspection of both sheets. Private Library receipt names/sizes and local version metadata verified, not independently downloaded. No layout SVG/PNG bytes or private IDs/paths in the PR.
- Subjective feedback only: 2× flow symbols distinguish the standing tree/axe, cut stock, hand and satellite; 1× legend needs accompanying labels/status especially hand and birch. Separate geometry and tree descriptions clarify intended meaning. No empirical recognition, actual CSS viewport/DPR/touch/scroll, contrast, accessibility, graphical rights or production-font acceptance claimed. No approval of final layout or navigation implied.
- Next: owner visual feedback on these exact sheets, optional separately approved early Mistral design-feedback-only mandate (not Mistral 004); no transfer now. Qualified actual Q2 12/12 HOLD, 0/30, prior 0/45, zero participants; B15c.3b protocol/consent/custody and stimulus qualification, separate Mistral 004 qualified captures and approval; B15d before B16. Local VM PAUSED, rights/font/accessibility and PM-036 activation, beta/production and intake #2825 unchanged.
- PR path preflight READY_FOR_REVIEW after corrected file-list query, 26 observed open PRs, no observed overlap, non-atomic; not a publication/merge gate for anything outside isolated scope.


## 11. Q1b.3 – exact private responsive design-consultation proposal and beta order (2027-01-02)

[#2856](https://github.com/dahlinrobert-lgtm/Skog/pull/2856) verified merged at `7adb9b6536a202ed507beabbe116489f7a1c5dd2`. Three main Q1b source blobs (HTML, test, exact G3) matched the reviewed branch pins. Main [UI run 53284660127](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/53284660127) completed success, customer-ui-tests job 165015138067 step 31 success (existing Q0 B15b entrypoint; no hosted Q1b count asserted). Prior 50+10 local tests retained, not rerun for this docs-only task. Both private Library PNGs read back in fresh local directory, version 0, byte count and SHA-256 exactly matched section 10; PNG decode validation/dimensions 2/2 PASS. No new artwork, runtime, third-party access or transmission. Intake #2825 remains open; two incoming filenames observed, no observed open incoming-path PR; not a new intake or disposition.

**Q1B3_CONSULTATION_PROPOSED / NOT_SENT / OWNER_APPROVAL_REQUIRED.** Owner asked to continue after #2856, authorizing preparation, not external disclosure. Proposed single manual advisory task `PM035-Q1B3-DESIGN-REVIEW-001`, Mistral Flash 5 High (owner-selected model label from prior reviews; exact current provider version/availability unverified). Reviewer ChatGPT. Source main above and exactly the two unchanged private PNG inputs in section 10 (names/dimensions/hash pinned); they depict fictional examples, no actual geography/persons, no external artwork. The proposed clearance includes only these images and the exact Swedish instruction below, not this repo, additional files, previous reviews or public links. Owner must confirm provider terms/data use and no additional charge before manual transfer; one answer, <=450 words (proposed output ceiling, <=1200 generated tokens if controllable), <=10 minutes, incremental 0 SEK including review, one attempt, no API or upgrade. Actual usage/model version/billing unknown until reported; no paid retry, no substitution or further attachments; stop if model or budget cannot be honored. Valid for this one approved manual session within 24h of affirmative owner decision. No credential/repo/write/merge/implementation/delegation/publication rights. Original answer returned privately to ChatGPT as UTKAST for independent disposition; only separately permitted sanitized observations may later be recorded. Not formal Mistral 004 and never replacement for actual capture/recognition/accessibility/rights verification.

### Exact proposed instruction (manual, after owner approval only)

> UPPDRAG: PM035-Q1B3-DESIGN-REVIEW-001
>
> Du är tillfällig designgranskare för Skogssikt. Granska endast de två bifogade PNG-filerna: Skogssikt-PM035-Q1b2-mobil.png (780 × 844, två nominella mobilpaneler) och Skogssikt-PM035-Q1b2-dator.png (1440 × 900). De är statiska designskisser med fiktiva exempel, inte fungerande gränssnitt, verklig karta eller godkänd produktionsgrafik. Utgå från vad som faktiskt syns; inga andra källor, länkar, verktyg eller bildgenerering.
>
> Bedöm R1 symbolernas igenkänning vid visad storlek, särskilt trädet/yxan, handen och björken; R2 skillnaden mellan händelsetyp, källstatus, osäkerhet och separat geometri; R3 informationshierarki och läsbarhet i mobilens flöde och legend samt skillnader mot datorversionen; R4 visuell konsekvens och möjlig association till spelgrafik; R5 högst tre prioriterade, konkreta förbättringsförslag inför beta som bevarar symbolfamiljen om möjligt. Skilj iakttagelse från hypotes; ange bild, panel och berörd detalj. Ange vad som inte kan bedömas från bilderna. Påstå inte faktisk kontrast, tillgänglighet, rättslig särprägel, användarbeteende, touch/scroll, typsnitts- eller webbläsaracceptans. Fatta inga publiceringsbeslut, rita inte om och ändra inga filer.
>
> Svara en gång på svenska, max 450 ord, märkt UTKAST, med uppdrags-ID, faktiskt lästa bilagor, modell/version (okänd om ej känd), R1–R5 (observation, risk, föreslagen åtgärd/verifiering), begränsningar och rekommendation BEHÅLL / JUSTERA / OKÄNT per högst tre prioriterade punkter. Om underlag inte kan läsas, skriv OKÄNT. Ingen vidare åtkomst eller kostnad. Stoppa inom 10 minuter.

### Risk-based beta sequence

| Step | Evidence / remaining gate |
| --- | --- |
| Q0 | Existing main static symbol contracts step 31 PASS; Q1b 10 local PASS historical. Optional same existing CI test entrypoint extension only after separately approved scope/pin check, not necessary to send design review. |
| Q1b.3a | Owner exact disclosure and zero-cost approval; manual draft returned privately. |
| Q1b.3b | Independent review against the two pinned images and existing status contracts; disposition per observation (retain, targeted revision, defer/unknown). No automatic redraw or implementation. |
| Q1b.freeze | Owner settles design candidate and any justified exact delta; maintain isolated fixture, review and regressions. |
| B15c.3b | Recognition pilot protocol already staged; qualify exact stimuli and consent/custody before contact or collection. Zero participants; 1×/2× recognition still untested. |
| Q2 / B15c.2 | Actual 12/12 gates HOLD, 0/30 actual, prior 0/45; separate suitable verified runtime/controls and actual presentation evidence. Local VM PAUSED; do not reopen by default. |
| B15c.4-M | Formal Mistral 004 only on separately approved qualified actual captures; this design consultation cannot satisfy it. |
| B15d / B16 | Consolidate remaining design, font, accessibility, rights, customer/release and security gates; separate explicit beta activation after acceptance. No production authorization. |

Docs-only preflight READY_FOR_REVIEW, 26 observed open PRs, no overlap observed, non-atomic. No changes to stable handover index, main code, workflow, data or PM-036 activation.


## 12. Q1b.3a – owner-approved manual design consultation (2027-01-02)

[#2857](https://github.com/dahlinrobert-lgtm/Skog/pull/2857) verified merged at `dbb90c28baafea8dc5d6cde270776c10b06a1fa4`. Owner explicitly approved the exact preceding consultation after merge. **OWNER_APPROVED / MANUAL_HANDOFF_READY / NOT_SENT / RESPONSE_PENDING.** Approval binds section 11 task ID, exact prompt and two section 10 PNG pins; Mistral Flash 5 High label, one manual session within 24h, <=450 words/10 min/0 SEK, independent ChatGPT reviewer. Rechecked retained Library readback copies: 2/2 byte size and SHA-256 exact. Owner must confirm provider terms/data use and zero additional charge in the selected session before sending; actual availability/version/usage and provider conditions not independently verified. No automated dispatch or new access, no extra attachments/links, no publication of private images. Return original response privately for independent assessment; if unavailable or budget/terms cannot be honored, stop, no substitutions/retries. No response received, no transfer observed, no new code tests (docs only). Intake #2825 open unchanged, two incoming filenames/no incoming-path PR observed. Q2 actual 12/12 HOLD, 0/30, prior 0/45, zero participants; VM PAUSED, B15c.3b protocol/consent/custody, formal Mistral 004 separate qualified captures and approval, B15d before B16. No beta/production/PM-036 activation. Preflight READY_FOR_REVIEW, 26 open PRs, no observed overlap, non-atomic.
