# Länsstyrelsens webbdiarium – nytt metod- och dataskyddsbesked 2026-12-28

**Status: positivt villkorat metodbesked; faktisk automatiserad drift, personuppgiftsbehandling, permanent personanknuten historik och kundrelease fortfarande HOLD.**

## Underlag och avgränsning

Den 28 december 2026 inkom ett skriftligt svar från Länsstyrelsen i Norrbottens län, efter konsultation med länsstyrelsernas gemensamma funktion för informationssäkerhet och dataskydd. Ägaren visade den befintliga mejltråden och bad om bedömning samt dokumentation. Befintlig tråd lästes read-only; svaret är delvis vägledande, inte ett formellt generellt eller bindande beslut om Skogssikts behandling. Endast en saklig parafras dokumenteras. Originalet ligger kvar i ägarens privata mejl; inga namn, kontaktuppgifter, meddelande-ID, länkar till privat mejl eller originaltext publiceras.

Tidigare underlag: [D2.2e.1](LANSSTYRELSEN_DIARY_METHOD_EVIDENCE_D2_2E1_2026-12-28.md) och [7 december](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md). Det historiska negativa API-/exportbeskedet från 16 november står kvar; ingen ny exporttjänst eller historikleverans har bekräftats. Tidigare besked 7 december om öppet visade uppgifter, lokal jämförelse och kommersiellt återbruk kvarstår inom sin avgränsning. Det nya svaret förändrar metodunderlaget, inte nuvarande faktiska åtkomst eller fullständighet.

## Vad myndigheten har meddelat (parafras)

- Automatisk webbavläsning bedöms i princip möjlig med undantag; myndigheten inkluderar webbdiariet i resonemanget om offentligt visad information.
- Webbdiariet innehåller indirekta personuppgifter, framför allt diarienummer; behandling av personuppgifter kräver rättslig grund enligt GDPR.
- I övrigt är myndighetens allmänt informativa externa webbinnehåll normalt inte känsligt att vidareutnyttja; detta är en generell bedömning, inte en uttrycklig licens för alla diariefält eller dokument.
- Användning av heraldiskt vapen kräver generellt landshövdingens godkännande; kommersiell användning av myndighetens logotyp kräver godkännande. Tredjepartsbilder kan inte antas vara tillgängliga för vidareutnyttjande; avtals- och upphovsrättsvillkor behöver granskas separat.
- Vidareutnyttjaren behöver ta ansvar för skyldigheter, aktualitet och korrekt information, även när en applikation kan användas offline.

## Rättighets- och metodmatris (projektets tolkning)

| Dimension | Ny evidens/bedömning | Kvarstående grind |
|---|---|---|
| Webbskrapning | Positiv vägledning på principnivå | Ingen exakt godkänd anropsfrekvens, nationell omfattning, obevakad schemakörning, tillgänglighetsgaranti eller bypass |
| Maskinläsbar export/API | Historiskt negativt besked oförändrat | Ingen aktuell tjänst eller historisk leverans verifierad |
| Kommersiell användning | Tidigare avgränsat positivt besked, nytt allmänt stöd för vidareutnyttjande | Produkt-, fält- och behandlingsspecifik bedömning före kundrelease; ingen generell licens |
| Intern historik | Tidigare lokal bearbetning/jämförelse positivt beskriven | Permanent personanknuten lagring, ändamål, nödvändighet och gallring ej klarerade |
| Personuppgifter | Indirekta identifierare, inklusive diarienummer, uttryckligen uppmärksammade | Rättslig grund och dokumenterad bedömning per behandling; även insamling och privat lagring |
| Aktualitet | Eget ansvar för rätt och aktuell information, även offline | Separat verifierad observationstid, källa, scope, färskhet, gap och korrigering |
| Bilder, handlingar, vapen, logotyper | Särskilda villkor och möjliga tredjepartsrättigheter | Uteslut som standard ur planerad kundprodukt; separat granskning/godkännande |
| Drift och release | Ingen ny driftsättning eller godkänd kundvisning | Befintliga HOLD-grindar och separat ägarbeslut kvarstår |

## Föreslagen fältpolicy – ej rättsligt eller tekniskt godkänd

| Fältkategori | Intern behandling | Kundprojektion |
|---|---|---|
| Ärendekategori, registreringsdatum, kommun/län, status | Endast nödvändiga granskade fält, kontrollera kombinationsrisk | Minimerad, efter rättighets- och kvalitetsgranskning |
| Diarienummer och ärende-ID | Indirekt identifierare när kopplingsbar till fysisk person; bedöm faktisk nödvändighet, åtkomst och retention | Separat beslut; inte standard |
| Rå rubrik, postort/ledtrådar, fri text och detaljer | Kan innehålla direkta eller indirekta personuppgifter; minimera före persistens där möjligt | Ingen rå standardexport; granskad härledd kategori/position |
| Personnamn, personnummer, privata kontaktuppgifter | Undvik som standard; ingen generell insamling | Uteslut som standard |
| Position/geometri | Separat källrättighet, referens/åtgärdsplats och integritetsbedömning | Endast kvalitets- och integritetsgranskad, kvalificerad visning |
| Handlingsinnehåll, bilagor, bilder | Ingen utökad insamling i detta steg | Separat prövning, inte standard |

Pseudonymisering kan minska exponeringen men innebär inte att identifierbara data blir anonyma. Privat lagring är inte i sig laglig grund. Utred rättslig grund per ändamål, inklusive eventuell intresseavvägning (berättigat intresse, nödvändighet, balans mot registrerades rättigheter), lagringstid/gallring, rättelse/radering, transparens och eventuell konsekvensbedömning innan behandling tas i drift. Offentligt tillgängliga uppgifter är inte automatiskt fria från GDPR. Se [IMY om intresseavvägning](https://www.imy.se/verksamhet/dataskydd/det-har-galler-enligt-gdpr/rattslig-grund/intresseavvagning/), [IMY om uppgifts- och lagringsminimering](https://www.imy.se/verksamhet/dataskydd/innovationsportalen/ar-det-ni-tankt-gora-ar-forenligt-med-gdpr/steg-3/) och [Digg om skydd av personuppgifter vid vidareutnyttjande](https://www.digg.se/kunskap-och-stod/oppna-och-delade-data/vagledning-om-oppna-datalagen/krav-vid-tillgangliggorande-av-data-for-vidareutnyttjande/krav-pa-sakerhet-och-skydd-av-personuppgifter) (kontrollerade i föregående bedömning samma dag). Ingen färdig juridisk bedömning eller vald rättslig grund.

## Fortsatt utveckling i befintlig arkitektur

1. Dokumentera fältvis ändamål/rättslig grund, integritetsrisk, åtkomst, retention, rättigheter och kundprojektion; identifiera fält som kan utelämnas redan vid insamling. Historikprincipen ska inte förväxlas med obegränsad retention av personuppgifter.
2. Avgränsa exakt återkommande metod, scope och belastningsbudget. Vid behov separat ägargodkänd kort metodfråga i befintlig tråd om acceptabel anropsfrekvens/obevakad drift; upprepa inte tidigare API-/exportfrågor. Inget mejl skickas nu.
3. Fortsätt D2.2f.5: syntetisk producent–konsument-adapter och kanonisk paritet, gemensam acquisition/consumer-policy, oberoende aktuell kontext, unknown/zero/coverage samt andra neutrala syntetiska källidentiteten. #2606 verifierat mergad. Ingen produktionskoppling. Bevara observationstid skild från byggtid, scope och aktualitetsstatus; aldrig falska borttagningar eller baslinjelarm.
4. D2.2e.5 aktivering och triggerisolering fortsatt HOLD enligt tidigare beslut: huvudgrenens inställningar, härledd väg, ny preflight och separat godkännande. Ingen automatisk fortsättning eller ändring av befintlig konfiguration genom detta besked.
5. D2.5b1/P1c och G3/G4 fortsatt separata; faktiska data, geokodningskvalitet, privat AIV/custody och kundrelease kräver respektive verifiering och godkännande. Life2Taiga hålls separat och fortsatt pausat.

**Projektbedömning:** stärkta skäl att fortsätta diariernas V1-kvalificering, inte ändrad roadmapprioritet eller produktions-/licensstatus. Befintlig källregisterstatus villkorad. Ingen kod, källdata, data-PR, trigger, schema, lagringspolicy eller kundvy ändras här. Inga nya myndighetsanrop, kontakter eller kostnader.

## Publiceringskontroll

Bas main `1d1b9ce20ac576b9c4fd2386ac6709ff1be94ffc`; tre centrala dokument och tidigare metodevidens lästa, #2606 terminal. Observerad öppen PR-census 24 PR:er: 14 utan målfilöverlapp inklusive #2607, tio äldre med central dokumentöverlapp (inklusive statusrapport #858) kvar för separat review/rebase; ingen ny målfilöverlapp observerad. Census är inte en global reservation. Äldre PR:er, särskilt #1072 och data-PR #466/#947/#949/#1073, lämnas orörda. Endast ett nytt beslutsunderlag och additiva centrala hänvisningar avsedda. Ingen auto-merge.

**Ny preflight:** #2607 verifierad mergad till main `35b7e2a021df27b1972087af64ce9db3712d7d79`; jämförelsen mot ursprunglig bas omfattar fem separata infrastruktur-/testfiler (ingen målfilöverlapp). Alla tre centrala main-dokument återlästes och matchade exakt ursprungliga blob-innehåll; samtliga tidigare texter bevarade. 23 observerade öppna PR:er kvar; tidigare öppna uppdateringstider oförändrade i sökresultatet. Grenen innehåller endast fyra dokumentationsfiler, inga kodändringar eller nya källanrop. Granskning och ny preflight före merge.
