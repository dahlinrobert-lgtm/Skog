# SAT-FUSION-T2C.1 – verifierad historisk metadata och acquisition-beroenden

**2026-12-27.** [#2497](https://github.com/dahlinrobert-lgtm/Skog/pull/2497) verifierad mergad vid `50f1d3e17bb34a9998e8f7dadae01054a93d8d80`; publiceringsbas `cd6a224a04378f80f239d89d8821e3e8ffdbdfa2` efter #2498 (PM-035 handoverappend, berörda Sentinel- och källblobbar oförändrade). Två separata ägar-go: (1) identitets-/tillgänglighetskontroll högst tre read-only anrop, två faktiskt använda; (2) exakt denna ZIP, verifiering och isolerad offlineanalys, separat dokumentations-PR. Inte ny provideråtkomst, inte generell rättighets- eller lagringsauktorisation. Underordnad [T2C](SENTINEL_FUSION_READINESS_T2C_2026-12-27.md) och [T2B2](SENTINEL_FUSION_SOURCE_RECEIPTS_T2B2_2026-12-27.md)/[T2B3](SENTINEL_FUSION_COMBINATION_STRESS_T2B3_2026-12-27.md).

## 1. Byte- och provenance-kvitto

| Fält | Observerat |
|---|---|
| Run | [48168845095, #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095), completed/success, commit `b18e0b5b7af094a3c37d15624465f04a58ce1644`, main enligt artifact-run binding |
| Artifact | [16221532782](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48168845095/artifacts/16221532782), sentinel-planned-harvest-stac-metadata-report; metadata: expired=false vid kontroll, expires_at 2027-01-07T21:48:44Z |
| ZIP | 79 050 bytes; GitHub-registrerad och oberoende lokalt beräknad SHA-256 exakt lika: `9c3d955352d6bfbf12e29bdbef994db2fdac2b128a38d7c7ac15bbe55b418bfa` |
| Member | exakt en `sentinel-planned-harvest-stac-report.json`, 891 850 bytes, SHA-256 `4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96` |
| Report | schema_version 1, complete; source_snapshot_id 20261202T180727Z, state SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325` matchar historisk anmälningssnapshot i [metadataanalys](SENTINEL_METADATA_ANALYSIS.md) |

Exakt ett connector artifact-download, efterföljande materialisering av samma returnerade filreferens i isolerad arbetsyta. Max 79 051 lästa byte för fail-closed jämförelse, exakt 79 050 observerat; ingen annan artifact, inga reruns. En exakt namngiven, okrypterad medlem läst in-memory (max 1 000 000 bytes), CRC kontrollerad av ZIP-läsaren, ingen extraction till fil. UTF-8/JSON strict duplicate-key och nonfinite-constant rejection. SHA-verifiering före analys; lokalt anropad Python stdlib, ingen installation. Ingen egen aktuell provider-/källauthenticitet eller faktisk rättighetsverifiering; digest är byteidentitet, inte signatur. Rå ZIP/JSON, event-/item-ID-listor, bbox och gruppnycklar publiceras ej; separat approval krävs för eventuell varaktig rålagring. Tillfällig råkopia rensas efter analys, GitHub-original lämnas orört.

## 2. Aggregat från faktiskt offline lästa bytes

Fem distinkta anmälningshändelser (Luleå 3, Boden 2), 5/5 metadata_inventory_complete, deklarerade event-/kommunsummor stämmer. **Inte completed-harvest eller oberoende kontrollram**. Alla fem ankare är `provisional_incoming_plus_42_days` (äldre heuristik).

| Kontroll | S1 GRD | S2 L2A |
|---|---:|---:|
| Item-rader (event/collection) | 256 | 232 |
| Distinkta item-ID över alla fem event | 184 | 232 |
| Item-ID observerade i mer än ett event | 72 | 0 |
| Acquisition-grupprader | 253 | 198 |
| Distinkta group-ID över alla event | 176 | 145 |
| Group-ID observerade i mer än ett event | 77 | 53 |
| Individuella footprint-mått rapporterade | 256 | 232 |
| Individuellt rapporterad 100% footprint | 254 | 232 |
| Rapporterad 100% group union | 253 | 198 |
| Acquisition timestamps med timezone | 256 | 232 |
| Publication timestamps med timezone | 256 | 232 |
| Publication timestamp före acquisition | 174 | 0 |
| Katalogsidor rapporterade | 5 | 5 |

Per collection: 5/5 item-count och group-count reconciled, 5/5 item-ID och group-ID unika inom event/collection, 5/5 group item-count summerar item-count, 5/5 collection complete. Alla 488 items har giltigt formaterad geometry SHA-256, numeriskt ordnad ändlig bbox, item ID/platform, processing-version, measured footprintstatus och area/coverage-aritmetik (absolut tolerans 0,0002 procentenheter). Alla 451 grupprader har measured unionstatus och noll invalid items. **Unionens faktiska geometri omberäknades ej**: rapporten håller hash/bbox och härledda areor, inte exakt footprintgeometri. Samtliga safety-fält i rapporten: metadata_only true, asset_requests=0, raster_downloads=0, archive_modified=false, azure_writes=0, customer_publication=false. Detta är rapportens historiska flaggor, inte en oberoende nätverkslogg.

S2: 232/232 numeriska scene-cloud i [0,100], 47/232 <=20%, median 68,8209295%. Det är scenmoln, ej användbar pixel-/AOI-kvalitet. 198/198 group acquisition_date matchar UTC-dag från acquired_at; 5/5 event har grupper båda sidor om sitt provisoriska anmälningsankare (58 före, 140 på/efter). Detta är *inte* kvalificerad före/efter receipt enligt T2B2; ingen verklig earliest_change_limit, prediktionscutoff eller oberoende label. S1: 174/256 item-rader med publication timestamp tidigare än acquisition; minsta observerade differens cirka -5 095 s. Fältsemantik/leverantörsproveniens olöst, inte bevis om faktisk tillgänglighet eller felorsak. Även S2:s 232/232 timestamps i rätt ordning är inte bevis om historisk första tillgänglighet.

## 3. Faktiskt observerad beroenderisk – prioritet för A

S2-grupprader jämfördes lokalt per event mot räknaren av item (acquired_at, platform); 5/5 exakta multiplicitetssummor. Group-ID och denna nyckel är bijektiva i rapporten: 198 grupprader -> 145 distinkta nycklar, 92 förekommer i ett event och 53 i två olika event (92 + 2×53 = 198). Två av tio eventpar delar minst en sådan grupp. Inga S2-item-ID återanvänds över event, så kontroll som bara tittar på item-ID skulle missa detta observerade gemensamma acquisition-mönster. Använd inte 198 som oberoende observationer och inte heller 145 som verifierat statistiskt oberoende n. Nyckeln är rapportens observerade gruppering, inte komplett fysisk acquisition-lineage över alla framtida källor.

**Konsekvens:** vid framtida 5+5, frys geografiskt frame/seed och ursprungliga dependency-regler före imagery discovery. Efter metadata discovery redovisa faktiska group-collisions över input-slot/phase/reference, även om item-ID skiljer; retain paired denominator och unresolved dependencies. Ingen coverage-styrd ersättning av valda slots. Planera grouping/holdout med källlineage, inte bara unika katalogposter. Ortofoto/laser/Satmosaik och referenser separata; ingen riktig modellkörning eller utvärdering.

## 4. Nästa gate

T2C.1 byte-/strukturdelen genomförd. Historisk metadata har användbara typed fält (acquired_at/platform, item/group IDs, bbox/hash, reported coverage, scene-cloud, processing-version och historiska page-count/status), men saknar verifierad faktisk 5+5 area-/lineage-/tids-/rights-bindning. Återanvänd insikten, inte gamla anmälningshändelser som positiva/kontroller. Ingen ny providerprobe eller generell extra synthetic suite.

Kritisk väg nu: separat ägar-go för privat lokal frameberedskap (exakta completed-harvest/gränsoriginal och tidigare identitetsbevis; kustmask, safe topology runtime, oberoende historisk skogsram, strata och kontroller). Börja med ägarens uppgift om befintliga lokala kopior; ingen ny läsning från privat dator utan exakt scope. Först därefter frozen 5+5, sedan ny separat scope/pins/read-budget/rights för CDSE S2 metadata-only enligt T2C. 0 valda slotar, 0/0 verkliga oberoende etiketter; 2022–2025, 60/360, F03/F04/native/Satmosaik/FTPS/raster/rights/kund-HOLD kvar.

Dokumentär verifiering: alla tre centrala main-dokument omlästa, 23 öppna PR och fulla ändringslistor kontrollerade, nio äldre handover-överlapp; separat checkpoint i stället för central append. SOURCE_STATUS/DATA_OVERVIEW oförändrade: ingen ny källa eller arkitektur. Lokala offlinekontroller utförda på exakt bytes, ingen ny kod-/workflowändring, ingen hosted CI påstådd, inga provideranrop/Azure/raster/kundvisning eller kostnadsåtgärder.