# SAT-FUSION-T1G – exakt finitt Bayesprov, prior- och registreringskänslighet

**2026-12-26.** Main `1d38dd80c5ff6279ab99bb87a9d0fe11540e79e8`, [#2485](https://github.com/dahlinrobert-lgtm/Skog/pull/2485) verifierad mergad. Fortsätter [T1C](SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md), [T1D](SENTINEL_DRIZZLE_SYNTHETIC_T1D_2026-12-26.md) och [T1F](SENTINEL_INJECTION_RECOVERY_SYNTHETIC_T1F_2026-12-26.md). Syntetiskt mekanismprov, ej empirisk validering. Inspirerat av degenereringen i exoplanetkartläggning tidigare dokumenterad i T1C ([Fujii et al.](https://ntrs.nasa.gov/citations/20180000370)).

## Framåtmodell och posterior

En idealiserad 10 m pixel med fyra binära 5 m delceller, 16 möjliga kartor (alla kombinationer). Binär sanning är hypotetisk förändringsmask, inte faktisk avverkad area eller träd. Modellens fyra normaliserade supports: [.25,.25,.25,.25] (ankare), [.5,.5,0,0], [.5,0,.5,0], [.6,.2,.1,.1]; två halvytesobservationer och ett hypotetiskt differentierat stöd. De är inte verifierade Sentinel-stöd, PSF eller omloppsförskjutningar. Likelihood oberoende Gaussbrus SD .055 i godtyckliga normaliserade enheter, okänt verkligt brus, inga okända halo-celler. Många realistiska modeller saknas.

För varje karta x beräknas exakt finit posterior genom normaliserad exp(log-likelihood + log-prior), stabiliserad med maximal logvikt. Fyra modeller: U lika sannolikhet för varje karta; O och L separata Bernoulli-vikter .9/.1 per delcell; N naiv produkt av O/L-priorvikter gånger *en* mätlikelihood. N avsiktligt negativ kontroll för dubbelräkning av beroende referenser, inte en korrekt generell fusionsmodell. Priorerna härleds från perfekt känd syntetisk mask eller dess komplement, alltså fördelaktig/negativ oracle-liknande konstruktion, inte verkliga daterade referensdata; inferensfunktionen får bara mätvärden, deklarerade flaggor och priorvektorer.

MAP är en maximal posterior-karta, mjuka delcellsvikter är modellbetingade marginaler, 5/95%-kvantilerna för arealfraktionen bildar centralt nominellt 90%-intervall inom respektive diskret modell. Omslutande intervall = min nedre och max övre gräns bland fyra intervall, inte kalibrerat konfidensintervall eller sannolikhet under okänd modell. Diskreta 0/.25/.5/.75/1 gör många intervall degenererade; hög arealtäckning säger inget om lokalisering. Ingen arealtvångsprojektion som T1D: rått oklippt ankare bibehålls separat, posterior area får avvika, inte ny auktoritativ arealskattning. Ingen inferens utan giltigt ankare.

## Grindar och negativa kontroller

Först deklarerad stabilitet och positiv temporal behörighet (syntetiska flaggor, ej T1F-validerad detektion), sedan exakt en karta med relativ likelihood >=.05, max standardiserad residual <=3, samma MAP för alla modeller och posterior-MAP-vikt >=.8 hos samtliga. Ingen positiv detalj för nollkarta. Trösklar illustrativa. Ingen riktig kalibrering; inte tillstånd för att visa kartor.

11 scenarier i slutligt prov: clean; anchor_only (bedöm endast ankare); masked (ankare + en halvytas observation); conflict (laser komplement); shared_wrong (båda komplement); shared_wrong_ambiguous (båda komplement, endast ankare); hidden_shift (auxiliary stöder roterad mask, ankare oförändrat); hidden_change (första två stöd från före, återstående två efter rotation); declared_unstable (deklarerad flagga blockerar); weak_temporal (flagga blockerar); missing_anchor (observation saknas). Rotation är en idealiserad 90 graders permutering, inte ett faktiskt uppmätt registreringsfel eller realistiskt event. Första körning 2560 fall, 320 felaktiga detaljbeslut vid dolda geometriska/tidsfel. Efter strukturell diagnos lades shared_wrong_ambiguous samt separat sensitivitet för oidentifierad orientering till, utan ändring av befintliga grindtrösklar. Full slutlig sweep bevarar de negativa resultaten, ingen blind oberoende eval.

Om registreringsorientering är okänd har samtidig rotation av mask och stöd samma likelihood (ankare invariant). En separat **konservativ** sensitivitet kräver samma valda karta vid alternativ orientering. Denna är en enkel invarianskontroll, inte en full posterior över registreringshypoteser; endast konstant mask är invariant i just denna fyra-cellsmodell. Positiv konstant mask betyder inget extra finpositionsinnehåll. Denna kontroll valdes efter att ha sett första körningens fel, inte förregistrerad validering. Ingen ny verklig registreringsgrind verifierad.

## Slutresultat

2 frön 1901/1902 x 11 scenarier x 16 masker x 8 repetitioner = **2816** fall. 2560 med ankare, 256 utan. 10240 posteriorer för giltiga ankare. Samma brus per frö/repetition över mask/scenario; upprepade konstruerade fall, ej oberoende stickprov. MSE mot binär sanning för modellens mjuka marginaler, lika radvikt. Confident = MAP-vikt >=.8, fel om MAP inte exakt samma binära karta. Alla modeller utvärderas diagnostiskt även när detaljgrind avstår.

| Modell | Delcells-MSE | Area-intervall-täckning /2560 | Medel intervallbredd | Confident | Fel confident |
|---|---:|---:|---:|---:|---:|
| U | .141134 | 2545 | .002148 | 1914 | 408 |
| O | .142329 | 2550 | .004102 | 2424 | 502 |
| L | .142656 | 2550 | .004883 | 2424 | 503 |
| N | .141680 | 2554 | .012891 | 2360 | 469 |

Omslutande area-intervall 2554/2560 täcker, medelbredd .014941; råankare MAE .034401. **Ingen fusion förbättrar total MSE mot U** i denna konstruerade mix. Nominalt 90%-intervall har hög syntetisk täckning i diskret, gynnsamt stöd, men falsk säkerhet i finposition. Shared_wrong_ambiguous N: 96/121 confident fel, MSE .550015 mot U .187510, trots 256/256 areaintervall-täckning. Testexempel två diagonala masker med samma .5 ankare: naiv priorprodukt kan ge hög MAP-vikt för helt fel diagonal och exakt [.5,.5] areaintervall.

| Scenario (256 vardera) | Detail accepted | Detail wrong | Orientation-invariant accepted |
|---|---:|---:|---:|
| Clean | 240 | 0 | 16 |
| Anchor only | 16 | 0 | 16 |
| Masked | 48 | 0 | 16 |
| Conflict | 239 | 0 | 16 |
| Shared wrong | 210 | 0 | 15 |
| Shared wrong ambiguous | 12 | 0 | 12 |
| Hidden shift | 224 | 208 | 16 |
| Hidden change | 154 | 112 | 16 |
| Declared unstable | 0 | 0 | 0 |
| Weak temporal | 0 | 0 | 0 |
| Missing anchor | 0 | 0 | 0 |
| Total | 1143 | 320 | 123 |

320/1143 (28,0%) felaktiga accepterade detaljkartor trots samstämmighet, likelihood- och residualgrind. Hidden shift: 208/224 fel. Ytterligare orienteringsinvariansfilter 123/2816 godkända (bara helt förändrad konstant mask, inga finpositionsvinster), 0 fel i dessa syntetiska fall; det är **inte** ett generaliserbart felriskmått. Resterande 2693 avstås under den specifika okända-orienteringshypotesen. Ursprungligt filter: 647 likelihood-ambiguous, 256 missing-anchor, 123 no-positive-map, 66 prior-sensitive, 69 residual, 256 unstable, 256 weak-temporal, 1143 detail; summa 2816. Ingen null-detail accepterad här, inte bevis för falsklarmstak i verkligheten.

Slutsats: bevara separat mätankare och modellalternativ; hög arealöverensstämmelse och fyra modeller som väljer samma karta är inte tillförlitligt finpositionsbevis, eftersom framåtmodellen kan vara gemensamt fel. Ortofoto/laser är inte automatiskt oberoende priorer, och tidsserieflagga behöver separat empirisk kvalitetssäkring enligt T1F.

## Reproduktion och fortsättning

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_*.py' -v
python3 scripts/sentinel_prior_uncertainty_synthetic.py
```

80/80 lokala testmetoder PASS (13 nya, 67 tidigare; 12 tidigare kod/testfiler och 2 T1F-receipt exakt main), compile PASS Python 3.12.16. CI ej verifierad, inga workflowändringar, ny provider, pixel-, ortofoto-, laseråtkomst, externa paket, Azure, kostnad eller produktändring. Central AI_HANDOVER oförändrad på grund av äldre överlapp (#1157/#1168/#1223); separat checkpoint.

Nästa T1H (föreslagen syntes före verklig data): sammanställ T0–T1G, negativa resultat och explicit beslutstabell för signal, area och lokalisering, definiera fryst realistiskt pilotprotokoll och lista återstående rättighets-/metadatafrågor. Inga nya provideranrop. T2 verklig metadata-/rättighetsinventering och T3 verkligt geografiskt rasterprov separat ägarbeslut, ingen produktionsaktivering.
