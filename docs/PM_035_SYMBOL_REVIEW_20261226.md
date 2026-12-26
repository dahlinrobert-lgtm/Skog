# PM-035 – återgiven symbolgranskning efter #2392 (2026-12-26)

Work-ID PM-035-SYMBOL-REVIEW-003. #2392 verifierat mergad på dc741322894e3558a55d20c076d5b6a482aa3e6c. Ägaren önskar fortsatt arbete. Mergad [kandidat](PM_035_SYMBOL_LIBRARY_CANDIDATE_20261226.md) är fortfarande designprov, inte produktions- eller användaracceptans.

Ny separat offline-generator `node skogskoll/tests/fixtures/pm035-symbol-review-sheet.cjs 320|390` skriver SVG till stdout. Pin på exakta main bytes SHA-256 c1be18ed7674f997b65fb6cb1332cccc8ce4ffbb92c59fb2e15b3d92759ef827; fel pin eller annan bredd avvisas. Den hämtar de två identiska förekomsterna för var och en av sju symboler; exakt tidigare SVG och inre pixelgeometri bevaras, endast placements/bredd/höjd på outer SVG läggs till. Svenska etiketter och korta villkor, 1× och 2× referensstorlek, 320 och 390 modellenheter. Generatorn är en granskningstavla, inte appens responsiva HTML, WCAG-test eller browserbevis. Ingen nätverksåtkomst eller externa resurser.

Faktisk lokal Inkscape 1.4 SVG→PNG (640×1412 respektive 780×1412 px, 2× rasterexport); visuellt granskade renderade bilder. Första 320-tavlan hade överlöpande rubrik och långa etiketter. Korrigerat endast tavlans text genom kortare rubrik och kontrollerade radbrytningar; 320 och 390 läsbara vid inspektion. Inkscape loggade Pango/Gtk-varningar men PNG skapades, öppnades och inspekterades. Även 390 anpassad för separat granskning. Faktisk enhets-/browser-/skärmskalning ej verifierad. Färdiga PNG levererade som separat granskningsbilder till ägaren; de är ej ändringar i produktkoden.

| Motiv | Preliminär intern bedömning, ej ägarbeslut |
|---|---|
| Anmälan / utförd | Bevara exakt enligt tidigare preliminär ägaracceptans. |
| Satellit | Otydlig liten silhuett, kan likna sax. Nästa kandidat med central kropp och två tydliga solpaneler; jämför med tidigare, ändra inte automatiskt godkänt motiv. |
| Björk | Differentierad ljus stam och rundad krona; lovande. |
| Blandskog | Artgeometri sammanhållen, barr/löv tydligt åtskilt. |
| Samråd | Pratbubblan är tydlig, text krävs. |
| Naturvårdsbränning | Lågan kan förfinas; förväxlingsrisk med aktiv brand kräver etikett och källstatus. |

Lokalt Node 24.24.0: 4/4 nya review-test +6/6 tidigare =10/10 PASS; verifierar exakt inputpin, otillåten bredd, sju rader, identisk original-SVG efter borttagning av positioneringsattribut, inga externa länkar/script. Befintliga tre symbolkandidat-/test-/referensblobbar git hash-object matchar main. Ingen ny workflow, verklig data, produktionskod, källa/rättighets-, release- eller prioriteringsändring. Ingen browser eller användartest.

Nästa: ägarens visuella återkoppling, därefter separat satellit- och vid behov bränningskandidat med jämförelse mot befintlig; därefter skyddat område och myndighetsärende samt samlat symbolbibliotek. Central handover kvar oförändrad på grund av verifierad överlapp #2387 och historiska PR:er; den specifika överlämningen här väntar säker append-only samordning efter ny preflight. Ingen auto-merge.
