# PM-038 – Arbetsmiljömatris och genomförbarhetsfilter

**2026-12-25 – UTKAST för ägargranskning.** Arbets-ID PM-038-A/B/C/F/G (befintliga delmål, inget nytt PM-ID). Bas: `98cca8466d0f1fa29888b13b5e9431f10b914560` (merge #2253). Ägaren önskar först en matris över begränsningar och därefter en bedömning av vilka uppgifter som kan fortgå när hemdatorn inte är tillgänglig. Detta är ett planeringsunderlag, inte ett godkännande av drift, åtkomst, kostnad eller faktisk omprioritering.

## 1. Arbetsmiljöer och förutsättningar

- **Mobil:** egen betrodd mobil, i första hand dialog, beslut, webbläsargranskning och AI-/GitHub-medierat arbete. Lokal Windows- eller privat datamiljö antas inte tillgänglig.
- **Jobbdator:** arbetsgivarens regler måste tillåta projektarbete och berörda tjänster. Endast klarerat underlag och tillåten webbläsarbaserad åtkomst; inga lokala privata data, installationer, privata credentials för infra eller körningar på arbetsgivarens värd enligt föreslagen konservativ profil. Faktisk policy är okänd.
- **Annan dator:** okänd eller delad dator är inte automatiskt betrodd. Endast offentlig läsning som standard; ingen personlig inloggning, privata filer eller tokens på obetrodd dator. En uttryckligen betrodd annan dator kan efter avstämning få samma planeringsprofil som jobbdatorn, utan att arbetsgivarregler ersätts där de gäller.
- **Privat hemdator:** lokala data och värdtester kan vara möjliga, men enbart med bekräftad fil-/verktygsåtkomst, rättigheter, gällande säkerhetsgrindar och separat uttryckligt mandat där det krävs. Hemdator är inte liktydigt med godkänt utförande.
- **AI/GitHub/isolering:** exekveringsmiljö skild från ägarens enhet. Kod, test och PR kan förberedas utan lokal ägardator om integration och testmiljö är faktiskt tillgängliga och klarerade. Enhetens profil ger aldrig AI ny behörighet; manuell dispatch, nya resurser, privat dataläsning och externa AI-uppdrag hanteras enligt ordinarie mandat.

## 2. Begränsningsmatris

G = normalt genomförbart under befintliga mandat, V = villkorat (bekräfta faktisk tillgång och separat beslut när nödvändigt), H = håll i denna profil. Alla bedömningar är föreslagna profiler, ej empiriskt verifierad åtkomst. Ett H på ägarens lokala enhet hindrar inte att en oberoende klarerad AI-miljö förbereder testidéer eller syntetiska artefakter.

| Aktivitet | Mobil | Jobbdator | Annan okänd dator | Hemdator | AI/GitHub separat | Begränsning |
|---|---|---|---|---|---|---|
| Offentlig repo-/dokumentläsning | G | V | G | G | G | Jobbpolicy, aktuell revision, saknad åtkomst okänd |
| Planering, beslut, prioriteringsförslag | G | V | V | G | G | Ingen personlig inloggning på obetrodd dator; AI föreslår, ägaren beslutar |
| PR/CI-granskning och ägarmerge | G | V | H | G | V | Behörig betrodd session; separat ägarmerge, färska checks och preflight |
| Dokumentation, kod- och testförslag via AI | G | V | H | G | V | Syntetiskt/klarerat underlag, repoåtkomst, separat branch; ingen automatisk drift |
| Syntetiska testkörningar i isolerad miljö | V | V | H | V | V | Ägarens enhet initierar endast klarerat arbete; faktisk runner, scope, kostnad och mandat |
| Visuell mobil-/webbgranskning | G | V | V | G | V | Offentlig eller uttryckligen klarerad demovy; privata/auth-vyer endast betrodd tillåten session |
| Autentiserad dashboard, read-only | V | V | H | V | V | Godkänd tillgång, endast tillåtet innehåll; ingen privat export |
| Offentlig käll-/licensdokumentation | G | V | G | G | G | Läsning är inte kommersiell klarering; externa kontakter separat |
| Kostnads-/arkitekturplanering med offentligt/syntetiskt underlag | G | V | V | G | G | Faktiska privata kostnader/usage okända utan klarerad evidens |
| Azure autentiserad metadata-/rollkontroll | H | H | H | V | V | Separat exakt scope, godkänd miljö/identitet och budget; ej automatiskt |
| Lokal Windows-värdrapport, installation eller PowerShell/Python | H | H | H | V | H | Värdspecifikt; inga åtgärder på arbetsgivarens dator; syntetiskt annat test är inte värdbevis |
| Privata OneDrive-/lokala arkiv och fastighetsdata | H | H | H | V | V | Uttrycklig åtkomst-/rättighetsgrind, ingen överföring till publik repo eller obehörig tjänst |
| Riktig FTPS-/raster-/laserbearbetning | H | H | H | V | V | Faktisk godkänd runtime, data, rättigheter, isolering och resursbudget; syntetisk testdesign kan fortsätta |
| Produktionsdrift, IAM/secrets, ny kostnad | H | H | H | V | V | Aldrig tillåtet genom profil; separat ägarbeslut och säkerhetsgrind |

## 3. Preliminär tillämpning på befintligt arbete

Detta är en startlista på konkreta arbetsmoment, inte en komplett inventering av alla aktiva delmål, ny backlogg, reservation eller bevis att scope är ledigt. Kontrollerad mot [backlogg](PROJECT_BACKLOG.md) och de obligatoriska statusdokumenten på basrevisionen. Jobbdator förutsätter tillåtelse enligt §1 för samtliga punkter.

| Arbets-ID/spår | Mobil | Jobbdator | Nästa miljöoberoende arbetsmoment | Väntar på privat eller separat klarerad miljö |
|---|---|---|---|---|
| PM-038 A/B/C/F/G | G | V | Granska matris, specificera genomförbarhet per arbetsmoment och syntetiska scenarier | Faktisk persistens/ägardisposition, ny UI-integration och liveacceptans |
| PM-035 A–C / PM-021/025 | G | V | Granska mobilvy, navigation, visuella varianter och syntetisk preview; prioritera feedback | Privat originalmaterial och separata godkända browser-/publiceringsgrindar |
| PM-036 A–C | G | V | Granska AI-inkorgens offentliga/syntetiska förslag, ansvar, dispositionsregler och provresultat | Privat rapport, autentiserad identitet, nya mandat/integrationer |
| PM-034 A–C | G | V | Dokument- och kontraktsinventering, jämför migrationsvägar; syntetisk restore-testdesign | Verklig privat inventering, dataflytt och restore |
| PM-037 A/B/E/F | G | V | Definiera resurskontrakt, kontrollera offentliga/behörigt tillgängliga CI-bevis, planera intervall | Privata Azure-/AI-kostnader, faktiskt lokalt CPU/RAM/disk, okända värden |
| PM-025 A/B, PM-022 | G | V | Kundflöde, bevakning, sök/karta och snapshotkontrakt; offline testförslag | Verklig kunddata, live source/auth, aktivering och rättighetsgrindar |
| PM-015 / SEC-C2/C3 | G | V | Repo-/CI-granskning, offline syntetiska sessions-/metadatafall och dokumentär transportgrind | Privat värdrapport och faktisk Auth/registry/transport i separat klarerad miljö |
| PM-027 B–E / PM-029 A–D | G | V | Läs ordinarie körbevis, kartlägg avvikelser och formulera förbättringar | Nya livekörningar, privat access och ändrade scheman |
| PM-033 A–E / avverkningsintegrationen, PM-030 D | G | V | Syntetisk ZIP-/manifest-/ID-/fail-closed-testning och verifiera CI | Boden P0a, privata inventeringsrapporter, faktisk nationell hämtning/rotation |
| PM-030 A–C / F03 | V | V | Förbered testplan, granska tidigare klarerade resultat | Faktisk privat Windows-/OneDrive-värdinventering |
| Satellit/laser/FTPS | G | V | Syntetisk klassificering, gallring vs kalavverkning, test-/valideringsprotokoll | Riktiga raster, privata original, FTPS och geografisk pilot |
| PM-032 A–D | G | V | Marknadspositionering, kundintervjufrågor, fotografsamarbetsutkast | Externa utskick/anskaffning separat; ingen faktisk kontakt här |
| PM-003/010/013 och andra rättigheter | G | V | Läs befintlig dokumentation, formulera frågor, bedöm luckor | Extern kontakt eller behandling/lagring/visning före klarering |

G för arbetsmoment ovan avser förberedelse, analys, ägargranskning eller AI-medierad leverans, inte att samtliga delmål är utförbara eller oblockerade. Blockerade delmål kvarstår som blockerade.

## 4. Passning till befintlig PM-038

Återanvänd [projektledarregler §5](PROJECT_MANAGER_RULES.md#5-prioriteringsmodell), befintlig backlogg och [PM-038-fasrepetition](PM038_PHASE_DEFERRAL_REHEARSAL_2026-12-20.md), inklusive veckoförslag, beslutsreplay och historik. Återanvänd [AI-arbetsfördelning](PROJECT_MANAGER_AI_TASK_ALLOCATION.md) för separat AI-åtkomstnivå. Sökning efter arbetsläge och work context gav inte etablerad enhetsprofil i relevanta träffar; inte bevis för fullständig frånvaro. Inga nya register, tjänster, scheman eller sanningskällor föreslås. Föreslagen utökning av befintligt planeringskontrakt är ännu ej implementerad eller accepterad.

- Bevara P0–P3, lås, grundprioritet, beroenden, obligatoriska grindar och oberoende prioriteringsförslag.
- Föreslagen manuell sessionsprofil: mobil/jobbdator/annan/hemma/okänd, inte autentiserad identitet eller automatisk enhetsdetektion. Separat faktisk exekveringsmiljö och capability-evidens.
- Per avgränsat arbetsmoment: befintligt PM/delmål, miljökrav, data-/åtkomstklass, eventuell AI-medierad möjlighet, nuvarande genomförbarhet (ready_for_review/conditional/waiting_for_environment/unknown), blockerare, nästa möjliga moment och källreferens. Ingen auktoritetsflagga här.
- Obekräftat eller otillåtet krav ger HOLD/unknown för momentet; originalprioriteten bevaras. En kritisk blockerare syns även i mobilvyn; arbete som kan förberedas visas separat, inte som godkännande eller färdigstatus.
- Rangordna endast jämförbara, faktiskt genomförbara förslag enligt befintliga regler och färsk evidens. 75/25 är illustrativ arbetsfasfördelning, inte mobilkvot, automatisk restdefer eller färdigprocent. Obligatorisk säkerhets-/rättighetsgrind får aldrig hoppas över.
- Filterförslag i befintlig autentiserad dashboard efter separat beslut: 'Kan göras nu', 'Kan förberedas', 'Väntar på miljö' och 'Okänt/blockerat'. Visa varför och behåll blockerad högprioriterad uppgift i översikten. Ingen automatisk dispatch, ny insamling eller credentials.

## 5. Nästa steg och acceptans

1. Ägare granskar profilernas begränsningar, särskilt arbetsgivarregler och om annan dator är betrodd. Inga privata maskinuppgifter behövs.
2. Efter ny repo-preflight: genomför en avgränsad read-only inventering av faktiska aktiva PM-delmål, beroenden och nästa arbetsmoment; koppla matrisprofiler, källor och okända krav till befintliga ID:n. Ingen massuppdatering av backlogg.
3. Först därefter föreslå schema-/parser-/UI-utökning inom PM-038 och testa offline. Acceptansscenarier: mobil tillåter PR-/designarbete; jobbdator utan policybekräftelse conditional; jobbdator får inte lokal privat värduppgift; okänd dator endast offentlig läsning; hemdator innebär inte automatisk åtkomst; molnrunner utan mandat HOLD; kritisk uppgift behåller grundprioritet; stale/unknown inte tolkad som tillåtelse; obligatorisk rest får inte skjutas upp; byte mellan profiler ändrar inte status eller historik.
4. Dokumentera utfallet och uppdatera handover med länk till matrisen efter samordnad PR-preflight. Ingen produktion, behörighet, källa, dataöversikt, kostnad, schedule eller verklig prioritet förändras i detta utkast.

## Evidens och publiceringsgräns

De tre obligatoriska main-filerna hämtades via GitHub-integration, liksom projektledarregler, backlogg, roadmap, beslut, PM-038-fasrepetition, AI-arbetsfördelning och PR-preflight. GitHub main och observerade öppna PR kontrollerades; #2254 är öppen och ändrar AI_HANDOVER.md. Därför sparas detta som separat dokumentkandidat; central handover och PR-publicering väntar på ny kontroll enligt preflight. Ingen fullständig uppgifts-/enhetsacceptans, verklig capability- eller jobbdatorpolicyverifiering, ingen kod- eller testkörning. Detta dokument innehåller endast generiska profilregler och offentliga PM-ID:n, inga privata rapporter, identiteter eller sökvägar.
