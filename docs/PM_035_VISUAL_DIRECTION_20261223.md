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

## Första bildbankskandidater och fotografkreditering (2026-12-23)

#2151 verifierad mergad på `b6810ba2b4e3fd7bf53e675c9b2a8062eec1d841`. Robert säger fortsätt, vilket här innebär att inventera foton parallellt med kvarstående beslut om exakt font och huvudslogan; ingen sådan slutlig bekräftelse antas.

[Offline-kandidatregister](../skogskoll/tests/fixtures/pm035-photo-candidates.json) innehåller fem verkliga fotografikällor från fem angivna upphovspersoner, samtliga fyra säsonger. Källsidor och angivna licenser observerades 2026-12-23. Alla källor anger eget arbete. Angivna sidrevisioner är metadatareferenser, inte en pinning eller verifiering av bildbytes.

| Säsong | Motiv/källa | Fotograf enligt källa | Fotodatum enligt källa | Dimension | Licens |
|---|---|---|---|---|---|
| Vår | [Reivo, Norrbotten: Vårens smältvatten i skogslandskap](https://commons.wikimedia.org/w/index.php?title=File:Lake_view._Reivo_nature_reserve._Norrbotten._Sweden._01.jpg&oldid=1086947293) | GeorgeInsjon | 2018-05-12 | 4128 × 3096 | [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Vår | [Norra Kvill, Småland: Gran- och björkskog](https://commons.wikimedia.org/w/index.php?title=File:Sweden0504_4.JPG&oldid=1200721257) | Tracy Houston Durrant | 2004-05-23 | 2304 × 1704 | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| Sommar | [Skuleskogen, Höga kusten: Skog längs vandringsstig](https://commons.wikimedia.org/w/index.php?title=File:Skuleskogen_National_Park_forest.jpg&oldid=1090952144) | Ymblanter | 2010-07-15 | 2736 × 3648 | [CC-BY-SA-4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Höst | [Bottnaryds urskog, Småland: Urskog i oktober](https://commons.wikimedia.org/w/index.php?title=File:Bottnaryds_urskog_08.jpg&oldid=1095709143) | Nasko | 2024-10-13 | 6192 × 4128 | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| Vinter | [Jämtland: Snötyngda granar](https://commons.wikimedia.org/w/index.php?title=File:Spruce_trees_covered_in_heavy_snow.jpg&oldid=1278610454) | Lars Falkdalen Lindahl | 2009-02-27 | 2656 × 1335 | [CC-BY-SA-3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

### Rättighetsgrind och redaktionell bedömning

- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en) och [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/legalcode) kontrollerade på licensutgivarens webbplats. Kommersiell spridning och bearbetning medges under licensvillkoren. Bevara titel, upphovsperson och övriga angivna notices, käll- och licenslänk samt bearbetningsangivelse. BY-SA-bearbetningar ska delas under tillämplig samma/kompatibel licens; ingen DRM eller ytterligare restriktion som inskränker mottagarens licensrättigheter. Inga collage/varumärkesanvändning i detta steg. CC BY 4.0 prioriteras för bearbetning där motiv passar. Ingen garanti om att uppladdaren verkligen innehar samtliga rättigheter.
- Foto före data: fotot är inspiration, inte ett bevis för en aktuell skogshändelse. Källans datum är historiskt. Inga exakta koordinater, EXIF-personuppgifter eller kontaktuppgifter i kundvyn. Jämtlandsbildens källsida anger att metadata-datumet är fel; lös det före publicering. Skuleskogen är stående 2736 × 3648; beskärningsprov behövs; övriga fyra är liggande. Förslag baserat på metadata, inte bekräftad bildkomposition.
- Bildbytes inte hämtade, hashade, bearbetade eller committed. Länkar till preview kunde identifieras, ingen faktisk lokal visuell granskning av bilderna. Motiv-/modell-/egendoms- och övriga rättigheter ej klarerade. Källlicens granskad betyder INTE att publicering godkänts. Ingen fotograf har kontaktats eller anslutit sig som samarbetspartner. Samtliga fem har publicationAllowed=false och ownerApproved=false; även asset- och visual-review-status false.
- Före publicering: revalidera aktuell sida och exakt filrevision/rättigheter; hämta godkänt original separat, bevara original/hash och dokumentera licensen; visuell kontroll av motiv, integritet och eventuella känsliga arter/platser; kontrollera eventuella tredjepartsrättigheter; välj lokal, optimerad kopia med exakt hash, kredit och ändringsbeskrivning; beslut om publicering och möjlighet att avpublicera. Ingen hotlink, extern HTTP-laddning eller aktiv fotograflänk som inte granskats. Fotografens publicerade namn/pseudonym enligt källan; särskild presentation/portfolio och medverkan kräver avstämning, ingen påstådd endorsement.

### Förslag: veckans naturfotografi

Startsidan reserverar egen bildyta utan ordmärke och utan dataetikett ovanpå bilden. Direkt under: **Foto: [fotografens valda kredit]**; en kort motiv-/platsrad på lämplig geografisk nivå, separat från flödeshändelser; **Om bilden** öppnar titel, upphovsperson, källänk, licenslänk och eventuell bearbetningsangivelse. Förslag: redaktionellt vald veckobild snarare än slumpmässig rotation, med säsong som hjälp vid urval; ingen automationskörning eller fast tidsplan i detta steg. Exakt layout, intervall och storlek ej beslutade. När ingen godkänd bild är tillgänglig visas neutral reservyta utan felaktig fotografkredit. Vid avpublicering ersätts bild och kredit tillsammans. En eventuell framtida frivillig inskickningsfunktion för naturfotografer kräver separat ägarbeslut, medgivande, moderation och rättighetskontroll; inte byggd.

### Lokal verifiering

`node skogskoll/tests/fixtures/pm035-photo-candidates.cjs` (manuell offlinekontroll, enbart inbyggda Node-moduler). Node syntax PASS; faktiskt prov PASS: 5 kandidater, 4 säsonger, 0 tillåtna publiceringar, 12/12 avvisade manipulationer (bl.a. för tidigt publiceringsgodkännande, saknad kreditering, fel licens/källrevision, felaktig bekräftelse av fotografmedverkan och bildgranskning). Kontrollen validerar fixturekontrakt, inte live-rättigheter eller en produktionsspärr; ingen integration, browseracceptans, produktion eller automatiserad CI. Master/prototyp oförändrade. Nästa: ägarens val av bildkoncept och exakt font/slogan, därefter avgränsad hämtning/visuell och rättighetsgranskning av prioriterade bilder samt separat offline fotokort och reservtillstånd. P2 och delmål kvar; PM-035-A påbörjad inventering, inte slutförd.

## Fotografprofil och frivillig social spridning (2026-12-23)

#2152 verifierad mergad på `e72fc8afb9c99d5adb009d7934432b4e56951508`. Robert föreslår en Instagramlänk till fotografen så att Skogssikt kan få organisk spridning i sociala medier. Dokumenterat som önskad riktning för fotograflyftet; beslut om slutlig UI, faktiska konton, publicering och kontakt återstår.

**Föreslagen startsida:** Veckans naturfotografi, foto separat från appens ordmärke och flödesdata; fotografens valda kredit alltid synlig och Om bilden med titel, originalkälla, licens och ändringsuppgift. Frivillig textlänk "Instagram" intill krediten om och endast om fotografen själv har valt den exakta publika profilen och medger att länken visas. Ingen Instagramlänk annars; originalkredit/källänk kvar. Länken är ett komplement till, aldrig en ersättning för, licenskrediteringen. Ingen användare behöver Instagram.

**Föreslagen spridning:** Fotografen får synlighet och kan frivilligt dela Skogssikts presentation. Senare kan vi erbjuda ett delningskort med foto, fotografens kredit, Skogssikts pixelträd/ordmärke och länk till skogssikt.se. Separat rättighetsprövning för exakt bildbearbetning, sociala plattformens villkor, eventuell BY-SA-licens, fotografens medgivande och särskilt godkännande av kortet krävs innan generering/publicering. Ingen motprestation, inget antagande om samarbete/endorsement och ingen garanti om räckvidd. Ingen automatisk taggning/postning, scraping, följardata, kontakt, paid promotion eller spårning. Ingen extern social embed, plugin, SDK, pixel eller prefetch. Länk öppnas endast efter användarens uttryckliga klick, med referrerPolicy no-referrer och rel noopener noreferrer i eventuell ny flik. Ingen verklig länk byggd i kundvyn.

**Före aktivering:** Verifiera fotografens identitet och att kontot faktiskt tillhör/representerar fotografen via av fotografen själv angiven offentlig adress. Dokumentera privat, versionsbunden bekräftelse på exakt URL, fotografsamtycke, ägargranskning och återkallelse. Länkbyte eller återkallad/utgången bekräftelse medför ny kontroll, dölj länk om osäkerhet; fotots eget godkännande och kreditering avgörs separat. Ingen publicering av privata kontaktuppgifter. Inga konton sökta eller gissade för nuvarande fem kandidater. Ingen fotograf har kontaktats. En produktionslösning behöver säker hantering av samtyckesunderlag, uppdatering/avpublicering, återgranskningsintervall och faktisk webbläsarkontroll; det ingår inte här.

[Manuellt offlineprov](../skogskoll/tests/fixtures/pm035-photographer-social-rehearsal.cjs) återläser oförändrat kandidatregister; verklig profilförteckning tom, länkar 0/5. Provar enbart syntetiskt positivt fall och avvisar länkar om fotots sex befintliga rättighets-/publiceringsflaggor inte är true, fel kandidat/kredit, ej bekräftad identitet, ej uttryckligt opt-in, ej ägar godkännande, återkallelse/okänd flagga, oberoende identitets-/granskningsdatum mismatch, ogiltigt datum, URL-mismatch eller ej exakt tillåten HTTPS-profilform. Begränsad lokal URL-policy (endast exakt https://www.instagram.com/<konservativt användarnamn>/, ingen query/fragment/port/redirect eller inläggsrutt; inte ett påstående om hela Instagrams tillåtna namnrymd). Inga externa anrop, inget Instagramkonto kontrollerat. Node syntax PASS; 5/5 befintliga kandidater utan länk (också vid syntetisk profilmutation), 1 positivt syntetiskt och 36 negativa prov PASS. Detta är inte produktionsvalidering, ingen visuell browser-/tillgänglighetstest. Ingen ny dependency/CI, bild, font, kundkod eller release. P2/delmål, master, prototyp och fotokandidatregister bevarade. Nästa: prioritera och granska fotooriginal, fotokort med neutral reservyta och frivillig fotografprofil; separat beslut om exakt font/slogan, eventuell delningskortspilot och fotografkontakt.

## Lanseringsbildbank och separat fotografkontakt (2026-12-23)

#2153 verifierad mergad på `35ddb7a9a0ee3a88fa48e517de629eba279f1cc3`. Robert föreslår en blandning av kostnadsfria/öppet licensierade fotografier och direkta Instagram-samarbeten, alternativt enbart den öppet licensierade bildbanken initialt tills fler samarbeten finns. Rekommenderad V1-bas: upp till 100 % rättighetsgranskade öppet licensierade fotografier, med frivilliga direkta samarbeten när de är klara; inte ett lanseringsberoende. "Licensfri" används inte som en generell rättighetskategori: även gratis bilder kan omfattas av licensvillkor. Illustrativa, ej ägarfastställda redaktionella riktvärden öppna bilder/direkta samarbeten: lansering 100/0, etablering 75/25, tillväxt 50/50, etablerat nätverk 25/75. Ingen kvot eller tidsplan låst. Behåll neutral reservyta tills godkända bilder finns.

**Kontaktspår, separat från datakällor och kundvyn:** föreslaget eget Skogssikt-konto; en liten manuellt utvald lista relevanta naturfotografer, offentlig yrkesprofil (inte privata uppgifter), individuell kontakttext som förklarar tjänsten, frivillig bildmedverkan, kredit och eventuell social länk. Ägargranskning av mottagare/meddelande innan första kontakt. Respektera avböjande, undvik massutskick och automatiserad kallkontakt. Föreslagen privat kontaktstatus: kandidat → godkänd för kontakt → första kontakt skickad → svar mottaget → tillstånd under granskning → samarbetet godkänt/avböjt/avslutat. Bildrättighet, fotografmedverkan, social profilmedgivande och faktisk publicering skilda statusar. Svar eller följande av ett konto är inte publiceringstillstånd. Inga kontaktuppgifter eller konversationsinnehåll i offentliga/interna GitHub-fixtures. Separat beslut om säker privat lagring, gallring, eventuella verktyg och behörigheter.

**Kapacitetskontroll 2026-12-23:** ChatGPT-plugininventering: ingen aktiv Instagram-DM-anslutning i denna arbetsmiljö; [Upload-Post](https://chatgpt.com/plugins/upload-post) tillgänglig men inte installerad, deklarerar send_dm/list_dm_conversations. [Leverantörens DM-dokumentation](https://docs.upload-post.com/api/instagram-dms/) anger krävd mottagaridentifierare och svar inom 24 timmar från senaste inkommande meddelande (samt särskild webhookregel vid ny anslutning). [Metas officiella meddelandedokumentation](https://developers.facebook.com/docs/messenger-platform/send-messages/) beskriver att mottagaren initierar konversationen. Därför inte en verifierad kanal för första kalla DM till nya fotografer. Rekommendation: ägaren skickar inledande personliga meddelanden manuellt från Skogssikt-kontot; assistent kan förbereda urval, texter och föreslå uppföljning. En senare anslutning för inkommande samtal/svar kan utredas och provas med uttryckligt tillstånd, rätt konto, avgränsade behörigheter, kontrollerade mottagare och aktuell plattformspolicy. Första kontakt/automatiserat DM via webbläsare inte testat/auktoriserat; kringgå inte plattformens begränsningar. Ingen plugin föreslås för kallkontakt eftersom den inte uppfyller behovet. Ingen installation, live-kontoinspektion, fotografkontakt, meddelandesändning, automatisk uppföljning eller avtal i detta steg.

**Nästa arbetssteg:** fullfölj öppna bildkandidaters original-/visuella och övriga rättighetsgranskning och fotokort utan samarbetsberoende. Fråga ägaren om separat Instagramkonto och om kontaktpilot önskas; eventuell separat första kontaktlista och personliga utkast utan sändning. Font/slogan och övriga PM-035-grindar kvar. Dokumentationsändring endast; inga produktions-/test-/datakälländringar. P2 och delmål oförändrade.


## Tidig fotografdialog – kontaktpilot före lansering (2026-12-23)

#2154 verifierad mergad på `bec2b7ea5e2271d13707c8d51b407255c5d17e12`. Robert vill fortsätta efter första kontaktlistan och överväger tidig kontakt redan när startsidans koncept finns. Rekommendation: börja bygga relationer före lansering, utan att begära slutlig bildleverans eller utge prototypen för att vara lanserad. Starta med ett litet frivilligt, personligt piloturval; öppen bildbank och neutral reservyta säkrar att V1 inte blir beroende av svar eller avtal.

**Föreslagen arbetsordning (datum och antal är förslag, inte utsändningsbeslut):**
1. 2026-12-23 till efter trettonhelgen: komplettera privat kandidatlista från nio till cirka 20–30 med regional tyngd i Norrland och skog över årstider. Kontrollera självpublicerad yrkeskontakt, exakt profillänk, portfolions relevans, aktivitetsnivå och om möjligt aktuellt publikt följarantal med datum. Okänt följarantal får inte gissas. Urval grundas främst på uttryck, geografisk bredd och möjlighet till jämbördigt samarbete; följarantal är sekundärt, ingen automatisk ranking. Kontaktuppgifter, identiteter och korrespondens hålls utanför GitHub.
2. Förbered en ägargranskad, rättighetskollad konceptbild av startsidan (inga obehöriga fotografier eller påhittad medverkan; neutral reservyta vid behov), kort introduktion till Skogssikt, förslag till synlig kredit och frivillig profillänk. Visa att detta är ett utvecklingskoncept, inte en färdig tjänst. Bekräfta faktisk avsändaradress och lämplig privat förvaring; granska tillämpliga kontaktregler innan utsändning.
3. Tidig dialog omkring 2027-01-11, om förutsättningarna ovan uppfylls och ägaren separat godkänner exakt mottagare, kanal och text: 3–5 individuella intresseförfrågningar via lämplig publicerad yrkesadress, alternativt manuellt DM från ägarens Skogssikt-konto. En kanal i första omgången, ingen automatiserad kallkontakt, inga massutskick eller upprepade påminnelser. Föreslå kort samtal eller återkoppling på konceptet och fråga vilka former/villkor fotografen önskar. Inga löften om antal användare, exponering, ersättning, lanseringsdatum eller krav på delning; att vilja prata är inte bildlicens. Ingen sändning eller kontoanslutning auktoriserad i detta steg.
4. Nära beta/lansering, för intresserade fotografer: separat överenskommelse om konkreta bilder, användningsytor, tid, bearbetningar, kredit, ersättning eller annan frivillig motprestation, eventuell exakt social profil samt hantering av avslut/avpublicering. Först efter alla bild-, profil- och ägargrindar kan publicering övervägas; delningskort och social publicering kräver ännu separat godkännande.
5. Utvärdera pilotens aggregerade resultat utan personuppgifter i GitHub: antal granskade/godkända mottagare, skickade (endast vid verifierad sändning), intresse/avböjanden, återkoppling på presentation och vilka typer av rättighetsvillkor som kräver uppföljning. Inget svar innebär inte samtycke eller intresse. Frys kontakt vid avböjande. Ingen publik lista över kandidater eller utfall per individ.

**Första kontaktens budskap, för redaktionell granskning:** presentera Skogssikt som en svensk tjänst under utveckling för att upptäcka skogen och förstå förändringar; vi vill även lyfta naturfotografers perspektiv och undrar om fotografen är öppen för en kort dialog om hur ett frivilligt samarbete skulle kunna se ut. Inga bilder efterfrågas i första kontakten. Budskapet är inte en utsändningsmall färdig för automatisering. Personlig anpassning och godkännande kvar.

**Status:** första chatbaserade urvalet om nio kandidater är ett underlag, inte ett verifierat kontaktregister, aktuell följarsiffra eller godkänd mottagarlista; inga uppgifter förs in här. Ingen fotografkontakt, sändning, licensöverenskommelse, konto, lagring av register eller produktion nyetablerad. Nästa konkreta steg: privat kandidatgranskning och val av förvaringsplats/avsändare, därefter en granskad konceptbild och personliga utkast; fortsatt separat fotokort och öppna bildkandidater. Font/slogan och tidigare PM-035-grindar kvar. P2/delmål oförändrade.


## Fotografavtal – generella principer, beslutsunderlag (2026-12-23)

#2155 verifierad mergad på `1fbca10dea10d30d76f0c13f68e2fb6ce04ee900`. Robert efterfrågar villkor/avtal på generell nivå. Nedan är en rekommenderad förhandlingsram, inte bindande standardvillkor, ett färdigt avtal eller godkännande av ersättning eller utsändning. Ägaren väljer principer; svensk juridisk granskning och individuell rättighetskontroll före signering/publicering.

### Tre separata steg

1. **Första dialog (före lansering):** oförbindande intresse och återkoppling på koncept. Ingen bildleverans, licens eller publiceringsrätt följer av positivt svar. Första kontakt enligt föregående kontaktpilot; bekräfta avsändare, tillämpliga kontaktregler och privat hantering.
2. **Bildlicens (inför beta/lansering):** kort skriftligt icke-exklusivt licensavtal, föreslaget en sida med individuell bildbilaga. Ingen överlåtelse av upphovsrätten som helhet. Fotografen kan använda/sälja samma bild till andra. Ingen skyldighet för fotografen att leverera nya bilder eller publicera inlägg; ingen garanti från Skogssikt om publicering, trafik, intäkt eller följare.
3. **Utökat uppdrag (senare, frivilligt):** särskild offert/överenskommelse om nybeställd fotografering, kampanj, annonser, tryck, social publicering eller delningskort med foto. Inte automatiskt inkluderat i bildlicensen.

### Föreslagna standardparametrar (ej godkända)

- **Parter och behörighet:** identifiera faktisk avtalspart med rätt att företräda den och kontaktväg för båda; använd inte framtida bolagsnamn som registrerad juridisk person utan verifiering. Vid eventuell bolagsbildning/partsbyte behövs separat prövning och överenskommelse; ingen automatisk överlåtelse. Bildlista 1–5 redan existerande bilder som utgångspunkt, titel/ID, exakt fil/hash, upphovsperson och rättighetsinnehavare, käll- och ägarbekräftelse. Bekräfta eventuella tidigare exklusiva upplåtelser, medupphovspersoner/andra rättigheter och att insändaren får upplåta rättigheterna; stoppa vid oklarhet.
- **Användning och territorium:** endast angivna Skogssikt-ytor (startsida i webb och framtida app), visning som inspiration skild från händelsedata, nödvändiga tekniska kopior/hosting/cache för denna visning av betrodda driftleverantörer enligt samma begränsningar; inte fristående återanvändning. Ange om webb/app är globalt åtkomliga (föreslagen global åtkomst till just avtalade ytor, inte obegränsat användningsändamål). Även betald tjänst/kommersiell app måste vara uttryckligen omfattad. Ingen vidareförsäljning, extern fri nedladdningsbank, produkttryck, logotyp/varumärke, AI-träning eller annan bearbetning/användning utanför avtalet. Sociala medier, delningskort och reklam kräver nytt uttryckligt tillstånd och separat rättighets-/villkorsprövning; inga automatiska delningskrav eller endorsement.
- **Tid:** föreslaget 12 månader med exakt start- och slutdatum, möjlighet till ny uttrycklig förlängning (ingen automatisk förlängning). Avtalsbilagan ska ge besked om eventuell förlanserings/betavisning och sista startdatum; inget publiceringskrav. Ömsesidig uppsägning med föreslaget 30 dagars varsel, omedelbar paus vid rimlig rättighets-/integritetsinvändning, felaktig kredit eller avtalsbrott medan frågan utreds. Vid slut/uppsägning stoppa ny publicering, byt bild och kredit tillsammans, rensa kontrollerade aktiva distributioner/cache inom överenskommen tid; begränsade backup-/avtalsbevis kan bevaras enligt separat lagringsplan, inte återpubliceras. Ingen garanti om radering från externa användares kopior. Reglera ersättning vid tidigt avslut, inga avståenden från tvingande lagstadgade rättigheter.
- **Kredit och bearbetning:** synlig namnkredit/pseudonym enligt fotografens val, eventuell källänk, visa motivet på ett korrekt sätt och inte som bevis för en specifik skogshändelse. Endast specificerad beskärning, skalning, filkonvertering/komprimering och skydd av känsliga metadata efter rättighetsbedömning och godkännande; bevara original oförändrat privat. Ingen generativ bearbetning, montage, förvanskning eller borttagning av upphovsrättsmetadata utan separat rätt. Fotografen får granska presentationsprov innan publicering. Frivillig exakt verifierad Instagram-/portfoliolänk, med separat ändrings-/återkallelseprocess; när social länk tas bort består bildens självständiga kredit/avtal enligt dess villkor. Ingen extern embed/tracking.
- **Ersättning:** utgångspunkt för direkta kommersiella upplåtelser är skälig individuellt förhandlad ersättning; enkel engångslicens per foto eller överenskommet paket/tid, eventuell senare separat ny licens eller beställningsarvode. Belopp, betalningstid, skatter/moms där relevant, eventuell motprestation och omprövning ska stå uttryckligen; inga belopp eller budget beslutade. Synlighet/kreditering är inte automatiskt skälig ersättning. Vederlagsfritt avtal kan enligt förarbetena vara möjligt beroende på samtliga omständigheter, men inte som generell nolltaxa eller avstående från tvingande rättigheter; kräver individuell bedömning, fri vilja och juridisk granskning. Om budget saknas: använd rättighetsgranskade redan öppet licensierade fotografier inom deras egna villkor; inte en ny kostnadsfri direktlicens som villkor för fotograflyftet. Separata rättsliga villkor vid tilläggsersättning och information enligt upphovsrättslagen ska respekteras; avståendeklausuler införs inte. Håll ekonomiskt avtal åtskilt från social länkopt-in.
- **Integritet, säkerhet och utfall:** ingen obehörig personbild, känslig artlokal eller koordinatförmedling; granska alla motiv/övriga rättigheter. Bevara avtal, versionsbevis, kontaktuppgifter och bildoriginal i en beslutad privat förvaring med begränsad åtkomst och gallring, inte GitHub. Separat fastställ rättslig grund och ge relevant information för behandling av personuppgifter; frivillig social länk är en publiceringsinställning, inte automatiskt rättslig grund för alla uppgifter. Dokumentera privat hur varje bild faktiskt används; möjlig översikt till fotografen över användningsytor/period och relevant information enligt lagen (inga uppdiktade räckviddssiffror eller tracking nödvändig). Tvistväg, ansvar och tillämplig lag behöver bedömas i det slutliga avtalet, inte förhandslåsta ensidiga friskrivningar.

### Bildbilaga och publiceringsgrind

Förslag till strukturfält, utan riktiga uppgifter: avtalsversion/avtalsparter, bild-ID/originalhash, namn/kredit, bekräftad rättighet/omfattning, godkända ytor och territorium, exakta datum, ersättning, tillåtna derivat, presentationsgodkännande, rättighetsgranskning och separat profillänkstatus. Föreslagen separat operativ status: utkast → individuell granskning → båda parter godkänt → bild- och ägargrind godkänd → publicerad (endast faktisk verifierad visning) → paus/avpublicerad/utgången. Saknat/felaktigt underlag = HOLD, ingen publicering; intresse, kredit eller Instagrammedgivande ersätter inte bildlicens. Håll redan öppna licenser/källbevis separata; avtalet för direkta samarbeten ändrar inte allmänhetens rättigheter enligt öppna licenser och öppna licenser innebär inte påstådd frivillig fotografmedverkan.

### Källkontroll (2026-12-23)

- [Upphovsrättslagen (1960:729), Riksdagen](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/lag-1960729-om-upphovsratt-till-litterara-och_sfs-1960-729/) 3, 27–29 e och 49 a §§: ideell rätt, avgränsning av ändringar/vidareupplåtelse, skälig ersättning, vissa rapporterings- och tilläggsersättningsrättigheter samt fotografiska bilder; 49 a hänvisar även till berörda avtalsregler. 27 § föreskriver ogiltighet för vissa rättighetsinskränkande villkor.
- [Prop. 2021/22:278, Upphovsrätten på den digitala inre marknaden](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/proposition/upphovsratten-pa-den-digitala-inre-marknaden_h903278/html/), kommentaren till 29 §: skälighet måste bedömas i det enskilda fallet även när ingen ersättning avtalats.
- [PRV, Upphovsrätt på bilder](https://www.prv.se/sv/upphovsratt/for-anvandare/upphovsratt-pa-bilder/); [Svenska Fotografers Förbund, Att tänka på som bildköpare/beställare](https://www.sfoto.se/radgivning-och-juridik/prisguiden/att-tanka-pa-som-bildkopare-bestallare/), [Villkoren för uppdraget](https://www.sfoto.se/radgivning-och-juridik/prisguiden/villkoren-for-uppdraget/), [Sälja sin upphovsrätt?](https://www.sfoto.se/fraga-juristen/salja-sin-upphovsratt/): licensomfattning, avtal och ersättning.
- [IMY, rättslig grund](https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/rattslig-grund/): personuppgiftsbehandling måste ha tillämplig rättslig grund. Ingen slutlig rättslig grund/lagringspolicy fastställd.

**Nästa arbetssteg:** ägarval av föreslagen avtalsram (inklusive omfattning, tid, uppsägning och ersättningsprincip), därefter kort granskningsutkast och syntetisk bildbilaga utan personuppgifter; juridisk granskning innan användning. Kontaktpilot/lista/avsändare och rättighetsgranskad konceptbild kvar parallellt. Ingen fotografkontakt, överenskommelse, inköp, bildleverans, lagringsplats eller produktion ändrad; öppna foton och neutral reservyta fortsatt självständiga från samarbetsutfall. Font/slogan och tidigare PM-035-grindar kvar. P2/delmål oförändrade.


## Ägarvald tvåstegsmodell – principblad först, avtal sedan (2026-12-23)

#2156 verifierad mergad på `a67dc49639c06aa832cc7a2885147f60c2b2ff30`. Robert föreslår och bekräftar fortsatt arbete med principer i första kontakten och A4-avtal först vid ömsesidigt intresse. [Principblad och kontaktutkast](PM_035_PHOTOGRAPHER_INTRO_DRAFT.md) ger frivilliga samarbetsprinciper, personlig mejl- och manuell DM-text, separat privat registerstruktur utan verkliga uppgifter. [Avtalsutkast och bildbilaga](PM_035_PHOTOGRAPHER_AGREEMENT_DRAFT.md) är separat, kort huvudtext med A4-mål (inte paginerad) och tom bildbilaga samt markerat fiktivt HOLD-exempel; inte färdig juridisk mall. Ingen fotograf förväntas lämna bild/licens vid första kontakt. Inga rättigheter följer av intresse. Alla villkor/ersättning, faktisk part, rättigheter, godkännanden och juridisk granskning kvar före signering/publicering. Inga bilder, kontakter, avsändare, konton, registerdata, utsändning, avtal, budget eller produktionsändringar. Nästa: ägargranska principblad/utkast; besluta privat förvaring/avsändare och tillämplig kontaktprocess, utöka privat kandidatlista och färdigställ rättighetskollat visuellt koncept; individuella godkännanden före någon kontakt. Öppna bildkandidater och fotokort fortsätter utan samarbetsberoende; tidigare font-/slogan-/PM-035-grindar kvar.


## Ägarönskat första kontaktdatum – 3 januari 2027 (2026-12-23)

#2157 verifierad mergad på `03c7c402ae314ec4429b1c086750d0809bf9e698`. Robert önskar ett utkast som kan skickas den 3 januari 2027. [Förfinat mejlutkast](PM_035_PHOTOGRAPHER_INTRO_DRAFT.md#ägarönskat-datum-2027-01-03--förfinat-personligt-e-postutkast) med nyårsöppning, Skogssikts syfte, fotografkonceptet, frivilliga principer och fråga om oförbindande dialog. Tidigare förslag 11 januari ersätts av villkorat måldatum 2027-01-03. 3–5 personligt granskade förfrågningar, inga bilder eller avtal i första kontakt. Måldatum är inte sändningsgodkännande: privat register/förvaring, verifierad avsändare, lämpliga kontaktregler, exakt mottagare/kanal/personlig text och ägarens särskilda godkännande måste först vara klara; annars HOLD/skjut upp. Ingen kontakt, schemaläggning, e-postutkast i konto, kontoanslutning, avtal, bild eller produktion. Separat avtalsutkast och öppna bildkandidater oförändrade.


## Startsidesprov – insikt, naturfoto och kompakt flöde (2026-12-23)

#2158 verifierad mergad på `0a93821caacfd6b24795063da57a7722b52585e6`. Ägaren uppger att kontaktprompten överförts till Dot; ingen separat sändning eller schemaläggning genom detta arbetssteg. Utfallet hos Dot har inte verifierats. Tidigare kontakt-/avtals-/publiceringsgrindar kvar.

Ny separat [klickbar offlinekandidat](../skogskoll/tests/fixtures/pm035-start-home-rehearsal.html) utgår från den tidigare fyrvysskissen utan att ändra den eller pixelträdets master. På Start: gemensam symbol och ordmärke även på mobil, föreslagen huvudrubrik ”Se skogen med nya ögon.” (inte slutligt sloganval), en kort introduktion, neutral fotoyta och två kompakta fiktiva flödeshändelser med väg till Flöde. Fyra huvudvyer, konto/designprov, filter, sökprov, säsongspaletter och kvadratiska celler kvar. Systemfont som tidigare lokal ersättning, inte slutlig Source Sans 3 eller annan licensierad font. Ingen riktig händelse, sökning, karttjänst, inloggning eller lagring.

Fotokort har tre manuella presentationslägen via Konto: (1) neutral reservyta som standard utan fotografkredit eller profillänk, (2) uttryckligen fiktiv kredit utan profil, (3) samma fiktiva kredit med märkt Instagram-prov som bara öppnar en lokal förklaringsdialog. Inget faktiskt foto, påstådd fotografmedverkan, licens eller konto och ingen extern länk. Ogiltigt läge faller tillbaka till reservytan. För verklig bild krävs befintlig rättighets- och ägargrind; eventuell social länk dessutom separat frivilligt godkännande och verifiering. Fotot är inspiration, inte bevis för en händelse. De fem kandidaterna och tidigare policy-/testfixture lämnas orörda.

Verifierat lokalt: strikt HTMLParser-balans, Node --check för inline-JS och [fristående regressionsprov](../skogskoll/tests/fixtures/pm035-start-home-rehearsal.cjs) PASS. Testet kör faktisk inline-JS i syntetisk DOM och jämför koordinater/paletter/paint med befintlig masterprototyp, kontrollerar 22 kvadrater i fyra säsonger, fyra destinationers synlighet/aria-current/fokus, konto, fotolägen/ogiltigt reservläge/lokal dialog, filter och sökpreventDefault samt statisk avsaknad av externa resurs- och länk-attribut. Kör manuellt från repo-roten: `node skogskoll/tests/fixtures/pm035-start-home-rehearsal.cjs`. Ingen fungerande Chromium-binär i lokal miljö; renderings-, responsivitets-, verklig tangentbords-/skärmläsaracceptans är inte verifierad. Ingen produktionsändring, CI-konfiguration, extern bild-/fonthämtning eller rättighetsgodkännande.

Nästa: ägargranska startsidans visuella hierarki, bekräfta fontval (Source Sans 3 rekommenderad, ej låst) och slogan; därefter separat godkännande av avgränsad hämtning/visuell och rättighetsgranskning av ett faktiskt naturfoto, kontrollera riktig browser/tillgänglighet och återanvänd befintligt webbskal vid senare produktionsimplementation. Öppen bildbas oberoende av kontaktutfall; samarbeten hanteras separat. P2 och delmål oförändrade.


## Grafisk profilkandidat – färgroller, typografi och komponenter (2026-12-23)

#2162 verifierad mergad på `d0677966262a92698a55bd903392aa23cccc19bf`. Ny separat [offlineprofil](../skogskoll/tests/fixtures/pm035-profile-rehearsal.html), härledd från startsidesprovet; tidigare prototyp, pixelträdsreferens, befintlig produktionsarkitektur och faktiskt inline-JS oförändrade. Förslaget är provbart, inte en slutlig fastställd profil.

### Färgroller (samma i alla fyra årstider)

| Roll | Kandidat | Användning |
|---|---|---|
| Djup skog | #102f22 | Identitet, vald navigation och kontrastankare |
| Grön | #204b36 | Primära åtgärder och textlänkliknande kontroller |
| Varm ljus yta | #f6f7f2 | Bakgrund |
| Vit | #ffffff | Kort, kontroller, dialog, navigationsyta |
| Text / sekundär text | #20352a / #52675a | Brödtext och metadata |
| Vald yta | #e1ebdf | Aktiv destination, även fet text/markering och aria-current |
| Varm accent | #d7ad67 | Begränsad dekorativ eller redaktionell accent; ej en händelseklass |
| Linje / kontrollgräns | #d8e1d7 / #748779 | Dekorativ avdelare respektive tydlig interaktiv kontur |
| Fokus | #91601b | 3 px synlig outline |
| Reservyta / text | #e2e8de / #304e3d | Neutral bild- eller kartplats utan externt underlag |
| Anmälan | #e1ebdf / #204b36 | Text ”Anmälan – ej utförd avverkning” avser anmälan, inte bevis om utförd åtgärd |
| Osäker observation | #f5e8cc / #644517 | Text ”Osäker observation”, inte samma sak som bekräftad avverkning |

Pixelträdets exakta geometri, färgpaletter och alla fyra säsongslägen är fristående från dessa UI-färger. Säsong ska inte påverka betydelsen av status i flöde/karta. Ingen färg ensam får förmedla en händelses innebörd; källstatus, osäkerhet och textetikett måste vara synliga. Inga verkliga kartobjekt eller data representeras.

### Typografi och komponenter

- A är fortsatt vald riktning. Source Sans 3 rekommenderas (ägaren väljer exakt font och slogan separat); lokal systemfont används i denna kandidat, ingen font hämtas/inbäddas/installeras. Huvudrubrik 1,75–2,4 rem (responsiv), underrubrik 1,2 rem, normal brödtext 16 px, kortmetadata mindre; läsbara svenska texter, vänsterställd läsning och naturlig radbrytning.
- 4 px grundsteg för ny profil, 8 px komponentradie, 16 px kortradie, deklarerad minsta kontrollhöjd 44 px, synligt fokus, markerad aktiv flik. Fyra vyer och konto/dialog motsvarar #2162; samma ikoner bevarade. Inga nya vyer eller produktionsgränssnitt.
- Profilöversikt med färgprover och typografirad nås under Konto. Start har kompakt flöde och neutral fotoyta; Flöde visar anmälan och osäker observation i text, Min bevakning visar tomläge, Sök/Utforska har märkt sökning och neutral kartplats. Fotokortets säkra lägen och all tidigare fotopolicy kvar. Ingen bild eller faktisk fotograf, inga externa länkar, inga rättigheter beviljade eller avtal/kontakter ändrade.

### Lokal evidens och fortsättning

[Manuellt offlineprov](../skogskoll/tests/fixtures/pm035-profile-rehearsal.cjs) körs med `node skogskoll/tests/fixtures/pm035-profile-rehearsal.cjs`. HTMLParser-struktur, Node --check och syntetisk DOM PASS; exakt inline-JS-paritet med #2162 och masterpixelgeometrin (22 kvadrater, fyra säsonger), fyra destinationer, fokus, filter, säker fotoreserv och lokal dialog. Testet läser definierade hexroller ur CSS och beräknar 16 specificerade kontrastpar: 11 textpar minst 4,5:1 (lägsta 5,66:1), 5 kontroll-/fokuspar minst 3:1 (lägsta 3,56:1), samt statiska kontroll-/fokusdeklarationer, textstatus, inga url-/font-face-/externa resursattribut. Detta är inte fullständig kontrast-, WCAG-, responsivitets- eller browseracceptans. Chromium-wrapper finns, men den körbara binären saknas. CSS parsersyntax ej separat verifierad med extern parser. Ingen CI-/produktionsändring eller extern resursanskaffning.

Nästa: ägargranska färgrollernas och komponenternas visuella uttryck, välj exakt font och slogan; därefter separat rättighetsgranskad bildkandidat och riktig browser-/tillgänglighetsrepetition (mobil/dator, zoom/textförstoring, tangentbord, fokus och skärmläsare). Vid senare integration återanvänd befintligt webbskal och behåll befintliga data-/auth-/releasegrindar. P2/delmål, kontaktspår och licensgrindar oförändrade.


## Sammanhängande kundreseprov – Start, Flöde, karta och bevakning (2026-12-23)

#2164 verifierad mergad på `ac764c45673ab508fcf396c4d371902720041914`. Ny separat [offlinekandidat](../skogskoll/tests/fixtures/pm035-journey-rehearsal.html), härledd från profilprovet utan att ändra det eller produktionsgränssnittet. Samma pixelträd/geometri, säsongspaletter, ordmärke, systemfont, profilfärger, fotoreserv/tre fotolägen, konto, flödesfilter och fyra huvudvyer. Ingen ny destination.

### Visuell och interaktiv kundresa (endast två syntetiska exempel)

1. **Start → Flöde eller kartprov:** två fiktiva händelser. Knapp öppnar rätt exempelområde i Sök / Utforska direkt, eller användaren går via Flöde och dess filter. Förtydligad status ”Anmälan – utförande ej verifierat” ersätter i den nya kandidaten tidigare ”ej utförd avverkning”, som annars kan antyda att icke-utförande är fastslaget. Anmälan bevisar varken utförande eller icke-utförande. Satellitobservationen är fortsatt uttryckligen osäker.
2. **Sök / Utforska:** schematisk karta med två valbara kort A/B, ingen verklig position, skala, form, fastighet, bas- eller karttjänst. Val markeras med kontur, synlig text och aria-pressed. Sökning matchar endast A/B eller ”Exempelområde A/B” (trim/case-insensitivt). Okänd/tom sökning rensar valet och detaljtexten; visar hjälpsam tomträff, inga verkliga förslag. Händelsedetalj har fast syntetisk källtyp, deklarerad osäkerhet och fokus på rubriken vid val. Ingen uppdiktad faktisk källa, tid, areal, koordinat eller fastighetsuppgift.
3. **Min bevakning:** lägg valt fiktivt område till en Set i minnet. Två oberoende poster, dubbel tilläggsåtgärd blockerad, okänt/ovalt ID avvisas, kartval och lista överensstämmer. Bekräftelse i klartext att ingen faktisk avisering skapas. Återöppna samma område från listan, eller ta bort en enskild post; sista borttagningen visar tomläge. Ny sidladdning återställer provet. Ingen verklig bevakning, auth, lokal lagring, kundregister, notifiering, nätverksanrop eller betalning.
4. **Återvänd via navigationen** till Start, Flöde eller Utforska utan att förväxla syntetiskt områdesval med faktiska geodata. Tidigare fotokort och fotografgrindar oberoende av provresan.

### Verifiering

[Manuellt regressionsprov](../skogskoll/tests/fixtures/pm035-journey-rehearsal.cjs) körs från repo-roten: `node skogskoll/tests/fixtures/pm035-journey-rehearsal.cjs`. HTMLParser-struktur, Node --check på faktisk inline-JS och test, syntetisk DOM PASS. Befintligt inline-JS (före tidigare sökhandler) byteidentiskt; pixelträdets 22 kvadrater/säsonger/foto-/navigations-/filterfunktion, 16 tidigare deklarerade kontrastpar PASS. Ny faktisk inline-JS körd i syntetisk DOM: Start/Flöde till rätt val, kartval, sök inklusive blank/okänd, källstatus, aria-pressed och synlig valdtext, fokus, två oberoende provbevakningar, dubbeltillägg, ogiltigt ID, borttagning och tomläge, omstart återställer; statisk frånvaro av lagring/nätverk/externa resurser. Kontrastberäkningen gäller tidigare deklarerade par, inte komplett rendering. Chromium-wrapper finns, körbar binär saknas; visuell browser-/mobil-/desktop-/skärmläsaracceptans och fullt fokusflöde ej verifierade. Ingen produktions- eller CI-ändring.

Nästa: ägargranska den visuella resan, välj exakt font och slogan samt godkänn separat rättighetsgranskad bild. Riktig webbläsaracceptans föregår senare koppling till befintligt webbskal, autentiserad och rättighetsgranskad sök-/kart-/bevakningsfunktion; ingen annan implementation dubbleras. PM-035 P2 och delmål oförändrade. Föregående kontakt-/foto-/avtals-/releasegrindar kvar.


## Kartans visuella språk – fem oberoende lager (2026-12-23)

#2166 verifierad mergad på `1013833cb7ee3aa8d60c1c5a6249dd576a806d61`. Ny separat [offlinekartkandidat](../skogskoll/tests/fixtures/pm035-map-layers-rehearsal.html), härledd från kundreseprovet; tidigare prototyp och produktionsskal oförändrade. Pixelträd, säsonger, fyrfliksnavigation, foto-/kontoprover, lokalt systemtypsnitt och tidigare profilroller kvar. Efter huvudgrenens rörelse till `ecc19235fc27dc9d10d13e242e0c1c41493bf244` återlästes status-, överlämnings- och mål/beroendefiler; föregående handover följdes av endast en ny SAT-LASER-14C-append och övriga mål/beroendeblobbar matchade. [Separat tekniskt satellitgranskningsprov](../tests/fixtures/sentinel-laser-shared-review-presentation.html) granskades på denna revision: dess observationsstöd och HOLD-klasser får inte tolkas som verklig geografi eller bekräftad avverkning. Här återanvänds profilens färg- och textprinciper men inte dess interna rapport eller data; ingen ändring av 14C, releasegrindar eller faktisk kart-/flödeskontrakt.

### Teckenförklaring och visuella roller (förslag)

| Lager | Semantik | Färg och form |
|---|---|---|
| Anmälan | A, planerad åtgärd; utförande ej verifierat | `#204b36` på `#e1ebdf`, streckad kontur |
| Utförd enligt fiktiv uppgift | C, nytt uttryckligen syntetiskt exempel på separat uppgift om utförd avverkning | `#743343` på `#f5e3e7`, heldragen kontur |
| Osäker observation | B, fiktiv satellitobservation; ingen bekräftad avverkning | `#644517` på `#f5e8cc`, prickad kontur |
| Fastighetsgräns | Fiktiv ram runt varje provcell, inte verklig fastighetsgeometri | Tunn streckad `#52675a` |
| Min provbevakning | Lokal personlig provmarkering, oberoende av händelsetyp | Dubbelkontur `#24596b` på `#e1edf0`, separat text |

Färg kompletteras med kantstil och klartext, valt objekt med egen fokus-/valmarkering och aria-pressed. Tre schematiska provceller utan verklig position, skala, form eller geodata. Det går inte att dra slutsats om verkliga fastigheter, markägare, areal, tid, händelser eller geografisk utbredning. Utförd-kategorin kräver i framtida produkt verkligt verifierad rättighetsgranskad källa enligt befintliga kontrakt; den syntetiska C-posten godkänner inte någon sådan källa.

### Interaktion och tester

Fem inbyggt märkta kryssrutor fungerar också som teckenförklaring. Händelselager kan döljas oberoende av gräns och provbevakningsmarkering. Döljs valt händelselager rensas detalj/val och tilläggskontrollen stängs; bevakningen består. Sökning på A/B/C eller öppning från Flöde/Min bevakning visar endast relevant dolt händelselager igen och meddelar det i klartext. Flödesfilter är separat från kartlagren. C har samma syntetiska händelse-ID i Flöde, karta, sök och bevakning; startsidans två kort kvar. Ny sidladdning återställer alla fem lager synliga och inga bevakningar/val; ingen nätverksåtkomst, auth, faktisk karttjänst, notifiering eller lagring.

[Manuellt regressionsprov](../skogskoll/tests/fixtures/pm035-map-layers-rehearsal.cjs) körs från repo-roten: `node skogskoll/tests/fixtures/pm035-map-layers-rehearsal.cjs`. HTMLParser-struktur, Node --check och syntetisk DOM PASS, inklusive tidigare pixelträds-/säsongs-/navigation-/foto-/filter-/provbevakningsprov, nytt C, fem lager individuellt, alla av, rensning av dolt val, återvisning via sök/öppning, oberoende gräns/bevakning/händelse, omstart, utökad kontrastberäkning (23 deklarerade par: 16 tidigare plus sju nya). Ny textpar lägst 4,88:1, nya konturpar lägst 6,20:1; inga påståenden om fullständig WCAG- eller renderingsacceptans. Kontrollernas inbyggda checkbox/44 px etikett och mönster kontrollerade statiskt. Chromium-wrapper finns, men körbar binär saknas; visuell browser-/mobil-/desktop-/skärmläsaracceptans kvar. Ingen CI-/produktionsändring.

Nästa: ägargranska teckenförklaring och kartans informationshierarki, verklig browseracceptans (mobile/desktop, zoom, fokus, text/mönster), samt separat slutligt font-/slogan-/bildval och rättighetsgranskning. Senare integration måste återanvända befintliga kart-, sök-, flödes-, auth- och bevakningsfunktioner med datarättighets- och säkra releasegrindar; ingen produktionskoppling eller dubblettarkitektur i denna PR. P2/delmål och foto-/kontakt-/avtalsgrindar oförändrade.


## Förberedelse för visuell acceptans – fast browser-testmatris (2026-12-23)

#2168 verifierad mergad på `8f3905fca0b7c77e7c561eb0427adf8c478d2910`. Ny [browseradapter](../skogskoll/tests/fixtures/pm035-browser-acceptance.cjs) och [förtest](../skogskoll/tests/fixtures/pm035-browser-acceptance.test.cjs) för exakt mergad kartlagerfixture `pm035-map-layers-rehearsal.html` (36 703 UTF-8 bytes, SHA-256 `e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea`). Ingen ändring av HTML, grafiska beslut, font/bild, kundvyn, workflow eller browserpaket. Tidigare lokala Node/DOM-regression återkörd PASS (23 kontrastpar), men ingen riktig browser har körts. Chromium-wrapper finns; binären och Playwrights Chromium-/Firefox-cachebinärer saknas i aktuell miljö. F1R:s tidigare provenance-/isolation-/browsergrindar kvar; detta separata syntetiska designprov ersätter inte F1R:s 0/8 faktiska kundfall och ändrar ingen säkerhets-/releasegrind.

### Fast matris och acceptanskriterier

| Profil | CSS-viewport | Text |
|---|---|---|
| Smal mobil | 320 × 640 | 100 % |
| Mobil | 390 × 844 | 100 % |
| Surfplatta | 768 × 1024 | 100 % |
| Dator | 1440 × 900 | 100 % |
| Textstress | 390 × 844 | 200 % root-font-size |

200 % root-font-size är ett separat stressprov, inte verifierad browserzoom eller WCAG-textzoom. Fem fall per profil (25 totalt): startsidans layout/neutral fotoreserv/22 kvadrater; fyrvy med tangentbordsaktivering, rubrikfokus, aktiv flik och horisontell överströmning; verklig klickresa Flöde→C→kartlager/provbevakning→borttagning och tom sökträff; konto/säsongs-/fotoläge och lokal förklaringsdialog; tangentbordsfokus, synlig outline, Escape och återfokus. Layoutpredikat mäter horisontellt viewportspill, nåbara fyra navknappar och minsta dimension ca 44 px (0,1 px tolerans) på valda synliga kontroller och checkboxetiketter. Inte fullständigt test av alla element, överlapp, kontrast, skärmläsare, touch, tangentbord eller faktisk zoom. Adapter samlar upp till 40 namngivna PNG-buffertar i minnet (max 2 MiB styck) för senare privat manuell granskning av fyrvyer, valt område, fylld bevakning och dialoger; skriver inte bildfiler eller laddar upp. Mänsklig granskning av typografi, läsbarhet, mönster, positioner och användarupplevelse krävs även om browserassertioner går igenom.

### Körgrindar – ingen browserstart i denna iteration

- Kör från reporoten `node skogskoll/tests/fixtures/pm035-browser-acceptance.cjs --preflight`: enbart bytes/hash och deklarerad matris, rapport 0 verkliga browserfall, HOLD. CLI vägrar `--run` eller andra argument. Förtestet körs med `node skogskoll/tests/fixtures/pm035-browser-acceptance.test.cjs` (Node --check och förtest PASS lokalt; mockmatris prövar 25/25, 24/25 och 0/25 syntetiska utfall, aldrig browserbevis, feltolerans eller releasegodkännande).
- Exporterad adapter `runWithApprovedBlankPage` har ingen browserstart, installation, dynamisk packageanskaffning eller verkställande CLI. Kräver separat tillåten disponibel isolerad miljö, exakt proveniensgranskat browser-/runtime-underlag, oberoende granskad OS-egressgräns, processdeadline/städning och explicit ägarmandat. Krav på färsk blank sida i ensam kontext, extern körmiljös service workers blockerade, inga befintliga sessions-/kunduppgifter. Inmatade godkännandeflaggor/referens är påstådda externa förutsättningar, inte autentiserad attest; inget bevis om isolering, provenance eller verklig exekvering skapas av att sätta flaggorna.
- Kontextens route-abort för alla resursförsök och sidfel ger extra kontroll, inte bevis om total OS-egressdenial. Adapter navigerar endast till about:blank mellan fallen och laddar verifierad fixture via setContent, inga externa sidor eller data. Tidsgränser på enskilda Playwright-anrop men ingen inbyggd hård OS-totaldeadline; ytterprocessens kontrollerade terminering, oberoende egress/custody och explicit ägarmandat behövs. Adapterkoden har inte körts med riktig sida; syntetiskt förtest verifierar endast plan, pin, avvisning, resultatmodell och CLI. Redovisat browserförsök från adapter förblir kandidatrapporterat, aldrig ett godkänt bevis. Release och visuell acceptans förblir HOLD även vid mock-PASS eller framtida automatiskt PASS.

### Fortsatt utvecklingsordning

1. Ägare granskar innehåll, färger, kartlegend och väljer font/slogan (Source Sans 3 och ”Se skogen med nya ögon” rekommenderade men ännu ej slutligt valda).
2. Separat verifierad disponibel browser-/runtime-/isolationsplan och exakt körgodkännande (föreslagen begränsad engångskörning av 25 fall med privat mänsklig visuell review). Rapporter med faktiska fel styr åtgärder; inget nytt anskaffnings- eller körgodkännande utifrån denna PR.
3. Separat rättighetsgranskad naturbild, därefter verklig browseracceptans av bild/profil och tillgänglighet. Kontaktspår hos Dot och tidigare fotograf-/licensgrindar oförändrade.
4. Integration i befintligt webbskal med befintliga data-, auth-, rättighets- och säkra releasegrindar; inga nya parallella kundflöden. P2/delmål oförändrade; designer och testadapter är kandidat, inte produktionsrelease.

Samordning: SAT-LASER-14D i parallell #2170 (exakt granskat head, inte godkänt browserutfall) förbereder separat intern review-fixture. En framtida disponibel runtime med samma verifierade provenance-/isolation-/deadlineprotokoll kan prövas för båda spåren, med separata fixturepinnar, testutfall och ägarmandat. Ingen dubblerad browseranskaffning, ingen automatisk körning; intern satellit-HOLD får inte tolkas som kundacceptans.


## Samlad designkontrollpunkt efter #2171 (2026-12-23)

#2171 verifierad mergad på `e624e3366582fe7b1cfb8989af4b79724a051531`; #2170 separat satellitbrowserkandidat verifierad mergad på `4888a3950e4afbe0be43b3143ad7331c43dd90b5`. Ny [offlineinventering](../skogskoll/tests/fixtures/pm035-design-inventory.cjs) och [förtest](../skogskoll/tests/fixtures/pm035-design-inventory.test.cjs) binder åtta exakta SHA-256-pinnar för ikonreferens, typprov, fotoregister/kontroll, kartfixture/regression och browseradapter/förtest. Kör från reporoten `node skogskoll/tests/fixtures/pm035-design-inventory.cjs` och `node skogskoll/tests/fixtures/pm035-design-inventory.test.cjs`. Rapporten är en fast, punktvis dokumentationssnapshot – inte livebeslut, inte autentiserad attest, inte en ny produktgrind. Ändrat eller saknat underlag avvisas; inga inmatade godkännandeflaggor, inga nätverksanrop eller browserstarter. Ingen automatisk uppgradering av HOLD. Lokal Node 24: syntax PASS, åtta pinnar och 16/16 manipulations-/saknad-fil-fall PASS. Fotoregistrets 12/12 rejection, browserförtest samt kartans syntetiska 23 kontrastpar/DOM-regression återkörda PASS. Inte verklig browseracceptans.

| Etapp | Nuläge | Nästa konkreta acceptans |
|---|---|---|
| Grafisk identitet | Kvadratpixelträd, mjuk nordisk riktning A och Source Sans 3 ägarvalda | Ägaren väljer att behålla ”Se skogen med nya ögon” som förslag. Nästa: separat fontdistribution, licens-/varumärkesgranskning och visuell kontroll av vald font. |
| Fotoredaktion | 5 deklarerade öppna källor, 4 säsonger, 0 originalbytes verifierade och 0 publiceringsgodkända | Välj en kandidat för separat, avgränsad originalhämtning och privat visuell/rättighetsgranskning; reservyta kvar. Kontakt på separat Dot-spår, inget nytt utskick här. |
| Fyrvy/karta | Sammanhängande syntetisk resa och semantik verifierade offline | En gemensam framtida provenance-/isolation-/deadlineplan med SAT-LASER-14D, men separata mandat och resultat. 0/25 verkliga designbrowserfall; F1R 0/8 separat. |
| Kundintegration | Ej påbörjad i detta designspår | Browser + mänsklig visuell och tillgänglighetsgranskning, godkänd profil/bild, återanvänd befintligt webbskal och behörighets-/datagrindar. |

Robert bekräftar 2026-12-23 Source Sans 3 som exakt fontfamilj och väljer uttryckligen att behålla huvudsloganen som förslag tills vidare. Fontfamiljens val är inte distributions-, produktions- eller varumärkesgodkännande. Första rekommenderade offentliga fotobas är fortsatt oberoende av fotografpartnerskap; inga nya licensanspråk. Ingen produktionskod, foto-/fontanskaffning, konto-/kontakt-, CI- eller deployändring. P2/delmål oförändrade. Nästa: förbered verifierat fontunderlag och gemensamt runtimeförutsättningsunderlag; välj en enda fotokandidat för separat godkännande. Bevara HOLD fram till faktisk evidens.

### Nästa typografisteg (förslag, ej implementerat)

- Utgå från Source Sans 3 och samma referenssymbol; återanvänd de redan granskade font-/licensblobbarna och SHA-256 i typografiavsnittet ovan. Inget nytt fontbyte, utskick eller produktionsasset i denna PR.
- Föreslagen gemensam rollmatris för webb/mobil: ordmärke och rubriker 500, löptext och kompletterande information 400 samt tydlig fallback i systemfont. Testa verklig rendering, svenska ÅÄÖåäö, gränssnittets etiketter, textförstoring, små skärmar och layoutskifte innan vikter, storlekar eller spacing låses. Slogan endast i tillfälliga jämförelseprov, aldrig som krav i banner/ordmärke.
- Förbered separat förslag till lokal fontdistribution med oförändrad källfil eller dokumenterat derivat, fullständig tillhörande licens/copyright, inga tredjepartsfontanrop. Kontrollera filstorlek och laddningsbeteende. Anskaffning/distribution och verklig browserkörning kräver respektive granskning och mandat.
- Befintlig semantisk palett och kartlegend är redan offlineverifierade (23 kontrastpar); återanvänd dem i ett gemensamt tokens-/komponentprov utan att ändra kvadratpixelträdet, fyrvyerna eller produktionsskal. Slutliga färger, vikter och spacing bedöms visuellt innan de fastställs.


## Gemensamt designsystem – komponentkandidat (2026-12-23)

#2174 verifierad mergad på `76eefcd7ab92d353196863b13c80ed7307b38412`. Ägarbesluten om Source Sans 3, mjuk nordisk riktning A, kvadratpixelträd och fyrvyer består; huvudslogan kvar som förslag och visas inte i komponentprovet. #2173 (SAT-LASER-14E) verifierad mergad på `5b1165d8e8c9a2b0d423ba68b6434f9060ae62fa`: gemensam framtida runtimeplan, separata källpinnar, semantik, mandat och resultat. Ingen browserstart eller faktisk visualiseringsevidens i något av dessa prov.

Ny separat [återanvändbar CSS-kandidat](../skogskoll/tests/fixtures/pm035-design-system.css) och [självstående komponentprov](../skogskoll/tests/fixtures/pm035-design-system.html), avsedda att granskas lokalt efter respektive körmandat. CSS-filen är kanonisk för denna kandidat; HTML:s inbäddade CSS måste vara exakt identisk och testet avvisar drift. Ingen import i produktionsskal, inga externa resurser, script, fontprogram eller fotografier. Exakt referens-SVG inbäddad oförändrad; de fyra säsongspaletterna och den pinnade fyrvy-/kartfixturen lämnas orörda. Komponentprovet använder enbart fyra ankarlänkar inom samma sida (inte en ny navigation eller kundresa); provsökfält har ingen sökfunktion, kartlegend beskriver fiktiv semantik utan faktisk karta och bevakningskortet har ett tomt lokalt exempel. Inga riktiga händelser eller användaruppgifter.

| Roll | Kandidat |
|---|---|
| Färger | 22 identiska, tidigare deklarerade semantiska färgroller (inklusive fem kartroller); skog, grön, papper, yta, text, kontroll och fokus, separata anmälan/osäker/utförd/bevakning/gräns |
| Typografi | Source Sans 3, system-ui, sans-serif; brödtext 400, rubrik/ordmärke 500 (vikter som förslag); 1 rem brödtext, 0,875 rem komplettering, 1,25 rem mellanrubrik och 1,65–2,25 rem huvudrubrik, skalbara rem-värden |
| Avstånd och form | Oförändrade 4 px grundsteg, 8 px kontrollradie, 16 px kortradie, deklarerad kontrollstorlek minst 44 px för länkar och höjd för fält, 3 px fokusoutline |
| Responsivitet | Föreslagen 64 rem maxbredd och 40 rem brytpunkt i provet; tvåspalt → enspalt och genvägar fyra → två kolumner. Inte beslut om produktens tabblayout. |
| Komponenter | Ordmärke, rubriker, primär/sekundär länkåtgärd, kort, status i klartext, neutral fotoreserv, tomt bevakningsläge, sökfält, teckenförklaring med mönster samt native details. |

[Manuellt källtest](../skogskoll/tests/fixtures/pm035-design-system.test.cjs) körs från reporoten: `node skogskoll/tests/fixtures/pm035-design-system.test.cjs`. Pinnar föregående kartfixture och referens-SVG enligt tidigare inventering, kontrollerar 26 ärvda roller (22 färger + fyra geometrivärden), 10 föreslagna typografi-/layoutroller, CSS-speglarnas byteparitet och exakt logo, 26 deklarerade kontrastpar (23 tidigare + ink/reserve, green/paper, focus/reserve), fyra lokala länkar, status-/mönster-/fokusdeklarationer, 15/15 avvisningar av mutationer/saknat underlag. Node 24 syntax/test PASS; separat Python HTMLParser struktur (23 referensrektanglar, fyra sektioner, unika id och länkmål) PASS. Gamla designinventeringens 8 pinnar/16/16, browserförtest, kart-DOM/23 kontrastpar och fotoregistrets 12/12 rejection återkörda PASS. CSS/HTML är inte visuellt renderad i detta steg, beräknade kontraster är inte generellt WCAG-bevis. Tidigare 25-fallsmatris kör fortfarande den äldre pinnade kartfixturen, inte detta komponentprov; 0/25 verkliga browserfall, ytterligare komponentvis visuell kontroll krävs. Fontfamilj vald men ingen verifierad rendering av fonten i provet; inga fontfiler tillförda. 0/5 fotopublicering och separat F1R 0/8 kvar. Ingen CI-/produktions-/releaseändring, P2/delmål oförändrade.

Nästa: 1) separat fontförberedelse med exakta redan granskade font-/licenspinnar, filstorlek och lokalt distributionsförslag, 2) föreslå tilläggsfall för komponentprovet (smal mobil, surfplatta, dator, textstress, tangentbord/fokus, fontfallback/layoutskifte) separat från befintlig 25-matris och samordnad SAT-LASER-14E runtimeplan, 3) välj en rättighetsgranskad fotokandidat efter eget mandat, 4) mänsklig visuell/tillgänglighetsacceptans och först därefter integration i befintligt webbskal. Designvärdena för vikter, storlekar, brytpunkt och komponentlayout är prövningsförslag, inte slutligt ägarfastställda.


## Lokal fontförberedelse – Source Sans 3 (2026-12-23)

#2176 verifierad mergad på `b2bff30d8b84048bd065c01a034692d15f778d63`. Exakt tidigare lokalt bevarad Source Sans 3 original-TTF (ingen ny fonthämtning) återläst; tidigare granskad licensblob läst via GitHub-integrationen från `google/fonts` med exakt blob-SHA, CRLF och copyright bevarade. En privat temporär katalog innehöll de två byteidentiska filerna för kontroll; ingen binär eller licensfil kopierad till repot, ingen installation, ingen extern fontladdning eller publicering. Tidigare licensbedömning gäller granskad OFL, ingen ny juridisk/varumärkesacceptans.

| Underlag | Exakt storlek | SHA-256 | Git-blob |
|---|---:|---|---|
| SourceSans3[wght].ttf (oförändrad originalfil) | 646 340 bytes | `042fe2cc0b933e328410d7acbd0aa6a1873dca5aef81875f4bc214b08825c7b9` | `d259aa494fe7117141a2752a998a52c172bbd42b` |
| OFL.txt (fullständig text inklusive copyright) | 4 579 bytes | `09746787287a289323b0ec3cff4d1a4a801331b82b7207c1e186f5d26619a392` | `50ee76cf00fbfe42fb7c74a9b95c9508dec5bb8f` |

Båda filerna tillsammans 650 919 bytes (~636 KiB), varav fonten ~631 KiB. Inga nätöverförings-/kompressionsmätningar; TTF väljs som första jämförelsekandidat eftersom exakt original kan verifieras utan konvertering. Vid eventuell senare WOFF2/subset krävs separat granskad härledning, verktygspinnar, full licens, eventuella namnkrav och nya byte-/glyph-/browserprov. Inget sådant verktyg installerat. Föreslagen framtida lokal same-origin-distribution: original och tillhörande OFL i samma assetpaket, `@font-face` för Source Sans 3 normal variabel vikt 200–900, `font-display: swap`, reserv `system-ui, sans-serif`. Ingen aktiv CSS-regel eller produktionssökväg tillagd. Mät faktisk laddtid, cache och layoutskifte innan preload eller produktionsval. Fontprogrammet hämtas aldrig från en extern CDN i föreslagen kundlösning. Ägarens familjeval fastställt; vikt 400/500 och ladd-/formatval är förslag, separat distributionsbeslut krävs.

Ny [offlineförkontroll](../skogskoll/tests/fixtures/pm035-font-local-preflight.py) och [manuellt test](../skogskoll/tests/fixtures/pm035-font-local-preflight.test.py): `python skogskoll/tests/fixtures/pm035-font-local-preflight.py --plan` verifierar exakt #2176 CSS/HTML utan fontåtkomst. `--check-dir <privat-katalog>` läser endast två exakt namngivna filer, begränsad storlek/regular-file-kontroll, SHA256 och Git-blob för båda innan fontparser; kräver redan installerad fontTools (ingen anskaffning). Check kontrollerar familj, SFNT-signatur, wght-axel 200–900 (default 200), OS/2 fsType=0 och cmap-täckning för 63 kodpunkter extraherade från komponentprovets body, relevanta etiketter/placeholder, ÅÄÖåäö och siffror. Rapporten är lokalt observerad teknisk kontroll, aldrig licens-/releaseattest, och alltid HOLD; ingen browserstart, installation, skrivning eller distribution via verktyget. `python skogskoll/tests/fixtures/pm035-font-local-preflight.test.py` kör källtest utan font; `--local-dir <privat-katalog>` kompletterar med exakt originalpar och in-memory mutationer.

Lokal actual check (fontTools 4.61.1): familj Source Sans 3, version 3.052, exakt axel, 63/63 kodpunkter med cmap-glyf, 10/10 käll-/avsaknadsavvisningar och 8/8 byteavvisningar på faktiska originalbytes PASS; Python syntax och tidigare designkomponenttest 26 roller/26 kontrastpar/15 mutationer PASS. Inte verifierad glyphrendering, formning, skärmläsare, fullständig språktäckning, browserprestanda eller runtimeprovenance. 0/25 tidigare faktiska browserfall; nya komponent-/fontfallen ingår inte i den matrisen. Ingen produktionsfil, data-, foto-/kontakt-, CI- eller deployändring. P2/delmål oförändrade, 0/5 fotopublicering och F1R 0/8 kvar.

Nästa: separat föreslagen komponent-/fontacceptansmatris för faktisk font kontra fallback, smal mobil/surfplatta/dator/textstress, fokus/nav/legend och mätning av layoutskifte samt blockerad extern egress, samordnad SAT-LASER-14E runtimeplan utan att ändra äldre pinnar/matris. Exakt lokalt fontpaket och säker engångskörning efter ägarmandat, mänsklig visuell acceptans och separat distribution/release efter granskning. Fotokandidat i eget spår.


## Kompletterande browseracceptans – komponent och privat font (2026-12-23)

#2178 verifierad mergad på `332598fea65ad0e659713c60ff97c96d2c06a2c2`. #2179 verifierad mergad på `f4f1cebaa6126070bee0d55fe5dade690c9afc4c`: upprepad runnerinventering HOLD, observerad förinstallerad Chrome-rutt avvisad; ingen tredje identisk körning. Återanvänd [gemensamma alternativa runtimegrindar för F1R/SAT-LASER-14F](SKOGSSIKT_OFFLINE_BROWSER_FIXTURE_2026-12-18.md) och SEC-B3-proveniens. Ingen ny browser, installation, runtimeanskaffning, workflow eller faktisk körning. SAT-LASER-14E:s gemensamma plan och tidigare PM-035 25-fallsmatris oförändrade, med separata mandat och resultat.

Ny [komponent-/fontadapter](../skogskoll/tests/fixtures/pm035-component-font-acceptance.cjs) och [förtest](../skogskoll/tests/fixtures/pm035-component-font-acceptance.test.cjs) kompletterar #2176-komponentprovet utan att ändra det. Fem exakta SHA-256-/längdpinnar: CSS, HTML, privat fontförkontroll, äldre browseradapter och gemensam SAT-LASER-plan. Samma fem viewportprofiler, ny separat matris 5 × 2 = 10 profil/font-enheter, fem parvisa jämförelser (inte 25 äldre fall, inte en summerad acceptans). `node skogskoll/tests/fixtures/pm035-component-font-acceptance.cjs --preflight` läser endast fem källfiler, visar plan, 0 nya faktiska browserfall och HOLD; CLI vägrar --run. Förtestet körs med motsvarande .test.cjs. Ingen privatsökväg eller fontprogram i repo.

| Profil | CSS-viewport | Textskala | Fontlägen |
|---|---|---:|---|
| Smal mobil | 320 × 640 | 100 % | Tvingad systemfallback / exakt privat font |
| Mobil | 390 × 844 | 100 % | Båda |
| Surfplatta | 768 × 1024 | 100 % | Båda |
| Dator | 1440 × 900 | 100 % | Båda |
| Textstress | 390 × 844 | 200 % root-font | Båda (inte native zoom) |

I varje framtida enhet: kontroll av horisontell överströmning, fyra lokala länkar och utvalda minsta 44 px kontrollmått; kontrollerad fontfamilj/vikt 400/500; tangentbordsfokus och ankarnavigation; fiktiv legend med text/mönster, native details och svenskt provfält. Tvinga `system-ui` i fallbackläget även om Source Sans 3 är installerad. I privat fontläge endast exakt TTF/OFL-par efter bytepin och separat mandat; ladda fontens in-memory bytes via FontFace med unik testalias (ingen fil-URL/CDN) och bekräfta laddad status, deklarerad computed family/vikt. Detta visar inte att varje glyph visuellt renderats korrekt; privat mänsklig granskning kvar. Jämför dokumentrelativa x/y/bredd/höjd på sex fasta element mellan färdigladdade lägen. Rapportera fontens lokala decode-/load-tid och geometridefferens som mätvärden, inte nätverksladdtid, verkligt font-display swap, CLS eller godkända gränsvärden. Ett senare separat faktiskt produktionsladdningsprov krävs före beslut om preload/swap. Max 20 privata minnesbilder (start/legend per enhet, högst 2 MiB styck), inga skrivna/upladdade bilder, faktisk mobil/desktop-/zoom-/skärmläsarbedömning ej genomförd.

Exporten `runWithApprovedBlankPage` saknar browserlaunch/installerare. Kräver exakt privat käll-/license-/fontpin, caller-intygad separat förkontroll och explicit ägarmandat för privat fontbruk och körning, disposabelt isolerat kontext med ensam blank sida, verifierad runtimeproveniens, oberoende OS-egressgräns, total deadline/städning. Dessa flaggor är externa påståenden, inte en autentiserad attest. Route-abort och pageerrorkontroll begränsar kandidatkörningen men är inte bevis om OS-isolering; hård processgräns och kontrollerad terminering krävs från yttre runner. Fel i en enhet redovisas som FAIL, saknat lyckat par INCOMPLETE; efter egress-/sidfel eller oväntad sida spärras efterföljande enheter. Browserkandidatens rader är aldrig faktiska godkända browserbevis, release/visual acceptance/fontdistribution förblir HOLD även vid mock-PASS eller framtida automatisk PASS. Ingen ny gemensam launcher, produktionsintegration, fontdistribution eller semantisk/dataändring.

Lokal Node 24 syntax, förtest PASS: 5 källpinnar, 15/15 byte-/avsaknadsavvisningar, 10/10 borttagna förutsättningsfält, identiska fem äldre profiler och gammal 25-matris, mock 10/10, 9/10 och 0/10/INCOMPLETE, verifierad CLI-launchvägran, två faktiska mutationsprov mot det tidigare lokala font-/OFL-paret (giltiga bytes passerade fram till den avsiktligt saknade blanksidan, ingen browser vidrörd). Tidigare komponenttest 26 kontrastpar/15 mutationer, mockbrowserförtest för äldre matris, privat fontförkontroll 63/63 cmap och 10/10 + 8/8 avvisningar återkörda PASS. Källtester är inte rendered acceptance. Status 0/10 nya faktiska enheter, 0/25 tidigare faktiska browserfall, F1R 0/8 separat; 0/5 fotopublicering. P2/delmål och SOURCE_STATUS/DATA_OVERVIEW oförändrade.

Nästa: gemensamt dokumentärt urval av alternativ disposabel Linux/Node-browser-runtime (inte avvisad Chrome-rutt eller obekräftat paket), granska proveniens, oberoende egress/sandbox/deadline/custody och kostnadsgräns; separat godkännande för exakt eventuell metadata/anskaffning och körning, med separata scope/resultat och mänsklig privat review för komponent/font, äldre 25 fall, satellit och F1R. I parallellt offline-spår välj en fotokandidat efter eget mandat. Ingen faktisk körning eller distribution i denna PR.

## Första originalfotopilot – avgränsat ägarmandat och lokal förkontroll (2026-12-23)

Work-ID `PM-035-V1-VISUAL-PROTOTYPE`. #2181 verifierad mergad tidigare; #2185 verifierad mergad på `48972c6038c1d224895db1051b833036945e461e`. Robert bekräftar paus av CI-CONFLICT-010 pilot 002 (ingen reservation), oberoende PM-035-arbete och exakt ett originalfoto för privat granskning, ingen publicering eller produktionsändring. Ingen aktivering av 003, ledger/ref-skrivning eller kontakt.

Provisorisk teknisk kandidat: `bottnaryd-autumn`, Nasko, Bottnaryds urskog, höst. [Källsida](https://commons.wikimedia.org/wiki/File:Bottnaryds_urskog_08.jpg), sidrevision 1095709143, filrevision enligt källa 2024-10-14 18:39. Indexerad källtext kontrollerad 2026-12-23: deklarerat eget verk, CC BY 4.0, JPEG, 6192 × 4128, 5 990 130 bytes, källuppgiven SHA-1 `c545bf813077b7b6e704293be93ecc1007a08533`; allt matchar befintlig kandidatmetadata där motsvarande fält finns. Exakt storlek och SHA-1 är nya källpåståenden, inte lokalt verifierade bytes. Direkt webbläsaråtkomst till källsidan gav HTTP 429; ingen original-URL/live-filrevision hämtad, ingen retry/alternativ bild, inga originalbytes, ingen faktisk bildvisuell granskning. CC BY 4.0 officiella villkorsöversikt återkontrollerad; kreditering, licenslänk och dokumentation av ändringar krävs vid eventuell framtida delning, annan rättighetsprövning kvar. Ingen påstådd fotografmedverkan/endorsement. Befintligt fotoregister oförändrat (0/5 tillåtna publiceringar).

[Lokalt förkontrollprov](../skogskoll/tests/fixtures/pm035-photo-original-preflight.py) och [test](../skogskoll/tests/fixtures/pm035-photo-original-preflight.test.py): `--plan` verifierar katalogpin och skriver HOLD utan att läsa foto. `--check-dir <privat katalog>` läser endast exakt namngivet original, POSIX no-follow för fil och katalogendpoint, regular file och storlekskontroll före bounded read, avvisar observerad tids-/storleksdrift, exakt storlek och källuppgiven SHA-1 innan JPEG-parser. Ny SHA-256 vid match, JPEG-format/pixelmått och decode; inga EXIF-värden eller sökvägar i rapport. SHA-1 är källans jämförelsevärde, inte en autentiserad attest; förutsätter betrodd privat katalog/parent, ingen fullständig race-/sandbox-/processdeadlinegaranti. Krav på verifierad källrevision och övriga rättigheter kvar. Rapport alltid HOLD och publication_allowed=false även vid teknisk bytekontroll. Ingen hämtare/browserstarter, inga skrivna bilder eller aktiva assets. 8/8 lokala unittest-metoder (inkl syntetisk JPEG, felaktiga bytes/storlek/format/dimensioner, katalognedslag, saknad fil, symlink, katalog och exakt storlek med fel checksumma) och py_compile PASS. Pillow 13.0.0 redan installerad; ingen anskaffning. Tidigare fotokandidatregister 5/4/0, 12/12 avvisningar PASS.

[Vidare syntetiskt beskärningsprov](../skogskoll/tests/fixtures/pm035-photo-crop-rehearsal.py): abstrakt genererad JPEG 6192 × 4128 med syntetisk EXIF/kommentar. Fyra separata in-memory RGB/JPEG-kopior (572 × 252, 712 × 252, 1452 × 500, 1200 × 800), återöppning/format/storlek, frånvaro av angivna metadatafält och ursprunglig SHA-256 oförändrad; tre katalogdriftavvisningar och identisk rapport vid repeat PASS. Måtten är preliminära CSS-baserade 2×-uppskattningar + originalproportionsprov, ej verkliga browserboxar eller fastställda format. Centrumbeskärning och kvalitet är provval; syntetiska kompressionsstorlekar är inte verklig fotoprestanda. Ingen actual originalbild eller derivat skrivna i repo.

Nästa: efter att Wikimedia medger direkt åtkomst, verifiera den exakta filrevisionen/licensen och hämta högst ett matchande original inom avgränsat privat mandat (max 32 MiB/30 Mpx föreslaget), spara oförändrade bytes privat; alternativt använd exakt ägarlevererad originalfil efter bytekontroll. Vid drift/fel STOP. Isolerad privat visuell granskning av motiv/beskärning/övriga rättigheter/upphovsangivelse, därpå separat ägarbeslut för publicering. Ingen produktions-/kontakt-/CI-/releaseändring, P2/delmål, SOURCE_STATUS/DATA_OVERVIEW oförändrade. 0/5 faktiska fotooriginal verifierade, 0/5 publiceringar, 0/10 + 0/25 browserfall, F1R 0/8 separat HOLD.

PR-publiceringspreflight på `48972c6038c1d224895db1051b833036945e461e`: HOLD exit 3, 24 observerade öppna PR med direkt state/head/filnamn; #2186 aktuellt överlapp endast central handover, nio äldre handover-överlapp, census ej verifierad komplett. HOLD respekterades; endast lokal kandidat. #2186 direkt verifierad mergad på `6929a56d0143363616eba9443e7a75987d4fcef7`; därefter ny HOLD på #2187 (24 observerade PR, nio äldre handover-överlapp). #2187 direkt verifierad mergad på `856095b43b20a41b61e0a6fb60a50ac7e70b4c71`. Färsk direkt REST-census: 23 öppna PR, tom andra sida, direkt state/head/filnamn; första fillistan för #949 uteblev men ny direkt kontroll bekräftade exakt en oberoende fil; stabil main/lista. Förnyad REVIEW exit 2, nio äldre handover-överlapp, inga aktuella eller saknade fillistor. Ägarval att invänta merge och samlad PR; unikt PM-035-tillägg i aktuell handover utan ändring av befintligt innehåll. Granskning och ny kontroll före merge, ingen auto-merge. Pilot 002 pausad, 003 ej aktiverad.

### Redaktionell bildyta – lokal proportionstest (2026-12-23)

På oförändrat metadataoriginal (6192 × 4128, bildbytes ej hämtade) jämförs tidigare preliminära cover-mått för 2×-pixeltäthet med föreslagen alternativ 2:1-bildyta. [Offlinegeometriprov](../skogskoll/tests/fixtures/pm035-photo-framing-rehearsal.py) pinnar befintlig fotokatalog. Exakt rationell areaandel för maximal cover-beskärning, inte ett mått på motivets bevarade semantiska innehåll.

| Profil | Tidigare provmått | Bevarad bildarea | Alternativ 2:1 | Bevarad bildarea | Extra beräknad CSS-höjd vid 2× |
|---|---:|---:|---:|---:|---:|
| Smal mobil | 572 × 252 | 66,08 % | 572 × 286 | 75 % | 17 px |
| Mobil | 712 × 252 | 53,09 % | 712 × 356 | 75 % | 52 px |
| Dator | 1452 × 500 | 51,65 % | 1452 × 726 | 75 % | 113 px |

2:1 rekommenderas som kommande privat A/B-prov mot tidigare banner och obeskuret 3:2, inte som slutligt produktionsbeslut. Högre bildyta kan flytta flödeskort nedåt, särskilt på större skärm; faktiskt foto, fokuspunkt och synlig kompakt flödesstart avgör val efter browserprov. Inget textöverlägg eller gissad fokuspunkt på originalet. Kreditering ska alltjämt ligga utanför bildytan.

Lokalt Python compile, tre faktiska fokuskontroller (topp/centrum/botten) på syntetiskt färgbandsmotiv med Pillow, fyra ogiltiga mått avvisade, originalpixelhash oförändrad och identisk rapport vid repeat PASS. Tidigare förkontroll 8/8, fotoregister 12/12 och fyrbeskärningsrapport byteidentisk återkörda. Inga verkliga bilder, originalhämtning/retry, browserkörningar, kund-/CI-/releaseändringar. P2/delmål, 0/5 fotopublicering, 0/10 + 0/25 browserfall samt separat F1R 0/8 HOLD kvar.

CI-CONFLICT-012: separat read-only kontroll av pilot 003 på seed d68feedffb207e200db5233abef8aa5100e31391, en förälder 48972c6038c1d224895db1051b833036945e461e, exakt tvåfils-träd cb1d33a24501b137713bf66af9d86aad889b16e9 (manifest/ledger), konfigurationsdigest c8d3cd68c83aad3ddebe54381e5ef609062831f027e35edf3fb1fb90d2bf6356 beräknad och matchad, ledger v0 records=[], stabil ref före/efter. Inte autentiserad attest eller lås. Standby, ingen registreringsmutation, reservation eller pilot-PR. Robert valde uttryckligen att vänta på #2186 och därefter publicera samlad PM-035-kandidat inklusive AI_HANDOVER; ingen uppdelning. Förnyad aktuell preflight enligt ovan; inget pilotarbete utförs.
