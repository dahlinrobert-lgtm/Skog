# PM-035 – marker/listval och fokus (021)

Bas `5a72970ce09a827a66a112878a6de6e85d347d4a`; #2441 merged verifierad. Fynd Q01 från [källkodsgranskning](PM_035_JOURNEY_QUALITY_REVIEW_20261226.md): marker saknade explicit valt tillstånd och listkort saknade aria-pressed=false. Separat reversibel derivatgenerator återanvänder #2439 och dess pins, samma modell/markup/CSS/karta med fyra exakt matchade textankare och separat focus-listener. Föräldrapin SHA-256 b2ad138b3383b5fc11b277930a44c6f4b77965bccf2fe66608d6369a8431c8fa. Avvisar ändrade/missade/dubbla ankare; ingen ändring av parent, originalgrafik, källlogik eller produktarkitektur.

## Förändring
- Native valknappar för samtliga sju marker och listposter får explicit aria-pressed true/false per gemensamt valt ID. Rena navigeringsknappar (open/map) annonseras inte som toggle. Visuell markering från tidigare CSS/SVG bibehålls. Namngiven detaljregion och programmatiskt fokuserbar partial-status.
- Vid select fokus deterministiskt till detalj; vid clear tillbaka till rätt marker eller listalternativ, inklusive öppnad lista. Öppen karta-lista bevaras för select, clear, toggle, tema, mode och partial/restore om samma vy; vid navigering ny rubrik. Fokus på partial-status och vid restore till tillgänglig detalj eller rubrik. Inget ersättningsobjekt, inga larm, inga bestående writes.
- UI-text, CSS, CSP, data och map-renderer oförändrade (exakt jämförelse); ingen ny visuell design, font, provider eller backend. Endast lokalt genererad HTML.

## Verifiering
```sh
node --test skogskoll/tests/fixtures/pm035-*.test.cjs
node skogskoll/tests/fixtures/pm035-journey-selection-candidate.cjs 320 > /tmp/skogssikt-selection-320.html
node skogskoll/tests/fixtures/pm035-journey-selection-candidate.cjs 390 > /tmp/skogssikt-selection-390.html
```
178/178 lokala Node-testfall PASS (11 nya); 56 tidigare lokala Git-blobbar matchade main. Mock-DOM kör verklig inline-JS och mäter deklarerad focus-destination, listans open-egenskap och markup vid 320/390. Mocken är inte browser: ingen faktiskt beräknad layout, fokus/scroll/AT-output, visuell kontroll, användaracceptans eller verklig rättighet etablerad. Q01 kandidatmässigt adresserad; 24-falls senaste plan NOT_RUN, tidigare privata beta 0/8 real gates, 0/45 actual browser cases oförändrade.

## Portal – ägarens efterfrågade ingång
- [Ursprunglig portal](../skogskoll/tests/browser/customer-journey/pm035-entry.html): källan har två relativa länkar till `pm035-shell-candidate.html` och `pm035-web-candidate.html`.
- [Senare statusportal](../skogskoll/tests/browser/customer-journey/pm035-status-entry.html): källan har två relativa länkar till `pm035-status-app-candidate.html` och `pm035-status-portal-web.html`.
- Dessa är lokala syntetiska HTML-fixtures, inte hosted beta. Tidigare dokumenterad [Skogskoll Pages](https://dahlinrobert-lgtm.github.io/Skog/skogskoll/) är annan befintlig yta, ej nytestad online i detta steg. Ingen portalpromovering, ny hosting, DNS eller autentisering. Befintliga portal- och beta-grindar gäller.

## Nästa
Godkänd separat browsergranskning 320/390 och textstress, verklig Tab/Shift+Tab/Enter/Space och AT, focus/scroll och touch-target/färg/typografi, full navigerings-/statusparitet och mänsklig förstaintrycksgranskning. Vid rapporterad friktion iterera liten separat kandidat. Ägarbeslut före designlåsning; separat hosting/privat beta först efter godkända grindar. Inga kostnads- eller driftåtgärder.

Preflight 2026-12-26T18:29:31Z: 24 observerade öppna PR, komplett paginerad observation, nio äldre handover-only REVIEW, inga aktiva HOLD. Unik append, ägargranskning, ingen auto-merge.
