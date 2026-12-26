# PM-035-V1-MAP-INTERACTION-015 – separat syntetiskt kartinteraktionsprov

Datum 2026-12-26. Bas `e672f92e9b04d924e5ff469c2a7056d75e60bb2c`. #2421 verifierad merged. Ägaren valde B som fortsatt designriktning för Start, inte som slutlig browser-/kundacceptans.

## Avgränsning

Separat offline HTML/SVG-fixture. Återanvänder pinade tidigare 12 fiktiva objekt A–L, nio V1-motiv och kartgeometri; inga nya symboler, inga verkliga geografiska uppgifter, inget kartbibliotek, ingen extern resurs, ingen produktintegration. Befintlig logotyp, symboler och produktionskod oförändrade. Översiktens sex markörer (grupper 4, 3, 2 samt tre singlar) har bibehållits. Gruppmarkör öppnar ett förstorat fiktivt utsnitt med samma projekterade geometri; inte geografisk skala eller verklig kartzoom. Fyra motivfilter (alla, avverkning, satellit, övriga); filtrerar illustrativ typ men inte källbevis. H som påhittad yta endast när synlig i översikten.

Direkt markörval och alternativ native-lista delar reducer. Objektets ID bibehålls vid filterbyte/utsnitt/ofullständig läsning; dold eller otillgänglig detalj visas inte och inget annat objekt väljs automatiskt. Ofullständig läsning skall inte tolkas som noll förändringar; ingen borttagning eller persistens genomförs. Gruppantal är inte källa eller bevis. Okänt trädslag får inte påstås från ett motiv. Källstatus separat och ingen kundvisningsrättighet verifierad.

## Verifiering

40 tidigare lokala indata verifierade mot basens Git-blob SHA. 12 nya Node-test och 95 tidigare PM-035 fixturetest, totalt 107/107 lokalt PASS. 832 modellerade kombinationer (416 per bredd), inklusive markörgränser/icke-överlagring, validentitet, avvisade åtgärder, artwork-paritet och test av den inbäddade HTML-lyssnaren i minimal fake DOM. Tio XML-parsade, rasterkontrollerade schematiska SVG-projektioner vid 320/390 px: översikt, detalj, valt, filtrerat och ofullständigt. Inga verkliga webbläsarskärmbilder; DejaVu Sans som lokal fallback (Source Sans 3 fortfarande ägarvald). I HTML är markörer transparenta native buttons, motivfilter native buttons; faktisk träffyta, fokus, scroll, touch, tangentbord, AT, browser och riktiga kartgester NOT_RUN. Vid smalare visningsyta kan nominell träffyta krympa. PD05–07/BV01–08 och PM025 evidence/rights fortsatt separata grindar. Ingen ny workflow, dispatch, extern data, kostnad, hosting eller release.

```sh
node --test skogskoll/tests/fixtures/pm035*.test.cjs
node skogskoll/tests/fixtures/pm035-v1-map-interaction.cjs 390 html > /tmp/pm035-map.html
node skogskoll/tests/fixtures/pm035-v1-map-interaction.cjs 390 selected > /tmp/pm035-map-selected.svg
```

## Nästa efter granskad merge

Separat V2-motivstudie, prioritera gallring/plockhuggning och kalavverkning; motiv är illustrativt, inte verifierad satellitklass. Inga V1-motiv ersätts. Följ upp faktisk browser-/mänsklig kvalificering, inklusive B:s nav/scroll och kartmarkörernas träffytor, innan eventuell kundintegration. Ingen ny driftaktivering eller liveåtkomst.


**Publiceringsavstämning:** ursprunglig kandidat `45120022bc105fe82b0b2d161c45131c6bfe2a3a` bevaras efter HOLD för #2423. #2423 verifierad merged, ny bas `ae63d18941d905d62d118ef2c5546facc34d0bb5`. Äldre bas `e672f92e9b04d924e5ff469c2a7056d75e60bb2c` till ny main: endast dokumentförändringar, 40 tidigare lokala inputblobbar matchar ny main; båda nya fixtureblobbarna exakt oförändrade, 107/107 lokala Node-test omkörda PASS. Append bevarar nya privat beta-beslut och tidigare Start-beslut; ingen privat repo-resurs, överföring eller aktivering. Källstatus/dataöversikt oförändrade. Komplett preflight 2026-12-26T17:22:02Z: 23 open, nio äldre handover-only REVIEW, inga aktiva HOLD; unik append, ägaren granskar, ingen auto-merge.
