# Historisk CRS – arkivkedjans evidens, 2026-12-13

Efter mergad #1381 är separat-körningsparitet verifierad, inte historisk CRS. GitHub contents på main listar fem daterade gzip-payloads. Historiska publiceringscommits och monitorblobbar:

| Snapshot | Publiceringscommit | Monitorblob |
|---|---|---|
| 20261024T225743Z | 93c63914f20342ea78eacf79e60aa71b22b1d459 | 02e3c99d4b31d6c336c256f025a7da42b5b66937 |
| 20261101T120245Z | 2ed54a04b5128b05199418bce4b3f4f13435a164 | 02e3c99d4b31d6c336c256f025a7da42b5b66937 |
| 20261128T124344Z | 252be51b5b0eb1c9d1f94e4b116e5835b76950d2 | f3c7ff8051c1e31d99ffadc7955be37799a1f61e |
| 20261129T001104Z | 26e703d6d2a467cb5ac7e0202b5e82fbb18c840c | se faktisk run nedan |
| 20261202T180727Z | 231ea02063779015263bd3b55af908cdb68fb551 | se tidigare CRS-rapport |

De tre första publiceringscommittens monitorfiler begär outSR=4326 och f=geojson i ordinarie och ID-retry-frågor. Detta är kod vid publicering, inte ännu verifierad faktisk exekveringscommit. Historiskt manifest för 29 november anger run 46205050488, success, head b83c4f01fb9d3a67d330972c3f400ed880946fbd, monitorblob c56903dc46c929058664889949df6afa65735fab: outSR=4326, geojson, JSON-fallback och ID-retry. Manifest: 133392 features, stabil dubbel inventering, 534/534 batchdiagnostikposter geojson, noll ID-retry. GitHub listar inga kvarvarande artifacts för run. För 2 december se NATIONAL_HARVEST_AZURE_PROJECTION_CENSUS_RUN3_CRS_PROVENANCE_20261213.md (536 geojson-diagnostikposter, faktisk exekveringscommit verifierad).

Arkivets delta kan återanvända tidigare features. Fem filer i katalogen betyder inte att alla fem är förfäder till fryst head. Payloads har inte öppnats i denna granskning; exakt base_snapshot-kedja och ursprung per kvarvarande feature är ännu inte inventerade. Tidigare audit rapporterade två fulla och tre delta. Request-parametrar och diagnostik är stödjande evidens, inte bevarad respons-CRS. historical_crs_verified=false, serving_approved=false.

Nästa steg: separat offline read-only inventering av faktisk base_snapshot-kedja och aggregerat featureursprung, bind till canonical SHA och historiska exekveringscommits; sök bevarade originalsvar eller daterat tjänstekontrakt. Ingen ny nationell replay, källserverkontakt, Azure-skrivning eller produktionsändring. Gemensamma MD-filer lämnas orörda för att undvika parallella konflikter; samordnad handover återstår.
