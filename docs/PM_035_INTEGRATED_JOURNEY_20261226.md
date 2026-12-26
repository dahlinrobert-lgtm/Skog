# PM-035 – sammanhållen syntetisk kundresa (019)

## Scope
Bas ea647df71781ed80aba0e309537a08ba632fdf6a; #2435 verifierad merged. Separat Node-generator och test, inte produktkod. Samma sju fiktiva X01–X07 som integrerad karta, ingen verklig geometri eller personuppgift. Tidigare logo, pixelgrafik, metodmotiv och källstatus återanvänds bytepinnat; V2-mono ändrar inte V1. Ingen kopiering av konkurrentens gränssnitt.

| Vy | Avsedd upplevelse | Syntetisk funktion |
|---|---|---|
| Start | Naturnära, välkomnande | Två exempel, ingång till flöde och bevakning |
| Flöde | Lugn, tydlig, trovärdig | Sju exempel; etikett, status och vald uppgifts begränsning |
| Min bevakning | Personlig, utan alarmism | Ett initialt fiktivt sparat objekt, lägg till/ta bort i minnet, återöppna samma objekt |
| Utforska | Undersökande och tekniskt trovärdig | Samma karta och identitet, ljus/mörk och V2 färg/mono; kart- eller listval |

## Invarianter
- Avverkningsanmälan är inte utförandebevis; registrerad uppgift, observation och metodmotiv hålls isär. V2-motiv är inte klassbevis, neutral X07 behåller okänd metod.
- Ingen aktuell markör eller detalj vid simulerad ofullständig läsning; sparade ID och tidigare valt ID bevaras, ingen automatisk ersättning eller borttagning. Återställ till exakt samma syntetiska utsnitt. Detta är inte bevis på noll händelser och inte generell hantering av oberoende kvalificerad deldata.
- Ingen larm-, lagrings-, kund- eller källoperation, inga externa requests i avsedd HTML (CSP blockerar anslutningar); ingen verifierad rättighet för kundvisning. Ingen extern font hämtas; Source Sans 3 används om installerat, annars systemfont.
- Säsongsalternativ B är tidigare villkorat till verifierat komplett tomt Start. Denna kandidat har endast ready och partial, ingen säsongsillustration i någotdera. Inga ändringar på tidigare original eller produktdesign.
- Native knappkontroller, nav med aria-current, marker/list-alternativ, avsedd fokusförflyttning. Inte ett verifierat tillgänglighetsresultat.

## Reproduktion
```sh
node --test skogskoll/tests/fixtures/pm035-*.test.cjs
node skogskoll/tests/fixtures/pm035-integrated-journey.cjs 320 > /tmp/skogssikt-journey-320.html
node skogskoll/tests/fixtures/pm035-integrated-journey.cjs 390 > /tmp/skogssikt-journey-390.html
```
Genererad HTML är separat och autonom. Öppna lokalt offline i godkänd testmiljö enligt befintliga grindar. Node 155/155 PASS (18 nya: identity/art, roundtrip, partial/restore, invalid input, theme/mono, pinned rejection, deterministic HTML, faktisk inline-JS i mock-DOM). 52 ärvda lokala blobbar matchade ursprunglig bas; ny bas ändrade inga av dessa. Källstatus/dataöversikt oförändrade. Chromium/Playwright försök stannade före sidladdning: /usr/lib/chromium/chromium saknas och ingen Playwright-binär installerad. Ingen riktig browsergranskning eller screenshot, ingen AT, ingen användartest/visuell acceptans.

## Nästa
Separat browsergranskning 320/390, full keyboard-/focusordning, textbrytning, kartträffytor, kontrast, statusförståelse, navigeringsparitet och fot-/säsongsalternativ B i rätt läge. Kvalitativt test med målgruppen: lugn, nyfikenhet, teknikförtroende och korrekt förståelse av observation kontra bevis. Följ oberoende beta- och åtkomstgrindar (0/8 real gates, 0/45 actual browser cases, HOLD live/hosting). Ingen aktivering eller ny kostnad.

## Publiceringsavgränsning
Preflight 2026-12-26T18:13:11Z: 23 öppna observerade PR, komplett paginerad observation, nio äldre handover-only REVIEW, ingen HOLD. Unik append på färsk main; ägargranskning och ny kontroll före merge. Ingen auto-merge.
