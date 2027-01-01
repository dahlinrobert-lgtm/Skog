# PM-035 B15c.3a-R – sanerad metodgranskning och reviderad syntetisk ordningsmatris

Bas `7962d3da09b84fa95414af3cb44eaffda8ca9dbb`. [#2837](https://github.com/dahlinrobert-lgtm/Skog/pull/2837) verifierad mergad. Ägaren återlämnade en manuell konsultleverans för PM035-METHOD-REVIEW-003 och godkände sanerad disposition och separat syntetisk metodförbättring. Originalrapport, bakomliggande modelltext och beställning förblir privata. Slutligt utkast: 355 whitespace-separerade ord, fem observationsområden. Exakt High-variant, inputöverföring, total tid, kostnad och faktisk verktygsinaktivitet inte oberoende verifierade. Inget godkänt provider-settlement eller promotion; rådgivande innehåll bedömt av ChatGPT mot aktuell kod. Ingen ny konsultation.

## Oberoende disposition

| Område | Bedömning / åtgärd i detta steg |
|---|---|
| Ordning och inlärning | Bekräftad obalans i tidigare syntetiska planberäkning. Bevara gamla planen, förbättra gemensam positions-/storleks-/bakgrundstäckning. Samma deltagare i två faser kan fortfarande lära sig; inga kausala slutsatser om etiketteffekt. Separat jämförande studie senare om behövligt. |
| Frågor och kodning | Neutral inledning och följdfråga utan att ge svarsalternativ. Föreslå separat kodbok och två oberoende kodare före verklig studie. Ingen fri text insamlas av fixture; eventuell privat minimerad text kräver separat samtycke, lagring och gallring. |
| Trösklar | Oförändrade 13/16, 6/8 per storlek, max 2 oläsbara samt noll kritiska/osäkra etikettolkningar är endast föreslagna utvecklingssignaler. Inte acceptans, garanti om sällsynta fel eller bevis om bakgrundseffekt. |
| Saknade fall | Åtta föreslagna syntetiska scenariofrågor efter de två ursprungliga faserna, med separat granskarfacit: stående träd/yxa, händer, planerad/utförd avverkning, samråd/myndighetsärende, områdesgräns, naturvårdsbränning, satellitobservation och trädslag. Inga faktiska bildstimuli eller svar framtagna här. |
| Avbrott, urval, data | Faktisk rekrytering, stopp-/ersättningsregler, blind ersättning, samtycke/retention, kodning och tillgång till privata data kräver separat ägarbeslut. Ofullständig syntetisk tilldelning avvisas, saknad observation räknas inte som fel. Ingen faktisk studiedatabas eller ny datainsamling. |

## Kontrollerbar förbättring

[Ny separat planner](../skogskoll/tests/fixtures/pm035-b15b-symbols/recognition_plan_r.py) pinnad mot den exakta [gamla planen](../skogskoll/tests/fixtures/pm035-b15b-symbols/recognition_plan.py), som tillsammans med SVG, HTML, andra adaptrar och tester lämnas byteoförändrad. Fast kandidatordning funnen genom offline-sökning med bevarade tilldelningar till samma 16 syntetiska platser: 72 celler, 144 tilldelningar, varje cell två gånger, varje plats nio motiv. Samtliga 19 tidigare lokala käll-/dokumentblobbar verifierade mot aktuell main; de 40 tidigare testmetoderna återkörda.

| Mått | Ursprunglig | Reviderad |
|---|---:|---:|
| Storlekar position 1 (1×/2×) | 4/12 | 8/8 |
| Storlekar position 9 (1×/2×) | 13/3 | 8/8 |
| Täckta block/position/storlek/bakgrund-kombinationer av 144 | 68 | 144 |
| Max antal per sådan kombination | 8 | 1 |
| Motif/position täckning av 81 | 81 | 81 |
| Max antal per motiv/position | 2 | 3 |
| Motif/position med tre tilldelningar | 0 | 2 |
| Identisk cell vid samma position i båda block | 18 | 1 |

Ny ordningsmatris balanserar varje position exakt 8 små/8 stora och 4 per bakgrund totalt; inom varje block visas varje storleks-/bakgrundskombination exakt en gång vid varje position. Avvägning: två motiv/positionskombinationer förekommer tre gånger (tidigare max två), en cell har samma position i båda block. Ingen optimalitet, slumpmässig deltagarallokering, statistisk oberoende eller generell representativitet påstås. Sökverktyg behövs inte för reproducerbar körning av fasta tabellen. Denna kandidat kräver fortfarande metodbeslut före riktig studie.

[10 nya testmetoder](../skogskoll/tests/fixtures/pm035-b15b-symbols/test_recognition_plan_r.py) plus 40 tidigare = 50/50 PASS lokalt. Kör från fixturens katalog: `python -B -m unittest -v test_fixture.py test_acceptance_plan.py test_recognition_plan.py test_recognition_plan_r.py`. `python -B recognition_plan_r.py` ger den fasta föreslagna planen, 0 verkliga deltagare/observationer/browserkörningar. Ändrad historisk identitet, obalanserad ordning, felaktig revision, ofullständigt mockunderlag och extra fria textfält nekas. Syntetisk bedömning använder oförändrad kategorikodning och gränser; även perfekt mock ger release HOLD.

## Nästa grind

B15c.2:s faktiska browserfall fortfarande NOT_RUN, actual-host B2b.2b.5d HOLD. B15c.3b separat ägarbeslut om exakt protokoll, scenario-/bildunderlag, urval, kodbok, samtycke och förvaring; ingen empirisk testning här. B15c.4-M / PM035-CONTEXT-REVIEW-004 först efter kvalificerad faktisk presentation och separat klarerade PNG:er. B15d ägarbeslut före B16. PM-036 activation, beta och produktion oförändrade; [tidigare intake #2825](https://github.com/dahlinrobert-lgtm/Skog/issues/2825) oförändrat. Ingen ny grafisk design, workflow, provider eller åtkomst.
