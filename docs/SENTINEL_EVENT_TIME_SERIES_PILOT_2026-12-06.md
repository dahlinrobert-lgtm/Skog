# Sentinel-pilot: händelsebaserad tidsserie för planerad avverkning

**Datum:** 2026-12-06  
**Status:** Metodförslag för read-only pilot; inga rasterdata har hämtats och ingen produktionslogik har ändrats.

## Syfte

Mäta när en planerad föryngringsavverkning blir synlig i Sentinel-data, med ett separat nollläge före möjlig avverkningsstart och upprepade observationer efteråt. Piloten ska lära ut en empiriskt grundad observationsplan i stället för att anta att ett visst antal dagar alltid fungerar.

## Viktig källbegränsning: anmälan är inte ett planerat startdatum

Det använda Skogsstyrelsen-lagret GeodataportalVisaAvverkningsanmalan/MapServer/0 innehåller bland annat Inkomdatum, ArendeStatus, AvverkningsanmalanKlass och AnmaldHa. Den verifierade fältlistan innehåller inte något planerat avverkningsdatum.

Skogsstyrelsen anger att föryngringsavverkning normalt får påbörjas tidigast sex veckor efter att en komplett anmälan kommit in, och att datumet i myndighetens bekräftelse är det relevanta datumet. Undantag kan förekomma. Därför gäller:

- Inkomdatum + 42 dagar får endast användas som en **provisorisk tidigaste möjlig startdag** för urval och planering.
- Det får inte benämnas planerat avverkningsdatum eller faktiskt startdatum.
- Om bekräftelsedatum eller annan verifierad planerad startdag kan hämtas från en separat källa ska den lagras som en separat uppgift med egen källa och proveniens.
- Ärendestatus, ändringar, återtagna anmälningar och eventuella undantag måste beaktas innan en polygon går in i observationsschemat.

## Tidsmodell

Varje anmälningspolygon får en egen händelsetidslinje. Låt:
- t0 = verifierad möjlig/planerad startdag när sådan finns.
- t0_provisional = Inkomdatum + 42 dagar, endast när verifierad startdag saknas.
- B = referensperiod före t0.
- t_obs = faktisk satellitförvärvstid (acquired_at), inte katalogens publiceringstid.

### 1. Nollläge före start

Målet är att etablera ett eller helst flera användbara observationstillfällen före t0. För piloten föreslås ett initialt sökfönster från 14 dagar före till 1 dag före t0. Det är ett sökfönster, inte ett löfte om att en användbar bild finns varje dag.

- Sentinel-1 GRD är primär observationskälla för återkommande radarobservationer.
- Sentinel-2 L2A kompletterar när pixelbaserad moln-/skuggmaskning visar att polygonen faktiskt är observerbar.
- Scenens övergripande molnprocent är inte i sig ett godkännande/underkännande av polygonen.
- Om inga användbara observationer finns före t0 ska status vara baseline_unavailable; senare observationer får inte jämföras mot en påhittad baslinje.

Baslinjen ska spara scen-ID, collection, acquisition time, publiceringstid, processeringsbaseline, geometri-/maskversion och kvalitetsmått. Flera observationer kan behövas för att beskriva normal variation.

### 2. Uppföljning efter möjlig start

Börja med en enkel pilotplan som söker observationer i intervall runt dag +6, +12, +18, +24, +30 och +42. Dessa är **utvärderingspunkter**, inte krav på exakt satellitpassage eller fasta larmdatum. För varje punkt används tillgängliga faktiska förvärv inom ett dokumenterat toleransfönster. Saknad användbar observation redovisas som insufficient_observation, aldrig som no_change.

Spara både (1) kalenderdagar från t0 till första användbara observation med förändringssignal och (2) kalenderdagar från t0 till första bekräftade förändring enligt referensunderlag. Det skiljer faktisk förändringsfördröjning från satelliternas observations-/molnbegränsningar.

### 3. Empirisk kalibrering

Efter att ett tillräckligt antal referensfall har följts ska vi jämföra första Sentinel-1-signalen, första användbara Sentinel-2-bekräftelsen, första datum då båda stöder förändring, referensdatum från oberoende underlag, säsong, skogstyp, polygonstorlek och observationskvalitet.

Därefter kan uppföljningsintervallen ändras, exempelvis tätare i det tidsintervall där förändring oftast blir synlig och glesare där den sällan tillför ny information. Ingen ny formel eller intervalloptimering beslutas innan pilotdata visar detta.

## Referensdata för kalibrering

Skogsstyrelsens separata tjänst GeodataportalVisaUtfordavverkning innehåller bland annat Avvdatum, Arealha, KallaDatum, Forebild och Efterbild enligt den publicerade fältlistan.

Detta är en möjlig referenskälla, men fältens exakta semantik, datumprecision, uppdateringsfördröjning och relation till den ursprungliga anmälningspolygonen måste kontrolleras innan den används som facit. Bevara både anmälningspolygon och utförd-avverkning-observation separat. En matchning ska vara spatial och tidsmässigt motiverad; identitet får inte antas enbart från närhet.

## Klassificering och säkerhetsregler

Använd minst följande utfall per polygon och observationsfönster:
- baseline_available
- baseline_unavailable
- no_detected_change
- candidate_change
- corroborated_change
- insufficient_observation
- not_processed
- invalid_observation

no_detected_change får endast användas när en giltig och tillräckligt informativ observation faktiskt har analyserats. Moln, snö, saknad scen, API-fel, avbruten bearbetning eller otillräcklig pixelandel får aldrig ge ett negativt besked.

Första kompletta baslinjen får inte generera historiska larm. Ofullständiga körningar får inte ge falska frånvarobesked. Källobservationer och tidigare analysresultat bevaras append-only; nya algoritmversioner skapar nya resultat i stället för att skriva om historiken.

## Första pilotupplägg

1. Behåll de 20 geometriskt giltiga testpolygonerna som QA-underlag; de är inte automatiskt alla lämpliga för tidskalibrering.
2. Välj cirka fem polygoner med olika kommuner, storlekar och geometrier för den första detaljerade tidsserien.
3. Bekräfta först om Inkomdatum kan kopplas till bekräftelsedatum/ärendets giltiga startdag. Om inte, märk tidslinjen som provisorisk.
4. Inventera Sentinel-1 GRD och Sentinel-2 L2A read-only för baslinje- och uppföljningsfönster.
5. Undersök fält och datumsemantik i utförd-avverkning-lagret innan det används som referens.
6. Först därefter besluta om rasterutdrag och pixelanalys, med separat kostnads-/kvotbedömning.

## Avgränsning

Denna metodbeskrivning aktiverar inte rasterhämtning, Azure-write, schemalagd analys, produktionslarm eller kundvisning. Befintlig scripts/monitor.py är fortsatt en Gräsmyr-baserad katalogmonitor och ska inte ändras som en bieffekt av denna pilot.