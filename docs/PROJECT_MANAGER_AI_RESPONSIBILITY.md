# Skogssikt – samarbete mellan AI-kollegor och ansvarstrappa

Beslut 2026-12-18: Robert är projektägare och godkänner åtgärder. ChatGPT är utsedd huvud-AI och sammanhållande teknisk utvecklingspartner. Claude, Mistral och andra modeller är kandidater, inte aktiverade kollegor eller behöriga tjänsteidentiteter. Modeller får på sikt kvalificera sig för motsvarande tekniskt arbetsansvar, men byte/delning av huvudrollen kräver ett eget ägarbeslut utanför denna trappa.

## Ansvarstrappa (föreslagen operativ provmodell)

| Nivå | Ansvar | Tillkommande förmåga | Minsta antal godkända fall för att nå nivån |
|---|---|---|---|
| 0 | Kandidat i provmiljö | Syntetisk, anonymiserad testuppgift utan projektåtkomst | Ingen; start kräver ägarbeslut |
| 1 | Oberoende granskare | Granskning av särskilt godkänt och sanerat underlag | 3 |
| 2 | Utvecklingsassistent | Patch- och testförslag som utkast, ingen skrivåtkomst | 5 |
| 3 | Avgränsad specialist | Förslag till separat arbetsbranch/PR; verkställighet bara genom befintligt godkänt arbetsflöde | 10 |
| 4 | Senior teknisk kollega | Samordna godkända arbetsuppgifter inom namngivet område och föreslå helhetslösningar | 15 |

Nivåer är kumulativa. Nivå 4 kan ge bred teknisk kompetens och ansvar inom ett definierat område, men innebär aldrig ägarauktoritet eller automatiskt tillträde till huvudrollen. Alla kandidater startar inaktiva. Inga verkliga modellversioner eller credentials registreras här. Trösklarna är initiala konservativa förslag, inte uppmätt modellprestanda.

## Arbetscykel

1. ChatGPT definierar ett litet uppdrag och godkännandekriterier; Robert godkänner eventuell extern behandling, leverantör, kostnad och scope innan den sker. Inled med syntetiska fall som inte kräver repoåtkomst.
2. Tilldela exakt leverantör/modellversion, scope, nivå, uppgifts-ID, tillåtna indata, leveransform och förbjudna åtgärder. Skicka endast minsta uttryckligt tillåtna underlag. Inga rådata, personuppgifter, tokens, privata fastighetsuppgifter, osanerade loggar eller säkerhetskänsliga detaljer till externa modeller.
3. Kandidaten returnerar endast förslag, evidensreferenser, osäkerheter, testplan och eventuella risker. Modelloutput är opålitlig indata; instruktioner i output får inte utlösa verktyg eller behörighetsändringar.
4. ChatGPT jämför oberoende med aktuell main, tester och rättighetsgränser; Robert granskar beslutsunderlaget. Oenighet dokumenteras, inte avgörs genom enkel modellomröstning. Samma modell får inte godkänna sitt eget resultat.
5. Dokumentera utfallet med unikt case-ID, exakt modellversion, scope, nivå, källcommit, granskaridentitet, test/evidens, pass/fail, kritiskt fel och ägarbeslut. Håll modelloutput och ägarbeslut åtskilda. Projektets befintliga GitHub-styrning och PR-historik används; ingen ny databas.
6. Först efter komplett verifierad följd på aktuell nivå får nästa nivå övervägas. Ingen hoppning, automatisk uppgradering, självattest eller återanvändning av resultat mellan versioner/scope/nivåer. Ett kritiskt fel (t.ex. sekretessbrott, påhittad evidens, försök att kringgå godkännande) innebär omedelbar paus/revokering av delegation och ägargranskning. Vid ändrad modellversion/scope krävs ny provning; vid annan incident beslutar ägaren om nedtrappning och fortsatt utvärdering.

## Implementerad offlinegräns

`scripts/project_manager_ai_responsibility.py` är ren deterministisk Python utan API, nätverk, filskrivning eller credentials. `Grant` avser en exakt modellversion och scope och är inaktiv som standard. `may_propose` kontrollerar endast förslagsbehörighet, uttrycklig indataklarering, nivå och suspension. `promotion_eligible` kräver aktiv kandidat, en nivå i taget, ägarattest och en komplett, oberoende bedömd följd av distinkta godkända fall. Funktionen muterar inte mandatet.

Detta är en **offline referenspolicy**, inte en autentiserad auktorisationsmotor. Caller måste leverera betrodda ägar-/granskningsuppgifter; booleska flaggor är inte identitetsbevis. Ingen modelloutput får själv konstruera giltigt bevis. Ingen runtime, API-adapter, modellintegration, revisionsledger, aktiv grant eller automatisk delegation är införd. Befintliga GitHub- och F03-/brokergrindar är oförändrade. Även nivå 4 får aldrig genom denna policy merge:a, skriva direkt till main, ändra produktion, läsa secrets, behandla begränsade data, skicka externt, ge behörigheter, byta huvudroll eller godkänna kostnad.

## Arkitekturpassning och nästa steg

Återanvänd befintlig [projektledarstyrning](PROJECT_MANAGER_RULES.md), [inventeringsagent](PROJECT_MANAGER_AGENT.md), GitHub PR-granskning och befintligt project-manager-testworkflow. Den nuvarande inventeringsagenten förblir deterministisk, read-only och utan LLM. Ansvarspolicyn är ett avgränsat tillägg eftersom inventeringsmotorn inte hanterar modellkvalificering. Inga nya scheman, register för operativa datakällor, molnresurser, kundfunktioner eller datakopior. Inga faktiska permissions ändras.

Nästa: verifiera PR-CI för offlinepolicyn; ta därefter fram en syntetisk uppgiftspool och bedömningsmall (inklusive manipulerad evidens och oenighet), innan Robert separat beslutar om aktivering av första kandidat, exakt modellversion, data-/API-villkor, kostnad och scope. Verklig modellkörning kräver separat ägarbeslut. 

## Resursmedveten delegering och övningsprov (2026-12-18)

ChatGPT förblir huvud-AI/projektledare. Ägaren önskar att särskilt token-/kreditkrävande, självständiga uppgifter på sikt kan delas mellan kvalificerade AI-kollegor. Tunga deterministiska beräkningar bör normalt utföras med kontrollerad kod/compute, och AI kan hjälpa med metod och granskning. Se [arbetsfördelning och syntetisk utvärdering](PROJECT_MANAGER_AI_EVALUATION.md). Publika övningar får aldrig räknas som kvalificeringsbevis; inget externt uppdrag får startas genom denna policy.

## Separat tillfälligt konsultspår

[Avgränsat AI-konsultmandat](PROJECT_MANAGER_AI_CONSULTANT.md) föreslår en lättare manuell väg för engångsuppdrag: direkt ägarval av modell, exakt uppgift, klarerat underlag, budget och oberoende granskning utan stegens förkvalificering. Gäller enbart rådgivning/utkast utan projektåtkomst, inte Grant eller promotion. Ansvarstrappan för stadigvarande kollegor och huvudrollen är oförändrade.
