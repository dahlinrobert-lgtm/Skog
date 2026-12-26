# PM-035 – flödessymboler för trädslag och areal (2026-12-26)

Work-ID: PM-035-FEED-SYMBOLS-001. Ägaren önskar små symboler i samma kvadratiska pixelstil som Skogssikts logga i avverkningsflödet, med exempel på gran/tall och arealklasser. **Separat offlineprov**, inte vald produktdesign, verkligt beståndsunderlag eller skarp UI.

## Form och information

[Fristående kandidat](../skogskoll/tests/fixtures/pm035-feed-symbols-candidate.html) härleds från befintlig integrerad fyrvyfixture (blob `43a16ff3852dc8f6fa7580952da277f6d2202279`, bas `df62a7cc1e10c6903f83cc2b1b76cb98bf0065db`). Den befintliga godkända loggan behålls exakt; informativa mikrosymboler får egen pixelgeometri. Gran har spetsig krona; tall har en bred, rundad krona med finare pixelrutnät, en brun stam och tre grenar; 50/50 visar två olika träd intill varandra. Mörkgröna, dämpat olivgröna och bruna nyanser är designförslag, inte säsongsloggans palett. Färg är inte enda skillnaden; synlig svensk text visar 100 % gran, 50 % gran / 50 % tall eller 100 % tall. Andelens mätbas (t.ex. volym eller grundyta) behöver fastställas och redovisas före verklig användning.

Arealsymboler är små runda bollar (avsiktlig kontrast mot kvadratiska trädceller). Ägaren uttrycker 2026-12-26 att hektar/bollar är bra; nedanstående prototypintervall bevaras oförändrade (inte produktionsbeslut):

| Bollar | Areal |
|---:|---|
| 1 | >0–5 ha |
| 2 | >5–10 ha |
| 3 | >10–20 ha |
| 4 | >20 ha |

Exakt areal i ha visas alltid, inte enbart klassen. Alla värden i kandidaten (1,0 / 7,0 / 14,0 ha och trädslag) är fiktiva exempelvärden, inte inferens från händelsen. Samma område visar samma symboler på Start och Flöde. För okänd/ej kvalificerad sammansättning eller areal: visa okänt för respektive egenskap, inte en gissad symbol. Bollarna beskriver areal, inte risk/grad av verifiering; ingen uppskrivning av anmälan till utförd händelse. Ingen ny datamodell, trädslagsklassificering, källa eller licensbeslut. Eventuella ytterligare trädslag, blandningsintervall, osäkerhet och andra händelsetyper ska kunna utredas utan att ändra loggan eller innebörd av befintliga statusetiketter.

## Offlinekontroll

`node --test skogskoll/tests/fixtures/pm035-feed-symbols-candidate.test.cjs` – faktiskt 4/4 PASS i disponibel lokal miljö med exakt lästa referensblobbar. Testerna verifierar byteidentisk underliggande fixture när markerade tillägg tas bort, befintlig JS-paritet och parsning, exakt fakta-/symbolparitet för tre syntetiska exempel (5 kort), skarphörniga kvadrater, dekorativa SVG:er med textalternativ i omgivande synlig text, legendens trösklar och deklarerad okänd-semantik. Ingen verklig browserrendering, mätning av småskaleläsbarhet, WCAG eller användartest; framtida runtimeklassning och saknad-datahantering är ännu inte implementerade.

Ingen ändring av befintlig fixture, produktstatus, källdata, liveflöde, portal, workflow, V1-scope, behörighet eller kostnad. Förslag: ägargranska silhuetter, trösklar och placering, därefter kvalificera separat presentation på befintlig PM-035-acceptansmatris inklusive 320/390 px och textstress. Verkligt datakontrakt för andel och areal samt rättigheter och kvalitet måste verifieras före produktintegration. 

## Ägariteration: detaljerad tall och avverkningsstatus (2026-12-26)

#2389 är verifierat mergad på `643eee271581bb5591ec18cd70077a0c6a27693b`. Förslaget med 14 celler och endast tre gröna pixlar i öppna #2390 avvisades visuellt av ägaren före merge. Det ersätts i samma öppna PR, med tidigare commit bevarad. Ny tall utgår från första tallens bredare, rundade form: 73 kvadratiska celler om 1,65 × 1,65 (tidigare 3×3), på samma skala och i befintliga tre placeringar. Längre synlig brun stam, tre bruna sidogrenar och mer detaljerad grön krona. Granens exakta geometri, hektarbollar, värden, intervall och masterlogo bevaras.

Ägarönskemål om två nya händelseikoner: motorsåg + sammanhängande hel stock för avverkningsanmälan (planerad, utförande ej verifierat); två avskilda stockdelar för utförd avverkning enligt uppgiften. Samma pixelstil, små kvadratiska celler. Ikonerna ligger vid de befintliga texttitlarna på Start/Flöde; de förmedlar inte självständigt bevis om utförande. Osäker satellitobservation får ingen av dessa symboler. Övriga händelsetyper, status, källgränser, detaljer, navigering, filter och originalfixture oförändrade.

4/4 original och 6/6 kandidat lokalt PASS med befintligt testkommando. Två nya prov pinnar exakt fin tallcellgeometri, bruna stamceller i varje rad och de tre placeringarna samt att såg/stock endast finns vid respektive observerade exempelrubrik, att utförd-symbolen har ett visuellt mellanrum, och att ikonerna är dekorativa med befintlig text. Ingen verklig browserrendering eller användaracceptans. Ingen verklig kunddata, rättighets-, produktions-, schema-, workflow- eller driftändring. Ny visuell ägargranskning och därefter kvalificerad mobilacceptans.

## Ägariteration – yxa och identiska yttermått

Ägaren vill jämföra tallen i granens valda dimensioner och ersätta motorsågen med yxa. Båda soloträden har redan exakt `viewBox="0 0 29 34"` och 24 × 28 CSS px (granen 22 celler, tallen 73). Ingen ändring av trädsymbolernas SVG eller CSS; parsymbolen kvar. Yxan har brunt diagonalt skaft och stålfärgat huvud i 24×16 pixelmatris, tillsammans med exakt bevarad hel stock. Två förekomster på Start/Flöde. Delad stock för utförd, statusord, hektarbollar, grundfixture, logga, JS och datagränser oförändrade. 7/7 lokala testmetoder PASS; ny kontroll av gemensam solostorlek, yxans celler och bevarad stock. Ingen verklig browserrendering eller användaracceptans. Samma öppna #2390 uppdateras utan force-push.

## Ägariteration – bågsåg och godkänd tallform

Ägaren godkänner nu tallens 73-cellssilhuett som designkandidat och önskar prova bågsåg i stället för yxa. Soloträdens 24 × 28 CSS px, gran-/tall-SVG och övrigt symbolspråk förblir byteidentiska. Ny planerad-symbol: välvd dämpat brun bågram, mörkt handtag och stålblad direkt ovanpå den exakt bevarade liggande hela stocken, 50 verktygsceller. Två förekomster på Start/Flöde. Delad stock för utförd, statusord, hektarbollar, grundfixture, logga, JS och datagränser oförändrade. Bågsåg är designförslag, inte ännu godkänt av ägaren. 7/7 lokala testmetoder PASS; kontroll av bågram, blad, handtag, stock och gemensam solostorlek. Exakt rollback av enbart planerad-SVG och legend ger föregående kandidat. Ingen verklig browserrendering eller användaracceptans. Samma öppna #2390 uppdateras utan force-push.

## Ägariteration efter #2390 – stående och fälld tall

#2390 verifierat mergad på `908171ffe7a7acc39475ffe948785e13365921b4`. Ägaren vill börja om med ikoner för planerad respektive utförd avverkning och återanvända vår godkända tall som objekt. Kandidat ersätter bågsåg/stock och delad stock med samma exakta 73-cellstall: stående med fyra sidostreck i varm ockra för anmälan (utförande ej verifierat), respektive fälld tall roterad 90 grader och separat brun stubbe med ljus kapyta. Tallens SVG-celler är byteidentiska med trädslagsikonen; endast proportionell placering och rotation i händelseikonen. Händelseikonernas gemensamma 48×32 viewBox visas i befintliga 36×24 CSS px. Inga verktyg eller fristående stockar i förslaget. Tallen i händelseikonen representerar ett träd, inte påstående om faktiskt trädslag. Gran-/tallikoner för sammansättning, hektar/bollar, logga, statusord, originalfixture, JS, navigation, filter, övriga händelser och datagränser oförändrade. 7/7 lokala testmetoder PASS; verifierar exakt återanvändning av godkänd tall i båda lägen, placering och rotation, rätt status, mark/stubbe samt befintliga regressioner. Ingen faktisk browserrendering eller användaracceptans. Ingen verklig data-, rättighets-, produktions-, schema-, workflow- eller driftändring. Ny visuell ägargranskning och därefter kvalificerad mobilacceptans.

## Ägariteration – huggande yxa, utförd ikon godkänd

Ägaren godkänner designen för utförd avverkning (fälld tall med stubbe) och vill ha fler pixlar och huggande yxa i planerad-symbolen. Kandidaten behåller stående tall byteidentiskt, ersätter fyra ockramarkeringar med detaljerad yxa på 107 skarphörniga 0,8×0,8 celler (brunt diagonalt skaft, stålfärgat huvud mot stammen). Ingen förändring av yttermått, fälld tall/stubbe, gran/tall som trädslagsikoner eller hektarbollar. Händelseikon visar anmälan, inte utförandebevis. 7/7 lokala testmetoder PASS; kontroll av 107 unika yxceller, kontaktgeometri, identisk stående/fälld tall, dekorativa SVG:er, status och originalfixture. Återställning av endast yxans markerade grupp och legend återger exakt föregående kandidat. Öppet #2391 uppdateras utan force-push. Ingen verklig browserrendering/acceptans, verkliga data eller driftändringar.

## Ägariteration – korrigerad yxvinkel

Ägaren bedömer föregående yxvinkel som fel. Provet ritar om endast yxans pixlar: stålegg snett mot stammen från höger, brett huvud vid kontaktpunkten, brunt skaft från yxhuvudets öga nedåt åt höger i stället för uppåt. 105 kvadratiska celler om 0,8 × 0,8; exakt samma tall, utförd ikon, hektarbollar och övrigt gränssnitt som föregående revision. Vinkeln är ett nytt designförslag, inte ägargodkänd. 7/7 lokala testmetoder PASS; ingen browserrendering eller produktion. Samma öppna #2391 utan force-push.

## Ägariteration – stor upprätt yxa med skarp egg

Ägaren vill ha stående yxa nästan lika stor som trädet och vasst utseende på yxbladet. Endast planerad yxgrupp och motsvarande legendtext ändras: 207 kvadratiska celler om 0,8 × 0,8, uppåtvänt stålfärgat huvud med bred utfläkt egg, ljus enkelpixelkant och separat fasnyans, upprätt brunt skaft med svag kurva. Yxans pixelyta är 26,4 modellenheter hög, jämfört med tallens återanvända ca 27,9; samma 48×32 viewBox, samma placering av tall, bevarad utförd ikon och övrigt gränssnitt. 7/7 lokala testmetoder PASS; kontroll av eggfärg, höjd, cellstorlek, unika pixlar och ikonens gränser. Ny designkandidat, ej ägargodkänd eller browserverifierad. Samma öppna #2391 utan force-push, ingen produktionsändring.
