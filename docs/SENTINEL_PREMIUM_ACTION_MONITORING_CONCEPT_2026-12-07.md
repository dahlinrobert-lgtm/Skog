# Koncept: premiumfunktion för åtgärds- och förändringsbevakning

**Status:** Produktförslag / ej implementerat  
**Datum:** 2026-12-07  
**Omfattning:** Skogsspan / Skogskoll

## Sammanfattning

Utveckla på sikt en abonnemangs- och behörighetsstyrd analystjänst som följer skogliga åtgärdsområden över tid med hjälp av satellitbaserad förändringsanalys. Funktionen ska kunna ge betalande kunder en sammanhållen bild av planerade åtgärder, observerade förändringar, analysens säkerhet och historik.

Detta är ett produktförslag. Det innebär inte att någon kundfunktion, betalvägg, satellitpixelanalys, notifiering eller kommersiell användning är aktiverad eller godkänd.

## Möjliga användningsområden

1. **Planerade avverkningar** – prioritera anmälda områden för uppföljning och undersöka om förändring blir synlig efter den planerade åtgärden.
2. **Samrådsåtgärder** – följa relevanta geografiska områden som publiceras eller registreras av Skogsstyrelsen, med tydlig skillnad mellan samrådsärende och faktiskt genomförd åtgärd.
3. **Naturvårdsåtgärder** – följa relevanta områden kopplade till Länsstyrelsens beslut, planering eller registrerade insatser. Exakt datakälla och fältsemantik behöver inventeras separat.

Källorna ska vara utbytbara och varje åtgärdstyp ska bära källidentitet, källans ärende-/objekt-ID, geometri, giltighetstid, hämtningstid och proveniens.

## Föreslagen gemensam analysmodell

- **Åtgärdsregister:** normaliserad representation av åtgärdstyp, källa, geometri, status och tidsankare.
- **Observationslager:** oföränderliga satellit-/bildobservationer med acquisition time, tillgänglighetstid, sensor, produkt och kvalitets-/moln-/snömasker.
- **Analyslager:** versionsmärkta förändringsresultat kopplade till observationer, geometri, maskversion, metod och parametrar.
- **Händelselager:** upptäckt förändring, utebliven observerbarhet, manuell granskning och senare omklassificering.
- **Kund-/behörighetslager:** kontrollerar vilka kunder och abonnemang som får se analyser, historik, kartor och notifieringar.

Åtgärdens status och satellitens observerade förändring är två separata saker. En detektion får inte automatiskt tolkas som bevis för att den registrerade myndighetsåtgärden har genomförts eller att den orsakat förändringen.

## Möjligt premiuminnehåll

- Bevakning av utvalda polygoner och buffertzoner.
- Tidslinje med bildobservationer och upptäckta förändringar.
- Förändringskartor och sammanfattning av berörd areal.
- Förklarbar signal: vilka observationer, index/band, trösklar och kvalitetsfilter som bidrog.
- Säkerhets-/kvalitetsklass samt tydlig status när observationen är otillräcklig.
- Historik, export och e-post-/pushnotifieringar när dessa funktioner har verifierats och godkänts.

Abonnemang ska styra kundens åtkomst till tjänstens funktioner och härledda resultat, inte ändra eller dölja källornas ursprung eller rättighetsvillkor.

## Rättigheter och källvillkor

Teknisk åtkomst är inte liktydig med rätt att bearbeta, lagra, härleda kommersiella analyser eller visa resultat för kunder. Varje källa och produkt ska därför ha dokumenterad bedömning för:
- insamling och teknisk åtkomst,
- lagring och historik,
- intern bearbetning,
- kommersiell härledning,
- visning/delning till kund,
- attribution, begränsningar och eventuell retention.

Råa satellitbilder eller myndighetsdata ska inte erbjudas som fristående vidareförsäljning. Kundnyttan ska i första hand vara den egna analystjänsten, förutsatt att källvillkoren medger det. Detta är en produktprincip, inte ett påstående om att alla nuvarande källor redan medger kommersiell kundvisning.

## Kvalitets- och arkitekturprinciper

- Bevara originaldata, observationer och tidigare analysversioner append-only.
- En ofullständig körning eller saknad scen får aldrig skapa falska borttagningar eller slutsatsen oförändrad skog.
- Klassificera otillräcklig bildkvalitet/täckning som `insufficient_observation`.
- Första kompletta baslinjen får inte generera historiska larm.
- Skilj historisk kalibrering från framåtblickande operativ bevakning.
- Registrera både satellitens acquisition time och när observationen blev tillgänglig för analys.
- Versionsmärk algoritm, parametrar, geometri och kvalitetsmask.
- Redovisa osäkerhet, säsongsvariation, moln, snö, skugga, markfukt och källornas begränsningar.
- En planerad åtgärd är en prioriteringsgeometri, inte bevis på genomförande.

## Föreslagen etappindelning

1. Read-only inventera källornas metadata, geometrier, tidsfält och villkor.
2. Slutför Skogsstyrelsens ImageServer-kataloginventering och verifiera vad dess mosaikobjekt representerar.
3. Välj ett litet representativt referensurval och jämför Skogsstyrelsens förändringsfunktion med vår regelbaserade metod.
4. Mät detektionsfördröjning, precision, falsklarm och andel otillräckliga observationer.
5. Inventera samråds- och naturvårdskällor och bedöm deras geometri-/statussemantik och villkor.
6. Utforma gemensamt åtgärdsregister och analyskontrakt när datamodell och rättigheter är tillräckligt kända.
7. Genomför separat produkt-/kundbehörighetsdesign och kommersiell rättighetsgranskning.
8. Först därefter överväg begränsad kundpilot och notifieringar.

## Avgränsning i nuläget

Detta dokument godkänner inte rasterexport, pixelhämtning, modellträning, Azure-skrivning, schemaläggning, kundvisning, betalvägg eller produktionslarm. Dessa kräver separata tekniska, rättsliga och operativa beslut.
