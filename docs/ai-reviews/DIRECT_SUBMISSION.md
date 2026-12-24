# Direkt inlämning av AI-granskningsrapporter – förberedd väg

**Uppdatering 2026-12-19:** Extern direktinlämning gäller nu endast [det isolerade granskningsrepot](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews), inte Skog. [Syntetisk PR #2](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/2) är verifierad som öppen med exakt ett incoming-filnamn, ingen merge; rapportinnehåll och filhash ej oberoende verifierade. För varje separat publiceringsklarerad rapport: exakt `incoming/<review-ID>.UTKAST.md`, branch `docs/<review-id i gemener>`, en PR mot main utan merge. Robert har godkänt exakt tidigare framtagna rapport 002 för denna väg. Main-regler och Actions-avstängning observerade via ägarbilder; separat negativtest och revokeringskontroll återstår. Stegen nedan beskriver tidigare kontrakt; ersätt dess repo och filpath enligt denna uppdatering. Inget ytterligare skrivmandat eller attesterad disposition följer automatiskt.

Ägarens val 2026-12-19: förbered en avgränsad GitHub-inlämning via separat PR/issue för Mistral och andra AI, men **ge ingen ny behörighet ännu**. Den första verkliga rapporten AI-REVIEW-20261219-001 levererades som Markdown i extern chatt; Robert lämnade den till huvud-AI och godkände exakt publicering. [Issue #1823](https://github.com/dahlinrobert-lgtm/Skog/issues/1823), [PR #1824](https://github.com/dahlinrobert-lgtm/Skog/pull/1824). Ingen direkt Mistral-skrivning utfördes.

## Vägar beroende på faktisk klientförmåga

| Väg | Hur rapporten kommer direkt till projektet | Status |
|---|---|---|
| AI med separat godkänd GitHub-skrivintegration | Lämna endast godkänd granskningsfil via en separat dokumentationsbranch/PR och länka befintligt intake-issue | Förberett kontrakt; klientstöd och faktisk behörighet ej verifierade eller aktiverade |
| AI utan skrivintegration men som kan skapa Markdown | Generera rapportfil; Robert överför filen hit till huvud-AI eller laddar upp genom GitHub-webbgränssnittet på separat branch/PR efter publiceringsklarering | Första manuella överföringen utförd |
| Privat alternativ | Kräver särskilt vald privat, åtkomstbegränsad uppladdningsplats och verifierad klientförmåga; dela inte en publik uppladdningslänk eller credentials | Ej aktiverat eller valt |

En skrivande GitHub-anslutning kan ha bredare repoåtkomst än detta uppdragskontrakt. Ett filpath/branchnamn i en prompt är inte tekniskt åtkomstskydd. Välj minsta nödvändiga tekniska behörighet, kontrollera branchskydd och faktiska rättigheter innan en extern AI får skriva. Om begränsningarna inte kan upprätthållas, använd manuell väg; ingen credential i chatt, inget kringgående genom att låna ägarens inloggning. Ingen repo- eller leverantörsåtkomst beviljas genom denna guide.

## Godkännandeflöde för framtida pilot

1. Robert väljer exakt modell/klient och verifierar dess faktiska förmåga att skapa PR eller lägga till fil. Åtkomstfunktioner kan variera mellan webbchatt, API och kodklient. Ingen specifik Mistral-funktion har verifierats här.
2. Avgränsa till en rapport, exakt review-ID, klarerad Markdown, repo `dahlinrobert-lgtm/Skog`, en unik branch (t.ex. `docs/ai-review-<review-id>`), exakt fil `docs/ai-reviews/incoming/<review-id>.UTKAST.md`, ett av Robert fastställt intake-issue, budget och giltighet. Inga data utanför scope; repo är publikt. Robert granskar rapporten innan publicering.
3. Separat beslut om teknisk identitet, autentisering, utförarens faktiska läs-/skrivrättigheter, revokering och observerad branchskydds-/PR-grind. Konsultmandatet är inte ett skrivmandat. Ingen ny credential, installation eller integration utan detta beslut.
4. Tillåt efter separat aktivering högst en ny fil/PR för just den godkända rapporten. Bascommit, filhash, ändrade filer, PR-head och issue-länk återlämnas; ingen merge, workflow, kommentar eller ytterligare skrivning genom uppdraget utan eget mandat. Huvud-AI verifierar exact readback och diff, oberoende granskare dispositionerar; Robert beslutar om merge och issue-avslut. Vid dubblett, fel revision, uteblivet verktyg eller åtkomstfel: stoppa och återlämna rapporten privat, inte upprepning.
5. Vid första pilot: endast syntetisk publiceringsklarerad rapport. Verifiera att tekniska grindar och revokering fungerar och att inga andra filer ändras. Ingen permanent uppgradering, automatisk verkställighet eller behörighetsökning följer av en lyckad leverans.

## Kort beställningsslut (utan ny åtkomst)

> Leverera en Markdownrapport märkt UTKAST enligt REVIEW_TEMPLATE.md. Om du saknar uttryckligt, separat skrivmandat eller lämpligt verktyg: returnera filen till Robert. Om ett sådant mandat senare ges, verifiera scope och lägsta tekniska rättigheter före skrivning. Lägg endast den uttryckligt publiceringsklarerade rapporten på fastställd branch/PR, länka intake-issue, återlämna exakta referenser. Ingen merge, main-skrivning, extra kostnad, verktygskörning eller ytterligare repoändring.

Se [inkorgen](README.md), [konsultmandat](../PROJECT_MANAGER_AI_CONSULTANT.md), [arbetsfördelning](../PROJECT_MANAGER_AI_TASK_ALLOCATION.md). Första externa direktleveransen är ännu ej verifierad; befintlig manuella väg fungerar utan ny integration.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-001: faktisk klientkapabilitet, endast förstudie

Efter #2201, mergad på `b9feb395d2bd037a508025b4bf2ab1236238375f`,
fortsatte Robert. Båda PR-CI (Snapshot och kund-UI) success; på main
kund-UI och Pages success, Snapshot pågående vid första kontroll.
27/27 befintliga lokala kod-/test-/preflight-/fixtureblobbar matchade
exakt denna main; 211/211 befintliga riktade Python 3.12.16 Linux-tester
återkörda (7.121 s), compile PASS. Ingen ny kod eller nytt test i detta steg.

### Vad som redan finns och vad som faktiskt verifierats

* Återanvänd [separata granskningsrepot](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews),
  dess befintliga PR-kontrakt, AI-inkorgens metadatafält och manuella
  disposition i Skog. Skapa inte konkurrerande kö, register, webhook,
  workflow, polling eller broker. Manuell ägarmedierad retur fungerar,
  inklusive verklig kodgranskning och oberoende disposition i
  [#2201](https://github.com/dahlinrobert-lgtm/Skog/pull/2201).
* Direkt registerobservation 2026-12-24: granskningsrepo public, main
  `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`, protected=true.
  [Ruleset 29991134](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/rules/29991134)
  active, endast default branch, deletion/non_fast_forward/update,
  tom bypass-lista. Detta är konfigurationsbevis, inte provad deny eller
  annat granskningsrepo-brancheskydd. Inga försök mot main. Repo-root
  README, REVIEW_TEMPLATE, incoming; Actions-runs-listan gav 0, men
  workflow-listan kunde inte hämtas via integrationen. Noll runs är inte
  bevis på att Actions är disabled. Nuvarande webhook-, secret-,
  environment-, app- och produktionskopplingar ej oberoende verifierade.
* Fem öppna PR #2–#6 i isolerade repot. #2–#4 har vardera en incoming-fil;
  #5–#6 vardera en communications-fil. PR-skaparlogin är ägarkontot
  i samtliga fem; ingen app-attribution i läst metadata. Detta visar
  objekt/filer, inte vem eller vilken modell/klient som faktiskt skrev.
  Ingen rapporttext återpublicerad, inga extra dispositioner, ingen
  ändring eller stängning av PR. Ingen öppet AI-REVIEW-issue observerat
  i Skog (page 1+2); en incoming-rapport plus README på Skog main.
* Tidigare ägaruppgift 2026-12-19: Mistral installerat endast för
  granskningsrepo, Actions disabled och tomma övriga produktionskopplingar.
  Bevara som historisk rapport, inte aktuell behörighetsattest.

### Möjlig klientväg och avgränsning

Mistrals [Web/Work-connector-guide](https://docs.mistral.ai/vibe/work/web/connectors)
beskriver GitHub App och en OAuth-baserad anslutning; Mistrals
[Studio-exempel](https://docs.mistral.ai/studio/workflows/building-workflows/connectors)
visar ett verktyg för att skapa issue. [Agentguide](https://docs.mistral.ai/studio/agents/learn/agent/connectors)
beskriver användaranknutna connector-behörigheter; [connector-filter](https://docs.mistral.ai/studio/connectors/conversations)
gäller dokumenterat API, inte bevis för motsvarande begränsning i den
aktuella webbklienten. Officiell [GitHub-permissionstabell](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps)
visar bl.a. Issues write för att skapa issue och andra mutationer.
Ett Issues-write är alltså inte create-only. Contents/PR write kan
också omfatta mer än den godkända filen. Dokumentation läst, varken
aktuell installation, tillgängliga verktyg i Roberts klient, licens,
exakt modell eller särskild create-only/path-only-capability verifierade.

Rekommendation: prova först **befintlig isolerad PR-väg**, inte direkt
Skog, inte en ny issue-kanal som går runt PR-intake. Ett issues-only
alternativ kan diskuteras om det verkligen kan begränsas till en
inlämning och passar befintlig intake; inget sådant val här. Ingen
bred token, inga credentials i prompt, inget lån av ägarinloggning,
ingen installation/utökning av app, inget nytt MCP-hosting/API-köp.
Public repo är inte sekretessgräns. Branchskydd är inte filskydd eller
operation-/antalsspärr. En verktygslista/prompt är inte auktorisation.

### A – nästa ägarledda kontroll (ingen skrivning, ingen ändring)

Ägaren kan efter separat klarering inspektera befintliga inställningar:

1. I den faktiskt använda Mistral-klienten: namn/klient/plan, om GitHub
   App redan står Connected, exponerade operationer och möjlighet att
   begränsa dem, utan att trycka Connect/Authorize eller anropa verktyg.
2. På [GitHub App installations](https://github.com/settings/installations):
   redan installerad apps namn, installationsscope (endast Selected
   repositories och endast skogssikt-ai-reviews), exakta read/write
   permissionkategorier, eventuell user authorization och hur åtkomst
   tas bort. Läs inställningar för Actions, rulesets, environments,
   webhooks och secrets som metadata; visa ingen hemlighet, token eller
   privat uppgift. Kontrollera att Skog inte omfattas av skrivgranten.
3. Återlämna endast sanerade inställningsobservationer till huvud-AI.
   Ingen faktisk modellkörning krävs för UI-inventeringen. Om saknad
   anslutning, oklar installation/verktyg, bredare scope, mutationer
   utanför vald gräns eller osäker kostnad: HOLD; lämna allt oförändrat.

Särskilj en av Robert observerad UI-status från oberoende aktuellt
GitHub-bevis. Även vid korrekt repo-scope måste teknisk spärr för
exakt operation/fil/branch bedömas; om den breda anslutningen inte kan
avgränsas ska den manuella vägen kvarstå. En senare egen submit-only
grind kan övervägas med separat ägarbeslut efter konsekvensanalys,
inte som en ny parallell sanningskälla.

### B – separat framtida skrivpilot, ej godkänd eller utförd

Först efter A, verifierad least privilege och separat exakt
ägarklarering av modell/klient/identitet, data, kostnad (0 SEK extra),
tidsfönster, budget, stopp/revocation och publicering: en förhandsgodkänd
kort helt syntetisk UTKAST-fil med unikt review-ID. Befintligt kontrakt:
`docs/<review-id i gemener>`, `incoming/<review-ID>.UTKAST.md`, en PR
mot skyddad main, inga andra filer, inga issues/kommentarer, inga
workflows/inställningar eller merge. Fastställ före dispatch aktuell
exakt bas/head, filbyte/digest, no-duplicate och en operationstransaktion
utan retry; connectorns eventuella flera tekniska calls måste i så fall
ha specificerat separat tak. Om verklig teknisk avgränsning saknas
startas inte B. Fel, oklart svar eller utgången budget stoppar utan
retries; read-only avstämning före eventuell ny ägaråtgärd.
Huvud-AI verifierar separat PR-/commit-/diff-/byteevidens och relevant
app-/aktörsattribution, inte endast metadata i modellsvaret.
Ägaren godkänner disposition och separat återkallelse/negativtest i
särskilt säkert verifieringsscope; inget test mot verkliga Skog main
eller produktion. Ingen permanent promotion, drift eller autonom
uppdragskedja. PCP production HOLD.

Inga förberedda credentials, modellrequests, nya externa skrivningar,
repo-/app-behörigheter, kostnader, prod, källdata eller backlogg i denna
förstudie. Endast detta append och central handover på Skog-PR.

Publiceringspreflight: 23 observerade öppna PR, direkt state/head/filer,
nio äldre överlapp endast AI_HANDOVER.md; inget aktuellt, REVIEW exit 2.
Unika append på färsk main bevarar tidigare historik, ingen auto-merge.
Ny kontroll omedelbart före och efter PR-publicering.
