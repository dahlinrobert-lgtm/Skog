# Hierarki för matchning mellan skogshändelse, arealobjekt och fastighet

## 2026-12-07 – Ärendeidentitet, samordnad avverkning och primär fastighetskandidat

- En skoglig avverkningsanmälan/händelse ska behålla sin egen källidentitet. Händelser får inte slås ihop eller betraktas som ett gemensamt ärende enbart för att de ligger nära varandra, berör närliggande fastigheter eller kan utföras av samma skogsföretag/entreprenör.
- Samordning av maskiner, transporter eller entreprenör mellan flera fastigheter är en operativ omständighet, inte bevis för gemensam anmälan eller gemensam fastighetsägare.
- Skilj på (a) eventuell fastighetsuppgift som uttryckligen finns i källärendet, (b) geometriskt berörda fastighetsreferenser och (c) en härledd primär fastighetskandidat. Dessa uppgifter får inte blandas ihop.
- Den nuvarande pilotens attribut-allowlist innehåller `OBJECTID`, `Beteckn`, `Kommunnr`, `Kommun`, `Inkomdatum`, `AnmaldHa`, `Avverktyp`, `ArendeStatus` och `Lan`; den innehåller inte någon verifierad fastighetsreferens från själva anmälan. Därför kan piloten i nuläget endast härleda fastighetskoppling geometriskt. `Beteckn` behandlas som händelse-/ärendeidentitet, inte som fastighetsbeteckning.
- För varje händelse ska alla kvalificerade positiva arealöverlapp bevaras och grupperas på unik `registerenhetsreferens`. Beräkna därefter varje fastighetsreferens andel av händelsepolygonen. Största geometriska andel blir `primary_property_candidate`; övriga träffar bevaras som sekundära överlapp. 99/1 är ett tydligt exempel på en dominerande kandidat.
- Beräkningen ska undvika dubbelräkning när flera källfeatures med samma referens täcker samma del av händelsen. Härledd täckningsarea får användas för beräkning, men källfeatures, deras identiteter och proveniens ska alltid bevaras oförändrade.
- Andelarna ska redovisas mot händelsepolygonens areal och får inte normaliseras till 100 procent om det finns luckor eller exkluderade ytor. Om olika fastighetsreferenser överlappar varandra kan andelarna tillsammans överstiga 100 procent; detta ska flaggas, inte döljas.
- En dominerande geometrisk kandidat är inte juridiskt ägandebevis och ska inte beskrivas som den fastighet som anmälaren uppgett. Om en källuppgift om anmäld fastighet senare verifieras ska den lagras separat från den geometriskt härledda primärkandidaten.
- Ingen fast numerisk gräns för när en dominerande kandidat är tillräckligt säker beslutas i detta dokument. Nära fördelningar (t.ex. 51/49) ska kunna markeras som tvetydiga; gräns/marginal kalibreras efter den verkliga read-only-piloten. Inga kandidater får tappas bort.
- Detta är ett dokumenterat analysbeslut, inte en ändring av matcharens implementation. Nästa steg är att köra den redan godkända read-only-piloten och därefter lägga till separat beräkning/tester för primär kandidat, sekundära överlapp, överlappsdubbelräkning och tvetydighet.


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

## 2026-12-08 – Neutral kundredovisning av fastighetsöverlapp

### Produktbeslut

Skogskoll ska vara en neutral informationsförmedlare och får inte bedöma vilken fastighet som är den rätta när en skogshändelse geometriskt överlappar flera fastighetsreferenser. En internt beräknad största överlappsyta får därför inte presenteras som en utsedd primär eller juridiskt korrekt fastighet.

- Redovisa varje unik fastighetsreferens som har ett kvalificerat geometriskt överlapp, tillsammans med beräknad överlappsarea och andel av skogshändelsens polygon.
- Kundtext ska beskriva resultatet som exempelvis ”geometriskt överlapp med fastighet X: cirka 99 % (5,00 ha)”. Undvik ”rätt fastighet”, ”tillhör” eller andra formuleringar som antyder ett rättsligt ställningstagande.
- Ingen fastighet väljs bort eller utses till vinnare på grund av att den har störst andel. Intern sortering för presentation får inte uttrycka juridisk säkerhet.
- En preliminär presentationsgräns på 1 m² används som produktförslag för vilka överlapp som visas som separata fastighetsrader. Gränsen är inte en myndighetstolerans eller bedömning av gränsens riktighet. Alla råa träffar, även under 1 m², ska bevaras i analysunderlag och proveniens.
- Arealandelarna ska beräknas mot händelsepolygonens area och får inte normaliseras till 100 %. Överlapp mellan olika referenser och eventuell dubbelräkning ska kunna redovisas öppet.
- Källmyndighet, dataset/produkt, källversion eller hämtningstid, beräkningsmetod och använd tröskel ska kunna följas i dokumentation och teknisk proveniens.

### Källansvar och kundinformation

- Lantmäteriet är källan för den fastighetsindelning och de registerreferenser som används i den aktuella integrationen.
- Skogsstyrelsen är källan för avverkningsanmälans geometri och dess attribut.
- Skogskoll ansvarar för själva geometriska överlappsberäkningen. Beräkningen är inte utförd eller godkänd av Lantmäteriet.
- SCB ska inte anges som källa för fastighetsgränser när underlaget kommer från Lantmäteriet. SCB kan anges för de statistikuppgifter som faktiskt hämtas därifrån.

Föreslagen kundtext:

> Fastighetsuppgifterna bygger på Lantmäteriets geografiska registerunderlag. Överlapp och arealandelar har beräknats av Skogskoll genom geometrisk jämförelse med avverkningsområdets geometri. Uppgifterna är vägledande och utgör inte ett juridiskt ställningstagande om fastighetsgränser eller äganderätt.

Källhänvisning och spårbarhet är viktiga, men innebär inte att myndigheten har granskat Skogskolls beräkning eller garanterar dess utfall.

### Konsekvens för intern modell

Den interna kandidat-/matchningsmodellen får fortsatt användas för att identifiera och gruppera unika registerenhetsreferenser samt beräkna överlapp. Fält eller statusar som antyder att Skogskoll har utsett en ”primär/rätt” fastighet ska inte exponeras i kundgränssnittet. Eventuell intern sorteringsordning är endast teknisk och ska märkas därefter.

**Status:** produktbeslut dokumenterat; 1 m² är en föreslagen presentationsgräns som ska verifieras mot verkliga pilotutfall innan den låses i produktionslogik.
