# Hierarki för matchning mellan skogshändelse, arealobjekt och fastighet

**Status:** tekniskt beslut för fortsatt read-only-pilot  
**Datum:** 2026-12-07  
**Omfattning:** Lantmäteriets `registerenhetsomradesyta` och skogliga händelsepolygoner

## Beslut

Matchningen ska ske **arealobjekt först och fastighetsreferens därefter**:

1. Skär varje händelsepolygon mot varje relevant källfeature i `registerenhetsomradesyta`.
2. Bevara varje positiv arealöverlapp som en separat områdes-/featureträff med källans kommun, paket-hash, lager och FID.
3. Gruppera därefter områdesträffarna på `registerenhetsreferens` för att bilda fastighetskandidater.
4. Klassificera händelsen utifrån antalet unika kvalificerade referenser: en kandidat, flera kandidater för granskning eller ingen kandidat.

Detta är en teknisk kandidatkoppling. Den fastställer inte juridiskt ägande, fastighetsrättslig tillhörighet eller att en anmäld avverkning faktiskt har utförts.

## Varför denna ordning?

`registerenhetsomradesyta` är den faktiska arealrepresentation som kan skäras mot händelsepolygonen. En registerenhet kan ha flera separata källfeatures/områdesdelar. Om vi börjar med att slå ihop allt till en fastighetsgeometri riskerar vi att dölja vilken del som berörs, förlora proveniens och göra överlappsräkning svårare att granska.

Områdesnivån ger därför den mest detaljerade evidensen. Fastighetsnivån är en efterföljande gruppering via källans `registerenhetsreferens`, inte en ersättning för områdesgeometrin.

## Fördelar och nackdelar

| Val | Fördelar | Nackdelar/risker |
|---|---|---|
| Område först, fastighetsreferens sedan (valt) | Visar exakt vilka källfeatures som berörs; bevarar flera områdesdelar; spårbarhet till FID och paket; flera fastighetskandidater kan redovisas utan att välja vinnare | Fler rader och mer komplex rapport; samma fastighet kan ge flera områdesträffar; kräver noggrann gruppering utan dubbelräkning |
| Fastighet först genom union/dissolve | Enklare översikt och färre geometrier i en kartvy; kan vara effektivt för vissa sammanfattningar | Döljer delområden och källfeature-proveniens; kan maskera överlapp/dubbletter och specialsemantik; union är en härledd geometri som måste versions- och källspåras; risk att felaktigt ge intryck av en enda juridiskt entydig polygon |

## Viktiga beräkningsregler

- Behåll källfeatures oförändrade. Ingen union, dissolve, reparation, förenkling eller deduplicering i matchningssteget.
- Räkna unika `registerenhetsreferenser` för fastighetskandidatens status, inte antalet områdesfeatures.
- Behåll alla områdesträffar under respektive referens. Två områdesfeatures med samma referens är **en fastighetskandidat**, inte två fastigheter.
- Summera inte skärningsarealer över områdesfeatures utan särskild överlappskontroll; källfeatures kan överlappa och en summa kan dubbelräkna samma mark.
- Redovisa både antal områdesfeatures och antal unika fastighetsreferenser.
- En händelse som skär flera olika referenser blir `multiple_matches_review`; välj aldrig automatiskt största överlapp som vinnare.
- Samfällighet, 3D, fiskeri, outrett, saknad referens och okänd semantik ska fortsatt hållas utanför automatisk fastighetsmatchning och redovisas som särskilda utfall.
- Gränskontakt utan positiv arealöverlapp är inte en match. Analysgränsen 0,01 m² är en parameter, inte en officiell tolerans.

## När kan fastighetsnivå först användas?

En separat, härledd fastighetsgeometri kan senare användas för snabb kartvisning eller grov filtrering, om den är versionsbunden och kan återskapas från alla ingående källfeatures. Den får inte ersätta områdesnivåns evidens i matchningsrapporten. Eventuell optimering måste verifiera att den inte ändrar matchningsutfall eller döljer specialfall.

## Nästa pilot

Den befintliga matcharen gör redan områdesintersektion och klassificerar därefter på unika registerenhetsreferenser. En syntetisk regression ska säkra det centrala fallet: två separata områdesfeatures med samma referens ska ge två bevarade områdesträffar men en fastighetskandidat. Därefter körs den riktiga temporära Luleå/Boden-piloten med samma hierarki och aggregerad rapportering.
