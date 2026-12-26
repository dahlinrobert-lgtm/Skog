# SAT-FUSION-T1D – Drizzle-inspirerad syntetisk sampling och areakonservering

**Datum:** 2026-12-26. **Status:** lokal mekanismrepetition, ej empirisk validering, sensorupplösningsbevis, skoglig detektionsmodell eller rastergodkännande.
Bas main `c776b10c10022f317716229efc48d7cf268dab55`, [#2479](https://github.com/dahlinrobert-lgtm/Skog/pull/2479) verifierad mergad. Kompletterar [T1C](SENTINEL_ORTHOPHOTO_LASER_FORCED_PHOTOMETRY_T1C_2026-12-26.md), [T1B](SENTINEL_ORTHOPHOTO_FUSION_REFERENCE_QUALITY_T1B_2026-12-26.md), [T1A](SENTINEL_ORTHOPHOTO_FUSION_SYNTHETIC_T1_2026-12-26.md) och [valideringsprotokoll](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md).

## 1. Fråga och framåtmodell

Astronomiinspiration: [HST DrizzlePac](https://hst-docs.stsci.edu/drizzpac/chapter-1-introduction-to-astrodrizzle-and-drizzlepac/1-2-what-is-drizzlepac) kombinerar dithered exponeringar. [DeepSent](https://arxiv.org/abs/2301.11154) och [MuS2](https://www.nature.com/articles/s41597-023-02538-9) är separata forsknings-/benchmarkinspirationer. **Detta är inte implementation av DrizzlePac eller DeepSent**; modellen integrerar boxstöd och löser ett begränsat syntetiskt inversproblem.

- Ett påhittat 10 × 10 m målstöd om 100 m², fin sanning på 16 binära 2,5 m delceller. Alternativ modellgrid 4 st 5 m celler eller 16 st 2,5 m celler, sanningsjämförelse på respektive grid. 0/25/50% bortfall, klustrat/checker/diffust. Två fasta frön 1601/1602; ingen tränings-/evaloptimering.
- Observation y_j = sum_i A_ji x_i + e_j. A_ji = geometrisk överlappsyta mellan 10 m box och delcell / 100 m². Vid PSF-proxy samexponering viktad separabel blandning av boxar med +/-1,25 m förskjutning och vikter 1:2:1. Ingen verklig MTF, BRDF, molnmodell, datakalibrering eller registreringsbevis.
- **Gynnsam begränsning:** utanför målstödet antas noll förändring (känd halo i clean-syntesen). I verkligheten måste omgivande okända celler lösas gemensamt eller hanteras explicit. Hidden-halo lägger 0,10 förändringsfraktion utanför ytan och bryter antagandet.
- Ett separat, idealiserat nominellt oförskjutet oskärpefritt boxankare mäts med samma hypotetiska brus som övriga observationer och klipps till [0,1]. Det är inte sanningen, och en sådan ideal referensmätning är inte verifierad i Sentinel. Samma ankare för alla sekvenser. Inga högupplösta referensmallar eller efter-sanning till rekonstruktören; rank beräknas enbart från modellens mätstöd, inte från påhittade priorer. T1C:s felaktiga mallar och falska separerbarhet förblir separata negativa kontroller.
- Förutsatt samma markförändringstillstånd inom observationsfönster. Övriga faktorer: hypotetiskt oberoende Gaussbrus 0/.01 (fraktionsenheter), maskning ingen eller 21 av 25 övriga bilder, PSF korrekt känd eller dolt fel, dolt x-registreringsfel 0,625 m, dold ändring inom fönstret (vändning av sanningsfält efter de första 12 raderna; i vissa symmetriska fall oförändrat), deklarerat instabilt fönster. Maskad mätning är None, aldrig värde noll.
- Samma 25 övriga observationer per schema + ankare; samma brusdrag per positionsindex och gemensam mask. Ideala förskjutningar i båda axlarna: R upprepad 0 m; L begränsad {-7,5,-2,5,0,2,5,7,5} m; D mer varierad {-7,5,-5,0,5,7,5} m. Kartesisk produkt, inte verkliga Sentinel-förskjutningar eller plan för nya acquisitions.

## 2. Upptäckt under första körningen, bibehållen negativ kontroll

Första försöket R/L kördes, 41 lokala metoder varav 2 misslyckades: L:s 2,5 m-rank var 9, inte 16 som det ursprungliga testet antog; 2,5 m-clean avstod korrekt. L:s två mittkolumner har samma stöd; två olika finmasker kan ge exakt samma alla observationer även utan brus. Vi behöll L, korrigerade testets felaktiga teoriantagande och lade till D med en ytterligare oberoende stödgräns i varje axel. R/L-resultaten bevaras i slutlig full sweep. D valdes efter strukturell rankdiagnos, inte en förregistrerad oberoende evaldesign; försökets siffror är explorativa och får inte behandlas som ett blindat benchmark.

Idealt boxfall rank vid 2,5 m: R=1/16, L=9/16, D=16/16. Vid 5 m L/D=4/4. Full numerisk rank under antagna stöd är nödvändig för denna rekonstruktion men inte bevis för robust fysisk identifiabilitet.

## 3. Skattning med exakt bevarat uppmätt ankare

Fast 180 steg projicerad minstakvadrat med box- och summavillkor: varje modellcell 0–1, medel över hela modellgriden = klippt uppmätt ankare. Steglängd från trace(A^T A), projektion genom 45 bisektionssteg. Ingen konvergens-/optimalitetscertifiering, ingen sannolikhetskalibrering. Numerisk rank via pivotelimination (tol 1e-9 relativt maxkoefficient, min pivotproxy .05); proxy är inte singularvärdesgräns. Residual-RMSE <= .04 och massfel <=1e-9. Alla gränser illustrativa, extra svaghetsgrindar behövs i verklig modell. Utan ankare inget resultat; deklarerat instabilt, ankare klippt till noll, otillräcklig rank eller residualfel ger uniform reserv. Nollankare är inte bevis för oförändrad mark.

Detaljmått = per-rad MSE mot sanningsraster på samma grid, lika radvikt. Areal-MAE = absolut fel i medelfraktion mot fin sanning. Exakt ankarmassa betyder att arealfelet bevaras från baslinjen (inte att sann areal är känd). Ingen unik detalj får lämnas som en faktisk observation.

## 4. Slutlig lokal sweep

504 grundfall × 3 observationsscheman × 2 modellgridar = 3024 modell-/baslinjejämförelser, inte oberoende skogsobjekt. Python 3.12.16 standardbibliotek.

| Grid/schema | n | Uniform MSE | Modell MSE inkl reserv | Detaljmodell använt |
|---|---:|---:|---:|---:|
| 5 m R | 504 | .045166 | .045166 | 0 |
| 5 m L | 504 | .045166 | .040217 | 128 |
| 5 m D | 504 | .045166 | .032552 | 136 |
| 2,5 m R | 504 | .145860 | .145860 | 0 |
| 2,5 m L | 504 | .145860 | .145860 | 0 |
| 2,5 m D | 504 | .145860 | .115828 | 136 |

D cirka 27,93% lägre MSE vid 5 m och 20,59% vid 2,5 m i just denna gynnsamma konstruerade mix. Båda har 136/504 detaljmodeller, 180 rankavståenden, 44 residualavståenden, 72 deklarerat instabila, 72 nollankare. Alla övriga uniform reserv. Areal-MAE .003538 fraktion (0,3538 pp) för alla metoder/schema; största numeriska avvikelse mot observerat ankare < 3e-14. Inte verklig arealnoggrannhet. MSE 5 m och 2,5 m jämförs inte direkt eftersom sanningen aggregeras olika.

| D-scenario (72 vardera) | 5 m MSE/antal detalj | 2,5 m MSE/antal detalj |
|---|---|---|
| Clean | .022872 / 30 | .088711 / 30 |
| Känd blur | .023166 / 30 | .097592 / 30 |
| Dolt registreringsfel | .023427 / 30 | .094679 / 30 |
| Dold PSF | .023201 / 30 | .099901 / 30 |
| Dold förändring inom fönster | .044866 / 16 | .138188 / 16 |
| Fel halo | .045166 / 0 | .145860 / 0 |
| Deklarerat instabilt | .045166 / 0 | .145860 / 0 |

L, 5 m dold förändring: MSE .057175, **sämre** än uniform .045166; 18/72 detaljresultat trots instabilitet. D accepterade också 16 dolda förändringsfall trots att stabilitetsantagandet inte håller. Felaktiga mätmodeller (shift/PSF) kan passera rank/residual, alltså ingen säker finposition. Mask-sparse ger inga D-detaljresultat i båda gridarna. Ingen data om faktiska Sentinel-förskjutningar, stabilitet eller halo; inte visat att 5/2,5 m är verklig effektiv upplösning, faktisk skogsdetektion eller tillräcklig kvalitet för V1.

## 5. Reproduktion och fortsättning

```sh
python3 -m unittest discover -s tests -p 'test_sentinel_*.py' -v
python3 scripts/sentinel_drizzle_synthetic.py
```

Slutlig 42/42 lokala metoder PASS (12 nya + 30 tidigare), compile PASS. Inga externa paket, rasterfiler, workflows, provideranrop eller molnresurser. CI ännu inte verifierad.

T1E: tidsserie inspirerad av transitfotometri och differensfotometri. Fördefiniera injicerad permanent svag förändring, säsongs-/väderbias, korrelerat brus, moln/nodata och stabila kontrollområden; jämför enkel differens mot kontrollnormaliserad ackumulerad signal och avstående. Bevara första/sista giltiga observationsdatum, undvik framtidsläckage och falska nollresultat. T1F injection-recovery, T1G alternativa priorer/osäkerhet, T2/T3 separat gated enligt T1C. Nationell/kommersiell validering inte godkänd.

Ingen ändring av source status, data overview, raster-/lasergrindar, referenskohort, Azure, kostnad eller kundvisning. Central AI_HANDOVER lämnas oförändrad p.g.a. äldre öppna överlapp (#1223, #1168 och #1157); separat checkpoint, samordnad uppdatering återstår.
