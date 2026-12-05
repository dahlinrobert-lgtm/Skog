# Lantmäteriet – read-only validering av stratifierat kommunurval

**Datum:** 2026-12-05  
**Underlag:** användaruppladdat ZIP-arkiv med tio kommunpaket  
**Urval:** 0114, 0187, 0480, 0584, 1284, 1421, 1473, 1480, 2080, 2380  
**Validator:** scripts/validate_lantmateriet_fastighetsindelning_gpkg.py från main  
**Schema:** data/lantmateriet/fastighetsindelning_schema_v1.json från main

## Sammanfattning

- 10 av 10 kommunpaket klarade validatorn (status=complete).
- ZIP-storlek och SHA-256 matchade urvalsmanifestets registrerade värden för samtliga tio paket.
- Samtliga arkiv klarade ZIP CRC-testet och innehöll exakt ett GeoPackage i arkivroten.
- Samtliga GeoPackage-filer klarade SQLite PRAGMA integrity_check med resultatet ok.
- Samtliga hade exakt sju förväntade lager, förväntad kolumnordning/datatyper samt förväntade geometrityper och EPSG:3006-metadata.
- Samtliga outrett-relationer klarade validatorns kontroller: inga orphan-rader, inga olänkade null-referenspolygoner och en-till-en mellan outrett-information och polygoner utan registerenhetsreferens.
- Ingen import, publicering eller källändring genomfördes.

Det uppladdade transportarkivet var 195 483 738 byte, SHA-256 3B1C96BB706D093088234F7E44D4043AFF3315B36B5887C9F655863E56339AFC. Det innehöll tio separata kommun-ZIP:er. Summan av de tio inre ZIP-filerna var 195 735 599 byte.

## Resultat per kommun

| Kommunkod | ZIP byte | GPKG byte (okomprimerat) | Rader i sju lager | Outrett-rader | SHA-256 |
|---|---:|---:|---:|---:|---|
| 0114 | 6 181 545 | 17 784 832 | 59 566 | 18 | Match |
| 0187 | 5 056 113 | 13 484 032 | 39 697 | 53 | Match |
| 0480 | 17 936 895 | 47 923 200 | 138 146 | 192 | Match |
| 0584 | 3 216 406 | 8 429 568 | 23 412 | 79 | Match |
| 1284 | 11 085 654 | 31 805 440 | 104 031 | 52 | Match |
| 1421 | 17 426 662 | 46 604 288 | 131 485 | 1 502 | Match |
| 1473 | 6 822 215 | 17 334 272 | 45 975 | 251 | Match |
| 1480 | 72 877 165 | 196 800 512 | 610 003 | 5 | Match |
| 2080 | 32 484 531 | 85 532 672 | 238 900 | 569 | Match |
| 2380 | 22 648 413 | 62 238 720 | 202 926 | 697 | Match |
| **Summa** | **195 735 599** | **527 937 536** | **1 594 141** | **3 418** | **10/10** |

### Summerade antal per lager

| Lager | Antal rader |
|---|---:|
| granspunkt | 596 775 |
| outrettomradesinformation | 3 418 |
| registerenhetsomradesgrans | 765 659 |
| registerenhetsomradeslinje | 1 905 |
| registerenhetsomradespunkt | 983 |
| registerenhetsomradesyta | 219 460 |
| traktyta | 5 941 |
| **Totalt** | **1 594 141** |

Det sammanlagda okomprimerade GPKG-utrymmet är cirka 2,70 gånger summan av ZIP-storlekarna i urvalet. Detta är en observation för dessa tio paket, inte en generell prognos för alla 290 kommuner eller för PostGIS.

## Identitetskontroll – observationer att utreda

En separat read-only kontroll av kommunkod och kommunnamn visade att vissa paket innehåller ett fåtal objekt med grannkommuners koder i vissa lager:

- Paket 0480: ett polygonobjekt vardera med koderna 0461 och 0488; dessutom en traktyta vardera med dessa koder.
- Paket 0584: en linje med kod 0586.
- Paket 1473: ett polygonobjekt och en traktyta med kod 1472.
- Paket 2080: ett polygonobjekt vardera med koderna 2029 och 2082; dessutom en traktyta med kod 2082.
- Paket 2380: en traktyta och en outrett-informationsrad med kod 2326.

Detta är inte ett fel som den befintliga validatorn kontrollerar eller avvisar. Det ska inte heller klassificeras som felaktig data utan att Lantmäteriets paketerings-/gränssemantik har klarlagts. Det kan röra gränsöverskridande objekt eller annan leveranslogik. Följ upp innan nationell identitetsregel införs.

Flera polygonlager har dessutom objekt där registerenhetsreferens och kommunkod saknas. Dessa ingår i den uttryckliga outrett-relationen; relationen var komplett i samtliga tio paket enligt validatorn.

## Begränsningar

- Validatorn kontrollerar inte geometri-validitet, topologi, geometriernas faktiska geografiska utbredning eller juridisk gränsriktighet. Resultatet ska därför inte beskrivas som en fullständig geospatial kvalitetskontroll.
- PostGIS-lagringsvolym, indexstorlek, importtid och faktisk resursbelastning har inte mätts. Okomprimerad GPKG-storlek och antal rader är endast bättre belastningsindikatorer än ZIP-byte, inte en PostGIS-prognos.
- De två tidigare pilotkommunerna 2580 och 2582 ingick inte i den uppladdade tiopaketkörningen. De är sedan tidigare dokumenterade som validerade med samma main-validator. De ska inte räknas som om de körts om i denna session.
- Detta är ett stratifierat tekniskt urval, inte en nationell verifiering av samtliga 290 paket.

## Nästa steg

1. Utred betydelsen av de få grannkommunkoderna i gränsnära lager innan en regel om strikt kommunidentitet införs.
2. Lägg till separat geometri-/topologikontroll med GeoPackage-medvetet GIS-verktyg; ändra inte den befintliga stdlib-validatorns ansvarsområde utan designbeslut.
3. Mät import och PostGIS-indexstorlek i en isolerad, rättighetsgodkänd testmiljö innan ZIP-balansen ersätts eller kompletteras med en verklig belastningsmodell.
4. Fortsätt därefter mot verifiering av alla 290 ZIP-paket och nationell fail-closed release.

**Driftsgräns:** Ingen Azure-write, databasimport, Supabase-publicering, retention, gallring, schemaläggning eller kundvisning aktiverades. Rättighets- och lagringsgrindarna i LM2026/171968 kvarstår.
