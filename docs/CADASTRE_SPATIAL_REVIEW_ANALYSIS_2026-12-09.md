# Cadastre spatial review – read-only analys av kandidatkollisioner

**Underlag:** `cadastre-spatial-review-report.json` från [Cadastre spatial matching pilot #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48358164537), artifact [16310533937](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48358164537/artifacts/16310533937).  
**Källsnapshot:** `20261202T180727Z`. **CRS:** EPSG:3006. **Analysdatum:** 2026-12-09.  
**JSON SHA-256:** `8838c44fae647e11af5bee9828ba820515405d724a20cf74f5dc97c14d4b97ec`.

## Sammanfattning

Rapportens 780 granskningshändelser består av 772 `multiple_matches_review`, 7 `unmatched` och 1 `subthreshold_overlap_only`. Denna analys fokuserar på de 772 flerkandidatfallen och de 7 omatchade fallen. Det är en read-only analys av rapportens pseudonymiserade attribut; den använder inte råa fastighetsreferenser eller geometrier och gör inget juridiskt fastighetsval.

**Huvudresultat:** 606 av 772 flerkandidatfall (78,5 %) har en kandidat vars summerade featurevisa andel av händelsepolygonen är minst 99 %, medan den näst största kandidatens motsvarande andel är under 1 %. Samtidigt finns 37 fall (4,8 %) där ingen kandidat når 75 %. De två mönstren motiverar olika granskningsprioritet, men inte automatiska beslut.

## 1. Kandidatantal

| Kandidater per händelse | Händelser |
|---:|---:|
| 2 | 437 |
| 3 | 213 |
| 4 | 76 |
| 5 | 27 |
| 6 | 8 |
| 7 | 6 |
| 8 | 2 |
| 9 | 1 |
| 15 | 1 |
| 16 | 1 |
| **Totalt** | **772** |

Medianen är 2 kandidater per händelse. 650 händelser (84,2 %) har 2–3 kandidater. Två tydliga outliers har 15 respektive 16 kandidater; det senare fallet har ingen kandidatandel över 15,2 %, vilket gör det till ett särskilt diffust kandidatfall.

## 2. Featurevisa andelar – dominans som granskningssignal

För varje kandidat summerades dess `event_overlap_pct` över rapporterade källfeatures. Kandidaterna rangordnades efter detta mått. Händelserna delades in i ömsesidigt uteslutande granskningsklasser:

| Granskningsklass | Händelser | Andel av 772 |
|---|---:|---:|
| Största kandidat ≥99 %, näst största <1 % | 606 | 78,5 % |
| Största ≥95 %, näst största <5 % | 84 | 10,9 % |
| Största ≥90 %, näst största <10 % | 26 | 3,4 % |
| Största ≥75 %, men inte i ovanstående klasser | 19 | 2,5 % |
| Ingen kandidat når 75 % | 37 | 4,8 % |

Detta visar att många flerkandidatfall har en stark geometrisk dominanssignal. Signalen kan användas för prioritering och manuell granskning, men den bevisar inte vilken fastighet som juridiskt avses. Den mindre kandidaten kan bero på en liten skärning, men rapporten saknar geometri och registerkontext som behövs för att avgöra varför.

**Viktig areabegränsning:** andelarna är summerade per kandidat från featurevisa skärningar. Källfeatures kan överlappa, och summerade skärningsareor är inte union. Kandidatandelar får därför inte summeras till unik täckt händelseyta eller användas som sannolikheter.

## 3. Återkommande kandidatnycklar

De 2 098 kandidatassociationerna motsvarar 1 347 unika run-scopade kandidatpseudonymer.

- 914 kandidatnycklar förekommer i en händelse.
- 433 förekommer i minst två händelser.
- Den vanligaste pseudonymiserade kandidaten förekommer i 16 händelser; nästa i 12.

Återkommande kandidatnycklar kan hjälpa till att hitta kluster av händelser som berör samma pseudonymiserade registerenhetsreferens inom denna körning. De kan inte länkas säkert mellan körningar eftersom HMAC-nyckeln är run-scopad och inte sparas. Ingen lista över enskilda pseudonymer publiceras i detta dokument.

## 4. Flera källfeatures per kandidat

55 av 2 098 kandidatassociationer består av mer än en källfeature: 51 med två features, 3 med tre och 1 med fyra. Dessa förekommer i 46 händelser.

Detta är en konkret granskningsdimension: flera features kan representera uppdelad källgeometri eller register-/objektsemantik. Utan geometrier och källreferenser går det inte att avgöra om de ligger intill varandra, överlappar, är delar av samma fastighetsområde eller har någon annan förklaring. De ska därför granskas separat från fall där varje kandidat motsvarar exakt en feature.

## 5. Subtröskelträffar och semantiska undantag bland flerkandidatfallen

- 126 av 772 flerkandidatfall har minst en feature registrerad som subtröskelöverlapp.
- 76 flerkandidatfall har dessutom minst en exkluderad semantisk skärning: 40 med `outrett`, 39 med `shared_property` och 1 med `fishery`. Kategorierna överlappar: 3 händelser har både `outrett` och `shared_property`, och 1 har både `fishery` och `outrett`.
- Ingen av de 780 rapporterade händelserna har en registrerad boundary-touch-feature.

Detta visar att kandidatlistan inte beskriver hela den geometriska/semantiska situationen. Granskningsunderlaget innehåller också träffar som avsiktligt exkluderats från vanliga kandidater och skärningar under analysgränsen 0,01 m². Gränsen är en teknisk analysparameter, inte en officiell gränstolerans.

## 6. De sju omatchade händelserna

Samtliga sju `unmatched`-händelser har en registrerad exkluderad semantisk skärning:

| Kommun | Antal | Exkluderad semantik |
|---|---:|---|
| Luleå (2580) | 2 | `shared_property` |
| Boden (2582) | 5 | `outrett` |

Det finns alltså inga omatchade fall i rapporten där även den exkluderade semantikräknaren är tom. Det är en viktig ledtråd för fortsatt undersökning: `unmatched` betyder här att ingen kandidat kvalificerade enligt rapportens vanliga kandidatregler, inte att ingen geometrisk skärning över huvud taget registrerades.

Det separata subtröskelfallet ligger i Luleå och har tre `outrett`-skärningar samt en subtröskelfeature.

## 7. Rekommenderad granskningsordning

1. **37 diffusa fall:** börja med händelser där ingen kandidat når 75 %, särskilt de två fallen med 15 respektive 16 kandidater.
2. **46 händelser med flerfeatures-kandidater:** kontrollera om flera källfeatures för samma pseudonym representerar uppdelad eller överlappande geometri.
3. **126 fall med subtröskelfeatures:** bedöm om små skärningar skapar extra kandidater eller påverkar rangordningen.
4. **76 fall med semantiska undantag:** håll `outrett`, `shared_property` och `fishery` åtskilda från vanliga fastighetskandidater.
5. **7 omatchade:** börja med de 5 Boden-fallen med `outrett` och de 2 Luleå-fallen med `shared_property`; undersök källsemantiken innan de klassas som databortfall.

De 606 starkt dominerade fallen kan därefter prioriteras för stickprovskontroll, inte automatiskt godkännas. En geometrisk granskning kräver ett behörigt, skyddat underlag med källgeometrier och registerreferenser; sådant underlag ska inte läggas i det publika repot.

## 8. Begränsningar och säkerhet

- Analysen är baserad enbart på rapportens pseudonymiserade JSON och sammanfattande attribut.
- Rapporten innehåller inte geometrier, FID, asset-URL:er, råa event-ID eller fastighetsbeteckningar. Denna analys kan därför inte avgöra topologi, faktisk gränsdelning, geometriöverlapp eller juridisk registerrelation.
- Pseudonymisering är inte anonymisering. Artifactet publicerades i ett publikt GitHub-repo och ska behandlas som begränsat analysmaterial.
- Areasummor per kandidat är inte union; procentandelar är inte sannolikheter.
- Ingen geometri har ändrats. Ingen union, reparation, förenkling, deduplicering, beständig matchningslagring, Azure-write eller kundpublicering har skett.
- Ingen automatisk juridisk fastighetsbestämning har gjorts.

## 9. Nästa steg

Gör en separat, skyddad och read-only geometrisk granskning av de prioriterade grupperna med behöriga källdata. Först därefter kan man avgöra vilka fall som beror på sliver-överlapp, delade gränser, flera features, semantiska registerobjekt eller verkliga kandidatkonflikter. Behåll alla kandidater och redovisa osäkerhet; utse inte en vinnande fastighet automatiskt.
