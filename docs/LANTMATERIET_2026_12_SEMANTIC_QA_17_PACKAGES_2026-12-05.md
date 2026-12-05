# Lantmäteriet Fastighetsindelning 2026.12 – semantisk QA av 17 kommunpaket

**Kontrolldatum:** 2026-12-05  
**Underlag:** Lantmäteriets detaljerade produktdokumentation för Fastighetsindelning 2026.12, uppladdad i projektkonversationen, samt samma 17 kommunpaket som i den geometriska QA-rapporten.  
**Kommunpaket:** 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326, 2380.  
**Metod:** Read-only. GeoPackage lästes med pyogrio/GDAL; polygonöverlapp beräknades med Shapely 2.1.2 och STRtree. Tröskel för positiv skärningsarea: >0,01 m², samma analysparameter som tidigare rapport. Inga källfiler ändrades.

## 1. Viktiga regler från den uppladdade 2026.12-dokumentationen

### 1.1 Ytskiktet är inte en homogen fastighetsparcellering

Lantmäteriet beskriver `registerenhetsomradesyta` som ett ytskikt med fastigheter och samfälligheter. Ytbildningen sker från gränser och identitetspunkter i grunddatalagret, per kommun, och Lantmäteriet uppger att heltäckande ytor skapas samt att geometrisk kvalitet och överensstämmelse med fastighetsregistret kontrolleras.

Samma lager innehåller flera skilda objekttyper:
- fastighetsområde och samfällighetsområde
- outrett fastighetsområde och outrett samfällighetsområde
- järnvägsområde och sämjedelad fastighet
- fiskelott och fiskesamfällighet
- ospecificerat område
- fastighetsutrymme, samfällighetsutrymme och ägarlägenhet

Det innebär att en enkel regel som ”polygoner i samma lager får inte överlappa” är felaktig som generell QA-regel. Överlapp måste först delas upp efter objekttyp och innebörd.

### 1.2 Fiskerättsobjekt är inte samma sak som markägandets arealobjekt

Dokumentationen beskriver:
- `fiskelott`: äganderätten till fisket är skild från äganderätten till vattnet.
- `fiskesamfällighet`: området där fisket är samfällt.

Dessa objekttyper representerar andra rättigheter än den vanliga mark-/samfällighetsytan. Deras skärning med fastighetsområden eller outredda områden får därför inte automatiskt tolkas som dubbelredovisad mark, felaktig geometri eller dubblett. De ska behållas som separata registerrepresentationer.

### 1.3 3D-objekt kräver en separat planimetri- och höjdtolkning

Dokumentationen anger att `fastighetsutrymme`, `samfällighetsutrymme` och `ägarlägenhet` är tredimensionella fastighetsobjekt. GeoPackage-lagret i dessa paket är ändå ett polygonlager. En 2D-skärning visar därför inte i sig om volymerna överlappar i höjdled eller om två objekt har samma 3D-utbredning. Dokumentationen som tillhandahölls beskriver inte tillräckligt detaljerat hur den vertikala dimensionen kodas i just denna polygonrepresentation.

Konsekvens: 2D-överlapp som involverar dessa tre objekttyper ska klassas separat och får inte användas som bevis för en 3D-konflikt eller som grund för deduplicering.

### 1.4 Övriga betydelsefulla produktregler

- `registerenhetsomradeslinje` innehåller schablonmässigt mittlinjeredovisade samfälligheter och fiske. Lantmäteriet säger uttryckligen att de fullständiga gränserna saknas. Lagret får inte användas för att polygonisera fullständiga områden eller som ett slutet gränsnät.
- `registerenhetsomradesgrans` innehåller hierarkiskt kodade begränsningslinjer. Fastighetsstrand används bland annat för att skapa en sluten figur när gräns mot vatten är oklar eller saknas. Lagret innehåller även `fiskeområdesgräns` och `gräns för utrymme`.
- Dokumentationen anger att redovisade gränser inte har rättsverkan. Geometrin är kart-/registerinformation, inte juridiskt bindande gränsbevis.
- Leverans per kommun tar inte med områden som ligger i en annan kommun (kommunenklaver). En nationell mosaik måste därför omfatta alla relevanta kommunpaket. En lucka i en enskild kommuns paket får inte automatiskt tolkas som nationellt bortfall.
- `outrettomradesinformation.omradesreferens` refererar till `registerenhetsomradesyta.objektidentitet`. Det är en relationsnyckel inom leveransens sammanhang och ska bevaras vid import. `objektidentitet` är en intern identitet i tillhandahållandelagret; använd den inte ensam som permanent identitet över omladdningar. `registerenhetsreferens` anges som globalt unik UUID för registerenheten, men flera arealobjekt kan ändå behöva särskiljas inom samma registerenhet.
- Gränspunkters unika beteckning byggs av kommunkod, område, typ och löpnummer. Bevara både originalfält och intern objektidentitet; konstruera inte en ersättningsnyckel utan att behålla komponenterna.

## 2. Omräknad objekttypanalys av 7 501 polygonöverlapp

I de 17 paketen finns 304 095 objekt i `registerenhetsomradesyta`. Analysen hittade 7 501 polygonpar med skärningsarea >0,01 m². De fördelar sig på följande 25 objekttypkombinationer:

| Objekttyp A | Objekttyp B | Antal par |
|---|---|---:|
| fastighetsområde | fiskesamfällighet | 4 497 |
| fiskesamfällighet | outrett fastighetsområde | 794 |
| fastighetsområde | fastighetsutrymme | 669 |
| fiskesamfällighet | samfällighetsområde | 345 |
| fastighetsutrymme | ägarlägenhet | 317 |
| ägarlägenhet | ägarlägenhet | 214 |
| fastighetsutrymme | fastighetsutrymme | 145 |
| samfällighetsutrymme | ägarlägenhet | 124 |
| fastighetsområde | fiskelott | 86 |
| fastighetsområde | ägarlägenhet | 71 |
| samfällighetsområde | ägarlägenhet | 63 |
| fiskelott | outrett fastighetsområde | 38 |
| fastighetsutrymme | samfällighetsutrymme | 36 |
| fiskesamfällighet | outrett samfällighetsområde | 35 |
| fastighetsområde | samfällighetsutrymme | 13 |
| fastighetsområde | fastighetsområde | 11 |
| fastighetsutrymme | samfällighetsområde | 10 |
| fastighetsområde | samfällighetsområde | 8 |
| fiskesamfällighet | fiskesamfällighet | 7 |
| fiskelott | samfällighetsområde | 6 |
| fiskesamfällighet | sämjedelad fastighet | 4 |
| fiskelott | fiskesamfällighet | 3 |
| samfällighetsutrymme | samfällighetsutrymme | 3 |
| fiskelott | fiskelott | 1 |
| fiskelott | outrett samfällighetsområde | 1 |
| **Totalt** | | **7 501** |

### 2.1 Semantiska granskningsgrupper

- **5 817 par involverar fiskelott eller fiskesamfällighet.** Produktbeskrivningen visar att dessa avser fiskerätt/fiskesamfällt fiske, inte enbart markägandets areal. De är därför semantiskt förklarliga som separata rättighetsrepresentationer, men varje enskilt par är inte därmed formellt godkänt av Lantmäteriet.
- **1 665 par involverar minst en 3D-objekttyp** (`fastighetsutrymme`, `samfällighetsutrymme`, `ägarlägenhet`). Planimetrisk skärning kan inte avgöra höjdrelation eller 3D-konflikt. Dessa ska särredovisas.
- **19 par återstår mellan konventionella 2D-arealtyper utan fiskerätts- eller 3D-objekt:** 11 fastighetsområde–fastighetsområde och 8 fastighetsområde–samfällighetsområde. Dessa är prioriterade granskningsfall; ingen av dem har här klassats som fel.
- 381 av 7 501 par har samma objekttyp. Fördelningen är 214 ägarlägenhet–ägarlägenhet, 145 fastighetsutrymme–fastighetsutrymme, 11 fastighetsområde–fastighetsområde, 7 fiskesamfällighet–fiskesamfällighet, 3 samfällighetsutrymme–samfällighetsutrymme och 1 fiskelott–fiskelott.

Grupperna är en QA-prioritering utifrån produktbeskrivningen, inte en juridisk acceptansbedömning.

## 3. Geometriskt lika polygoner – korrigerad redovisning

En förnyad beräkning på de uppladdade 17 paketen skiljer mellan lika geometri inom samma objekttyp och lika geometri mellan olika objekttyper:

- **24 par med topologiskt lika geometri inom samma objekttyp:** 23 ägarlägenhet–ägarlägenhet och 1 fastighetsutrymme–fastighetsutrymme.
- **13 ytterligare par med topologiskt lika geometri mellan olika objekttyper:** 11 fiskesamfällighet–outrett fastighetsområde och 2 fiskesamfällighet–samfällighetsområde.
- **Totalt 37 par** hade topologiskt lika geometri i denna omräkning.

Det tidigare QA-dokumentets 24-parsnotering avsåg lika geometri inom samma objekttyp och var inte en redovisning av alla lika-geometri-par oavsett objekttyp. Denna rapport kompletterar och preciserar därför resultatet; den ändrar inte slutsatsen att geometri ensam inte får användas för deduplicering.

För de 24 lika-geometri-paren inom samma objekttyp har objekten olika `objektidentitet`. 350 av 381 överlappande par med samma objekttyp har olika eller saknad `registerenhetsreferens`; 31 par har samma `registerenhetsreferens`. Inte heller samma registerenhetsreferens är tillräckligt för att slå ihop flera arealobjekt.

## 4. Relationstest för outredda områden

Lantmäteriets dokumentation anger att `outrettomradesinformation.omradesreferens` kopplas till `registerenhetsomradesyta.objektidentitet`. Read-only kontroll av samtliga 17 GeoPackage-filer gav:

| Kontroll | Resultat |
|---|---:|
| Rader i `outrettomradesinformation` | 5 266 |
| Null i `omradesreferens` | 0 |
| Dubblerade `omradesreferens` | 0 |
| Referenser utan matchande `objektidentitet` | 0 |
| Dubblerade `objektidentitet` i ytskiktet | 0 |
| `ospecificerat område` i de 17 ytskikten | 0 |

Tabellens `typ`-värden var:
- outrett område: 3 281
- samfällt område: 1 865
- d-område: 114
- allmänt vatten: 6

Alla 5 266 relationer hade en matchande yta i samma GeoPackage. Detta verifierar intern referensintegritet för urvalet, inte stabilitet mellan produktversioner eller kommunpaket.

## 5. Konsekvenser för nationell datamodell och QA

1. Bevara samtliga ursprungliga lager separat. Skapa inte en enda sammanslagen polygonmängd som blandar markområden, fiskerätt, 3D-objekt och outredda ytor.
2. Lägg till `objekttyp` som obligatorisk dimension i QA-resultat och kund-/analysmodeller. Överlapp ska rapporteras per objekttypkombination.
3. Bygg separata QA-regler:
   - fiskelott/fiskesamfällighet: rättighetsrepresentation, inte vanlig parcel-topologi
   - 3D-objekt: planimetrisk överlapp får inte tolkas som höjdkonflikt
   - konventionella 2D-arealtyper: kontrollera registerreferens, etikett, objekttyp, ändringstid och lokal geometri innan klassning
   - ospecificerat område: flagga för manuell granskning om det förekommer
   - outredda områden: bevara kopplingen via `omradesreferens` till `objektidentitet` inom samma leverans/snapshot
4. Använd inte `registerenhetsomradeslinje` för att skapa fullständiga polygoner; det är ett lager med schablonmässiga mittlinjer där fullständiga gränser saknas.
5. Bygg nationell täckning först när alla kommunpaket i aktuell release är verifierade. Kommunpaketets geografi är inte nödvändigtvis samma sak som kommunens administrativa omslutningsyta på grund av kommunenklaver.
6. Bevara både `registerenhetsreferens` och `objektidentitet`. Använd registerreferensen som registerenhetsrelation när den finns, men behåll separat feature-/områdesidentitet och snapshotkontext.
7. Behandla kartredovisade gränser som icke-juridiskt bindande. Skogsspan får inte presentera dem som juridiskt fastställda gränsbevis.

## 6. Begränsningar och nästa steg

- Resultaten gäller 17 av 290 kommunpaket, inte hela landet.
- Skärningströskeln 0,01 m² är en analysparameter och inte en tolerans som Lantmäteriet har angett.
- Produktdokumentationen förklarar objekttypernas innebörd men fastställer inte en generell regel som godkänner varje överlapp mellan två specifika objekttyper.
- Den tillhandahållna dokumentationen beskriver inte den fullständiga 3D-geometrimodellen eller höjd-/volymattributen.
- Ingen kontroll av alla 136 möjliga paketpar, nationell glappanalys eller juridisk gränsriktighet har genomförts.
- Ingen geometri har reparerats, unionerats, förenklats eller deduplicerats. Ingen import, Azure-write, databaspublicering eller kundvisning har ändrats.

**Nästa arbetssteg:** skapa en reproducerbar, read-only QA-körning för samtliga 290 paket med separata rapporter för (a) konventionella 2D-arealtyper, (b) fiskerättsobjekt, (c) 3D-objekt, (d) outredda områden och (e) gräns-/punktlager. Kör först på en begränsad fullständig batch och validera resultat och resursbehov innan nationell körning.
