# PM-035-V1-START-SEASON-COMPARISON-014 – separat Start A/B med vilomotiv

2026-12-26. #2419 verifierad merged, initial main `6df92605c1c59bf5b4cb5faa3062dfac931f0e64`, publiceringsbas `398651784c9dc4cad38bb83f7c243b04b7e1b757`. Main flyttades under arbetet enbart av oberoende Skogsstyrelsen access-probe (tre andra filer); obligatoriska tre dokument samt designriktning omlästa och byteidentiska. Ingen ändring av källor, rättigheter, data eller produkt.

[Visuell jämförelseskiss (390 px per variant)](../skogskoll/tests/fixtures/pm035-v1-start-season-comparison-preview.svg)

## A/B – avsikt och repogräns

- A är exakt befintliga [Start-kandidaten](../skogskoll/tests/browser/customer-journey/pm035-brand-start-candidate.html), inte en ny kopia.
- B är separat [HTML-kandidat](../skogskoll/tests/browser/customer-journey/pm035-start-season-comparison-b.html) med endast en extra lokal CSS-länk och en figur direkt efter redan existerande händelselista; all övrig markup byteidentisk, inklusive status, logotyp, fotoplatshållare, CSP, script, ID, kontroller, historia och fyra huvudvyer. Ingen ny event handler, ingen ändring av appens befintliga filer eller statusmodell. Inga nya externa resurser.
- B visar ett fast illustrativt vinterexempel från exakta pinade 44 × 28-pixelmotivet, inte kalenderstyrt eller plats-/väderbaserat. Figuren har texten ”Illustration – inte aktuellt naturläge.” och inre SVG är dekorativ. Icke-illustrativa kart-/källstatusar förblir funktionellt separata.
- CSS default hidden, öppnas endast med synligt workspace/resultat/eventpanel, aktiv overview aria-current page, och exakt befintlig status empty (syntetiskt jämförbart underlag utan matchande händelser). ready, unavailable, baseline, loading, denied, paused, status-unknown, choose-area, inbox och okänt saknar visning. Ingen verklig snapshot verifierad. Modellerad regel och deklarerad CSS testade, faktisk browser-/AT-verkan NOT_RUN.

## Kvalitativ bedömning

A kompakt och saklig; B något varmare, naturnära och personlig under ett tyst flöde. B undviker att lägga grafik ovanför källstatus/händelselistan eller att maskera ofullständig läsning. Illustrationens extra höjd är en verklig designrisk: i den avsiktligt schematiska SVG-jämförelsen ligger historia och nav 153 ritade px lägre i B (inte ett uppmätt DOM-/scroll-/foldvärde). Vid ready/unavailable är skissens båda kärnvyer likadana; ingen illustration. Rekommendation B som fortsatt avgränsad kandidat, inte fastställt val. Kvalificera faktisk placering, scroll, sticky navigation, kontrast, läsbarhet och upplevd identitet i browser-/mänsklig granskning; om illustration konkurrerar med navigation eller händelser, komprimera eller välj A. En framtida eventuell årstidsväxling och samspel med naturfoto kräver separat beslut.

## Reproducerbar verifiering

35 äldre lokala indata (25 från föregående prov inklusive preflight-skript, 10 Startunderlag inklusive äldre test) verifierade mot initial main Git-blob SHA. Main-diff berör inte dem. 95/95 lokala Node-test PASS: 9 nya + 13 tidigare Start-tester + 73 tidigare symbol-/kart-/årstidstester. Nya tester: sex baselinepinnar, fyra artworkpinnar och generatorpin (kontrollerad när B genereras), exakt två additionsseams, ID/script/CSP/nav/fotoreservering, gate och befintligt modell-/UI-gränssnitt, 624 booleska/statuskombinationer med en tillåten, pixelmatris, skissens kärnvyer, skissförskjutning och deterministisk 390 px version. Sex XML-parsade rasterprov vid 320/390 px per variant för empty, ready, unavailable visuellt inspekterade. SVG är en handbyggd schematisk projektion, inte renderad HTML; DejaVu Sans som lokal fallback, Source Sans 3 fortfarande ägarvald. Inget riktigt browser-, AT-, användar- eller produktionsprov; PD05–07/BV01–08 NOT_RUN. Ingen ny workflow, provider, data, font, hosting, betald körning, rättighet eller auto-merge.

```sh
node --test skogskoll/tests/fixtures/pm035-v1-start-season-comparison.test.cjs
node skogskoll/tests/fixtures/pm035-v1-start-season-comparison.cjs preview 390 empty > /tmp/pm035-start-ab.svg
node skogskoll/tests/fixtures/pm035-v1-start-season-comparison.cjs preview 390 unavailable > /tmp/pm035-start-ab-unavailable.svg
```

## Nästa efter granskad merge

Separat offline kvalificering av direkt kartmarkörinteraktion/zoom/filter och otillgängligt val med bevarade exakta symboler. B fortsätter endast som kandidat; faktisk browser-/mänsklig granskning, nav/scroll och PM025 evidence/rights gate före kundintegration. Ingen ny runtime-/host-dispatch eller automatisk årstids-/releaseaktivering.

Publiceringsavstämning: första kandidat `26a45d652ea8ebd5508f2eff62f65cfd86b0fbd4` bevaras efter HOLD candidate_base_not_current. Ny main `a8a98ab0e5601fcb4551bcb52a13be02223c3501` innehåller oberoende consolidated qualification proposal; ny dokumentation append-only, källstatus/dataöversikt byteidentiska, diff berör inte tidigare Start-/symbol-/årstidsunderlag. Fem nya fixtureblobbar oförändrade, 95/95 lokala test omkörda PASS. Ingen ändring av kvalificeringsgrindar, workflow eller historiska körningar; ingen dispatch eller auto-merge.


## Ägarens riktning efter merge (2026-12-26)

#2421 verifierad merged. Ägarens besked ”bra med B” registreras som vald fortsatt designriktning: villkorat dekorativt vilomotiv under händelselistan. A bevaras som jämförelse. Ingen ändring av illustrationens gate, 153 ritade px extra i empty-skissen, faktisk scroll/navigation, browser/AT och slutlig designacceptans återstår. Ingen produkt-/releaseaktivering.
