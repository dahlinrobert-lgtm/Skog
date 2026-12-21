# Länsstyrelsens webbdiarium – dokumenterat besked om användning och åtkomst

**Besked:** 2026-12-07. **Dokumentgranskning:** 2026-12-21, main `d6410373696b286ea5a57f2dd628914a88f48177`.  
**Status:** historiskt myndighetsbesked, verifierat mot mottaget originalmejl vid dokumentgranskningen. Inte ett nytt tillstånd eller en juridisk releasebedömning.  
**Proveniens:** [historisk PR #1072](https://github.com/dahlinrobert-lgtm/Skog/pull/1072), head `e10b3fca5b02324b816d2bde4b39b6970e5277a1`; Länsstyrelsens svar med ämne "Svar på frågor om webbdiariet", 7 december 2026. Originalet bevaras i ägarens e-post. Här återges endast en saklig sammanfattning; inga kontaktuppgifter, meddelande-ID:n, mejlhuvuden eller råmeddelanden publiceras.

## Vad svaret gäller

Ägarens fråga avsåg en begränsad, manuellt initierad diagnostik genom webbdiariets publika gränssnitt: några fördefinierade sökfraser, län och datumintervall, endast offentligt visade uppgifter, inga bilagor eller interna API:er, inget kringgående eller källskrivning. Svaret gäller [webbdiariet](https://diarium.lansstyrelsen.se/default.aspx), inte samtliga Länsstyrelsens produkter eller handlingar.

Myndigheten framhåller att tjänsten ska vara stabil och tillgänglig för allmänheten. Svaret beskriver följande:

| Fråga | Innehåll i beskedet | Avgränsning |
|---|---|---|
| Offentliga uppgifter | Uppgifterna som visas i webbdiariet är offentliga. | Inte ett besked om samtliga handlingar och bilagor. |
| Sökning och läsning | Normalt mänskligt nyttjande via ordinarie gränssnitt, utan störning av tillgänglighet eller prestanda. Stor återhållsamhet. | Ingen fast frekvens, samtidighetsbudget eller automatiseringsgräns anges. |
| Lagring och bearbetning | Inget hinder anges mot lokal sparning och bearbetning för jämförelser över tid. | Avser offentligt publicerade uppgifter. |
| Vidareutnyttjande | Inga särskilda avtalsvillkor anges för vidareutnyttjande, även kommersiellt, av de öppet publicerade uppgifterna. | Inte ett generellt avgörande om personuppgifter, tredjemansrättigheter, dokument eller kundrelease. |
| Driftsäkerhet | Automatisering, skrapning och belastande upprepade anrop riskerar störningar och tekniska skydd. | Inget godkännande av återkommande maskinell hämtning eller numeriska trösklar. |
| Tjänstenivå | Webbdiariet är ett offentligt sökgränssnitt, inte en garanterad kommersiell datakälla med SLA. | Ingen garanti om kompletthet, sökbar period, tillgänglighet eller uppdateringstakt. |

## Separata projektgrindar

Detta historiska besked är relevant evidens för lokal historik och kommersiell vidareanvändning inom angivet scope. Det ersätter inte separat projektbedömning av teknisk åtkomst, fullständighet, personuppgiftsbehandling, dataminimering, presentation, kundvisning eller specifika handlingar. Det ska inte läsas som att en manuellt initierad browser-automation automatiskt motsvarar normalt mänskligt användande.

- Ingen uppskalning, ny schemaläggning eller återkommande livehämtning godkänns genom dokumentet.
- Befintliga workflows och historiska observationer är inte rättighets- eller fullständighetsbevis i sig.
- Bevara tidigare observationer och provenance append-only; utebliven träff är inte bevis på att ett ärende avlägsnats eller avslutats.
- Utred lämpligt maskinläsbart uttag eller uttryckligen accepterad åtkomstmetod före ny planerad obevakad insamling. En eventuell kontakt med myndigheten eller schemaändring kräver separat ägarbeslut.

Se [föreslagen insamlingspolicy](LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md), [källstatus](SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](SKOGSKOLL_DATA_OVERVIEW.md) och [riskregister R-01/R-05](PROJECT_RISK_REGISTER.md). Dessa dokument har inte ändrats här. Äldre #1072 hålls öppen tills denna ersättningskandidat har granskats och mergats; separat beslut om stängning. Ingen extern kontakt, livehämtning, kundpublicering eller ändring av kod/workflow genom dokumentet.
