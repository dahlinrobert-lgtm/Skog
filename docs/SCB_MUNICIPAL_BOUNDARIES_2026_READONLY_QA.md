## Kompletterande read-only QA av SCB 2024–2026

Efter 2026-kontrollen hämtades och analyserades även befintliga `Kommun_2025.gml` och `Kommun_2024.gml` från samma OneDrive-`raw/`-mapp. Alla tre års GML lästes utan att originalfilerna ändrades.

| År | Bytes | SHA-256 (prefix) | Features | CRS | Kodmängd mot SCB 2026 | Giltiga / ogiltiga geometrier |
|---|---:|---|---:|---|---|---:|
| 2024 | 16 174 733 | `1e0070b52924…` | 290 | EPSG:3006 | Exakt 290/290 | 284 / 6 |
| 2025 | 16 184 604 | `a532caf52079…` | 290 | EPSG:3006 | Exakt 290/290 | 289 / 1 |
| 2026 | 16 187 762 | `5b4d0d1833ef…` | 290 | EPSG:3006 | Exakt 290/290 | 289 / 1 |

Alla tre XML-filer är välformade, har rätt årsvärde på samtliga 290 features, 290 unika kommunkoder, inga saknade/tomma geometrier och exakt kodmängdsmatchning mot den versionshanterade SCB 2026-korsreferensen.

- 2024 har sex topologiskt ogiltiga kommunpolygoner: Leksand (2029), Heby (0331), Berg (2326), Örebro (1880), Vara (1470) och Strängnäs (0486).
- 2025 och 2026 har endast Leksand (2029) ogiltig, med samma rapporterade självskärningskoordinat `6742425.268 521414.457`.
- De fem övriga avvikelserna från 2024 återfinns inte som ogiltiga geometrier i 2025 års fil. Detta är en QA-observation, inte ett påstående om exakt när eller varför källan korrigerades.
- Fullständiga SHA-256:
  - 2024: `1e0070b52924b43229388be4592f19376716e4aba172cced637ea45c2d94f469`
  - 2025: `a532caf52079c9d7a7ea08c181a16dfc0b16828c99b0ba44305ea587d7825b04`
  - 2026: `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121`

**Tolkning:** 2026 är bästa av de tre undersökta årgångarna för den aktuella kommunindelningen, men Leksandsgeometrin behöver hanteras explicit. En eventuell `make_valid`-kopia ska vara ett separat, versionsmärkt analysderivat; originalpolygonen får aldrig ersättas. 2024/2025/2026 ger också en användbar grund för att analysera hur kommungränsgeometrier förändras mellan år, men skillnader ska inte tolkas juridiskt utan källkontext.

# SCB Kommun_2026.gml – read-only QA

**Kontrolldatum:** 2026-12-06  
**Källa:** OneDrive `Skogskoll/viltolycka_NVR/reference/nvdb-vagnummer/municipality-boundaries/scb/raw/Kommun_2026.gml`  
**Produkt:** SCB WFS, lager `Kommun_2026`  
**Status:** 290/290 kodtäckning och CRS verifierade; en topologisk avvikelse återstår.

## Filidentitet

| Kontroll | Resultat |
|---|---|
| Filstorlek | 16 187 762 byte |
| SHA-256 | `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121` |
| XML | Välformad |
| Lager | `Kommun_2026` |
| Feature count | 290 |
| CRS | EPSG:3006 |

## Attribut- och täckningskontroll

- 290 unika fyrsiffriga kommunkoder.
- Exakt mängdmatchning mot `data-platform/reference/municipality_codes_scb_2026.csv`: 290/290, 0 saknade och 0 okända koder.
- Samtliga årsvärden är 2026.
- Inga saknade kommunkoder, kommunnamn eller geometrier.
- Inga tomma geometrier.

## Geometri

| Kontroll | Resultat |
|---|---:|
| Polygon-features | 148 |
| MultiPolygon-features | 142 |
| Polygonkomponenter totalt | 959 |
| Koordinatpar | 534 701 |
| Topologiskt giltiga | 289 |
| Topologiskt ogiltiga | 1 |

### Avvikelse: Leksands kommun (2029)

- Geometrityp: MultiPolygon.
- Fel: `Self-intersection[6742425.268 521414.457]`.
- Originalarea: cirka 1 418 027 276,39 m².
- Diagnostisk `make_valid`: giltig MultiPolygon med 11 delar.
- Härledd area efter diagnostisk reparation: cirka 1 418 039 084,46 m².
- Areaskillnad: cirka +11 808,07 m² (+0,000833 %).

Reparationen var endast en diagnostisk beräkning i minnet. Den har inte sparats, ersatt originalet eller godkänts som produktionsderivat. Granska först om självskärningen representerar en faktisk källavvikelse och om den härledda geometrin är lämplig för det avsedda användningsfallet.

## Avvikelse mot tidigare QA-manifest

Den tidigare `qa/scb_collection_2016_2026.csv` anger ERROR och 0 byte för 2026. Den nuvarande råfilen är däremot en läsbar GML på 16 187 762 byte med 290 features. Den tidigare QA-rapporten och dess status ska bevaras. En ny QA-rapport ska referera till filens SHA-256 och förklara att kontrollen gäller den nuvarande filversionen.

## Beslut och återstående arbete

1. Bevara GML-originalet oförändrat.
2. Granska Leksands självskärning och jämför vid behov med föregående års gränsgeometri.
3. Besluta separat om en härledd, versionsmärkt `make_valid`-kopia får användas för rasterklippning/analys. Behåll alltid originalgeometrin och reparationsproveniens.
4. Kör motsvarande QA på 2025 och 2024 om tidsjämförelser behövs.
5. Kontrollera SCB:s exakta licens och villkor innan extern eller kommersiell användning.

## Avgränsning

Read-only lokal filanalys. Inga originaldata ändrades, raderades eller skrevs över. Ingen Azure-write, produktionsimport, kundpublicering eller schemaläggning genomfördes.
