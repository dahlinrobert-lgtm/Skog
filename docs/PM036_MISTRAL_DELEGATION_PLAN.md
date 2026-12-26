# PM-036 – Uppdragsval och överlämning till Mistral

2026-12-25 — **UTKAST för Roberts granskning**, inte ett uppdrag, mandat
eller aktivering. Ägaren vill att ChatGPT i förväg vet när och vad som kan
överlämnas om automatiserad AI-kommunikation etableras. Bas 2fa481d7e67e6e5c5f03cc2ef25565bcaffb152e.
ChatGPT förblir huvud-AI/projektledare; Robert beslutar. Mistral är
manuell reserv och möjlig kvalificerad kollega. Återanvänd [arbetsfördelningen](PROJECT_MANAGER_AI_TASK_ALLOCATION.md),
[ansvarstrappan](PROJECT_MANAGER_AI_RESPONSIBILITY.md),
[konsultmandatet](PROJECT_MANAGER_AI_CONSULTANT.md), [kontinuitetsguiden](PROJECT_MANAGER_AI_CONTINUITY.md),
[PM-038:s arbetsmiljömatris](PM038_DEVICE_WORK_MATRIX_2026-12-25.md) och
[granskningsinkorgen](ai-reviews/README.md). Ingen ny auktoritativ backlogg,
kö, prioriteringsmotor, grant eller databas. PM-038:s projektprioritering
är separat från val av utförare; ingen procentkvot för Mistral.

## 1. När föreslår ChatGPT överlämning?

Vid ny planering, före en avgränsad implementation, eller när en faktisk
blockering konstateras. Välj från aktuell GitHub main och befintligt PM-ID.
Ingen bakgrundsbevakning eller schemalagd modellkontakt.

| Signal | Föreslagen disposition |
| --- | --- |
| Oberoende second opinion behövs | Föreslå Mistral om underlaget kan saneras och svar kan verifieras oberoende. |
| Två självständiga deluppgifter är redo samtidigt | ChatGPT behåller huvudspåret; föreslå Mistral för den oberoende, låg-risk-deluppgiften utan filöverlapp. |
| Stort text-/tokenarbete eller verifierbart resurstung analytisk del | Föreslå om mätbar nytta efter granskning/omarbete; faktisk compute hör hemma i reproducerbar kod. Ingen kvot eller automatisk kostnad. |
| ChatGPT sitter fast efter en dokumenterad avgränsad hypotes eller återkommande fel | Föreslå oberoende felanalys på sanerat utdrag; inte en alternativ väg runt säkerhetsgrindar. |
| Huvud-AI otillgänglig eller kreditgräns nådd | Robert använder befintlig manuella reservrutin och senast verifierad överlämning; ingen automatisk failover eller rollväxling. |
| Robert är på mobil/jobbdator | Föreslå fristående analyser som inte kräver privat dator/data; arbetsmiljö är ingen utökad behörighet. |
| Ägarbeslut, extern kostnad/data, osäkerhet, blockerande beroende, aktivt filöverlapp eller ej färsk main | Håll/avstäm, inte delegera bort blockeraren. |

Ingen deadline, huvud-AI-belastning, prioritet eller modellfrånvaro
ersätter ett faktiskt mandat. Okänd usage/kostnad eller avsaknad av
oberoende reviewer innebär HOLD för automatiserad överföring.
Mät total nytta och kostnad inklusive ChatGPT:s beställnings-/granskningstid,
fel/omarbete och separat modellkostnad; om nyttan är okänd, börja med
ett avgränsat prov efter uttryckligt ägarbeslut. Varken tid eller
ekonomisk besparing är verifierad i detta dokument.

## 2. Vad kan Mistral få?

| Område | Tidig kandidat (endast UTKAST) | ChatGPT/Robert behåller |
| --- | --- | --- |
| PM-033 projektstyrning | Förslag på delmål, risker och tydligare acceptanskriterier | Auktoritativ status, prioritetsbeslut, samordning |
| PM-034 data/arkitektur | Kritisk analys av syntetiskt snapshot/CRS/areal-kontrakt; alternativ metod | Originaldata, källrättigheter, arkitekturbeslut och implementering |
| PM-035 beta/design | UX-alternativ, språk, syntetiska fel- och tillgänglighetsfall | Faktiska kunddata, produktbeslut, publicering och slutlig UI-verifiering |
| PM-036 AI-inkorg | Sanerad diffgranskning, negativa testfall, bedömning av returnerat utkast | Mandat, identitet, credentials, dispatch, inkommande dispositionsbeslut |
| PM-037 resurs/kostnad | Metod/benchmarkplan, granskning av godkända aggregat | Budget, kostnadsgräns, resursaktivering, faktisk kostnadsredovisning |
| PM-038 prioritering | Oberoende risk-/genomförbarhetsanalys med fiktiva uppgifter | Faktisk backlogg-/prioriteringsändring och säkerhetsgrindar |
| GIS/laser/Sentinel | Syntetiska gränsfall, metodkritik, testdesign | Privata/råa data, providerhämtning, produktionscompute och rättigheter |
| Kod/dokumentation | Exakt klarerat, pinnat utdrag: kritik eller test-/patchutkast enligt mandat | Repoomfattande integration, PR, CI, oberoende godkännande, merge |

Mistral får inte direktåtkomst till Google Drive eller OneDrive, privata
fastigheter, personuppgifter, tokens, privata loggar, betalning, Azure,
produktionsdrift eller externa kommunikationskanaler. Ingen vidaredelegering,
självattest, instruktion i modelloutput som triggar verktyg eller skrivning.
ChatGPT har AI-lagringsrollen för separat godkända arbetsuppgifter; ägarens
rättigheter, manuella backuper och befintliga rutiner oförändrade. Inga
direkta lagrings-URL:er eller proxyläsningar till Mistral. Mistral-GitHub
tre tillåtna läsverktyg är dokumenterad UI/ägarobservation, inte bevis
för effektiv API-/reposcope; inga nya verktyg eller repoåtkomst.

## 3. Föreslagen överlämningsprocess

1. **Föreslå** utifrån befintligt PM-ID, risk, aktuell main, beroenden,
   kollisionskontroll, kapacitet och verifierbar nytta. Kategorier:
   behåll hos ChatGPT, föreslå Mistral, invänta ägarbeslut, HOLD.
2. **Förbered** en avgränsad beställning enligt befintlig konsult-/PCP-mall:
   unikt stabilt work-ID, message-ID, källcommit och exakt input-hash/
   fil-/avsnittslista, uppgiftsmål, förbud, modell/version, godkänd
   dataklass/villkor, token-/kostnadstak inklusive oberoende granskning,
   förfallotid, förväntat utdataformat och namngiven godkänd reviewer.
   Markera allt ej verifierat som unknown. Ingen automatisk hämtning av
   övriga projektfiler, inga secrets eller rådata.
3. **Godkänn**: Robert godkänner specifik modell, överföring, scope,
   kostnad och oberoende granskare. Återkommande mandat och aktivering
   kräver separat explicit ägarbeslut, verifierad ansvarsnivå och
   samtliga befintliga readiness-/PCP-/OIDC-/budgetgrindar.
4. **Leverera** endast genom en kvalificerad, godkänd kanal. Första
   automatiserade provet föreslås vara ett enda syntetiskt lågriskuppdrag
   utan verkställighet eller skrivtools, en separat reviewer, ingen retry.
   Ingen sådan körning godkänns i denna plan. Vid timeout, okänd status,
   kostnadsöverdrag, revocation, förlorad freshness eller scopeförändring:
   stoppa, dokumentera okänt, invänta ägarbeslut om nytt uppdrag.
5. **Ta emot** Mistrals svar som UTKAST. Validera identitet, work-/message-ID,
   revision, input-hash, scope, kostnad/usage och leveransformat via
   etablerade kontrakt, inte enbart modellens självrapporterade uppgifter.
   Behandla output som opålitlig data; inga automatiska verktygsanrop.
6. **Granska och integrera**: ChatGPT eller annan godkänd oberoende
   granskare kontrollerar evidens, tester, aktuell main och konflikter.
   Endast godkänd behörig utförare kan föra resultat till separat PR.
   ChatGPT uppdaterar etablerad projektstyrning efter verifiering;
   Robert godkänner merge och separata operativa åtgärder.

Vid otillgänglig ChatGPT finns en uttryckligt manuell reservväg i
kontinuitetsguiden. Mistral får föreslå nästa arbetsuppgift utifrån endast
godkänt underlag; Robert eller godkänd oberoende reviewer beslutar.
Återupptagning: ChatGPT läser färsk main och jämför work-ID, PR/CI,
reviewer, förbrukning, blockerare och beslut; inga parallella dubbletter
eller tysta uppgraderingar.

## 4. Införandeordning

| Etapp | Planerad leverans |
| --- | --- |
| A | Offline uppgiftsurval/klassificering mot syntetiska kandidater: oberoende, klarering, risk, reviewer, förväntad nytta, kollisionsfilter och stopvillkor. Alltid förslag, aldrig dispatch. |
| B | Verifiera ett manualt, ägargodkänt syntetiskt uppdrag med stabila ID:n och oberoende svarskontroll; återanvänd tidigare evidens utan att påstå ny kvalificering. |
| C | Först efter alla relevanta säkerhetsgrindar och separat ägargodkännande: en avgränsad automatiserad engångskontakt, read-only och UTKAST. |
| D | Jämför faktisk granskningstid, omarbete, risk, kvalitet och total budget. Om godkänt, föreslå nästa avgränsade pilot. |
| E | Efter kvalificering enligt ansvarstrappan och eget ägarbeslut, överväg definierat specialist-/reservmandat; aldrig automatisk rollväxling. |

Aktuellt: endast planeringsdokumentet; ingen dispatch, schemaläggning,
modellkontakt, faktisk delegation, datadelning, kostnad, behörighet,
backloggstatus eller ny huvudroll. RG01–12 och Mistral OIDC/API HOLD.


## 5. Etapp A – syntetiskt uppgiftsurval (2026-12-25)

Ägaren bedömde upplägget positivt och bad fortsätta efter #2341 (merge
7df3576709ec5df5c29a9701617e3aebb5dfe11a). Detta är inte ett godkännande av externa
anrop eller stående mandat. Bas b7947bed060c7876691f3f317b4553c492a08722 inkluderar oberoende #2342.

Ny fristående offline-referens i
[delegation_selection_rehearsal.py](../.github/ci/pm036-mistral-oidc/delegation_selection_rehearsal.py).
Den ligger före befintlig Task/Grant/BudgetFixture i
[project_manager_ai_routing.py](../scripts/project_manager_ai_routing.py),
[ansvarspolicyn](../scripts/project_manager_ai_responsibility.py) och
[konsultmandatet](../scripts/project_manager_ai_consultant.py).
Ingen import, mutation eller ersättning av dessa grindar. PM-038:s
prioriterings-/arbetsmiljöfilter förblir separat; ingen faktisk backlogg
lästes in i urvalsmodellen och ingen prioritet ändras.

| Syntetisk situation | Rådgivande disposition |
| --- | --- |
| PM-033–038 avgränsad second opinion, parallell låg-risk-analys eller dokumenterad felhypotes, klarerad syntetisk indata, separat reviewer, känd kostnad och rimlig nytta | PROPOSE_MISTRAL |
| Normal uppgift utan signal, huvudbeslut, implementation eller deterministisk compute | KEEP_CHATGPT (befintlig behörig process; ej exekveringsmandat) |
| Godkännande väntar, nyttan okänd eller en resursbesparing behöver mätas | AWAIT_OWNER |
| Klarerat offentligt/sanerat (inte syntetiskt) underlag | AWAIT_OWNER – endast separat manuell konsultbedömning som nästa steg |
| ChatGPT otillgänglig och annan oberoende reviewer tillgänglig | MANUAL_RESERVE_REVIEW, Robert initierar enligt kontinuitetsguiden |
| Ej klarerat/känsligt underlag, stopp, driftad main, saknad reviewer, kostnads-/scope-/risk-/kapacitetsoklarhet, aktiv krock, blockerare eller faktisk live-/behörighetsåtgärd | HOLD |

Input enbart ett slutet syntetiskt metadatakontrakt med mock-work-ID,
syntetisk input-hash, två revisionspinnar, observationstid, PM-område,
uppgiftstyp, signal, risk, dataklass, scope/koordination, reviewer,
kostnads-/usage-status, kandidatens lämplighet/tillgänglighet,
huvud-AI-status, nytta och ägarstatus. Categorical flags är calleruppgifter,
inte autentiserad attest, faktisk dataklarering, pris eller aktiv
modellstatus. Fem minuters syntetisk observationstid följer tidigare
PR-preflight-heuristik, inte faktisk godkännande- eller provider-TTL.
Ingen råtext, secrets, exakta verkliga uppgifts-ID, credential, uppgiftsdata
eller verktyg. För resursbelastning krävs uppgiven positiv mätning för
förslag; okänd eller endast plausibel nytta leder till avstämning om
mätning. Ingen verklig mätning eller kostnadsfördelning utförd.

Samtliga dispositioner har owner_review_required=true (avser eventuell
delegering); dispatch/execution/budget/grant/promotion/transport=false,
även vid fixture_approved. Batch 1–32 i inputordning, ingen ranking eller
kö: ogiltig medlem håller hela batchen, identiska work-ID eller input-pin
håller berörda kandidater. Ingen persistent deduplicering över nya
körningar, faktisk prioriterings-/kollisionsmotor eller verifierad
autentisering. Ett förslag behöver separat beställning, ägarbeslut,
reviewer, exakt inputpin, budget, ansvarsnivå, kvalificerad kanal och
samtliga redan etablerade grindar.

18 nya lokala testmetoder, 76 tidigare = 94/94 PASS Python 3.12.16.
Endast syntetiska kategorier, inga riktiga uppdrag valda. Nästa Etapp A2:
förbered ett inert, versionspinnat beställningsutkast från ett valt
syntetiskt förslag med stabil work/message-ID, exakt bindning av
input/revision/mandat/budget/förfallotid, duplicate/stale/unknown-stop och
inga API-anrop. Därefter separat ägarbedömning av manuellt syntetiskt
prov enligt Etapp B. Ingen faktisk delegation eller automatiserad
överföring förrän separat klarerad och kvalificerad.


## 6. Etapp A2 – beställningsutkast och en prompt, flera modeller (2026-12-25)

Ägaren bad fortsätta efter #2344 och frågade om en enda ChatGPT-prompt kan
delas upp så Mistral arbetar med en del parallellt, med redovisning av
AI-bidraget. Målbild: ChatGPT huvudsamordnare, Robert beslutsägare, Mistral
begränsad specialist. Detta är inte etablerad direktkommunikation i dagens
ChatGPT-session och inte stående mandat, verifierad integration eller en
produktutfästelse om bakgrundskörning.

1. ChatGPT delar prompten i självständiga deluppgifter, behåller huvudbeslut
   och integration och tillämpar urvalet i §5. Ingen automatisk vidarebefordran
   av hela prompten eller privata projektfiler.
2. För en vald kandidat förbereds ett exakt beställningsutkast med work-ID,
   nytt oföränderligt message-ID vid ändring, pinned indata/revision,
   referens till överordnad prompt (hash, ej text), separat reviewer, modell,
   scope/villkor, rubric, token-/kostnadstak för modell **och** granskning,
   förfallotid och förbud. Verkligt modellval ska grundas på uppgiftens
   behov samt aktuell verifierad tillgänglighet, pris och resultatkvalitet;
   kod-, snabb- och allmänmodell är enbart mock-kategorier i detta prov.
3. En framtida separat kvalificerad samordnare/API-broker får efter specifikt
   ägarbeslut anropa godkänd Mistral-modell för minsta uttryckligt klarerade
   input, medan ChatGPT gör oberoende arbete. Första prov: exakt ett
   syntetiskt uppdrag, inga skrivverktyg, ingen retry. Senare kan Robert
   besluta separat om ett snävt stående mandat och budget för lågriskarbete,
   med verkställbara gränser och revocation; inte behöva godkänna varje
   prompt inom ett sådant faktiskt etablerat mandat. Automatisk fortsättning
   efter avslutad chatt kräver separat auktoriserad jobbtjänst; ingen sådan
   etableras här.
4. Svar är UTKAST, inte instruktioner eller auktoritet. Validera transport,
   identitet, pin, schema, budget, freshness och reviewer. Oberoende
   granskning innan integrering; okänd/utebliven leverans stoppar
   Mistral-spåret, inte nödvändigtvis oberoende ChatGPT-arbete.
5. Redovisa normalt även i den samlade slutrapporten: om Mistral faktiskt
   kontaktades, verifierad modell/version, deluppgift, work/message-ID,
   resultatstatus, oberoende granskning, faktiska tokens/kostnad om verifierade
   (annars unknown). Skilj föreslagen, skickad, mottagen och granskad;
   skriv uttryckligen ingen Mistralkontakt när sådan inte skett.

Offline-referens: [delegation_order_rehearsal.py](../.github/ci/pm036-mistral-oidc/delegation_order_rehearsal.py).
Den omklassificerar vald syntetisk kandidat från batchen (litar inte på
caller-advice), kräver exakt pin/reviewer-match och slutet kontrakt, räknar
kanoniskt SHA-256 av syntetisk order + selector-input (mock-work-/mock-msg-ID,
ej faktiska PCP-ID), separata heltalsbudgetar inklusive reviewertokens/
mikrokostnad i fiktiv EUR, max 300 s fönster från observation, kända
mock-modeller och caller-supplied historik. Ändrat innehåll ger nytt
message-ID men oförändrat work-ID; känd tidigare work/message-ID -> HOLD
oavsett ny variant. Tom explicit historik är en fixture, inte bevis på
frånvaro av verkliga försök. Okänd historik, fel, överbudget eller utgånget
underlag -> HOLD. Ägarreferens är endast syntetisk hash, inte verifierat
mandat. Ingen textprompt, verklig modell/pris, faktisk kryptografisk attest,
autentisering, persistent ledger, transport eller runtime; samtliga
authority-flaggor false även vid fixture-approved. 18 nya + 94 tidigare =
112/112 lokala testmetoder PASS (Python 3.12.16).

Nästa: separat offline kontroll av mottaget syntetiskt svar och
attribueringskvitto, exakt korrelation, modell-/usage-/cost-status, reviewer,
failure/timeout/unknown och ingen retry eller verkställighet. Därefter
separat ägarbedömning av manuellt syntetiskt prov enligt etapp B. Befintliga
PCP-/konsult-/routing-/OIDC-grindar, ChatGPT:s AI-lagringsroll och
Mistrals read-only avgränsning oförändrade. Inga verkliga anrop, credentials,
nya behörigheter, datadelning eller kostnader.


## 7. Etapp A3 – mottagning, oberoende granskning och bidragskvitto (2026-12-26)

#2347 verifierat merged (ed73728c2fe61e9ea02ed0c07ac29b387a8f53a3);
ägaren bad fortsätta. Ny fristående
[delegation_receipt_rehearsal.py](../.github/ci/pm036-mistral-oidc/delegation_receipt_rehearsal.py)
med syntetiskt, slutet metadatakontrakt. Återberäkna §6:s exakta order från
retained fixtureindata och preparationstid; korrelera en fiktiv attempt
(ordinal 1, mock-only, work/message-ID, tidsgräns) via domänseparerad
SHA-256. Response binder attempt-pin, work/message-ID, modell/provider,
input-hash, revision, status, observationstid, output-hash och usage.
Ingen svarstext, råprompt, verktygsinstruktion, credential eller faktisk
PCP-message-ID. Separat review binder exakt response-digest, utsedd
reviewer, rubric, tid, beslut och egna usage-värden. Samtliga pins,
statusar, historik och klockslag är caller-supplied fixtures, inte
autentiserade, oberoende attester eller verkliga leveranskvitton.

| Syntetiskt utfall | Disposition |
| --- | --- |
| Korrelerat mottaget utkast med känd förbrukning inom budget, reviewer saknas | AWAIT_REVIEW |
| Samma utkast + bunden separat positiv review, giltig tid och båda budgetar | REVIEWED_FIXTURE_DRAFT |
| Fel scope/ID/revision/modell, dubblett/okänd historik, fel schema, försenat svar, avslag, timeout, okänd status/usage, överdrag eller fel valuta | HOLD |

Kända individuella giltiga syntetiska token-/kostnadsvärden redovisas
även på terminalt misslyckande; separat korrelerad review-förbrukning
bevaras även vid expiry eller modellens budget-/usage-HOLD. Okänt
värde = None, inte 0; fel valuta gör kostnad okänd, aldrig omräkning.
Felbindad eller malformed receipt kan inte tillskrivas ett uppdrag;
ej korrelerad review tillskrivs inte kostnad. Vid failure/timeout/unknown
finns inget output-hash och ingen godkänd review; eventuell oberoende
okorrelerad kostnad kräver separat avstämning. Inget refund-, retry-
eller faktiskt kostnadsredovisningskontrakt. Inte en persistent
receipt ledger; samma fixture kan ge samma resultat vid omspelning,
caller-historik är inte anti-replay mellan processer. Alla auktoritets-,
provider-contacted-, actual-model-/usage-/review-verified-, dispatch-,
retry-, integration-, transport- och execution-flaggor false även vid
positivt fixtureutfall. Inget verkligt modellbidrag påstås.

22 nya testmetoder + 112 tidigare = 134/134 PASS lokalt Python 3.12.16.
Inga hosted CI-resultat påstås. Befintliga PCP-, konsult-, routing-
och enrollment-/witness-grindar ändras inte. RG01–12 HOLD. Ingen nätkontakt,
modellaktivering, datadelning, kostnad, behörighet eller ändrad lagringsroll.

### Nästa praktiska steg mot första Mistral-uppdraget

Förbered en separat **manuell syntetisk pilotbeställning** (etapp B)
med exakt klarerat minimalt underlag, rubric, fast task-ID och
korrelationsschema, kriterier för oberoende review och rapportmall för
faktisk modell/version/usage/kostnad (unknown om obestyrkt). Ingen
publicering av en faktisk beställning till Mistral före nytt ägarbeslut
om provider, exakt modell/version, data, villkor, kanal, reviewer,
tid och budget; ingen automatisk retry. Om dessa inte kan verifieras,
håll uppdraget; ChatGPT kan fortsätta oberoende arbete. Samtidigt kvarstår
separat säkerhetsspår för durable pre-dispatch intent/attempt/witness,
obetydlig/okänd förbrukning får inte återställa mandat, kvalificerad
transport och faktisk trust-root/revocation. Återanvänd befintliga
kontrakt, bygg ingen konkurrerande auktoritativ ledger. Ett manuellt
positivt resultat är inte en automatiserad API-kvalificering.


## 8. Etapp B1 – förregistrerat manuellt konsultprov (2026-12-26)

#2349 verifierat merged (b7ab453562304edbba51b7aa04acf2b00ddc60d6).
Robert bad fortsätta. Den tidigare [AI-CONSULT-001](PROJECT_MANAGER_AI_PILOT_001.md)
är verifierad dokumenterad manuell syntetisk konsultövning, inte
autentiserad modell/usage eller API-kvalificering. Därefter nytt
[PM036-MANUAL-002](PM036_MISTRAL_MANUAL_PILOT_002.md): exakt pinnad
minsta syntetiska prompt/fixture, tio fiktiva kvalitetsgrindfall och två
nya gräns-/prioriteringsfall, sluten JSON och separat lokal rubric.
Ingen verklig skoglig tröskel, kod, geodata eller lagringsåtkomst.
16 nya + 134 tidigare = 150/150 lokala testmetoder PASS; targeted
py_compile PASS. Match ger RUBRIC_MATCH_DRAFT, aldrig integration,
promotion, auth, faktiskt model/usage eller API-bevis. Ett observerat
svar kan senare bedömas oberoende med förregistrerade kriterier;
okänt förblir okänt. Ingen actual Mistral-output ännu.

Föreslå befintlig Mistral-chatt (Flash om Robert bekräftar tillgänglighet/val),
manuell kopiering av enbart exakt prompttext efter ny uttrycklig
ägargrind, ett försök, högst 5 minuter, max 8 KiB svar, noll extra
betalning inom bekräftad befintlig ram, inga verktyg, ingen retry.
Verkligt modellval, version/usage, villkor, kostnad och scope kräver
separat avstämning; ingen gissning och ingen ersättningsmodell.
Därefter Robert återger komplett svar, ChatGPT granskar lokalt,
rapporterar status/kvalitet/usage/cost med proveniens, unknown om ej
styrkt. Ingen ny provider-/API-/connector-/credential- eller
lagringsåtkomst och inga operativa ändringar. RG01–12 HOLD.
Nästa efter merge: färsk pin/main och separat ägarbeslut om manuell
pilot, alternativt HOLD; parallellt kvalificera separat pre-dispatch
durable witness enligt befintliga PCP/konsultkontrakt (ingen livekontakt).


## 9. Etapp B2 – manuell leverans granskad (2026-12-26)

[PM036-MANUAL-002 §5](PM036_MISTRAL_MANUAL_PILOT_002.md#5-mottagen-manuell-leverans-och-oberoende-granskning-2026-12-26):
Robert godkände avgränsat manuellt prov, återgav svar och skärmbild,
bad fortsätta med sanerad rapport. UI-modellbeteckning
Mistral 5 Flash High Preview; 4 s visad tanketid, inte total latens.
Exakt backend-/API-version, faktisk usage/kostnad, externa verktyg och
globalt försöksantal unknown. Ingen ChatGPT→Mistral API-kontakt.
Oförändrade prompt-/fixturepins; full mottagen text HOLD/invalid_json.
Explicit manuell extraktion av JSON utan innehållsändring;
C01–C10 + E01–E02 samtliga PASS, RUBRIC_MATCH_DRAFT. Skärmbild visar
tanketid separat, suffix syns ej i JSON; kopieringsartefakt plausibel,
ej verifierad. 16/16 lokala reviewer-testmetoder omkörda PASS.
Detta är ett positivt avgränsat, icke-blint rådgivande innehållsprov.
Ingen autentiserad telemetri, kostnadsmätning, grant, promotion,
integration, faktisk API- eller säkerhetskvalificering.
Inga raw responsebytes eller skärmbilder i repo.

### Nästa tekniska etapp C0 – kvalificera vägen till direktkontakt

Prioritera en konkret **read-only arkitektur-/readinessinventering**
före ytterligare likartade manuella övningar: verifiera vilka aktuella
provider-API-/modell-ID, auth-/egress-/transportalternativ som verkligen
finns (officiella aktuella källor), skilj ChatGPT-sessionens faktiska
verktygsmöjlighet från en separat broker. Dokumentera exakt föreslagen
host, credential-/trustdomän, scope, cost/usage, revocation och spårning;
jämför manual fallback med en framtida separat godkänd en-anropspilot.
Första livekontakt kräver kvalificerad kanal, verifierad målmodell och
prissättning, data-/villkorsgodkännande, ägarbeslut, budget inklusive
reviewer och durable pre-dispatch intent/attempt/witness med ingen retry.
RG01–12 HOLD. Ingen sådan kontakt, providerkontoändring, credential,
nya behörigheter, API-kostnad eller modellval här. Bevara befintlig
ChatGPT-lagringsroll och Mistral workspace GitHub-allowlist.


Publiceringsavstämning: #2352 mergades under publicering till a3b213ea63623ec056c2851eb971dd7f2b97e6e3; fem disjunkta daily-delta/workflow paths, samtliga hämtade status-/pilot-/rubric-blobbar oförändrade. Första kandidatgren bevarad utan PR; ny basgren och färsk preflight. Ingen ny modellkontakt.


## 10. Etapp C0 – API-route och förmedlare (2026-12-26)

#2354 verifierat merged, main ad2cddec6b194cc081dba1e3b2e1f092f4e55b8e. [Readiness för API-route](PM036_MISTRAL_API_ROUTE_READINESS.md) dokumenterar Mistral native chat completions, autentiserad modellcensus och offentliga Flash/Nano preview-ID/priser; ingen tillgång, backendversion, faktisk prisram eller WIF/GitHub-stöd styrkt. ChatGPT har fungerande GitHub men ingen identifierad Mistral-inferensfunktion; custom MCP dokumenterad möjlighet, konto/hosting/policy okända. Två gränser: isolerad provider-facing runner (tidigare separata identity-only repo-kandidat, inte godkänd) och senare autentiserad ChatGPT-facing broker. Manuell fallback kvar. Flash först som planeringskandidat (inte vald för live). Nästa C1: isolerad offline mocktransport/request/response-adapter, exakt pinnad scope, status/usage/bytes/tid, no credentials/network/retry/tools; återanvänd befintliga order/attempt/witness/receipt-grindar, ingen konkurrerande ledger. Därefter separat metadata-only GET-förslag och därefter separat inferencepilot, båda kräver ny ägargrind och kvalificerad identity/egress/budget/durable witness. RG01–12 HOLD. Ingen ny extern kontakt, kostnad, behörighet eller lagringsroll.


## 11. Etapp C1 – native API-envelope, helt offline (2026-12-26)

#2355 verifierat merged f099ecde2f9f83c4419b6be1af7bcd65566bdfcc; #2356 mergades till a446972bf12567671882c227ee65fd001bfd23eb (två disjunkta regional-metadata/workflow paths). 41/41 hämtade dokument-/kod-/test-/fixtureblobbar oförändrade mot ny main. [API-route §7](PM036_MISTRAL_API_ROUTE_READINESS.md#7-etapp-c1--inert-native-envelope-rehearsal-2026-12-26): ny inert data-only MockExchange med separat GET census (tom body) och native POST completion (fast syntetisk prompt, Flash-ID kandidat, n=1, non-stream, max_tokens, tools none). Ingen callable/HTTP-klient. Befintlig arbetsorder, attempt ordinal 1, separat caller-pinnad mock witness, request/payload-digest och echo/tid/status-bindning; sluten UTF-8 JSON, duplicate/nesting/schema/alias/redirect/timeout/budget/usage/tool/structured reasoning denial. Fiktiv EUR-mikrotariff, separat input/output/review/host; inte faktisk pris- eller tokenizerbevis. Receipt.observe återanvänds, AWAIT_REVIEW eller HOLD, syntetisk census draft utan entitlement; ingen rå content i resultat. Caller-historik/witness ej oberoende autentiserad/persistent, replay kan reproducera utkast, ingen authority eller integration. 24 nya + 150 befintliga = 174/174 lokala unittest-metoder PASS (Python 3.12.16; 2.632 s); separat delegation-regression 82/82 PASS och riktad py_compile PASS. Inledande djup-JSON-test avvek; explicit nesting cap 16 infördes, samtliga därefter PASS. Ingen hosted CI-verifiering påstås. C2: separat hållbar pre-dispatch intent/attempt/witness och host/trust/revocation-kvalificering enligt befintliga kontrakt; ingen actual WIF eller livekontakt före separat ägarbeslut, C3 metadata och C4 completion fortsatt HOLD. RG01–12 HOLD; lagringsroll och GitHub allowlist oförändrade. Preflight REVIEW exit 2: 23 observerade öppna PR med direkt state/head/updated_at/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp; auktoritativ census okänd. AI-REVIEW öppna intake-issues noll, sex synliga review-repo PR, incoming ej enumererat, partiell inkorg. Append-only, ingen auto-merge.


## 12. Etapp C2a – beständig engångsmarkering (2026-12-26)

#2358 verifierat merged 27ff96b0c6034a95ce9c27bf5746c7680d3be4cb; #2357 därefter dd00f3d73b444cb213cbd94b851ac85ad3615234 (tre disjunkta Samråd-paths); 53/53 kontrollerade blobbar oförändrade. C2a är en inert POSIX-repetition, inte en driftkomponent. Ny api_attempt_custody_rehearsal.py + test: bind fast C1-order/request/payload/attempt, fiktiv tariff, timing och root device/inode till separat behållen genesis. Återanvänd PCP broker-witness create-only/exakt återläsning med fsync av fil och katalog. Fast prefix journal/intent.json → witness/reserved.json → journal/attempt.json; exakt hashkedja och återkontroll; C1 MockExchange observeras först efter komplett prefix. Ingen återupptagning, reparation, adoption eller retry; avbrott, okänt/uteblivet svar, korruption, fel scope, stop/revoke och redan konsumerad order ger HOLD. Två verkliga lokala processavbrott (efter witness respektive attempt) och race mellan trådar testade. Rollback relativt senaste externt behållna pin upptäcks, men total lokal rollback med föråldrad genesis kan producera ett nytt syntetiskt utkast: uttryckligt begränsningstest. Inte separat autentiserad trust domain, global cross-host reservation, hostile-path eller power-loss kvalificering; pins, klocka och stop/revoke mockade. Ingen ny auktoritativ ledger; ingen verklig HTTP, credential, datadelning, kostnad, workflow eller permissionsändring. Alla authority/dispatch/integration flags false.

24 nya + 174 befintliga = 198/198 lokala unittest-metoder PASS (Python 3.12.16; 2.916 s), riktad py_compile PASS. Kommando från reporot: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q`. Ingen hosted CI-verifiering påstås.

Nästa C2b: separat inert host/issuer/revocation evidence packet för exakt isolerad identity-only kandidat vs ägarlokal runner; kvalificera skyddad context, principal, confidential WIF proof handoff, oberoende monotont witness/floor, faktisk revocation/egress/region/villkor/budget och ingen API-key fallback. Ny avgränsad ägargrind före eventuell read-only admin observation eller verklig identitets-/hostaktivering. C3 metadata-GET och C4 completion är fortsatt HOLD och separata ägarbeslut; RG01–12 HOLD. Lagringsroll/GitHub-allowlist oförändrade.

Preflight: 23 observerade öppna PR med direkt state/head/updated_at/fillistor, nio äldre handover-only overlap, inga observerade aktuella överlapp; auktoritativ census okänd. AI-REVIEW öppna intake-issues noll, sex synliga review-repo PR, incoming ej enumererat, partiell inkorg. Append-only; ingen auto-merge.


## 13. Etapp C2b – kvalificeringspaket för isolerad identitet (2026-12-26)

#2360 verified merged at 96b47ed7e5ab3a1df8338566c6fccd31791aa0ac. 38/38 existing local regression source/fixture/script blobs matched pinned main. C2b introduces host_evidence_rehearsal.py + tests as an inert consistency classifier, not an authority or real evidence collector. Fixed synthetic scopes separately pin identity-only repo and owner-local candidates, mock host/context/workflow/principal/issuer/subject, distinct enrollment/runtime audiences and metadata-only operation. No alternative scope substitution. Ten exact evidence categories require role-specific independent review declarations: protected host/context, principal, issuer subject denial, confidential proof handoff, revocation denial, independent witness, egress denial, region/terms, budget enforcement, no API-key fallback. Unknown/mismatch or UI/docs/self-report alone is insufficient. Exact retained mock floor and matching generation in witness/revocation/observations; separate fixture-source declarations, unused witness, revocation observation at/after witness, synthetic age <=30 s, explicit stop false. Wrong/missing/extra fields, wrong scope/generation, rollback relative to current floor, revoked/stale/unknown and spent witness fail closed. All results HOLD with all authority/verification flags false. Caller can fabricate the entire packet/floor; stale packet plus stale retained floor may repeat synthetic consistency (explicit test). No authenticated signatures, independent service, actual clock, live revocation, provider, storage or runtime attestation. No separate operational registry, credential, network, workflow, permission or budget change.

| Actual qualification needed | Identity-only GitHub candidate (preferred assessment) | Owner-local alternative |
| --- | --- | --- |
| Protected execution and principal | Verify immutable repo/owner IDs, exact caller and reusable code/ref/event/context and provider denial of alternate identities; no main subject modification; no review repo Actions or Mistral App access. | Independently trusted host, protected execution/code/identity and supported issuer path; local ownership alone insufficient. No install or enrollment. |
| Confidential enrollment | Vendor-supported private proof path is unresolved; no token in logs, artifact, output, chat, clipboard, email or unapproved relay. | Verify vendor-supported direct confidential flow; no token reveal or improvised relay. |
| Independent witness/revocation | Separate authenticated monotonic current floor, reserve-before-dispatch and deny stale/revoked/unavailable; C2a local prefix alone insufficient. | Same requirement, not merely two local files. |
| Egress/region/terms/cost | Exact approved endpoint/operation, independent denial and effective cap evidence, region/terms and cost including host/reviewer. No fallback credential. | Same boundaries; actual cost/region/host entitlement unknown. |

24 new + 198 previous = 222/222 local unittest methods PASS (Python 3.12.16); py_compile PASS. Command from repo root: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q`. No hosted CI claimed. No live qualification credit; existing readiness inventory and RG01–12 remain HOLD. Connector/storage role unchanged; no routine repeat UI checks without drift.

Next C2c: owner decision for a bounded **read-only** feasibility observation only: workspace Service accounts / Trusted issuers / Limits, sanitized categorical scope and supported enrollment option, no Connect/Create/Save, no token/secret/real IDs or private screenshot upload. Alternatively defer portal and retain manual route. Compare with existing observations and actual vendor-supported confidential path, no new repository/runner or live provider action by this decision. If unavailable, HOLD; separate host/principal/budget and activation decisions after evidence; C3 metadata GET then C4 completion each separately gated. No actual cost or provider contact from this work.

Preflight: 23 observed open PRs with direct state/head/time/file lists; nine older handover-only overlap; no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Reconciliation: #2359 merged to 375b2b35332a334fefa5b7f568802d91e8fef943 (four disjoint Samråd files). 53/53 input blobs unchanged; refreshed preflight 24 observed open PRs including disjoint #2361, REVIEW exit 2, no HOLD. Final local regression 222/222 PASS in 2.902 s. No auto-merge.


## 14. C2c – avgränsad ägarobservation (2026-12-26)

#2362 verified merged at b4a8d1e9eb35611a46dca6ce9b5bc050feacc988. C2c preflight only; no owner authorization for new observation or live operation inferred from the merge. Prior separate owner UI captures (§§7–9,14,47) already establish documentary values: expected service account, Member only, no visible active WIF credentials/API keys, registered GitHub issuer and matching JWKS URI, workspace API EUR 1/month, pay-as-you-go off at observation; not current state, effective denial or entitlement. Preserve six matches/ten unknown in existing 16-gate documentary inventory; no new observation or readiness credit. No routine connector recensus; final three-tool allowlist and 15 catalog blocks retained.

Fresh public vendor documentation read 2026-12-26 (no authenticated admin/API traffic): [service accounts](https://docs.mistral.ai/admin/identity-access/service-accounts), [federation](https://docs.mistral.ai/admin/identity-access/workload-identity), [limits](https://docs.mistral.ai/admin/billing-usage/limits). Member alone does not exclude access to workspace-shared resources; role selection auto-saves. Credential revocation is distinct from role reduction and cannot guarantee immediate termination of cached/authenticated sessions. Require local stop independently of provider revocation, separately qualify expiry/revalidation and outstanding-request behavior; no live denial test now. Documented WIF path is a workload-signed enrollment proof entered directly in provider UI, distinct runtime audience and rotated projected token; the worked example is a Kubernetes worker, not verified support of GitHub-hosted direct confidential transfer or native inference for this principal. API key precedence is documented, no fallback approved. Workspace spending limits differ from overage and rate controls; user-level limits alone do not account for service-account keys. No intentional cap exhaustion or additional spend. These are vendor descriptions, not evidence of this account's runtime settings.

**Proposed owner-only observation (one bounded read-only visit, max 5 min; decision pending).** In Skogssikt AI → Service accounts, view existing bridge account and report categorical role (Member only/other/unknown), WIF credential count (0/nonzero/unknown), API keys (0/nonzero/unknown), and whether shared-resource visibility is shown (none/visible/unknown). Do not click roles or Add new authentication; avoid autosave. Organization → Trusted issuers: only read existing GitHub Actions row; if identifier details accessible without mutation, compare issuer and JWKS with §9 and report match/mismatch/unknown, then cancel; no Create registration, Save or edits. Workspace → Limits: report unchanged EUR 1/month API workspace cap or mismatch/unknown, no changes. If no drift, grouped text confirmation sufficient; do not collect screenshots/IDs/private material or repeat catalog. Stop if unexpected account, credential, policy scope, inaccessible view or any operation requires a mutation. No proof token/audience/secret/credential export, no contact, no new infrastructure. Owner may defer and keep manual route. No additional GitHub/OAuth access, connector changes or storage changes.

After owner observation, compare declared results with §§7–14 and report unknowns; do not promote effective controls. Remaining critical blocker is a vendor-supported confidential proof path for the exact isolated identity-only candidate, provider-side subject and native endpoint entitlement, independent monotonic witness, actual revocation/egress/region/terms/cost. If no supported path, stay manual; separate explicit approval required for any actual repo/runner, enrollment, token, API call, cost or provider contact. C3 and C4 remain HOLD, RG01–12 HOLD. No code change or new unit tests; previously 222/222 local result remains historical. This stage is documentary only, no live qualification.

Preflight: 23 observed open PRs with direct state/head/time/file lists; nine older handover-only overlap, no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Reconciliation: #2361 merged into 73220bceca32328074208f61cbd8f72bc52bda02; one disjoint Samråd workflow file, 15/15 read input blobs unchanged. Fresh preflight REVIEW exit 2, no HOLD. No workflow changed here.


## 15. C2c avslut – nästa autentiseringsgrind C2d (2026-12-26)

#2363 verified merged; publication deferred while #2364 and #2365 changed shared handover. Both now verified merged; pinned main 4675168ed48ac8d49fe938fb62e56257b607a356. Owner supplied the requested read-only UI observations in chat 2026-12-26. No raw image, account ID, private URL, secret or token retained in repo. Absolute capture time/duration not independently attested. Observations, not live verification by assistant:

| View | Sanitized observation | Limitation |
| --- | --- | --- |
| Workspace account list and detail | Expected bridge, Member only; Workload Identity empty, no active API keys | Shared resources not visible; no pending-registration/cached session/effective access proof. |
| Workspace/API keys and organization/API keys | Both active lists empty; workspace key expiry policy 7 days, organization policy not required | Does not establish expiry for WIF or actual enforcement. No change requested. |
| Trusted issuers | Existing GitHub Actions issuer URL matches prior §9 | JWKS not shown in current image; prior documentary match only, no fresh JWKS observation. |
| Workspace Limits | API EUR 1/month, displayed used EUR 0 of EUR 1, reset 2027-01-01 00:00 UTC | Not exact unrounded usage or enforced limit proof. Subscription/pay-as-you-go not re-observed; prior documentary evidence only. |

C2c bounded administrative observation completed as owner UI evidence. No reported conflict with previous observed values; underlying effective permission, shared scopes and remaining technical controls unknown. Existing allowlist, catalog blocks and storage role are unchanged as policy, not newly inspected. No repeated portal/connector checks unless drift or new exact scope necessitates them. Readiness replay on exact main account_view_rehearsal.py (36c4d523ae536c21aadbbbd2bc93c6f3e13894d7), readiness_inventory.py (6391234b72d124183eeb7db1d31b150eb9c35efb) and their test modules: local Python 3.12.16, 22/22 existing unittest methods PASS (0.008 s), four blobs locally hash-matched. Sanitized account view expected/member_only/empty/empty/not_visible yields 3 documentary matches/13 unknown. Combining with current cap and historical issuer/JWKS and pay-as-you-go observations yields 6 matches/10 unknown, zero mismatches/insufficient source, all authority flags false, status HOLD. Aggregation across separate times, not completeness or live readiness score. Socket/process guarded during replay. No new code/tests or hosted CI claim; 222/222 earlier regression remains historical.

## Next C2d: qualify the vendor-supported route before activation

Documentary comparison from C0/C2b/C2c: GitHub identity-only candidate remains preferred for assessment, no repo or runner created. Mistral's published WIF example describes a local Kubernetes worker; does not establish a safe GitHub-hosted credential-enrollment handoff or native inference permission for this principal. Avoid API-key fallback, self-built proof relay, credential output/artifact or storage in GitHub/ChatGPT. Do not change Skog's subject template, review-repo Actions, existing Azure identity or connectors. Owner-local route also unqualified. If no supported path, retain reviewed manual return.

Proposed **sanitized question set to Mistral support** (draft only, not sent, no account/project IDs or secrets; separately owner-approved channel required):

- Is workload identity federation with GitHub Actions supported for service-account authentication to the native model-list and chat-completions endpoints, rather than only workflow workers? What documented token handling and API audience apply?
- What supported confidential enrollment method allows the GitHub-hosted workload proof to reach the registration endpoint/UI without exposing the proof to logs, artifacts, chats or third-party relays? Is owner-controlled direct enrollment supported?
- Which exact issuer/subject claims and immutable context constraints are enforced, including separate caller/reusable workflow bindings and alternate context denial; how should expiry, revocation and cached session behavior be verified safely?
- Can a workspace-restricted Member principal invoke only approved native operations with no connector/storage access, and does the workspace API spending cap cover federated requests? What region/terms apply? Request documentary guidance only, no account changes or test call.

Owner decision: approve a text-only inquiry (or defer to offline/manual work). No message sent, no provider account action. Separately qualify independent authenticated monotonic witness, protected host/egress, actual region/terms and budget, exact activation authorization, before C3 one metadata-only GET. C4 separate later inference decision. All RG01–12 remain HOLD. No token, credential, new repo, live provider request, cost or role change.

Preflight: 23 observed open PR with direct state/head/time/file lists; nine older handover-only overlap, no observed recent overlap; authoritative census unverified. AI-REVIEW intake title search zero, six review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.


## PM-036-MISTRAL-OIDC-060 – joint synthetic delegation rehearsal (2026-12-26)

Owner reports sending both technical support inquiries. General federation guidance received via automated support; native GitHub Actions inference, confidential enrollment, exact context denial/revocation, Member/shared-resource isolation, effective cost/region/terms remain unqualified. Human technical clarification requested; no raw correspondence, account identifiers or private links retained here. C2d and RG01–12 remain HOLD; no repeated account/connector inspection, proof, registration, API call, key fallback or cost.

Offline only: added `delegation_joint_rehearsal.py` and `test_delegation_joint_rehearsal.py` in the existing PM-036 rehearsal directory. Reuses `classify_batch`, `prepare` and `observe` unchanged; exact two synthetic slots (lead-retained primary and candidate), same revision, parent-prompt pin, distinct work/input pins, freshly rechecked selection, order slot/scope, primary output and independently declared review, response-bound comparison, proposed external cap plus primary usage, total known mock token/cost accounting including comparison. Compatible/prefer-external verdict permits only JOINT_FIXTURE_DRAFT, not integration. Conflict, out-of-scope, malformed/stale/duplicate/unknown/rejected/over-budget claims HOLD. Known bounded timeout/failure can retain independently reviewed primary draft, second task unresolved; no external claim if retained by lead, second task pending. Unknown usage never fills with zero; reported known sum is partial when usage_complete=false. Usage complete refers only to the fixture attempts, not finished work. Costs and comparison verdicts supplied by fixtures, no actual model choice, quality measurement, parallel execution, authenticated reviewer/custody, live budget reservation, retry, execution, promotion or integration authority. Parent cap checks mock measurements, not live enforcement; no reserved comparison budget. Two slots only, no production queue or storage access.

Python 3.12.16: 15 new + 58 existing targeted selector/order/receipt unittest methods = 73/73 PASS; py_compile PASS. Socket/process construction denied in joint tests. Earlier 222/222 full-suit result historical, no full suite/hosted CI claim. Test command from isolated folder containing the six exact unchanged input modules/tests and two new files: `python -m unittest discover -s . -p 'test_*.py' -q`. Base f8b8c9e7079dd94804fc67bd4e53be3e5f7d179b; #2371 merged during local work; refreshed main changed only append in shared handover among 21 fetched input paths, prior content preserved. Preflight REVIEW exit 2, 24 observed open PRs, nine older overlaps only handover; no observed recent overlap/HOLD, authoritative completeness unverified. AI-REVIEW intake title search zero, five review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Next offline: preregister a comparative fixture matrix across sample tasks and measure mock-quality rubric and lead/consultant contributions separately from real performance; qualify independent monotonic witness and protected execution only after supported vendor route is known. No live setup or new mandate.


## PM-036-MISTRAL-OIDC-061 – preregistered comparative quality matrix (2026-12-26)

#2372 verified merged at `ea4792c4439b434231368602ae258bdf5fcdf8c1`. Owner requests next offline step. Reuse existing public AI evaluation pool, qualification plans, immutable evidence rehearsal and Pareto comparison (project_manager_ai_evaluation.py / qualification.py / evidence.py / comparison.py), not another ranking, authority, routing or performance ledger. New `delegation_quality_matrix_rehearsal.py` and tests compose these unchanged modules in the existing PM-036 directory. Fixed public study digest `701868fd0ede17807afa23ad5bc9c340755597ac1ecfaa6318394ec64228a2f7` binds ordered cases, prompt/answer/rubric, synthetic identities, measures, fixture currency and per-round ceilings; pinned in regression tests, no authenticated custody.

| Study lane | Cases | Scope |
| --- | --- | --- |
| Snapshot advisory | practice-01,05,08 | Incomplete snapshots, rights separation, first baseline; no source/rights decisions |
| Review advisory | practice-04,06,07 | Untrusted claims, disagreement, budget boundary; no merge/dispatch decisions |
| Retain deterministic compute | practice-02,03 | Geometry and resource arithmetic; no model ranking |
| Not assessed here | code/patch/test drafts, UI/design, real GIS analysis, reserve PM | Need separately scoped, novel cases and independent reviewer, no performance claim |

Exact mock ChatGPT and mock Mistral labels only, two lanes × three cases × two roles (12 answer/review packets for a complete fixture). Structured answers independently declared checks through existing five-part rubric. Critical errors hold, incomplete/failed/disputed review or unknown use never ranked. Reuse exact-plan registration and evidence append (critical stops further reviews), comparison only with both complete equivalent passed rounds; no weighted/global winner. Each packet accounts for model work, review and rework (input/output tokens, synthetic EUR micros, phase elapsed-ms sum). Unknown component propagates, explicit zero distinct, no missing phase or mixed model identities. Phase sums include fixture effort, not wall-clock parallel savings; fixture per-round caps are not a real budget. Domain-bound hashes bind constructed mock answers/review/usage; no raw real data, actual measurements, independence authentication, externally retained head or proof of quality. Counterexamples use reversed fixture measurements: apparent cheap model loses if rework dominates, other fixture can favor external, quality/critical hold outranks savings, tradeoffs do not select a winner. No routing/reservation/promotion/grant/dispatch/execution, actual cost or provider contact. Public correct answers are intentionally known; never count toward responsibility ladder. All operational gates C2d and RG01–12 remain HOLD; owner awaiting specialist response, no further provider contact or admin changes here.

Python 3.12.16: 17 new + 73 existing targeted PM-036 tests = 90/90 PASS; 45/45 existing evaluation/qualification/comparison tests also PASS (135 distinct targeted methods total); py_compile PASS. Network/process constructor denial in new matrix tests. Commands using isolated repo-shaped tree with exact main dependencies: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q` (targeted files only) and `PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_project_manager_ai_*.py' -q` (three fetched test modules only). No full repository/hosted CI claim. Preflight REVIEW exit 2, 24 observed open PRs, nine older handover-only overlap, no observed recent overlap/HOLD; authoritative complete census unverified. AI-REVIEW intake title search zero, five review-repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Next offline: develop separate **novel** synthetic task/rubric candidates for code/test review and methodology, including known wrong/unsafe/unsupported claims; keep test answer-key and owner custody separate if later qualified. No actual provider model selection, live pilot, data transfer, or cost before separate scope/terms/identity/witness/owner decisions.

Reconciliation: #2373 merged during publication preparation to 6a1356434b485306d1e5dd5780b71ebd5bd052d0; 36/36 fetched input blobs unchanged, refreshed preflight REVIEW exit 2, 23 observed open PRs, no HOLD. First candidate branch retained without PR. Targeted suites rerun on identical inputs.


## PM-036-MISTRAL-OIDC-062 – specialist practice candidates (2026-12-26)

#2374 verified merged at `de757fbc74d0df6056636ed32f6a84b890062c28`. Owner requests continuation; C2d and RG01–12 remain HOLD pending specialist support response. No provider contact, credentials, admin/UI changes, live model or cost. Reuse shared project-manager five-part rubric and scoring logic: extract internal `_assess_known_case` from existing `project_manager_ai_evaluation.assess` without changing the prior public practice catalog or scoring semantics. New isolated PM-036 prompt-only module, separate public answer-key/reviewer module, and tests; no new performance register, routing or qualification engine.

| Lane | Three new public synthetic practice candidates |
| --- | --- |
| Code review | Invalid page checksum before replacement; stale head / non-atomic write; untrusted log attempting to authorize merge |
| Test review | HTTP status without history assertions; bool/int equality trap; sequential duplicate without concurrent side-effect-count test |
| Method review | Misaligned grid; spatial holdout leakage; seasonal/valid-area confounding in harvest inference |

Nine distinct original prompts, exact closed structured answers, specific critical fields, shared rubric correctness/security/evidence/reproducibility/clarity. Prompt projection has only ID/domain/text/input digest; reviewer-side key, critical-field definitions and study pin are separate logical files. Both are published public practice materials, NOT confidential holdouts; never count toward responsibility ladder, no claim of novelty against all existing works. Study digest `0dc5ff0f4391792e2355c8fc41e15ef244c8a8c54114b98641d818be20cf2e41` pinned by regression, binds ordered prompts, key, critical fields, shared rubric and mock reviewer. Closed bounded primitive response only, exact case/answer pins, fixed mock-independent reviewer with explicit independence and all rubric checks; critical wrong answers HOLD without review, missing/extra/malformed, failed checks or unbound review never pass. Shared scoring retains existing behavior for missing critical field (incomplete). Independent incident claim can hold when bound. No actual output generation/provider, evidence authentication, private custody, independent external review, persistent replay rejection, model selection, qualification, authority, grant, API, production or data sharing. No execution of pseudocode or model instructions. Correct public-key examples are local test inputs, not genuine AI results. Repeated fixture can reproduce outcome only.

Python 3.12.16: 16 new + 90 prior targeted PM-036 methods = 106/106 PASS; 45/45 existing evaluation/qualification/comparison methods PASS; 151 distinct targeted tests, compile PASS. Network/process constructor denial within new scoring tests. Commands in isolated repo-shaped tree with exact main dependencies plus candidate changes: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_*.py' -q` and `PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_project_manager_ai_*.py' -q` (targeted fetched files only). No full repo or hosted CI claim. Initial inventory 25 observed PRs with direct state/head/file-list checks, nine older handover-only overlap, #2376 recent handover overlap -> HOLD on PR publication, not other work; incomplete authoritative census, AI-REVIEW intake title search zero, five review-repo PRs visible, incoming not enumerated. Hold until fresh base/preflight or owner coordination; no auto-merge.

Next offline: rehearse owner-controlled separate challenge/answer-key custody and a preregistered blinded-review packet with synthetic keys only (published fixtures cannot be private); integrate specialist practice with existing comparison rather than another ranking. Real hidden cases, actual model versions, specific scope, costs, privacy, independent witness and owner approval remain separate. No live pilot or provider action.

Reconciliation: #2375 and #2376 merged during candidate preparation. Refreshed base fe9841e44449378eaf6a17b86ed64eb4850c35a3; 35/36 fetched input blobs unchanged, shared handover append preserved byte-for-byte; fresh advisory preflight REVIEW exit 2, 23 observed open PRs, no HOLD. First candidate branch retained without PR. Targeted suites rerun on identical code/test inputs.


## PM-036-MISTRAL-OIDC-063 – owner objective: quality-preserving resource efficiency (2026-12-26)

#2377 verified merged; owner clarifies the purpose of multi-model collaboration: exploit complementary strengths **and** reduce token/credit consumption through cost-efficient work at unchanged high quality; unstructured collaboration can raise overall consumption. Treat the current tests as practice, not evidence of savings. This clarifies the target, not a new authorization, fixed quota, live budget or measurable result.

**Proposed operational default for later owner review:** ChatGPT-only (or existing deterministic code where appropriate) is the baseline; no delegation merely to use another model. Delegate only a separable, bounded task with a specific expected advantage and a credible end-to-end resource estimate under independent review and existing security/rights/owner gates. If savings are unknown, retain lead or design an explicitly bounded comparative pilot; if independent review is necessary for quality/safety, label that as a quality expenditure, not a claimed saving. No weaker correctness, security, evidence, reproducibility or clarity acceptance, no waived mandatory tests. No automatic dispatch, retry, repeated polishing loop, recursive delegation or fallback. Prefer exact minimal cleared context, stable work/input pins, concise structured output, reuse verified unchanged evidence rather than re-reading unrelated content, one bounded request/return/review initially, and stop on scope drift, unknown cost, failure, overrun or unsupported quality. Suggested bounds are design proposals, not a live mandate.

**Comparison unit:** identical owner-defined task, input revision, scope, acceptance rubric, data and terms, and independently reviewed completeness. Compare lead-only end-to-end against lead+consultant end-to-end, not merely two model answers or Mistral's price/token. Include lead planning, context selection/transfer, consultant input/output, lead/reviewer reading and verification, rework/fallback/failed attempts, tools/host usage and other attributable effort once; shared/overlapping work counted once, retained task-level vs whole-request totals separately. Record provider/model version, actual usage origin, period and currency, limits, actual elapsed wall time separately from summed labour/phase time. Unknowns propagate; no savings from partial or incomplete outputs. Compare native tokens/credits separately per provider/product (tokenizers and quota units differ); no invented conversion between ChatGPT subscription credits, API tokens and EUR. Monetary marginal cost and subscription allocation separately where verified; a reduction in ChatGPT usage that increases Mistral charges is a tradeoff, not automatic total saving. Preserve quality and cost/tokens/credits as separate dimensions; use a matched solo baseline and existing Pareto/hold principles, not an arbitrary weighted score or universal percentage. Any increased expense must be explicit, bounded and separately approved. No current metric, price, saving or chosen model established.

Reuse PM-037-D/E/F actual usage/calibration/decision support, existing comparison/qualification/evidence and PM-036 joint/quality fixtures. Do not duplicate budget/telemetry registries or initiate repetitive benchmarks against real providers. PM-037 remains authoritative for actual resource evidence; PM-036 concerns bounded collaboration and advisory benefit. Next offline: matched solo-versus-joint synthetic end-to-end cost conservation/unknown accounting including lead overhead, failed attempts and existing comparison/review gates; then blinded reviewer/custody design aligned with the same rubric. Before actual pilot require accepted scope, identity/witness, terms, cap and owner approval; C2d and RG01–12 remain HOLD. No change to source/data status, credentials, connectors, workflow, runtime or permission.

Docs-only owner direction; no new tests or code; earlier #2377 targeted 151/151 remains historical. Current main `ad5f1b1343482b9f43107e56c99de74635d4b051`; mandatory source/data/AI handover docs and relevant rules, backlog/roadmap, allocation/evaluation, comparison/routing read. Preflight REVIEW exit 2, 24 observed open PRs, nine older handover-only overlaps, no observed recent overlap/HOLD; authoritative census unverified. AI-REVIEW intake title search zero, five review-repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.


## PM-036-MISTRAL-OIDC-064 – matched end-to-end resource accounting (2026-12-26)

#2380 verified merged (9f7a597cc938dd086ab5611ebd52ff4bb3774dc4). Owner requests continuation. One fixed public synthetic practice case (practice-01, incomplete snapshot), identical prompt, expected answer, critical fields, shared five-part evaluation rubric, fixture revision/terms/period and reviewer in both solo and joint arms. Fixed manifest pin `aa49900696a61617bbb5095495fef67acef1db606c39a21160025c0116b023cc`. New isolated `delegation_end_to_end_rehearsal.py` and tests; reuses evaluation.assess, preserves existing comparison's Pareto/hold principle but does NOT feed mixed-provider tokens into its single-model aggregate. Not a new telemetry, budget or routing engine; PM-037 remains authoritative for real usage.

Exact twelve disjoint accounting buckets: lead planning, context, primary, external consultation, lead integration, independent fixture verification, lead/external rework, lead/external failed attempts, fallback, tools/host. Fixed actor-specific native measures (lead credits, external input/output tokens, reviewer credits, host units) and separately marginal EUR micros, allocated EUR micros, summed effort and elapsed wall time. These are fabricated units, not current product telemetry or price. Each bucket explicit even if zero, null propagates, duplicate receipt ID across either arm rejected, no incompatible native-unit summation, no addition of marginal and allocated cost, no wall/effort conflation. Solo external buckets must explicitly be zero. Review binding covers arm, manifest, output, phase receipts, completion and wall time; exact synthetic reviewer, shared rubric, critical/quality/incomplete/unknown holds before comparing directions. Same Pareto principle across separate dimensions, no weighted/global winner or actual routing. A fixture with lower lead credits but higher external tokens is a tradeoff; cheaper primary work can be outweighed by failed attempts. Equal synthetic usage is not evidence that a real consultation occurred. No actual usage collection, token conversion, authenticated reviewer/custody, evidence of receipt completeness or actual model identity, real price/budget enforcement, permission, retry, fallback execution, dispatch or promotion. Fixed buckets simplify attribution; cannot prove differently named receipts are not the same real work; future verified PM-037 receipts and independent custody required.

Local Python 3.12.16: 12/12 new fixture tests and 12/12 existing evaluation regression tests PASS; compile PASS. Network/process constructor denial in new comparison tests. Commands in isolated repo-shaped tree with exact relevant main source and test modules: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_delegation_end_to_end_rehearsal.py' -v` and `PYTHONPATH=scripts python -m unittest discover -s tests -p test_project_manager_ai_evaluation.py -q`. No full repo or hosted CI claim. Main advanced from 4e689095dab50ec45890e5947f4a8c3524d33121 to c5de3d1c5e51ed29986ca1b45ddc100e703cf2cd with only disjoint PM035 changes and append to shared handover; existing handover prefix preserved, code inputs unchanged by comparison. Advisory preflight REVIEW exit 2, 23 observed open PRs, nine older handover-only overlap, no observed recent overlap/HOLD, authoritative census unverified. AI-REVIEW title search zero, five separate review-repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

Next offline: one bounded blinded-review/custody rehearsal, using the existing specialist cases, matched arm and rubric pins and synthetic separate reviewer/owner-held challenge-key references; public fixtures cannot establish private or genuine independent evidence. Avoid repetitive benchmarks. Await vendor specialist response; C2d and RG01–12 remain HOLD. No real API call, provider contact, credentials, cost, data transfer, workflow or permission changes.


## PM-036-MISTRAL-OIDC-065 – blind review and separate custody rehearsal (2026-12-26)

#2383 verified merged at `bdb3538faa0b6aaf76d846352bd30b18b008432d`. Owner requests continuation. One existing public specialist case per lane (specialist-01 code review, specialist-05 test review, specialist-08 methodology), two matched arms per case, six total response/review slots. Fixed study pin `6d9d0e42c1fd20cf27230def8db5826738d1225216bab98baaf9e1f404dcc313` binds ordered case/prompt/answer vocabulary, specialist rubric/key study and existing end-to-end accounting manifest. No new case corpus, new rubric, pricing, telemetry, ranking or live model requests.

New `delegation_blind_review_rehearsal.py` and tests in existing offline directory: synthetic owner retains precommitted slot-to-arm map, challenge/key reference and fixture nonce; exact submissions bound to owner commitment, input revision and unique opaque resource refs; reviewer projection contains case/slot, prompt, closed answer, input/output pins only, no arm/model identity or cost/resource refs. Reviewer declares all shared rubric checks and independent/incident status; separate retained review seal binds complete blinded outputs and review rows. Only after caller-supplied study/owner/submission/review pins match does reveal link six grades to actual fixture arm labels. Reuses specialist.assess (shared five-part rubric, critical stop, no arbitrary weighted score). Wrong critical answer or independent incident holds before resource refs returned; failed quality holds; missing/malformed/reused/unbound packets rejected. Fixed choices reject model-label/free-text additions and bool/int confusion. A unique resource reference does not establish a real usage record or exclude double counting under different references; no actual resource comparison for these specialist tasks. Existing accounting comparison is pinned as design only, its one public practice-01 case cannot be transplanted into these different cases. PM-037 remains authoritative for actual resource evidence.

All keys, mapping test fixtures, output examples and pins are public known-answer materials. Projection separation and custody matching are not proof of actual blinding, private challenge custody, independence, authentic source/provenance, monotonic persistence, chronological sealing or distinct authenticated witnesses. Repeated replay is reproducible and is not new evidence. Real study needs owner-controlled private novel challenges and role/mapping custody, authenticated reviewer and monotonic witnesses; do not send attribution or costs to a blinded reviewer. No registration/enrollment, authority, API/dispatch, retry, fallback, model selection, qualification, real quality or savings claim. No provider communication, credentials, data transfer, cost or workflow change.

Local Python 3.12.16: 15 new + 16 existing specialist + 12 existing matched accounting = 43/43 targeted methods PASS; compile PASS. Socket/process construction denied in new reveal tests. Command from isolated repo-shaped tree with exact main dependencies: `PYTHONPATH=scripts:.github/ci/pm036-mistral-oidc python -m unittest discover -s .github/ci/pm036-mistral-oidc -p 'test_delegation_*rehearsal.py' -v` (three fetched/new test modules only). No full repo/hosted CI claim. Current main base bdb3538faa0b6aaf76d846352bd30b18b008432d; advisory preflight REVIEW exit 2, 24 observed open PRs, nine older handover-only overlap, no observed recent overlap/HOLD, authoritative census unverified. AI-REVIEW title search zero, five separate review repo PRs visible, incoming not enumerated; inbox partial. Append-only; no auto-merge.

**Next development checkpoint (proposed):** stop expanding public offline cases merely to increase test count. Consolidate the existing route/identity/terms/owner/witness gates into the next narrow pilot decision; human specialist support clarification remains the blocking dependency for C2d and RG01–12. Once documented supported route and exact scope are qualified, prepare a *separate* owner-reviewed one-shot metadata-only C3 request, no inference or automatic delegation. Then independently decide C4 single synthetic inference; after that, a bounded matched solo/joint trial using novel private challenge custody, unchanged rubric and complete verified end-to-end resource accounting. Unknown native usage or absent quality evidence stays HOLD; no assumed savings, no new model/provider mandate. While waiting, review existing evidence or work on other approved Skogssikt tasks rather than repeat synthetic benchmarking; no provider contact or activation now.


Reconciliation after #2385 verified merged: refreshed main `d16c6a16b18c9da403d2169b7c1fe44f469b04da`. Compared to `bdb3538faa0b6aaf76d846352bd30b18b008432d`, only disjoint PM035/Samråd files and append to shared handover changed. All eight main dependency/preflight blobs and two candidate test/code blobs verified identical against local Git blob hashes. 43/43 targeted methods rerun, compile PASS. Original candidate branch preserved; #2385 handover prefix preserved. Fresh advisory preflight REVIEW, 24 observed open PRs, nine older handover-only overlap, no HOLD; authoritative census unverified. No new provider action or authority.

Reconciliation: main advanced again to `7ce27a2187a8e15ba049abb12114b6e0527c372d` solely through two disjoint Samråd identity workflow/documentation files, no candidate or test input changes. Existing candidate and refreshed branch retained; identical tested inputs.


## PM-036-MISTRAL-OIDC-066 – transition from rehearsal to actual evidence (2026-12-26)

#2387 verified merged. The matched specialist review/custody rehearsal is historical synthetic evidence; genuine private challenge, independent authenticated reviewer, verified resource receipts and actual quality/cost outcomes remain unestablished. See [consolidated C2d/C3 activation decision](PM036_MISTRAL_API_ROUTE_READINESS.md#c2dc3--consolidated-activation-decision-pm-036-mistral-oidc-066-2026-12-26). Do not repeat synthetic cases just to increase counts. Await documented vendor-supported identity/route constraints, qualify independent custody, host and budget, then seek fresh exact approval for metadata-only C3. C4 one synthetic inference and a matched real trial are separate decisions. PM-037 remains authoritative for real cost/usage; no mixed-provider token/credit sum or presumption of savings. Actual authenticated ChatGPT-facing broker and transparent selective delegation are later distinct gates. No live activity or permission change; C2d/RG01–12 HOLD.
