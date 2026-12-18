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
