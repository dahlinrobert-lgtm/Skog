# PM-035 – Grafisk riktning för Skogssikt V1

Arbets-ID: `PM-035-V1-VISUAL-PROTOTYPE` · 2026-12-23  
Status: ägarvald designriktning från dialog; separat prototypkandidat skapad; browser- och slutlig acceptans återstår. Webb/mobilwebb först. Ingen produktionsrelease.

## Ägarens val

- Fyra huvuddestinationer: **Start**, **Flöde**, **Min bevakning**, **Sök / Utforska**. Start med ett kort skogligt förändringsflöde; Flöde med utökad historik och filter; Min bevakning med egna områden och aviseringar; Sök / Utforska med karta, sökning och lager.
- Pixelträdet är vald symbolriktning: identisk grundgeometri, fyra säsongspaletter. Symbol utan text på mobilens hemskärm, favicon och i gemensamt sidhuvud på alla huvudvyer. Slutlig geometri, småskaleläsbarhet och varumärkesgranskning återstår.
- Typografi B: modern nordisk, luftiga versaler i ordmärket SKOGSSIKT. Ordmärket kan användas på webb och lanseringsytor men behöver inte ligga i fotobannern. Ingen ® utan bekräftad registrering.
- Startsidan lyfter verkliga naturfotografer med växlande skogsfoton. Bilden ska få egen yta och fotografens namn ska vara synligt; eventuell plats och portfolio efter rättighetskontroll och samtycke för publicerade uppgifter. Inget krav på ordmärke över bilden.
- Min Karta och Hemnet används som inspiration för enkel kartanvändning och navigation, inte som mallar för kopiering av gränssnitt eller varumärken. Skogssikt har egen form, färg och ikoner.

## Nuläge och passning

Granskat main: `skogskoll/index.html` visar fem länkar (Flöde, Karta, Bevakningar, Historik, Konto), två emoji-träd och testlägesbesked. `skogskoll/assets/css/tokens.css` och `app-shell.css` innehåller befintliga färger och responsivt skal. Återanvänd dessa som grund; ingen parallell produktarkitektur.

Fyrfliksförslaget grupperar tidigare destinationer enligt [webbarkitekturen](SKOGSKOLL_WEB_ARCHITECTURE.md): översikt → Start, flöde/historik → Flöde, bevakningar → Min bevakning, karta/sök → Sök / Utforska. Konto och inställningar nås via separat tydligt märkt kontroll. Historikfunktionalitet får inte tappas. Mobil: bottennavigering; dator: motsvarande synlig navigation. Symbolens hemåtgärd är förslag att användartesta.

## Fotoredaktion och rättigheter

Första iterationen använder endast markerad platshållare; ingen bild hämtad eller godkänd. Föreslagen senare redaktion: regelbundet manuellt växlande bild med separat krediteringsrad, foto-/fotografinformation och eventuellt länk med samtycke. Föreslaget veckointervall är inte låst. Behåll neutral reservbild/ton om inget godkänt foto finns. Verkliga bilder från människor är målet, AI-genererade skisser räknas inte som licensklarerade fotografier. Exakta koordinater för känsliga naturmotiv ska inte publiceras.

Per foto: originalkälla, fotograf, licens och version, verifieringsdatum, kommersiell användning, beskärning/bearbetning, krediteringskrav, motiv-/modell-/egendomsrättigheter, publiceringsmedgivande där tillämpligt och återkallelse/avpubliceringsrutin. Ingen användning i varumärke utan uttrycklig rätt. Fotomosaik för marknadsföring kan utredas separat, inte krav för pixelträdet.

## Nästa prototyp och acceptans

1. Kandidat: [separat offline, klickbar fyrfliksskiss](../skogskoll/tests/fixtures/pm035-visual-prototype.html) med syntetiska händelser och neutral foto-/kartplatshållare. Gemensam pixelträdsikon, kontolänk, naturfoto med krediteringsyta, kort startsidesflöde. Ingen nätverksåtkomst, auth, verkliga platser, larm eller lagring.
2. Jämför fyra säsongspaletter på samma pixelgeometri (inklusive små favicon-/appikonskalor). Kontrollera textkontrast, målområden, fokus, tangentbordsnavigering, läsbar text, mobil/dator, zoom och tom-/fel-/laddningstillstånd. Apphemskärmens ikon kan senare vara fast standardvariant; dynamiskt byte är plattformsberoende och ej beslutat eller verifierat.
3. Licensinventera första riktiga fotokandidater. Testa foto utan ordmärke, synlig kreditering, reserverad plats och läsbarhet vid bildbyte. Inga verkliga fotografnamn i exempel.
4. Ägaren granskar skissen, därefter representativa användare: hitta senaste förändringen, hitta historik, nå bevakningar, sök område, identifiera fotograf, öppna konto och återgå till Start utan att tappa befintlig funktionalitet.
5. Separat godkännande före produktionsintegration, varumärkesanvändning, licensierad fotopublicering och eventuell app/PWA. PM-035-A–C är inte fullständigt verifierade; prioritet och beroenden kvarstår. PM-028:s mandat och tidigare produkt-/data-/rättighetsgrindar kvarstår.

## Kontroll av prototypkandidaten

Lokal Python HTMLParser: fyra navigeringsknappar, motsvarande fyra paneler, exakt en initial synlig panel och en aktiv länk, unika ID:n, inga externa src/href/action eller nätverks-/lagrings-API:er enligt statisk kontroll. Inline-scriptet passerade Node 24 `--check`. Chromium saknade körbar binär i arbetsmiljön: webbläsarkontroll blockerad, inte PASS. Klickflöden, mobil/datorrendering och tillgänglighet återstår; inga riktiga användartester.

Heuristisk designbedömning, inte genomförda användartester. Inga ändrade datakontrakt, källor, behörigheter, produktionssidor, aviseringar eller driftskostnader.

## Typografiiteration – skog och insikt (2026-12-23)

Ägarens återkoppling efter #2146: förflytta associationen från data mot insikt och balansera skogens mjuka värden med den analytiska precisionen. Tidigare B-val (modern nordisk) kvarstår som riktning, men versaler och stort bokstavsavstånd omprövas. Pixelträdet behålls; det bär teknikassociationen utan att även ordmärket behöver vara tekniskt.

Prototypens designprov i Konto erbjuder tre lokala typografiska uttryck med samma ordmärke i blandad skiftläge (Skogssikt):
- A – Mjuk nordisk: system-ui, vikt 500, litet bokstavsavstånd. Rekommenderad kandidat, inte slutligt ägarval.
- B – Naturnära, redaktionell: Georgia, vikt 400, normalt bokstavsavstånd. Varmare kunskapsprofil.
- C – Luftig, modern: system-ui, vikt 350, något större bokstavsavstånd. Närmast tidigare luftiga nordiska uttryck.

Lokala fontstackar och vikter är endast jämförelseunderlag; rendering och viktstöd varierar mellan enheter. Ingen fontfil har hämtats, distribuerats eller licensgranskats. Ordmärket, inte UI:s brödtext eller navigation, påverkas av valet. Mobilens header behåller symbolen; provrutan visar varje ordmärke även på mobil. Symbolens geometri och paletter, fyra vägar, fotobanner utan ordmärke, säkerhets- och datagränser oförändrade.

Budskap att överväga: "Se skogen med nya ögon", "Förstå skogen i förändring" eller "Närmare din skog". Dessa är förslag, inte beslutade slogans eller ändringar av appinnehållet. Ingen varumärkesgranskning. Nästa: ägaren väljer typografisk riktning efter visuell jämförelse på mobil och dator; först därefter undersöks lämpliga exakta typsnitt, licenser, svenska tecken, vikter och småskalig läsbarhet. Fotokandidater och licensinventering återstår.

Lokal kontroll: HTMLParser fyra flikar/paneler, en initial panel, unika ID:n, tre typval och inga externa URL:er/API:er enligt statisk kontroll PASS; Node 24 syntax PASS; syntetisk DOM-shim tre giltiga val, ogiltigt värde och 22 pixelrektanglar PASS. Ingen verklig browserrendering eller användartest; Chromium-binär saknas fortfarande.

## Ägarval A och föreslagen budskapshierarki (2026-12-23)

Efter att #2147 mergats väljer Robert A – mjuk nordisk typografisk riktning (Skogssikt med inledande versal, gemener, måttlig vikt och litet bokstavsavstånd). Detta är det aktuella valet, vilket ersätter tidigare B som slutlig riktning; tidigare jämförelser bevaras som historik. Prototypen har redan A som standard. Exakt fontfamilj, licens, svenska tecken, visuell läsbarhet och varumärkesgranskning återstår.

Ägaren uttrycker positiv återkoppling på "Se skogen med nya ögon" och frågar om en eller flera slogans. Rekommendation (inte slutligt godkänd): en stabil huvudslogan "Se skogen med nya ögon." samt flexibla kompletterande budskap utifrån sammanhang: "Förstå skogen i förändring" (Flöde), "Närmare din skog" (Min bevakning), "Upptäck mer av skogen" (Sök / Utforska), "Från förändring till insikt" (analyskommunikation). Dessa är exempel på extern kommunikation, inte krav på text i varje appvy. Fotobanner ska även fortsättningsvis låta fotografiet och krediteringen stå i centrum. Inget nytt innehåll eller produktionsändring; separat ägarbekräftelse och varumärkesgranskning före låsning/publicering av slogan.

Nästa: jämför exakta licenskontrollerade typsnitt inom A, kontrollera småskalig läsbarhet på mobil/dator; föreslå konkret typografisk profil och invänta bekräftelse av huvudslogan. Foto- och webbläsaracceptans kvarstår. PM-035-A–C, P2 och tidigare grindar oförändrade.

## Ägarfastställd ikonproportion – 2026-12-23

Robert anger att logotypens dimension ska följa den uppladdade referensbilden. Den valda geometrin ersätter tidigare ungefärlig provgeometri. Referensfil: `1798049715269.png`, PNG RGBA 216 × 216, SHA-256 `90ae3132cfcb78ab5a900ebfe83ef16ab8541f90f7662a306e60428377e344d2` (originalet bevaras i ägarens bilaga; inte kopierat till repot).

Mätt på källbildens pixelmask: trädets grönfärgade utsträckning x=41–174, y=30–183 inklusive (134 × 154 px, cirka 62 % bredd, 71 % höjd); 22 celler i åtta rader med 1,1,3,3,5,7,1,1 celler. Transparenta hörn, bakgrund RGB 16,44,32 = #102C20. Centrumfärger #C5E87C, #91C64E, #60953D.

Normaliserad, skalbar [SVG-referens](../skogskoll/tests/fixtures/pm035-pixel-tree-reference.svg) (vektortolkning av raster, inte byteidentisk):
- viewBox 0 0 216 216; bakgrundskvadrat 216 × 216, hörnradie 54; ingen text.
- 7 kolumner × 8 rader, 17,5 × 17,5 strikt kvadratiska celler med raka 90-gradershörn (ingen rx/ry), 19,5 steg, 2 mellanrum. Endast bakgrundens hörn är rundade. Explicit kvadratisk visningsyta och proportionell skalning (preserveAspectRatio xMidYMid meet). X = 40,75 + 19,5 × kolumn; Y = 30,25 + 19,5 × rad. Vektorns yttre cellgränser x 40,75–175,25, y 30,25–184,25. Trädets mittaxel x 108; bibehåll marginalerna och formen vid proportionell skalning. Normaliseringen approximerar antialiasade rasterkanter.
- Rader som sju kolumner, punkt = ingen cell, L = ljus, M = mellan, D = mörk:
  `...M...`, `...D...`, `..DML..`, `..DML..`, `.MLDML.`, `DMLDMLD`, `...L...`, `...M...`.
- Alla säsongsvarianter byter endast dessa tre tonvärden, bakgrund, placering och cellordning oförändrade. Referenspaletten motsvarar prototypens vårpalett; sommar kvar som tidigare prototypstandard, inte nytt säsongsbeslut.
- Detta är proportionell formreferens; respektive plattforms ikonmask, säkerhetszon, småskalig läsbarhet, export och varumärkesgranskning behöver verifieras före release. Ingen ny sloganstatus.

Prototypens inline-pixelträd är uppdaterat till samma koordinater som SVG. Lokal Python/Pillow: 22/22 vektorcellcentrum matchar referens-PNG:s exakta RGB och position, 22 unika centrum, SVG-bg/viewBox verifierade. Node syntax PASS; syntetisk DOM-shim: referenspalettens alla rektangelattribut matchar SVG, fyra distinkta paletter med exakt oförändrad geometri PASS. Ingen pixelperfekt kantjämförelse, verklig browserrendering eller användartest; Chromium-binär saknas fortfarande. Ingen extern bild/font, kundvisning eller produktionsändring.

Nästa: kontrollera ikon vid 16/24/32/44/48/192/512 px och plattformsanpassning, välj licenskontrollerat typsnitt inom A, därefter fotokandidater. Tidigare sloganbeslut kvar som förslag, P2/delmål och övriga grindar oförändrade.

**Korrigering före merge av #2149:** Robert betonar kvadratiska pixlar. Tidigare vektor hade redan lika sidlängder men en liten hörnradie 1, vilket tas bort. Alla 22 celler har nu 17,5 × 17,5 utan hörnradie; den tidigare proportionen, mittaxeln, avstånden, färgordningen och bakgrundens rundning förblir identiska. Master SVG 216×216 och prototypens header 44×44 med explicit proportionell skalning. Lokal XML-kontroll av 22/22 kvadrater, ingen rx/ry på cellerna, yttre hörnradie 54 och kvadratisk viewport PASS. Node syntax samt syntetisk DOM-shim: referens-SVG och prototypattribut exakt lika, fyra säsonger med 22 skarphörniga kvadrater och oförändrad geometri PASS. Försök till rasterrendering blockerades (rsvg-convert saknas, även fallback nekad av miljön); ingen visuell browser-/rasteracceptans hävdas. Ägarens visuella bekräftelse återstår. Ingen produktion eller rättighetsändring.

## Ägargodkänd kvadratisk ikon och rasterprov (2026-12-23)

#2149 verifierad mergad på `5ab84fa8bacb06bf4d6aa3463de57c86689f54cd`. Robert bekräftar att korrigerad version med 22 skarphörniga kvadrater nu är bra. Behåll 216×216 master, ikonens form, marginaler, färgordning och endast rundade bakgrundshörn; varken färgpalett eller geometri ändras i detta steg.

[Manuell offline-rasterrepetition](../skogskoll/tests/fixtures/pm035-icon-raster-rehearsal.cjs) pinnar käll-SVG SHA-256 `39c53e88a3b77692a96483292a8f9ccb8eb42e7867771025aebefb5c2b6fdda8`, jämför definierade säsongspaletter mot befintlig prototyp och renderar självständigt 28 PNG-buffertar i minnet. Ingen bild publiceras, ingen ny dependency/install eller CI-trigger. För redan provisionerad Sharp: `node skogskoll/tests/fixtures/pm035-icon-raster-rehearsal.cjs`. Lokal Node 24.24.0, Sharp 0.35.6, librsvg 2.63.4, Cairo 1.18.6. Självständig grannräkning: 14 horisontella + 15 vertikala = 29; första provets felaktiga 31 korrigerades före omkörning.

Resultat identiska i alla fyra paletter (antal provpunkter, inte full visuell läsbarhetsmätning):
| Storlek px | Cellbredd px | Mellanrum px | Icke-bakgrundsfärgade centrum /22 | Exakt centrumfärg /22 | Exakt bakgrund i grannmellanrum /29 |
|---:|---:|---:|---:|---:|---:|
| 16 | 1,296 | 0,148 | 22 | 0 | 0 |
| 24 | 1,944 | 0,222 | 22 | 10 | 0 |
| 32 | 2,593 | 0,296 | 22 | 22 | 0 |
| 44 | 3,565 | 0,407 | 22 | 22 | 0 |
| 48 | 3,889 | 0,444 | 22 | 22 | 0 |
| 192 | 15,556 | 1,778 | 22 | 22 | 21 |
| 512 | 41,481 | 4,741 | 22 | 22 | 29 |

28/28 dimensioner och samtliga hårda provvillkor PASS: 22 synliga centrum i alla renderingar, exakt centrumfärg vid 192/512 och alla 29 exakta mellanrumsprover vid 512. Vårpalettens 16, 44 och 192 px granskades även visuellt i lokal rendering: silhuett igenkännbar för granskaren, mindre mellanrum blir visuellt komprimerade. Ingen claim om att alla pixlar kan särskiljas vid små storlekar. Rekommendation: behåll mastergeometri, använd små ikoner som silhuett; 32+ för exakta centrumtoner i denna renderer, 192/512 för mer tydlig separation, utan att låsa verklig plattformsstorlek. Inga förenklade varianter utan separat beslut.

Detta löser det tidigare blockerade lokala rasterprovet, inte browser-/plattformsmask-/tillgänglighets- eller användaracceptans. Ingen förändring av master-SVG/prototyp, ingen appinstallation, produktionsrelease eller aktiv ikonrotation. A-typografins exakta fonter/licenser är nästa konkreta designuppgift; därefter autentiska fotokandidater. Slogan fortsatt förslag, P2/delmål och övriga grindar oförändrade.

## Exakt typografiprov inom ägarvald riktning A (2026-12-23)

#2150 verifierad mergad på `320c3c12aab8e80664cbcf785234f7e2d6dc88bb`. [Visuell SVG-jämförelse](../skogskoll/tests/fixtures/pm035-font-comparison.svg) med tre faktiska fontfamiljer; numren 1–3 är nya kandidater **inom** tidigare vald riktning A, inte de tidigare A/B/C-riktningarna. Samma godkända referensikon (ingen geometriändring), Skogssikt i blandat skiftläge, ordmärke 48/22 px vikt 500, föreslagen slogan 27 px vikt 400, svenska tecken vid 18 px vikt 400.

| Kandidat | Uttryck (designbedömning) | Verifierad viktaxel | Skogssikt 22 px, formad bredd i lokalt prov |
|---|---|---|---:|
| 1. Source Sans 3 | Humanistisk och balanserad; rekommenderad för skog och insikt | 200–900 | 88,47 px |
| 2. Nunito Sans | Mjukare och vänligare | 200–1000 | 95,03 px |
| 3. Manrope | Geometrisk, mer strukturerad/teknisk | 200–800 | 100,36 px |

### Fontkällor och rättigheter

Tre originalfiler hämtade från Google Fonts-repot via GitHub för lokal verifiering, inte som en del av app, inget nytt paket. Respektive originalfont och OFL.txt kontrollerade 2026-12-23. Alla tre licenser anger SIL OFL 1.1. Kommersiell användning och inbäddning medges enligt licensvillkoren; distribuera fontprogrammet med fullständigt tillhörande copyright och licens, sälj inte fonten separat och respektera eventuell reserverad fontbenämning vid modifiering (Source Sans 3: Source). SVG-provet är ett grafiskt dokument med ordkonturer, inte fontprogram eller modifierad fontdistribution. [OFL FAQ](https://openfontlicense.org/ofl-faq/). Ingen varumärkesgranskning av Skogssikt eller slogan. Originalfontfiler kvar endast i temporär arbetsmiljö, inte i repot.

| Familj | Källans fontblob (Git SHA-1) | Licensblob (Git SHA-1) | Lokalt font-SHA-256 |
|---|---|---|---|
| Source Sans 3 | [`d259aa494fe7117141a2752a998a52c172bbd42b`](https://github.com/google/fonts/blob/main/ofl/sourcesans3/SourceSans3%5Bwght%5D.ttf) | [`50ee76cf00fbfe42fb7c74a9b95c9508dec5bb8f`](https://github.com/google/fonts/blob/main/ofl/sourcesans3/OFL.txt) | `042fe2cc0b933e328410d7acbd0aa6a1873dca5aef81875f4bc214b08825c7b9` |
| Nunito Sans | [`ccc8565733e7d037ede2c9cc971ceb6375e28733`](https://github.com/google/fonts/blob/main/ofl/nunitosans/NunitoSans%5BYTLC%2Copsz%2Cwdth%2Cwght%5D.ttf) | [`2ae17359801c71b7b568854b98f73969ad822474`](https://github.com/google/fonts/blob/main/ofl/nunitosans/OFL.txt) | `f934d7142fb4784bf828da485b7dcbd90c0c80d514e9d49a5da0ed3a1ae2491d` |
| Manrope | [`75274da58537d6123b14f2cd0c355ad4681fc2b3`](https://github.com/google/fonts/blob/main/ofl/manrope/Manrope%5Bwght%5D.ttf) | [`e271172a9ed0cddc895aabb6509f1c7d880b492d`](https://github.com/google/fonts/blob/main/ofl/manrope/OFL.txt) | `3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6` |

### Verifiering och begränsningar

- Fontbytes återberäknat med git hash-object: alla tre matchar förväntade blobbar. fontTools 4.61.1: 40 distinkta kodpunkter för ordmärke, slogan, ÅÄÖåäö, fyra fliknamn och siffror finns i alla tre cmap; både 400/500 stöds. Nunito Sans övriga axlar på filens default (wdth 100, opsz 12, YTLC 500). Separat Pillow 13.0.0 med RAQM/FreeType provade formad ordmärkesbredd vid 22 px, wght 500; inte liktydigt med användarläsbarhet.
- SVG genererades med fontTools glyfkonturer, enkla glyfadvances utan browser-kerning, deklarerade vikter och skalning; ikonens 23 ursprungliga rektangelattribut (22 celler + bakgrund) kopierade, endast proportionell placering i provet. XML parse och 22 strikta kvadrater PASS; 600 × 780 lokal PNG-render via Sharp 0.35.6 granskad visuellt, inga observerade klipp/överlapp. SVG SHA-256 `ba852a555e7bd8a8c28438e2d3a47d7b57a8a356510a8f4c608a1944053e5f26`. Inga browser-, OS-, tillgänglighets- eller användartester. Konturer är jämförelseunderlag, inte exakt browser-/UI-typografi.
- Rekommendation 1, Source Sans 3 vikt 500 ordmärke; ägaren väljer 1/2/3. Slogan fortsatt förslag; UI-typografi och eventuell fontinbäddning separat efter beslut, med licens/källpin, svensk teckentäckning och webbläsarkontroll. Därefter autentiska fotokandidater med rättigheter och kreditering. Ingen ny fontfil, foto, produktionsintegration, dependency, CI-körning eller release. Master/prototyp oförändrade. P2/delmål och tidigare grindar oförändrade.
