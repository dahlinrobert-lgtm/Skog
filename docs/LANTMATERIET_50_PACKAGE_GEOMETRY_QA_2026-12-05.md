# Lantmäteriet – komplett geometrisk QA av 50 kommunpaket

**Kördatum:** 2026-12-05  
**Resultatmapp i OneDrive:** `Skogskoll/lantmateriet/geometry-qa-shapely-2.2.0-20261205-211226`  
**Sammanställning:** `batch_summary.csv`  
**Omfattning:** 50 kommunala ZIP-paket i `validation-sample`

## Sammanfattning

Den fullständiga batchkörningen slutfördes för samtliga 50 förväntade kommunpaket. Varje paket kördes i en separat Python-process med QA-modulen från lokal checkout av `main` och den versionslåsta miljön.

| Kontroll | Resultat |
|---|---:|
| Paket i urvalet | 50 |
| Paket med exit code 0 | 50/50 |
| Strukturell status `complete` | 50/50 |
| Geometrisk status `complete` | 50/50 |
| Ogiltiga geometrier | 0 |
| Geometritypsavvikelser | 0 |
| Icke-enkla linjer | 12 |
| Paket med minst en icke-enkel linje | 11 |
| `registerenhetsomradesyta`: positiva arealöverlapp | 15 271 par |
| `traktyta`: positiva arealöverlapp | 40 par |
| Summerad processtid | 541,4 sekunder (cirka 9 minuter) |

Överlappstalen är summan av paketvisa kontroller. De är **inte** resultatet av en nationell overlay mellan kommunpaket och ska inte tolkas som antal unika nationella objekt eller gränsöverskridande överlapp.

## Körmiljö och reproducerbarhet

- Python 3.12.
- NumPy 2.3.5.
- Shapely 2.2.0.
- QA-kraven kommer från `requirements-lantmateriet-qa.txt` (Git blob SHA `0a58d5231e7c98c968823555ba39f3b98c2247fd`).
- Körmodul: `scripts.audit_lantmateriet_fastighetsindelning_geometry`.
- QA-modulens Git blob SHA i `main`: `30bebf37165ebe734118141cb1796cd4ff57dff8`.
- Körningen startades med den versionslåsta venv-tolkens exekverbara sökväg och `python -m`; ingen aktivering av venv krävdes.
- Batchen kontrollerade att urvalet bestod av exakt de 50 förväntade kommunkoderna innan den startade.
- Varje paket kördes i en egen process och fick en separat JSON-rapport och logg.

Detta är en lokal datakörning av modulen från `main`, inte en GitHub Actions-körning av de 50 dataleveranserna. GitHub Actions-workflowen kör syntetiska tester och ersätter inte denna data-QA.

## Överlapp – tolkning

Koden räknar par vars geometriska skärningsarea är strikt större än 0,01 m². Gränsen är en **analysparameter**, inte en officiell tolerans från Lantmäteriet.

Överlapp är diagnostik, inte automatiskt ett fel. Särskilt objekttyper, outrett-information, fiskerätt och 3D-objekt kan påverka tolkningen. De summerade talen nedan får därför inte användas som automatiskt underlag för reparation, borttagning eller deduplicering.

De fyra paket som saknade full överlappskontroll i den tidigare preliminära körningen är nu kompletta:

| Paket | `registerenhetsomradesyta` | `traktyta` | Tid (s) |
|---|---:|---:|---:|
| KN0980 | 137 | 19 | 137,1 |
| KN1480 | 1 825 | 0 | 36,1 |
| KN2182 | 26 | 3 | 10,6 |
| KN2514 | 0 | 0 | 26,1 |

KN0980 tog längst tid i batchen (137,1 sekunder), följt av KN2580 (57,2 sekunder). Samtliga fyra tidigare ofullständiga paket nådde ändå `geometry_status=complete`.

## Icke-enkla linjer

Sammanställningen visar 12 icke-enkla linjer i följande 11 paket:

- KN1480: 2
- KN0480: 1
- KN0680: 1
- KN0840: 1
- KN1280: 1
- KN1780: 1
- KN2080: 1
- KN2082: 1
- KN2309: 1
- KN2580: 1
- KN2582: 1

Icke-enkla linjer ska fortsatt rapporteras och undersökas, inte repareras automatiskt. Batchens CSV innehåller antal, inte fullständiga feature-ID:n; dessa finns i respektive paketrapport.

## Paketvis resultat

Antalet överlapp är paketvisa positiva arealöverlapp över analysparametern 0,01 m². Tiderna är rapporterade sekunder från batchens sammanställning.

| Paket | `registerenhetsomradesyta` | `traktyta` | Icke-enkla linjer | Tid (s) |
|---|---:|---:|---:|---:|
| KN0980 | 137 | 19 | 0 | 137,1 |
| KN1480 | 1 825 | 0 | 2 | 36,1 |
| KN2182 | 26 | 3 | 0 | 10,6 |
| KN2514 | 0 | 0 | 0 | 26,1 |
| KN0114 | 17 | 0 | 0 | 2,6 |
| KN0123 | 2 999 | 0 | 0 | 5,0 |
| KN0183 | 41 | 0 | 0 | 1,2 |
| KN0187 | 220 | 0 | 0 | 2,4 |
| KN0331 | 38 | 0 | 0 | 3,9 |
| KN0461 | 32 | 0 | 0 | 2,6 |
| KN0480 | 79 | 1 | 1 | 6,8 |
| KN0482 | 56 | 0 | 0 | 3,8 |
| KN0488 | 95 | 1 | 0 | 2,9 |
| KN0582 | 632 | 0 | 0 | 5,0 |
| KN0584 | 6 | 0 | 0 | 1,7 |
| KN0586 | 33 | 0 | 0 | 4,2 |
| KN0680 | 819 | 0 | 1 | 16,1 |
| KN0684 | 218 | 0 | 0 | 3,4 |
| KN0765 | 119 | 0 | 0 | 4,5 |
| KN0834 | 3 | 0 | 0 | 2,5 |
| KN0840 | 22 | 1 | 1 | 8,5 |
| KN1082 | 227 | 0 | 0 | 7,1 |
| KN1276 | 4 | 1 | 0 | 3,0 |
| KN1280 | 732 | 0 | 1 | 16,0 |
| KN1284 | 161 | 0 | 0 | 6,1 |
| KN1380 | 49 | 1 | 0 | 11,3 |
| KN1421 | 127 | 0 | 0 | 7,4 |
| KN1444 | 116 | 0 | 0 | 1,4 |
| KN1461 | 0 | 0 | 0 | 4,9 |
| KN1472 | 278 | 0 | 0 | 2,4 |
| KN1473 | 251 | 0 | 0 | 2,9 |
| KN1780 | 127 | 2 | 1 | 10,7 |
| KN1783 | 3 | 0 | 0 | 4,8 |
| KN1880 | 300 | 5 | 0 | 12,4 |
| KN1884 | 415 | 0 | 0 | 3,0 |
| KN1904 | 93 | 0 | 0 | 1,8 |
| KN2029 | 1 786 | 0 | 0 | 10,2 |
| KN2034 | 173 | 0 | 0 | 6,4 |
| KN2080 | 1 532 | 0 | 1 | 13,0 |
| KN2082 | 1 024 | 0 | 1 | 5,7 |
| KN2282 | 64 | 0 | 0 | 10,2 |
| KN2309 | 45 | 0 | 1 | 5,9 |
| KN2326 | 14 | 0 | 0 | 5,9 |
| KN2380 | 21 | 1 | 0 | 7,8 |
| KN2409 | 2 | 0 | 0 | 3,9 |
| KN2418 | 0 | 0 | 0 | 1,9 |
| KN2506 | 11 | 3 | 0 | 8,5 |
| KN2580 | 41 | 2 | 1 | 57,2 |
| KN2581 | 87 | 0 | 0 | 14,9 |
| KN2582 | 171 | 0 | 1 | 7,7 |
| **Summa** | **15 271** | **40** | **12** | **541,4** |

## Avgränsning och dataskydd

- QA:n är read-only. Käll-ZIP och GeoPackage ska bevaras oförändrade.
- Ingen geometri har reparerats, unionerats, förenklats eller deduplicerats.
- Ingen import, Azure-skrivning, retention/gallring eller kundpublicering har utförts.
- `objektidentitet` är inte en global dedupliceringsnyckel.
- Resultatet bedömer inte kommersiella rättigheter eller rätt att visa data för kund. Den separata rättighetsgrinden för Lantmäteriets data kvarstår.

## Kvarstående arbete

1. Gå igenom feature-nivån för de 12 icke-enkla linjerna i respektive JSON-rapport.
2. Granska representativa överlapp och semantiska grupper i paket med många överlapp, särskilt KN0123, KN1480, KN2029 och KN2080. Inga automatiska rättningar.
3. Bedöm om 50-paketurvalet ger tillräckligt underlag för nästa QA-urval. Utöka inte till nationell bearbetning eller kundvisning innan rättighetsfrågan och urvalsmodellen är hanterade.

