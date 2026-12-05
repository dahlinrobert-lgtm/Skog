# Lantmäteriet 2026.12 – fullständig 12-pakets validering och geometri-QA

**Datum:** 2026-12-05  
**Underlag:** `Skogskoll/lantmateriet/validation-sample`, `download_manifest.csv`  
**Föregående dokumentation:** PR [#971](https://github.com/dahlinrobert-lgtm/Skog/pull/971), mergad i commit `482893cd8f77f58f386cf44df9c50d7a2e763d57`.

## Körning och metod

Alla tolv ZIP-arkiv kontrollerades på nytt. SHA-256 och filstorlek matchade manifestet 12/12 och ZIP CRC passerade 12/12. Varje arkiv innehöll exakt ett GeoPackage i arkivroten.

Därefter kördes det fullständiga auditflödet `audit_archive()`: arkivkontroll, schema-v1-kontroll, SQLite-integritet, lager/kolumner/ordning/typer, geometri-/SRS-metadata, outrett-relation och geometri-QA. Den lokala körmiljön hade Shapely 2.1.2 och NumPy 2.3.5.

**Reproducerbarhetsnotering:** GitHub-integrationen gav de aktuella källfilerna från `main`, men den lokala containern saknade nätverksåtkomst för en vanlig git-klon. Därför återställdes modulerna i en isolerad arbetskatalog utifrån det hämtade GitHub-innehållet och kördes där. Körningen verifierar flödet och källlogiken från main, men är inte en byte-identisk git-checkout. För fullständig miljö-/commitidentisk verifiering återstår att köra CLI:n i en riktig checkout av commit `30bebf37165ebe734118141cb1796cd4ff57dff8` med projektets låsta beroenden.

## Resultat per kommun

| Kommun | Lager-rader totalt | Spatiala objekt | Ogiltiga | Typavvikelser | Icke-enkla linjer | Ytöverlapp > 0,01 m² | Traktytaöverlapp | Outrett-rader |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0114 | 59 566 | 59 548 | 0 | 0 | 0 | 17 | 0 | 18 |
| 0187 | 39 697 | 39 644 | 0 | 0 | 0 | 220 | 0 | 53 |
| 0480 | 138 146 | 137 954 | 0 | 0 | 1 | 79 | 1 | 192 |
| 0584 | 23 412 | 23 333 | 0 | 0 | 0 | 6 | 0 | 79 |
| 1284 | 104 031 | 103 979 | 0 | 0 | 0 | 161 | 0 | 52 |
| 1421 | 131 485 | 129 983 | 0 | 0 | 0 | 127 | 0 | 1 502 |
| 1473 | 45 975 | 45 724 | 0 | 0 | 0 | 251 | 0 | 251 |
| 1480 | 610 003 | 609 998 | 0 | 0 | 2 | 1 825 | 0 | 5 |
| 2080 | 238 900 | 238 331 | 0 | 0 | 1 | 1 532 | 0 | 569 |
| 2380 | 202 926 | 202 229 | 0 | 0 | 0 | 21 | 1 | 697 |
| 2580 | 208 930 | 208 217 | 0 | 0 | 1 | 41 | 2 | 713 |
| 2582 | 113 839 | 113 338 | 0 | 0 | 1 | 171 | 0 | 501 |
| **Totalt** | **1 916 910** | **1 912 278** | **0** | **0** | **6** | **4 451** | **4** | **4 632** |

Samtliga tolv strukturvalideringar fick status `complete`; samtliga SQLite `PRAGMA integrity_check` gav `ok`. Samtliga arkiv klarade schema v1 med sju förväntade lager. Strukturvalidatorns outrett-kontroller gav 0 orphan-rader och 0 nullreferenspolygoner utan kopplad outrett-rad.

## Semantisk fördelning av polygonöverlapp

| Grupp | Antal par |
|---|---:|
| 3D-involverade | 1 680 |
| Fiskerättsinvolverade | 2 234 |
| Outrett-involverade | 504 |
| Konventionella 2D-par | 33 |
| **Totalt** | **4 451** |

`traktyta` hade 4 överlapp. Lika-geometri-par i `registerenhetsomradesyta`: 28. Analysgränsen 0,01 m² är en parameter och inte en officiell tolerans.

## Icke-enkla linjer

Sex linjer identifierades, samma objekt som i den tidigare piloten:

- 0480 – `registerenhetsomradeslinje/fid=36000182`
- 1480 – `registerenhetsomradesgrans/fid=164183504` och `fid=164186294`
- 2080 – `registerenhetsomradeslinje/fid=230000240`
- 2580 – `registerenhetsomradeslinje/fid=285000148`
- 2582 – `registerenhetsomradeslinje/fid=287000104`

De ska rapporteras och vid behov källgranskas, inte repareras automatiskt.

## Jämförelse med tidigare pilot

Totalsiffrorna sammanfaller med 12-pakets-piloten dokumenterad i PR #971: 1 912 278 spatiala objekt, 0 ogiltiga geometrier, 0 typavvikelser, 6 icke-enkla linjer, 4 451 polygonöverlapp, 4 traktytaöverlapp och 4 632 outrett-referenser. Ingen skillnad identifierades.

## Integritet och avgränsningar

- Originalpaketen i OneDrive lämnades oförändrade.
- Alla 12 SHA-256-värden och filstorlekar matchade manifestet; ZIP CRC passerade 12/12.
- Geometri-QA är read-only. Ingen reparation, union, förenkling, deduplicering, import, Azure-write eller kundpublicering utfördes.
- Den lokala körningen var inte en byte-identisk git-checkout. Se reproducerbarhetsnoteringen ovan.

## Nästa steg

1. Kör samma CLI i en vanlig git-checkout av main/aktuell commit och med projektets låsta beroenden för att få byte-identisk verifiering.
2. Om resultaten fortsatt matchar, utöka till ett större kontrollerat urval innan samtliga 290 paket.
3. Bevara den semantiska uppdelningen mellan konventionella 2D-ytor, fiskerätt, 3D och outrett; behandla inte alla planimetriska skärningar som fel.
