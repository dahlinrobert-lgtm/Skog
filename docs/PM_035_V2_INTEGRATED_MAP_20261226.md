# PM-035-V2-INTEGRATED-MAP-018 – separat sammanhållen kartkandidat

2026-12-26. #2431 verifierad merged. Bas `ed855bd0e514a8e32067e0e18aea8a56f0bdb0f9`. Ny offline mock, inte produktkod, verklig karta eller utbyte av den tidigare tolvobjektsinteraktionen.

## Design och beteende

Sju nya, uppdiktade exempel X01–X07 i ett fiktivt utsnitt: tre V1 (avverkningsanmälan, utförd avverkning, satellitobservation), tre V2 (kalavverkning, gallring, plockhuggning) och en neutral metod. Nya exempel-ID avsiktligt åtskilda från A–L i tidigare mock. Ingen klassificering eller verklig käll-/geografisk information. Tre exakta V1-original och tre exakta V2-färgmotiv i 1×; ingen ändring av nio V1-original, tre V2-original, logga eller Start B. Ljus 86×52 symbolplatta med alltid synlig text i denna låg-densitetskandidat; monokromkomparator endast V2 (V1-färg och neutral symbol oförändrade). Två fiktiva kartteman; en jämn platta döljer underliggande färgvariation men verifierar inte tillgänglighet. Motiven är illustrativa. Källstatus separat i vald objektdetalj. Inget antagande om utförd åtgärd från anmälan eller om avverkningsmetod från generell utförd avverkning. Neutral metod får ingen V2-typ.

HTML-fixture: native markörknappar över motsvarande schematiska SVG-projektion, native listalternativ, tema/mono, val/stäng, simulerad lässtatus/återställ. Val-ID bevaras vid tema/mono/otillgänglig läsning; ingen annan detalj substitueras. Vid simulerad ofullständig läsning av hela detta fiktiva utsnitt visas ingen aktuell markör; tidigare komplett underlag bevaras, inte bevis på noll förändringar, inga writes. Detta är inte en regel att dölja oberoende verifierad deldata: per-källa partiell/färsk/historisk presentation kräver separat explicit modell och får inte förväxlas med komplett snapshot. Inga verkliga dataprovenienser, kartzoom, grupper/filter eller nya produktfunktioner; tidigare separata map-interaction-fixture kvarstår.

### Bedömning

Grafiskt sammanhängande och lugn, men breda textmarkörer kan vara täta vid verklig kartdensitet. Färgplatta preliminärt, mono en komparator; ingen ändring av faktisk kunddesign. Behåll text/särskild status även om symboler känns igen. Nästa separat integrerad brand-/kart-/kundresa med tidigare flöde och bevakning, och bedöm täthet/etiketter/historisk deldata utan falsk kompletthet. Faktisk användar-, browser-, tangentbord-/touch-/AT-acceptans och PM025 evidence/rights före kundintegration fortsatt separata grindar.

## Verifiering

49 tidigare inputblobbar matchade main. 137/137 lokala Node PASS (11 nya +126 äldre), 128 möjliga syntetiska tillstånd (2 bredder ×2 teman ×2 lägen ×2 lässtatus ×8 val), exakta V1/V2-färgpixlar, monomask, neutral, ID-grindar, markörgeometri och icke-överlapp, offline CSP och faktisk inbäddad JavaScript-lyssnare i minimal fake DOM. Åtta XML-parsade statiska rasterprojektioner vid 320/390 (översikt, mörk mono/valt, okänd, partial) visuellt inspekterade; ej HTML/browser-screenshot. Nominell marköryta 86×52 kan krympa i smalare visningsyta; fokus, träffyta, scroll, AT och användaracceptans NOT_RUN. DejaVu Sans som lokal fallback; Source Sans 3 fortfarande ägarvald. Inga nya workflows, privat repo-överföring, resurskostnad, realdata, hosting, rättighet eller drift.

```sh
node --test skogskoll/tests/fixtures/pm035*.test.cjs
node skogskoll/tests/fixtures/pm035-v2-integrated-map.cjs 390 html > /tmp/pm035-map.html
node skogskoll/tests/fixtures/pm035-v2-integrated-map.cjs 390 unknown > /tmp/pm035-map.svg
```


**Publiceringsavstämning:** ursprunglig läsbas `ed855bd0e514a8e32067e0e18aea8a56f0bdb0f9` flyttad till `fc20ecdf4d5c8bd1db1e6622816cca1a6496b58e` (oberoende national partial-observation fixture och leveransdokumentation); tre statusfiler och grafisk riktning byteidentiska, 49 tidigare inputblobbar matchar, 137/137 Node omkörda PASS. Ny aktuell bas för sparad kandidat. Fullständig preflight 2026-12-26T17:58:08Z: 24 open PR, nio äldre handover-only REVIEW, aktivt dokumentationsöverlapp #2433 (AI_HANDOVER och PM035 visual direction). HOLD för PR-publicering, separat branch; ny kontroll efter merge, ingen auto-merge.


**Publiceringsavstämning efter #2433:** ursprunglig kandidat `77a7456851694343731431b8f4e06727962a040d` bevaras efter HOLD för #2433. #2433 verifierad merged, ny bas `d2500b44d0db204d4b3c1081d61c6d15e1eff5e4`. Diff från `fc20ecdf4d5c8bd1db1e6622816cca1a6496b58e` endast tre dokumentförändringar, 49 tidigare lokala inputblobbar matchar ny main; tre nya fixture/preview-blobbar exakt oförändrade, 137/137 Node omkörda PASS. Append bevarar begränsad connectoråtkomst, privat fyrfilers bootstrap-PR och kvarvarande beta-grindar; ingen ny privat resurs-, överförings- eller driftåtgärd. Källstatus/dataöversikt byteidentiska. Komplett preflight 2026-12-26T18:02:35Z: 24 open, nio äldre handover-only REVIEW, inga aktiva HOLD; unik append, ägargranskning och ingen auto-merge.


**Slutlig basavstämning:** granskad kandidat `5bff51071f8da93dc0e3475a32fab8d84e87aa83` bevaras efter HOLD candidate_base_not_current. Ny bas `c011704bbfcccdbf8febbae99fb2e044c44959f1` från `d2500b44d0db204d4b3c1081d61c6d15e1eff5e4`: endast oberoende nationell partial-custody-fixture och leveransdokumentation, tre statusfiler och grafisk riktning byteidentiska, 49 tidigare inputblobbar matchar och 137/137 lokala Node PASS igen. Tre nya fixtureblobbar oförändrade; ny preflight före publicering, ingen auto-merge.
