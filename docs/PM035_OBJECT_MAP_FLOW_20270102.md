# PM035-MAP-FLOW-001 – objektbaserat kartläge i flödet inför beta

2027-01-02. Bas `5cde1827028808a9446f8a89cb6765763eed0244`, [#2860](https://github.com/dahlinrobert-lgtm/Skog/pull/2860) verifierad mergad. Ägaren anger att kartan inte ska vara en egen sida: en liten vit ruta med objektets geometriska form i fixerad skala (föreslagen 25×25 pixlar), klick till halv kartvy med bakgrundskarta, ytterligare klick till helskärmsläge med remsa längst ned för återgång; swipe upp = föregående objekt, swipe ned = nästa objekt. Detta är ett nytt beteende i kundresan efter designfrysningen, inte en ändring av nio symboler, logotyp, grafik eller befintligt testunderlag.

**OWNER_DIRECTION / SYNTHETIC_STATE_REHEARSAL / ACTUAL_MAP_NOT_RUN.** Läs [tidigare flöde med filter](PM_035_FLOW_START_FILTER_20261226.md), [sammanhållen kundresa](PM_035_INTEGRATED_JOURNEY_20261226.md), [marker/listval](PM_035_JOURNEY_SELECTION_20261226.md), [kartinteraktion](PM_035_V1_MAP_INTERACTION_20261226.md), [integrerad karta](PM_035_V2_INTEGRATED_MAP_20261226.md), [händelserad](PM_035_EVENT_ROW_AND_REAL_DATA_BRIDGE_20261226.md) och [PM-028 flödesgranskning](PM028_FEED_UX_REVIEW_2026-12-25.md). Dessa innehåller separata syntetiska kartvyer; de historiska prototyperna, källstatus och produktkod bevaras. För aktuell produktresa ersätts fristående kartnavigering av ett kontextuellt visningsläge när separat integration senare godkänts. Utforska/sök, Min bevakning och filter är inte borttagna funktioner; hur deras navigation placeras i nytt skal återstår att välja.

## Tre nivåer

| Nivå | Ägarens riktning och föreslagen konkretisering |
|---|---|
| Flöde | 25×25 nominell CSS-pixel formruta, vit och utan bakgrundskarta. Verklig form från endast rättighets- och kundklarerad objektgeometri (inte kategoripixelbild, markerposition eller approximerad fastighetsgräns). Förslag: 44×44 CSS-pixel tryckyta runt rutan, semantisk knapp med objektnamn, text vid saknad geometri. |
| Halvkarta | Öppna valt objekt i samma filtrerade flödeskontext, föreslaget cirka halva viewportens höjd; behåll objektets rubrik/källstatus och väg tillbaka. Framtida klarerad bakgrundskarta först här, ingen hämtning i miniminiatyren. |
| Helskärmskarta | Ytterligare tryck i halv kartvy i bläddringsläge; föreslagen fast nedre remsa 'Tillbaka' med säker yta för enhetens UI och för/nästa alternativ. Föreslagen stegvis återgång hel→halv→flöde, bevara nu aktuellt ID, filter och fokus/scrollankare. Ingen egen huvudnavigation Karta i denna kandidat. |

Den fasta skalan behöver ägarval/teknisk geometritolkning före verklig rendering: rekommenderat gemensamt meter per CSS-pixel för jämförbar storlek, med centrerad form, klippmarkering (ingen tyst automatisk fit) och tydligt okänt/ej tillgängligt; ett fitted alternativ skulle visa form men inte jämförbar storlek och kräver uttrycklig märkning. Exakt meter/pixel, projicering, giltig polygon/multipolygon/hål/linje/punkt, små objekt, extrema utbredningar, förenkling och DPR är inte beslutade här. Bevara originalgeometri. Punkt/linje/polygon får inte blandas ihop med symbol, ingen arealuppgift härleds ur formrutan. Saknad eller ej godkänd geometri ska inte ritas som påhittad yta/marker. Om ett objekt formmässigt klipps ska det anges, inte förvrängas; renderer måste uttryckligen klippa innanför rutan. Ingen faktisk kartkälla, tiles, nätverk, riktig geodata, rättighetsbedömning eller betalning.

## Navigerings- och gestkontrakt

- Samma sorterade ID-sekvens som flödet (befintliga filter/datum/stabila ID); samma val-ID i halv/helskärm. Swipe upp föregående, swipe ned nästa, precis angiven fingerorientering; ingen omslagning först/sist, inga hopp över saknad geometri. Om nästa post saknar kartunderlag: samma nya ID och tydligt ej tillgängligt, ingen marker eller kartbakgrund, användaren kan fortsätta eller backa. Ingen automatisk ny post om filter döljer valt objekt eller lässtatus blir ofullständig. Bevara sparade objekt, ingen falsk noll, larm eller radering. Efter återställning öppnas inte karta automatiskt.
- Kartgester kan kollidera med objektbyten. Förslag: separat explicit växling Bläddra objekt / Flytta karta; i bläddringsläge tolka vertikal swipe enligt ägarens instruktion, i flyttläge får swipe aldrig byta objekt eller tap expandera. Förra/Nästa-knappar alltid alternativ; två-finger/pinch, scrolltröskel, fokus, browser-back, ESC, mus/keyboard och tillgänglighet kräver faktisk granskning. Inte mätt.
- Helskärmsläge betyder applikationens kartvy med nedre återgångsremsa, inte tvång till webbläsarens native Fullscreen API. Varken browser-history eller DOM/touch implementerat i källprovet.

## Avgränsad implementation nu

[Ny modell](../skogskoll/tests/fixtures/pm035-object-map-candidate.cjs) återanvänder befintlig exakt pinnad [filterModel](../skogskoll/tests/fixtures/pm035-flow-start-filter-candidate.cjs) och dess sorterade syntetiska projektion; inget separat flöde eller ny datakälla. Ren tillståndsmaskin med feed/half/full, val-ID under samma parent, explicit gestläge, blockering av standalone explore/map actions inom valda kandidatscope. Fiktiva unitless polygoner för X01/X02/X05/X08 i separat uppslagskontrakt (inte parentens markerpositioner eller ikon); 1 artificiell enhet per nominell pixel, 25×25 metadata, vit bakgrund, klippflagga för exempel som överskrider 21×21 inre yta. Koordinater och flagga är framtida rendererindata, inte renderad eller klippt bild. Övriga ID utan form returnerar explicit unavailable. Ingen faktisk kartbild, lagrings-/nätverksadapter, server, client-route, ny artwork eller integration. Föreslagna 44×44 tryckytor är metadata, inte mätning.

[Test](../skogskoll/tests/fixtures/pm035-object-map-candidate.test.cjs) plus befintligt flödestest, Node 24.24.0:
```sh
cd skogskoll/tests/fixtures
node --test pm035-flow-start-filter-candidate.test.cjs pm035-object-map-candidate.test.cjs
```
25/25 PASS (10 befintliga, 15 nya), 20/20 hämtade äldre filer Git-blob verifierade före körning; 20 filterkombinationer per nominell 320/390 bredd, tap/back nivåer, identitet, swipe-riktning, ändlägen, avsaknad av geometri, pan/browse, partial/restore, sparbevarande, filter och avvisad standalone karta. Testerna är ren modell och äldre mock-DOM; ingen faktisk browser/session/touch/AT, Node-resultat ej visuell acceptans. Ingen workflowändring/manuell dispatch; faktisk billing okänd. Ingen produktionskod eller exakta nio frysta SVG ändrad, äldre prototyp och navigering bevarad.

## Uppdaterad väg mot beta

1. **MF1** (denna PR): ägarriktning, isolerat syntetiskt tillståndsprov. Ingen grafisk omstart.
2. **MF2**: separat ägarval av skala/klippning, iterera en enda lokal syntetisk flödes-/kartlayout med samma ID, kontrollera formruta/tryckyta/återgång/remsan; inga externa kartor eller faktisk runtime utan gällande mandat. Bygg på befintligt kundskal, inte parallell produkt.
3. **MF3**: anslut verkligt rättighetsklarerat underlag och separat vald bakgrundskarta först efter nödvändig dataskydds-, leverans-, rättighets- och kostnadsklarering, säker geometritransformering/validering och kundgrind. Ingen verklig modifiering av originalgeometri. Mät faktiskt flöde, gester, pan/zoom, tangentbord, fokus, back/scroll och faktisk cartographic scale.
4. **B15c.3b.1**: separat source-only bindning till frysta nio motiv och återanvänd igenkänningsplanen; ingen ny symboliteration. B15c.3b samtycke, custody, kvalificerat material, 0 deltagare. Faktisk Q2 12/12 HOLD, 0/30, prior 0/45; VM PAUSED. Mistral 004 endast vid separat klarerade kvalificerade captures, B15d före B16. Ingen beta/produktion, data- eller PM-036 activation; intake #2825 öppen/oförändrad, två incoming-filnamn, ingen incoming-path PR observerad. Källstatus/dataöversikt ej ändrade.

PR-preflight READY_FOR_REVIEW, 26 observerade open PR, inga observerade filöverlapp; inventering inte atomär, ingen mergeauktorisation.
