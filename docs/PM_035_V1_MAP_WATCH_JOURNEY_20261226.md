# PM-035-V1-MAP-WATCH-JOURNEY-012 – syntetiskt kartval, händelsekort och Min bevakning

2026-12-26. Separat offline design-/navigationskandidat; #2414 verifierad merged (31fbc3ad769e20d6559258f9e6528e10002f6a50). Kandidatbas `901208aa56c1289bfed5038e10306f3e3a0481c7`: efterföljande ändring endast i Skogsstyrelsens separata beslutsdokument. AI_HANDOVER, SOURCE_STATUS och DATA_OVERVIEW omlästa med oförändrade blobbar. Tidigare D/E-kandidater granskade: bevakning av område är en separat process, inte prenumeration på en händelse.

## Avgränsning och design

- Samma pinade karta och tidigare pixelmotiv; endast den fiktiva gruppen E/F/G går att välja i detta prov (övriga markörer är illustrativa). Tre vyer och två läslägen, 16 nåbara tillstånd per bredd.
- Utforska → valt händelsekort → Min bevakning är en förberedande navigationskedja. Källa och bevakningsstatus (Aktiv, Pausad, Status okänd) visas separat i text. Möjlig observation är inte verifierat utfall, okänt trädslag är inget trädslagspåstående, komplett observation är inget automatiskt utförandebevis.
- Valets ID hålls i minnet vid simulerad ofullständig läsning; aktuella objekt, detaljer och förberedande referens döljs, inget annat objekt väljs. Tidigare komplett underlag ska bevaras enligt principen, här endast modellerat; ingen verklig historik eller persistens testas. Inga falska borttagningar eller nollförändringspåståenden.
- Min bevakning innehåller tre separata, oförändrade testområden; eventuell referens från händelsen är endast förberedande områdessökning, inte gräns, bekräftelse, sparning, aktivering, mutation eller avisering. Ingen kundvisningsrättighet verifierad.
- Mjuk, naturnära färgskala, neutrala markörer, läsbar status och återhållsamt språk: kunskap och upptäckt snarare än larm. De nio symbolernas original ändras inte. DejaVu Sans används enbart i offline-rasterprovet, inte som ändrat typsnittsbeslut (Source Sans 3 kvar).

## Reproducerbar lokal verifiering

19 tidigare indata (17 test-/fixturefiler och två preflight-skript) jämförda byte för byte via Git blob-hash mot ursprunglig bas; efterföljande diff berör inte dem. 63/63 lokala Node-test PASS: 12 nya och 51 tidigare. HTML genereras offline med förberäknade vyer, nativa knappar under SVG och fokusflytt; en minimal fake-DOM verifierar lyssnarlogiken, inte verklig browser eller tillgänglighet. Åtta representativa SVG vid 320 och 390 CSS-px XML-parsade; 2× rasterprov inspekterade för karta, E-detalj, bevakning och partial; dessutom F/G-detaljer vid 320 inspekterade (totalt tio rasterbilder). Inga avsiktliga förändringar i produkt, källa eller rättighet.

```sh
node --test skogskoll/tests/fixtures/pm035-v1-map-watch-journey.test.cjs
node skogskoll/tests/fixtures/pm035-v1-map-watch-journey.cjs 320 html > /tmp/pm035-journey.html
node skogskoll/tests/fixtures/pm035-v1-map-watch-journey.cjs 390 detail > /tmp/pm035-journey.svg
```

PD05–07/BV01–08 NOT_RUN. Riktig webbläsare, direkt kartmarkörinteraktion, zoom/filter, AT, kundtest, faktisk persistence/områdessökning, integration, slutlig designacceptans och PM025 evidence/rights gate återstår. Ingen ny data, provider, runtime, workflow, hosting, betald körning, auto-merge eller produktintegration i denna kandidat.

## Nästa efter granskad merge

Separat kreativ offline studie av vår/sommar/höst/vinter som illustrativ årstidsupplevelse, utan att ändra fastställd logotyp, symbolgeometri eller hävda faktisk fenologi. Separat kvalificera direkt markörinteraktion och zoom/filter med otillgängligt val. Riktig browser-/mänsklig granskning och PM025 evidence/rights innan kundintegration.
