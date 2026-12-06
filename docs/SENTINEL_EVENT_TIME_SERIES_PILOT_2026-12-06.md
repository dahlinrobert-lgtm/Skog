## 2026-12-07 – Sentinel: explorativ kontroll av bilddatum mot Avvdatum

På Gräsmyr-snapshoten matchar `Avvdatum` (tolkat som Europe/Stockholm-kalenderdatum) datumet i `Efterbild` i 516/517 `Bildanalys`-objekt och 149/151 `Förändringsanalys`-objekt där ett tydligt datum kunde extraheras. För 67 `Förändringsanalys`-objekt med datum i både `Forebild` och `Efterbild` ligger `Avvdatum` inom bilddatumintervallet. Datumextraktionen omfattade endast tydliga Sentinel-liknande ISO-/compact-datumformat; övriga bildnamn lämnades oparsade. Detta är en arbetshypotes, inte en bekräftad tidsregel. Bild-ID:n måste verifieras mot officiell scenmetadata innan intervallen används. Se `docs/SENTINEL_REFERENCE_DATA_AUDIT_2026-12-07.md`.

## 2026-12-07 – Verifierad fältsemantik och begränsningar i utförd-avverkning-referensen

Skogsstyrelsens produktbeskrivning definierar `Arendear` som registreringsår för anmälan/ansökan och `Avvdatum` som datum för avverkning. `KallaDatum` anger datumets ursprung; `Uppgift saknas` innebär vanligen att Skogsstyrelsens personal registrerat datumet. `Forebild`/`Efterbild` är gammal respektive ny bild i skillnadsanalysen. Skillnaden mellan `Arendear` och `Avvdatum` är därför inte i sig ett datakvalitetsfel.

Referenslagret är baserat på satellitbilders skillnadsanalys. Före 2022 detekterades drygt hälften automatiskt och resterande granskades manuellt; från 2022 är detekteringen helt automatisk och har enligt Skogsstyrelsen större osäkerhet. Vintertid uppdateras inte lagret eftersom nya satellitbilder inte hämtas. Oanmälda avverkningar och avverkningar under 0,5 ha visas inte. Skogsstyrelsen varnar för felaktiga detektioner, särskilt i lövdominerad skog, och anger att produkten är vägledande snarare än direkt lämplig för statistik/utvärdering.

För Sentinel-kalibrering används därför `Avvdatum` som rapporterat källdatum med `KallaDatum` som proveniens, inte som exakt starttid eller tidpunkt för första synliga förändring. `Forebild`/`Efterbild` ska bevaras, men deras datumkodning och relation till `Avvdatum` måste verifieras separat. Källa: Skogsstyrelsens *Utförda avverkningar – produktbeskrivning* (2026-01-13), s. 2–3.

## 2026-12-07 – Preliminär kontroll av utförd-avverkning-fält

Den befintliga Gräsmyr-snapshoten `data/completed_latest.json` (2026-12-02, 1 631 objekt inom 10 km) har analyserats deskriptivt. `Avvdatum` finns för alla objekt som epoch-millisekunder. `KallaDatum` förekommer som Förändringsanalys (1 048), Bildanalys (517), Uppgift saknas (64), SKS annan uppgift (1) och Extern uppgift (1). `Forebild`/`Efterbild` är ifyllda för 1 621 objekt vardera.

Året i `Avvdatum` skiljer sig från `Arendear` för 1 380 av 1 631 objekt (84,61 %). Detta är inte i sig ett datakvalitetsfel: `Arendear` är registreringsår för anmälan/ansökan och `Avvdatum` är källans rapporterade datum för avverkning. Fälten får inte användas som ersättning för varandra. Datumprecision/tidszon, exakt relation till första synliga förändring och bildreferensernas datumkodning behöver fortfarande verifieras. Se `docs/SENTINEL_REFERENCE_DATA_AUDIT_2026-12-07.md`.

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


## Långsiktig arkitekturprincip: historisk kalibrering följd av löpande bevakning

Sentinel-arbetet ska delas i två tydligt åtskilda faser:

1. **Historisk kalibrering.** Bearbeta det tidsmässiga glappet mellan planerade avverkningsanmälningar och registrerade utförda avverkningar så långt referensunderlaget medger. Använd historiska Sentinel-observationer och utförda-avverkning-lagret för att undersöka när förändring blir synlig. Osäkra datum, ofullständiga referenser och osäkra polygonmatchningar ska märkas som sådana; de får inte omvandlas till säkra facit.
2. **Löpande framåtblickande bevakning.** När historikens täckning och begränsningar är tillräckligt kartlagda ska varje ny användbar Sentinel-observation jämföras med aktuella planerade avverkningspolygoner och deras etablerade referensläge. Bevakningen ska följa nya observationer, inte anta ett fast avverkningsdatum eller ett universellt intervall.

### Bias- och proveniensregler

- En planerad anmälan är en prioriteringssignal för bevakning, inte bevis på att avverkning kommer att ske eller har skett.
- Använd verifierade datum när de finns. Inkomdatum + 42 dagar är fortsatt endast ett provisoriskt tidsankare och får inte etiketteras som planerat/faktiskt startdatum.
- Faktisk satellitförvärvstid (acquired_at) styr tidsjämförelsen. Katalogens publiceringstid och tidpunkten då data blev tillgängliga ska bevaras separat.
- För att undvika efterklokhetsbias ska varje bedömning kunna rekonstrueras utifrån den information som faktiskt var känd vid analystillfället: anmälningsversion/status, satellitobservation och tillgänglighetstid, referensdataversion/tillgänglighetstid, algoritmversion samt geometri-/maskversion.
- Senare utförd-avverkning-uppgifter får användas för efterhandsvalidering och kalibrering, men får inte skrivas bakåt som om de varit kända vid en tidigare operativ bedömning.
- Bevara originalobservationer och tidigare analysresultat append-only. Nya algoritmversioner skapar nya resultat.
- Saknad eller otillräcklig observation är insufficient_observation, inte no_detected_change. Första kompletta baslinjen får inte generera historiska larm.

Detta är ett mål- och metodbeslut för fortsatt utveckling. Det aktiverar inte rasterhämtning, Azure-write, schemalagd analys, produktionslarm eller kundvisning.

### Övergångskriterium

Övergång från historisk kalibrering till löpande bevakning ska ske först när vi har dokumenterat hur stort historiskt tidsglapp som återstår, vilka delar som saknar tillförlitliga referenser och hur dessa osäkerheter påverkar utvärderingen. Fullständig historisk täckning krävs inte om begränsningarna är tydligt avgränsade och den operativa bevakningen startar med en ren, versionsmärkt baslinje.


## Avgränsning

Denna metodbeskrivning aktiverar inte rasterhämtning, Azure-write, schemalagd analys, produktionslarm eller kundvisning. Befintlig scripts/monitor.py är fortsatt en Gräsmyr-baserad katalogmonitor och ska inte ändras som en bieffekt av denna pilot.