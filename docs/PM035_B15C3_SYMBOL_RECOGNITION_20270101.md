# PM-035 B15c.3a – metodförslag för symboligenkänning

Status: **OFFLINE FÖRBEREDELSE / faktisk studie NOT_RUN / release HOLD**. Bas: `50eacafac787db6f5e57aa7e04ead883190b884e`. [#2835](https://github.com/dahlinrobert-lgtm/Skog/pull/2835) mergad. Föregående [acceptansmatris](PM035_B15C1_SYMBOL_ACCEPTANCE_20270101.md) och de nio redan klarerade SVG-filerna för isolerad GitHub-testfixture ändras inte. Samtycke till GitHub-publicering är inte mandat att rekrytera, köra en faktisk studie eller överföra bilder till tredje part.

## 1. Förslag: balanserat, litet formativt pilotprov

Använd B15c.1:s 72 stimulusceller: 9 motiv × 2 nominella storlekar × 4 presentationer. Föreslå 16 frivilliga vuxna deltagare i två block om åtta, efter separat ägarbeslut. Åtta platser räcker till en första utforskande genomgång, men då är varje cell bara representerad en gång och provet är inte komplett enligt 16-platsförslaget. Inga deltagare har rekryterats. Detta är inte ett representativt statistiskt underlag: även fullföljt pilotprov ger endast två observationer per kombination, 16 per motiv och åtta per motiv/storlek.

- Varje plats får alla nio motiv exakt en gång i den inledande oetiketterade fasen. Tilldelningen ger fyra/fem motiv per storlek och två/tre per bakgrund. Varje cell förekommer en gång per block, två gånger totalt. Motivens ordningspositioner förekommer en till två gånger var över de två blocken. Detta är en deterministisk balansering, inte ett fullrandomiserat eller kliniskt blindtest.
- Visa 36×24 respektive 72×48 CSS-px, kontrollera faktisk storlek och förutsättning att den godkända SVG:n inte har förändrats. Vit, ljus mark, vattenfärg respektive gråskalepresentation enligt B15c.1. Gråskala görs som en separat presentation av samma källa, inte som ny grafikfil. Ingen faktisk browser/enhetsvisning ingår här.
- Testledaren får inte visa motivnamn, version, AI-bedömning, rätt svar eller annan ledtråd under oetiketterad fas. Visa inte hela samlade symboltavlan i förväg. Låt deltagaren välja ”osäker” eller ”oläsbar”; ingen tvingad gissning. Ingen tidspress eller personbunden prestationsmätning.
- Genomför **alla nio oetiketterade** först. Först därefter visas de nio tilldelade motiven med etikett, fiktiv källstatus och där relevant separat exempelgeometri; undersök om tolkningen av status eller geometri fortfarande är felaktig. Ingen återgång för att korrigera oetiketterade svar. Samma storlek/bakgrund används i båda faserna.
- Fråga i fas 1: ”Vilken kategori eller typ av uppgift tror du att den här symbolen visar?” Testledaren klassar mot nio kategorier eller osäker, samt om motivet är läsbart. Ingen offentlig fri text. I fas 2: ”Vad säger texten och symbolen om vad som är känt? Betyder symbolen i sig ett beslut, bevis på en utförd åtgärd eller en exakt gräns?” Anpassa följdfrågan till motivet, utan att ge rätt svar. Klassificera trygg tolkning, kritisk feltolkning eller osäker.

## 2. Föreslagna beslutströsklar – ej ägarfastställda

| Mått | Förslag vid komplett 16-platsprov |
|---|---|
| Oetiketterad kategorisering | Minst 13 av 16 korrekta per motiv (81,25 % i detta lilla prov). |
| Liten/stor storlek | Minst 6 av 8 korrekta vid vardera storleken, så ett bra totalvärde inte döljer problem vid 1×. |
| Oläsbarhet | Högst 2 av 16 per motiv. |
| Kritisk feltolkning efter etikett/status | 0 per motiv. En kritisk feltolkning eller kvarvarande osäkerhet i fas 2 kräver separat genomgång, inte automatisk acceptans. |
| Inkomplett prov | HOLD; saknad/avbruten observation är inte ett felaktigt svar. Rapportera täckning och avvikelse innan eventuell ersättning/ny tilldelning. |

Rapportera per motiv: antal planerade/genomförda svar, korrekta per storlek, kategoriförväxlingsmatris, osäker/oläsbar, kritisk eller osäker tolkning efter etikett. Separera t.ex. samråd från myndighetsärende, A3/B1, D2 som aktiv brand, E2 som bekräftad förändring, H4 som verklig gräns och F2/G2 som händelse eller påstådd andel. Trösklarna är föreslagna utvecklingssignaler, inte juridisk, statistisk eller tillgänglighetsmässig acceptans. Med n=2 per cell finns inte stöd för säkra slutsatser om varje underlag/bakgrund. Undvik att generalisera från bekvämlighetsurval. Om en symbol ändras: ny exakt klarering och ny bedömning av påverkade fall, blanda inte versioner.

## 3. Dataminimering och tillstånd

Faktiskt genomförande kräver separat ägarbeslut om frivilligt deltagande, exakt testunderlag/presentation, antal, trösklar, testledare, hur information och samtycke dokumenteras, privat lagringsplats, åtkomst, retention och återkallelse. Ingen insamling av namn, e-post, konton, foton, ljud, plats, demografi eller verklig geodata inom denna plan. Slot-ID är inte en personidentitet; verklig fortsättning behöver separat säker hantering av samtycke och rätt att avbryta. Råobservationer ska inte till publikt GitHub eller till andra AI. Offentlig sanerad sammanfattning kräver separat klarering; små grupper och citat kan vara identifierande även utan namn. Inga utskick, rekryteringar eller verkliga formulär skapade här.

## 4. Offlineevidens och nästa grind

[Recognition planner](../skogskoll/tests/fixtures/pm035-b15b-symbols/recognition_plan.py) och [syntetiska tester](../skogskoll/tests/fixtures/pm035-b15b-symbols/test_recognition_plan.py) återanvänder den pinnade B15c.1-planen och kontrollerar dess 13 källor. Kör från fixturens katalog: `python -B -m unittest -v test_fixture.py test_acceptance_plan.py test_recognition_plan.py`; `python -B recognition_plan.py` ger den föreslagna tilldelningen, noll observationer. Syntetisk klassificerare avvisar verkliga resultat, okända eller dubbla tilldelningar, ofullständiga rader, extra personfält och omärkta resultat. Fullständiga syntetiska MOCK-resultat ger alltid actual-host/release HOLD; den är inte en faktisk studiedatabas, samtyckesfunktion eller attestationsmotor.

Före B15c.3b: ägaren tar ställning till exakt metod, 16 platser och föreslagna trösklar, separat granskning av faktiskt presentationsunderlag samt kvalificerad testvärd om browser används. B15c.2:s 30 browserfall kvar NOT_RUN, B2b.2b.5d actual-host HOLD kvar. Full tillgänglighet (inklusive assistiva tekniker), faktisk Source Sans 3 och rättighets-/särprägelbedömning kvar separat. Ingen beta- eller produktionsaktivering.
