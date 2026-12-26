# SAT-FUSION-T1F – låst syntetisk injection-recovery

**2026-12-26.** Main `6d54b433578c62b344f3b27bada38e7ae303e78a`, [#2484](https://github.com/dahlinrobert-lgtm/Skog/pull/2484) verifierad mergad. Fortsätter [T1E](SENTINEL_TEMPORAL_SIGNAL_SYNTHETIC_T1E_2026-12-26.md). Syntetiskt mekanismprov, ej verklig satellitdetektionsgräns.

## Protokoll före körning

Återanvänder T1E:s åtta scenarier och fiktiva observationer, exakt generator. Injekterar en permanent målnedgång 0/.01/.025/.05/.075/.10/.15 i godtyckliga signalenheter från 14/16/18, enbart i giltiga målobservationer. Samma parades nullserie för alla amplituder; oförändrade kontrollvärden, masker, pre-onset. 32 repetitioner per scenario/frö. Frön 1801/1802 utveckling, 1803/1804 eval. Vardera 512 nullserier + 3072 positiva injektioner (3584 fall, 10752 metodjämförelser per split vid tre valda konfigurationer). Delade slumptal över scenarier/amplituder, ej oberoende geografi eller blindad extern eval.

R rå, C kontrollnormaliserad, S kontrollnormaliserad stack. S provar 3 giltiga observationer inom 6 slotar eller 5 inom 10, kräver minst ceil(n/2) individuella avvikelser >= halva tröskeln och medel >= tröskeln. Samma T1E frysta baslinje, nuvarande giltig observation och kontrollstatus, historikrensning vid deklarerat osäkra kontroller. Ingen future leakage i beslut, inget larm i baslinjen. Ingen verklig fusions-/daglig inferens.

Tröskelgrid .015–.200 med steg .005 plus .300 (explicit lucka .205–.295); för varje metod välj högsta antal konservativa träffar på dev bland kandidater med null-falsk <=5% (max 25/512); tie-break färre tidiga, färre null-falska, kortare stack, lägre tröskel. Jämför vid samma **tak**, inte exakt matchad FPR eller täckning. Inget evaldrivet omval. R:s grova sista tröskelsteg kan missgynna R; ingen generell överlägsenhet.

Protocol receipt binds evaluator/generator bytes + parametrar; skapades före dev. SHA-256 över kanonisk JSON: `1ba110f685b362cbecbeb6368e342fe4bdee06af827a440d26d56763a283a67c`. Dev kördes i separat process, create-only lock, kanonisk SHA `0a38084144c312db6f2e453dbf7fe0c21339682a12a9e5ef6e25ff7b52bcf37f`. Eval kördes därefter separat med de två exakta pinnarna, utan ny tröskelvalskörning. [Protokoll](../tests/fixtures/sentinel_injection_recovery_t1f_protocol.json), [dev-lås](../tests/fixtures/sentinel_injection_recovery_t1f_lock.json). Båda lokala, ingen betrodd tidsstämpel, signatur, oberoende förvaring eller extern blindning; en aktör som ersätter både receipt och betrodd pin kan kringgå detta. Kodens CLI verifierar pinnar; bibliotekets funktioner är inte säkerhetsgränser.

## Mått

Första kandidat före onset = early; ingen kandidat = miss; kandidat vid/efter onset men parad null har kandidat någon gång = ambiguous; kandidat vid/efter onset och parad null helt utan kandidat = konservativ träff. Det sistnämnda är en kontrafaktisk syntetisk jämförelse, inte bevis för korrekt skoglig attribution: störning + injektion kan tillsammans passera tröskeln. En nullserie med sen kandidat räknas konservativt även om den positiva serien hade tidigare träff. Null-falsk är hela seriens första kandidat någon gång. Alla fall kvar i nämnare, inklusive avståenden; slot-abstention separat. Delay endast bland konservativa träffar, olika delmängder. Inga kalenderdagar, sannolikhetsanspråk eller areaenheter.

## Resultat

| Metod | Låst tröskel | Dev null-falsk /512 | Dev konservativ /3072 | Eval null-falsk /512 | Eval konservativ /3072 | Eval early | Eval ambiguous | Eval miss |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R | .300 | 0 | 122 | 0 | 100 | 0 | 0 | 2972 |
| C | .130 | 21 | 743 | 15 | 769 | 54 | 36 | 2213 |
| S (5 inom 10) | .100 | 18 | 815 | 13 | 824 | 12 | 66 | 2170 |

Eval null-falsk 0%, 2.93%, 2.54%. Konservativ återfyndsandel 3.26%, 25.03%, 26.82%. S ca 7.15% fler konservativa träffar än C vid det gemensamma taket, men medel delay R/C/S 1.270/2.278/3.920 slotar, abstention 7119/16779/30142 av 86016 (8.28/19.51/35.04%). Ingen exakt FPR-matchning, olika täckning; särskilt R är långt under taket och ingen statistisk signifikans är etablerad. Samma parning innebär att C/S kan jämföras beskrivande men inte som oberoende stickprov.

| Injektion | R konservativ /512 | C /512 | S /512 |
|---|---:|---:|---:|
| .010 | 0 | 14 | 19 |
| .025 | 0 | 33 | 42 |
| .050 | 0 | 54 | 55 |
| .075 | 6 | 97 | 97 |
| .100 | 29 | 230 | 279 |
| .150 | 65 | 341 | 332 |

S svagaste .010 återfinns endast 3.71%, .025 8.20%, .050 10.74%. S vid .100 54.49% och .150 64.84%; C vid .150 66.60%. Inget av dessa är en generell detektionsgräns. Ingen amplitud uppnår t.ex. 80% konservativ återfyndsandel i den valda mixen, inte ens .150. Inga interpolationer till verkliga Sentinel-band eller avverkningsandelar.

| Scenario | Eval null-falska R/C/S (vardera /64) | Konservativa R/C/S (vardera /384) |
|---|---|---|
| Clean | 0/0/0 | 0/122/129 |
| Common | 0/0/0 | 0/122/129 |
| Correlated | 0/0/0 | 2/103/143 |
| Missing | 0/0/0 | 0/25/15 |
| Differential | 0/8/13 | 98/269/265 |
| Contaminated | 0/0/0 | 0/20/14 |
| Transient | 0/7/0 | 0/108/129 |
| Declared unsafe | 0/0/0 | 0/0/0 |

Viktiga negativa resultat: differential S 13/64 = 20.31% null-falsk, C 12.5%; samlat tak döljer undergruppsrisk. R:s 98/100 konservativa träffar i differential är starkt störningsberoende (inte robust signaldetektion). Missing S avstår 10402/10752 slotar, 96.74%; kontrollkontamination döljer signal; declared unsafe avstår efter riskflagga. Transient S 0/64 null-falska i just detta syntetiska urval, inget bevis för att alla tillfälliga förändringar kan avvisas. Den verkliga detektionsgränsen beror på bland annat spektral respons, atmosfär, geometri, referensval, årstid och framtida validering. Detta test motiverar inte produktaktivering.

## Reproduktion

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_*.py' -v
python3 -m scripts.sentinel_injection_recovery_synthetic eval \
 --protocol tests/fixtures/sentinel_injection_recovery_t1f_protocol.json \
 --protocol-sha 1ba110f685b362cbecbeb6368e342fe4bdee06af827a440d26d56763a283a67c \
 --lock tests/fixtures/sentinel_injection_recovery_t1f_lock.json \
 --lock-sha 0a38084144c312db6f2e453dbf7fe0c21339682a12a9e5ef6e25ff7b52bcf37f
```

67/67 testmetoder lokalt (10 nya, 57 tidigare, samtliga tio tidigare kod/testfiler exakt matchade main), compile PASS Python 3.12.16. Paritet med T1E vid originaltröskel, maskinvarians, prefix, receiptmutation, nämnare och early/ambiguous/miss. CI ej verifierad. Inga externa paket/workflow, provider, pixel-, ortofoto-, laseråtkomst, Azure, kostnad eller produktändringar. Central AI_HANDOVER oförändrad på grund av äldre överlapp (#1157/#1168/#1223); separat checkpoint.

## Nästa steg T1G

Syntetiska sannolikhets-/osäkerhetsintervall under alternativa priorer, prior-sensitivity, ambiguitet mellan flera plausibla subpixelkartor, explicit avstående vid motstridiga sensorantaganden. Ta med negativa T1C/T1D/T1F-kontroller; ingen fysisk detektionsgräns utan verkliga referenser. Separat framtida förbättring: finmaskigare dev-tröskelgrid, matchad FPR och täckning per scenario och ny låst eval (inte återanvändning av denna eval för tuning). T2/T3 metadata/rättigheter och verkliga raster/referenser fortsatt separat ägarbeslut.
