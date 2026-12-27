# SAT-FUSION-T2B.2 – källspecifika syntetiska receipts och tidspolicy

**2026-12-27.** [#2491](https://github.com/dahlinrobert-lgtm/Skog/pull/2491) merged, base `8dd1b7834a2ad99ec5a568846cfa9eae3bb0316e` efter parallell #2492. Fortsätter [T2B.1](SENTINEL_FUSION_METADATA_MATCH_T2B1_2026-12-27.md). Endast in-memory fixture, ingen källa/geometry/real input, rättighets- eller utvärderingsauktorisation.

## Reducerare

Ny [receipt bridge](../scripts/sentinel_fusion_source_receipts_synthetic.py) återanvänder exakt befintliga kustslot/window, T2B1 scope/match och ortofoto observation/interval. Separat canonical policy digest binder sorterad full roster och en syntetisk earliest_change_limit + prediction_cutoff per slot; samma policy för matchade kontroller, inom befintligt 60/360-fönster och fast as-of. Gränser är påhittade och rapporterat ankare är endast planeringsseparator, inte händelsesanning. Acquisition date cutoff är inte bevis för när produkten faktiskt blev tillgänglig. Hash binder scope/policy, inte signatur, autentisk receipt, verklig kronologi eller byte-attest.

| Källa / fiktiv receipt | Normalisering |
|---|---|
| Sentinel-2 pair | Distinkta hypotetiska acquisition-ID, ordnade datum, båda footprints, confirmed acquisition days; tidig observation inom fönstret och strikt före earliest_change_limit, senare vid/efter anchor och senast prediction_cutoff. Disjoint/unknown/partial synliga; full footprint inte pixelvaliditet. |
| Ortofoto input | Återanvänder observation() för contributor range/full coverage/complete inventory/confirmed days och exakt fixture-area. Senaste contributor måste vara strikt före earliest_change_limit, inte dominant day; ofullständigt underlag unknown. |
| Laser input | Scan- och delivery-ID, normaliserat scan-day interval, footprint och date-association flag; senaste scan före earliest_change_limit. Ingen slutsats om verklig scan/leverans eller faktisk jämförbarhet. |
| Satmosaik benchmark | Separat benchmark-only roll, inte A–D input: explicit hypotetisk pixel-date provenance och geografisk QA; intervall inom planeringsfönster, får ligga efter prediction cutoff som just historisk jämförelse. Ingen ProductionDate→acquisition fallback. |

Typed receipt får inte byta source payload, slot/group eller policy; unik radreceipt, inga duplikata slot/source; tidigare T2B1 cap 10 slotar, 4 källor, missing/unfilled i nämnare. Rights fortsatt explicit fixture-status och verifieras inte. Derivation ger normaliserade rows till T2B1, aldrig importerad caller-supplied qualified status. Avsaknad av receipt räknas missing; malformed input stoppar hela fixture, inga utelämnade rader eller fallback. Separat source_roles i rapporten; kvalificerad benchmark är inte input- eller modellgodkännande.

## Referensspår (inte del av inputmatris)

En separat typed ortofoto-reference receipt per slot använder befintlig review_synthetic_intervals() och dess rollbestämda hela contributorintervall: positivt fönster, exakt control-bracket för hela fönstret. Referensens area måste matcha slot. Samma capture-ID i något ortofoto-input (även unresolved) och referens gör intervallet unresolved. Reference after-cutoff är tillåtet som senare facit, aldrig som pre-event input. Referensresultat och saknade reference-slotar separat från matchmatris; ingen reference rights-check, verklig stability, oberoende label, actual chronology eller eligibility. Globalt input-capture-ID stopp är konservativt, inte fysisk dependency-verifiering; referenser mot varandra, cross-source/alias dependencies och historisk tillgänglighet kräver framtida separat evidens. Ingen härledd sannolikhet/publication.

T2B.3: testa kombinerade motstridiga datum, sparse/delvis footprints, duplicerade/aliasade acquisitions och reference-reference-gruppkoppling; verifiera skillnaden mellan missing/unsupported/unknown och att model-combination coverage inte räknas från benchmark/reference. Använd inte 5+5 som prestandaurval. T2C separat metadata/frame-grind och T3 raster separat.

## Verifiering

Python 3.12.16: 13/13 nya [tester](../tests/test_sentinel_fusion_source_receipts_synthetic.py) och 38/38 tidigare riktade (11 T2B1, 6 scope, 12 ortho, 9 metadataanalys) = 51/51; compile PASS. Nio befintliga kod/test Git blobs verifierade lokalt mot initial main och oförändrade på ny main efter #2492. T2B1 och SOURCE_STATUS/DATA_OVERVIEW oförändrade; AI_HANDOVER omläst. Metadataanalysen regressionstestad, inte en live source adapter eller anropad som falsk ny slot-coverage. Ingen workflowändring; hosted CI ej verifierad, ny testfil ej påstådd att köras hosted. Central AI_HANDOVER oförändrad p.g.a. nio äldre öppna överlapp; separat checkpoint enligt T2B1. SOURCE_STATUS/DATA_OVERVIEW oförändrade. Inga provider requests, privata filer, pixels, rights, credentials, Azure, kostnader, modellkörning eller kundpublicering. Alla tidigare 5+5, 2022–2025, 60/360, FTPS/native, F03/F04, raster, rights och custody-HOLD oförändrade.
