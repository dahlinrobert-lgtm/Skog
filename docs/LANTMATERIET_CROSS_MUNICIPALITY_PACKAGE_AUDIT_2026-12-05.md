# Lantmäteriet 2026.12 – grannkommunkoder och paketöverlapp i 12 kommunpaket

**Kontrolldatum:** 2026-12-05  
**Underlag:** de tolv verifierade ZIP-paketen i `validation-sample`: 0114, 0187, 0480, 0584, 1284, 1421, 1473, 1480, 2080, 2380, 2580 och 2582.  
**Källkod:** aktuell `main`-version av GeoPackage-/geometri-QA-modulerna lästes via GitHub. Denna kompletterande kontroll kördes som egna read-only SQL-/geometrifrågor mot de befintliga ZIP-filerna.  
**Syfte:** utreda om kommunkoder som avviker från paketets kommunkod är fel, gränsobjekt, paketöverlapp eller något annat.  
**Avgränsning:** ingen auktoritativ kommungränsgeometri eller skriftlig Lantmäteriet-regel för just dessa rader har använts. Resultatet fastställer därför inte att något objekt är felaktigt eller utgör en kommunenklav.

## 1. Sammanfattning

- **25 rader** med kommunkod skild från ZIP-paketets kommunkod hittades i **7 av 12 paket**.
- Raderna fördelas på tio främmande kommunkoder: 0461, 0488, 0586, 1472, 2029, 2082, 2326, 2514, 2580 och 2581.
- Fem främmande polygonobjekt i `registerenhetsomradesyta` har en `traktyta` i samma paket med exakt topologiskt lika geometri: två i 0480, ett i 1473, ett i 2080 (kod 2082) och ett i 2580.
- Ett ytterligare främmande polygonobjekt i 2080 (kod 2029) saknar motsvarande `traktyta` med samma kod i paketet.
- I 2582 finns två `traktyta`-rader med kommunkod 2580 vars `objektidentitet` också förekommer i paket 2580. Geometrierna är dock **inte lika och skär inte varandra**. Identitetslikhet mellan paket får alltså inte användas som bevis för identisk geometri eller som automatisk dedupliceringsgrund.
- I 2582 finns fyra punktobjekt med kommunkod 2580. Ingen har samma `objektidentitet` i paket 2580. Två `registerenhetsreferens` förekommer även i 2580, men där avser de andra objekt/etiketter och geometrierna ligger cirka 20 km från punkterna. Registerenhetsreferensen ensam är inte en feature- eller geometri-dedupliceringsnyckel.
- De fem främmande outrett-informationsraderna i 2380, 2580 och 2582 har alla en korrekt lokal koppling till polygon via `registerenhetsomradesytaid` och `omradesreferens = objektidentitet`. Den länkade polygonen har null i `kommunkod` och `registerenhetsreferens`, vilket är förenligt med den särskilda outrett-relationen och ska inte behandlas som en orphan.
- `registerenhetsomradesgrans` har inget `kommunkod`-fält i dessa GeoPackage och omfattas därför inte av denna attributkontroll.

**Slutsats:** nuvarande evidens stöder inte en strikt regel som underkänner ett kommunpaket när en rad har en annan kommunkod. Koderna ska bevaras och rapporteras. Paketmedlemskap, objektets kommunkod och identitet/geometri måste hållas isär tills Lantmäteriets leveranssemantik har bekräftats.

## 2. Rader per paket och lager

| Paket | Lager | Främmande kommunkod | Antal |
|---|---|---:|---:|
| 0480 | registerenhetsomradesyta | 0461 | 1 |
| 0480 | registerenhetsomradesyta | 0488 | 1 |
| 0480 | traktyta | 0461 | 1 |
| 0480 | traktyta | 0488 | 1 |
| 0584 | registerenhetsomradeslinje | 0586 | 1 |
| 1473 | registerenhetsomradesyta | 1472 | 1 |
| 1473 | traktyta | 1472 | 1 |
| 2080 | registerenhetsomradesyta | 2029 | 1 |
| 2080 | registerenhetsomradesyta | 2082 | 1 |
| 2080 | traktyta | 2082 | 1 |
| 2380 | traktyta | 2326 | 1 |
| 2380 | outrettomradesinformation | 2326 | 1 |
| 2580 | registerenhetsomradesyta | 2581 | 1 |
| 2580 | traktyta | 2514 | 1 |
| 2580 | traktyta | 2581 | 1 |
| 2580 | outrettomradesinformation | 2514 | 1 |
| 2582 | registerenhetsomradespunkt | 2580 | 4 |
| 2582 | traktyta | 2580 | 2 |
| 2582 | outrettomradesinformation | 2580 | 3 |
| **Totalt** | | | **25** |

Övriga fem paket i urvalet (0114, 0187, 1284, 1421 och 1480) hade inga rader med avvikande, icke-null kommunkod i de kontrollerade lagren.

## 3. Geometrisk och relationell uppföljning

### 3.1 Polygon och trakt med exakt samma geometri

Följande fem polygonobjekt har en `traktyta` med samma geometri (`Shapely.equals = true`, Hausdorff-avstånd 0):

| Paket | Kommunkod | Polygon-FID | Traktyta-FID |
|---|---:|---:|---:|
| 0480 | 0461 | 36013998 | 36000187 |
| 0480 | 0488 | 36000079 | 36000948 |
| 1473 | 1472 | 163003477 | 163000021 |
| 2080 | 2082 | 230019677 | 230000681 |
| 2580 | 2581 | 285007981 | 285000441 |

Detta visar en intern geometrisk motsvarighet mellan polygon och trakt i samma leverans. Det visar **inte** om geometrin ska ingå i paketets nationella täckning eller hur den ska mosaikeras mot grannpaketet.

### 3.2 Delad objektidentitet mellan 2580 och 2582

Två `traktyta`-identiteter förekommer i båda paketen:

| Objektidentitet | FID i 2582 | FID i 2580 | Etikett | Geometri i 2582 | Geometri i 2580 |
|---|---:|---:|---|---:|---:|
| 22ee2395-e360-e90b-4953-43bb05e05944 | 287000198 | 285000679 | LÅNGNÄS | 25 391,23 m² | 17 495 194,99 m² |
| 2c8a4829-6801-140a-2260-f6af18317cd2 | 287000209 | 285000686 | PERSÖN | 7 031,14 m² | 47 373 348,17 m² |

För båda paren är geometrierna olika och skärningsarean är 0 m². Det är därför inte två identiska geometrier som kan slås ihop. Att samma interna identitet förekommer i två kommunpaket med olika geometri behöver förklaras av Lantmäteriets paket-/objektmodell innan identiteten kan användas globalt över paket.

### 3.3 Punktobjekt i 2582 med kommunkod 2580

Fyra rader i `registerenhetsomradespunkt` har kommunkod 2580 och kommunnamn LULEÅ. De har fyra separata `objektidentitet`. Ingen av dessa identiteter finns i samma lager i paket 2580.

Två av radernas `registerenhetsreferens` förekommer också i 2580, men där matchar referenserna andra objekt och andra etiketter. De jämförda punkt-/objektgeometrierna ligger cirka 20,2 km respektive 20,2 km från varandra. Detta bekräftar att `registerenhetsreferens` inte får användas ensam för att slå ihop features eller geometrier.

### 3.4 Outrett-information

Fem främmande rader i `outrettomradesinformation` hittades:
- 2380: en rad med kod 2326, länkad till polygon-FID 260022094.
- 2580: en rad med kod 2514, länkad till polygon-FID 285030582.
- 2582: tre rader med kod 2580, länkade till polygon-FID 287015729, 287015930 och 287015931.

I samtliga fem fall är `omradesreferens` lika med den länkade polygonens `objektidentitet`. De länkade polygonerna har null i `kommunkod` och `registerenhetsreferens`. Den explicita relationen är intakt i respektive GeoPackage; den främmande kommunkoden i informationsraden är inte en orphan-referens.

## 4. Tolkning mot produktdokumentationen

Den uppladdade produktdokumentationen för 2026.12 anger att kommunleveransen inte tar med områden som ligger i en annan kommun (kommunenklaver) och att en nationell mosaik därför måste omfatta relevanta kommunpaket. Den regeln gör det särskilt viktigt att skilja mellan:
- paketets kommunkod,
- attributfältet `kommunkod` på enskilda objekt,
- objektets faktiska geografiska utbredning,
- eventuell upprepning eller delning av objekt mellan paket.

Den nu genomförda kontrollen saknar auktoritativ kommungränsgeometri och fastställer inte om något av de observerade objekten är en kommunenklav, ett gränsobjekt, en medveten överlappande leverans eller en annan produktregel. Den kan därför inte användas för att bekräfta eller motsäga dokumentationens regel.

## 5. Konsekvenser för validering och nationell datamodell

1. Inför **inte** `kommunkod == paketkod` som ett hårt valideringskrav.
2. Spara alltid källpaketets kommunkod separat från varje objekts `kommunkod`.
3. Bevara samtliga features och originalattribut. Ingen deduplicering eller geometriunion ska ske på basis av kommunkod, `objektidentitet` eller `registerenhetsreferens` ensam.
4. Använd en versions- och paketkontext i intern featureproveniens, exempelvis produktversion + källpaket + lager + `objektidentitet`. Utvärdera global identitetsmodell först efter jämförelse mellan grannpaketen.
5. Outrett-information ska kopplas via `omradesreferens` till `objektidentitet` inom samma leverans, och relationen ska bevaras.
6. Nationell mosaik-/täcktäckningskontroll ska göras först när relevanta grannpaket finns tillgängliga och med en separat auktoritativ gränsreferens. Ett tomt område i ett enskilt paket är inte bevis på nationellt bortfall.

## 6. Begränsningar och nästa steg

- Endast 12 av 290 paket ingick; kontrollen är inte nationell.
- Grannpaketen 0461, 0488, 0586, 1472, 2029, 2082, 2326, 2514 och 2581 ingick inte i denna tolvpaketsuppsättning. De behövs för jämförelse mot samtliga främmande koder.
- Ingen auktoritativ kommungränsgeometri, nationell kantmatchning eller juridisk gränskontroll användes.
- Lantmäteriets dokumentation förklarar kommunenklaver på övergripande nivå men den exakta regeln för de här attributraderna och den delade `objektidentiteten` är inte fastställd.
- Ingen källdata eller geometri ändrades. Ingen reparation, union, förenkling, deduplicering, import, Azure-write, databaspublicering, gallring, retention eller kundvisning utfördes.

**Nästa steg:** komplettera urvalet med de nio grannpaketen ovan och kör samma read-only jämförelse av kommunkod, objektidentitet, registerenhetsreferens och geometri. Ta därefter fram en konkret fråga till Lantmäteriet om paketurval, kommunenklaver och identitetssemantik innan nationell deduplicering eller mosaikering utformas.
