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
