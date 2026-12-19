# Skogssikt – arbetsfördelning mellan AI-tjänster med och utan GitHub-integration

Dokumenterad rekommendation 2026-12-19, för löpande projektstyrning efter #1810. Robert är projektägare; ChatGPT är fortsatt huvud-AI och sammanhållande teknisk utvecklingspartner. Mistral, Claude, Gemini och andra AI-tjänster kan användas enligt befintligt [konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md) eller, efter separat kvalificering och beslut, [ansvarstrappan](PROJECT_MANAGER_AI_RESPONSIBILITY.md). Detta är en arbetsfördelningsguide, inte en aktivering eller ny behörighet. Ingen jämförelse av leverantörernas aktuella produktfunktioner eller modellprestanda har utförts; välj efter faktiskt tillgängliga verktyg, mandat och verifierad kompetens.

## 1. Välj tillgångsnivå efter arbetsuppgiften

| Tillgång | Lämpligt huvudansvar | Gräns |
|---|---|---|
| A – Ingen GitHub-integration eller webbläsning | Analys, idéer, matematik/metod, testdesign, text, granskning av ett klarerat utdrag eller syntetiskt exempel | Kan inte själv fastställa aktuell main, repohelhet, PR-status eller CI. Inga repoändringar. |
| B – Kan läsa uttryckligt klarerade offentliga GitHub-länkar, men ingen connector | Samma som A plus källbunden granskning av de specifika filerna på en angiven commit | En länk är inte bevis på läsning eller fullständighet. Ingen full repoinventering eller verkställighet. |
| C – GitHub-integration med läsbehörighet | Repoövergripande inventering, kod-/diffgranskning, beroenden, PR-/CI-/evidensanalys och planering inom godkänt scope | Faktisk åtkomst måste kontrolleras; inga skrivningar. Extern AI kräver separat ägarbeslut även för denna integration. |
| D – GitHub-integration med avgränsad skrivbehörighet | Godkänd implementation, separat branch/PR, dokumentation, teständringar och samordning | Ingen automatisk merge, main-skrivning, livekörning, ny behörighet eller produktion. Separat exekveringsförmåga krävs för att faktiskt köra tester. |

En lokal checkout eller annan godkänd repoåtkomst kan tekniskt ge liknande underlag som en connector, men behöver samma klarering, proveniens och kontroll av aktuell revision. GitHub-åtkomst, rätt att föreslå, rätt att skriva, rätt att exekvera och rätt att godkänna är olika saker. Integration garanterar varken CI-loggar, artifacts, privat Azure-åtkomst eller möjlighet att köra kod. När ett sådant verktyg saknas är läget okänt eller testet ej kört. Tillgång A/B är lämplig för tillfälliga rådgivare; C/D är reserverad för faktiskt behöriga utförare enligt befintlig styrning, inte en automatisk följd av en AI-tjänsts funktioner.

## 2. Praktiska arbetsområden

| Arbetsområde i Skogssikt | AI utan GitHub-integration (A/B) | Behörig AI med GitHub-integration (C/D) |
|---|---|---|
| Projektledning / PM-027, PM-029 och delmål | Föreslå tydligare delmål, risker, beroenden och acceptanskriterier från klarerat utdrag; prioritetsförslag | Kontrollera aktuell backlogg, inventory/publisher, PR, körningar och evidens; förankra status och uppdatera handover via PR |
| Dagliga snapshots och förändringsflöde | Konstruera syntetiska exempel på partiella körningar, baslinjer, dubbletter och falska borttagningar; granska logiken | Läs faktiska collectors, parser, workflow och test; implementera regressioner, verifiera körresultat och bevara historik |
| GIS / avverkningspolygoner / geometri | Föreslå union/intersektion, CRS-kontroller, areal- och andelsmetod, gränsfall och testvektorer | Kontrollera verkliga datakontrakt, kod och tidigare beslut; inför avgränsad metod med deterministiska tester |
| Fastighetssök och bevakning | UX-flöden med fiktiva fastigheter, algoritmförslag för grannar/buffert, syntetiska testfall för delade arealer | Granska resolver/index, behörighets- och generationskontrakt, implementera och verifiera mot syntetisk testsvit; privata underlag förblir skyddade |
| Sentinel / Satmosaik / laser och datum | Metodkritik för datumtolkning, observationsfönster, osäkerhet och kontrollkohorter med fiktiva exempel | Kontrollera befintlig pipeline, frysta referenser, källstatus och testbevis; ändra endast godkänt offline-scope. Live- eller rasteranrop är separata ägargrindar |
| Säkerhet och F03 | Generell hotmodell, oberoende kritik av sanerat kontrakt, syntetiska negativa testfall utan känsliga detaljer | Repo- och testbunden granskning av identitet, fail-closed, återkallelse och godkännande; inga ändrade säkerhetsgrindar eller aktivering utan särskilt beslut |
| Prestanda och datalagring | Föreslå mätmetod, benchmarkupplägg, skalningshypoteser och analys av klarerade aggregat | Implementera mätinstrument och testharness, kontrollera faktiska CPU/RAM/disk-/testresultat; Azure och stora exekveringar kräver respektive mandat |
| Kodgranskning och felsökning | Second opinion på exakt sanerat diff-/kod-/felutdrag; patchutkast och regressionstestförslag | Läs anropskedjor, beroenden och historik, kontrollera aktuell main, PR/CI, hantera konflikter och integrera granskade ändringar |
| Webbprodukt, karta och kundupplevelse | Designidéer, informationshierarki, tillgänglighetsgranskning av klarerade skärmbilder, text och användartestplaner | Granska befintlig UI-arkitektur, återanvänd komponenter, implementera i rätt filer och verifiera responsivitet/tillgänglighet med tillgängliga tester |
| Dokumentation, introduktion och produktkommunikation | Kommentarer, klarspråk, ordlista, fiktiva exempel, instruktioner, kundtexter eller manualutkast | Kontrollera mot faktisk kod och aktuella beslut, uppdatera versionsstyrd dokumentation, interna länkar och överlämning |
| Källresearch, leverantörsfrågor och licenser | Förbered frågor, sammanfatta klarerade offentliga villkor eller beslutsunderlag; ange källa/datum och osäkerhet | Jämför dokumenterad käll-/rättighetsstatus mot aktuella bevis, föreslå uppdatering via PR efter bedömning. Ingen AI får själv bevilja rättigheter eller skicka externa mejl utan mandat |
| Teststrategi och kvalitetssäkring | Oberoende testfall, felhypoteser, exempel, acceptanskriterier | Koppla till befintlig svit och CI; kör bara i godkänd miljö, verifiera faktisk output och negativa resultat |

### Särskilt lämpligt att lämna till Mistral eller annan fristående AI

- Självständigt avgränsade frågor som inte kräver hela projektets kontext: alternativa algoritmer, metodkritik, UX, klarspråk, testfall och oberoende second opinion.
- Förberedande analys som kan sparas som ett litet granskningsbart dokument, patchutkast eller testvektor. Uppgiften är mer lämplig om svaret går att kontrollera utan att upprepa allt arbete.
- Analys av uttryckligt klarerade icke-känsliga sammanställningar och syntetiska exempel när huvud-AI:s användningsgräns är nådd. Inget antagande om faktisk kostnads- eller tidsbesparing; räkna även in kontroll/omarbete.
- En kompletterande granskare av en annan AI:s förslag; oenighet avgörs genom evidens och oberoende granskning, inte antal modeller som håller med.

### Särskilt lämpligt att behålla hos huvud-AI eller behörig GitHub-utförare

- Uppgifter som måste börja med aktuell main, berör många filer/repos, kräver navigering i beroenden och tidigare beslut eller kan kollidera med öppna PR.
- Slutlig arkitekturpassning, evidensgranskning, sammanfogning av konsultförslag, regressionstester, konfliktlösning och kontrollerad PR-leverans.
- Officiell status i backlogg, källregister, handover och projektstyrning. Ingen ändring av status baserat enbart på en konsultrapport, merge eller orelaterat grönt CI.
- Säkerhetskritiska ändringar, källåtkomst, rättighetsbeslut, produktionsdrift och kundpublicering via respektive etablerade behöriga process och ägargrind; GitHub-connector är inte tillräckligt för dessa.

## 3. Så delar vi ett konkret uppdrag

1. Huvud-AI (eller Robert vid avbrott) kontrollerar aktuell main, PM-/issue-/PR-ID och parallella arbeten. Välj oberoende, låg-risk, testbar deluppgift och rätt tillgångsnivå.
2. Robert godkänner specifik AI-tjänst, data-/leverantörsvillkor, exakt underlag, scope, kostnadsgräns inklusive granskning och oberoende granskare enligt befintlig [beställningsmall](PROJECT_MANAGER_AI_CONTINUITY.md). Om AI saknar connector eller länkåtkomst får den endast de klarerade utdrag Robert lämnar. Publikt GitHub betyder inte fri extern databehandling.
3. Konsulten levererar ett utkast med bascommit/uppgifts-ID, faktiskt lästa avsnitt, föreslagen ändring, testplan, antaganden, risker, känd eller okänd usage/version samt ej verifierade punkter.
4. Oberoende granskare jämför med underlaget; behörig utförare kontrollerar aktuell main på nytt, integrerar vid godkänt uppdrag, kör relevanta tester där möjligt och öppnar separat PR. En annan AI kan bistå granskningen om Robert godkänt just den delningen. Ingen självattest.
5. Robert granskar och beslutar om merge och varje separat live-/kostnads-/rättighetsåtgärd. Huvud-AI uppdaterar vid faktisk statusändring AI_HANDOVER och relevanta dokument. Om huvud-AI inte är tillgänglig: följ [återupptagningsguiden](PROJECT_MANAGER_AI_WORK_RESUME.md); ej verifierbart läge eller oklara konflikter stoppar fortsatt implementation.

### Exempel (fiktiva uppdrag, inte aktiverade beställningar)

| Uppgift åt fristående AI | Underlag från Robert | Önskad leverans | Vidare arbete i GitHub |
|---|---|---|---|
| Snapshot: vad händer när två av tre syntetiska källsidor saknas? | Fiktivt JSON och regel om fullständighet | Tre testfall inklusive första baslinjen och partiell insamling | Jämför med riktig adapter och integrera relevanta regressionstester |
| Skogssikt fastighetsbevakning: begriplig karta | Fiktiv skärmbild med två fastigheter och 500 m buffert | Två designförslag, fel-/tomlägen och acceptanskriterier | Granska befintligt UI, implementera godkänt alternativ och testa |
| Sentinel: kritisera datumindikation från ändringsserie | Fiktiv datumserie och oberoende referensdefinition | Antaganden, alternativa hypoteser och falsifierbara testfall | Matcha befintliga semantiska kontrakt och testa offline; ingen livekontakt |
| Prestanda: gemensamt minnesmaximum | Syntetisk samtidighetsserie | Korrekt mätmetod, negativa fall, pseudokod | Jämför mätaren i repo och verifiera faktiska benchmarkresultat i godkänd miljö |

### Kopierbar instruktion för AI utan GitHub-integration

```text
Du är tillfällig rådgivare i Skogssikt. Uppgift: [mål och task-ID].
Bascommit/underlag: [endast uttryckligt klarerade utdrag, syntetiska data eller URL:er].
Mandat: analys, metod, patch-/testutkast – ingen verkställighet.
Läs bara dessa underlag. Bekräfta exakt vad du faktiskt kan läsa.
Kan du inte verifiera aktuell main, säg det; gissa inte.
Följ projektets snapshot-, historik- och rättighetsregler i AGENTS.md
(som klarerat utdrag om du inte kan läsa länken).
Leverera UTKAST med observationer, förslag, acceptanstest,
risker, saknad evidens, faktisk teststatus och känd/okänd version/usage.
Ingen extern kommunikation, vidare dataöverföring, extra kostnad, repo-
eller produktionsändring. Invänta ägarens godkännande av uppdraget.
```

Denna korta instruktion ersätter inte beställningsmallen eller ägarens mandat. Vid uppgifter som inte kan avgränsas från aktuell implementation: välj behörig GitHub-utförare eller håll uppgiften tills klarerat aktuellt underlag finns.

### Lämna in oberoende kvalitetsgranskning

Använd [AI-granskningsinkorgen](ai-reviews/README.md) och [granskningsmallen](ai-reviews/REVIEW_TEMPLATE.md). Även en AI utan GitHub-integration kan leverera Markdown till Robert för separat publiceringsklarering och inlämning. Behörig utförare använder ett `[AI-REVIEW]`-issue och vid behov en dokumentations-PR. Ingen ny repoåtkomst eller självattest; endast oberoende bedömning och ägarbeslut får föra resultaten vidare till utvecklingsstyrningen.

## 4. Säkerhet, verifiering och besparingar

- Dela aldrig secrets/token, privata fastighetsuppgifter, personuppgifter, rådata, osanerade loggar eller säkerhetskänsliga detaljer till externa modeller. Rätt att hämta en fil är inte rätt att dela den. Använd syntetiska exempel och minsta klarerade utdrag.
- Inga stående mandat, automatiska AI-anrop, vidaredelegeringar, behörighetsökningar, nya kostnader, livekällor, molnändringar eller publicering följer av denna guide. Separat godkännande krävs.
- Tunga deterministiska beräkningar (arealunion, geografiska batcher, stora SQLite-test, RAM/CPU/disk) hör hemma i reproducerbar kod och godkänd compute, inte i en språkmodells svar. AI kan förbereda och granska metod/kod.
- Dokumentera skillnaden mellan verifierat, rapporterat, planerat och okänt. Förslag från extern AI är utkast tills separat granskning. GitHub main och faktiska evidensreferenser förblir auktoritativa.
- Följ upp faktisk tids-/kreditåtgång, kvalitet, omarbete och granskning innan slutsatser om resursbesparing. Ingen modell har kvalificerats eller jämförts i denna guide.

Närliggande dokument: [AGENTS.md](../AGENTS.md), [projektledarregler](PROJECT_MANAGER_RULES.md), [kontinuitetsguide](PROJECT_MANAGER_AI_CONTINUITY.md), [konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md), [ansvarstrappa](PROJECT_MANAGER_AI_RESPONSIBILITY.md), [övningspool och resursbedömning](PROJECT_MANAGER_AI_EVALUATION.md). Ingen ny backlogg, statusmotor, integration eller kod behövs.
