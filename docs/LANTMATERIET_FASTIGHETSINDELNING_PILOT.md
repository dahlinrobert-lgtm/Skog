# Lantmäteriet Fastighetsindelning – pilotresultat Luleå och Boden

**Datum:** 2026-12-04  
**Produkt:** Fastighetsindelning Nedladdning, vektor  
**Rättighetsreferens:** LM2026/171968  
**Underlag:** användarens kommunpaket för 2580 och 2582 samt nationell `gpkg_layer_inventory.csv`  
**Status:** read-only validering av pilotpaket; ingen import eller publicering

## 1. Sammanfattning

Båda kommunpaketen passerar ZIP CRC, GeoPackage SQLite integrity, lager-/schemajämförelse mot nationell inventering samt geometrisk giltighetskontroll av samtliga sex spatiala lager. Samtliga sju lager har samma fält, fältordning och deklarerade datatyper i båda kommunerna.

| Kontroll | Luleå (2580) | Boden (2582) |
|---|---:|---:|
| ZIP CRC | Godkänd | Godkänd |
| GeoPackage SQLite integrity | `ok` | `ok` |
| Lager | 7/7 | 7/7 |
| Schema mot nationell inventering | Matchar | Matchar |
| Spatiala lager med EPSG:3006 | 6/6 | 6/6 |
| Ogiltiga/tomma/null-geometrier | 0 | 0 |
| Outrett-attributposter | 713 | 501 |
| Polygoner utan registerenhetsreferens | 713 | 501 |
| Omatchade outrett-relationer | 0 | 0 |

Detta är strukturell och geometrisk QA av de två levererade paketen. Det bevisar inte juridisk gränsriktighet, fullständig semantisk korrekthet eller matchningskvalitet mot andra datakällor.

## 2. Paketidentitet och checksummor

| Uppgift | Luleå (2580) | Boden (2582) |
|---|---|---|
| ZIP-storlek | 28 033 470 byte | 16 967 303 byte |
| ZIP SHA-256 | `f3c7ff06256a5f810737253ee921476de3b045f8966fdf4b5a46fedce075e1f9` | `bbd90f391e31e240c86dfc0ee0ac6717e0dc83daf90d44317e5559c5f2a90693` |
| GeoPackage-storlek | 74 293 248 byte | 43 380 736 byte |
| GeoPackage SHA-256 | `019c665bbca5d220d253d783880e9f5633d8a1201394a19ef1b0534fbb5c2084` | `67139af0845d5a5d9a4dabca8605f8419cb177050ae56a8dc9d3d35f91270125` |
| ZIP CRC | Godkänd | Godkänd |

## 3. Lagerantal

| Lager | Geometri | Luleå | Boden |
|---|---|---:|---:|
| `granspunkt` | POINT | 66 842 | 34 777 |
| `registerenhetsomradesgrans` | LINESTRING | 104 704 | 58 632 |
| `traktyta` | MULTIPOLYGON | 869 | 486 |
| `registerenhetsomradespunkt` | POINT | 393 | 325 |
| `registerenhetsomradeslinje` | LINESTRING | 810 | 402 |
| `registerenhetsomradesyta` | POLYGON | 34 599 | 18 716 |
| `outrettomradesinformation` | attribut | 713 | 501 |
| **Summa lagerposter** | | **208 930** | **113 839** |

Antalen är lagerposter, inte unika fastigheter eller registerenheter.

## 4. Schema och geometri

- Samtliga sju lagernamn och lagerordningar/schemafält överensstämmer mellan kommunerna.
- Fält och deklarerade SQLite-datatyper matchar de motsvarande 290 kommunposterna i den nationella lagerinventeringen.
- Sex spatiala lager använder EPSG:3006. `outrettomradesinformation` är ett attributlager utan geometri.
- Alla spatiala features kunde läsas med GeoPandas/Pyogrio och hade giltig, icke-tom och icke-null geometri i dessa två paket.
- Tomma lager ska fortsatt tillåtas i importkontraktet.

## 5. Outrett-områdesrelation

Relationen går via `outrettomradesinformation.registerenhetsomradesytaid` till `registerenhetsomradesyta.fid`. Den är inte en relation mellan attributtabellens och polygonlagrets FID.

| Kontroll | Luleå | Boden |
|---|---:|---:|
| Attributposter | 713 | 501 |
| Attributposter som länkar till polygon | 713 | 501 |
| Attributposter utan polygon | 0 | 0 |
| Polygoner med null `registerenhetsreferens` | 713 | 501 |
| Sådana polygoner utan attributrelation | 0 | 0 |

Detta är ett viktigt kontrakt för parsern. Nullreferenser får inte fyllas med en gissad registerenhet. Attributrelationen ska bevaras explicit.

## 6. Flera polygoner per registerenhet

Luleå har 33 886 polygoner med registerenhetsreferens och 26 038 unika referenser. 2 409 referenser förekommer på fler än en polygon. Boden har 18 215 polygoner med referens och 14 187 unika referenser.

Källfeatures får därför inte slås ihop destruktivt. Eventuell union är en separat härledd produkt med spårning till samtliga ingående källfeatures.

## 7. Kommunöverskridande kommunkoder

Kommunpaketets namn är inte en säker avgränsning av samtliga kommunkoder i innehållet.

- Luleåpaketet innehåller en polygon med kommunkod 2581 (Piteå), två `traktyta`-objekt med kommunkoderna 2514 (Kalix) respektive 2581 (Piteå), samt en outrett-attributpost med kommunkod 2514.
- Bodenpaketet innehåller fyra punkter med kommunkod 2580 och två `traktyta`-objekt med kommunkod 2580. Tre outrett-attributposter anger kommunkod 2580.

Dessa objekt ska bevaras. Leveranskommun och attributens kommunkod ska lagras separat; ingen automatisk filtrering eller juridisk tolkning ska göras.

## 8. Konsekvenser för importdesignen

1. Ett gemensamt schema v1 kan användas som pilotbaserad fixture för båda kommunerna och jämföras mot nationell inventering.
2. Paket- och schemavalidering ska ske innan kommunversion blir aktiv.
3. Outrett-relationen ska kontrolleras med exakt nyckel `registerenhetsomradesytaid -> registerenhetsomradesyta.fid`.
4. Flera polygoner per registerenhetsreferens ska bevaras som separata källfeatures.
5. Kommunpaket får inte filtreras enbart på leveransens kommunkod.
6. Geometrisk giltighet ska vara en separat kontroll; SQLite integrity och schemaöverensstämmelse räcker inte.
7. Om en kommun misslyckas ska senaste godkända kommunversion ligga kvar oförändrad.

## 9. Nästa steg och avgränsning

Nästa tekniska steg är en read-only ZIP/GeoPackage-validator med en versionsstyrd schemafixture och syntetiska tester för schemaavvikelse, felaktig outrett-relation, saknade lager och tomma lager. Därefter körs validatorn mot båda pilotpaketen och en lokal torrkörning kan förberedas.

Ingen import, Azure-skrivning, Supabase-tabell, kundpublicering eller schemaläggning har genomförts. Denna pilot ger inte utökade rättigheter till permanent rådatahistorik eller till andra Lantmäterietprodukter.
