# SAT-FUSION-T1H – syntes och protokollkandidat före verklig data

**Datum:** 2026-12-26. **Bas:** main `37b1e139f480c18d9172d384dc4eca84049214e3`, [#2486](https://github.com/dahlinrobert-lgtm/Skog/pull/2486) merged. **Status:** dokumentationscheckpoint, inte fryst verklig körintention, datatillstånd, utvärdering eller V1-aktivering. Ägaren godkände fortsatt T1H-arbete; T2/T3 kräver separata beslut. Ingen ny källa eller verklig rasteråtkomst. Underordnad befintligt [SAT-LASER-16C](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md).

## 1. Syntes – resultat som måste bevaras

Alla mått nedan är rapporterade för konstruerade experiment; olika stöd, enheter och urval gör dem inte jämförbara som ett gemensamt benchmark. Upprepade fall/frön är inte oberoende skogsobjekt. Ingen fysisk detektionsgräns, upplösningsvinst, verklig klassaccuracy eller bevisad kommersiell nytta.

| Etapp | Positiv mekanismindikation | Negativt resultat och beslutskonsekvens |
|---|---|---|
| [T0](SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md) | Separation mellan signal, fraktion och lokalisering; geometrisk blandningsmodell. | Äldre ortofoto är prior, inte ny observation; resampling är inte ny optisk information. |
| [T1A](SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md) | 10 m korrekt kontrastproxy: fraktions-MAE 6,4725→4,9472 pp. | Felaktig proxy 11,7616 pp; identiska pixelmedel för olika finmasker; stabil kantförskjutning kan ge skenbar förändring. |
| [T1B](SENTINEL_ORTHOPHOTO_FUSION_REFERENCE_QUALITY_T1B_2026-12-26.md) | Grindad prior Q MSE .114541 mot uniform .118929, 1024/3072 giltiga evalrader använder prior. | Q försämras i helt tät skog; ålder/aggregerad diskrepans verifierar inte geometri. Maskade 3072/6144 samtliga evalrader. |
| [T1C](SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md) | Objektmallar kan separera signal när stöden skiljer sig. | Fusions-MSE .095323 mot U .096638 men area-MAE 1,1196 mot .9391 pp; 12 blandade fall accepterade trots skenbar separerbarhet. |
| [T1D](SENTINEL_DRIZZLE_SYNTHETIC_T1D_2026-12-26.md) | Idealiserad divers sampling 5 m D: MSE .032552 mot uniform .045166, 136/504 detaljval. | 16/72 dold temporal förändring accepterade av D; registrerings-/PSF-fel kan passera rank/residual. L 5 m dold förändring sämre än uniform. |
| [T1E](SENTINEL_TEMPORAL_SIGNAL_SYNTHETIC_T1E_2026-12-26.md) | Kontrollnormalisering/tidsstöd minskar syntetiska null-falska (R 545/640, S 186/640). | S 80/80 falska i differential, 75/80 transient; svagaste signal sämre än C; kontrollkontamination/maskning minskar täckning. |
| [T1F](SENTINEL_INJECTION_RECOVERY_SYNTHETIC_T1F_2026-12-26.md) | Låst eval vid gemensamt dev-tak: R/C/S konservativt återfunna 100/769/824 av 3072. | Null-falska 0/15/13 av 512; S differential 13/64, missing S avstår 10402/10752 slotar. Ej exakt FPR-matchning, olika täckning och fördröjning. |
| [T1G](SENTINEL_PRIOR_UNCERTAINTY_SYNTHETIC_T1G_2026-12-26.md) | 2816 fall, 10240 posteriorer; explicit modellberoende areaintervall. | 320/1143 accepterade detaljkartor fel; gemensamt felaktiga priorer kan ge exakt area och fel diagonal. Orienteringsfiltret efter diagnos accepterar 123 konstant positiva kartor utan finpositionsvinst. Ingen fusion slår U i total MSE. |

**Slutsats:** fortsätt i första hand med detektion på native stöd, sedan fraktion på dokumenterad skala och objektsammanställning. Fin detalj är en separat hypotes, inte en följd av bra detektion, rätt area, hög posterior eller flera överensstämmande priorer. T1G:s efterdiagnostiska filter är inte blind validering. Bevara samtliga negativa resultat, rått mätankare och ursprungliga observationer.

## 2. Beslutstabell för forskningsoutput (föreslagen, inte produktkod)

Tre statusdimensioner lagras separat. Signal = tidsserieindikation (inte behandlingsklass); area = ändrad projicerad krontäckningsfraktion, inte avverkad mark, volym eller stamantal; lokalisering = geometrisk detalj utöver sensorstödet. Råa observationer, källa, acquisition range, modellversion, stöd/mask, osäkerhet och reason codes sparas separat. Ingen syntetisk tröskel används som empirisk acceptansgräns.

| Villkor (första tillämpliga felgrind på berörd dimension) | Signal | Area | Lokalisering |
|---|---|---|---|
| Saknad/otillåten input, bruten identitet, otillräcklig mask eller okänd acquisition | HOLD/unknown | unknown | abstain |
| Ofullständig baslinje eller osäker temporal stabilitet/kontroller | abstain | unknown | abstain |
| Giltig men under förregistrerad signalgrind | below_gate (ej bevis för stabilitet) | ingen positiv förändringsskattning | abstain |
| Giltig signal, okänd kontrast/fraktionsmodell | kandidat på native stöd | unknown | abstain |
| Giltig signal + separat validerad fraktionsmodell, tvetydig/felregistrerad prior eller okänd PSF/stöd | kandidat | modellbetingad fraktion + kalibrerad osäkerhet om tillgänglig | abstain |
| Samstämmiga priorer/likelihood men gemensamma fel inte uteslutna | kandidat | som ovan, råankare separat | abstain |
| Framtida oberoende validerad lokalisering, rättigheter och frozen policy passerar | forskningskandidat | som ovan | endast privat experimentell modellgrid, ingen release här |

Oavsett rad: inget kundlarm, ingen skarp geometri, ingen historisk backfill eller borttagning baserad på ofullständig observation. Nodata aldrig noll. Ej bedömbart, invalid receipt, below_gate och stabil oberoende referens är olika dispositioner. Gallring/plockhuggning/kalavverkning kräver separat verifierad klasssemantik; blandad, storm, annan förändring och okänd typ stannar explicita och särredovisas. Första baslinjen får inte generera historiska larm.

## 3. Protokollkandidat T3 – lås före utfall

Detta är en **versionerad förregistreringsmall** med fasta designprinciper men inte en signerad eller externt tidsstämplad verklig förregistrering. T2 ska först lösa metadata/rättigheter. Inga verkliga AOI, data, numeriska acceptanströsklar, resursbudget eller behörigheter beslutas här.

1. **Population och scope:** återanvänd [Luleå/Boden scope](SENTINEL_ORTHOPHOTO_LULEA_BODEN_PILOT_SCOPE_2026-12-18.md): 2580/2582, granskat kustmask-/skogsfält, rapporterade ankare 2022–2025, as-of 2026-12-18, minus 60/plus 360 dagar, senaste ankare 2025-12-22, max fem potentiella positiva och fem matchade potentiella kontroller. Ingen expansion/ny nominering. Planerade anmälningar (692/939 tidigare) är inte utförda positiva; verifierat lokalt utförd-arkiv endast kandidatram, inte facit. Bevara grupp- och shortfall-ledger utan ersättning utifrån bildtillgång/resultat. 5+5 är feasibility, inte tillräcklig validering.
2. **Observationslinje:** nativ Sentinel A (10/20 m bandstöd redovisas separat); B=A+för-event ortofoto; C=A+för-event laser; D=A+B+C utan dubbelräkning av beroende features. Samma förhandsvalda grupp/window/prediktionscutoff; redovisa gemensam giltig del och alla planerade grupper. Ingen efter-event prior, ingen tuning på eval, inga förhandsvalda fördelaktiga scener. Kandidat E (super-resolution) separat HOLD. Freeze band/stöd, samregistreringsmätning, PSF/halo, mask/nodata, moln/snö, terräng/skugga, spektral harmonisering, acquisition range och mosaikproveniens; om okänt avstå berörd dimension.
3. **Separat truth och custody:** två behöriga blindade granskare, oberoende före/efter-inhämtning eller fältbevis som inte använts i A–D. Positive intervall helt inom fönstret; stabil kontroll ska bracketa hela fönstret. Bevara motsägelser och indeterminate. Modellutveckling/kalibrering/holdout på disjunkta fysiska/acquisition/dependency-grupper enligt 16C, inte pixlar. Förseglad holdout med separat custodian och one-shot receipt före exekvering; 0/0 verkliga oberoende etiketter enligt 16C. Ingen holdout körs inom T1H.
4. **Stress- och ablationsplan:** native stöd vs skalfördelning; current/stale/conflicting/shared-wrong prior, maskat/missing, geometrisk förskjutning/PSF, inomfönsterförändring, säsong/differential, tillfällig signal, kontaminerade kontroller, stabil kant, samma area/olika position. Negativa kontroller först, förhandsfixerade scenarier och policy; verkliga strata med otillräckligt stöd markeras unknown, syntetiska injektioner rapporteras separat. Ingen automatisk fallback till ny provider eller valfri bild.
5. **Rapport:** per grupp, metod och förhandsstratum: alla planned, selected, eligible, reference supported/unknown, prediction invalid/missing/abstain/below_gate/kandidat; reconcile nämnare. Signal klassvis recall/precision, stable/challenge alert rate, tid till observerad signal (inte faktisk eventtid), täckning; area fraktions-MAE/bias och intervalltäckning/bredd mot oberoende fraktionsreferens på samma stöd; lokalisering separat gräns-/överlappsfel på godkänd grid mot oberoende finreferens samt fel bland accepterade och täckning bland alla eligible. Ingen finreferens = unavailable, inte perfekt eller noll. Rapportera både villkorade och end-to-end nämnare, mät osäkerhet på oberoende gruppnivå och inga populationstal från 5+5. Design, estimator, numeriska gränser och minsta denominators måste beslutats före större T4-utvärdering enligt 16C.
6. **Låsmanifest före verklig körning:** exact commit och kod-/konfig-/produkt-/data-/frame-/split-/mask-/referens-/protokollhash, cutoff och acquisition range, deduplicering/dependency-ledger, rättighetsbeslut, budget/lagring/runner, ägardisposition med expiry och one-shot scope, blind custody, förhandsbeslutade mått och avståenderegler. Saknad/otydlig pin, obehörig data, bruten receipt, överskriden budget, saknad stratum/otillräckligt stöd eller icke-reconcilerade counts = HOLD. Ingen retry, ändring av gräns eller produktaktivering utan separat beslut.

## 4. T2 – konkret kvarstående inventeringsfråga (metadata-only)

Föreslå exakta produkt-/scopefrågor först; ingen faktisk plan eller anropsbudget godkänd här.

| Källa | Metadata som måste verifieras | Separata rättighetsfrågor |
|---|---|---|
| Sentinel/CDSE och Satmosaik (skilda produkter) | produkt/processing baseline, band/native grid, datum per scen eller mosaikbidrag, mask/PSF/registrering/täckning och proveniens | tillgång, lokal lagring/beredning, analys, härledda produkter och visning |
| Ortofoto Lantmäteriet | exakt produktvariant/edition, faktiskt fångstdatum/intervall och seamline, historisk coverage, GSD/CRS, geometri-kvalitet | faktisk Skogssikt-behörighet och tillämpliga villkor för analys/träning/retention/härledda resultat/kommersiell kundvisning; inte anta från katalog |
| Laser/skanning | exakt produkt/scan/omdrev, acquisition range, grid/CRS/datum/vertical datum/upplösning, överlapp/distinkta leveranser, QA | befintlig transport-/isoleringsgrind, analys/retention/derivat/visning och specifik användning som input eller independent truth |
| Administrativt kandidatunderlag/kontroller | exakt källa, semantik, snapshot/identitet, datum, täckning, grupper | tillåtna lokala läsningar och derivat, separat från oberoende referens och kundrättighet |

T2 ska endast ge sanerade metadata- och rättighetsstatusar (verified/unknown/denied), ingen pixel-, archive-/rasterhämtning eller produktionsåtkomst. Exakta dokument/editioner och evidens, endpoint/identity, begränsning, kostnad och ägarbeslut före extern request. Rättighetsfrågor är öppna frågor, inte juridiska slutsatser. T3 kräver separat uttryckligt tillstånd för exakt data, körplats, custody, lagrings-/kostnadshölje och oberoende referens. T4 större utvärdering och T5 eventuell release separat 16C-grindar.

## 5. Handover och verifieringsgräns

T1H är en separat dokumentationscheckpoint för fortsatt arbete; central AI_HANDOVER.md lämnas oförändrad på grund av aktuellt överlapp med #2487 och äldre öppna PR (bl.a. #1157/#1168/#1223). Samordnad central append efter konfliktpreflight. SOURCE_STATUS/DATA_OVERVIEW lämnas oförändrade då inga faktiska källobservationer eller arkitektur-/produktstatus ändras. Nästa: efter merge välj ett **T2 metadata-only scopeförslag** med exakta existerande produkter och dokumenterade återstående rättighetsfrågor samt separat ägargodkännande innan verklig åtkomst. Tidigare 5+5, 2022–2025, 60/360, FTPS/native, raster-, identitets-, lagrings-, rättighets- och kund-HOLD oförändrade. Inga nya workflows, externa paket, provideranrop, dataset, Azure, kostnader eller kundvisning.

### Läsgrund (Git blob-identiteter observerade i main)

- [SENTINEL_DRIZZLE_SYNTHETIC_T1D_2026-12-26.md](SENTINEL_DRIZZLE_SYNTHETIC_T1D_2026-12-26.md) – `ab28edf0ce09e57546c0fd7c7de86b3c95efaeb5`
- [SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md](SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md) – `4be96514293e30334f7621fba3b6d745d4872629`
- [SENTINEL_TEMPORAL_SIGNAL_SYNTHETIC_T1E_2026-12-26.md](SENTINEL_TEMPORAL_SIGNAL_SYNTHETIC_T1E_2026-12-26.md) – `1bcbd8aa1cf34862f9be3c745138452a29f69d65`
- [SENTINEL_ORTHOPHOTO_FUSION_REFERENCE_QUALITY_T1B_2026-12-26.md](SENTINEL_ORTHOPHOTO_FUSION_REFERENCE_QUALITY_T1B_2026-12-26.md) – `5399e056265563507c1541614844fd8f343675a7`
- [SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md](SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md) – `2f369383ff5e93d99f17e05b507b07ddae7dbb7f`
- [SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md](SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md) – `4f5125cad598e9207c96fd3321eca3da8922f4a3`
- [SENTINEL_INJECTION_RECOVERY_SYNTHETIC_T1F_2026-12-26.md](SENTINEL_INJECTION_RECOVERY_SYNTHETIC_T1F_2026-12-26.md) – `ccfe21923beb133c1859b06a0999b8785ce22326`
- [SENTINEL_PRIOR_UNCERTAINTY_SYNTHETIC_T1G_2026-12-26.md](SENTINEL_PRIOR_UNCERTAINTY_SYNTHETIC_T1G_2026-12-26.md) – `03a997160339b075b23bef2b8e1b85b72d171384`
- [SENTINEL_ORTHOPHOTO_LULEA_BODEN_PILOT_SCOPE_2026-12-18.md](SENTINEL_ORTHOPHOTO_LULEA_BODEN_PILOT_SCOPE_2026-12-18.md) – `fb720b3a48474cd71f17003b2011b31f701b6e35`
- [SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md) – `fc7deefca338863c872cc3d1e6f0bf4f51a9e9f2`
