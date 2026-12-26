# PM-035 – fem nya symbolkandidater (2026-12-26)

Work-ID: PM-035-SYMBOL-LIBRARY-002. Ägaren accepterar preliminärt de två avverkningsmotiven efter #2391 och godkänner fortsatt framtagning av fem nya symbolkandidater. Bas c27294badfb94854d6978cd3ac7a06abdff26b2f, tidigare [symbolprov](PM_035_FEED_SYMBOLS_20261226.md), exakta referensblob 54b6d838c9a9a8db0e220b236252b5f90d4f52af. Ingen ändring av befintligt prov, logga, app/webb, data eller produktionsfunktion.

[Fristående offline symbolvy](../skogskoll/tests/fixtures/pm035-symbol-library-candidate.html): tidigare planerad och utförd SVG kopieras exakt som visuella referenser, inga ändringar. Nya motiv använder kvadratiska celler och återanvänder befintlig gran exakt i bland- och händelsesymboler; gran i händelsen är ett generiskt träd, inte påstående om art. Björkens ljusa/dunkla stam och rundade lövkrona är nytt förslag. Samma geometri i stor och liten visning. Mobilstorlek 36×24 CSS px för händelser, 24×28 björk, 48×28 blandning. 320/390 px fysisk browsergranskning och användaracceptans ännu inte utförd.

| Kandidat | Motiv | Visningsvillkor före produktintegration |
|---|---|---|
| Satellitobservation | Satellit vid träd | Möjlig observation, inte bekräftad avverkning. |
| Björk | Grön rundad krona, ljus stam | Kvalificerat trädslag; okänt annars. |
| Blandskog | Befintlig gran och exakt samma nya björk | Barr/löv endast om kvalificerad sammansättning; inget automatiskt 50/50. Ange andel och mätbas när känd. |
| Samråd | Träd och pratbubbla | Registrerad uppgift, inte godkänt tillstånd eller utförd åtgärd. |
| Naturvårdsbränning | Träd och liten låga | Endast källtyp; särskilj aktiv brand och utförandestatus i text. |

Framtida V1-designförslag: skyddat område och myndighetsärende, därefter källstatus och kartlegend. Framtida V2-designförslag: gallring, plockhuggning (prioriterad analys), stormskada, brand, insektsangrepp, torka, återbeskogning, markberedning, återvätning, skogsbilväg, djur- och naturmotiv. Inga nya releasekrav, rättigheter, datakällor, klassificeringsbeslut eller produktionsförändringar genom detta dokument. Faktisk datakvalitet, källa/rättigheter, osäkerhet, klassificeringsvalidering och UX kräver separata grindar. Befintliga hektarbollar och navigationssymboler oförändrade.

## Kontroller och nästa steg

Node `node --test skogskoll/tests/fixtures/pm035-symbol-library-candidate.test.cjs` faktisk lokal 6/6 PASS med exakt referensblob (git hash-object verifierad). Kontrollerar sju etiketter, oförändrade referenser, dubbla skalor, kvadratiska celler, exakt björk/återanvänd gran, synlig osäkerhet och statiskt offline-dokument. Testet är strukturellt, inte renderings- eller WCAG-bevis. Ingen browser, provider, verkliga data, workflow eller ny kostnad.

Nästa: ägargranska de fem nya motiven i mobilstorlek (320/390 px), justera endast underkända motiv, testa begriplighet och kontrast innan separat integration. För V1/V2, därefter samlad symbolförteckning med datakontrakt. Central handover lämnas oförändrad i denna självständiga designkandidat: #2387 och flera historiska öppna PR:er ändrar samma fil. Efter merge av berört arbete, färsk preflight och append-only samordning av handover; detta dokument är lokal överlämning under tiden. Ingen auto-merge.
