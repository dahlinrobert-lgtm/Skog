# PM-035 – V1-symboltavla med preliminär kartlegend (2026-12-26)

Work-ID PM-035-V1-SYMBOL-BOARD-008. #2402 verifierat mergad på `eab79f8f0bbdcf0e9de49f60064f307615866874`. Ägaren önskar fortsatt pixelart. #2396 fortfarande öppet vid observation; inget beroende på dess branch. [Symbol- och källsamordning](PM_035_SYMBOL_SOURCE_ALIGNMENT_20261226.md) och [PD01–PD07](PM_035_PIXEL_DISTINCTIVENESS_20261226.md) fortsatt styrande.

## Samlad grafisk kandidat

[Generator](../skogskoll/tests/fixtures/pm035-v1-symbol-board.cjs) producerar fristående statisk SVG, 320 och 390 nominell CSS-px-bredd, med 1×/2× avsedd symbolstorlek. Exakt sju befintliga SVG-motiv från main, grupperade i händelser/uppgifter, observation, skogssammansättning. Två reserverade platser **utan ikon** för skyddat naturområde och myndighetsärende tills #2396 granskats och mergats. Ingen import till D/E, portal, produkt eller kartlager. Äldre alternativ bevaras i originalen. Två preliminära ägarval och fem förslag är inte slutligt godkända.

Pinade källor: [bibliotek](../skogskoll/tests/fixtures/pm035-symbol-library-candidate.html) Git blob `d6ee7abb7c1f3b2121049ef0107e82e5564b2e7c`, SHA256 `c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827`; [förfining](../skogskoll/tests/fixtures/pm035-symbol-refinement-candidate.html) Git blob `87618d0e0fbcd22ecdfbb2d49ded5696c6ff7b86`, SHA256 `4ebdd86406e97bfd4618e7432c997b8b302f0942f7fa5a6b1eaa92249d00a530`. Kopierar exakt SVG inklusive inre geometri och egna färger, endast yttre x/y/width/height för jämförelsen. Ingen extern bild/font, script, nätverk eller verklig data. Källstatus är separat textlegend; se #2402 för full semantik, tid, scope, provenance och rights. Ingen ikon påstår verklig observation, noll förändringar, utförande, tillstånd eller visningsrättighet.

## Versionsanknuten intern PD-granskning

PASS här är endast avgränsad intern provkontroll: PD01 pinat historiskt eget motiv enligt tidigare dokument, PD02 oförändrad platt geometri med tidigare kvalitativ referensbedömning (inte juridisk clearance), PD03 intern rastergranskning av grupp/tavla i två storlekar, PD04 synliga semantiska textgränser (inte faktisk datavalidation). PD05 (verklig browser/mobil/kontrast/tillgänglighet), PD06 (oberoende mänsklig association) och PD07 (uttryckligt versionsbundet slutval och separat rättighets-/produktbeslut) NOT_RUN. Beslutsfattare för eventuellt slutval är ägaren; ingen automatiserad approval.

| Exakt motivselektor i pinad källa | Status | PD01 | PD02 | PD03 | PD04 | PD05 | PD06 | PD07 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bibliotek data-event-icon=planned | Preliminärt ägarval; bevaka spelassociation kring verktyg | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| bibliotek data-event-icon=completed | Preliminärt ägarval | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| bibliotek data-icon=consultation | Förslag | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| förfining data-refinement=prescribed-fire | Nytt alternativ; bevaka generell association kring låga | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| förfining data-refinement=satellite | Nytt alternativ | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| bibliotek data-icon=birch | Förslag | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| bibliotek data-icon=mixed | Förslag | PASS | PASS | PASS | PASS | NOT_RUN | NOT_RUN | NOT_RUN |
| Skyddat naturområde, myndighetsärende | Reserverade, ingen ikon från väntande PR | HOLD | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN |

## Lokal verifiering och fortsättning

7 befintliga test-/sourceblobbar Git-hash-verifierade. Node 24.24.0: 5 nya + 16 befintliga testmetoder = **21/21 PASS**. Pin-drift och otillåten bredd avvisas, exakt sju dubblettmotiv jämförs bytevis efter borttagning av placeringsattribut, samtliga nominella skalor verifieras, två reserver utan artwork och separat statuslegend kontrolleras. Faktisk Inkscape SVG-rasterisering till 640/780 px för visuell kontroll av 320/390-kandidaterna; korrigerade tre för långa etiketter och 320-titelrad efter första inspektion, därefter 21/21 PASS omkörda och båda bilderna återgranskade. Ingen browser/device/WCAG-, användar- eller källrättighetsacceptans.

```sh
node --test skogskoll/tests/fixtures/pm035-v1-symbol-board.test.cjs skogskoll/tests/fixtures/pm035-symbol-{library-candidate,review-sheet,refinement-candidate}.test.cjs
node skogskoll/tests/fixtures/pm035-v1-symbol-board.cjs 320 > board320.svg
node skogskoll/tests/fixtures/pm035-v1-symbol-board.cjs 390 > board390.svg
```

Main avancerade till `8d5a5aed7ac7c9d3167fdb7a13fb26a1af720fc9` via separat pensionering av host-census och handover/designappend; de sju verifierade inputblobbarna oförändrade, befintlig handover bevarad. Ingen ny värd-/provider-/workflowaktivitet i detta steg.

Nästa: efter granskad #2396 merge, pin exakt main-blob och fyll de reserverade platserna separat. Ägargranska motivval vid 1×/2×; utveckla därefter kartlegend i neutral syntetisk kontext med PM025 source/rights-grind och verklig visuell kvalificering. Årstidsvariationer och V2-gallring/plockhuggning etc. som separata designförslag, inte automatiskt ändrad V1-scope. Ingen produktionsintegration, ny data, liveåtkomst eller auto-merge.
