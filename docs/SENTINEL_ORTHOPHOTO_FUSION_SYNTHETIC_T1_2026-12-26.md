# SAT-FUSION-T1A – syntetisk potential för Sentinel + ortofoto

**Datum:** 2026-12-26. **Status:** lokal mekanismrepetition, inte empiriskt resultat, validerad sensor-/skoglig modell, godkänd pixelhämtning eller V1-beslut.
Bas: main `df9cf1aee9d5872513576d80f7e950051ad4db37`, [#2472](https://github.com/dahlinrobert-lgtm/Skog/pull/2472) verifierad mergad. Fortsättning på [T0](SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md) och underordnad [befintligt valideringsprotokoll](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md).

## 1. Syntetiskt upplägg

- En påhittad 40 × 40 m yta med 1 m binära delceller och en rak krontäckningskant, central 20 × 20 m tile med buffert. 1 m är valt för denna leksaksmodell, inte ortofotos verkliga upplösning.
- 0/5/10/20/40 procentenheters faktisk minskning av central tiles projicerade krontäckning; klustrat/diffust bortfall, två fasta frön. Inte verklig gallring/kalavverkning eller stamantal.
- Fyra 10 m boxpixelstöd eller ett 20 m boxpixelstöd. Valfri separabel 3-tap smoothing (1:2:1), 1 m x-förskjutning mellan datum, konstant öppningsreflektans 0,25 samt påhittat kron-minus-öppningskontrast 0,20 eller spatialt 0,10/0,30. Ingen kalibrering mot fysisk sensor.
- Differensbrus 0 eller normalt fördelat standardavvikelse 0,02 (hypotetiskt, inte mätosäkerhet för Sentinel). En maskerad pixel kan förekomma; vid 20 m maskeras hela tilens enda pixel; vid 10 m en av fyra. Samma mask och brus för båda metoderna. Täckningsskillnad mellan upplösningarna är designad, inte satellitprestanda.
- A: fast kontrast 0,20, skattad förlust = klippt drop / kontrast. B: använder samma observation men en simulerad **för-event kontrastproxy** baserad på syntetiskt kronfält. I fresh-fallet är kontrastfältet känt per konstruktion, i stale-fallet speglas kontrastfältet x-led; detta simulerar ett felaktigt prior, inte en kvantifierad ortofotoålder. Ingen verklig RGB→SWIR-relation, modellträning eller laserfeature implementeras här. B:s gynnsamma proxy är en idealiserad informationsfördel.
- Fin sanning beräknas på nominellt pixelstöd, medan mätstöd kan vara förskjutet/smoothat; fel inkluderar detta. Skattaren tar inte emot efter-sanning, men ingen formellt oberoende blindad holdout eller förseglad utvärdering finns. Fröna är deterministiska och scenarierna korrelerade. Ingen statistisk inferens.

## 2. Faktiskt lokalt resultat

Python 3.12.16, endast standardbibliotek. 1280 kombinationer, 5120 10 m-pixelrader och 1280 20 m-pixelrader. Inga oberoende skogsobjekt; upprepade konstruerade fall. Redovisat MAE är absolut fraktionsfel på gemensamt giltiga rader, omräknat till procentenheter. Alla maskade rader redovisas också.

| Stöd / proxy | Planerade | Gemensamt giltiga | Avstår A/B | A MAE (pp) | B MAE (pp) |
|---|---:|---:|---:|---:|---:|
| 10 m / korrekt | 2560 | 2240 | 320/320 | 6,4725 | 4,9472 |
| 10 m / felaktig | 2560 | 2240 | 320/320 | 6,4725 | 11,7616 |
| 10 m / samtliga | 5120 | 4480 | 640/640 | 6,4725 | 8,3544 |
| 20 m / korrekt | 640 | 320 | 320/320 | 4,0076 | 3,8675 |
| 20 m / felaktig | 640 | 320 | 320/320 | 4,0076 | 4,6801 |
| 20 m / samtliga | 1280 | 640 | 640/640 | 4,0076 | 4,2738 |

Vald illustrativ tröskel 0,05 fraktion, inte kalibrerad. Negativ = sanningsförlust noll. Positiv = minst 0,05; mellanliggande icke-noll redovisas genom att inte ingå i positiv/negativ klassräkning men kvarstår i MAE. Alla klassräknare gäller gemensamt giltiga rader, inte hela populationen.

| Stöd / proxy | FP A/B (negativa) | TP A/B (positiva) |
|---|---|---|
| 10 m / korrekt | 60/70 (448) | 1229/1242 (1552) |
| 10 m / felaktig | 60/60 (448) | 1229/1194 (1552) |
| 20 m / korrekt | 12/12 (64) | 211/209 (256) |
| 20 m / felaktig | 12/12 (64) | 211/216 (256) |

Korrekt proxy kan minska fraktionsfel men inte samtidigt garantera färre falska positiva eller bättre träffar. Felaktigt prior kan försämra. Inget värde överförs till verklig skog, verklig Sentinel, minsta detekterbara yta, kommersiell nytta eller modellerad finupplösning. 10 m och 20 m grupper har olika maskning och utgör inte ett rättvist upplösningsbenchmark.

Negativ kontroll för identifiabilitet: två olika förlustkartor med samma för-event fullt krontäckta karta och en borttagen 1 m-cell på två olika platser inom samma 10 m pixel. Boxmedel efter förändring identiska: 0,99/0,99 vid 10 m; 0,9975/0,9975 vid 20 m. Detta motbevisar unik delpixellokalisering under de valda antagandena; ingen finpositionsskattare eller delaspektens felmått finns i T1A. Kantkontroll: en 1 m förskjutning av stabil rak kant kan ge skenbar 10 procentenheters förlust. Maskad pixel ger None, aldrig noll.

## 3. Reproduktion och verifieringsgräns

```sh
python3 -m unittest discover -s tests -p test_sentinel_ortho_fusion_synthetic.py -v
python3 scripts/sentinel_ortho_fusion_synthetic.py
```

8/8 lokala unittest-metoder PASS, full sweep slutförd. Inga nya beroenden, datafiler, workflows eller liveanrop. Github CI är inte verifierad i detta dokument; inte påstått att befintlig CI automatiskt kör den nya testfilen. Endast syntetiska in-memory fält.

## 4. Överlämning / nästa utvecklingssteg

T1A ger en initial reproducerbar illustration av blandningsfraktion, maskning, registreringsfel, felaktigt prior och icke-identifierbarhet. **T1B:** förregistrera separat syntetisk evalmängd, variera referensens faktiska krongeometri/ålder i modellen, testa flera kant-/beståndsformer, kalibrera en explicit abstentionregel och jämför lokalisering mot en enkel uniform/objektbaserad prior (med ambiguitetsfall och områdesfel). Redovisa också delstrata för kontrast, brus, stöd och säsongsliknande bias; ingen träning på evalfall. Därefter kan T2 (extern metadata/rättighet) bedömas separat, inte aktiveras av detta resultat.

Ingen förändring av source status, data overview, raster-/lasergrindar, referenskohort, Azure, kostnad eller kundvisning. Separat arbetsdokument för nästa steg; central AI_HANDOVER uppdateras efter samordning eftersom öppna PR:er berör den. Ingen ny produktionskod eller automatiserad körning.
