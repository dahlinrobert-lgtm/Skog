# PM-035-V1-SEASON-BOARD-013 – Skogen genom året

2026-12-26. #2416 verifierad merged, bas `570e31dcda33e89d2f3b7650f5f16aef5075abd8`. AI_HANDOVER, SOURCE_STATUS och DATA_OVERVIEW lästa från denna main. Separat originalritad offline illustrationstavla, inte produktimplementation.

[720 px visuell förhandsgranskning](../skogskoll/tests/fixtures/pm035-v1-season-board-preview.svg)

## Formgivning och användning

En återkommande fiktiv skogsglänta med två träd, en slingrande bäck och låg horisont; fyra uttryck på samma 44 × 28 kvadratpixelrutnät. Välkomnande, mjuk nordisk riktning A. Ingen isometrisk blockvärld, spelrekvisita, efterbildning av befintligt spel eller bild från extern källa. Grafisk självständighet är en designavsikt, inte juridisk varumärkesgranskning.

| Motiv | Känsla | Visuell skillnad |
|---|---|---|
| Vår | Nytt liv | Ljust grönt, glesare bladverk och ljusa markdetaljer |
| Sommar | Grönska | Fylligare grönt bladverk, djupare grön skog |
| Höst | Förändring | Varm ockra, fallande blad och mjukare himmel |
| Vinter | Stillhet | Kall blågrå ton, avlövad krona och illustrativ snö |

Samma referenslogotyp i samtliga bredder, exakt bevarad geometri och färg (endast viewport 36 × 36); nio V1-symbolers tre källfiler bytepinade och orörda. De nya motiven är större, dekorativa, icke-semantiska illustrationer, inte kartmarkörer, källstatus, trädslagsuppgifter, fenologi, snöstatus, vattenläge eller väder. Explicit text ”Illustrationer – inte aktuellt naturläge” och ”Ingen plats, tid eller observation avses”. Ingen kalenderstyrning, lokalisering, datakälla eller automatisk årstidsväxling. Ingen ändring av fastställd Source Sans 3; DejaVu Sans som lokal rasterersättning, inte fontdistributionsbeslut.

Förslaget är att använda motiven sparsmakat i startens inspirations-/viloläge; inte bakom händelsekort, kartlegend eller status. En separat offline jämförelse mot tidigare Start-kandidat behövs innan någon sådan integration. Ingen ändring av funktionell navigering eller tidigare fyrvy.

## Reproducerbar verifiering

21 äldre filer (19 tidigare lokala fixtures/testfiler och två preflight-skript) jämförda med main Git-blob SHA; referens-SVG separat läst och verifierad. 73/73 Node-test PASS (10 nya, 63 regressionsfall från kart-/symbolkedjan). Nya fall: ordning/namn, fyra inputpinnar inklusive saknad/extra/manipulerad källa, deterministiska rutnät, okänd bredd/årstid, gemensamma ankare, årstidsgeometri, exakt logoreferens, heltalscellstäckning utan överlapp, explicita icke-observationsetiketter/inga externa resurser och exakt byteparitet med versionsstyrd 720 px SVG. Tre XML-parsade och 2× rasterrenderade SVG-prover (320/390/720 px) visuellt inspekterade. Fyrkortslayout vid 720, två kolumner vid 320/390. Inget riktigt browser-, AT-, användar- eller produktionsprov; PD05–07/BV01–08 NOT_RUN. Ingen ny data, provider, font, workflow, hosting, betald körning, kundrättighet eller auto-merge.

```sh
node --test skogskoll/tests/fixtures/pm035-v1-season-board.test.cjs
node skogskoll/tests/fixtures/pm035-v1-season-board.cjs 390 > /tmp/pm035-season-390.svg
node skogskoll/tests/fixtures/pm035-v1-season-board.cjs 720 > /tmp/pm035-season-720.svg
```

## Nästa efter granskad merge

Separat offline Start-jämförelse med och utan årstidsillustration i viloläge, bibehållen fyrvy/händelsehierarki och tydlig separation från observerat naturläge. Separat direkt kartmarkörinteraktion/zoom/filter med otillgängligt val. Riktig webbläsar- och mänsklig design-/tillgänglighetsgranskning och PM025 evidence/rights gate före kundintegration. Faktisk personlig fenologi är en separat framtida funktion, inte del av denna grafiska V1-studie.

Publiceringsavstämning: första kandidat `629cf48eeb6d382c73e896f7e27988519de9f688` bevaras efter HOLD candidate_base_not_current. Ny main `8d1e3330030aa3c7a22c95d7ae3915874652d822` innehåller separat pensionering av frozen host census; nya handover-/designavsnitt append-only, källstatus/dataöversikt byteidentiska, diff berör inte tidigare årstidsunderlag. Tre nya fixtureblobbar oförändrade, 73/73 tester omkörda PASS. Ingen ändring av workflow eller historiska körningar; ingen ny dispatch. Ingen auto-merge.
