# Lantmäteriet – faktiskt 27-gruppsmanifest

**Status:** versionshanterat planeringsunderlag, inte aktiverad driftplan.  
**Manifest:** [lantmateriet_municipal_rotation_groups_v1.csv](../data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv)  
**Designbeslut:** PR [#961](https://github.com/dahlinrobert-lgtm/Skog/pull/961)  
**Rättighetsreferens:** LM2026/171968

## Källor och fullständighetskontroll

Källfilerna ligger i OneDrive-mappen Skogskoll/lantmateriet:

| Fil | SHA-256 |
|---|---|
| lantmateriet_national_stac_inventory.csv | c4fa5c9adae9a3d2a59908873e9e4645047a89b6e05c47a414e5402b2555c2c3 |
| download_manifest.csv | dacb1dce01637ec39452ea4f58cb457fb28c2447e701a7540e081ec17545f4a8 |

Verifierat före gruppering: 290 rader/kommunkoder i respektive fil, inga dubbletter, identiska kodmängder, samtliga nedladdningsstatusar downloaded, och STAC-storlek = förväntad storlek = registrerad faktisk storlek för samtliga 290 paket. Total ZIP-storlek: **4 077 550 214 byte**.

SHA-256-värdena i download_manifest har inte räknats om mot ZIP-filerna i denna gruppering. De är registrerade manifestvärden. Grupp-CSV:n är därför inte ett nytt ZIP-integritetsintyg.

## Deterministisk fördelningsalgoritm

Algoritm-ID: lpt-two-stage-capacity-10-then-11-v1.

1. Sortera alla kommunpaket fallande efter StorlekByte; kommunkod stigande används som stabil skiljeregel vid lika storlek.
2. Fördela de 270 största paketen till 27 grupper med högst 10 kommuner. Varje gång väljs gruppen med lägst aktuell summerad ZIP-storlek; lägre gruppnummer bryter lika lägen.
3. Fördela de återstående 20 paketen till de för tillfället lättaste grupperna, med högst 11 kommuner per grupp.
4. Spara exakt en rad per kommunkod i CSV:n. Gruppnummer N har planerad kalenderdag N.

Algoritmen ger 7 grupper med 10 kommuner och 20 grupper med 11 kommuner. Den är deterministisk för samma indata och algoritmversion.

## Gruppbalans

| Mått | Resultat |
|---|---:|
| Kommuner | 290 |
| Grupper | 27 |
| Grupper med 10 kommuner | 7 |
| Grupper med 11 kommuner | 20 |
| Total ZIP-storlek | 4 077 550 214 byte |
| Minsta grupp | 148 219 775 byte |
| Största grupp | 156 559 992 byte |
| Medel per grupp | 151 020 378 byte |
| Skillnad max–min | 8 340 217 byte |
| Skillnad som andel av medel | 5,5226 % |
| Populationsstandardavvikelse som andel av medel | 1,0295 % |

Detta är en balans efter komprimerad ZIP-storlek, inte efter verklig importbelastning. Feature counts, extraherad GeoPackage-storlek, PostGIS-index och importtider är ännu inte mätta per grupp.

## Kalender och driftsgränser

- Grupp N är planerad till kalenderdag N varje månad.
- Dag 28–31 är reservfönster för omkörning och återhämtning.
- Detta är inte ett exakt 27-dagarsintervall; faktisk ålder ska följas per kommunversion.
- Misslyckad eller partiell kommunuppdatering får aldrig ersätta senast godkända version.
- Nationell release måste fortsatt innehålla exakt en godkänd version för var och en av de 290 förväntade kommunkoderna.
- ZIP-radering är inte liktydigt med fullständig gallring av GPKG, staging, PostGIS, blobversioner, backup, PITR/WAL eller repliker.

## Rättighets- och aktiveringsgrind

Manifestet aktiverar inte schema, import, Azure-lagring, PostGIS, kundvisning eller gallring. Tillåten lagring av aktiv bearbetad data, staging/överlappning, backup/PITR/WAL/repliker och bevarandetider måste klarläggas separat med Lantmäteriet/juridisk bedömning. Beslut LM2026/171968 ger inte uttryckligt stöd för obegränsad rådatahistorik.


## 2026-12-19 – Inaktiv kalenderkontroll för den befintliga rotationen

[Integrationsplan](PROPERTY_AZURE_ROTATION_HARVEST_INTEGRATION_20261219.md) återkopplar ägarens fastighets-MVP till detta manifest. `scripts/lantmateriet_rotation_plan.py` kontrollerar hela planens exakta 290-mängd, 27 grupper och grupp-/kalenderrelation innan en explicit dagsplan returneras; SHA-256 av manifest/reference, 28–31 endast reservfönster utan retry. Boden 2582 dag 1. 7/7 lokala testmetoder, CI återstår. Ingen schedule, live source, Azure-write, aktivering, retention/gallring eller release.
