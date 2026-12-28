# Skogssikt P0 – gemensam fältvis integritetsmodell (2026-12-28)

**Status: dokumentär granskningskandidat, alla nya behandlings-/releasegrindar HOLD.** Ägarens riktning efter [#2609](https://github.com/dahlinrobert-lgtm/Skog/pull/2609): gemensam modell för flera datakällor, inte en diariefunktion med egen dataskyddsarkitektur. Bas main `586e0512b99083b2b91dd9a320014de4c4137549`. Inga nya källanrop, mejlkontakter, verkliga poster, privat data, lagring, migration, kod eller workflows.

## 1. Återanvändning i befintlig arkitektur

- [Källregistret](../data-platform/config/sources.yml) förblir produkt- och källnivåns screening; rättigheter, metod och ändamål utvärderas separat. Ingen ny registerkälla eller ändrad status/roadmap.
- [Befintlig rättighetsmatris](rights-and-restrictions-matrix.md) förblir övergripande rättighetspolicy. P0 kompletterar med fält- och behandlingsnivå, inte ny konkurrerande policy.
- [P1b-register](LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json) förblir fältidentitets-/kvalitetsunderlag. [Nya dokumentära P0-profilen](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json) refererar exakt Git-blob och vy/fältsökväg, bevarar tidigare lane, tillför föreslagen granskningskategori. Ingen effektiv åtkomstpolicy eller runtime-validerare ännu.
- [#2609-beskedet](LANSSTYRELSEN_DIARY_METHOD_CLARIFICATION_2026-12-28.md) styr evidens (webbskrapning principiellt positivt med undantag; inte frekvens/obevakad drift/rättslig grund). Separat aktuell käll- och metodgrind kvar.

## 2. Gemensam granskningsnyckel

Exakt källa + produkt/version + vy + fältsökväg + ändamåls-ID + behandlingsoperation + mottagare/yta. Ett godkänt ändamål för intern analys får inte automatiskt ge samma rätt till kundvisning, export, logg, backup eller AI-inmatning. P0 uttrycker endast kandidatgrupper, inte ett fullständigt behandlingsregister eller godkänd personuppgiftsbehandling. För varje berörd användning ska följande granskas:

| Granskning | Beslut eller underlag som krävs |
|---|---|
| Ansvar och ändamål | Personuppgiftsansvarig/biträden, specificerat syfte, nödvändighet och alternativ |
| Identifierbarhet | Direkt/indirekt identifiering, fri text, länkar, geometri, små grupper, samkörning med andra register |
| Rättslig grund | Dokumentera rättslig grund per behandling när GDPR är tillämplig eller motivera varför data inte är personuppgifter för exakt användning; kontrollera särskilda kategorier/lagöverträdelser |
| Källa och rättigheter | Exakt produkt, metod, licens, avtals-/sekretessgränser och mottagare |
| Lagring och livscykel | Motiverad tid, startpunkt och översyn, gallrings-/rättelseväg, index, härledningar, cache, backup och restore |
| Offentlighet och säkerhet | Transparens, hantering av registrerades rättigheter, åtkomst, loggminimering, export/AI och skydd för känsliga platser |
| Konsekvens och beslut | Bedöm behov av konsekvensbedömning; dokumenterad granskning, version och behörigt godkännande före realdata/release |

Rättslig grund och retention är **null/inte valda** i P0; en kandidatkategori är inte bedömning att GDPR är eller inte är tillämplig. Intresseavvägning är ett alternativ att utreda där tillämpligt, inte ett förhandsval eller en automatisk följd av kommersiellt intresse. Officiellt stöd kontrollerat 28 dec: [IMY om uppgifts- och lagringsminimering](https://www.imy.se/verksamhet/dataskydd/innovationsportalen/ar-det-ni-tankt-gora-ar-forenligt-med-gdpr/steg-3/), [IMY om intresseavvägning](https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/rattslig-grund/intresseavvagning/), [GDPR fulltext hos IMY](https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/introduktion-till-gdpr/dataskyddsforordningen-i-fulltext/), särskilt art. 5, 6, 9–10, 12–22, 30, 32, 35 för vidare granskning. Ingen juridisk slutsats om den specifika behandlingen.

## 3. Gemensamma riskklasser och tillämpning på exakt P1b-diarieomfattning

Fältförekomster, inte unika källkolumner eller uppmätt innehåll. 21 state + 13 snapshot + 17 detalj = 51. Life2Taigas 22 fält lämnas i P1b, separat pausad. Följande kategorier är avsiktligt försiktiga projektförslag.

| Kandidatklass | Antal | Föreslagen hantering |
|---|---:|---|
| Kopplingsbar identitet | 10 | Enbart restriktiv intern identitetsavstämning om nödvändig; även hash kan vara kopplingsbar |
| Avgränsad kontext | 20 | Minimerade scope-/observation-/statusfält; samkörningsrisk, inte anonymitetsintyg |
| Restriktiv detaljkontext | 7 | Separat detaljprövning, ingen standardinsamling/projektion |
| Fri text | 4 | Uteslut som standard; separat nödvändighets- och minimeringsprövning före en härledning |
| Direkt identifierande kandidat | 3 | Uteslut som standard |
| Ogenomskinlig behållare/URL | 6 | Ingen hel objektdump, okända nästlade fält eller identifierande URL som standard |
| Geografisk kopplingsrisk | 1 | Ingen kundprojektion eller platsinferens från postort |

Fältklasser överstyr aldrig tidigare P1b-lane i liberal riktning. Kundkandidat kan endast vara en separat godkänd **härledd** P1b-kundprojektion; rå titel, diarienummer, nycklar, länkar, råkolumner eller detaljfälten är inte kundgodkända. Alla 51 har explicit no customer raw, okänd population, oavgjord grund/tid, fyra effektiva behörighetsflaggor false. Kandidaten godkänner varken hämtning av rå payload eller lagring av överflödiga fält för senare filtrering. Om källmetoden ofrånkomligen levererar ett större payload måste metod-/nödvändighets-/transport-/minimeringsfrågan behandlas före verkligt anrop, inte efter persistens.

## 4. Återanvändning utanför diariet

| Produkt (exakt registry-ID) | Dokumentär exempelgrupp | Samma granskningsmodell / separat beslut |
|---|---|---|
| lansstyrelsen.public_diary | Diarienummer, rå rubrik, postort, handlingsmetadata | 51 exakta P1b-förekomster, skrapningsvillkor och rättslig grund oavgjorda |
| skogsstyrelsen.harvest_notifications | Ärendebeteckning/OBJECTID, geometri, datum/status/typ/area/län/kommun | Exempel från befintlig dokumenterad fältlista; CC0-bedömning kvar, samkörningsrisk separat; inte komplett schema eller ändring av befintligt godkännande |
| lantmateriet.fastighetsindelning_nedladdning_vector | Fastighetsbeteckning/ID, geometri, ägar-/kontaktuppgift om sådan finns | Exempelgrupper, inte påstående om faktisk kolumnförekomst; tidigare exakta beslutade ändamål och CC BY-villkor kvar, ingen överföring till Direkt/OAPIF, ingen ny retention eller råexport |

Inget verkligt fältinnehåll från någon källa har lästs. Modellen får senare tillämpas på NVR/Älgdata och andra produkter först efter deras egna dokumenterade schema-/evidensbindning. En risk i ett fält blockerar den berörda användningen, inte automatiskt en separerbar produkt eller redan godkänd annan behandling. Gemensamma policykomponenter får aldrig ärva tillstånd mellan produkter.

## 5. Säker livscykel och kundresa

1. **Före insamling:** fastställ minsta tillåtna payload, bind exakt metod och behörigt scope; okända fält/användningar HOLD. Inga nya körningar.
2. **Vid bearbetning:** föreslagen isolerad rå/normaliserad/deriverad lane. Inga personanknutna råfält i publika repo, loggar, AI-inbox eller kundcache. Käll- och policyversion binds separat från observation/byggtid.
3. **Vid lagring:** minimering och motiverad retention per behov; skilj bevarande av tillåtna källoriginal och historik från obegränsad personanknuten lagring. Riv inte befintliga bevis eller data automatiskt när ett ärende försvinner ur en ofullständig observation. Integritetsmotiverad gallring/rättelse är separat behörig process, inte källbortfall; hantera index, cache, backuper, återläsning och härledningar innan godkännande. Ingen radering eller WORM-ändring här.
4. **Vid kundvisning:** endast separat granskat derivat, aktuell rättighets-/färskhets-/scopebevisning; ingen fallback till rå payload eller tidigare obehörig vy. Kunden behöver inte se personidentifierande ID för att se en kvalificerad naturhändelse.
5. **Vid kombination:** bedöm återidentifieringsrisk för exakt join/område/tid/produkt och mottagare, även vid aggregering eller pseudonymisering; inga universella anonymitetströsklar påstås.

## 6. Kontroll och nästa steg

P0 JSON är en dokumentär kandidat, maskinläsbar men inte en produktionspolicy. Exakt överensstämmelse mot P1b:s 51 vy/fält/lane-tupler kontrollerad i lokal JS-minnesvalidering, 13/13 strukturkontroller (en positiv, tolv negativa mutationer: saknad/dublett, ändrad lane/fältnamn/riskklass/ändamål, påhittad grund/retention, kund-/global behörighet, rå kundrelease och falsk verklig dataläsning). Ingen versionerad runtime-validator/testkod, ingen hosted CI-, juridik- eller säkerhetsgaranti. Fixture innehåller fältnamn och klassning, inga faktiska poster.

**P0.1 nästa:** isolerad syntetisk gemensam inspektor och negativa tester (exakt policyversion, nycklar/riskklass, ofullständigt ändamål, kombinationsrisk, fältminimering, retention/correction- och log/backup-/restore-grindar, opak payload, auktoritetseskalering, källprofilförväxling), ingen runtime-koppling eller verkliga data. Därefter fullständig behandling-/rättighetsbedömning och separat ägargodkännande för varje verklig behandling. Parallell befintlig D2.2f.6 enligt dokumenterad D2.2f.5: inert host suppression/async/accessibility fixture, inte live. D2.2e.5 aktivering och actual collection, P1c, D2.5b1, G3/G4, privat AIV/custody och kundrelease kvar HOLD. Life2Taiga separat pausat.

Publiceringspreflight: 24 observerade öppna PR-filuppsättningar, inga överlapp med P0:s tre dokument. #2610 ändrar AI_HANDOVER.md och är öppen vid kontroll; central hänvisning behöver kompletteras när den är terminal och ny preflight är klar, utan att förlora andra ändringar. Äldre central-dokument-PR:er lämnas orörda. Inga source/data statusändringar eller auto-merge.

**Förnyad preflight:** #2610 verifierad mergad vid main `dd5fe409a875b96ee4927407cdcd09790355d8e1`. Sju ändrade filer, därav central AI_HANDOVER, men inga P0-målfiler eller käll-/fältregisterpins. Tre centrala dokument samt rättighetsmatris återlästa; rättighetsmatrisen och source/data overview oförändrade, senaste handover ej ersatt. #2611 (D2.2f.6 syntetiskt hostprov) är ny öppen PR med överlapp endast i AI_HANDOVER; central P0-hänvisning fortsatt uppskjuten till terminal PR och ny preflight. Ingen annan observerad öppen PR uppdaterad. Alla tre P0-filer återlästa med exakt innehållsparitet; inga borttagna rader. Granskning före merge; inga nya rättigheter.
