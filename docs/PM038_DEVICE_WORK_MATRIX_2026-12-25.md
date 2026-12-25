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


## 6. Reviderad delmålsinventering efter #2254 (2026-12-25)

#2254 verifierad mergad, ny bas `c59888411836dade93649f765d9ad57c0778d00c`. Föregående dokumentkandidat `1500b101d081dfa5657265ba50e8c39b5f189b87` återanvänds oförändrad ovan; den tidigare publiceringsspärren för #2254 har lösts. Gällande bedömning nedan kompletterar §3. Källa: [PROJECT_BACKLOG.md på basrevisionen](https://github.com/dahlinrobert-lgtm/Skog/blob/c59888411836dade93649f765d9ad57c0778d00c/docs/PROJECT_BACKLOG.md), blob `40cf15d7ff9e6a93807b8b2992f89eea361ccb55`. Samtliga 73 strukturerade delmålsrader, 73 unika delmåls-ID i 17 PM-grupper, avstämda mot backloggens status och deklarerade beroenden. Statusfördelning: 35 partial, 27 planned, 3 verified, 1 in_progress, 1 blocked, 6 unknown. Detta är repo-baserad census, inte en ny liveinventering, bevis på aktuell bemanning, ägaracceptans av en autentiserad vy eller uppdatering av delmålsstatus. Historiska/ostrukturerade uppgifter ingår inte; senare evidens kan avvika. Ingen positiv readiness härleds enbart från status eller förekomst av ID.

### Klassificering per nästa delmoment

- **R (27):** direkt gransknings-/planeringsmoment från betrodd mobil; jobbdator/betrodd annan dator endast med tillåtelse. Beroenden, aktuell scope, tillgängliga underlag och mandat måste fortfarande verifieras.
- **P (38):** förberedande analys/testdesign/AI-medierad utveckling; slutlig verifiering eller exekvering kräver separat miljö, beroende eller godkännande. Ingen dispatch genom detta underlag.
- **H (4):** faktiskt nästa evidensmoment är privat lokal värd/arkiv; mobil/jobbdator kan förbereda men inte ersätta slutprovet. Hemdator endast villkorad.
- **C (3):** backloggen anger verified. Inte ny uppgift att utföra; tidigare evidens bevaras, ej ny verifiering.
- **B (1):** backloggen anger blocked; behåll blockeraren i alla profiler.
- Profil okänd/obetrodd dator: endast offentlig läsning som standard. För arbetsgivarens dator är tillåten användning okänd, även R.
- I samtliga kategorier är AI:s exekveringsmiljö och behörighet separat. Stale/partial/unknown, ej verifierade beroenden eller oklart mandat innebär aldrig positivt utförandebeslut.

| Klass | Antal | Mobil | Jobbdator/betrodd annan | Hemdator |
|---|---:|---|---|---|
| R | 27 | Granska/planera | Villkorat | Granska/planera |
| P | 38 | Förbered | Villkorat förbered | Villkorat förbered/klarera |
| H | 4 | Väntar, förberedelse möjlig | Väntar | Villkorat lokalt prov |
| C | 3 | Bevara evidens | Bevara evidens | Bevara evidens |
| B | 1 | HOLD | HOLD | HOLD |

### Delmålsrader (status och beroenden ordagrant enligt backloggens strukturerade tabell)

| ID | Delmål | Status | Beroenden | Klass | Nästa möjliga moment | Återstående grind |
|---|---|---|---|---|---|---|
| PM-033-A | Säker payloadlagring, audit och restore | partial | — | P | Granska audit-/restore-kontrakt och syntetiskt bevis | Verklig retention, privat Azure, restore och produktionsmigrering |
| PM-033-B | Återupptagbara batch-checkpoints | partial | PM-033-A | P | Utforma avbrotts-/återstartstest och kontrollera checkpoints | Full nationell batchverifiering separat |
| PM-033-C | Nationellt completed-harvest | partial | PM-033-B | P | Granska manifest, ID-avstämning och syntetisk batch | Nationell payload och rättighetsgrind |
| PM-033-D | Nationellt Samråd per lager | partial | PM-033-B | P | Kontrollera scope och separata manifest per geometri | Full nationell featurehämtning per lager |
| PM-033-E | Jämförbara körningar och schemabeslut | planned | PM-033-A, PM-033-B, PM-033-C, PM-033-D | P | Granska befintliga jämförbara runbevis och testkriterier | Två kompletta körningar och separat schemabeslut |
| PM-027-A | Inventering och källregister | verified | — | C | Bevara verifierad registerevidens | Ny revision kräver ny kontroll |
| PM-027-B | Källadaptrar | in_progress | PM-027-A | P | Inventera adapterluckor och utforma testkontrakt | Faktisk källaccess och fullständighet |
| PM-027-C | Daglig rapport | partial | PM-027-A | P | Granska ordinarie rapport-/artifactevidens | Kompletta rapportartefakter och beroende A |
| PM-027-D | Autentiserad dashboard | partial | PM-027-C | P | Granska klarerad dashboard och syntetiska felvyer | Betrodd autentiserad session och C |
| PM-027-E | Schemalagd aktualitet | partial | PM-029 | P | Kontrollera ordinarie tidsluckor och freshness | Full kadens och separat schemaändring |
| PM-027-F | Återvätning och skyddad custody | blocked | F03 | B | Behåll spärr; läs befintligt beslutsunderlag | F03 och P01–P10/G5–G7 |
| PM-021-A | App-shell/navigation | verified | — | C | Bevara navigationens verifierade regressionsbevis | Ingen ny scope |
| PM-021-B | Flöde/kort | partial | PM-021-A | R | Granska klarerade flödeskort ur kundperspektiv | Fullt kundflöde ej verifierat |
| PM-021-C | Karta/historik | partial | PM-021-A | R | Bedöm karta/historik med klarerad demo | Komplett upplevelse och kunddata separat |
| PM-021-D | Responsivitet, sökvägar och UI-grindar | partial | PM-021-A, PM-021-B, PM-021-C | R | Granska mobilresponsivitet och navigation i tillåten demo | Browser-/liveacceptans separat |
| PM-023-A | Uttagskontrakt och ID-/feature-avstämning | partial | — | P | Kartlägg scope och uttagskontrakt | Komplett nationell/lagerverifiering |
| PM-023-B | Batch/partial-grind | partial | PM-023-A | P | Utforma negativa batch-/partialtester | Full verklig batchkedja |
| PM-023-C | Två jämförbara kompletta snapshots | partial | PM-023-B | P | Jämför befintliga manifest och identifiera luckor | Två kompletta jämförbara snapshots |
| PM-023-D | Månadskontroll/historik | partial | PM-023-C | P | Granska månadskontrollens evidens | Manifestavvikelse och nya kompletta observationer |
| PM-025-A | Kärnbevakning | partial | — | R | Bedöm bevakningsresan i klarerad syntetisk demo | Verklig kund/källa end-to-end |
| PM-025-B | Snapshot/historik | partial | — | P | Utforma historik-/larmfall och tyst baslinje | Gemensam livehistorik och larmgrind |
| PM-025-C | Auth/RLS/PostGIS/ingestion i testmiljö | partial | — | P | Granska Auth/RLS/PostGIS-kontrakt och CI | Faktisk Auth/ingestion och isolerad miljö |
| PM-025-D | Rättigheter och end-to-end-verifiering | partial | PM-025-A, PM-025-B, PM-025-C | P | Kartlägg rättigheter och acceptanskriterier | Kundvisning, opt-in, drift, restore |
| PM-026-A | Scope per källa/lager | partial | — | R | Granska källregister och scope-luckor | Komplett verifierad nationell täckning |
| PM-026-B | Komplett uttagsmetod | partial | PM-026-A | P | Utforma ID-avstämning per källa | Komplett verkligt uttag |
| PM-026-C | Två jämförbara snapshots | partial | PM-026-B | P | Jämför befintliga observationsmanifest | Två nationella snapshots per relevant källa |
| PM-026-D | Drift/restore och rättigheter | partial | PM-026-C | P | Granska restoreplan och rättighetsstatus | Verklig återkommande drift/restore |
| PM-028-A | Uppdrag/mandat | verified | — | C | Bevara verifierat agentmandat | Ingen ny aktivering |
| PM-028-B | Heuristisk UX-granskning | unknown | PM-028-A | R | Gör heuristisk granskning av klarerad vy | Granskning måste dokumenteras; åtkomst okänd |
| PM-028-C | Liten testbar iteration | unknown | PM-028-B | P | Formulera liten reversibel designiteration | Separat verifierad implementering |
| PM-028-D | Tillgänglighets- och responsivitetsgrind | unknown | PM-028-C | P | Ta fram tillgänglighets- och responsivitetsfall | Faktiska manuella/automatiska tester |
| PM-024-A | Frontendinventering | partial | — | R | Granska frontend-/mobilkrav i repo | Aktuell full inventering |
| PM-024-B | Teknik-/butikskrav | planned | PM-024-A | R | Kartlägg teknik- och butikskrav | Aktuella krav/avgifter och teknikval måste verifieras |
| PM-024-C | Utgivare och kostnadsbeslut | planned | PM-024-B | R | Förbered utgivar- och budgetalternativ | Separat konto-/kostnadsbeslut |
| PM-024-D | Integritets-, test- och releasegrind efter webb | planned | PM-024-C, PM-021 | P | Utforma webb-först releasechecklista | Verklig integritets-/releasegrind |
| PM-029-A | Schema-slot och collection | partial | — | P | Granska ordinarie slot-/collectionbevis | Full kadens verifieras separat |
| PM-029-B | Artifact/publicering | partial | PM-029-A | P | Granska artifact-/publisherbevis | Beroende A och äkta publiceringsbevis |
| PM-029-C | Alert/avvikelse | partial | — | P | Utforma negativa alertfall | Verklig avvikelseövervakning och eventuell dispatch |
| PM-029-D | Autentiserad polling och freshness | partial | PM-029-B | P | Granska freshness-kontrakt och klarerad vy | Verklig autentiserad polling och B |
| PM-030-A | Lokal backup/uppdatering | unknown | — | H | Förbered backup-/uppdateringschecklista | Privat lokal backup och verifierad uppdatering |
| PM-030-B | Manuell schema 2.1-granskning | unknown | PM-030-A | H | Förbered sanerad schema 2.1-granskning | Privat lokal rapport och manuell driftstatus |
| PM-030-C | Senare schemakörning | unknown | PM-030-B | H | Förbered observationsmall för schemakörning | Privat Task Scheduler och faktisk senare körning |
| PM-030-D | Jämförbarhet och fail-closed | partial | PM-030-B, PM-030-C | H | Förbered kontroll av jämförbara root-set | Verkliga lokala rot-set och fail-closed-utfall; syntetiska tester möjliga separat |
| PM-031-A | Arkivinventering | partial | — | P | Inventera repoarkivets metadata och ID-luckor | Komplett aktuell arkivuppsättning |
| PM-031-B | Klassificera fullständighet | partial | PM-031-A | P | Granska fullständighetsklassning och kriterier | Ny klassning av rätt arkiv |
| PM-031-C | Reproducera bundle och jämför ID | partial | PM-031-B | P | Utforma reproduktions- och identitetstest | Aktuell arkivreproduktion i klarerad miljö |
| PM-031-D | Historik- och partialtester | partial | PM-031-C | P | Granska partial-/historikregression | Aktuell test-/arkivkombination |
| PM-032-A | Produkt-/marknadspositionering | planned | — | R | Ta fram marknadspositionering och segmenthypoteser | Verifierad produkt/rättigheter före extern aktivitet |
| PM-032-B | Kundintervjuguide | planned | PM-032-A | R | Skriv kundintervjuguide | Separat extern kontakt |
| PM-032-C | Mätetal/stoppkriterier | partial | — | R | Definiera mätetal och stoppkriterier | Ägarbeslut och verklig mätning |
| PM-032-D | Separat beslut före extern aktivitet | planned | PM-032-A, PM-032-B, PM-032-C | R | Förbered beslutspunkter och integritetscheck | Separat uttrycklig aktivering |
| PM-034-A | Inventera migrationsförutsättningar | planned | — | R | Inventera dokumenterade format, beroenden och ägarskap | Privata lagringsfakta kräver separat evidens |
| PM-034-B | Bedöm portabilitet och risker | planned | PM-034-A | R | Jämför portabilitet, rättigheter och rollback | Okända privata kostnader/volymer |
| PM-034-C | Utforma migrations- och återställningsprov | planned | PM-034-B | P | Utforma syntetiskt migrations-/restoreprov | Ny faktisk körning kräver separat mandat |
| PM-035-A | Bildkällor och licenskrav | planned | — | R | Granska bildkällornas dokumenterade licensvillkor | Originalbytes och publiceringsklarering |
| PM-035-B | Collage och ikonriktningar | planned | PM-035-A | R | Granska designvarianter och mobilbildspråk | Klarerat material; separat faktisk preview |
| PM-035-C | Designrekommendation och godkännande | planned | PM-035-B | R | Bedöm layout och föreslå designval | Ägarbeslut och eventuell implementation |
| PM-036-A | Kartlägg befintlig dispositionsrutin | planned | — | R | Inventera dispositionsrutin och offentliga exempel | Inga nya externa data eller grants |
| PM-036-B | Dokumentera förslagens livscykel | planned | PM-036-A | R | Granska statusövergångar och syntetiska fall | Faktiska ägardispositioner separat |
| PM-036-C | Bedöm dashboarduppföljning och acceptans | planned | PM-036-B | P | Utforma testfall för dashboard och spårbarhet | Implementering/liveacceptans separat |
| PM-037-A | Inventera befintliga resurs- och budgetmodeller | partial | — | R | Inventera dokumenterade resurskällor och luckor | Verklig privat kostnads-/usageevidens |
| PM-037-B | Gemensamt kontrakt för resursuppskattning | planned | PM-037-A | R | Definiera kontraktsfält, enheter och unknown | Verifierad nivå och mätbasis |
| PM-037-C | Integrera uppskattningar i projektledaren | planned | PM-037-B | P | Utforma parser-/render-/staletester | Faktisk integration och auth-acceptans |
| PM-037-D | Faktisk förbrukning och avvikelseuppföljning | partial | PM-037-B | P | Granska befintligt syntetiskt mätprov och mätkontrakt | Oberoende attest och produktionsintag |
| PM-037-E | Prognoser och kalibrering | planned | PM-037-C, PM-037-D | R | Skissa prognosmodell utan påhittade värden | Verifierad historik och beroenden |
| PM-037-F | Beslutsstöd för AI-arbetsfördelning | planned | PM-037-D, PM-037-E | R | Jämför beslutskriterier för AI-arbetsfördelning | Verifierad kompetens/kostnad och separat delegation |
| PM-038-A | Inventera befintlig prioriteringsmodell | planned | — | R | Inventera befintligt planeringskontrakt och denna matris | Verklig inventory-/dashboardparitet |
| PM-038-B | Grundprioritet, aktuell prioritet och arbetsfaser | planned | PM-038-A | R | Specificera genomförbarhet skild från prioritet | Ägaracceptans av kontrakt |
| PM-038-C | Resursbaserat prioriteringsunderlag | planned | PM-038-B | R | Koppla miljökrav till verifierad resursbasis | Okänd kostnad får inte ge downgrade |
| PM-038-D | Veckovis och händelsestyrt förslag | planned | PM-038-B, PM-038-C | P | Utforma read-only veckoreplay med miljöfilter | Färsk komplett inventering och separata triggers |
| PM-038-E | Prioritetslås, godkännande och historik | planned | PM-038-D | P | Utforma revisionsbundet beslut/lås/freshnesstest | Verklig behörig ägardisposition och hållbar historik |
| PM-038-F | Projektledarens vy och veckans fokus | planned | PM-038-E | P | Specificera miljöval och filter i befintlig dashboard | Separat schema/parser/UI och auth-acceptans |
| PM-038-G | Testa historiska och syntetiska planeringsscenarier | planned | PM-038-F | P | Utforma syntetiska scenarier för profilbyte, blockers och 75/25 | Separat testimplementation och liveacceptans |

### Verifiering och fortsatt arbete

Read-only jämförelse av samtliga strukturerade delmåls-ID: 73/73 unika, motsvarande 17 grupper. Status samt deklarerade beroenden kopieras från källraderna, alla verified/blocked-rader behålls separat; kategorierna är manuella rekommendationer för avgränsade moment, inte uppmätt tillgänglighet. Ingen kod, parser, policy, prioritet, datakälla, schema, kostnad, drift, behörighet eller backloggstatus ändras. Ingen ny test-/workflowdispatch eller privat arkivläsning. Kontrollera alltid färsk main och aktuell PR-samordning före nästa uppdrag.

Publiceringsbedömning: 23 observerade öppna PR, samtliga observerade fillistor lästa, nio äldre överlapp endast central handover, ingen observerad ny matris-/handover-överlappning efter #2254. Census är observationsbaserad, inte atomisk reservation; gammal PR är inte bevisat inaktiv. REVIEW, inte merge-mandat. Unik handover-append på ny bas, ingen tidigare rad ändras. AI-inkorg: observerad öppen issues-listning utan matchande AI-REVIEW-titel, isolerade incoming main innehåller README, fem öppna inlämnings-PR; ingen innehållsreview eller disposition i detta scope.

Nästa inkrement efter ägarmerge: läs befintlig PM-038 parser/inventory-/UI-kontrakt på aktuell revision och utforma avgränsad syntetisk projection-fixture för miljöprofil, per-moment capability och orsak, enbart rådgivande. Testa profilbyte, okänd miljö/kapacitet, blockerare, ofullständigt beroende, P0/grundprioritet, lås och 75/25 utan faktisk mutation. Separat beslut före integration i produktionsdashboard.


## 2026-12-25 – PM-038-DEVICE-PROJECTION-001: rådgivande syntetisk miljöprojektion efter #2266

Robert ber fortsätta från mobil och efterfrågar befintlig app-webblänk. #2266 verifierad main `b5e2e6dc0aed8e40f229bc44febdd8988fe1d71c`; PR/main UI 51783835323/51785163659 (160089249386/160093532646), raw huvudsvit 263/263 och SQLite 31/31, fail 0; source probe 51783835347/51785163684 success. Pages build/deploy [51785161542](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51785161542) på exakt merge success, jobs 160093531582/160094035426/160094035456. Befintlig [Skogssikt-webbapp](https://dahlinrobert-lgtm.github.io/Skog/skogskoll/) dokumenterad och Pages `docs/skogskoll/index.html` läst (blob fabd0d454e5e195c6d05d1b5b55181c258a0a312; inte hela sourcefilen byteidentisk). Ingen verklig browser-/auth-/kundacceptans. PM035 separata portal fortsatt offline och HOLD, ingen ny publicering. Byter arbetsmoment till befintlig P1 PM-038-A/B/C/F/G utan att ändra status/prioritet eller utropa PM021 färdig.

Ny ren test-only `tests/fixtures/pm038_device_projection.py`: konsumerar redan parsad backlogg och befintligt `weekly_review`-format, ingen konkurrerande parser eller datakälla. Revision, explicit moment-ID/krav/data-klass/källreferens/observerad-giltighetstid, manuell profil mobile/work/other/home/unknown, tri-state job-policy och separat AI-tillgång/scope. Ej autentiserade eller empiriskt verifierade inputs. Exakt täckningskontroll av ingående planeringsrader; alla delmål kvar med original planning-entry och tydliga olösta beroenden; endast explicit verifierat icke-ambiguous delmål kan lösa delmålsberoende, Fxx/hela uppgifter kvar olösta. Okänd/stale/future/revisionsavvikande eller ambiguös bedömning ger unknown; en felaktig eller inkomplett katalog HOLD, inga rader. Blocked/verified bevaras med separat ursprungsstatus; moment kring dem unknown, inte ny blockorsak. Oinlagda moment coverage unknown. Inga nya prioriteringar, ranking, låsändringar eller dispositions-/historikoperationer; befintlig veckoplanering/owner decision engine kvar auktoritativ, ingen aktiv integration.

`ready_for_review` betyder endast möjlig granskning/förberedelse med givna syntetiska premisser, aldrig utförandemandat. Jobbdator med okänd policy conditional, nekad policy väntar; privata data/lokalvärd får inte ready från mobil/jobbdator/annan. Även hemdator kräver separat privat access/scope; live/provider/browser endast conditional separat värdgrind, inte tillåtelse att köra från enheten. Okänd/obetrodd annan dator endast offentlig läsning där uttryckligt public_underlag, ingen inloggning. AI-miljö separat; tillgänglig och granskad scope krävs för AI-förberedelse. Beroenden olösta ger högst conditional. Inga automatiska 75/25-defer eller antagna kostnader. En extern evidence-/freshness-beslutskedja återstår; caller-supplied validity är inte attest. Inga data, resurser, privata filer, credentials eller autoritetsflaggor ändras.

Verifiering: Python standardbibliotek `python -m unittest discover -s tests -p test_pm038_device_projection.py -v` 10/10 lokala metoder PASS, compile PASS. Tillfälliga mutationer (släppt job-policy, släppt momentfärskhet, falskt execution_authorized) avvisades, original återställt. Faktiska PM-repots read-only parser/weekly review hämtade från main `e1a43646fe5ecb1b4f0ca763e7ef61e1ccfa0fb1`: project_backlog blob d9a1b96e9446547d062f593721ecd5d9536268a2, weekly_planning blob 932f6992f3e243e834bfe331abb98942ffc96e59. Exakt offentlig Skog-backloggblob 40cf15d7ff9e6a93807b8b2992f89eea361ccb55 (17 tasks/73 delmål) parsad lokalt, syntetisk tids-/inventory-wrapper 2026-12-25T12:30Z (inte faktisk publicerad inventory). Weekly review 55 unassessed, 14 ambiguous, 2 verified, 2 stale; ingen ny bedömning eller kandidat. Fem profilreplayer med två uttryckligen syntetiska public_read-moment, 73/73 planeringsrader oförändrade i varje profil. PM-025-A public_read: mobile/other/home ready_for_review, work conditional, unknown unknown; PM-038-A stale ger unknown på alla. 71 odokumenterade moment coverage unknown, ingen verklig inventory, dashboard, auth eller verifierad arbetsgivarpolicy. Ingen kopiering av PM-repots kod till Skog eller ändring av PM-repot. AI-inkorg observerad: inga öppna issues med AI-REVIEW-titel i Skog, tidigare incoming-utkast 001 + README och fem äldre externa gransknings-PR, ingen ny disposition.

Preflight REVIEW 23 observerade öppna PR, nio äldre handover-only overlap, inga aktuella observerade överlapp; census ej auktoritativt komplett. Två test-only filer och två unika dokumentappend, inga tidigare rader ändras. Nästa: verifiera ny PR/main, separat ägarval före eventuell PM-repo schema/parser/dashboard-integration; alternativt befintlig P1 PM-025-A arbetsmoment som kan förberedas från mobil, med ny main/preflight. Ingen auto-merge eller nya live-/workflow-/behörighets-/kostnadsåtgärder.
