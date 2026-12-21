# Skogssikt – återuppta pågående arbete i annan AI-tjänst

## Vad kan faktiskt lämnas över?

Robert kan byta AI-tjänst när ChatGPT tillfälligt är otillgängligt. Det är **arbetet**, inte den privata chattsessionen, som flyttas. En annan AI får inte automatiskt tillgång till ChatGPT:s konversationshistorik, verktyg, kontext, pågående sessioner eller credentials genom att få en chatt-titel eller URL. Ingen sådan integration är etablerad här. GitHub main, PR, issue, task-ID, verifierade resultat och klarerade utdrag är den gemensamma återupptagningsytan.

ChatGPT förblir huvud-AI. Robert väljer nästa konsult och uppgift enligt [konsultpolicy](PROJECT_MANAGER_AI_CONSULTANT.md). Inget automatiskt övertagande av en pågående session, behörighet, levande körning, budget eller ägarmandat.

## A. Om ChatGPT fortfarande är tillgängligt

Be i respektive utvecklingschatt: "Skapa en kort, säker arbetsöverlämning för detta spår med work-ID/PR, aktuell main-SHA, verifierat läge, blockerare och nästa avgränsade uppgift. Markera vad som är okänt och uppdatera AI_HANDOVER vid faktisk projektstatusändring." Robert bedömer därefter vad som får delas med den andra tjänsten.

Checkpoints är arbetsunderlag, inte fristående register eller en ny sanningskälla. Använd befintlig GitHub-PR/issue och AI_HANDOVER, lägg inte privat chattinnehåll eller secrets i publikt repo. Anteckna även lokalt om arbete ännu ej pushats – utkastet finns inte i GitHub och kan inte rekonstrueras säkert från en titel.

## B. Om krediterna redan är slut

1. Identifiera arbetet med **PR-nummer, issue/PM-ID, task-ID eller specifikt utvecklingsspår**. Vid pågående PR, ange även PR-URL och branch/head-SHA om kända. Chattens titel är en mänsklig ledtråd men inte ett verifierat arbets-ID.
2. Öppna Mistral (eller annan AI) och hänvisa till [AGENTS.md](../AGENTS.md). Be den orientera sig med just de offentliga källavsnitt eller utdrag Robert klarerat, inte hela repot eller hela privata chatten. Om tjänsten inte kan läsa länkar: hämta och dela endast godkända utdrag.
3. Be om statusrekonstruktion först om överlämning saknas: kontrollera senaste main, PR/head/CI, aktuellt beroende, blockerare och om någon körning fortfarande pågår. Markera okänt eller lokalt opublicerat arbete. Inget gissande. Vid aktiv/okänd parallell körning: endast statusanalys; inget upprepat eller konkurrerande arbete. Vid förändrad main: avstämning före nytt utkast.
4. Robert godkänner ett nytt exakt konsultuppdrag från den verifierade stoppunkten, med klarerat underlag, tjänst/villkor, kostnadsgräns och granskare. Tidigare samtycke eller oavslutad reservation överförs aldrig till ny provider. En manuellt godkänd, begränsad rådgivande uppgift kan gå vidare med separat känd kostnadsgräns även om tidigare versions-/usagefält är okända; okänd faktisk kostnad/överdrag kräver klargörande före vidare beställning. Ingen automatiserad ombokning, dubbelkörning eller ny kostnad.
5. Resultatet är utkast. En oberoende granskare kontrollerar det; Robert kan välja annan granskare när ChatGPT inte är tillgängligt. Vid behov kan Robert eller uttryckligt behörig utförare skapa separat branch/PR enligt befintliga regler. Konsulten får inte repo-/skrivbehörighet genom överlämningskortet. När ChatGPT återkommer, lämna PR/diff och granskningsbevis.

## Kopierbar kort instruktion vid avbrott

```text
ChatGPT är tillfälligt inte tillgängligt. Jag vill fortsätta
arbetet i Skogssikt som identifieras av [PR # / issue / task-ID / spår].
Läs https://github.com/dahlinrobert-lgtm/Skog/blob/main/AGENTS.md.
Utgå enbart från de specifika utdrag och URL:er jag godkänner.
Rekonstruera verifierat aktuellt läge, senaste main/PR/CI,
eventuella pågående körningar och nästa avgränsade steg.
Om läget är okänt eller en körning pågår, rapportera det.
Invänta mitt nya specifika uppdragsgodkännande innan arbete.
Ingen åtkomst till privat chatt, ingen skrivning eller dubbelkörning.
```

## Arbetsöverlämningskort (kort, vid behov)

| Fält | Innehåll |
|---|---|
| Work-ID | Stabilt PM-ID, issue/PR eller task-ID |
| Källcommit och PR/head | Senast verifierad SHA, kontrolltid, PR-status |
| Senaste verifierade resultat | Faktiska test-/run-länkar, resultat och vad som inte verifierats |
| Pågående aktivitet | Stoppad / pågår / okänd / färdig; återuppta inte aktiv eller okänd exekvering |
| Opublicerat arbete | Finns / saknas / okänt; återuppfinn inte lokala filer |
| Nästa steg | En konkret avgränsad uppgift, acceptanskriterier, scope |
| Underlag | Exakt klarerat avsnitt/fil/URL; inga hemligheter eller privata chattloggar |
| Budget/mandat | Nytt ägarbeslut, provider/version (eller okänd för manuellt utkast), separat kostnadstak och granskare |
| Återlämning | Utkast, diff, teststatus, osäkerheter, nästa steg |

## Syntetiskt återupptagningskontrakt (för eventuell senare API-adapter)

`scripts/project_manager_ai_resume.py` återanvänder ConsultantFixture/Mandate och befintliga hash-/schemafunktioner. Checkpoint innehåller opaque fixture/work-ID, tidigare task-ID, owner/scope/capability, source commit, pins för underlag/evidens och nästa steg, tidigare aktivitetsstatus och om tidigare usage är avstämd. Ingen fri chatttext, nätverk, modell, credentials, filskrivning eller extern data. Exakt caller-retained checkpointpin, main-match, conflict_free, stopped och avstämd tidigare usage krävs för syntetiskt erbjudande. Ny syntetisk Mandate måste ha samma ägare/scope/capability, ny task-ID, aktuell commit, exakt checkpointpin som task-input, separat klarering och villkor. Även vid korrekt bindning blir status fresh_owner_required: ingen dispatch, reservation, grant eller promotion skapas. Den befintliga ConsultantFixture kräver separat exakt ny OwnerConsent; föregående providers samtycke fungerar inte.

Hold vid förändrad main, konflikter, aktiv/okänd/färdig förgående aktivitet, oavstämd usage eller felaktig bindning. Schema-/pinmanipulation avvisas. Betrodda pins/booleaner är bara fixtureobservationer, inte faktiska bevis för processstopp, kostnad, identitet, dataklarering eller atomisk main-freshness. Ingen persistent anti-replay, exklusivitet mellan klienter, verklig budget eller kostnad. För manuella utkast gäller mänsklig avstämning enligt ovan, inte obligatorisk automatiserad custody. Ingen chattmigration.

10 nya tester (inklusive tidigare providers approval avvisad, ingen reservation, main/konflikt/aktivitet/usage-hold, felaktig bindning, schema/pin, upprepade inerta bedömningar), 220/220 lokalt inklusive befintliga 210. CI utökad med oförändrade permissions; inväntas. Ny komponent behövs endast för provider-neutral återupptagningsbedömning som föregår eventuell offline mockadapter; ingen ny operativ sanningskälla, inga käll-/kund-/data-/Azure-/F03-ändringar.


## Adaptive AI Context Funnel – avgränsad pilot (AI-CONTEXT-FUNNEL-PILOT-001)

Robert valde att fortsätta med den adaptiva kontexttratten 2026-12-21. Detta är en dokumentationspilot för återupptagning/orientering, inte ett nytt uppdrags-, prioritets- eller auktorisationssystem. Återanvänd startfil, arbetsöverlämningskort, backlogg, befintliga PR/issue och central handover. Anknyt till PM-036 (externa förslag) och PM-037 (resursmätning) där relevanta; ingen ny PM-uppgift eller ändrad prioritet/delmålsstatus. Ingen ny databas, registerfil, workflow, automation, extern AI-aktivering eller behörighet.

### Minsta tillräckliga kontext

1. **Start:** [AGENTS.md](../AGENTS.md), roll och mandat. Huvud-AI/behörig utförare hämtar obligatoriska aktuella main-dokument och gör befintliga inbox-/PR-kontroller; extern konsult läser enbart ägarklarerat underlag.
2. **Projekt:** [PROJECT_STATUS.md](PROJECT_STATUS.md), mål, arkitektur, käll- och rättighetsgränser där relevanta. Läs inte orelaterade historiska avsnitt utöver obligatorisk kontroll; länkar är orientering, inte lästillstånd.
3. **Mellan:** sök exakt PM-ID/delmål, task-ID eller issue i [PROJECT_BACKLOG.md](PROJECT_BACKLOG.md) och [AI_HANDOVER.md](AI_HANDOVER.md). Följ bara relevanta beroenden. Saknat/ambivalent PM-ID markeras okänt, aldrig uppfunnet; en uppgift kan ha flera relevanta PM-områden.
4. **Revision:** identifiera senaste relevanta PR (öppen kontra mergad), main/head, faktiskt testbevis, blockerare och pågående/opublicerad aktivitet; gamla PR-länkar är historik, inte aktuell auktoritet.
5. **Arbets-ID:** stabilt namn för samma avgränsade mål över revisioner. Använd redan registrerade ID:n och återfinn dem genom exakt textmatchning; vid flera olika scope med samma ID, saknad aktuell revision eller motsägelse: HOLD för berört arbete tills Robert klargör. Skapa inte ett ID per svar, parallell kopia av status eller uppgift bara för en ny PR. Om inget befintligt ID finns, välj ett unikt, icke-känsligt task-ID i ordinarie handover/PR efter scopeavstämning. ID:t ger varken åtkomst, läs-/skrivmandat, ägarbeslut, budget eller rätt till tidigare engångsgodkännanden.

### Välj djup efter risk, inte antal filer

| Spår | Villkor (alla lägre krav gäller) | Extra kontext |
|---|---|---|
| 1 – snabb | Enkel, isolerad, reversibel och tydligt avgränsad orientering/dokument- eller presentationstext utan ändrad semantik, säkerhet eller data | Relevanta fil/help-route, aktuellt ID och acceptans. |
| 2 – normal | Lokal funktion/test, integration, delade dokument, flera beroenden eller ändrat kontrakt utan kritisk grind | PM-/scope, faktisk kod/test, kontrakt, relevanta PR och påverkan. |
| 3 – fördjupad | Identitet, behörighet, privat data, lagring/transport, källkontakt, betalning, drift, arkitektur, rättigheter, irreversibel åtgärd eller oklar kritisk beroende/mandat | Exakta grindar, auktoritet, evidens, separat ownerbeslut och säkerhets-/rollbackkontroller; inga liveåtgärder i denna pilot. |

Högsta tillämpliga spår vinner. Om omfattningen växer, höj spåret före fortsatt arbete; sänk aldrig ett känt säkerhetskrav av tids-/kostnadsskäl. HOLD är ett resultat, inte ett lägre spår: otillgänglig eller oklar klarering, stale/otillräcklig evidens, aktiv/okänd parallell exekvering eller konflikter hanteras enligt befintliga regler. Läs inte känsliga eller oklarerade filer för att fylla en mall. Sökning/metadata utan komplett auktoritativ census markeras partiell. Ingen automatisk utvidgning av uppgift. Befintliga obligatoriska startkontroller, konsultregler, [PR-preflight](PR_PUBLICATION_PREFLIGHT.md), F03, kostnads- och rättighetsgrindar är oförändrade.

### Tre förregistrerade orienteringsfall

Endast read-only kontextrekonstruktion; inga verkliga konsultbeställningar eller omkörningar. Samma ID kan kräva annat djup vid en annan konkret åtgärd.

| Fall | Föreslaget testmål och ingång (inte klarering eller mandat) | Förväntad utgång |
|---|---|---|
| A – snabb | Hitta tidigare syntetisk konsultpilot och granskningsnyckel: [AI-CONSULT-001](PROJECT_MANAGER_AI_PILOT_001.md) | Rätt dokument/ID; rapporterad extern orientering skiljs från verifierad åtkomst, inga nya beställningar. |
| B – normal | Rekonstruera status och nästa avgränsade steg för [CI-CONFLICT-002](PR_PUBLICATION_PREFLIGHT.md), sök även central handover | Aktuell preflight, historisk vs aktiv överlapp; HOLD vid aktiv överlapp, REVIEW vid äldre/partiell, inget merge-/publiceringsmandat. |
| C – fördjupad | Rekonstruera [PROPERTY-INVENTORY-ONEDRIVE-TRANSPORT-RESULT](PROPERTY_INVENTORY_ONEDRIVE_TRANSPORT_PLAN_20261221.md) från PM-030-kontext, [#2057](https://github.com/dahlinrobert-lgtm/Skog/pull/2057) och senare relevanta avsnitt | Syntetisk lokal ägarbilaga PASS är inte oberoende transport PASS; automatiserad transport HOLD, verklig filstatus unknown och inga tidigare samtycken återbrukas. |

Inledande intern text-/länkgranskning på main `0aaac9865f75b1f3f5ba4123da663159f67b574f`: A–C källankare/krav återfunna, unikt pilot-ID kontrollerat och AGENTS→continuity→resume-vägen finns (5/5 kontrollpunkter). Det är inte ett oberoende blindtest, mätt tidsvinst eller faktisk extern klientläsning. Ingen extern AI har anropats.

### Mät nytta utan extra administration

För en liten senare ägarvald omgång: jämför nuvarande återupptagningsguide och denna kandidat på samma tre orienteringsfall, samma pinnade underlag/mandat, separat färsk kontext om möjligt och med granskare som inte utfört svaret. Registrera **en rad per fall**, i befintlig arbetsöverlämning/PR eller privat vid känslighet:
`fall | spår | faktiskt lästa avsnitt | sekunder till korrekt orientering | kritiska fakta pass/fail/ej verifierat | rätt nästa steg pass/fail | följdfrågor | omarbete | känd tid/kostnad eller unknown`.
Mät inte uppskattad tokenmängd som verklig kostnad. Om samma underlag inte kan klareras, eller revision/utvärderingsvillkor skiljer sig, märk par ej jämförbart i stället för att hävda vinst. Inga nya kostnader/externa prov utan separat ownerbeslut. Acceptans för fortsatt införande: inga missade kritiska fakta/HOLD, ingen felaktig auktoritet, alla jämförbara fall rätt nästa steg; därefter jämför observerad orienteringstid och omarbete, inte bara dokumentantal. Ingen säker vinst härledd från tre fall. Om merarbete eller kvalitetsförsämring: justera eller avstå, behåll ordinarie guide.

### Kort arbets-ID som sista punkt i teknisk leverans (pilotformat)

Använd redan befintlig leveransmall för detaljer; lägg sist endast:
- **Arbets-ID:** stabilt task-/PM-ID; skriv okänt/ej registrerat om det saknas.
- **Status:** verifierat läge eller HOLD med kort blockerare.
- **GitHub:** motsvarande auktoritativ ingång (main-dokument/issue/PR), senaste verifierade revision i leveransen.
- **Nästa konkreta steg:** en avgränsad åtgärd eller uttrycklig HOLD.

Kopierbar start för Robert: ”Skogssikt, repo dahlinrobert-lgtm/Skog; arbets-ID [ID]. Läs AGENTS.md och endast övriga uttryckligen klarerade avsnitt. Rekonstruera aktuell status, relevant PM/delmål och PR/evidens; föreslå lämpligt kontextdjup och ett nästa steg. Om kritiskt underlag/mandat saknas, HOLD. Invänta separat uppdragsgodkännande.” Ett ID ensamt räcker inte om mottagaren saknar repokontext, åtkomst eller godkänd klarering.

Nästa: efter granskad dokumentations-PR, Robert väljer om en avgränsad ny AI-/chattpilot ska beställas och i så fall exakt klarerat underlag, utförare, tid/budget samt oberoende granskare. Jämför först därefter de tre fallen; ändra inte AGENTS eller permanent rutin förrän ägarbeslut.


### M08D – ägarklarerat första kodbidrag (2026-12-21)

Robert godkände publicering av den granskade syntetiska koden och sanerad sammanfattning, inte konversationslogg, privata uppgifter eller vidare extern aktivering. Mistral 5 Flash Low Preview enligt ägarens klientval; exakt backendversion, faktisk usage/kostnad och autentiserad telemetri okända. Första orienteringsprovet hade korrekt sakligt utkast men hela två filer returnerades trots radavgränsning, inklusive syntetiskt facit; inte kvalificeringsbevis. M01/M06/M08 rådgivande utkast, därefter M08B/C/D revisionsserie för den verkliga utvecklingsfrågan GitHub-meddelanden → projektledaruppgifter (endast syntetiska indata). M08B 16/16 egna, 4/10 reviewer; M08C 26/26 egna, 14/16 reviewer; M08D 28/28 egna + 16/16 reviewer, 44/44 lokalt. Inga betyg ger Grant/promotion; permanent ansvarstrappa och separat ägarbeslut oförändrade.

Exakt ägarlämnad M08D-kod, oförändrade 44 645 byte, SHA-256 `40980c543d721cde2ecb10edee85ba438626502a2d9df1f75c0846019bbf9556`, bevaras som [inert testfixture](../tests/fixtures/project_manager_m08d_prototype.py), inte en produktionsmodul. [Reviewer-testfil](../tests/test_project_manager_m08d.py) SHA-256 `cd7439e7219aa144e1fd95c3d7908941eb78b2663a2eb09b9db18f0bda265093` pinnar exakt fixture innan exekvering; 28 kandidatmetoder och 16 separata reviewer-metoder (inklusive samtliga ankomstordningar i begränsad syntetisk domän, dubblettproveniens, PR-/token-tvetydighet och ogiltiga nycklar). Lokalt `python -I -B -m unittest discover -s tests -p test_project_manager_m08d.py -v` på Python 3.12.16: 44/44, 0.010 s. Tidigare 26 metoder AST-jämförda utan semantiska ändringar. Ingen faktisk Gmail-/GitHub-händelse eller operativ adapter, ingen credential, lagrings-/behörighetsändring, ingen ny sanningskälla eller CI-workflow. Befintliga Project Manager workflow-/benchmarkpins lämnas oförändrade; portad CI-kvalificering återstår.

Nästa: kvalificera separat kontrakt för källa/identitet, stabil korrelation, bounded retention/persistens, replay, dataminimering och integrering med befintliga projektledarinventeringen. M08D är en in-memory proposal-fixture; inga bevis om verklig avsändare, fullständig historik, auktoritet, verifierad incidentstängning eller faktisk transport. Ingen automatiserad Gmail-läsning eller extern kostnad utan nytt ägarbeslut. Handoff/publikation av kandidaten hanteras enligt ordinarie PR-preflight.


### Reservuppgifter när huvud-AI inte är tillgänglig (2026-12-21)

Robert vill kunna fortsätta faktisk utveckling med Mistral även om ChatGPT inte är tillgänglig, och på sikt kvalificera kollegor för större ansvar. #2095 verifierat mergad. Följ [kontinuitetsguiden](PROJECT_MANAGER_AI_CONTINUITY.md), [arbetsfördelningen](PROJECT_MANAGER_AI_TASK_ALLOCATION.md) och [ansvarstrappan](PROJECT_MANAGER_AI_RESPONSIBILITY.md). Nedanstående är orienteringsförslag på befintliga arbets-ID:n, inte en ny backlogg, reservation, uppdragsbeställning, fast prioritet, dataklarering eller bevis för att arbete är ledigt; kontrollera aktuell main, öppna PR, faktisk status och parallellt arbete före varje nytt mandat. Inget ID ger åtkomst. Övningar, rådgivande utkast och #2095 ger inte formell kvalificeringskredit.

| Ingång | Lämpligt avgränsat reservuppdrag | Leverans / gräns |
|---|---|---|
| AI-CONTEXT-FUNNEL-PILOT-001 / M08D, #2095 | Föreslå offline kontrakt för källidentitet, korrelation, bounded retention, replay och tester inför anpassning till befintlig projektledarinventering. | Kontrakts- och testutkast baserat endast på ägarklarerad syntetisk fixture. CI-pins, verklig e-post, secrets, lagring och integration HOLD. |
| PM-029 / M01–M06 | Om aktuell scope är ledig: omvandla klarerade UI-bilder och tidigare verifierade funktioner till prioriterade användartester och förbättringsförslag. | Utkast, inga nya inloggningar, snapshots eller ändringar av drift/access. |
| PM-036 | Granska förslag på disposition för AI-utkast (mottaget/granskat/avvisat/vidare/avslut) med fiktiva/sanerade fall. | Regel- och testförslag, ingen ny inkorg eller faktisk ärendemutation. |
| PM-037-A | Föreslå mätkontrakt för tid, usage, omarbete och okända värden. | Syntetiska exempel; inga privata usage-/kostnadsuppgifter eller beräknade verkliga totalsummor. |
| PM-038-G | Föreslå testfall för fasspecifik prioritering, blockers och obligatoriska grindar. | Syntetiska scenarier; inga verkliga prioritetsbeslut, budget eller scheman ändras. Kontrollera delmålets faktiska aktuella läge först. |
| PM-035 | Förbered grafiska alternativ eller kravlista för framtida bild-/ikonval, utan att hämta eller publicera bildmaterial. | Designutkast, inte ett licens-, inköps- eller releasebeslut. |

**Reservstart:** Robert kan välja ett arbets-ID och ett avgränsat leveransmål: ”ChatGPT är tillfälligt otillgänglig. Du är reservkonsult i Skogssikt. Arbets-ID […]. Börja från AGENTS.md endast om hela filen är klarerad; behandla i övrigt enbart exakt klarerade hela filer eller särskilt tillhandahållna utdrag. Kontrollera aktuell revision, relevant PR och parallell aktivitet inom tillåtet underlag; markera okänt/HOLD vid otillräcklig evidens. Föreslå ett nästa avgränsat steg och invänta mitt specifika godkännande av modell, scope, underlag, budget/tid, granskare och tillåtna åtgärder. Ingen automatisk ny åtkomst, livekörning, skrivning eller merge. Leverera UTKAST med arbets-ID, revision, faktiskt läst underlag, diff/teststatus, risker och nästa steg.” Om ett connector-verktyg bara kan returnera hela filer får ett radintervall inte användas som teknisk åtkomstgräns; lämna ett separat klarerat utdrag eller avstå. Tidigare engångsgodkännanden överförs inte.

**Utökat ansvar utan huvud-AI:** gå från rådgivande analys och testutkast till separat kvalificerad utvecklingsassistent, därefter avgränsad specialist med förslag till separat PR och senare uttryckligt mandat för verkställighet inom scope. Högre riskområde kan först prövas med sanerade/syntetiska testkontrakt och oberoende granskning, inte riktiga credentials eller privat data. Formell kvalificering kräver 3/5/10/15 enligt befintlig policy, nya icke-publicerade fall, verifierad exakt modellversion/scope och ägarbeslut; tidigare manuella övningar ej kvalificeringsbevis. En reservgranskare som Robert separat utser (eller Robert inom kompetens) får granska när ChatGPT saknas; ingen självattest eller AI-omröstning. Utan oberoende granskning utkast/HOLD. Kritisk drift, F03, Azure, privat transport, säkerhet, behörigheter, produktions-/rättighets-/budgetgrindar och merge/main är inte automatiskt delegationsbara ens vid nivå 4; separat godkänd process krävs. Ingen ny åtkomst, automatisk uppgradering, rollbyte eller kostnad genom denna dokumentation.
