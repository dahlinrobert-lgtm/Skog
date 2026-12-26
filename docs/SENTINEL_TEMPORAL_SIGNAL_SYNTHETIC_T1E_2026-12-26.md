# SAT-FUSION-T1E – astronomiinspirerad tidsserie och referenskontroller

**2026-12-26.** Syntetisk mekanismrepetition, ingen empirisk validering. Bas main `9198f389a0767bd151be0e09e107887c5ca8b358`, [#2482](https://github.com/dahlinrobert-lgtm/Skog/pull/2482) mergad. Fortsätter [T1D](SENTINEL_DRIZZLE_SYNTHETIC_T1D_2026-12-26.md) och [T1C](SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md).

## Syfte och experiment

Differensfotometri och [transitfotometri](https://science.nasa.gov/exoplanets/whats-a-transit/) inspirerar analogin: en svag ljusförändring kan vara tydligare i en sekvens och relativt stabila referensobjekt. Detta är inte en astronomisk algoritmimplementation eller en modell för verkliga Sentinel-band. Inga ortofoto-/laserbytes används. I framtiden skulle deras struktur och datum kunna hjälpa välja jämförbara kontrollbestånd, utan att förutsätta att dessa verkligen förblir stabila.

1 hypotetisk målsignal (nivå .65), 5 kontroller (nivå .62 + .015*i), 32 fiktiva observationsslotar 0–31 (inte kalenderdagar eller Sentinel-revisit). 8 initiala slotar som baslinje, minst 5 giltiga mätningar. Permanent injicerad nedgång 0/.025/.05/.10 i godtyckliga signalenheter från slot 14/16/18 enligt repetitionsindex. Inga påståenden om avverkad area, trädantal eller spektral kontrast för gallring. 8 stresscenarier, 40 repetitioner, 2 fasta frön 1701/1702, samma slumptal per scenario/amplitud inom frö/repetition (parade konstruerade fall, ej oberoende geografiska prov).

- Clean: oberoende brus per kanal SD .018.
- Common: samma sinuscykel (amplitud .055, period 24 slotar) + gemensamt väderbrus SD .018 i alla kanaler.
- Correlated: common plus AR(1) .85 per kanal med innovationsskalning .527 (start 0).
- Missing: common plus 40% målmask, 35% per kontroll, och fyra målmaskerade slotar från nominell onset även för nollinjektion. Saknat = None.
- Differential: common plus separat .055 sinus i mål, inte i kontroller.
- Contaminated: common plus dold nedgång .075 i tre av fem kontroller från nominell onset, även i nollinjektion.
- Transient: common plus övergående målnedgång .095 vid slot 10–11, inte permanent injicerad händelse.
- Declared unsafe: contaminated men kontrollstatus explicit ej godkänd från nominell onset.

## Causal jämförelse

R: rå target minus fryst initialt medel (omvänt tecken så decline blir positiv). C: target minus median av minst tre giltiga kontroller, därefter omvänt differens mot motsvarande fryst initialt medel. S: samma C men medel av de senaste tre giltiga post-baslinjeavvikelserna inom senaste sex slotar inklusive aktuell, minst två av tre >= halva tröskeln. Alla har samma illustrativa nivå .045. Inga optimerade eller kalibrerade gränser och ingen jämförelse vid lika falsklarmsnivå.

Vid saknad aktuell mätning, otillräcklig baslinje, otillräckliga kontroller eller explicit underkänd kontrollstatus (C/S) blir beslut abstain. S tömmer historiken vid underkänd kontrollstatus och återanvänder aldrig observationer äldre än fönstret. R är avsiktligt enkel jämförelse utan kontrollstatus. Saknade slotar medför inte noll eller extrapolation. Första åtta slotar kan aldrig ge kandidat, ingen senare backfill av baslinjen. Samtliga algoritmer använder enbart prefix, inget injektionsdatum/sanning. Kandidat är inte en kundhändelse.

Första kandidatens beslutsdatum, tidigaste stödslot och sista tidigare below_gate-slot före första stöd bevaras separat (None om ingen). Dessa är observationsdatum, **inte** säkra sista oförändrad/första faktiskt ändrad datum eller fysisk händelseintervall; below_gate bevisar inte oförändrat. Flera stödslotar kan föregå onset. Testar prefixinvarians även vid maskning.

## Lokal sweep (2560 fall, 7680 parade metodjämförelser)

Null-falsk = första kandidat någon gång i nollinjektion. Tidigt falsk = första kandidat före injicerad onset i positivt fall; sådan rad räknas inte som återfunnen även om senare stöd existerar. Återfunnen = första kandidat vid/efter onset (endast tidsmässig träff, inte bevis för korrekt attribution; störning kan orsaka den). Nämnare inkluderar abstention. Delay = medel antal slotar efter onset bland återfunna, olika delmängder. 24 post-baslinjeslotar per rad.

| Metod | Null-falsk / 640 | Tidigt falsk / 1920 | Återfunnen / 1920 | Resterande positiva utan kandidat | Medeldelay | Abstain / 61440 |
|---|---:|---:|---:|---:|---:|---:|
| R | 545 | 1518 | 293 | 109 | 1.676 | 5520 |
| C | 260 | 603 | 752 | 565 | 2.051 | 11956 |
| S | 186 | 414 | 758 | 748 | 3.227 | 16880 |

S: 65,9% färre null-falska än R (85,2% till 29,1%), men fortfarande mycket hög falskandel. C och S nära samma total återfynd, S mer avstående och fördröjning. Frö 1701: återfunna R/C/S 151/374/401, null-falska 274/144/96; frö 1702: 142/378/357 respektive 271/116/90. Ingen blindad pre-registrering, ingen generell överlägsenhet.

| Signal | R återfunnen / 640 | C | S |
|---|---:|---:|---:|
| .025 | 91 | 197 | 147 |
| .05 | 101 | 243 | 268 |
| .10 | 101 | 312 | 343 |

**S förlorar mot C för svagaste signalen.** För .025 är fördröjningen 5.340 för S vs 3.975 för C (villkorat på respektive träffmängd).

| Scenario | R/C/S null-falska (vardera /80) | R/C/S återfunna (vardera /240) |
|---|---|---|
| Clean | 19/24/5 | 203/202/195 |
| Common | 80/24/5 | 9/202/195 |
| Correlated | 80/27/20 | 33/186/189 |
| Missing | 46/5/1 | 30/62/53 |
| Differential | 80/80/80 | 0/27/60 |
| Contaminated | 80/10/0 | 9/73/57 |
| Transient | 80/80/75 | 0/0/9 |
| Declared unsafe | 80/10/0 | 9/0/0 |

Viktiga negativa kontroller: korrelation försämrar S mot common; dold målfenologi ger 80/80 falska även för S; tvåslots transient passerar 75/80 gånger; kontaminerade referenser maskerar faktisk injektion trots låg falskandel; deklarerad risk stoppar C/S efter onset. Missing S avstår 7264/7680 slotar (94,6%); lägre falskandel kan alltså delvis bero på mindre täckning. Ingen korrekt kontrollurvalsmodell, faktisk observationstäthet, spatial oberoende, effektivt stickprov, verklig spektral signatur eller kausal skoglig klassificering verifierad. Om kontrolluppsättning ändras kan medianens nivå skifta, och baslinjen kan vara icke-representativ. Inga konfidensintervall eller sannolikhetsanspråk.

## Reproduktion och nästa steg

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_*.py' -v
python3 scripts/sentinel_temporal_signal_synthetic.py
```

57/57 lokala testmetoder PASS (15 nya, 42 tidigare från exakt main-blobbar), compile PASS Python 3.12.16. Första körningen 56/57: test förväntade below_gate vid slot 9 trots otillräckliga tre observationer i S; korrigerade testfixture till tre faktiskt utvärderbara inledande observationer, fortsatt abstain vid otillräckligt stöd. Ingen ändring av trösklar efter sweep. CI ej verifierad, inga workflowändringar.

T1F: injection-recovery med frö-/scenario-/protokollpin före körning, amplitud/fönster/tröskelsweep på utvecklingsdel, separat låst eval och mätning vid matchad null-falskandel med täckning, detektionsfördröjning, confounders samt falskt positiva efter onset. Särskilj tillfällig från permanent signal och referensdrift; inga resultat utan explicita abstentionsnämnare. T1G alternativa priorer/osäkerhet; T2/T3 separat godkännande för metadata/rättigheter och verkliga raster/referenser enligt tidigare protokoll. Ingen förändring av source status, data overview, raster-/lasergrindar, provider, Azure, kostnad eller kundvisning. Central AI_HANDOVER oförändrad p.g.a. tidigare öppna överlapp; denna separata checkpoint bevarar fortsättning.
