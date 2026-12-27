# SAT-FUSION-T2B.1 – gemensamt syntetiskt metadata-matchningskontrakt

**2026-12-27.** [#2490](https://github.com/dahlinrobert-lgtm/Skog/pull/2490) verifierad mergad, bas `b332a7ad5beb89481f889604ce1d5cee073ef3eb` efter parallell #2489. [T2A](SENTINEL_FUSION_SOURCE_RIGHTS_MATRIX_T2A_2026-12-27.md) styr vidare arbete. Offline mekanismtest, inte faktisk matchning, rättighetsutredning, urvals-/raster-/utvärderingsauktorisation.

## Inert kontrakt

[Ny modul](../scripts/sentinel_fusion_metadata_match_synthetic.py) återanvänder exakt befintlig [kustslot-validator](../scripts/sentinel_reference_coastal_pilot_scope.py) och dess [60/360-planerare](../scripts/sentinel_window_plan.py): 2580/2582, 2022–2025, as-of 2026-12-18, max 5+5, matchad stratum/ankare, unika beroendegrupper och hypotetisk containment. Ingen ny geografisk geometri-/urvalsmotor. En fast canonical scope SHA-256 över hela sorterade slot-roster, fönster, as-of och fyra interna källetiketter binder varje in-memory fixture-rad till samma roster (inte signatur, autentisering, fryst verklig intent eller källa). Fyra interna fixture labels för S2, vanlig ortofoto, trädhöjd och Satmosaik; inte provider collection-ID/endpoint eller produktidentitetsverifiering. Sentinel-1 reserv.

Strikt typed rad med slot, grupp, digest, source, unik receipt/evidence-token, metadata-status, coverage, temporal, acquisition semantics och rights. Ingen URI, raw payload, geometri eller after-observation i denna modul. Matchgrind läser endast de hypotetiska normaliserade flaggorna, kan inte verifiera verkligt datum/stöd/rättighet eller faktisk pre-event dataavailability. Temporal matched kräver uttrycklig syntetisk acquisition-semantik. Metadata missing/invalid med andra positiva påståenden nekas. Scope mutation, fel grupp, okänd slot/källa, duplikat, fel enum/typ och överbudget nekas; en per slot/källa plus explicit missing för frånvarande rad. Evidence-ID är radkvitto, inte acquisition-ID och inte bevis för fysiskt oberoende.

| Disposition | Betydelse i fixture |
|---|---|
| not_selected | Oifylld planerad slot; count per källa |
| missing/invalid | Saknad rad eller deklarerat saknat/ogiltigt metadata; ej verklig databristsignal |
| unknown | Metadata finns men stöd okänt |
| unsupported | Deklarerat disjoint, temporal conflict eller denied; explicit skild från unknown |
| candidate_overlap | Hypotetiskt överlapp men minst en ofullständig grind |
| qualified_metadata | Full hypotetisk coverage, matched temporal, confirmed fixture semantics och fixture_allowed; inte real quality eller P |

Varje källa har exakt 10 planerade slotar, en utfallsrad per vald slot, utöver not-selected count. Alla nämnare reconcileras, inga tysta bortfall eller substitut. Sorteringsinvariant resultat. Alla faktiska selection/coverage/date/rights/reference/evaluation/customer flags false, source requests 0. Ingen auto-klassificering eller kundhändelse/alert. Inte ens full synthetic match godkänner real access/asset.

## Återanvändning och nästa steg

Befintlig [ortofoto-intervallvalidator](../scripts/sentinel_reference_orthophoto_intervals.py) är ett separat **referens**-parschema; får inte per automatik användas som pre-event inputregel i A–D. Befintlig [Sentinel metadataanalys](../scripts/analyze_sentinel_metadata_inventory.py) hanterar äldre report/scene cloud och union footprint, inte pixelmask eller faktisk ny slot-bunden evidens. Båda granskade och regressionstestade oförändrade, inte anropade av den nya abstrakta bridgen. T2B.2: bind konstgjorda källspecifika receipts till normaliserade dispositionsrader och skilj input cutoff från oberoende reference bracket; T2B.3: stressa motstridiga datum, delvis täckning och gemensamma beroenden. Ingen anpassning mot verkliga källpayloads eller ny generisk säkerhetskedja utan behov. T2C först efter separata verkliga metadata-/frame-gates; 5+5 feasibility ej accuracy. T3 raster separat.

## Verifiering

Python 3.12.16: 11/11 nya [tester](../tests/test_sentinel_fusion_metadata_match_synthetic.py); 6/6 kustslot, 12/12 ortofoto-intervall, 9/9 metadataanalys = 38/38 totalt. Compile PASS. Exakta sju befintliga kod/test Git blobs lokalt verifierade mot initial main och oförändrade på ny main efter #2489. Ingen workflowändring; hosted CI återstår och ny testfil är inte påstådd att vara inkluderad i befintliga workflows. Ingen faktisk data, providers, raster, credential, native, Azure, kostnad eller produktändring. Central AI_HANDOVER oförändrad på grund av nio äldre öppna överlapp; separat checkpoint fortsätter T2A/T1H. SOURCE_STATUS/DATA_OVERVIEW oförändrade. Inga verkliga mandat förbrukade/förnyade. Samtliga tidigare 5+5, 2022–2025, 60/360, FTPS/native, F03/F04, raster, rights, custody och kund-HOLD kvar.
