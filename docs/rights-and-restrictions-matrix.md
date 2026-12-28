## 2026-12-28 – Gemensam fältvis dataskyddskvalificering (P0)

[Gemensam fältmodell](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_20261228.md) och [maskinläsbar kandidat](SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json) kompletterar befintlig käll-/rättighetsmatris med användningsspecifik granskning per källa/produkt/vy/fält/ändamål/operation/mottagare. Exakt 51 P1b-diariefält klassade dokumentärt, separata exempelprofiler för avverkningsanmälningar och Fastighetsindelning Nedladdning (inte faktiska schemagranskningar eller överförda tillstånd). Rättslig grund och retention ej valda; alla nya behandlings- och kundflaggor false. Befintliga produktvillkor och redan godkända avgränsade behandlingar oförändrade. Nästa isolerad syntetisk inspektor P0.1; ingen behandling, drift, arkiv- eller kundändring här.

## 2026-12-12 – Skogsstyrelsens avverkningsanmälningar: produktspecifik CC0-granskning och Azure-grind

Den officiella sidan [Villkor för nyttjande av Skogsstyrelsens geodata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/) kontrollerades 2026-12-12. Den anger att villkoren gäller geodata producerade av Skogsstyrelsen och att geodata, om inget annat anges, är öppna data under CC0 1.0 Universal. Sidan var senast uppdaterad 2026-12-10.

Den exakta produkten är **Yttre gränser för avverkningsanmälda områden** (produktbeskrivning daterad 2025-03-26). Produktbeskrivningen anger distribution via nedladdning för eget GIS och REST för maskin-maskin-integration. Den beskriver urvalet som anmälningar yngre än fem år och inte avverkade; den innehåller ingen särskild licenssektion eller annan produktlicens. Den aktuella ArcGIS MapServer-metadata som kontrollerades 2026-12-12 har tomt `copyrightText` och ingen alternativ licensdeklaration. Därmed har ingen produktspecifik avvikelse från Skogsstyrelsens generella CC0-villkor identifierats.

**Rättighetsbedömning – licens:** CC0 1.0 är därför tillämplig på denna publicerade Skogsstyrelsen-geodataprodukt enligt tillgängligt officiellt underlag. Kopiering till privat Azure Blob Storage, bearbetning, kommersiell användning och bevarande av egna daterade observationer omfattas av CC0:s fria användning. Skogsstyrelsen rekommenderar källangivelse även om CC0 inte kräver attribution. Detta är en produktspecifik licensbedömning, inte ett generellt tillstånd för andra Skogsstyrelsen-lager, statistik, kartbilder eller tredjepartsinnehåll.

**Dataskydd och historik – separat avgränsning:** Produktens dokumenterade fält är OBJECTID, geometri, ärendebeteckning, anmälningsår/-datum, län/kommun, avverkningstyp, skogstyp, arealer, ärendestatus och relaterade attribut. Den publicerade fältlistan innehåller inte namn eller personnummer. Geometri och ärendebeteckning kan dock i kombination med andra register vara indirekt identifierande; denna granskning är inte en fullständig GDPR-klassificering eller konsekvensbedömning. Azure-kopian ska därför hållas privat och åtkomstbegränsad. Rätt att använda geodata enligt CC0 ska inte blandas ihop med bedömningen av personuppgiftsbehandling, dataminimering eller kundvisning.

**Källans historiksemantik:** produktbeskrivningen säger att det aktiva lagret visar anmälningar som är yngre än fem år och inte avverkade. Det är inte ett permanent historiskt register. Skogskolls daterade snapshots är egna observationer av vad källan exponerade vid respektive tillfälle. De får inte beskrivas som en officiell fullständig historik eller användas för att dra slutsatser om borttagning utan befintliga jämförbarhets- och fail-closed-kontroller.

**Azure-beslut:** licensgrinden för en privat, versions-/hashverifierad engångskopia i befintlig container `skogsstyrelsen-national-harvest` bedöms som **godkänd enligt CC0**. Använd befintlig privat container i `stskogkolldata` / Sweden Central och den redan verifierade separata writer-/reader-OIDC-identiteten. Ingen ny identitet eller bred gemensam identitet. Den faktiska engångskopian är nu verifierad i privat Azure under prefixet `analysis-exports/20261202T180727Z/`; separat reader gjorde byte-for-byte-readback och kontroll av SHA-256/postantal/manifest. Den nuvarande en-dagars olåsta WORM-policyn ger endast verifierat overwrite-skydd under retentionen; den är inte i sig ett permanent bevarandebeslut. Ingen GitHub-historik eller originalfil har tagits bort. Framtida automatiserad tjänsteläsning och kundvisning kräver separata identitets-, dataskydds- och behörighetsgrindar.

**Status:** licensbedömningen är dokumenterad och den daterade privata Azure-analyskopian är verifierad. Detta godkänner inte automatiserad tjänsteläsning eller kundvisning; dataskydd/indirekt identifiering och kundvisning är fortsatt separata grindar.

Källor:
- Skogsstyrelsen, [Villkor för nyttjande av Skogsstyrelsens geodata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/villkor/) (CC0-default; kontrollerad 2026-12-12).
- Skogsstyrelsen, [Yttre gränser för avverkningsanmälningar – produktbeskrivning](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/yttre-granser-for-avverkningsanmalda-omraden---produktbeskrivning.pdf) (2025-03-26).
- [ArcGIS MapServer-metadata](https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer?f=pjson) (kontrollerad 2026-12-12).

---

## 2026-12-06 – Korrigering: bifall för Fastighetsindelning Nedladdning, vektor (LM2026/171968)

**Detta avsnitt ersätter den tidigare felaktiga formuleringen i samma dags OAPIF-granskning om att molnlagring och kommersiell användning ännu inte skulle vara prövade för den beviljade nedladdningsprodukten.**

- Användarens Lantmäteriet-order visar produkt **Fastighetsindelning Nedladdning, vektor**, ärende **LM2026/171968**, ordertyp Behörighet, orderstatus AVSLUTAD, leveransstatus Lyckad (uppdaterad 2026-12-04 09:55), licensavgift 0 kr och beslut **Bifall** daterat 2026-12-04 enligt FRL 2 § 4 p.
- Den godkända ansökan anger kommersiell digital kart- och analystjänst för skogs- och markägare, fastighetsgeometrier för identifiering/bevakning, geografiska analyser och kombination med bland annat planerade/genomförda avverkningar och miljöinformation. Den anger att rådata inte ska erbjudas som fristående nedladdningsprodukt eller vidareförsäljas.
- Ansökan anger lagring hos **Microsoft Azure, Azure Blob Storage (StorageV2), Sweden Central, Sverige, LRS**, inom EU/EES, i separat åtkomstkontrollerad lagringsmiljö. Denna beskrivna behandling omfattas av bifallet; ändra inte leverantör, region, redundans, ändamål eller spridningsmodell utan ny rättighetsbedömning och vid behov nytt beslut.
- Villkorsbilagan är Lantmäteriets *Användningsvillkor för värdefulla datamängder som innehåller personuppgifter*, DNR LM2025/009269, version 1.1, daterad 2025-03-04. Den anger CC BY 4.0 och kräver vid publicering/spridning produktnamn som datakälla, ©Lantmäteriet, uppgift om bearbetning samt CC BY 4.0 (punkterna 3.1). Personuppgifter får endast behandlas för det ändamål som angetts i ansökan och godkänts i beslutet (3.3), och endast i den omfattning som är nödvändig (3.4).
- Villkoren kräver behandling och lagring inom EU/EES om inte beslutet säger annat (3.5). För amerikanskt ägda molntjänster krävs dessutom att EU-kommissionens adekvansbeslut gäller och att leverantören omfattas av EU-U.S. Data Privacy Framework. **Kontrollerat 2026-12-06:** den officiella DPF-listan anger Microsoft Corporation som `Active` för EU-U.S. DPF och omfattar HR- och icke-HR-data; Microsofts egen lista, senast uppdaterad september 2026, anger att Microsofts amerikanska dotterbolag med Microsoft-varumärket omfattas. Detta talar för att DPF-villkoret är uppfyllt på Microsoft Corporation-nivå, men den faktiska Azure-avtalsparten, relevanta underbiträden och tjänstens behandling ska fortfarande matchas mot avtalet och Microsofts aktuella dokumentation. Status ska följas upp eftersom certifiering och adekvansbeslut kan ändras.
- Lantmäteriet förbehåller sig rätt till stickprovskontroll och att ändra/återkalla beslut eller stänga åtkomst vid avvikelse (4.1–4.2). Åtkomst kan även stängas av av informationssäkerhets- eller säkerhetsskäl (4.4).
- **Rättighetsstatus:** villkorat bifall för den exakt beskrivna användningen av **Nedladdning, vektor**. Det är inte ett generellt tillstånd för andra produkter, ändamål, molnregioner, datadelning, fristående rådataexport eller obegränsad historik. Ansökan anger inte uttryckligen alla tekniska retention-/versionsdetaljer; dessa ska hållas inom godkänt ändamål och GDPR-minimering och utredas vid behov.
- **Produktgräns:** beslutet gäller inte automatiskt **Fastighetsindelning Direkt (OGC API-Features/OAPIF)**. OAPIF:s separata rättighets- och produktbehörighet förblir gul/ej verifierad. OAPIF-dokumentet ska därför inte beskriva LM2026/171968 som ett OAPIF-beslut.
- Underlag: beslut/orderuppgifter och ansökningsmotivering återgivna från användarens projektchatt 2026-12-06; [villkors-PDF](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/anvandningsvillkor_for_vardefulla_datamangder_pu.pdf).

**Nästa konkreta steg:** dokumentera och kontrollera den faktiska Azure-konfigurationen mot ansökan (StorageV2, Sweden Central, LRS, åtkomstkontroller), kontrollera Microsofts aktuella DPF-täckning samt skapa en databehandlings-/attributionschecklista. Fortsätt hålla OAPIF separat tills ett uttryckligt beslut och systemkonto/produktbehörighet finns.

---

## 2026-12-06 – Fastighetsindelning Direkt (OAPIF): kompletterad rättighetsbedömning

- Geodatasupportens skriftliga svar 2026-10-30: kommersiell användning i en tjänst är inte utesluten, men kräver formell ändamålsprövning innan slutligt besked. Lagring/bearbetning av geometri och kundvillkor prövas i ansökan. Extern molnlagring/-behandling kräver särskilt beslut. Supporten uppgav att själva Fastighetsindelning Direkt är avgiftsfri.
- Lantmäteriets avgiftsdokument 2026, version 2.32, 2026-10-20, s. 24: Fastighetsindelning Direkt är OGC API-Features, SWEREF 99 TM (EPSG:3006), licensavgift 0 kr, men kräver FRL/GDPR-prövning och godkännande av särskilda användningsvillkor.
- Förväxla inte med Fastighet och samfällighet Direkt inom Fastighetsinformation Direkt (REST), där avgifter tas per transaktion.
- Beslut LM2026/171968 avser Fastighetsindelning Nedladdning, vektor, inte OAPIF.
- Status kvarstår gul tills separat ansökan, beslut och teknisk behörighet verifierats. Se `LANTMATERIET_FASTIGHETSINDELNING_DIREKT_RIGHTS_REVIEW_2026-12-06.md`.

# Rättighets- och begränsningsmatris – Skog

## 2026-12-04 – beslut om Fastighetsindelning Nedladdning, vektor

**Registerdatum:** 2026-12-04  
**Status:** Operativ version, uppdaterad 2026-12-04  
**Koppling:** Kompletterar [Öppna data och kommersiell användning](open-data-and-commercial-use.md) och `data-platform/config/sources.yml`.

> Operativt granskningsstöd, inte juridiskt utlåtande. Bedöm alltid exakt handling, datamängd, produkt, version och användning. Rätten att få ut en handling, rätten att behandla innehållet och rätten att publicera/sälja det vidare är tre olika frågor.


## 0. Överordnad tolkningsprincip – rättsordningen går före källregistrets luckor

Denna princip gäller för hela Skog, alla källor och alla senare rättighetsbedömningar.

**Frånvaro av en särskild uppgift, licenstext eller uttrycklig beskrivning i en källpost innebär inte i sig att användningen är förbjuden.** Källregistret är ett hjälpmedel för att dokumentera vad som har kontrollerats; det är inte en uttömmande förteckning över alla rättigheter och skyldigheter som följer av lag.

Om en specifik källa eller situation inte uttryckligen behandlas ska bedömningen göras utifrån den generella rättsordningen, tillämpliga rättsprinciper och relevanta rättskällor. En okänd eller tom registeruppgift är en kunskapslucka – inte automatiskt ett förbud, men inte heller ett automatiskt tillstånd.

### 0.1 Normhierarki och företräde

Följande är en förenklad orientering. EU-rätten har en särskild ställning och kan inte utan vidare placeras som ett vanligt steg i den svenska normtrappan.

1. **EU-rätt:** EU:s primärrätt och bindande sekundärrätt gäller inom EU:s befogenhetsområden. EU-rättens företräde innebär att en motstridig nationell bestämmelse i ett område som omfattas av EU-rätten kan behöva lämnas utan avseende. Bedömningen måste göras med hänsyn till EU-rättens tillämpningsområde och Sveriges konstitutionella regler om överlåtelse av beslutanderätt.
2. **Sveriges grundlagar:** regeringsformen, tryckfrihetsförordningen, yttrandefrihetsgrundlagen och successionsordningen. Vanliga lagar och lägre föreskrifter får inte strida mot grundlag.
3. **Riksdagsordningen:** har en särskild ställning mellan grundlag och vanlig lag.
4. **Lagar:** beslutade av riksdagen.
5. **Förordningar:** beslutade av regeringen med stöd av normgivningsmakten.
6. **Myndighetsföreskrifter och kommunala/regionala föreskrifter:** bindande endast inom respektive organs behörighet och bemyndigande, och får inte strida mot överordnade regler.
7. **Allmänna råd, vägledningar, handböcker, webbtexter och interna rutiner:** normalt inte bindande föreskrifter. De kan vara vägledande för tolkning och myndighetspraxis men kan inte ändra lag eller skapa ett förbud utan rättsligt stöd.

Domstolar och andra offentliga organ ska enligt regeringsformens regler om normprövning inte tillämpa föreskrifter som strider mot överordnad författning (11 kap. 14 § och 12 kap. 10 § RF).

### 0.1.1 Tolkningsprinciper när regler möts eller är tysta

Normhierarkin avgör vilken regel som har företräde vid normkonflikt. När regler på samma nivå överlappar, eller när en regel inte uttryckligen behandlar en viss detalj, behöver även vanliga juridiska tolkningsprinciper användas:

- **Lex superior:** en regel på högre normnivå har företräde framför en motstridig regel på lägre nivå.
- **Lex specialis:** en mer specialiserad regel kan ha företräde framför en mer generell regel inom det område som specialregeln faktiskt reglerar.
- **Lex posterior:** en senare regel på samma normnivå kan ha företräde framför en äldre motstridig regel, beroende på lagstiftningens utformning och övergångsregler.
- **EU-rättens företräde:** inom EU-rättens tillämpningsområde ska motstridig nationell rätt hanteras enligt principen om EU-rättens företräde.
- **Systematisk och ändamålsenlig tolkning:** bestämmelser ska läsas i sitt sammanhang, mot lagens syfte, definitioner, undantag och relevanta förarbeten/praxis – inte isolerat eller genom att anta att tystnad betyder förbud.

Dessa principer är inte en mekanisk genväg. De måste tillämpas på den konkreta normkonflikten och får inte användas för att skapa ett tillstånd som strider mot en tydlig bindande regel. Vid osäkerhet ska den faktiska frågan och den rättsliga grunden dokumenteras, inte ersättas med ett generellt antagande.

### 0.2 Avtal, licenser och metadata är inte en egen nivå i normhierarkin

Avtal och licenser är inte författningar och ska inte placeras mellan lag och förordning. De kan däremot skapa bindande rättigheter och skyldigheter mellan parter eller ge en rättighetshavare tillstånd till användning.

- Ett avtal, en API-term eller en licens kan precisera hur en tjänst får användas, men kan inte sätta tvingande lag eller grundlag ur spel.
- En metadatauppgift eller webbsida är bevisning om villkor och rättighetsanspråk, inte automatiskt en bindande norm för alla användare.
- Ett avtalsvillkor binder i första hand de parter som omfattas av avtalet och inom ramen för tillämplig rätt. Kontrollera om Skog faktiskt har accepterat villkoren och om leverantören har rätt att upplåta de aktuella rättigheterna.
- En öppen licens kan ge ett uttryckligt tillstånd som annars hade behövt inhämtas från rättighetshavaren. Den kan inte ge rätt till material som licensgivaren inte kontrollerar.

### 0.3 Hur okända eller ej omnämnda förhållanden ska bedömas

Använd följande ordning:

1. Identifiera den faktiska användningen: åtkomst, insamling, lagring, historik, bearbetning, kombination, kundvisning, export eller vidare distribution.
2. Identifiera tillämpliga generella regler, inklusive eventuella rättigheter, undantag och begränsningar.
3. Kontrollera om en särskild författning, ett giltigt avtal eller en licens faktiskt ändrar eller preciserar utgångspunkten.
4. Kontrollera om den som åberopar en begränsning har rättsligt stöd för den och om begränsningen omfattar just Skogs användning.
5. Om en källa inte nämner en viss användning: dra inte slutsatsen att den är förbjuden enbart av tystnaden. Bedöm den mot den generella lagen.
6. Om avgörande fakta saknas – exempelvis vem som äger ett kartlager, vilka villkor som accepterats eller om en personuppgift förekommer – dokumentera just den osäkerheten och avgränsa den berörda användningen. Stoppa inte automatiskt andra, separerbara delar av datat eller produkten.
7. Välj den minst ingripande åtgärd som hanterar den konkreta rättsliga risken: exempelvis visa metadata men inte bilagan, använd geometri men inte bakgrundskartan, aggregera personuppgifter eller länka till originalet.

### 0.4 Okänt är inte samma sak som förbjudet – och inte samma sak som godkänt

| Registerläge | Betydelse | Rätt arbetssätt |
|---|---|---|
| Inte omnämnt i källans villkor | Villkoren är tysta om just användningen | Pröva mot generell lag och avtalets faktiska omfattning; anta inte automatiskt förbud |
| Okänt / inte verifierat | Underlaget räcker inte för slutsats | Identifiera vilken konkret omständighet som saknas; begränsa endast den berörda delen om möjligt |
| Uttryckligt förbud | Giltigt och tillämpligt förbud har identifierats | Följ förbudet, om det inte strider mot överordnad rätt eller saknar tillämplighet |
| Uttryckligt tillstånd/licens | Rättighetshavaren har gett tillstånd inom angivet omfång | Använd inom licensens räckvidd och följ kvarvarande lagkrav |
| Lagstadgad rätt eller skyldighet | Rätten/skyldigheten följer direkt av tillämplig författning | Tillämpa lagen även om källans webbsida eller register inte nämner den |

### 0.5 Praktisk konsekvens för statusfärgerna

- **Gul betyder utredningsbehov, inte automatiskt förbud.** Den ska ange vilken konkret fråga som är olöst.
- En gul status ska inte blockera en annan användning som kan skiljas från den olösta delen och som har stöd i generell lag eller separat licens.
- **Röd** ska reserveras för en identifierad rättslig eller avtalsmässig spärr, eller ett nödvändigt tillstånd som faktiskt saknas.
- **Grön** betyder att den granskade användningen har tillräckligt stöd; den är inte ett generellt godkännande för alla framtida användningar.
- Ett publiceringsstopp ska vara avgränsat till berörd uppgift, lager, fil, användningsform eller kundfunktion. Använd inte ett generellt stopp när risken kan isoleras.

### 0.6 Rättskällor och tolkningsstöd

- [Regeringsformen (1974:152)](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/regeringsform-1974152_sfs-1974-152/) – särskilt 8 kap. om normgivning samt 11 kap. 14 § och 12 kap. 10 § om normprövning.
- [Boverket – Regelhierarki](https://www.boverket.se/sv/lag--ratt/boverkets-forfattningar/processen-for-boverkets-regelskrivning/) – grundlag, lag, förordning och myndighetsföreskrifter.
- [Regeringen – Grundlagarna](https://www.regeringen.se/sa-styrs-sverige/grundlagar-och-demokratiskt-deltagande/grundlagarna/) – grundlagarnas ställning och EU.
- [EUR-Lex – EU:s normhierarki](https://eur-lex.europa.eu/legal-content/SV/TXT/?uri=LEGISSUM%3Anorms_hierarchy) – primärrätt och sekundärrätt.
- [SOU 2023:75 – normhierarki och normprövning](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/statens-offentliga-utredningar/starkt-konstitutionell-beredskap_hbb375/html/).

## 1. Översiktlig matris

| Datatyp | Rättslig utgångspunkt | Kommersiell användning |
|---|---|---|
| Sekretessbelagda uppgifter | Tryckfrihetsförordningen 2 kap. och offentlighets- och sekretesslagen (2009:400). Sekretess gäller uppgifter och kan innebära att delar av en handling maskeras. | **Nej** för sekretessbelagda uppgifter. Begär maskerad version. Lagra eller publicera inte sekretessbelagda uppgifter i Skog. |
| Personuppgifter | GDPR (EU) 2016/679, dataskyddslagen (2018:218), eventuell registerförfattning. Kräver ändamål, rättslig grund, uppgiftsminimering, lagringsminimering och säkerhet. | **Villkorad.** Offentlighet är inte i sig rättslig grund för kommersiell behandling. Minimera, pseudonymisera eller aggregera. Dokumentera rättslig grund innan behandling/publicering. |
| Känsliga personuppgifter och uppgifter om lagöverträdelser | GDPR artiklarna 9–10 och kompletterande svensk lagstiftning; OSL kan också vara tillämplig. | **Stopp som huvudregel.** Kräver särskilt rättsligt stöd och särskild bedömning. Undvik att härleda sådana uppgifter genom att kombinera öppna datakällor. |
| Myndighetsproducerade kartor/geodata | Upphovsrättslagen (1960:729), särskilt 1, 9, 26 a och 49 §§, samt licens- och produktvillkor. Kartor och databaser kan ha eget skydd; 26 a § har undantag för vissa verk, däribland kartor. | **Per produkt/lager.** CC0/CC BY eller uttryckligt villkor kan medge kommersiell användning. Offentlig handling eller myndighetsägande räcker inte ensamt. |
| Tredjepartskartor, ortofoton och geometrier | Upphovsrättslagen, licens/avtal och lagen (2022:818) 1 kap. 10 § 2 om tredje mans upphovsrätt. | **Inte automatiskt tillåtet.** Kräver rättighet som täcker kommersiell användning, historik, bearbetning och kundvisning. WMS-åtkomst är inte återanvändningslicens. |
| Forskningsdata | Lag (2022:818), särskilt 1 kap. 4 och 6 §§ samt 4 kap. 3 §; GDPR, etikprövningsregler, avtal och immateriella rättigheter kan också gälla. | **Villkorad.** Forskningsdata i lagens mening ska tillgängliggöras avgiftsfritt, men det gör inte alla forskningsresultat, rapporter, kartor eller filer fria att återpublicera. |
| Forskningspublikationer, rapporter och figurer | Upphovsrättslagen och avtal med förlag, forskare, lärosäte och finansiär. Undantagen i 9 och 26 a §§ är ingen generell fri licens för forskningsverk. | **Normalt inte fri återpublicering.** Länka eller citera inom lagens ramar. Återpublicera inte rapporter, figurer eller kartor utan licens/tillstånd. |
| Myndighetsbeslut och myndighetsuttalanden | Upphovsrättslagen 9 §; TF/OSL styr åtkomst och sekretess. Bilagor kan ha annan rättighetsstatus. | **Ofta möjligt** att återge beslutstext efter kontroll av sekretess och personuppgifter. Granska kartor, foton, yttranden och bilagor separat. |
| Protokoll, diarietexter och OCR-/API-utdrag | TF/OSL, GDPR, upphovsrättslagen 9 och 26 a §§ där tillämpliga, API-/avtalsvillkor och tredjepartsrättigheter. | **Per dokument och avtalskedja.** Skilj original, OCR-text, leverantörsmetadata och bilagor. Avtala om historik, kundvisning, utdrag, export och distribution. |
| Databaser och registeruttag | Upphovsrättslagen 49 § om katalog-/databasskydd, GDPR, OSL och registerförfattningar. | **Villkorad.** Enskilda fakta kan vara fria, men databasen kan ha katalogskydd. Kontrollera systematisk extraktion och återanvändning av väsentliga delar. |
| Avtal, remissvar och material från företag/privatpersoner | Avtalsrätt, upphovsrätt, lagen (2018:558) om företagshemligheter, OSL och GDPR. | **Per handling.** Myndighetens innehav upphäver inte automatiskt tredje mans rättigheter. Var särskilt försiktig med affärshemligheter, konsultkartor och tekniska bilagor. |

## 2. Fördjupade kontrollregler

### Sekretess
- Sekretesspröva på uppgiftsnivå. En handling kan lämnas ut med maskering.
- Hämta inte in eller lagra uppgifter som myndigheten bedömt omfattas av sekretess.
- Använd endast maskerad version när sådan lämnats ut.
- Dokumentera myndighetens beslut och vilken version som hämtats.
- Stoppa publicering om kombination av datakällor skapar ny sekretess- eller skyddsrisk.

### Personuppgifter
- GDPR gäller även uppgifter från offentliga handlingar och öppna API:er.
- Dokumentera ändamål och rättslig grund enligt artikel 6; bedöm särskilt artiklarna 9 och 10.
- Utforma insamlingen så att personnamn, privata kontaktuppgifter och irrelevant fritext inte hämtas.
- Använd organisationsnamn, ärende-ID, geografiska objekt och aggregerade mått när det räcker.
- Pseudonymisering är inte anonymisering. Bedöm om DPIA krävs vid omfattande/systematisk behandling.
- Lägg inte personuppgifter i publika GitHub-filer, loggar eller kundmiljöer utan dokumenterad grund och skydd.

### Kartor och geodata
- Kontrollera licens per produkt och lager, inte bara per WMS/ArcGIS-tjänst.
- Separera geometrier från bakgrundskartor, ortofoton, symboler och kartbilder.
- Spara producent, licens, metadata-URL, lager-ID, version och attribution.
- Bedöm kommersiell användning, historik, bearbetning, kundvisning och vidare distribution separat.
- Publicera inte skärmbilder från karttjänster som om de vore öppna geodata.
- Kontrollera underliggande data även när en härledd modellprodukt har egen licens.

### Forskningsmaterial
- Klassificera material som forskningsdata, publikation, kartprodukt, programvara eller annan produkt.
- Statliga universitet/högskolor tillämpar lagen (2022:818) endast i fråga om forskningsdata enligt 1 kap. 6 §.
- Avgiftsfri tillgång enligt 4 kap. 3 § är inte en generell upphovsrättslicens.
- Begär skriftligt besked om kommersiell användning, historisk arkivering, bearbetning och kunddistribution när villkoren är oklara.
- Särskilj forskningsresultatet från underliggande data och tredjepartsunderlag.

### Tredje mans rättigheter
- Identifiera dataägare/producent och eventuell API-/tjänsteleverantör separat.
- Kontrollera konsultrapporter, inventeringar, foton, kartor, remissvar och bilagor.
- API-avtal ger inte automatiskt rätt att återpublicera originalhandlingar.
- Spara dokument-ID och källhänvisning även när innehållet inte får återpubliceras.
- Begär skriftligt tillstånd när kommersiell kundvisning eller vidare distribution inte uttryckligen omfattas.

## 3. Tillämpning på prioriterade Skog-källor

| Källa/datamängd | Datatyp | Rättslig utgångspunkt | Kommersiell användning |
|---|---|---|---|
| Länsstyrelsernas diarier och beslut | Diarieposter, beslut, protokoll, bilagor | TF/OSL, GDPR, upphovsrätt 9/26 a §§ och tredje mans rättigheter | **Per handling.** Beslutstext kan ofta återanvändas efter kontroll; personuppgifter, sekretess och bilagor granskas separat. |
| Kommunala protokoll via Kungjort | Original, OCR-text, metadata, API-data | TF/OSL, GDPR, upphovsrätt, avtal och tredjepartsrättigheter | **Gul tills avtal och dokumentflöde är klarlagda.** Avtala om historik, OCR-text, kundvisning, utdrag, export och bilagor. |
| Länsstyrelsernas WMS/FeatureServer | Geometrier, attribut, kartbilder | Upphovsrätt, katalogskydd, licens per lager, OSL/GDPR vid behov | **Per lager.** WMS-åtkomst räcker inte; kontrollera metadata och skilj geodata från bakgrundskarta. |
| Vindbrukskollen | Projektgeometrier och attribut | CC0 där exakt lagermetadata anger det; kartkomponenter separat | **Villkorad grön för verifierade CC0-lager.** Inte automatiskt bakgrundskartor eller tredjepartsinnehåll. |
| SLU Torvkarta | Modellraster och produktmetadata | SLU:s skriftliga besked och rättigheter i underlagsdata | **Villkorad grön enligt skriftligt besked** med föreskriven attribution. Återpublicera inte Lantmäteriets rådata på samma grund. |
| Skogsstyrelsens geodata | Raster, vektorlager, produktbeskrivningar | CC0 om inget annat anges; produktbeskrivning och undantag | **Grön/villkorad grön per produkt.** Kontrollera licenssektion och tredjepartsunderlag. |
| Skogsstyrelsen – Yttre gränser för avverkningsanmälda områden (avverkningsanmälningar) | Nationellt polygonlager med OBJECTID, geometri, ärendebeteckning, datum, kommun/län, typ, status och arealer | Generella geodatavillkor CC0 1.0 om inget annat anges; produktspecifik beskrivning 2025-03-26 och ArcGIS-metadata kontrollerade 2026-12-12 utan alternativ licensdeklaration | **Grön för kopiering, historisk lagring och kommersiell återanvändning enligt CC0.** Privat Azure-lagring kan användas. Dataskydd/indirekt identifiering och kundvisning är separata kontroller; snapshots är egna observationer, inte officiellt historiskt register. |
| Lantmäteriet Fastighetsindelning Nedladdning, vektor | Fastighetsindelning och fastighetsanknutna uppgifter, inklusive personuppgifter enligt villkorskategorin | Bifall LM2026/171968 (2026-12-04); godkänd ansökan för FRL 2 § 4 p.; CC BY 4.0; villkor LM2025/009269 v1.1 | **Villkorad grön för exakt beskriven tjänst och behandling:** kommersiell kart-/analystjänst, kombination med skogliga data och kundpresentation omfattas av ansökan. Azure Blob Storage (StorageV2), Sweden Central, LRS inom EU/EES anges i ansökan. Rådata får inte erbjudas som fristående nedladdning/vidareförsäljning. Följ ändamålsbegränsning, dataminimering, attribution och kontrollera fortlöpande DPF-villkor för amerikanskt ägd molntjänst. Utökad retention/nya användningar ska prövas separat. |
| Lantmäteriet Fastighetsindelning Direkt (OAPIF) | Fastighetsindelning via OGC API-Features, EPSG:3006 | Avgiftsdokument 2026 v2.32 anger 0 kr, men FRL/GDPR-prövning och särskilda villkor krävs. Geodatasupportens svar 2026-10-30 är endast preliminärt. Bifall LM2026/171968 gäller endast Nedladdning, vektor. | **Gul – separat prövning/behörighet ej verifierad.** Nedladdningsbeslutet och dess Azure-upplägg får inte automatiskt överföras till OAPIF. |
| Naturvårdsverket och SGU | Miljö- och geologiska geodata | Licens/metadata per produkt; CC0 där det uttryckligen gäller | **Grön/villkorad per dataset.** Kontrollera producent och tredjepartsinslag. |
| Life2Taiga och projektlager | Projektgeometrier och åtgärdsdata | Projektavtal, producentens rättigheter och eventuell myndighetslicens | **Gul tills rättighetsägare bekräftat.** Begär skriftligt besked för historik, analys och kunddistribution. |
| Sveaskog, SCA och privata aktörer | Företagsdata, kartor och inventeringar | Avtal, upphovsrätt, företagshemligheter | **Röd utan skriftligt tillstånd.** |


### 3.1 Lantmäteriet – Fastighetsindelning Nedladdning, vektor (beslut 2026-12-04)

**Evidens:** Geotorget order/ärende LM2026/171968, beslut Bifall 2026-12-04, orderstatus AVSLUTAD, leveransstatus Lyckad. Ansökan och användningsvillkoren för värdefulla datamängder som innehåller personuppgifter har granskats. Se [källspecifik granskning](source-rights-reviews/2026-12-04-lantmateriet-fastighetsindelning.md).

| Dimension | Bedömning | Avgränsning / kvarstående kontroll |
|---|---|---|
| Teknisk behörighet | **Beviljad** för den beställda produkten; Geotorget visar lyckad leverans | Verifiera faktiskt nedladdade filer, format, CRS, attribut och checksummor innan import |
| Tillfällig bearbetning | **Omfattas av den beskrivna tjänstens ändamål** | Endast nödvändiga personuppgifter och endast godkänt ändamål; användaren ansvarar för GDPR |
| Lagring | **Azure-upplägget redovisat i ansökan**: Blob Storage, Sweden Central, LRS, EU/EES | Faktisk konfiguration ska verifieras; retention/bevarandetid är inte obegränsat fastställd |
| Permanent historik | **Inte generellt eller obegränsat klarlagd** | Dokumentera nödvändighet, gallring och retention; inhämta besked vid tveksamhet |
| Kommersiell användning | **Tillåten inom CC BY 4.0 och det godkända ändamålet** | Inte ett generellt tillstånd för andra produkter eller ändamål |
| Härledningar/analyser | **Omfattas av ansökans beskrivning** | Överlagringar, spatiala urval, sammanställningar och förändringsanalyser inom tjänstens funktion |
| Kundvisning | **Uttryckligen beskriven** för registrerade användare | Kartor, analyser och bevakningsfunktioner; följ dataminimering och attribution |
| Rådataexport/vidareförsäljning | **Ingår inte i ansökt användning** | Rådata ska inte erbjudas som fristående nedladdningsprodukt eller vidareförsäljas |
| Attribution | **Obligatorisk enligt CC BY 4.0** | Produktnamn, ©Lantmäteriet, ange bearbetning om sådan skett och CC BY 4.0 |
| Framtida aktiebolag | **Ej klarlagt** | Beslut/behörighet kan inte antas övergå automatiskt; begär skriftligt besked |
| Fastighetsindelning Direkt (OAPIF) | **Separat produkt** | Detta beslut gäller Nedladdning, vektor och ska inte utsträckas till OAPIF |

**GDPR-gräns:** Lantmäteriets beslut om registerändamål enligt FRL är inte i sig en fullständig bedömning av den rättsliga grund som Skogsspan behöver för sin egen personuppgiftsbehandling. Fastställ personuppgiftsansvar, rättslig grund, information, åtkomst, lagringstid och gallring separat.

**Attributionsmall:** Källa: Fastighetsindelning Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0. Anpassa formuleringen om informationen inte har bearbetats.

## 4. Obligatoriska fält i källregistret

Varje källa i `data-platform/config/sources.yml` har nu ett separat block `compliance`. Fälten är en konservativ första screening och ska förfinas mot exakt dataset, handling, lager och avsedd användning:

- `secrecy_review`: sekretessprövning på handling-/uppgiftsnivå.
- `personal_data_review`: kontroll av personuppgifter och risk vid länkning/kombination.
- `gdpr_lawful_basis`: rättslig grund krävs om personuppgifter behandlas.
- `map_and_geodata_rights`: kontroll av produkt/lager, bakgrundskartor och underliggande data.
- `research_material_status`: kontroll om materialet är forskningsdata, publikation eller annan forskningsprodukt.
- `third_party_rights`: kontroll av producentkedja, bilagor och inbäddat material.
- `publication_gate`: stoppar extern publicering när relevant granskning är olöst.
- `assessment_scope`: åtkomst, lagring, härledningar, kundvisning och vidare distribution bedöms separat.
- `evidence_reference`, `reviewed_on`, `next_review`: spårbar dokumentation och ajourhållning.

Dessa fält är inte en juridisk garanti eller ett automatiskt godkännande. Standardvärdena är avsiktligt försiktiga och ska ersättas/kompletteras med källspecifika slutsatser när underlag finns.
## 5. Kontrollflöde före kundpublicering

1. Identifiera exakt dataset, dokument, lager eller API-fält.
2. Kontrollera sekretess och eventuell maskering.
3. Identifiera personuppgifter och dokumentera rättslig grund, ändamål och minimering.
4. Kontrollera upphovsrätt, kartskydd, databasskydd, tredje mans rättigheter och avtal.
5. Bedöm lagring, historik, bearbetning, kundvisning och vidare distribution var för sig.
6. Registrera bevisunderlag, datum, status och nästa kontroll.
7. Publicera först när samtliga relevanta kontroller har godkänt utfall.

**Avgränsad stoppregel:** Om en konkret sekretessregel, brist på rättslig grund för personuppgiftsbehandling eller tillämplig licens-/tredjemansbegränsning hindrar en viss användning ska just den uppgiften, filen, lagret eller publiceringsformen stoppas. Om frågan endast är okänd ska den dokumenteras och utredas utifrån tillämplig generell lag och övrigt underlag; okänd status är inte i sig ett generellt publiceringsförbud. Separata delar som har självständigt rättsligt stöd ska inte blockeras automatiskt. Även intern testning måste ha laglig grund och följa sekretess och bindande tjänstevillkor.

## 6. Ajourhållning

- Granska vid ny datakälla, nytt lager, ny dokumenttyp eller ändrad användning.
- Kontrollera licens och villkor minst årligen samt vid ändrade metadata, API eller avtal.
- Gör ny bedömning när användningen går från intern analys till kundvisning eller vidare distribution.
- Spara tidigare bedömningar och villkorsversioner; skriv inte över historiken.
- Koppla varje ändring till ärende/commit och uppdatera både denna matris och källposten.

## 7. Rättskällor

- [Tryckfrihetsförordningen (1949:105), 2 kap.](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/tryckfrihetsforordning-1949105_sfs-1949-105/)
- [Offentlighets- och sekretesslag (2009:400)](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/offentlighets--och-sekretesslag-2009400_sfs-2009-400/)
- [Lag (2022:818) om den offentliga sektorns tillgängliggörande av data](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/lag-2022818-om-den-offentliga-sektorns_sfs-2022-818/)
- [Upphovsrättslag (1960:729)](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/lag-1960729-om-upphovsratt-till-litterara_sfs-1960-729/)
- [Dataskyddsförordningen (EU) 2016/679 – GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj)
- [Dataskyddslag (2018:218)](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/dataskyddslag-2018218_sfs-2018-218/)
- [Swedish National Data Service – public access and secrecy in research](https://snd.se/en/research-data-support/introduction-legal-aspects-research/public-access-and-secrecy)

**Förvaltningsnotering 2026-11-02:** Första versionen av kontrollmatrisen. Komplettera med källspecifika beslut, licenser och skriftliga besked.

## 8. Källspecifika fördjupningar

Följande rapporter innehåller mer detaljerade bedömningar för enskilda källor. De kompletterar matrisen och ska läsas tillsammans med respektive källpost i `data-platform/config/sources.yml`.

- [Länsstyrelsernas diarier och Kungjort/Premex – rättighetsgranskning 2026-11-02](source-rights-reviews/2026-11-02-lansstyrelsen-kungjort.md)
- [Länsstyrelsernas geodatatjänster, Vindbrukskollen och Naturvårdsregistret – rättighetsgranskning 2026-11-02](source-rights-reviews/2026-11-02-geodata-lansstyrelsen-vindbrukskollen-naturvardsverket.md)
- [Life2Taiga – rättighetsgranskning av naturvårdsåtgärdslager 2026-11-29](source-rights-reviews/2026-11-29-life2taiga.md)

**Viktig status:** Vindbrukskollens verifierade CC0-datamängd är skild från bakgrundskartorna. Länsstyrelsernas WMS-villkor ska tillämpas per datamängd enligt metadata. Naturvårdsregistrets centrala tjänstepost anger okända användningsvillkor; kommersiell publicering ska därför vänta tills exakt lagerlicens är verifierad.


## 9. Branschpraxis för källredovisning och attribution

Se [Branschpraxis – källredovisning och återanvändning av öppen data och geodata](industry-practice-open-data-attribution.md). Rapporten samlar exempel från MapAndMove, Naturkartan, OnCoord, kart-api.se och OpenStreetMap Foundation samt kompletterande vägledning från Lantmäteriet, SMHI och lärosäten. Den används som jämförelsematerial för källsidor, attribution i kartor, licensförklaringar, proveniens i exporter och tydlig åtskillnad mellan källdata och Skogs egna analyser. Branschpraxis ersätter inte den rättsliga bedömningen av varje källa och användning.


## 10. Teknisk modell för attribution och proveniens

Den gemensamma målbilden för källmetadata, snapshots, härledda analyser, kartgränssnitt och export finns i [Specifikation – attribution och proveniens i Skog](attribution-and-provenance-spec.md). Fälten införs först efter kontroll mot befintligt YAML-schema och validering; dokumentet är en specifikation, inte ett påstående om att samtliga fält redan finns i källregistret.
