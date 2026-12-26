# PM-035 – flödessymboler för trädslag och areal (2026-12-26)

Work-ID: PM-035-FEED-SYMBOLS-001. Ägaren önskar små symboler i samma kvadratiska pixelstil som Skogssikts logga i avverkningsflödet, med exempel på gran/tall och arealklasser. **Separat offlineprov**, inte vald produktdesign, verkligt beståndsunderlag eller skarp UI.

## Form och information

[Fristående kandidat](../skogskoll/tests/fixtures/pm035-feed-symbols-candidate.html) härleds från befintlig integrerad fyrvyfixture (blob `43a16ff3852dc8f6fa7580952da277f6d2202279`, bas `df62a7cc1e10c6903f83cc2b1b76cb98bf0065db`). Den befintliga godkända loggan behålls exakt; informativa mikrosymboler får egen pixelgeometri. Gran har spetsig grön krona; tall har genomgående brun stam, tre glesa bruna grenar och endast tre gröna barrtoppar; 50/50 visar två olika träd intill varandra. Mörkgröna och bruna nyanser är designförslag, inte säsongsloggans palett. Färg är inte enda skillnaden; synlig svensk text visar 100 % gran, 50 % gran / 50 % tall eller 100 % tall. Andelens mätbas (t.ex. volym eller grundyta) behöver fastställas och redovisas före verklig användning.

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

## Ägariteration efter #2389 (2026-12-26)

#2389 verifierat mergad på `643eee271581bb5591ec18cd70077a0c6a27693b`. Ägaren vill ha tallen mer särpräglad: brun i hela stammen, mindre grönt och mindre krona, 2–4 grenar. Kandidaten väljer tre glesa sidogrenar: åtta bruna stamceller, tre bruna grenceller och tre gröna barrtoppsceller, samtliga skarphörniga 3×3. Samma tallgeometri i både blandbestånd och ren tall, alla tre förekomster på Start/Flöde. Gran, godkänd logga, bollar, arealvärden/trösklar, textstatus, JS och befintligt fyrvyprov bevarade. Endast tallens SVG och dess förklarande legendtext ändrade i prototypen. 4/4 ursprungliga regressioner och ett nytt exakt cell-/stam-/grenprov (5/5 kandidat) lokalt; separat jämförelse verifierar att återställning av tall och legend ger exakt tidigare HTML. Ingen faktisk browserrendering eller användaracceptans ännu. Inga nya verkliga data, rättigheter, produktions- eller driftändringar.
