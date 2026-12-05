# Lantmäteriet 2026.12 – read-only geometri-QA för 12 paket

**Datum:** 2026-12-05  
**Underlag:** `Skogskoll/lantmateriet/validation-sample` och `download_manifest.csv`  
**Repoimplementation:** `scripts/audit_lantmateriet_fastighetsindelning_geometry.py` på `main` (SHA `30bebf37165ebe734118141cb1796cd4ff57dff8`)  
**Lokal körmiljö:** Shapely 2.1.2, NumPy 2.3.5

## Åtkomst och integritet

Den vanliga OneDrive-connectorhämtningen av ZIP-filer gav 403 `Database Is Read Only`. Hämtning via direkt Microsoft Graph-`/content`-adress för de redan listade drive items fungerade däremot för samtliga tolv arkiv.

- SHA-256 jämfört med `download_manifest.csv`: **12/12 match**
- ZIP CRC: **12/12 OK**
- GeoPackage-medlemmar: **exakt en per ZIP**
- Originalfiler i OneDrive: **oförändrade**

## Geometriresultat

Den read-only geometri-QA-logiken från repo-modulen kördes mot varje lokalt extraherat GeoPackage. Körningen reproducerade modulens avkodning, Shapely-kontroller, semantiska gruppering och vektoriserade STRtree-överlappssökning. Detta var inte ännu den fullständiga `audit_archive()`-CLI-körningen med repo-strukturvalidatorn.

| Kommun | Spatiala objekt | Ogiltiga | Typavvikelser | Icke-enkla linjer | Ytöverlapp > 0,01 m² | Traktytaöverlapp |
|---|---:|---:|---:|---:|---:|---:|
| 0114 | 59 548 | 0 | 0 | 0 | 17 | 0 |
| 0187 | 39 644 | 0 | 0 | 0 | 220 | 0 |
| 0480 | 137 954 | 0 | 0 | 1 | 79 | 1 |
| 0584 | 23 333 | 0 | 0 | 0 | 6 | 0 |
| 1284 | 103 979 | 0 | 0 | 0 | 161 | 0 |
| 1421 | 129 983 | 0 | 0 | 0 | 127 | 0 |
| 1473 | 45 724 | 0 | 0 | 0 | 251 | 0 |
| 1480 | 609 998 | 0 | 0 | 2 | 1 825 | 0 |
| 2080 | 238 331 | 0 | 0 | 1 | 1 532 | 0 |
| 2380 | 202 229 | 0 | 0 | 0 | 21 | 1 |
| 2580 | 208 217 | 0 | 0 | 1 | 41 | 2 |
| 2582 | 113 338 | 0 | 0 | 1 | 171 | 0 |
| **Totalt** | **1 912 278** | **0** | **0** | **6** | **4 451** | **4** |

### Överlappens semantiska grupper

| Grupp | Antal par |
|---|---:|
| 3D-involverade | 1 680 |
| Fiskerättsinvolverade | 2 234 |
| Outrett-involverade | 504 |
| Konventionella 2D-par | 33 |
| **Totalt** | **4 451** |

Lika-geometri-par i `registerenhetsomradesyta`: **28**. Gränsen 0,01 m² är en analysparameter, inte en officiell tolerans.

### Icke-enkla linjer

- 0480 – `registerenhetsomradeslinje/fid=36000182`
- 1480 – `registerenhetsomradesgrans/fid=164183504` och `fid=164186294`
- 2080 – `registerenhetsomradeslinje/fid=230000240`
- 2580 – `registerenhetsomradeslinje/fid=285000148`
- 2582 – `registerenhetsomradeslinje/fid=287000104`

Dessa ska rapporteras och källgranskas; ingen automatisk reparation görs.

### Semantisk relation för outredda områden

Över samtliga 12 paket: **4 632 rader**, 0 nullreferenser, 0 dubblerade referenser, 0 orphan-referenser och 0 dubblerade ytskiktsidentiteter.

## Jämförelse, prestanda och begränsningar

- Totalsiffrorna sammanfaller med föregående lokala 12-pakets-pilot. Ingen skillnad identifierades.
- Sammanlagd körtid för de tolv geometri-QA-körningarna: cirka **118 sekunder**. Paket 1480 tog cirka 30 sekunder och 2580 cirka 40 sekunder.
- Lokal körning använde Shapely 2.1.2. PR-CI har tidigare testat modulen med Shapely 2.2.0.
- Den fullständiga `audit_archive()`-CLI:n har ännu inte körts direkt mot dessa tolv arkiv. Tidigare dokumenterad schema-v1-strukturkontroll passerade 12/12; denna körning bekräftade åter SHA-256 och ZIP CRC 12/12.
- Ingen källa, OneDrive-originalfil, geometri eller publiceringsyta ändrades. Ingen reparation, union, förenkling, deduplicering, import, Azure-write eller kundpublicering utfördes.

## Nästa steg

1. Kör den faktiska `audit_archive()`-CLI:n från repo mot samtliga tolv lokala ZIP-arkiv i en miljö med projektets avsedda beroendeversioner.
2. Jämför CLI:ns struktur- och geometriresultat med denna rapport.
3. Utred skillnader och prestanda innan samma körning skalas upp till samtliga 290 paket.
