# Lantmäteriet – geometrisk kvalitetsanalys av 17 kommunpaket (2026-12-05)

## Syfte och avgränsning

Read-only fortsättning på identitetsanalysen i `LANTMATERIET_17_PACKAGE_IDENTITY_ANALYSIS_2026-12-05.md`. Kontrollen omfattar geometrisk giltighet, tomma/geometritypavvikande objekt, linjernas enkelhet samt polygonöverlapp inom och mellan utvalda kommunpaket.

Analysen ändrar inte källpaketen. Ingen deduplicering, geometri-reparation, union, import, Azure-write, databaspublicering, gallring eller kundvisning har genomförts.

## Underlag och metod

- 17 kommunpaket: 0114, 0187, 0461, 0480, 0488, 0584, 0586, 1284, 1421, 1472, 1473, 1480, 2029, 2080, 2082, 2326 och 2380.
- Samma två uppladdade samlingsarkiv som i 17-paketrapporten användes. Inre ZIP- och GPKG-filer öppnades read-only.
- Källschema: `data/lantmateriet/fastighetsindelning_schema_v1.json`, Git blob SHA-1 `84493dd2fa2054d99127de858975b0c6719b4aea`. Sex spatiala lager i EPSG:3006.
- GeoPackage-geometrier avkodades från GPKG-header till WKB och kontrollerades med Shapely 2.1.2. Kontroller: geometriavkodning, typ, tomhet och OGC/GEOS `is_valid`. För linjelager kontrollerades även `is_simple`.
- Polygonöverlapp beräknades med spatialt index (STRtree). En positiv överlapp redovisas när skärningsarean överstiger 0,01 m². Tröskeln är en analysparameter, inte en gräns eller acceptansregel från Lantmäteriet.
- Mellan paket jämfördes de åtta paketpar som identitetsanalysen pekade ut genom gemensamma objektidentiteter eller registerenhetsreferenser. Det är inte en fullständig jämförelse av samtliga 136 paketpar.

## Officiell produktkontext verifierad 2026-12-05

Lantmäteriets produktnyhet anger att version 2026.12 släpptes i produktionsmiljön den 1 december 2026, levereras kommunindelat i SWEREF 99 TM och uppdateras dagligen. Den nya versionen omfattar även 3D-objekttyperna ägarlägenhet, fastighetsutrymme, samfällighetsutrymme och gräns för utrymme ([Lantmäteriet, 28 september 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/ny-version-av-fastighetsindelning-nedladdning-vektor-finns-nu-tillganglig/)).

Lantmäteriets ändringsinformation för version 2025.02 beskriver att `objektidentitet` är en intern identitet i tillhandahållandelagret och kan bytas vid databasomladdning, medan `registerenhetsreferens` är UUID för registerenheten och inte ändras vid den beskrivna migreringen ([Lantmäteriet, 4 september 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/mindre-forandringar-i-produkten-fastighetsindelning-nedladdning-vektor/)). Detta stöder att bevara båda fälten men inte använda `objektidentitet` ensam som långsiktig registerenhetsnyckel.

Den detaljerade Geotorget-dokumentationen för 2026.12 kunde inte läsas i denna kontroll eftersom dokumentationsvyn kräver JavaScript/inloggad vy. Äldre dokumentation för 2025.02/2021.10 är inte använd som normerande semantik för de nya 2026.12-lagren. Därför klassas överlapp i denna rapport fortsatt som granskningssignaler, inte som fel eller tillåtna relationer. Fastighetsindelningens geometrier ska inte behandlas som juridiskt bindande gränsbevis; Lantmäteriet anger detta även i produktdokumentationen för 2025.02 ([Geotorget 2025.02](https://geotorget.lantmateriet.se/dokument/projects/fastighetsindelning-nedladdning-vektor/released/2025.02/)).

## 1. Geometrisk giltighet

Samtliga 2 151 634 spatiala objekt avkodades och hade förväntad geometrityp. Inga nullgeometrier, tomma geometrier eller WKB-avkodningsfel hittades. `is_valid` gav noll ogiltiga geometrier.

| Lager | Geometrityp | Antal | Ogiltiga | Tomma | Typavvikelse |
|---|---|---:|---:|---:|---:|
| `granspunkt` | POINT | 773 378 | 0 | 0 | 0 |
| `registerenhetsomradesgrans` | LINESTRING | 1 060 025 | 0 | 0 | 0 |
| `registerenhetsomradeslinje` | LINESTRING | 3 239 | 0 | 0 | 0 |
| `registerenhetsomradespunkt` | POINT | 1 704 | 0 | 0 | 0 |
| `registerenhetsomradesyta` | POLYGON | 304 095 | 0 | 0 | 0 |
| `traktyta` | MULTIPOLYGON | 9 193 | 0 | 0 | 0 |
| **Totalt** | | **2 151 634** | **0** | **0** | **0** |

Detta är en kontroll av geometrisk giltighet, inte juridisk riktighet eller korrekt gränsdragning.

## 2. Linjer som inte är enkla

Fem linjegeometrier har `is_simple=false`. Samtliga är samtidigt `is_valid=true`; de är alltså inte ogiltiga enligt den kontrollerade giltighetsregeln, men innehåller självskärningar eller återkommande segmentkorsningar som bör granskas.

| Leveranskommun | Lager | FID | Objekttyp | Senast ändrad |
|---|---|---:|---|---|
| 0480 | `registerenhetsomradeslinje` | 36000182 | samfällighetsområde | 2008-08-26 |
| 1480 | `registerenhetsomradesgrans` | 164183504 | fiskeområdesgräns | 2016-03-31 |
| 1480 | `registerenhetsomradesgrans` | 164186294 | gräns för utrymme | 2017-07-07 |
| 2080 | `registerenhetsomradeslinje` | 230000240 | samfällighetsområde | 2013-09-03 |
| 2082 | `registerenhetsomradeslinje` | 232000381 | samfällighetsområde | 2013-01-10 |

De upptäckta segmentkorsningarna är lokala och antalet är litet i förhållande till drygt en miljon gränslinjer. De ska inte repareras automatiskt. Källans objekttyp och avsedda geometri måste först förstås.

## 3. Överlapp mellan arealrepresentationer inom samma kommunpaket

### 3.1 `registerenhetsomradesyta`

7 501 par av polygoner hade skärningsarea större än 0,01 m² inom samma kommunpaket.

| Kommun | Överlappande polygonpar |
|---|---:|
| 0114 | 17 |
| 0187 | 220 |
| 0461 | 32 |
| 0480 | 79 |
| 0488 | 95 |
| 0584 | 6 |
| 0586 | 33 |
| 1284 | 161 |
| 1421 | 127 |
| 1472 | 278 |
| 1473 | 251 |
| 1480 | 1 825 |
| 2029 | 1 786 |
| 2080 | 1 532 |
| 2082 | 1 024 |
| 2326 | 14 |
| 2380 | 21 |
| **Totalt** | **7 501** |

Överlapp är inte i sig ett fel. Många par består av olika objekttyper, bland annat fastighetsområden mot fisksamfälligheter, outredda områden, samfällighetsområden, fastighetsutrymmen och ägarlägenheter. Dessa är olika källrepresentationer och får inte unioneras eller raderas utifrån geometriöverlapp.

381 av de överlappande paren hade samma `objekttyp`. Av dessa var 24 geometriskt lika enligt Shapelys topologiska `equals` inom samma objekttyp:
- 12 par i 1284, samtliga `ägarlägenhet`.
- 10 par i 1480: nio `ägarlägenhet` och ett `fastighetsutrymme`.
- 2 par i 0480, båda `ägarlägenhet`.

En omräkning som även inkluderar lika geometri mellan olika objekttyper hittade ytterligare 13 par: 11 `fiskesamfällighet`–`outrett fastighetsområde` och 2 `fiskesamfällighet`–`samfällighetsområde`. Totalt hade alltså 37 par topologiskt lika geometri. Se [semantisk QA 2026.12](LANTMATERIET_2026_12_SEMANTIC_QA_17_PACKAGES_2026-12-05.md).

I exemplen har de geometriskt lika objekten skilda registerenhetsreferenser och/eller enhetsnummer. De är därför inte säkra dubbletter. Resultatet visar konkret varför geometri eller objekttyp inte får användas som ensam dedupliceringsnyckel.

### 3.2 `traktyta`

Tre par hade positiv skärningsarea över 0,01 m² inom samma paket:

| Kommun | FID-par | Skärningsarea |
|---|---|---:|
| 0480 | 36001257–36001599 | 0,015 m² |
| 0488 | 42000287–42000301 | 20,489 m² |
| 2380 | 260001295–260001296 | 1 984,467 m² |

Objekten i 2380 har olika objektidentitet, etikett (GÄLE respektive SINNBERG) och ändringstid. Detta är ett granskningsfall, inte ett fastställt fel. Ingen klassificering eller reparation har gjorts.

## 4. Överlapp mellan utvalda kommunpaket

De åtta paketpar som identitetsanalysen pekade ut jämfördes för `registerenhetsomradesyta` och `traktyta`.

### 4.1 `registerenhetsomradesyta`

| Paketpar | Positiva överlappspar (>0,01 m²) | Summa parvisa skärningsareor |
|---|---:|---:|
| 0461–0480 | 0 | 0 m² |
| 0461–0488 | 0 | 0 m² |
| 0480–0488 | 0 | 0 m² |
| 0584–0586 | 0 | 0 m² |
| 1472–1473 | 0 | 0 m² |
| 2029–2080 | 2 | 0,052 m² |
| 2080–2082 | 4 | 0,179 m² |
| 2326–2380 | 1 | 0,020 m² |
| **Totalt** | **7** | **0,251 m²** |

Största enskilda skärningsarean var cirka 0,092 m². Dessa är mycket små skärningar och kan vara precision-/kantartefakter; någon källregel för tolerans har inte verifierats.

### 4.2 `traktyta`

Sju av åtta paketpar hade ingen positiv skärningsarea över 0,01 m². Paketparet 2326–2380 hade ett par med cirka 0,020 m² skärningsarea. Ingen betydande arealöverlapp upptäcktes i dessa åtta jämförelser.

Detta är inte en fullständig kontroll av alla möjliga kommungränspar eller nationell täckning.

## 5. Tolkning

1. Geometrisk giltighet är stark i urvalet: 2 151 634 avkodade objekt, noll ogiltiga och noll tomma geometrier.
2. Fem linjer är icke-enkla och bör granskas med källkontext; de är inte automatiskt ogiltiga.
3. Överlapp inom `registerenhetsomradesyta` är vanligt nog att visa att lagret innehåller flera typer av arealrepresentationer. De flesta överlappande paren har olika objekttyper.
4. Identiska polygoner kan representera olika ägarlägenheter eller fastighetsutrymmen med olika källreferenser. De ska bevaras separat.
5. De åtta utvalda kommunparens polygonöverlapp är mycket små, men detta bevisar inte att alla kommungränser är fria från glapp eller konflikter.
6. Ingen juridisk gränsriktighet kan härledas ur dessa geometriska kontroller.

## 6. Vad som inte har kontrollerats

- Ingen fullständig kantmatchning mellan alla kommunpaket.
- Ingen glappanalys mot en auktoritativ nationell täcknings-/kommungränsyta.
- Ingen tolerans för gränspunkters anslutning till gränslinjer har antagits.
- Ingen semantisk bedömning av om överlapp mellan specifika objekttyper är tillåten enligt Lantmäteriets produktregler.
- Ingen geometri har reparerats, förenklats, unionerats eller deduplicerats.
- Urvalet omfattar 17 av 290 kommunpaket.

## 7. Rekommenderat nästa steg

1. Begär/verifiera Lantmäteriets produktbeskrivning för objekttyperna, särskilt `ägarlägenhet`, `fastighetsutrymme`, `fiskesamfällighet`, `outrett fastighetsområde` och `traktyta`, så att överlapp kan bedömas semantiskt.
2. Granska de fem icke-enkla linjerna och de tre interna traktyteöverlappen med källkontext; behåll originalgeometrierna.
3. Utforma en separat kommungräns-/kantmatchningskontroll med dokumenterad tolerans och auktoritativ täckningsgeometri.
4. Utöka samma read-only kvalitetskontroll till samtliga 290 paket innan nationell import eller release.

Ingen produktionskod eller importarkitektur ändras i denna analys.
