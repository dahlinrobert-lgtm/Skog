# PM-035 – två symbolförfiningar (2026-12-26)

Work-ID PM-035-SYMBOL-REFINEMENT-004. #2393 verifierat mergad på 9a1216438f6dd4a53a1d6334a73ece88941a50c0. Ägaren önskar fortsatt utveckling samt bilder direkt i chatten eftersom tidigare nedladdningslänkar inte fungerade. [Förra granskningen](PM_035_SYMBOL_REVIEW_20261226.md) fann att satellitmotivet kunde likna en sax och att lågan behövde förfinas.

Ny separat [jämförelsetavla](../skogskoll/tests/fixtures/pm035-symbol-refinement-candidate.html) med två tidigare och två nya motiv. Exakt referensblob d6ee7abb7c1f3b2121049ef0107e82e5564b2e7c, SHA-256 c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827. Gamla SVG:er i jämförelsen kopieras byteidentiskt, inga befintliga filer ändras. Nya motiv i samma 48×32 viewBox, visuellt förstorade och 36×24 CSS px mobilstorlek.

- Satellit: två lika rektangulära mörkblå solpaneler med ljusa celler, grå kropp, mörk lins, liten antenn. 87 nya kvadratiska celler om 2×2; befintlig 22-cellars gran oförändrad internt, flyttad nedåt/höger och skalad .54 för separation. Inte en bekräftad avverkning.
- Naturvårdsbränning: lägre tydligare varm låga, liten ljus kärna och separat markremsa med nio kvadratiska celler i brunt/oliv. 45 nya celler inklusive markremsan. Befintlig gran och placering exakt oförändrade. Text måste särskilja källåtgärd från aktiv brand, markremsan är ett visuellt motiv och inte belägg för att branden är kontrollerad eller utförd.

Båda provens geometrier granskade genom faktisk lokal offline Inkscape SVG-rasterisering av jämförelsemotiven (720×500 px); tydligare silhuetter enligt intern designbedömning. Ingen browser-, användar-, kontrast- eller produktionsacceptans. Visuell jämförelse även återgiven direkt i chatten utan krav på nedladdning.

Lokalt Node 24.24.0: 6/6 nya + 10/10 tidigare =16/16 PASS. Kontroll av exakt inputpin, byteidentiska gamla motiv, identiska stora/små nya motiv, kvadratiska celler och antal, exakt återanvänd gran, två lika solpaneler och lins, markremsa, inneslutning och icke-överlappande nya celler mot trädgeometri, separat källstatus och offline-CSP. Ingen workflow, faktisk produktionsintegration, ny data, källstatus/rättighets-, release- eller prioriteringsändring.

Nästa: ägarens visuella val av satellit- och bränningskandidat eller ny iteration; därefter skyddat naturområde och myndighetsärende samt samlat V1-bibliotek. #2387 och flera äldre öppna PR:er överlappar AI_HANDOVER.md. Central fil oförändrad vid denna fristående designkandidat, separat dokumentation till dess att färsk konfliktfri append-only-samordning kan göras. Ingen auto-merge.
