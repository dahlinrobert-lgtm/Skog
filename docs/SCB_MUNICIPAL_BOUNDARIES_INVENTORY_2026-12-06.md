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

## 2026 års GML – read-only geometrisk QA genomförd 2026-12-06

Den befintliga OneDrive-filen `raw/Kommun_2026.gml` hämtades via filanslutningen till en tillfällig analysmiljö och lästes utan att originalet ändrades.

- Filstorlek: 16 187 762 byte.
- SHA-256: `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121`.
- XML är välformad.
- GDAL/pyogrio identifierar lagret `Kommun_2026`, 290 features och EPSG:3006.
- Exakt 290 unika fyrsiffriga `Kommunkod`; mängden matchar exakt samtliga 290 koder i `data-platform/reference/municipality_codes_scb_2026.csv` (0 saknade och 0 okända koder).
- Alla 290 årsvärden är 2026. 0 saknade kommunkoder, kommunnamn eller geometrier; 0 tomma geometrier.
- Geometrityper: 148 Polygon och 142 MultiPolygon; totalt 959 polygonkomponenter och 534 701 koordinatpar.
- Topologisk giltighet: 289/290 giltiga. Den enda ogiltiga geometrin är Leksands kommun (2029), med `Self-intersection[6742425.268 521414.457]`.
- En separat, icke-beständig `make_valid`-diagnostik gav en giltig MultiPolygon med 11 delar. Areaskillnaden mot originalgeometrin var cirka +11 808 m² (+0,000833 %). Ingen reparation har skrivits tillbaka eller godkänts som produktionsderivat.

**Reviderad slutsats:** 2026 års fil är en faktisk, läsbar SCB WFS GML med fullständig 290/290-kodtäckning och rätt CRS. Den tidigare QA-CSV:ns `ERROR`/0-byte-rad för 2026 motsvarar alltså inte den nuvarande råfilens innehåll. Rapportavvikelsen ska bevaras och förklaras, inte skrivas över. Filen är nästan godkänd som geometriskt referensunderlag, men en topologisk avvikelse återstår. Exakt kodmängd, CRS och innehåll är nu verifierade; extern användningslicens är fortfarande separat ej verifierad.

# SCB – inventering av befintliga kommungränsgeometrier

**Kontrolldatum:** 2026-12-06  
**Syfte:** återanvända befintliga SCB-kommungränser för kommunbaserad Sentinel-inventering utan onödig nyhämtning.

## Lagringsplats

OneDrive:

`Skogskoll/viltolycka_NVR/reference/nvdb-vagnummer/municipality-boundaries/scb/`

Struktur:
- `raw/` – årliga GML-filer.
- `qa/` – QA-manifest och sammanställning.
- `quarantine/` – separata svar som klassificerats som blockerade HTML-svar.

Råmappen listar följande 11 filer:
`Kommun_2016.gml`, `Kommun_2017.gml`, `Kommun_2018.gml`, `Kommun_2019.gml`, `Kommun_2020.gml`, `Kommun_2021.gml`, `Kommun_2022.gml`, `Kommun_2023.gml`, `Kommun_2024.gml`, `Kommun_2025.gml`, `Kommun_2026.gml`.

## Källmanifest

`manifest.json` anger:
- Dataset: SCB historical municipal boundaries.
- Källa: Statistiska centralbyrån, SCB WFS.
- WFS-version: 1.1.0.
- Lager: `Kommun_YYYY`.
- CRS: EPSG:3006.
- Förväntad period: 2016–2026 (11 år).
- Hämtningstid: saknas i manifestets `acquisition_dates`.
- Licens: inte angiven i det inspekterade manifestet.

Licensen får därför inte antas utifrån att källan är SCB. Kontrollera aktuella produkt-/tjänstevillkor och metadata innan kommersiell användning, kundvisning eller vidare distribution.

## Befintlig QA

`qa/scb_collection_2016_2026.csv` redovisar:

| År | QA-status | Features | Unika koder | Polygoner | Koordinatpar |
|---|---|---:|---:|---:|---:|
| 2016 | OK | 290 | 290 | 957 | 660 156 |
| 2020 | OK | 290 | 290 | 951 | 662 356 |
| 2017–2019 | ERROR | 0 | 0 | 0 | 0 |
| 2021–2026 | ERROR | 0 | 0 | 0 | 0 |

För 2016 och 2020 redovisas också noll dubbletter, noll saknade geometrier och noll felaktiga årsvärden. SHA-256 finns i QA-CSV och manifestet:
- 2016: `270566EF36B8FB443EEE31814A77B6104854D807C6DCAB4F095DCBECA852165B`
- 2020: `D4EE962ABF0154D62E9AB817E4A2EB2ACCDF2E39DDAE2B86056CA8939CA11B59`

## Viktig avvikelse

OneDrive-listningen visar faktiska GML-filer för samtliga år, även de år där QA-CSV anger ERROR och noll bytes. Exempel:
- `Kommun_2026.gml`: 16 187 762 byte i fillistningen, men QA-CSV anger ERROR/0 byte.
- `Kommun_2025.gml`: 16 184 604 byte i fillistningen, men QA-CSV anger ERROR/0 byte.

Detta är en olöst inkonsistens. Filnamn och lagringsstorlek bevisar inte att innehållet är GML eller att det innehåller korrekta kommunpolygoner. `quarantine/` har separata `.blocked.html`-filer för flera år; dessa är inte godkända gränsdata.

## Rekommenderad användning

- Använd inte 2016 års gränser som nutida geometri.
- 2020 års dataset är QA-godkänt som historisk geometri men är inte tillräckligt aktuellt för att utan vidare representera 2026 års kommunindelning.
- Prioritera read-only re-QA av den befintliga 2026-filen. Om den fallerar, prova 2025 och 2024 utan att skriva över original.
- QA ska kontrollera filtyp/XML/GML, deklarerat och faktiskt CRS, lager-/featurestruktur, 290 unika kommunkoder mot den versionsbundna SCB-korsreferensen, geometrier, årsfält, topologi och SHA-256.
- Spara QA-resultat som nya rapporter och behåll samtliga original, tidigare rapporter och blockerade svar.
- Kontrollera licens och attribution separat.

## Avgränsning för denna inventering

Detta är en OneDrive-metadata-/manifestinventering. Inga GML-bytes har laddats ned eller geometriskt lästs i denna kontroll. Ingen fil har ändrats, skrivits över eller raderats. OneDrive-innehållshämtning gav intermittent 403 `Database Is Read Only`, vilket begränsade råfilverifieringen.
