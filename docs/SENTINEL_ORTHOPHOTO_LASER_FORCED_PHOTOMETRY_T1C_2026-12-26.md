# SAT-FUSION-T1C – astronomiinspirerad signalseparation med orto- och laserprior

**Datum:** 2026-12-26. **Status:** syntetisk lokal mekanismrepetition, ej empirisk validering, sensorupplösningsbevis, V1-beslut eller pixelgodkännande.
Bas main `8ac5eddb72a8028e71fe48e2535bc42a100f705f`, [#2475](https://github.com/dahlinrobert-lgtm/Skog/pull/2475) verifierad mergad. Kompletterar [T1B](SENTINEL_ORTHOPHOTO_FUSION_REFERENCE_QUALITY_T1B_2026-12-26.md), [T1A](SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md), [T0](SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md) och [valideringsprotokoll](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md).

## 1. Inspiration och hypotes

Lang, Hogg och Schlegel, [WISE photometry for 400 million SDSS sources](https://arxiv.org/abs/1410.7397) och [SDSS-katalogbeskrivning](https://www.sdss4.org/dr17/data_access/value-added-catalogs/?vac_id=wise-forced-photometry): högupplösta källpositioner/morfologier låter forskarna passa blandade lågupplösta ljusflöden. Detta är inspiration, inte överförd astronomisk algoritm eller påvisad skoglig effekt. Skogssikt får inte förutsätta att äldre krongeometrier är korrekta.

Två för-event objektmallar A/B, med kronöppningar. För varje giltig grovpixel j byggs vikter w_jA och w_jB av delcellsandelar. Modell: d_j = w_jA * q_A + w_jB * q_B + e_j. Två okända förändringsfraktioner q i [0,1] passas med boxbegränsad minstakvadrat (inre lösning + fyra kanter). Olika blandningsandelar kan ge separerbarhet. Kontroll: (.7,.3), (.2,.8), (.5,.5) med d=(.02,.01,.016) ger q=(.026,.006); identiska/proportionella kolumner kan inte ge unik lösning. God rank för en **felaktig** mall bevisar inte sanningens rank; negativt evalutfall i blandad skog nedan.

## 2. Syntes och metodgrindar

- 20 × 20 syntetiska 1 m delceller, fyra disjunkta 10 × 10 m boxstöd. Tre påhittade objektgeometrier: sida/sida, diagonal, tätt blandade. Öppningar enligt fast mönster. Ingen PSF, tidsserie, faktisk optik eller höjdmodell i detta prov; 1 m delceller är simulatorns upplösning, inte utdataupplösning.
- Sann förlust väljs slumpmässigt inom för-event grupper, q-par (0,0), (.2,.2), (.4,0), (0,.4) med avrundat helt delcellsantal; två separata frön per fas. Inga skogliga klass- eller avverkningsetiketter. Samma par före-/förlustfraktioner observeras i fyra boxstöd med hypotetiskt Gaussbrus 0 eller .02 i fraktionsenheter, känd gemensam kontrast per konstruktion (ingen verklig spektral kalibrering). Maskning av första 0/1/2 stöd; alltid minst två giltiga. Signal ej verifierad utanför dessa villkor.
- Orto: syntetiska för-event etiketter 0/1/2 med 0/20 % oberoende felmärkning. Laser: separat äldre etikettreferens 0/20 % felmärkning, tilldelade höjder 0/8/18 m + syntetisk uniform störning ±2 m, bias 0/+6 m, fasta gränser 3/13 m. Bias- och referensfel är inte verklig sensorprestanda eller ålder i år. Båda använder för-event data; efter-sanning hålls från skattaren.
- U = uniform klippt förändringssignal inom respektive giltig grovpixel. O/L/F = objektmallar från orto, laser respektive lika viktad medelmall. Gemensam U-reserv vid avstående. Samtliga utvärderas på identiska giltiga delceller. Maskade delceller förblir None. Modellen är inte areakonserverande per grovpixel; därför mäts även absolut totalfraktionsfel på gemensamt giltig yta. Ingen unik trädlokalisering eller kalibrerad sannolikhet.
- Kandidat kräver >=3 giltiga stöd (två parametrar + minst en residualfrihetsgrad), minst en uppmätt förändringsfraktion >=.05. Normaliserad rankpoäng 1-cos² mellan kolumner, avvisning om <=1e-12; rankgräns .02/.15, max grov före-diskrepans .10/.25, max orto/laser-etikettkonflikt .20/.50 (endast F), residual-RMSE <=.10. Illustrerande gränser, ej fysisk observabilitet eller säkerhetsgaranti. Normaliserad rankpoäng är inte full osäkerhetsmodell; låg mallamplitud kan vara svagt informativ trots god poäng.
- Fasta dev-frön 1101/1102 och eval-frön 1301/1302. Varje metod väljer separat gate som maximerar summerad dev-MSE-vinst mot U bland de åtta fördefinierade kombinationerna med positiv gain och minst ett accepterat fall; annars aldrig använda prior. Förutbestämd tie-break flest använda, högre rankgräns, lägre diskrepans/konflikt. Ingen eval-tuning. Dev och eval ligger i samma syntetiska modellfamilj, inte oberoende geografiska grupper eller externt förseglad pre-registration; ingen statistisk inferens.

## 3. Resultat

Python 3.12.16 standardbibliotek, 1 152 dev + 1 152 evalfall, 345 600 giltiga evaldelceller (av 460 800). Varje rad lika vikt oavsett antal giltiga celler. Dev-valda gates (rank, diskrepans, konflikt): O/L=(.15,.10,.20), F=(.02,.25,.50); konfliktgränsen är inert för O/L. MSE per delcell (mjuka vikter kontra binär förlust), sedan lika radvikt; areal-MAE absolut medelvärdesfel i förlustfraktion på giltigt stöd.

| Modell (inkl reserv) | MSE | Areal-MAE, pp | Prior använt / 1152 |
|---|---:|---:|---:|
| U | 0,096638 | 0,9391 | ej tillämpligt |
| O | 0,095296 | 1,0882 | 392 |
| L | 0,096247 | 1,0286 | 208 |
| F | 0,095323 | 1,1196 | 317 |

F cirka 1,36% mindre MSE än U men O marginellt bättre än F. Alla tre försämrar areal-MAE jämfört med U. Ingen överlägsen fusion påvisad; **behåll U som arealbaslinje**; mass-/areakonserverande alternativ i T1D. Inför ingen prior som produktionsbeslut.

| Evalstratum | n | U MSE | O MSE | L MSE | F MSE | F använt |
|---|---:|---:|---:|---:|---:|---:|
| Sida/sida | 384 | .088601 | .088090 | .089286 | .087715 | 149 |
| Diagonal | 384 | .096825 | .093309 | .094967 | .092920 | 156 |
| Blandad | 384 | .104488 | .104488 | .104488 | .105334 | 12 |
| Ortofel 20% | 576 | .096638 | .098561 | .096247 | .096340 | 161 |
| Laserfel 20% | 576 | .096638 | .095296 | .098160 | .096117 | 161 |
| Höjdbias +6 m | 576 | .096638 | .095296 | .096638 | .096340 | 97 |
| Brus .02 | 576 | .097019 | .095931 | .096827 | .095864 | 170 |
| Två maskade stöd | 384 | .098523 | .098523 | .098523 | .098523 | 0 |

F disposition 317 använt, 384 otillräckligt stöd, 144 svag signal, 172 rank, 135 konflikt; summa 1152. Inga residual-/diskrepansstopp i just F-eval, inte bevis att dessa grindar alltid räcker. O 392 använda, 384 otillräckligt, 144 svag, 208 rank, 24 diskrepans. L 208 använda, 384 otillräckligt, 144 svag, 352 rank, 64 diskrepans.
Blandad geometri: korrekt O-mall har lika kolumner och avvisas, men felaktiga kombinationsmallar kan skapa skenbar separerbarhet (12 F-fall accepterade och sämre grupp-MSE). Enkel rank/residual/conflict-gate räcker inte. Ingen slutsats om verklig träddetektion, behandlingstyp, finupplösning eller garanterad nytta; simulerad höjdtröskel har inte verklig skoglig klasssemantik.

## 4. Reproduktion

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_ortho*.py' -v
python3 scripts/sentinel_ortho_laser_forced_photometry.py
```

30/30 lokala metoder PASS (11 nya + 19 oförändrade T1A/B; tidigare script/test-exakta bytes mot main). Full sweep 2304 fall, compile PASS. Inga nya beroenden, raster, provideranrop, workflows eller produktion. CI ej verifierad; ingen garanti att befintlig CI kör nya testerna.

## 5. Uppdaterad metodstege

- T1D: Drizzle-inspirerad **syntetisk** förskjuten sampling med explicita pixelstöd/PSF och oförändrat tillstånd inom godkänt fönster; jämför 5/2,5 m modellgrid mot U med areakonservering, rank/oskärpegräns, samregistreringsfel och felaktig mall. Om samma observerade stöd/mätning kan förklaras av olika fina kartor: avstå från unik lokalisering. Särskilt testa falsk rank från felaktiga mallar.
- T1E: tidsserie och matchad svag signal inspirerad av transitfotometri och differensfotometri; stabila kontrollbestånd, moln, snö, säsong, korrelerat brus och missade observationer. [NASA transit](https://science.nasa.gov/exoplanets/whats-a-transit/); [Zackay et al.](https://doi.org/10.3847/0004-637X/830/1/27).
- T1F: injection-recovery inspirerad av [Kepler pixel-level injection](https://exoplanetarchive.ipac.caltech.edu/docs/Kepler_Data_Products_Overview.html); frysta syntetiska scenarier och separat utvärdering, detektion/avstående/false alarms per storleks- och kontraststratum. Ingen verklig sensorgräns från syntes.
- T1G: osäkerhets- och känslighetsmodell med alternativa priorer, rank och identifiabilitet; [Fujii et al.](https://ntrs.nasa.gov/citations/20180000370) visar liknande geografisk/spektral degenerering inom exoplanetkartläggning. [HST DrizzlePac](https://hst-docs.stsci.edu/drizzpac/chapter-1-introduction-to-astrodrizzle-and-drizzlepac/1-2-what-is-drizzlepac), [DeepSent](https://arxiv.org/abs/2301.11154) och [MuS2](https://www.nature.com/articles/s41597-023-02538-9) är benchmark-/metodinspiration, inte antagna som tillgänglig data, licens eller bevisad Skogssikt-prestanda.
- T2 metadata-/rättighetsinventering och T3 verkligt geografiskt prov fortsatt separat gated.

Ingen förändring av source status, data overview, raster-/lasergrindar, referenskohort, Azure, kostnad eller kundvisning. Central AI_HANDOVER ändras inte här p.g.a. äldre öppna överlapp (bl.a. #1223, #1168 och #1157); separat checkpoint och samordnad uppdatering återstår. Main avancerade före publicering till `3900ab390f89639c488b01d2930540394a0b9084` (PM-035-delta); obligatoriska docs omlästa, källstatus/data overview exakt oförändrade, berörda T1A/B-filer oförändrade enligt jämförelse.
