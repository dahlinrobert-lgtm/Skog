# PM-035-V1-SYMBOL-BOARD-009 – samlad V1-symboltavla med nio motiv

Datum: 2026-12-26. Separat offline designkandidat, inte produktrelease. Bas `2f68f944b2dc1636fe52fa6b503948b768dd6342`. #2396 (merge a5eaf4c6c37388fabd64b74a765f1ba6ef3cf4e4) och #2405 (merge 9e2f411536d9c4607e9e1506c51c85a69bb8a594) verifierat mergade. Efter #2405 förändrades main endast genom två disjunkta samrådsinventeringsfiler vid avstämningen. Historisk [sju-motivstavla](PM_035_V1_SYMBOL_BOARD_20261226.md), [symbolförtydligande](PM_035_SYMBOL_SOURCE_ALIGNMENT_20261226.md) och [skydd/ärende](PM_035_PROTECTION_CASE_SYMBOLS_20261226.md) bevaras.

## Design och begränsning

Skogssikt: naturnära kunskaps- och upptäckartjänst med hög teknisk trovärdighet. Samma färger, fyrgruppsindelning, 1×/2× storlekar, befintliga motiv, etiketter och preliminära ägarval som #2405. Endast två tidigare reserverade platser ersätts: skyddat naturområde (generiskt träd med streckad avgränsning, inte faktisk kartgräns eller bevis på förbud) och myndighetsärende (neutralt dokument med träd, inte beslut/tillstånd). Båda förslag, inte slutlig designacceptans. 36×24 respektive 72×48 nominella CSS-enheter; endast yttre SVG placement ändras. Ingen ny artwork eller officiell myndighetssymbol.

Ny separat generator återanvänder #2405 och verifierar dess två befintliga source pins, kompletterar med SHA-256 `714b00ddc64a7eed3e7f9f14845e17ffdf54efa35df5ef6e4dfb3e070cd09fcf` (main blob `55bed7f579b59c5a2f6ac45b7fbacb6dfff627b4`). Ingen tidigare fil eller grafik ritas om. Statuslegenden byteidentisk: registrerad uppgift, möjlig observation, komplett observation, okänd/ofullständig. Källstatus, faktisk geometri, observations-/försökstid och kundvisningsrättighet är separata från motivet; ingen ny data- eller PM025-rättighetsbedömning. Ingen verklig händelse, utfalls- eller täckningsassertion; inga externa resurser.

## Verifiering

Från `skogskoll/tests/fixtures/`:
```sh
node --test --test-concurrency=1 pm035-{symbol-library-candidate,symbol-refinement-candidate,symbol-review-sheet,v1-symbol-board,protection-case-candidate,v1-symbol-board-nine}.test.cjs
node pm035-v1-symbol-board-nine.cjs 320 > board320.svg
node pm035-v1-symbol-board-nine.cjs 390 > board390.svg
```
34/34 lokala testmetoder PASS (7 nya + 27 tidigare). Exakta inputblobbar från main verifierade. Testar pin-drift, godtagna bredder, 18 ikoninstanser, byteidentisk oförändrad tavla utanför reserverade rader/rubriker, exakta SVG-motiv, nominell storlek, separata statusvillkor och inga externa resurser. Inkscape exporterade 640×2466 och 780×2466 PNG (2× rasterprov); båda faktiskt inspekterade, inga synliga överlapp eller klippta etiketter i de exporterade vyerna. Inkscape skrev init/GTK-varningar men producerade bilderna. PD01–04 avgränsad intern design/struktur; inte juridisk clearance eller fullständig WCAG-verifiering. PD05–07/BV01–08 NOT_RUN: inga verkliga browser-/enhetstester, hjälpmedel, användartester eller slutlig ägaracceptans. Ingen workflow, runtime, hosting, provider, data eller produktionsintegration.

## Gemensam utvecklingsplan PM-035

1. Ägargranska samlad nio-motivstavla och merga denna separata kandidat efter PR-granskning.
2. Nästa konkreta steg: separat offline kartkontext med samma nio symboler, syntetiska geometrier och textlegend för typ respektive källstatus; kontrollera att abstrakt skyddsikon inte förväxlas med faktisk gräns. Ingen riktig geodata, inga nya rättigheter. Bevara tidigare vyer.
3. Kvalificera faktisk browser-/enhetsgranskning och mänsklig förstaintrycksgranskning (PD05–07, BV01–08) med separat mandat; PM025 evidence/rights gate före kundintegration. Beta/produktionsgrindar oförändrade.
4. Separat kreativt årstidsprov (vår, sommar, höst, vinter): illustrationer, inte ändrad logotyp, inte fenologisk observation. V2-motiv för förändring senare, utan ny V1-scope.

Ingen auto-merge eller extra dispatch.

## Avstämning före publicering

Main flyttade till `579631ca271dab8a2b88daf49194e3ddb8a7791f` genom tre separata frozen-host-census-fixtures och append till AI_HANDOVER/designmanual. Inga indata- eller kodändringar för symboltavlan; befintlig kandidat `465cbc6b8cfbcf0878d4d9fd73f976e972f96385` bevarad. Båda dokumentappend bevaras i ny kandidat baserad på färsk main. Källstatus/dataöversikt byteidentiska. Ny preflight krävs före publicering.
