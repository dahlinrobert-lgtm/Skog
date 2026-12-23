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
