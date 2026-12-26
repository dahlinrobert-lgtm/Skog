# SAT-FUSION-T1B – syntetisk referenskvalitet och avstående

**Datum:** 2026-12-26. **Status:** lokal mekanismrepetition, ej empirisk validering, sensorupplösningsbevis, V1-beslut eller rastergodkännande.
Bas main `425145934f13adce61092b21d21158afbc173b29`; [#2474](https://github.com/dahlinrobert-lgtm/Skog/pull/2474) verifierad mergad. Kompletterar [T1A](SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md), [T0](SENTINEL_ORTHOPHOTO_FUSION_THEORETICAL_POTENTIAL_2026-12-26.md) och [valideringsprotokoll](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md). Ingen ändring av deras grindar.

## 1. Fråga och försöksdesign

Kan en för-event kronmask bidra till rumslig viktning av en grov förändringssignal, och kan en enkel regel avstå från att använda ett missvisande prior?
Enbart påhittade binära 1 m delceller i 10 × 10 eller 20 × 20 m boxstöd; fyra geometrityper (kant, diagonal, luckor/öar, helt tätt). 0/5/20/40 procentenheters sann krontäckningsförlust, klustrat/diffust. En för-event referens med 0/10/30 % slumpmässigt flippade delceller, med separat frö från bortfallsgeneratorn. Syntetiska ålderssteg 0/1/3 betyder just dessa föroreningsnivåer, **inte år eller uppskattad verklig ålderseffekt**. Inga verkliga träd/geometrier.

Explicita påhittade för/efter-reflektanser: öppning 0,25, kontrast 0,10 eller 0,30, oberoende normalbrus per datum med sigma 0 eller 0,01, efter-bias 0 eller +0,02 som förenklad säsongsstörning. Kontrast och öppningsvärde är kända för båda metoderna per konstruktion, vilket är en gynnsam förenkling; ingen ortofoto→SWIR-relation, ingen verklig atmosfär, PSF eller samregistrering i T1B. T1A:s separata PSF/shift-test är oförändrat. Maskad före/efter-pair är None. 50% av raderna avsiktligt maskerade, inte observationsprognos.

Tre fördelningar med samma klippta totala skattade fraktion:
- U: uniform vikt över pixeln.
- G: likformig vikt inom tidigare kronmask, eventuellt överskott jämnt över öppningar; massbevarande, värden 0–1.
- Q: G endast om minsta signal 0,05, åldersgräns och avvikelse mellan grovt före-skattad kronandel och referensens kronandel passerar; annars U, dvs ingen finlokalisering. Vid maskning ingen skattning alls. Inte ett beslut om faktiskt skogligt event. U/G/Q är **mjuka fördelningsvikter**, inte kalibrerade sannolikheter eller unika förändringspositioner.

Fasta utvecklingsfrön 701/702 och utvärderingsfrön 901/902, separat generering i samma experimentdesign. Gate-kandidater ålder 0/1/3 × diskrepans 0,05/0,15/0,30 skrivna i kod före första körning. Bland signalbärande giltiga utvecklingsrader krävs minst 25% accepterat prior och positiv summerad minskning av kvadratiskt delfelsmått mot U; välj största utvecklingsgain, sedan flest accepterade, sedan lägsta gränsvärden. Om ingen kandidat passar avstå alltid. Evalfrö kan inte användas av kalibreringsfunktionen och vice versa. Ingen ändring av skattare eller gate efter eval-resultat; två efterföljande invariansregressioner tillagda. Ingen externt förseglad pre-registration eller verkligt oberoende/blindad kohort; fröuppdelning är endast syntetisk och scenarier inom frö är beroende.

## 2. Resultat (Python 3.12.16 standardbibliotek)

6 144 utvecklingsfall och 6 144 evalfall, vardera 3 072 giltiga/maskade. 1 536 signalbärande giltiga utvecklingsrader; gate (max ålder 1, max avvikelse 0,15) vald på utvecklingsdata, 1 024 av 1 536 accepterade. Två kandidater (1,0,15/0,30) hade identisk utvecklingsgain 11,745388; strängare diskrepans vald genom fördefinierad tie-break. Endast det valda beslutet appliceras på eval, inga alternativa evalgates jämförda för omval.

Eval disposition: 3 072 maskade, 1 536 svag signal, 512 förkastat prior, 1 024 använt prior. Summa 6 144. Prior använt i 1/3 av giltiga rader, 2/3 av signalbärande giltiga rader, 1/6 av samtliga fall. I denna evalserie förkastades samtliga signalbärande steg-3-prior och inget steg-0/1-prior; diskrepansgrinden hade ingen separat marginaleffekt bland dessa accepterade evalrader. Särskild negativ kontroll testar dock avvikelse-avvisning vid färskt prior.

MSE = medel per delcell av (allokerad vikt - binär förlustsanning)^2 beräknat per rad, sedan lika radvikt. Lägre är bättre. Ingen fysisk enhet, ingen sannolikhetskalibrering. MAE för total fraktion är 0,048037 (4,8037 pp) för alla tre; fördelning av samma massa kan inte förbättra denna skattning.

| Evalstratum | Giltiga | Prior använt | U MSE | G MSE | Q MSE |
|---|---:|---:|---:|---:|---:|
| Samtliga | 3072 | 1024 | 0,118929 | 0,118597 | 0,114541 |
| Steg 0 | 1024 | 512 | 0,118929 | 0,109990 | 0,110010 |
| Steg 1 | 1024 | 512 | 0,118929 | 0,114671 | 0,114683 |
| Steg 3 | 1024 | 0 | 0,118929 | 0,131131 | 0,118929 |
| 10 m | 1536 | 512 | 0,118929 | 0,118241 | 0,114426 |
| 20 m | 1536 | 512 | 0,118929 | 0,118954 | 0,114655 |
| Kontrast 0,10 | 1536 | 448 | 0,124165 | 0,123272 | 0,120189 |
| Kontrast 0,30 | 1536 | 576 | 0,113694 | 0,113923 | 0,108892 |
| Brus 0 | 1536 | 576 | 0,117743 | 0,117939 | 0,113325 |
| Brus 0,01 | 1536 | 448 | 0,120116 | 0,119255 | 0,115756 |
| Bias 0 | 1536 | 640 | 0,112456 | 0,113829 | 0,107759 |
| Bias +0,02 | 1536 | 384 | 0,125403 | 0,123366 | 0,121322 |
| Kant | 768 | 256 | 0,118929 | 0,116053 | 0,112441 |
| Diagonal | 768 | 256 | 0,118929 | 0,120062 | 0,115562 |
| Luckor/öar | 768 | 256 | 0,118929 | 0,113041 | 0,110292 |
| Helt tätt | 768 | 256 | 0,118929 | 0,125233 | 0,119868 |
| Klustrat | 1536 | 512 | 0,118929 | 0,118725 | 0,114392 |
| Diffust | 1536 | 512 | 0,118929 | 0,118470 | 0,114690 |

Q minskar MSE ca 3,69% i denna konstruerade evalmix; på samma 1 024 accepterade rader U=0,194305, G=0,181139 (ca 6,78% mindre). G utan grind endast marginell total fördel och försämring för steg 3; Q **försämras i helt tät skog** jämfört med U. Ingen metodförbättring påstås universellt. Både klustrade och diffusa sanningsmönster med samma grova signal kan vara exakt oskiljbara; tabellen bevisar inte klassificering av gallring eller plockhuggning. Negativ test: två olika sanningsmasker och identisk input ger identiska vikter. Ytterligare falsk trygghetstest: två motsatta prior med samma kronandel har samma grova diskrepans, trots stor positionsskillnad. Gate kan därför inte bevisa giltig referensgeometri. Ingen finposition eller unik polygon publiceras.

## 3. Reproduktion

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_ortho_fusion*.py' -v
python3 scripts/sentinel_ortho_fusion_reference_quality.py
```

19/19 lokala metoder PASS (11 nya + 8 oförändrade T1A, de gamla lokala källbytes jämförda exakt med main). Full syntetisk sweep 12 288 fall, compile PASS. Inga nya paket, provideranrop, raster, workflows eller resursbeställningar. CI ännu inte verifierad; ingen garanti att befintlig workflow kör nya testerna.

## 4. Nästa arbetssteg

T1C: syntetiskt laserfeature-tillägg med för-event höjd-/krontäckningsprior till samma jämförelse, med separat och före eval fixerad design/gate. Jämför samma giltiga observationsfall: uniform, ortoprior, laserprior, kombinerat prior; felaktig/åldrad laser, höjdbias, inbördes konflikter och avstående. Oberoende syntetisk efter-sanning, inte återanvänd laserinput som facit. Inga verkliga laserraster. T1D: uttryckligt area-konserverande 5 m/2,5 m modellgrid, ingen ny observerad upplösning, separat stöd-/PSF- och osäkerhetskontroll samt sammanvägd QA. T2 källinventering först efter separat avgränsning; T3 geografisk pilot och referensvalidering förblir gated.

Ingen ändring av source status, data overview, raster-/lasergrindar, referenskohort, Azure, kostnad eller kundvisning. Central AI_HANDOVER ändras inte i denna PR p.g.a. äldre öppna överlapp (bl.a. #1223, #1168 och #1157); denna fil är separat checkpoint, inte ersättning för den centrala överlämningen. Samordnad uppdatering återstår. Main avancerade före publicering till `0e0dbd5b0eda1032cef171e677d842e31206f88b` via #2473 (PM-035-delta); obligatoriska docs omlästa och T1A-källfiler oförändrade enligt jämförelse.
