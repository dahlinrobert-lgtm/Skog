# Skogssikt – tillfälligt AI-konsultmandat

## Två separata spår (förslag 2026-12-18)

Robert är ägare och ChatGPT huvud-AI/projektledare. Ägarens återkoppling efter #1752 tolkas som att kvalificering och delegering inte ska bli onödigt restriktiva för tillfälliga AI-konsulter. Föreslagen separat väg för ett avgränsat engångsuppdrag; ingen aktivering genom denna ändring.

* Stadigvarande kollega: befintlig ansvarstrappa, jämförelse, kvalificering, readiness, custody och revokering fortsätter oförändrade.
* Tillfällig konsult: Robert kan välja leverantör och exakt modellversion direkt. Ingen kravserie om 3/5/10/15 fall, kandidatjämförelse, permanent Grant eller full readiness-kedja för ett manuellt rådgivande uppdrag. Konsulten får underlag för just den uppgiften, inte projektbehörighet. Ingen automatisk uppgradering eller permanent kvalificeringskredit; eventuell senare kollegakvalificering sker separat.

Exempel: second opinion om beräkningsmetod, granskning av ett sanerat kodutdrag, testförslag eller analys av syntetiska sammanställningar. ChatGPT formulerar uppgiften, verifierar resultaten och ansvarar för sammanhållning. Tunga deterministiska beräkningar körs normalt med kontrollerad kod/compute; konsulten kan föreslå metod/kod. Inget självständigt verkställande av konsultoutput.

## Minsta mandat och gränser

En exakt uppgift, leverantör, modellversion, källcommit, input-hash, scope, data- och villkorsgodkännande, reviewer, bedömningsmall, token-/kostnadstak inklusive granskning, valuta och giltighet. En uttrycklig ägarattest binder hela mandatet. Föreslagen fixturegräns max sju dygn; inte uppmätt eller beslutad operativ standard. Ett specificerat nollkostnadstak är tillåtet; ingen implicit obegränsad budget. En oberoende granskare (ej konsult) bedömer output före vidare användning. Resultatet är ett utkast; befintlig ägar-/PR-/F03-styrning gäller för senare ändringar.

Tillåtna capability: synthetic_review, sanitized_review, analysis_draft, patch_draft, test_draft, method_draft. Endast synthetic/public/sanitized klassificering; public innebär inte automatiskt rätt att överföra. Allt faktiskt underlag måste först godkännas för utlämnande enligt leverantörens villkor, datarättigheter och sekretess. Sanerat betyder särskilt godkänt, icke-känsligt utdrag, inte råa personuppgifter, privata fastighetsuppgifter, credentials eller osanerade loggar. Konsulten får ingen repoåtkomst, direkt verktygsåtkomst, skriv-/merge-/produktionsbehörighet, underdelegering eller rätt att godkänna kostnad. Verklig extern överföring, API-användning och kostnad kräver specifikt ägarbeslut; ingen sådan överföring sker här.

## Offlineimplementering

`scripts/project_manager_ai_consultant.py`: en lokal one-shot fixture med hashpinnat mandat, exakt OwnerConsent, atomisk engångsreservation under lås, bindning av oberoende Settlement till uppgift, godkännande, output och rubric samt separat återkallelse från owner/reviewer. Fel tidsfönster, klockrollback, revocation, överdrag, okänd användning eller negativt granskningsutfall förhindrar nytt godkänt utkast. Känd faktisk fixtureförbrukning redovisas också vid avslag, sen leverans och revocation; okänd delmätning/fel valuta behåller hela reservationen och rå terminalpost. Ingen automatisk retry eller förlängning. Historisk positiv granskning bevaras även efter expiry/revocation, utan att förnya mandat. Alla resultat har execution_allowed=False, grant_allowed=False, promotion_evidence=False.

Detta är en syntetisk lokal demonstrationsgräns, inte autentiserad auktorisation: identiteter, klocka, klarering, villkorshash och granskning är betrodda fixtureindata, inte verifierad faktisk identitet, datasanering, prissättning eller usage. Ingen persistent custody, anti-replay mellan nya instanser eller gemensam budget mellan konsultuppdrag. Ingen provideradapter, nätverk, modell, credentials, dataöverföring, extern kostnad eller faktisk mandataktivering.

## Test och nästa steg

13 nya offlineprov: direktval utan kvalificering/jämförelse, tillåtna uppgifter, nekat känsligt underlag/behörigheter, mandat/ägarbindning, samtidighet/dubbelreservation, reviewbindning/replay, okänd usage, överdrag/failed/critical, expiry/klockrollback, historik, återkallelse och separation från Grant/promotion. Hela projektledarsviten lokalt 201/201; ny CI återstår. Workflow permissions oförändrade.

Nästa: kontrollera CI och ta fram en kort manuell konsultbeställning/leveransmall med exakt klarerat underlag och kostnadsgräns, utan att kräva automatiserad authority-custody för rådgivning. Parallellt i utvecklingsplanen kvarstår signerad witness-verifierare och durable authority/recovery för stadigvarande/automatiserat mandat. Faktisk konsultation, leverantörsvillkor och budget först efter separat ägarbeslut. Automatiserad konsultdispatch skulle kräva ytterligare betrodd identitet, usage, budget och anti-replay; den ingår inte i manualspåret.

## Manuell start och reservkontinuitet

[Startguide för externa AI-konsulter](PROJECT_MANAGER_AI_CONTINUITY.md) innehåller kopierbar startprompt, en kort beställning och leveransmall för när ChatGPT finns tillgängligt eller inte. En uttryckligt klarerad offentlig fil/ett avsnitt får hämtas som uppgiftsunderlag utan repoanslutning eller privilegier; ingen full repoåtkomst. Manuell rådgivning med okänd versions-/usageinformation är bara utkast och aldrig en godkänd syntetisk Settlement eller kvalificering. Robert kan anlita separat granskare när ChatGPT är otillgängligt. Ingen ändring av syntetiska mandatgrindar.
