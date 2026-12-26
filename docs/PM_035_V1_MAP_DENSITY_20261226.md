# PM-035-V1-MAP-DENSITY-011 – täthet, grupper och val av objekt

Datum: 2026-12-26. Bas `4310fe86a831f3ee533386a04b0dbaba9987d227`. #2411 verifierad merged. [Syntetisk kartlegend](PM_035_V1_MAP_LEGEND_20261226.md) fortsatt referens; inga befintliga vyer eller artwork ändras. Separat offline Utforska-liknande prov, inte kundvy eller release.

## Grafisk riktning och beteende

Naturnära kunskaps- och upptäckartjänst med hög teknisk trovärdighet. Tolv påhittade objekt A–L (alla nio motiv återanvänds), grupperade i tre grupper med 4, 3 och 2 medlemmar och tre ensamma markörer, totalt sex synliga markörer vid 320 och 390 nominella CSS-enheter. 52 skärmpixlars connected-components-regel för just detta begränsade exempel, inte verklig geografisk radie, täckning eller färdig generell klustringsalgoritm. Ingen verklig plats, CRS, geodata, zoom eller kartleverantör. Klustren visar bara antal, ingen sammanslagen källstatus, ingen ny observation; H har separat påhittad yta, ej verklig gräns eller bevis på förbud.

Tre tillstånd: kartöversikt, öppnad grupp med individuella motiv/status, valt objekt med egen status och villkor. En ensam markör väljs direkt; back/stäng återgår deterministiskt. Ogiltiga objekt och statusöverföring avvisas av den lokala modellen. HTML-generatorn skapar 16 förberäknade vyer per bredd och nativa knappar under kartan; inbyggd click-listener växlar endast kända vyer och flyttar fokus till rubrik. Själva SVG-markörerna är inte klickbara. Minimal fake-DOM verifierar lyssnarens växling, inte verklig browser/tangentbord/screen reader. Inget nät, storage, formulär, verklig observation, produktintegration eller kunddata. CSP default/connect none med exakt lokal inline script/style för provet, inte produktionssäkerhetsattest.

E/F/G visar tre olika påhittade källstatus i samma grupp. Björkmotivet F märks ej verifierat, och okänt trädslag får inte påstås. B är motivprov, utförande kräver eget bevis. Okänd/ofullständig är inte noll förändringar; komplett kräver kvalificerat jämförbart underlag. Alla vyer märks ingen kundvisningsrättighet verifierad. Dessa exempel är inte produktionsregler; [PM025 evidence/rights](PM_035_SYMBOL_SOURCE_ALIGNMENT_20261226.md) och verklig käll-/försöks-/observationstid förblir separata grindar.

## Verifiering

Från `skogskoll/tests/fixtures/`:
```sh
node --test --test-concurrency=1 pm035-{symbol-library-candidate,symbol-refinement-candidate,symbol-review-sheet,v1-symbol-board,protection-case-candidate,v1-symbol-board-nine,v1-map-legend,v1-map-density}.test.cjs
node pm035-v1-map-density.cjs 320 html > review320.html
node pm035-v1-map-density.cjs 390 html > review390.html
node pm035-v1-map-density.cjs 320 overview > overview320.svg
node pm035-v1-map-density.cjs 320 group > group320.svg
node pm035-v1-map-density.cjs 320 selected > selected320.svg
```
51/51 lokala Node testmetoder PASS (10 nya + 41 tidigare). 15 tidigare fixture-blobbar och två preflight-script verifierade byteexakt mot main. Tre source-pins, tillåtna bredder, antal/identitet, kollisionsfri markeringsplacering för de två givna provfallen, återgång och ogiltiga val, alla 16 nåbara tillstånd per bredd, exakt artwork/nominalstorlek, individuella statusvillkor, offline navigation och minimal fake-DOM actual listener verifierade. XML parse PASS sex SVG. Inkscape 2× raster för översikt/grupp/valt F vid båda bredderna (640/780 px, 966/1292/1076 px höga); alla sex faktiskt inspekterade efter förtydligad navigering och rättighetsvarning. Inga synliga klippta texter i dessa representativa rasterprov. Ingen verklig browser, touch, tangentbord/AT, generell kollisionstäthet, zoom, filter, prestanda eller val av riktig geometri verifierad. PD01–04 avgränsat; PD05–07/BV01–08 NOT_RUN. HTML-layout inklusive knapprader har inte browsergranskats. Ingen juridisk clearance.

## Fortsatt gemensam utvecklingsplan

1. Ägargranska och merga denna separata kandidat efter PR/checks.
2. Nästa: separat offline samspel mellan kartval och händelsekort/Min bevakning, inklusive neutral hantering av unknown/partial och val som inte längre är tillgängligt; inte faktisk kunddata/integration. Faktisk direkt kartinteraktion/zoom/filter senare, separat kvalificering.
3. Separat ägarbeslut för riktig browser-/enhets-/mänsklig förstaintrycksgranskning och PM025 evidence/rights gate före kundintegration. Beta/produktionsgrindar oförändrade.
4. Separat kreativt årstidsprov (vår, sommar, höst, vinter), inte ändrad logotyp eller fenologisk observation. V2-förändringsmotiv senare.

Ingen livekälla, workflow, runtime, hosting, rättighet, produktintegration, extra dispatch eller auto-merge.

## Avstämning före publicering

Main flyttade till `2677d3f35b0fb1eb1de1184696aca43cc26551ee` genom disjunkt ändring i docs/SKOGSSTYRELSEN_APPROVED_ACQUISITION_OPTIONS_20261226.md. De obligatoriska statusdokumenten och designmanualen verifierat byteidentiska; inga kart-/symbolindata berörda. Tidigare kandidat `89bf0c316af0ea65a2ba6af7275658079e0c2e71` bevaras, kod-/testblobbar och dokumentappend oförändrade i ny separat kandidat på aktuell main. Ny preflight före publicering.
