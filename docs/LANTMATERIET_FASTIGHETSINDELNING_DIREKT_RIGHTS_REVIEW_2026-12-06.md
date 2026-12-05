# Rättighets- och åtkomstgranskning: Fastighetsindelning Direkt (OAPIF)

**Granskningsdatum:** 2026-12-06  
**Produkt:** Lantmäteriet Fastighetsindelning Direkt  
**Teknik:** OGC API-Features  
**Status:** Gul för OAPIF – inget separat OAPIF-beslut eller verifierad OAPIF-API-behörighet finns. Ett separat bifall för Fastighetsindelning Nedladdning, vektor (LM2026/171968, 2026-12-04) har däremot nu verifierats från användarens order-/beslutsuppgifter och får inte blandas ihop med OAPIF.

## Separat beslut 2026-12-04: Nedladdning, vektor (inte OAPIF)

Lantmäteriet har bifallit ansökan LM2026/171968 för **Fastighetsindelning Nedladdning, vektor**, FRL 2 § 4 p. Ansökan anger Skogskolls kommersiella kart-/analystjänst, kombination med skogliga geodata samt Microsoft Azure Blob Storage (StorageV2), Sweden Central, LRS inom EU/EES. Detta beslut ger inte OAPIF-behörighet. Villkoren LM2025/009269 v1.1 omfattar bland annat CC BY 4.0-attribution, begränsning till godkänt ändamål, dataminimering och EU/EES-lagring. För amerikanskt ägda molntjänster kräver villkoren även giltigt adekvansbeslut och leverantörstäckning i EU-U.S. Data Privacy Framework. Kontrollerat 2026-12-06: den officiella DPF-listan anger Microsoft Corporation som Active för EU-U.S. DPF och omfattar HR- och icke-HR-data; Microsoft anger att amerikanska dotterbolag med Microsoft-varumärket omfattas. Matcha ändå Azure-avtalsparten och relevanta underbiträden mot avtalet och Microsofts aktuella dokumentation. Se handover och rättighetsmatris för fullständig dokumentation av bifallet.

## 1. Sammanfattning

Fastighetsindelning Direkt (OGC API-Features) är en separat produkt och åtkomstväg från Fastighetsindelning Nedladdning, vektor. Beslut LM2026/171968 gäller endast den senare och får inte användas som tillstånd för OAPIF.

Två relevanta underlag har verifierats:

1. Geodatasupportens mejlsvar 2026-10-30 på Skogskolls uttryckliga frågor om kommersiell användning.
2. Lantmäteriets avgiftsdokument 2026, version 2.32, daterat 2026-10-20, sidan 24.

Slutsats: det är inte ett avslag eller ett generellt förbud. Lantmäteriet har uppgett att kommersiell användning inte är utesluten, men att en formell ändamålsprövning krävs. Lagring/bearbetning, kundvillkor och extern molnlagring måste prövas särskilt. Ingen integration ska aktiveras innan beslut och behörighet finns.

## 2. Skriftligt svar från Geodatasupport 2026-10-30

E-posttråd: ämne `Sv: SOM/ fråga /*SOM261030104015*/`. Frågan skickades 2026-10-25 och gällde en planerad kommersiell abonnemangstjänst för skogsägare som använder fastighetsgeometrier som bevakningsområden och kombinerar dem med egna analyser.

Geodatasupportens svar:

| Fråga | Svar i mejlet | Konsekvens |
|---|---|---|
| Kommersiell abonnemangstjänst | Inte omöjligt; slutligt besked först efter formell ansökan/ändamålsprövning | Kommersiellt upplägg måste beskrivas i ansökan |
| Kommersiell kundkategori | Bedömningen var kommersiell slutanvändare | Ange korrekt användningskategori i Geotorget |
| Spara geometri som bevakningsområde | Prövas när ansökan kommit in | Begär uttryckligt besked om lagring och användarens bevakningsområde |
| Bearbeta/konvertera och kombinera data | Prövas när ansökan kommit in | Beskriv GeoJSON/WGS84, transformation och analyskombination |
| Extern molnleverantör | Ja, särskilt beslut krävs | Begär uttryckligt beslut för leverantör, region och behandling |
| Avgifter | Fastighetsindelning Direkt är avgiftsfri; inga andra avgifter för produkten enligt supportsvaret | Bekräfta aktuell prisbild i beställningen; skilj produkten från andra avgiftsbelagda API:er |
| Attribution, kundvillkor och export | Prövas när ansökan kommit in | Begär uttryckliga villkor för attribution, kundvisning och export |

Detta är ett preliminärt skriftligt svar om ansökningsvägen, inte ett slutligt beslut som godkänner den planerade tjänsten.

## 3. Officiell produkt- och avgiftsinformation

Lantmäteriets *Avgifter och leveransinformation för geodata, år 2026*, version 2.32, daterad 2026-10-20, anger på sidan 24:

- Produkt: Fastighetsindelning Direkt.
- Innehåll: tjänst som ger tillgång till fastighetsindelning.
- Licensavgift: 0 kr.
- Koordinatsystem: SWEREF 99 TM (EPSG:3006).
- Leveransformat: OGC API-Features.
- Övrigt: juridisk prövning enligt fastighetsregisterlagen och GDPR; särskilda användningsvillkor måste godkännas.

Officiell källa: https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/avgifter_och_leveransinformation_for_geodata.pdf

Lantmäteriets allmänna information om tillhandahållandet förklarar att ÖDL inte i sig ger rätt att få tillgång till fastighetsregisterinformation och att FRL/GDPR kan kräva ändamålsprövning.  
Källa: https://www2.lantmateriet.se/sv/geotorget-produktstod/om-tillhandahallandet/

## 4. Viktig produktavgränsning

Förväxla inte dessa två produkter:

| Produkt | Teknik/format | Prisuppgift i 2026 års avgiftsdokument |
|---|---|---|
| **Fastighetsindelning Direkt** | OGC API-Features, EPSG:3006 | Licensavgift 0 kr; juridisk prövning och särskilda villkor |
| **Fastighet och samfällighet Direkt** inom Fastighetsinformation Direkt | Lantmäteriets separata REST-API | Transaktionsavgifter enligt prislistan, bland annat för sökning med geometri och hämtning |

Den andra produkten är inte en alternativ benämning på OAPIF-produkten. Produktval och behörighet måste matcha exakt den tjänst som ska användas.

## 5. Beslut LM2026/171968 får inte återanvändas

Beslut LM2026/171968 från 2026-12-04 gäller **Fastighetsindelning Nedladdning, vektor** och den ansökan som avser den produkten. Det omfattar inte automatiskt Fastighetsindelning Direkt/OAPIF. Bifallet omfattar den beskrivna kommersiella tjänsten och det i ansökan angivna Azure-upplägget, under användningsvillkoren LM2025/009269 v1.1.

Det befintliga beslutet för nedladdningsprodukten får därför inte användas som bevis för:
- OAPIF-behörighet eller API-nyckel.
- kommersiell OAPIF-kundvisning.
- lagring av OAPIF-geometrier i Skogsspan.
- extern molnlagring av OAPIF-data.
- historik/retention, export eller vidare distribution av OAPIF-data.

## 6. Teknisk åtkomst – ännu inte verifierad

Följande är inte verifierat i denna granskning:
- att organisationen har beställt exakt produkten Fastighetsindelning Direkt.
- att ett systemkonto har rätt behörighet i PROD respektive VER.
- aktuell autentiseringsmetod och API-nyckelhantering för just denna produkt.
- att dokumenterad API-bas `https://api.lantmateriet.se/ogc-features/v1/fastighetsindelning` fortfarande är aktuell.
- collections, queryables, sökfält, pagination, maxgränser och CRS-negotiation för den behöriga produktversionen.
- faktisk svarspayload och semantik för registerenhetsidentifiering.

API-basen finns i den befintliga integrationsanteckningen men ska verifieras mot aktuell produktdokumentation efter att behörighet har beviljats. Inga autentiserade eller skyddade anrop har gjorts. Inga nycklar har hanterats.

Lantmäteriets konto-/behörighetsguide skiljer organisationskonto (beställning) från systemkonto (API-anrop) och anger att systemkonton har egna produktbehörigheter.  
Källa: https://www.lantmateriet.se/sv/geotorget-produktstod/guider/konton-och-behorigheter/

## 7. Vad den formella ansökan behöver omfatta

Ansökan bör uttryckligen beskriva hela det avsedda flödet, inte bara teknisk åtkomst:

1. **Ändamål och kundgrupp:** kommersiell abonnemangstjänst för privata skogsägare, med registrerade användare.
2. **Sökning:** användaren anger kommun och fastighetsbeteckning; tjänsten identifierar kandidat/registerenhet.
3. **Geometri:** hämta samtliga relevanta fastighetsområdesdelar och visa dem som kartunderlag.
4. **Bevakningsområde:** användaren väljer och bekräftar geometri; ange om den sparas som användarens bevakningsområde i tjänstens databas.
5. **Bearbetning:** CRS-transformation EPSG:3006 till EPSG:4326, GeoJSON/GeoJSON-liknande format, eventuell geometrihantering och koppling till egna analysresultat.
6. **Kombination:** överlagring mot avverkningsanmälningar, utförda avverkningar och andra skogliga källor.
7. **Moln:** namnge molnleverantör, tjänst, region, redundans/backup, underbiträden och åtkomstmodell. Begär särskilt beslut för extern molnlagring/-behandling.
8. **Retention/historik:** aktiv geometri, versionsjämförelser, säkerhetskopior, gallringsintervall och vad som händer när användaren tar bort en bevakning.
9. **Kundvisning/export:** vad kunden får se, om geometri kan exporteras, om den kan delas eller laddas ned och vilka begränsningar som ska gälla.
10. **Attribution:** exakt källhänvisning, ©-text och uppgift om bearbetning som Lantmäteriet kräver.

Begär att Lantmäteriet besvarar varje punkt och bekräftar om separat avtal eller särskilda villkor krävs utöver produktbehörigheten.

## 8. Grindar före implementation

| Grind | Status | Krav för att gå vidare |
|---|---|---|
| Produkt och format identifierade | Verifierad | Fastighetsindelning Direkt, OGC API-Features |
| Listpris | Verifierad i avgiftsdokument 2026 | 0 kr licensavgift; verifiera vid beställning |
| Kommersiell användning | Preliminärt möjlig, ej godkänd | Formellt beslut efter ändamålsprövning |
| Lagring av geometri | Ej prövad | Uttryckligt besked |
| Bearbetning/kombination | Ej prövad | Uttryckligt besked |
| Extern molnlagring | Särskilt beslut krävs enligt supportsvaret | Beslut för leverantör och region |
| Kundvillkor/export/attribution | Ej prövat | Skriftliga villkor |
| API-behörighet/systemkonto | Ej verifierad | Beställd produktbehörighet och testkonto |
| Teknisk OGC-konformitet | Ej verifierad | Läsning av capabilities/collections/queryables och testanrop efter behörighet |

## 9. Nästa konkreta steg

Förbered och skicka en formell ansökan för **Fastighetsindelning Direkt (OGC API-Features)** som beskriver punkterna i avsnitt 7. Bifoga/ange den tidigare korrespondensen SOM261030104015 och be om tydligt besked om lagring, bearbetning, moln och kundvisning.

Tills beslut och API-behörighet finns:
- ingen OAPIF-anslutning i kundbackend.
- inga API-nycklar i klienten.
- ingen OAPIF-import eller Azure-/Supabase-skrivning.
- ingen kundvisning eller export av OAPIF-data.

Den befintliga read-only GeoPackage-resolvern är fortsatt en separat teknisk prototyp och ska inte beskrivas som OAPIF-integration.
