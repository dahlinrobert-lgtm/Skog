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
