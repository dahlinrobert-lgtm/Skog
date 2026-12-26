# PM-035 – skyddat naturområde och myndighetsärende (2026-12-26)

Work-ID PM-035-PROTECTION-CASE-006. Ägaren rapporterar #2395 mergad, verifierat `d7ae3bfbedd2f8f91748a3365ef9daa1ce974d53`. Fortsättning enligt [särprägelkontrollen](PM_035_PIXEL_DISTINCTIVENESS_20261226.md) och [symbolbibliotekets plan](PM_035_SYMBOL_LIBRARY_CANDIDATE_20261226.md). Separata designförslag, inte faktisk V1-integration eller slutlig acceptans av tidigare satellit-/bränningsmotiv.

## Nya motiv

[Fristående offline symboltavla](../skogskoll/tests/fixtures/pm035-protection-case-candidate.html): samma 48×32 viewBox, exakt samma SVG i stor respektive 36×24 CSS px visning, grön känd 22-cellars gran byteidentisk internt från [förfiningskandidaten](../skogskoll/tests/fixtures/pm035-symbol-refinement-candidate.html), blob `87618d0e0fbcd22ecdfbb2d49ded5696c6ff7b86`, SHA-256 `4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530`. Trädet är ett generiskt skogsmotiv, inte artbestämning.

- **Skyddat naturområde:** träd inom en bruten kartliknande blågrå avgränsning, 32 nya kvadratiska celler om 2×2. Avgränsningen är en ikon, inte den verkliga geometrin eller bevis på en viss skyddsform. Visa endast kvalificerad källstatus; skilj skyddstyp, faktisk gräns och eventuella föreskrifter i text. Inget generellt påstående om avverkningsförbud. Inte en officiell skyddsområdessymbol.
- **Myndighetsärende:** neutralt dokument med vikt hörn, tre illustrativa rader och separat träd, 133 nya kvadratiska celler om 2×2. Ingen myndighetslogga, stämpel, sköld, bock eller beslutssignal. Visar registrerad uppgift från kvalificerad källa när sådan är tillåten, inte beslut, tillstånd, godkännande eller utförande. Visa relevant ärendetyp, källa, datum och status separat när belagt och tillåtet; inga verkliga ärenden i provet.

## PD01–PD07 (avgränsad intern granskning)

| ID | Status | Evidens / kvarstående |
|---|---|---|
| PD01 | PASS (prov) | Nya egna kvadratiska celler, exakt tidigare gran, inga tredjepartsgrafiska tillgångar i provet; tre nya paths, tidigare filer orörda. Inte juridisk clearance. |
| PD02 | PASS (intern provgranskning) | Platt kartavgränsning och neutralt pappersdokument; inga blocktexturer, spelverktyg, myndighetsmärken eller lånade symboler. Inget anspråk på full jämförelse med alla aktörer. |
| PD03 | PASS (intern provgranskning) | Befintlig blågrå/grön palett och kvadratiska celler. SVG-rasterprov förstorad och mobilreferens läsbart enligt intern inspektion; hel vy återstår. |
| PD04 | PASS (syntetisk text/ikon) | Synliga semantiska förbehåll, inga bekräftelse- eller statusmarkörer. Integrationens källa/datum/behörighet och negativa datafall återstår. |
| PD05 | NOT_RUN | Faktisk browser/enhet, kontrast, mörkt tema om tillämpligt, skärmläsare, hel vy. |
| PD06 | NOT_RUN | Frivillig mänsklig förstaassociation och begriplighet enligt tidigare protokoll. |
| PD07 | NOT_RUN | Ägarens visuella val av exakt revision, käll-/rättighets- och produktgodkännande separat. |

## Kontroller och nästa steg

Lokalt `node --test skogskoll/tests/fixtures/pm035-symbol-{library-candidate,review-sheet,refinement-candidate}.test.cjs skogskoll/tests/fixtures/pm035-protection-case-candidate.test.cjs`: 22/22 PASS (6 nya + 16 tidigare). Exakta inputpin, dubbla skalor, intern granidentitet, kvadratiska celler och antal, bounds/icke-överlapp, avgränsnings-/dokumentform och semantiska/offline-grindar. Faktisk Inkscape SVG-rastergranskning av samma motiv i förstorad och 2× mobilreferens (640×440 PNG), inte browser- eller WCAG-bevis. Direkt bildillustration i chatt av samma geometri. Ingen workflow, verklig källdata, provider, produktionskod, rättighets- eller releaseändring.

Main avancerade under lokal granskning till `dbaf208733d507a9fef8e860039d1a328b156a4c`: compare visade endast fyra PM036-/handoverpaths, inga symbol-/testinputs eller källstatus/data overview ändrade. Ny preflight: 23 observerade öppna PR-filslistor, nio äldre överlappar AI_HANDOVER.md, inga observerade kandidatpaths; census delvis. Central handover kvar oförändrad enligt föregående konfliktstrategi. Detta dokument utgör separat överlämning. Samordna central append-only när konfliktfri preflight finns.

Efter granskad merge: ägargranska ovanstående två och de tidigare satellit-/bränningsförslagen. Samlad V1-symboltavla inklusive källstatus och kartlegend, oförändrade tidigare val, dokumenterade datakontrakt för samtliga motiv; sedan avgränsad mänsklig granskning och separat integration när käll-/rättighetsgrindar tillåter. Ingen auto-merge.
