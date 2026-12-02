# Skogssikt – AI Business & Growth Plan

**Dokumentdatum:** 2026-12-02  
**Status:** Strategisk plan och framtida backlogg – ingen sälj- eller marknadsföringsaktivitet är aktiverad.  
**Produktnamn:** Skogssikt. Skog är den bakomliggande dataplattformen.

## 1. Syfte

Förbereda en skalbar och kontrollerad funktion för marknadsvalidering, försäljning, marknadsföring och kundrelationer. Målet är att Skogssikt på sikt ska kunna hitta relevanta kunder och partners, förklara ett verifierat kundvärde, konvertera intresse till betalande kunder och behålla kunder genom faktisk nytta.

Detta är ett planeringsunderlag. Det innebär inte att produkten är lanseringsklar, att marknadsbudget är beslutad eller att externa kontakter får tas.

## 2. Utgångsläge och beroenden

Projektets aktuella produkt- och teknikplan gäller fortsatt. M1–M5 och den prioriterade drift-/säkerhetsbackloggen går före aktivering av tillväxtspåret.

Verifierade begränsningar vid dokumentdatum:
- Skogssikts kundytor och åtkomstmodell är inventerade, men flera centrala kundfunktioner är ännu inte aktiverade.
- Entitlement- och kund-API-underlaget är en design, inte en färdig implementation.
- Källstatusrapporten anger noll datakällor uttryckligen godkända för kundvisning.
- Teknisk åtkomst, kommersiell användning, historisk lagring, bearbetning, kundvisning och vidare distribution är separata bedömningar.
- Abonnemang, prisnivåer, betalningsintegration, supportorganisation och lanseringsdatum är inte fastställda.

Se [SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md](SKOGSSIKT_PRODUCT_SURFACE_INVENTORY.md), [SKOGSSIKT_ENTITLEMENT_API_DESIGN.md](SKOGSSIKT_ENTITLEMENT_API_DESIGN.md), [SKOGSSIKT_PRODUCT_ACCESS_MODEL.md](SKOGSSIKT_PRODUCT_ACCESS_MODEL.md), [SKOGSSIKT_SECURITY_REVIEW.md](SKOGSSIKT_SECURITY_REVIEW.md), [SKOGSKOLL_SOURCE_STATUS.md](SKOGSKOLL_SOURCE_STATUS.md) och [PRODUCT_RELEASE_ROADMAP.md](PRODUCT_RELEASE_ROADMAP.md).

## 3. Föreslagen funktionell organisation

En samordnande **AI Business Manager** kan senare koordinera fyra avgränsade agentroller. Roller är logiska ansvarsområden; de ska inte automatiskt bli fyra separata tekniska tjänster.

### 3.1 AI Business Manager
- Samordnar affärsmål, kvartals-/kampanjplan, backlogg och rapportering.
- Säkerställer att marknadsbudskap motsvarar verifierade produktfunktioner och rättigheter.
- Prioriterar arbete utifrån kundnytta, kostnad, evidens och produktberedskap.
- Eskalerar beslut om budget, prissättning, externa åtaganden och kundlöften till produktägaren.

### 3.2 Sales Agent
- Kartlägger kundsegment och bygger en prioriterad prospektlista från godkända och lagligt användbara källor.
- Tar fram kundprofiler, behovshypoteser, samtalsunderlag och individuella utkast till kontakt.
- Förvaltar en enkel pipeline: identifierad → kvalificerad → kontakt godkänd → kontaktad → dialog → pilot → betalande/förlorad.
- Sammanställer invändningar, köpsignaler och återkommande behov.
- Skickar inte meddelanden, skapar inte konton och lämnar inte erbjudanden utan uttryckligt mänskligt godkännande.

### 3.3 Marketing Agent
- Utvecklar positionering, budskap, tonalitet och innehållskalender.
- Förbereder webbtexter, guider, demonstrationer, SEO-underlag, nyhetsbrev och sociala inlägg.
- Föreslår kampanjer och kanalval med uppskattad kostnad och mätbar hypotes.
- Säkerställer att varje påstående om datatäckning, aktualitet, historik och funktion har verifierbart stöd.
- Publicerar eller köper inte annonser utan godkännande.

### 3.4 Customer Success Agent
- Förbereder onboarding, hjälpmaterial, FAQ och supportklassificering.
- Sammanställer feedback och identifierar friktion i kundresan.
- Föreslår förbättringar och riskindikatorer för kundbortfall.
- Får inte läsa kunders privata bevakningsdata utanför uttryckligt behörig och loggad process.

### 3.5 Business Analyst
- Följer tratt, konvertering, kundanskaffningskostnad, intäkt, retention och supportbelastning när tillräckligt underlag finns.
- Skiljer observerade värden från uppskattningar och hypoteser.
- Rapporterar datakvalitet, urvalsstorlek och mätperiod; små urval ska inte presenteras som säkra slutsatser.

## 4. Målgrupper och valideringsordning

Primär hypotes för första kundprodukten är privata skogsägare. Segment ska valideras genom intervjuer och pilot, inte antas vara bevisade.

Föreslagen ordning:
1. Privata skogsägare – primärt segment för kärnprodukten.
2. Skogsägarföreningar, rådgivare och skogliga förvaltare – möjliga distributions- eller partnerkanaler.
3. Professionella skogsaktörer och organisationer – separat behovs- och betalningsviljeanalys; inte automatiskt samma produkt eller pris.

Validera bland annat:
- Vilka beslut eller händelser kunden behöver upptäcka tidigare.
- Hur kunden bevakar skog och fastigheter i dag.
- Vilka fel, fördröjningar eller informationsluckor som kostar tid eller pengar.
- Vilken geografisk täckning och aktualitet som faktiskt krävs.
- Vilka funktioner kunden skulle betala för och vilken prismodell som är begriplig.

## 5. Genomförandefaser och grindar

### G0 – Förberedelse (nu, dokumentation)
- Fastställ roller, ansvar, arbetsflöde, kontrollpunkter och mätetal.
- Inventera befintliga verktyg och integrationsmöjligheter innan nya system väljs.
- Ingen extern prospektering, publicering eller annonsering.

### G1 – Marknadsvalidering (när produktägaren godkänner)
- Ta fram intervjuguide och segmenthypoteser.
- Genomför ett begränsat antal manuellt godkända kundintervjuer.
- Dokumentera behov, invändningar, alternativ och betalningsvilja.
- Skilj intresse från faktisk köpavsikt och betalningsvilja.

### G2 – Pilotförsäljning (efter produkt- och rättighetsgrind)
- Definiera pilotens exakta funktioner, geografiska omfattning, datakällor, begränsningar och supportnivå.
- Använd tydliga pilotvillkor och mätbara framgångskriterier.
- Ta inte betalt för eller utlova funktioner som inte är verifierade och godkända.

### G3 – Lanseringsförberedelse
- Fastställ positionering, webbplatsens erbjudande, pris, villkor, supportflöde och incidenthantering.
- Genomför juridisk granskning av marknadsföring, personuppgiftsbehandling, kontaktkanaler, cookies/spårning och kundvillkor.
- Förbered kampanjer och innehåll; publicering och annonsköp kräver godkännande.

### G4 – Kontrollerad lansering och tillväxt
- Starta i begränsad omfattning och följ konvertering, aktivering, retention, support och kundnytta.
- Skala först när mätetal och leveranskapacitet stöder det.
- Utvärdera partnerskap och betalda kanaler utifrån faktisk kundanskaffningskostnad.

## 6. Mätetal

Mätetal aktiveras först när det finns tillräckligt underlag.

**Marknad:** relevant trafik, organisk synlighet, innehållsengagemang, kvalificerade förfrågningar.  
**Försäljning:** kvalificerade prospekt, kontakt-till-dialog, dialog-till-pilot, pilot-till-betalande, säljcykel.  
**Ekonomi:** återkommande intäkt, genomsnittlig intäkt per kund, kundanskaffningskostnad, bruttomarginal och återbetalningstid.  
**Kundvärde:** aktivering, användning av kärnfunktioner, tid till första nytta, retention, uppsägningar, supportärenden och kundrapporterad nytta.

Varje rapport ska ange definition, period, urval och datakälla. Hitta inte på benchmarkvärden eller mål utan beslutad baslinje.

## 7. Styrning, säkerhet och integritet

- Människa godkänner all extern kontakt, publicering, annonsbudget, prissättning, avtal och kundlöften.
- Prospektdata får endast behandlas med dokumenterad rättslig grund, ändamålsbegränsning, dataminimering och lämplig lagringstid. Ingen okontrollerad scraping eller massutskick.
- Följ tillämpliga regler för dataskydd och marknadsföring; juridisk granskning krävs innan kontaktflöden eller kampanjer aktiveras.
- Kunduppgifter och CRM-data ska inte lagras i publika GitHub-filer eller bland källplattformens rådata. Hemligheter, tokens och personuppgifter får inte skrivas till repo eller loggar.
- Behörigheter ska vara rollbaserade och minsta möjliga. Kunddata ska hållas åtskilda från prospektdata och teknisk källdata.
- Marknadsföringsmaterial ska ha spårbar källa för produktpåståenden. Okända eller ej godkända datakällor får inte marknadsföras som kundfunktioner.
- Agenterna ska i första hand skapa utkast och analyser. Automatiska externa skrivningar kräver separat beslut, teknisk avgränsning, loggning och möjlighet att stoppa.

## 8. Tekniskt genomförande – principer

- Återanvänd befintlig projektledarstruktur och etablerade GitHub-regler; skapa inte en parallell projektledare.
- Börja med dokumenterade arbetsflöden och manuellt godkända utkast, inte ett autonomt säljsystem.
- Inventera befintliga CRM-, e-post-, webb- och analysverktyg innan integration eller leverantör väljs.
- Håll affärsdata separerad från källregister, snapshots, kundbevakningar och historik.
- Om ett CRM eller externt system behövs ska systemgräns, auktoritativ datakälla, personuppgiftsansvar, behörigheter, retention och export/avveckling beslutas före integration.
- Mät agenternas kvalitet: faktastöd, relevans, kostnad, mänsklig redigering och felaktiga påståenden.

## 9. Första konkreta leveranser

1. Godkänd plan och backloggpost för AI Business & Growth.
2. Produkt-/marknadspositionering baserad på verifierad v1.0-funktionalitet.
3. Kundintervjuguide och hypotesmatris.
4. Enkel pipeline- och CRM-kravbild efter verktygsinventering.
5. Första innehållsplan med faktagranskade ämnen.
6. Pilot- och lanseringschecklista med produkt-, rättighets-, säkerhets- och supportgrindar.

## 10. Definition of Ready för aktivering

Tillväxtspåret får gå från planering till extern aktivitet först efter uttryckligt beslut och när:
- ett avgränsat erbjudande och målsegment är fastställda;
- de utlovade kundfunktionerna är tekniskt verifierade;
- varje datakälla som exponeras har dokumenterad kommersiell och kundvisningsbedömning för exakt användning;
- kundvillkor, integritet, kontaktregler och supportansvar är granskade;
- mätning, kostnadsram och stoppkriterier är beslutade.

**Aktuell status:** planerad framtida förmåga. Ingen agent, CRM-integration, prospektering, extern kontakt, kampanj, annons eller kundlansering har aktiverats.
