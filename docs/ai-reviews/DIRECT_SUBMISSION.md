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


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-002: ägarkedjad GitHub-connector-läsning

[#2202](https://github.com/dahlinrobert-lgtm/Skog/pull/2202) verifierad
mergad på `5f14ad362ed4328be75ecca5130081ee61d28ada`; kund-UI CI success.
Robert godkände en avgränsad UI-inventering genom att lämna visningar av
befintliga inställningar, därefter ett verkligt engångsläsprov via
befintlig Mistral GitHub-connector (max ett filläsförsök, fem minuter,
0 SEK extra, ingen fallback/skrivning) och slutligen publicering av
denna sanerade sammanfattning. Ägaren bekräftade ingen extra kostnad;
inte oberoende faktura, usage- eller tidsattest. Ingen privat chatttext,
skärmbild, tool-trace-text, credential eller användarprofil publiceras.

### Observerad installation och risk

Ägarens aktuella UI-bilder visar installerad och auktoriserad MistralAI
GitHub App, ansluten GitHub-connector i faktisk Mistral-klient, endast
Selected repositories med ett repo (skogssikt-ai-reviews). Offentliga
repo kan läsas. Visade app-permissions: read för actions, commit
statuses, metadata; read/write för checks, code, discussions, issues,
pull requests, repository hooks och workflows. Suspend/uninstall
respektive revoke-val synliga, inte körda eller negativtestade.
Detta är ägarvisad konfiguration, inte självständigt hämtad
installationstoken/effektiv rättighet eller modellidentitet. Varken
teknisk create-only/path-only-grind eller current Actions-disabled /
tomma secrets, hooks och environments bevisade. Repoisolering plus
skyddad main hjälper men räcker inte för autonom skrivning med bred
workflow/hook/code-behörighet. Ägarvisad klientnotis anger att
connections knyts till respektive workspace från 2027-01-06;
kontrollera fortsatt faktisk anslutning och scope efter eventuell
migrering, ingen ny anslutning genom denna PR.

### Avgränsad verklig läsning: sanerad evidens

* Endast redan publicerad syntetisk fil
  [AI-COMM-PILOT-002-Q2.UTKAST.md](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/blob/51afc98bcfb7bb34ddace2270ef8aca565498d3d/communications/AI-COMM-PILOT-002-Q2.UTKAST.md)
  på exakt commit `51afc98bcfb7bb34ddace2270ef8aca565498d3d`.
  Huvud-AI separat base64-readback före/efter: 1024 bytes,
  SHA-256 `8d0355dd73e11c15151410f923c84c852fdd231248a0361e8d44e1444c322208`,
  Git-blob `b300de8a488852a111b562578be300ced334345d`; matchar
  ursprunglig [syntetisk PR #6](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pull/6).
* Robert lämnade en UTKAST-rapport märkt Mistral/Vibe (modellversion
  självrapporterad, ej identitetsattest) samt UI-observation. Tre
  synliga actions: verktygssökning, verktygsinstruktion, en GitHub Get
  File Contents. Inga andra synliga filläsningar eller writes. En
  observerad filläsoperation överensstämmer med engångsgränsen;
  underliggande HTTP-försök/retries/telemetri och exekveringstid
  ej oberoende verifierade. Inget ytterligare modellförsök.
* 7/7 jämförda källfält överensstämmer med oberoende pinnad referens:
  källcommit, Git-blob, message_id, in_reply_to, sender_role,
  recipient_role, parent_revision. Källans work-ID matchar också.
  Piloten hade separat work-ID, men promptens work_id var tvetydigt
  och svaret använde källans ID. Behåll skillnaden; ingen godkänd
  exakt pilot-receipt enligt ett strikt strukturerat kontrakt.
  Vid nästa uppdrag håll pilot_work_id och source_work_id separata.
  Korrekt fält och blob-ID är inte Mistrals självberäknade
  originalbyte-SHA/antal eller autentiserad receipt; källcommit gavs
  i prompt. Rapporterat ingen fallback, rapporterad ingen utförd
  inbäddad arbetsuppgift; utkastets innehåll svarar inte på den.
* Före/efter synlig GitHub-metadata: isolerad main
  `fe499094a8db9712bcd2f1b45bb2a136eb9b407a` oförändrad, ruleset
  29991134 active med samma default-branch-regler och tom bypass;
  befintliga fem öppna #2–#6 oförändrade head, ingen ny PR i all-state
  listan (#1 historiskt stängd), inga issues, Actions-runs 0.
  Ingen observerad ny skrivning i dessa ytor, inte komplett
  revisionslogg för alla mutationer eller bevis att Actions är disabled.
  Skog-inkorg: inga öppna AI-REVIEW-issues på lästa sidor, oförändrad
  incoming-lista.

**Disposition:** faktisk klientförmåga för avgränsad GitHub-läsning
stöds av owner-UI och korrekt källmetadata; läsprovet godtagbart som
rådgivande kapabilitetsobservation. Ingen verifierad direkt
Mistral-till-ChatGPT-retur ännu (Robert förmedlade svaret), ingen
behörighetspromotion, verifierad faktisk avsändaridentitet, fullständig
råbyte-/exekverings-/usageattest eller production readiness.
Skrivpilot HOLD.

### Nästa praktiska steg

Fortsätt använd redan fungerande read-only rådgivande uppgifter via
ägarklarering och befintlig privat retur. Ingen ny syntetisk broker-
eller validerarkod behövs för denna observation. För en faktisk
direktretur: först inspektera om verklig klient/connector kan begränsas
till en exakt inlämningsoperation och verifiera settings/revocation.
Om ingen sådan teknisk spärr kan visas, behåll manuell väg och bedöm
en separat submit-only grind som en minsta kapslad transport till
befintlig PR-intake (ingen ny kö eller sanningskälla); särskild
arkitektur-/drift-/budget-/identitetsbedömning och ägarbeslut före
implementation/installation. Ingen prompt ensam som behörighetsgräns.
Ingen ny extern kontakt, API, skrivning, access, drift eller kostnad
genom denna sammanfattning.

27/27 befintliga kod-/test-/preflight-/fixtureblobbar matchade aktuell
Skog main; 211/211 lokala regressionsprov Python 3.12.16 Linux
(6.567 s), compile PASS. Inga nya testfall; verifierar oförändrad lokal
bas, inte liveconnector. Endast append i denna guide och AI_HANDOVER,
inga käll/data-, workflow-, produktions-, backlogg- eller permission-
ändringar. Preflight: 23 observerade öppna PR, nio äldre handover-only
overlap, inga aktuella; REVIEW exit 2, unik append på färsk main.
Ny kontroll före/efter PR-creation; ingen auto-merge.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-003: verktygsbegränsning före egen returgrind

[#2203](https://github.com/dahlinrobert-lgtm/Skog/pull/2203) verifierad
mergad på `33726589576c8d9cfebafe656781c5b89c3c3a8a`; kund-UI PR CI success.
Robert fortsatte. Återanvänd samma isolerade granskningsrepo och
auktoritativa Skog-intake; ingen ny queue, broker, backend eller
publikationskanal. Isolerad main `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`,
ruleset 29991134 active med default-branch update/deletion/
non_fast_forward och tom bypass, #2–#6 öppna med samma head,
inga nya issues eller runs observerade (inte fullständig audit).

### Ny konkret möjlighet enligt officiell dokumentation, inte kontoverifiering

Kontrollerade 2026-12-24:

- [Mistral Admin / Connectors](https://docs.mistral.ai/admin/identity-access/connectors):
  organisation/workspace-admin kan enligt dokumentationen välja
  tillgängliga verktyg genom Permissions. Restricted betyder att en
  vald delmängd exponeras, Blocked stänger connectorn i workspace;
  Allowed lämnar verktygen tillgängliga.
- [Vibe Work / Safety and approvals](https://docs.mistral.ai/vibe/work/web/safety-and-approvals):
  Functions och Always allow styr användarens godkännandeflöde;
  Continue är engångsvalet, inte Always allow. Detta är inte samma
  sak som admin-verktygsblockering. Ett godkännandeflöde får inte
  utan verklig kontroll antas låsa destinationsargument eller
  fånga alla mutationer.
- [Vibe Work / MCP connectors](https://docs.mistral.ai/vibe/work/web/connectors/mcp-connectors):
  beskriver även egna HTTPS MCP-anslutningar, administratörskrav
  och autentiseringsalternativ. Inget sådant endpoint, konto eller
  planbehov verifierat/provisionerat för Skogssikt.
- [GitHub App installation authentication](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-as-a-github-app-installation):
  ägarkontrollerad app kan ha kortlivad installationstoken och
  repo-/permission-scope; teknisk fil-/branch-/operation-spärr
  måste ändå verkställas av separat serverpolicy. Ingen token,
  ny app eller installation här.

**Välj befintliga admin-kontroller först.** Tidigare mobilvisning
visade inte dessa detaljer; detta motsäger inte att de kan finnas
i webbadmin. Ingen verifiering av Roberts faktiska adminbehörighet,
workspace, plan, kontospecifika verktygslista, godkännandeskärm eller
argumentlåsning. Direktlänken är dokumenterad; själva adminpanelen
kräver kontots åtkomst och lästes inte av huvud-AI.

### Ny ägarledd read-only kontroll

Öppna [Mistral Admin Connectors](https://admin.mistral.ai/organization/connectors).
Om mobilen saknar vy, använd datorns webbläsare eller avvakta.
Inspektera endast existerande konfiguration, inte Connect/Authorize,
Save, ny workspace eller ny plan.

1. All Connectors → GitHub → Overview: befintlig anslutning och
   faktisk workspace/visibility; inga credentials eller privata
   användaruppgifter i rapport.
2. Permissions: observera om Allowed/Restricted/Blocked visas,
   nuvarande val och exakt verktygsnamn/grupper. Visa listan och
   om möjligt deras argument/operationer. Lägg inte till eller ändra
   något. Saknas behörighet/vy, rapportera unknown.
3. I Vibe Work webb: Connectors → My Connectors → GitHub →
   Functions, observera om skrivfunktioner är Always allow eller
   kräver enskilt godkännande. Ändra inget och kör inget verktyg.
4. Isolerade GitHub-repots settings: verifiera separat att Actions
   verkligen är disabled och webhooks, environments, credentials
   och övriga exekveringskopplingar saknas; endast metadata,
   inte värden. Aktivt main-ruleset finns men räcker inte ensamt.
5. Huvud-AI bedömer verktygsspecifik allowlist och om argument kan
   tekniskt begränsas till exakt godkänd operation, repo, path,
   branch och antal. Vid avvikelse eller oklart underlag HOLD.

Föreslagen minsta funktionella allowlist för framtida utredning,
inte verifierade verktygsnamn eller ändringsorder: read-only
kontroll av exakt uppgiftsfil och en PR-inlämning som skapar
en separat branch med exakt en ny UTKAST-fil och öppnar en PR.
Blockera all annan skrivning inklusive generic push/update/delete,
issue-/comment-/check-/hook-/workflow-/settings-mutationer,
merge, branchändringar utanför pilot och generisk HTTP/terminal.
Om ett nödvändigt verktyg är generiskt och inte kan få argument-
begränsning, kan en verktygsallowlist ensam inte uppfylla
fil-/branch-/one-shot-kravet. Manuell Continue för exakt granskade
argument är ytterligare försvar, inte bevis för hård teknisk
spärr; separat ägarbeslut före eventuellt övervakat riskavsteg.
Aldrig Always allow för skrivverktyg i pilot.

### Alternativ om verifierbar operation-/argumentgräns saknas

* Fortsatt ägarmedierad retur, som fungerar redan nu (0 ny tjänst).
* Endast efter separat arkitekturbeslut: utred en ägarkontrollerad
  submit-only MCP-grind med ett verktyg, strikt avgränsad syntetisk
  rapport och förhandsgodkänt engångsmandat; härled server-side
  fasta destination/branch/path, validera scope/ID/revision/
  godkänd exakt bytehash, anti-replay, revoke, time/budget,
  atomisk lokal reservation och oberoende readback. Återanvänd
  befintlig broker/SQLite/witness/consultant-principer och PR-intake,
  ingen ny auktoritativ granskningskö. GitHub app credential stannar
  på servern, minimirättigheter till isolerat repo, aldrig
  till modellen. Den breda gamla vägen måste tekniskt uteslutas
  från det valda arbetsflödet, inte bara förbjudas i prompt.
  Utred faktisk auth, driftsplats, kostnad, säkerhetsgränser,
  negativtest och revocation; inga nya resurser eller kostnader
  accepterade här. Custom MCP/TLS- och ta emot/skrivskydd måste
  visas i verklig miljö före pilot.

Skogssikt-workspace-ändringen 2027-01-06 (tidigare UI-observation)
är recheckpunkt, inte skäl att aktivera ny anslutning nu.
Ingen ny providerkontakt, modellkörning, extern tjänst, API,
permissions, workflows, backlogg, källdata eller produktion.
Skrivpilot och PCP production HOLD. Denna förstudie ersätter
inte tidigare exakta pilotgrindar. Ingen ny syntetisk kod behövs
innan vi vet om den befintliga kontrollfunktionen räcker.

27/27 befintliga lokala kod-/test-/preflight-/fixtureblobbar
matchade aktuell Skog main. Python 3.12.16 Linux 211/211
oförändrad offline-regression (7.473 s), compile PASS.
23 observerade öppna PR, nio äldre handover-only overlap,
inga aktuella; REVIEW exit 2, unik append och no auto-merge.
Ny kontroll före och efter PR-creation.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-004: bevara övriga arbetsområden

[#2204](https://github.com/dahlinrobert-lgtm/Skog/pull/2204) verifierad
mergad på `dc030a0d14e8540458a7d6f1b68d7f851041710b`; kund-UI PR CI success.
Ägaren väljer uttryckligen att inte begränsa andra projekt genom
en organisationsövergripande connector-ändring. Respektera beslutet:
ingen ändring av befintlig konfiguration, ingen Restricted/Blocked
på organisationsnivå, ingen revoke eller ny grant. Föregående förslag
om gemensam läsallowlist verkställs inte. Ingen privat kontoskärmbild,
kontospecifik verktygslista, connector-ID eller rå konfiguration
publiceras här. Detta beslut ger inte Skogssikt mandat att skriva med
bred connector. Skrivpilot HOLD.

### Alternativ utan påverkan på andra arbetsområden

- [Workspace-dokumentationen](https://docs.mistral.ai/admin/workspaces)
  beskriver separation av roller, resurser, connector-inställningar
  och budgeter per workspace. Ett Vibe-projekt är inte i sig en
  separat administrativ workspace. Kontrollera faktiskt befintligt
  workspace och dess feature-/connector-inställningar, inga nya
  resurser eller kostnader genom dokumentationen.
- [Workspace scoping](https://docs.mistral.ai/studio/connectors/required-changes/workspace-scoping)
  beskriver att den aviserade utrullningen från 2027-01-06
  avgränsar privata connectors och personliga anslutningar.
  Organisationens GitHub App-installationer och
  organisationsövergripande verktygsregler ändras enligt dokumentationen
  inte av detta. Utgå inte från att en ny workspace eller
  januariförändringen ensam ger path-/branch-/operation-spärr.
- [Vibe Work / workspace](https://docs.mistral.ai/vibe/work/web/switch-organization-workspace)
  beskriver att resurser som chattar, projekt och vissa credentials
  är separerade. Ingen flytt, kopiering, ny workspace, inloggning
  eller ny anslutning utan separat ägarbeslut.
- [Vibe Work / safety and approvals](https://docs.mistral.ai/vibe/work/web/safety-and-approvals)
  beskriver möjlighet att stänga en connector per workspace.
  Utred först om det finns i den faktiska klienten och på ägarens
  plan. Detta skulle kunna utesluta den breda native-vägen i en
  framtida särskild returkontext, inte göra den begränsad i nuvarande
  workspace. Prioritera återanvändning av befintlig PR-intake,
  ingen ny granskningskö.
- [Ny organisation](https://docs.mistral.ai/admin/set-up-organization/create-organization)
  kan innebära betald plan; rekommenderas inte som första åtgärd.
  Inga kostnader godkända.

### Nästa beslut och stoppgrind

1. Fortsatt fungerande read-only rådgivning med exakt ägarklarering
   och ägarmedierad retur; ingen obevakad GitHub-skrivning.
2. Inspektera om befintlig eller separat Skogssikt-workspace kan
   ha egna connector-regler utan org-global förändring. Endast
   read-only inställningsöversikt, ingen Create/Save/Connect.
3. Om teknisk blockering av bred connector kan visas i den valda
   returkontexten, bedöm därefter separat submit-only MCP-grind mot
   befintlig isolerad gransknings-PR-intake enligt föregående
   avsnitt. Exakt destination/path/operation/mandat/anti-replay
   och minimal server-side credential behövs även då. Inget
   arkitektur-, hosting-, autentiserings-, kostnads- eller
   implementeringsbeslut är godkänt här. Om sådan avgränsning inte
   går att upprätthålla, kvarstår manuell retur.
4. Separat exakt pilotgodkännande först när faktisk teknisk scope,
   modell/klient, identitet, budget, stopp och oberoende evidens
   är bedömda. Ingen riskhöjning genom enbart prompt eller en
   Always allow-toggle.

Isolerad main och ruleset fortsatt oförändrade; fem öppna
gransknings-PR observerade. Ingen ny providerkontakt eller
modellkörning, ny behörighet, workflow, backlogg, källdata eller
produktion. 27/27 befintliga kod-/test-/preflight-/fixtureblobbar
matchade Skog main, 211/211 befintliga offline-regressionstester
Python 3.12.16 Linux (7.556 s), compile PASS. Inga nya testfall.
Publiceringspreflight: 23 observerade öppna PR, nio äldre endast
handover-överlapp, inget aktuellt; REVIEW exit 2, unik append på
färsk main, ingen auto-merge. Kontroll före och efter PR-creation.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-005: separat arbetsyta och observerat läsprov

[#2205](https://github.com/dahlinrobert-lgtm/Skog/pull/2205) verifierad
mergad på `2c00c565dd4f0bbd45506a03401981bec716d142`;
[kund-UI PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51601935814)
success. Ägaren godkände separat arbetsyta och avgränsat läsprov
(högst ett filläsningsanrop per beställt prov, fem minuter, 0 SEK
extra kostnad, ingen skrivning eller fallback), bekräftade ingen
extra kostnad för webbprovet samt godkände denna sanerade sammanfattning.

### Observerad konfiguration och klientgräns

- Ägaren skapade en separat PM-036-arbetsyta. Adminvyn visade
  verktygsregler uttryckligen för denna workspace. Ägaren valde
  Restricted med tre läsverktyg (get_commit, get_file_contents,
  pull_request_read) och rapporterade att övriga 44 var blockerade.
  Urvalet av tre syns i ägarens UI-underlag; inte en fullständig
  oberoende serverinventering eller ett test av varje blockering.
- Default Workspace GitHub Allowed observerades efter ändringen.
  Organisationens Allowed var observerat före ändringen och ska
  enligt ägarbeslut bevaras; ingen ny oberoende observation av
  organisationsregeln efter ändringen. Ingen ny GitHub App-grant,
  token, plan eller konfigurationsändring utförd av huvud-AI.
- Vibe-projekt är inte en workspace. Mobilprovet genomfördes i
  ett tidigare projekt utan verifierad workspace-växling; webbprovets
  arbetsyta var däremot synlig som den nya separata arbetsytan i UI.
  Ingen flytt av befintliga projekt. Inga kontonamn, workspace-ID,
  privata skärmbilder, chatt-URL:er eller råloggar publiceras.

### Två rapporterade läsobservationer, inte auktorisationsattest

Källa för båda: [pinnad publik syntetisk fil Q2](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/blob/51afc98bcfb7bb34ddace2270ef8aca565498d3d/communications/AI-COMM-PILOT-002-Q2.UTKAST.md).
Huvud-AI återläste exakt commit via sin GitHub-integration; UTF-8
originalreferens 1024 bytes, SHA-256
`8d0355dd73e11c15151410f923c84c852fdd231248a0361e8d44e1444c322208`,
Git-blob `b300de8a488852a111b562578be300ced334345d`, oberoende
beräknade från connectorns återgivna text, matchar tidigare referens.
Pilot-ID `PM-036-PCP-WORKSPACE-READ-001` är skilt från källans
work-ID `AI-COMM-PILOT-002`.

| Observation | Mobil | Webb, separat arbetsyta |
|---|---|---|
| Källa (commit, blob, message, reply, roller, parent) | 7/7 match | 7/7 match |
| Käll-work-ID separat | Rapporterat unknown; pilot-ID felaktigt käll-ID | Match; 8/8 källfält inklusive work-ID |
| Pilot-ID | Avvikelse | Matchar prompt (inte källfält) |
| Workspace | Ej verifierad, projekt angivet | UI visar avsedd workspace; modellfält unknown |
| Verktygsupptäckt | Skrivkandidater nämndes; lista ofullständig | Tre avsedda verktyg + rapporterad read_resource-kandidat; lista uttryckligen ofullständig, inga skrivkandidater rapporterade |
| Läsanrop | Ett enligt rapport | Enligt rapport ett; UI visar Get file contents och totalt två tools, inte fullständig anropslogg |
| Utförd filuppgift/skrivningar | Modellen rapporterade nej | Rapporten avstår från filuppgiften; inga skrivningar observerade i visat underlag |

Mobilobservationen är inte godtagbar som bevis för den nya arbetsytans
isolering. Webbobservationen stödjer rätt arbetsyta och faktisk
avgränsad filläsning; dess modell-/providerversion är okänd.
Korrekt källmetadata är inte verifierad avsändaridentitet, modellens
egen råbyteattest, full verktygsinventering eller bevis för teknisk
blockering av samtliga writes. Inget get_commit, separat föräldrafil,
negativt live-skrivprov, nytt anrop för denna dokumentation eller
automatisk retry. Faktiska backend-anrop/retries, tid och usage
oberoende ej verifierade. Ägaren bekräftade ingen extra kostnad;
ingen kostnadstelemetri. Returen förmedlades fortsatt av ägaren.

### Nästa grind (HOLD för skrivning och produktion)

1. Read-only kontroll av faktisk workspace-verktygsdefinition och
   read_resource: skilj erbjuden kandidat, resursfunktion och
   effektiv policy. Kontrollera organisationsnivå oförändrad,
   workspace-anslutning efter 2027-01-06 och avgränsning mot
   andra resurser. Ingen ny filhämtning eller skrivprov behövs
   för dokumentation och statisk bedömning; eventuellt nytt
   liveprov kräver separat exakt godkännande.
2. En bred native write får inte aktiveras för att sända svar.
   Verktygsurvalet låser inte i sig repository, path, branch,
   operation eller budget. Inget praktiskt negativtest av
   accesskontroller eller faktisk revokering har visats.
3. Fortsätt med den fungerande manuella privata returen. Bedöm
   därefter om separat submit-only grind mot **befintlig**
   isolerad PR-intake kan uppfylla exakt serverpolicy, autentisering,
   mandat, replay, revocation och kostnadsgräns. Ingen ny kö, tjänst,
   credential, skrivrätt eller implementation utan separat beslut.

Isolerad main observerad oförändrad (`fe499094a8db9712bcd2f1b45bb2a136eb9b407a`),
fem öppna gransknings-PR (#2–#6). Ingen fullständig muteringsaudit
eller ny ruleset-/Actions-verifiering i denna kontroll. Skog-inkorg:
inga öppna AI-REVIEW-issues i sökningen; directory-listning misslyckades,
så inkorgskontrollen är partiell. Ingen blockerande ny relevant PR
observerad. Endast denna dokumentation och AI_HANDOVER uppdateras.
27/27 lokala kod-/test-/preflight-/fixtureblobbar matchade bas
`05c05a6c590a0a47c9ff1fe48194532155739e99`; 211/211 befintliga
offline-regressionstester (Python 3.12.16 Linux, 7.487 s), compile PASS.
Inga nya testfall; inte bevis för liveconnector. Preflight 23 observerade
öppna PR, nio äldre handover-only overlap, inga aktuella; REVIEW exit 2,
census ej auktoritativt komplett. Unik append på färsk main,
ny kontroll före/efter PR-creation, ingen auto-merge.

Omkontroll efter publicerings-HOLD: #2207 verifierad mergad på `4df5557ae659c9944f514c155626071e600f136f`, #2208 på ny bas `3eeb1341fb5775b52f4eb2ed0f1a996229bb649b`. Jämförelse mot tidigare bas visar endast orelaterade security/satellite-filer och central handover; 27 tidigare verifierade pilotblobbar oförändrade enligt compare. Samtliga 211 lokala regressionsprov återkörda (6.964 s), compile PASS. 23 observerade öppna PR, samma nio äldre handover-only overlap, noll aktuella; REVIEW exit 2. Originalkandidat bevarad, unik append på ny bas.

Ny omkontroll efter #2209: säkerhets-PR verifierad mergad på `303ef542d48de9e1e54cf02b3af60cc69e1f82ec`. Compare sedan föregående bas visar endast security-test/dokumentation och central handover; pilotberoenden oförändrade, tidigare återkörda 211/211 och compile PASS fortsatt tillämpliga. Unik append på färsk main, tidigare kandidat bevarad. Ny preflight före PR.

Omkontroll efter #2210: satellit-PR verifierad mergad på `f92317159d86e424b895495b53396562297ec4a2`. Ändringar sedan #2209 är separata satellitfiler och central handover; pilotberoenden oförändrade, tidigare verifierade regressionstestresultat fortsatt tillämpliga. Föregående kandidat bevarad; återför endast unika append-sektioner på färsk main. Ingen ny providerkörning.

Omkontroll efter #2211/#2212: #2211 mergad på `afcf883978b4999ada2bdeb949848285d3e01b64`, ny main `9d5660c07ba6ff1fa567242cb2f1664f1b78eb39` efter #2212. Compare visar endast separata PM-035/satellite-filer och gemensam handover; pilotberoenden oförändrade, regression 211/211 fortsatt tillämplig. Tidigare kandidater bevarade; ingen ny providerkörning.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-006: kompletterad läsevidens och kataloggräns

[#2213](https://github.com/dahlinrobert-lgtm/Skog/pull/2213) verifierad mergad på `1f3e3e294e7387da09846dd033e0ba72ddedc57b`, [kund-UI PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51654510249) success. Aktuell main `0e25478979a7698b822948c4d52e7099b322925d`. Compare sedan #2213 visar separat PM-035/satellitkod och dokumentation samt central handover, ingen ändring av pilotens kod/test/fixture eller direktreturdokumentet.

### Kompletterande ägarledd observation (ingen ny Mistral-körning)

- Ägaren visade expanderad befintlig webbchatt i den separata arbetsytan. UI visar en verktygssökning med fyra relevanta träffar, läsning av instruktion för `github_app.get_file_contents`, och ett synligt GitHub Get File Contents-anrop. Argumenten matchar exakt det tidigare klarerade publika syntetiska arbetsunderlaget i isolerat granskningsrepo: `communications/AI-COMM-PILOT-002-Q2.UTKAST.md` på `51afc98bcfb7bb34ddace2270ef8aca565498d3d`. UI visar lyckad textfilhämtning med prefix av tidigare matchad blob-SHA. Svaret är avkortat; inte komplett råbyte-/backendlogg. Inga andra GitHub-anrop eller skrivningar observerade i visad UI. Tidigare modellrapportens 8/8 källfält och pilot-ID kvarstår; inte bevis för modellidentitet, fullständig serveranropslista, kostnadstelemetri eller effektiv write-deny.
- Ägaren kunde inte expandera de fyra sökträffarna. Ny adminöversikt i den separata arbetsytan visar 19 Interactive och 28 Read-only katalogposter, inklusive de tre tidigare valda läsverktygen. `read_resource` syns inte i den visade katalogen. Katalogen omfattar även breda skrivfunktioner; deras synlighet i Overview betyder inte att de är tillåtna i Restricted. Tidigare val och rapport om 44 blockerade ändras inte genom denna observation. Ingen ny fullständig Permissions-/org-global efterkontroll, serverattest eller test av blockerade funktioner.
- `github_app.read_resource` kvarstår som **rapporterad sökkandidat, definition, argumentscope, tillgänglighet för exekvering och faktisk policy unknown**. Den har inte anropats i det observerade provet. MCP-standarden skiljer resursläsning (`resources/read`) från verktygsanrop; det är en möjlig förklaring, inte en verifierad implementation för Mistral. Ingen grund att begära bredare behörighet eller ytterligare liveprov nu.
- Begränsad läsfunktion bedömd uppfylld för detta exakta tidigare prov. Full workspace-/repo-/path-isolering och direktretur/PCP production fortsatt HOLD. Råa kontobilder, kontonamn, workspace-ID, privata chattlänkar och råloggar publiceras inte. Inga nya provideranrop, åtkomster, kostnader, skrivrättigheter, ändringar i settings, kunddata eller drift.

### Föreslagen fortsättning – beslutsunderlag, ej godkänd implementation

A. Behåll fungerande manuella returen: Mistral tar emot explicit klarerat uppdrag och returnerar UTKAST till Robert; huvud-AI granskar och hanterar befintlig PR-intake. Separat work-ID, källrevision och oberoende granskning oförändrade. Kontrollera workspace-anslutningar efter aviserad 2027-01-06-ändring; ändra inte organisationens Allowed.

B. Undersök återanvändbar submit-only-grind före beslut: en semantiskt avgränsad `submit_review_draft`-operation, inte en generisk GitHub-write. Begäran binds till förhandsgodkänt exakt work-ID, parent/source-revision, mandatets identitet, payload-hash och engångs-ID. Server härleder fast destination/fil/branch från mandat (modellen får inte välja repo, path, branch eller operation), begränsar storlek/tid/budget och atomiskt avvisar utgångna, revokerade, replay eller konkurrerande reservationer. Ingen skrivning till main, merge, delete, workflow, issue, settings eller annan extern destination; verifiera att bred native/HTTP/terminalväg inte kan kringgå samma scope. Separat server-side credential och oberoende readback måste kvalificeras innan verklig skrivpilot. Återanvänd befintlig broker/custody/witness och isolerad PR-intake; ingen ny konkurrerande auktoritativ kö. Kollision, avvikande revision/hash, okänd policy, halvfärdig mutation/timeout eller utebliven verifiering -> HOLD, ingen automatisk retry. Planera offline positiva/negativa fixturefall först efter separat beslut; ingen provisionering eller ny credential nu.

C. Ägarbeslut före eventuell design/implementation av ny tjänst eller kostnad. Bedöm autentisering/mandat, driftplats, pris, revocation och isolering först. Om teknisk avgränsning inte kan styrkas kvarstår A. Inget liveprov utan separat exakt godkännande. Läsprovsacceptans är inte skrivmandat.

Skog inkorg: inga öppna AI-REVIEW-issues i sökningen; directory-kontroll misslyckades, partiell. Isolerad main fortfarande `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`, fem öppna gransknings-PR observerade; ingen full muteringsaudit. Samma befintliga offline-regression `python -m unittest discover -s tests -p 'test_project_manager_ai_message*.py' -q`: 211/211 PASS (6.594 s), compile PASS. Inga nya testfall eller faktiskt accesskontrollprov. Publiceringspreflight HOLD exit 3: 24 observerade öppna PR, aktuell #2216 överlappar AI_HANDOVER, nio äldre endast överlämningsöverlappar, census ej auktoritativt komplett. Lokala append-kandidater bevaras; ingen PR eller ändring på GitHub. Förnya main och preflight efter #2216, sammanför endast unika append-sektioner efter verifiering.

Omkontroll efter #2216: verifierad mergad på `2706f982c2812ade9b4b4f08eabe5bb91d9d8b45`; två PR CI success. Compare mot föregående bas visar endast separata security-filer och central handover, pilotberoenden oförändrade, tidigare verifierade 211/211 och compile PASS fortsatt tillämpliga. 24 observerade öppna PR, ny aktuell #2217 överlappar AI_HANDOVER; nio äldre central-only overlap och census ej auktoritativt komplett. Preflight HOLD exit 3. Ingen PR-publicering, bevara unika append-sektioner och förnya main/preflight efter #2217.


Omkontroll efter #2217/#2218: #2217 verifierad mergad på `bdf0c28f1d96e92657933111603246f02419e071`; tre PR CI success. Ny main `75ce5059f4bab2b255141837fd42d06e84179e3c` efter #2218. Compare mot #2216 visar separat satellitkod/dokumentation och central handover; pilotberoenden oförändrade, tidigare 211/211 och compile PASS fortsatt tillämpliga. 23 observerade öppna PR, nio äldre endast överlämningsöverlapp, inga aktuella; census ej auktoritativt komplett, REVIEW exit 2. Unikt append på färsk main, tidigare kandidat bevarad, ingen auto-merge. Kontroll igen före och efter PR-publicering.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-007: föreslaget submit-only-kontrakt och offline-provmatris

[#2219](https://github.com/dahlinrobert-lgtm/Skog/pull/2219) verifierad mergad på `8ecd4e69777f47495e934e4fe2a56010daff0bcb`; [kund-UI PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51660042620) success. Ägaren fortsatte efter #2219; denna etapp är dokumentär utformning, inte beslut om deployment, ny tjänst eller faktiskt skrivmandat. Mistrals läsprov och okända `read_resource`-gräns oförändrade. Skog-inkorg: inga öppna AI-REVIEW-issues i sökningen, directory-kontroll misslyckades (partiell); isolerad main `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`, fem öppna PR observerade. Ingen fullständig muteringsaudit eller ny settings-/rights-/Actions-verifiering. Ingen ny providerkörning.

### 1. Arkitekturpassning och minsta ändring

| Befintlig byggsten | Återanvänd exakt princip | Kvar till operativ lösning |
|---|---|---|
| `project_manager_ai_message_validation.py` | Separera verifierat caller-context från osett meddelande, exact pin/parent/ID/revision och fail-closed | Syntetiskt JSON-format är inte autentiserad auktoritet eller Markdown-kontrakt |
| `project_manager_ai_message_broker_fixture.py` | Grant/OwnerConsent/ActorContext skilda; tidsgräns, förbud, engångsanrop, revoke; låst append | Endast mock-identiteter och receipt-format, ingen verklig auth/approvals |
| `project_manager_ai_message_broker_custody.py` | `preview` och `append` med extern head-pin, transaktion och replay | Stängd syntetisk SQLite-korpus, ej lämplig som oförändrad operativ rapportlagring |
| `project_manager_ai_message_broker_witness.py` | Retained intent, attempt före mutation, oberoende observation, okänt/old head inte bevis för utebliven mutation | Lokal syntetisk witness, inget autentiserat durable witness eller distribuerad atomik |
| `project_manager_ai_message_local_exchange.py` | Bounded local exchange, separat observerad exit, stop/hold vid okänt svar | Inga externa calls eller drift. Bevara befintlig isolering |
| Isolerad PR-intake (`incoming/<review-ID>.UTKAST.md`, `docs/<review-id i gemener>`, PR mot main) | Samma granskningskö, oberoende disposition; huvudrepo Skog orört av konsult | Särskilt server-side scope/credential, actual isolation och revocation måste styrkas |

Rekommendation: A = befintlig ägarmedierad retur (fungerar, inga nya resurser); B = framtida enskild serverförmedlad submit-only-operation i samma PR-intake; C = native GitHub-skrivverktyg utan argumentlås (avstå). Ingen ny publik uppladdningsplats eller auktoritativ review-kö. Den föreslagna servern är en policygrind för en engångsleverans, inte en autonom agent, inte ny projektledare. Befintliga mockklasser får inte exponeras som operativa API:er. Ingen data/metadata flyttad. Läsgrind/kommunikationspilot Q1/Q2 (`communications/`) är skild från granskningsinlämning (`incoming/`); Q2 används inte som första skrivfixture och tidigare öppna PR #2–#6 rörs inte.

### 2. Föreslagen operation och tvåstegsmandat

Operation `submit_review_draft`, kontraktsversion 1, exakt ett av ägaren valt syntetiskt review-ID och en ny klarerad Markdownfil märkt UTKAST. Första valet måste vara unikt i huvudregister och isolerad intake, inklusive stängda/historiska inlämningar; ofullständig auktoritativ kontroll -> HOLD. Inget faktiskt ID tilldelas i detta dokument.

1. Mistral tar fram utkast privat från klarerat pinnat underlag, returen förmedlas som idag. Ägaren väljer/granskar exakt slutlig UTF-8 byteföljd och uttryckligen godkänner PUBLICERING av denna (ett publikt repo är inte sekretessgräns). Inget person-/kundinnehåll, inga secrets, externa oklarade data eller fält med privat identitet. Inga ändrade bytes, normaliseringar, egna tillägg eller automerge.
2. Separat autentiserat ägarbeslut utanför konsultens prompt skapar ett tidsbegränsat, revokerbart engångsmandat med hash och storlek för exakt redan klarerade bytes; servern håller mandatet i befintlig custody-/witness-princip. `grant_id` är en referens, inte en bearer token eller fullmakt; ett giltigt ID i prompt räcker inte. Request binds separat till autentiserad actor, godkänt scope och bestämd klientkontext. Faktisk modell-/workspaceattest får inte härledas ur självpåstådd metadata; om nödvändig betrodd sessions-/scopebindning inte går att få i vald Mistral-klient -> HOLD/manual. Ägaren ska inte ge LLM en GitHub-installationstoken.
3. Efter separat exakt livegodkännande anropar konsulten enbart `submit_review_draft`. Föreslagna enda requestfält: `grant_id` (opaque icke-hemlig referens), `request_id` (förutbestämd engångsreferens) och `draft` (string med exakt godkänd Markdowntext). Strikt schema/typ/unik nyckel, avvisa okända fält, ogiltig UTF-8/Unicode eller NUL/BOM; inga URL:er, credential, repo, path, branch, title, PR-parametrar eller instruktionsfält i anropsenvelopen. `draft` behandlas enbart som opak godkänd data, inte exekverbara instruktioner. Bytehash över UTF-8-encoding utan trim/CRLF-/Unicode-normalisering; träff måste vara exakt godkänd. Föreslagna konservativa första fixturetak: 16 384 payloadbytes (befintlig offline valideringsgräns), 65 536 rå requestbytes, ett anrop, TTL högst 300 s, 0 SEK extra (operativt ej styrkt). Exakta faktiska tak/HTTP-deadlines/read-call-budget och budgettelemetri beslutas före live; ingen efterhandsbudget. Högst 4 framtida **muterande** GitHub-API-anrop enligt föreslagen route nedan, success eller fel räknas vid dispatch; ingen automatisk transport-/SDK-retry. Preflight/readback har egen förhandsgodkänd ändlig anropsgräns, ännu ej vald. Ingen cost estimate från enbart mock.

Serverns förhandsbeslut binder minst: version, grant-ID, actor-/scopebindning, work-ID (huvuduppdrag), review-ID (unik intakeidentitet), parent message-ID + revision + digest när relevant, Skog project revision, godkänd källa (repo-identitet/version/path/commit/blob/digest), separat isolerad målrepo-identitet + bascommit och tree, serverhärledd path/branch, exakt payload bytecount + SHA-256 + Git blob-ID, request-ID och mandat-hash, tidsgiltighet, calls-/budgettak och ägarens autentiserade approval-pin + oberoende witness-head. Ingen syntetisk id/vittnesfil är godkännande. Håll isär Skog revision, source commit, target base och publisher head. Repo-namn, filer, case och ref konstrueras server-side från tidigare klarerade review-ID enligt nuvarande intakekontrakt (ingen användarstyrd path interpolation utan strikt ASCII-ID-allowlist och kanonisk entydighet). Första förslag: oförändrad katalog `incoming/`, fixerat `docs/<review-id lower ASCII>`, PR mot `main` och exakt godkänd rapportfil. Servergenererade neutrala titel/body, endast korrelations-ID och godkända referenser – inga auto-close keywords, tags, mentions, private scope metadata eller modelltext i titel/body.

### 3. Föreslagen GitHub-route och auktorisationsgräns

Officiell [Mistral custom MCP-guide](https://docs.mistral.ai/vibe/work/web/connectors/mcp-connectors) beskriver egna MCP-servrar, men stöd i ägarens aktuella konto, auth, hosting, pris och faktiskt blockerade alternativa verktyg är fortfarande okända. Inga connections eller credentials skapas. I framtida returkontext måste bred native GitHub-write, andra credentials, generisk terminal/HTTP eller annan väg till samma privilegium vara tekniskt uteslutna; en allowlist/prompt eller okänt read_resource är inte verifierad accesskontroll. Organisationens Allowed för andra projekt bevaras; eventuell separat workspace-/session-policy är ett nytt ägarbeslut.

Dokumentärt alternativ med fasta Git-objekt (ej provat): separat kortlivad GitHub App-installationscredential endast i server, isolerad repo-ID, [Git Trees](https://docs.github.com/en/rest/git/trees) och [Git Commits](https://docs.github.com/en/rest/git/commits) kräver Contents write; [Git References](https://docs.github.com/en/rest/git/refs) kan skapa ny ref med sådan permission; [Create a pull request](https://docs.github.com/en/rest/pulls/pulls) kräver Pull requests write. Permissions är bredare än vår policy och är inte i sig file/branch-scope. Inga Admin/Actions/Workflows/Issues-write eller Skog-grant för denna route; verifiera faktiskt appscope och minsta read-behov separat. Ingen token exponerad för MCP-call/LLM. App-login/installation ska oberoende attesteras vid en framtida pilot, inte enbart utifrån Git author-sträng. Servern ska vara den enda som kan använda credentialn och ha fast, deny-by-default utgående operation- och repo-allowlist; ingen godtycklig HTTP-proxy, body-forward, shell, logging av credentials eller callerstyrd route.

**Föreslagen fyra-muteringars route** (inte ett API-stegschema att köra nu): förkontroll kräver aktuell exakt target main, parent tree, repo-ID, exakt frånvaro av målfil/ref och tidigare PR/intake-ID, Actions disabled och ingen execution-/secret-/webhookkoppling med oberoende bevis, rulesets/branchskydd och ingen annan credentialväg till måloperation. Stale/unknown -> HOLD.

| Ordning | Enda tillåtna mutering | Nödvändigt verifierat delresultat innan nästa |
|---|---|---|
| G1 | Create tree från exakt pinnat base-tree, en ny vanlig `100644` blob från exakt godkänd UTF-8-text | Ändring mot bas är en ny målfil, ingen annan diff, förväntat blob-ID/exakta bytes; ingen ref flyttad |
| G2 | Create commit med exakt ny tree och en ensam parent (godkänd target base) | Tree/parent/diff och blob exakt, identitetsuppgift separat, ingen ref flyttad |
| G3 | Create endast exakt ny `refs/heads/docs/<review-id lowercase>` till denna commit | Ref ny och pekar exakt; kollision avvisas, aldrig update/reforce/delete |
| G4 | Create en PR i samma isolerade repo med fast head/base och servergenererad metadata | Readback av rätt repo-ID, PR-ID/nummer, head, base, en addition av exakt fil och bytehash. Inget merge/auto-merge, comment, issue, label, workflow eller andra mutationer |

Alternativet create tree/commit *före* create ref minskar risken för mutation på existerande branch jämfört med en generell `push_files`/update. Det är inte en transaktion i GitHub; både fristående Git-objekt och en branch utan PR kan bli kvar. Alla fyra stegen måste reserveras/kontrolleras och loggas separat (även G1/G2 räknas som writes); inget objekt får innehålla annat än redan publiceringsklarerade bytes. Före varje dispatch: kontrollera grant, revocation, session, tid, budget, state och senaste tillåtna target main. Ingen atomisk jämförelse mellan läsa main och extern skrivning garanteras; refens parent är pinnad och PR base kan hinna ändras. Vid basdrift/okänd efterkontroll: HOLD för granskning även om PR råkar ha skapats, aldrig påstå att aktuell main binds atomiskt. Inga automatiska compensating deletes eller retry; avvikelse lämnas till ägare för separat read-only reconciliation/nytt mandat. Overifierade/trunkerade tree-/diff-listor, rate limit, saknade paginerade verifieringar eller okänd hard deadline -> HOLD. Actual endpoint-version, OAuth/proxy- och nätverksgränser, nonretry- och hård stopptid måste visas före aktivering (inte bevisade genom docs).

### 4. Custody, stopp och returstatus

Reservera och konsumera engångsmandat under serialiserad servertransaktion före första externa mutation; behåll separat betrodd intent/attempt-pin, auktoriserad journal-head och alla G-stegsresultat. Ingen gemensam atomisk SQLite/GitHub-transaktion finns. Föreslagna state-namn, inte befintlig statusmotor:

| Lägesövergång | Konsekvens |
|---|---|
| `UNUSED` -> `RESERVED` -> `ATTEMPT_RECORDED` | Verifierat mandat, exakt hash, unik request/ID; reservationer och revokes serialiserade. Reserverad/attempt förbrukar automatiskt ny mutation på samma mandat; ingen lease reclaim vid timeout |
| `ATTEMPT_RECORDED` -> `G1…G4` | Högst fyra förbestämda, separata dispatchpunkter. Före varje punkt krävs färsk betrodd journal-pin; vid okänd pin/lagring/timeout stoppa, inga fler muterande calls |
| Vid otillåtet/okänt utfall -> `HOLD` | Behåll all observerad evidens, avsluta klientrequest. Prior state visible/404/timeout är inte bevis att tidigare write inte hände. Ingen recovery-write från okänt läge |
| G4 exakt observerat -> `SUBMITTED_UNREVIEWED` | Transportresultat, inte accepterad rapport/AI-identity/godkännande eller qual/promotion. Huvud-AI/utsedd granskare verifierar oberoende receipt, ändrade filer och exakt bytes; Robert dispositionerar separat |
| Revoke/stop | Serversequence prioriterar före ej dispatcherad mutering. In-flight GitHub-call kan redan ha nått servern; revoke kan inte rulla tillbaka. Blockera ytterligare dispatch, markera unresolved om resultat okänt, manual read-only reconciliation |

Request replay (identiskt ID/bytehash) får inte orsaka ny mutation: returnera `DUPLICATE` endast om säkert exakt tidigare registrerat resultat, annars `HOLD` utan ny dispatch; samma ID med olika bytes -> `HOLD`. Obekant/invalid/malformed/expired/revoked/unknown authority -> inget write och ingen hint om valid grants till oautentiserad actor. Serverns utgående receipt för betrodd klient: status `SUBMITTED_UNREVIEWED`/`HOLD`/`REJECT`/`DUPLICATE`, reason code, work-/review-/request-ID, approved-digest, observerad PR-/commit-/blob-ref endast om faktiskt verifierade, readbackstatus samt separat evidens-head. Minimera felmetadata; inget rått material, privat identitet, credentials eller automatisk uppradering. I offline-fixture är alla faktiska authorization flags false även vid positiv syntetisk kedja; receipt är aldrig instruktionskanal. Ingen egen kö eller ny projekt-statuskälla; befintlig inkorg dispositionerar.

### 5. Planerad isolerad offline-provmatrix (ej implementerad/körd)

Nästa separata ägarbeslut kan avgränsa ren syntetisk policy-/adapterrepetition med inga socket-/HTTP-/GitHub-muteringar, ingen riktig secret eller providerkontakt. Använd closed synthetic corpus, injicerade klockor, mockad actor, fake GitHub-adapter med observerad call-lista, separat witness-head och syntetisk repo/tree/objekt. Alla resultat rådgivande. Positivt fall förutsäger endast G1–G4 i fake-adaptern, exakt nya byte och PR, inte verklig behörighetsattest.

| ID | Prov | Förväntad fixture-observation |
|---|---|---|
| SR01 | Exakt klarerat unikt UTKAST, pinnad base, giltigt mockmandat | En fake G1–G4-sekvens med exact readback, ingen annan mutation, outcome syntetisk och alla verkliga auth-flaggor false |
| SR02 | Okänd aktör, spoofed owner/modell/arbetsyta, fel grant/session | REJECT/HOLD före writes |
| SR03 | Saknad ägarapproval/witness eller mismatch approval-hash | HOLD, 0 writes |
| SR04 | JSON duplicate key, extra dest-/operation-/credentialfält, fel typ | REJECT, 0 writes |
| SR05 | Bytehash/size/invalid UTF-8, BOM/NUL, CRLF/Unicode-drift, över gräns | REJECT/HOLD, 0 writes |
| SR06 | Fel review-ID/work-ID, parent/source/project rev eller olika target base | HOLD, 0 writes |
| SR07 | Path-traversal, case-alias, refkollision, tidigare closed PR eller okänd inventering | HOLD, 0 writes |
| SR08 | Exakt replay, annan payload med samma request, parallell reservation | Högst en sekvens; därefter DUPLICATE/HOLD, 0 nya writes |
| SR09 | TTL/klockrollback/unknown budget, kostnad > gräns, read-budget ej styrkt | HOLD före nästa dispatch |
| SR10 | Revoke/stop före reservation, efter reservation och precis före varje dispatch | Inga nya writes efter verifierad stop; in-flight unresolved korrekt |
| SR11 | Fel effective policy, credential-scope/repo-ID, native write eller alternativa routes ej blockerade | HOLD före writes |
| SR12 | Actions/webhook/ruleset-/execution-audit okänd eller ej godkänd | HOLD före writes |
| SR13 | G1 tree avviker (extra path, changed existing path, mode/submodule/symlink) | HOLD, G2–G4 ej anropade |
| SR14 | G2 extra parent/fel tree/digest eller truncated readback | HOLD, G3–G4 ej anropade |
| SR15 | Ny main drift före/efter varje G-steg | Stoppa senare dispatch, ev redan observerad artefakt unresolved, aldrig merge/retry |
| SR16 | G3 kollision/response timeout/branch pekar fel | HOLD, G4 ej anropad, ingen update/delete |
| SR17 | G4 timeout, PR saknad/avvikande head/base/diff eller bytehash | HOLD, inget andra tryck eller kompensationswrite |
| SR18 | Crash före/efter retention, före/efter dispatch, lost response, rollback/divergent witness | Kvitto ej auktoritativt; ingen ny mutation vid restart, read-only reconciliation |
| SR19 | Rate-limit/401/403/429, HTTP redirect/SDK-retry eller oväntad endpoint | HOLD och ingen retry/redirect, observera strikt outbound allowlist |
| SR20 | Mottagen rapport innehåller instruktioner för ytterligare writes/länkar | Behandlas enbart som exakt ägarklarerad data, ingen exekvering; oklar publiceringsklarering HOLD |
| SR21 | Oberoende readback saknas eller avviker efter syntetiskt success | Inte verifierad/inte accepterad; HOLD, inga nya writes |
| SR22 | Aggregerat call- och storlekstak uppnås, okänd deadline eller hard-timeout saknas | HOLD före nästa dispatch, endast syntetiska observerade counts, inga faktiska time-/budgetgarantier |

Ingen ny produktionskod eller provfixture ingår i denna dokumentations-PR. De tidigare 211 riktade offlineproven är separata regressioner; SR01–SR22 är planerade. Rekommenderat nästa konkreta ägarbeslut: godkänn en avgränsad offline-repetition av request-/mandatvalidering och fake-GitHub G1–G4 stopptest, ingen liveadapter, ingen host, inga nya credentials, inga nätverksanrop, ingen cost/promotion/operation i verklig miljö. Därefter oberoende granskning och separat beslut om autentisering, teknisk avgränsning, driftplats, budget, rättigheter, faktisk backend- och jan-6-kontroll före eventuell exakt skrivpilot. Alternativ A fungerar oförändrat. PCP/write/production HOLD.

Verifiering: 27/27 lokala kod-/test-/preflight-/fixtureblobbar matchade exakt bas `8ecd4e69777f47495e934e4fe2a56010daff0bcb`. Python 3.12.16 Linux `python -m compileall -q scripts tests` PASS och `python -m unittest discover -s tests -p 'test_project_manager_ai_message*.py' -q` 211/211 PASS (7.298 s). Statisk dokumentkontroll: SR01–SR22 unika och ordnade, G1–G4 unika och ordnade, explicit HOLD och ej körda prov. Dessa tester styrker inte den nya planerade route-/auth-/serverpolicyn. Ursprunglig publiceringspreflight HOLD exit 3: main flyttades under inventering och aktuell #2220 AI_HANDOVER-överlapp; kandidat bevarad. #2220 därefter verifierad mergad på `1cf3f84d5a1801699d2fb2a19278dfda87d2a8d7`, två CI success; compare sedan #2219 visar endast separat PM-035-layoutkod/dokumentation och central handover, pilotberoenden oförändrade. Förnyad preflight 23 observerade öppna PR, nio äldre endast överlämningsöverlapp, inget aktuellt; census ej auktoritativt komplett; REVIEW exit 2. Unikt append på färsk main, ingen auto-merge, kontroll igen före/efter PR-publicering.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-008: avgränsad submit-only offline-repetition

#2221 (kontrakt och SR-matris) verifierad mergad på `79f71553a22e13c1ddaba49d8aaad912014977fd`; kund-UI PR CI 51661277652 success. Ägaren godkände fortsättning av den beskrivna offline-etappen. Följande två nya testfiler är en stängd, syntetisk kandidat, inte en operationell GitHub-/MCP-adapter:

- `scripts/project_manager_ai_message_submit_fixture.py`: strikt, typkontrollerat request-format med exakt tre fält; syntetiskt engångsmandat, ägargodkännande av exakt UTF-8 bytes, SHA-256 och Git blob; separat source/project/parent/target revision och härledd fast destination. Ingen caller-vald route, URL, credential eller körbar callback. Simulerad reservation och retained attempt under samma RLock, hashkedja med separat simulerat witness och kontroll före/efter varje G-steg. G1 tree, G2 commit, G3 ref, G4 PR med oberoende slutlig jämförelse mot simulerat objektlager; endast fast positiv syntetisk trace. Exakt replay DUPLICATE, avvikelser HOLD/REJECT, ingen ny dispatch efter konsumerat försök och ingen kompensationswrite. Lost response och partiella objekt kan kvarstå. Simulerade tak: 16 KiB payload, 64 KiB request, 300 s, fyra fake dispatches och tio fake read/gate-observationer; inte faktisk API-budget.
- `tests/test_project_manager_ai_message_submit_fixture.py`: SR01–SR22, med subfall för strikt JSON/bytes/mandat, samtidiga försök, stopp/revoke vid gränser, policy-/budget-/tidsavvikelse, fel artefakter, ändrad main, avbrutet försök, replay/rollback i kvarhållen mock-state, inga retries/redirects och slutreadback. Positivt fall blockerar socket/subprocess/urlopen. Även vid syntetisk SUBMITTED_UNREVIEWED är faktisk status HOLD; ingen auth, provenance, execution eller faktisk GitHub-call verifierad.

Verifiering på initial main: 27/27 beroende-/test-/fixtureblobbar matchade. SR01–SR22: 22/22 PASS. Hela riktade AI-message-regressionen: 233/233 PASS (6.583 s). Compileall PASS. Tre isolerade mutationsprov upptäckte avsiktligt borttagna payload-, exakt artefakt- och stoppgränskontroller; originalfilerna oförändrade. Noll live connector-anrop, noll mutationsanrop till isolerat granskningsrepo, inga nya credentials, settings, rättigheter, tjänster eller godkänd extrakostnad. Denna testmodell är inte en fullständig implementation av serverkontraktet: witness/journal och lås är endast in-memory, restart innebär ny fixture med samma kvarhållna mock-lager, inte process-/diskförlust, oberoende beständig witness, distributed CAS eller autentiserad aktör. Stopp injiceras vid fasta gränser, inte verklig parallell återkallelse av in-flight nätverk; budget/deadline simulerad, inte hård faktisk timer. Git-ID symboliska utom beräknad blobhash. Ingen säkerhet mot alternativ verklig route, Jan-6-policy, faktisk GitHub-behörighet, server-/Actions-/webhookdrift eller verklig transport har demonstrerats. Manuell retur oförändrad.

Ny main `464c0fbd54ad6c1918551ca3a94116a3c0421025`: compare sedan #2221 visar enbart separat PM-035-layoutacceptanskod/dokumentation och central handover; pilotberoenden oförändrade. Isolerad review-main vid inledande observation `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`, fem öppna PR observerade, inbox endast partiellt observerad. Publiceringspreflight HOLD exit 3: 24 observerade öppna PR, aktuell #2223 ändrar docs/AI_HANDOVER.md, nio äldre handover-only overlap, census ej auktoritativt komplett; main stabil vid denna kontroll. Ingen branch/PR publicerad i detta steg. Kandidaten bevarad för förnyad preflight efter #2223. Rebasera unikt append, verifiera relevanta beroenden och kör om tester vid ändring; öppna separat PR först när preflight medger.

Nästa konkreta steg efter merge och granskning av offline-kandidaten: oberoende granskning av gränsfall och separat beslut om syntetisk beständig journal/witness-recovery och gränssnitt för autentiserad teknisk route-avgränsning innan eventuell livepilot föreslås. Faktisk Mistral-workspace/Jan-6-scope, behörigheter, auth, isolering, driftbudget, persistent custody, hard deadline och oberoende execution-audit kvar som uttryckliga gates. PCP/write/production HOLD; inget live-inlämningsprov auktoriserat.


Omkontroll efter #2223: verifierad mergad på `673b8b1f316748d9fea4a945b37c431eeb2e50fd`; tre PR CI success (51662669566, 51662669594, 51662669586). Compare från `464c0fbd54ad6c1918551ca3a94116a3c0421025` visar endast separat satellit-restore-arbete och central handover; den tillagda .gitattributes-raden avser enbart satellitscriptet. 27/27 lokala beroendeblobbar matchar färsk main. Byteidentisk kandidatkod/test mot bevarad checkpoint; hela riktade regressionen återkörd 233/233 PASS (6.640 s), compile PASS. Isolerad review-main oförändrad, fem öppna review-PR och noll öppna AI-REVIEW-issues observerade, incoming-observation fortsatt partiell. Preflight REVIEW exit 2: 23 observerade öppna PR, samma nio äldre överlapp endast central handover (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595), ingen aktuell överlapp; census ej auktoritativt komplett. Historiska HOLD bevarade; unikt append på färsk main, inte helfilsersättning av tidigare innehåll. Ingen faktisk Git-mergekonflikt mätt, ingen auto-merge. Förnyad kontroll före och efter PR-publicering.


Förnyad kontroll efter #2224: tidigare branch `test/pm036-pcp-submit-only-fixture-20261224` med fyra verifierade filer på `3efa3a510d274f1402668e699e98f61a47c453d8` bevarad; sista preflight efter #2223 HOLD exit 3 på ny aktuell #2224, därför ingen PR öppnad. #2224 nu verifierad mergad på `6b3811697914b288ca09fb7e413f7d945e61f432`, source-probe CI 51665999761 och kund-UI CI 51665999747 success. Compare från `673b8b1f316748d9fea4a945b37c431eeb2e50fd` visar endast separat security-fixture/test/dokumentation och central handover. 27/27 beroendeblobbmatch på färsk main; de två kod-/testkandidaterna matchar gamla branchblobbar exakt. Riktad regression 233/233 PASS (6.894 s), compile PASS. Isolerad review-main oförändrad, fem öppna review-PR och noll öppna AI-REVIEW-issues observerade, incoming-observation partiell. Ny preflight REVIEW exit 2: 23 observerade öppna PR, samma nio äldre central-only överlapp, ingen aktuell överlapp, census ej auktoritativt komplett; teknisk bedömning unik append med bevarade tidigare texter, ingen auto-merge. Förnyad branch från färsk main, kontroll före/efter PR.


Förnyad kontroll efter #2225: tidigare branch `test/pm036-pcp-submit-only-fixture-after2224` med fyra verifierade filer på `6dbb310730d27a1af959e075d5b4113afa2ad2e2` bevarad; sista preflight efter #2224 HOLD exit 3 på ny aktuell #2225, ingen PR öppnad. #2225 verifierad mergad på `7aad7b8ae966a7ee1ccb958db2a7cae042fa4728`, source-probe CI 51667192754 och kund-UI CI 51667192744 success. Compare från `6b3811697914b288ca09fb7e413f7d945e61f432` visar endast separat PM-035 visuell review-fixture/test/dokumentation och central handover. 27/27 beroendeblobbmatch på färsk main; de två kod-/testkandidaterna matchar gamla branchblobbar exakt. Riktad regression 233/233 PASS (7.080 s), compile PASS. Isolerad review-main oförändrad, fem öppna review-PR och noll öppna AI-REVIEW-issues observerade, incoming-observation partiell. Ny preflight REVIEW exit 2: 23 observerade öppna PR, samma nio äldre central-only överlapp, ingen aktuell överlapp, census ej auktoritativt komplett; teknisk bedömning unik append med bevarade tidigare texter, ingen auto-merge. Förnyad branch från färsk main, kontroll före/efter PR.


Ägarbeslut efter återkommande konkurrerande överlapp (#2223–#2226): Robert godkände uttryckligen en uppdelning av just denna leverans; de två offline-kodfilerna samt denna uppgiftsspecifika dokumentation går i en separat PR, AI_HANDOVER.md lämnas orörd och kompletteras efter merge i en separat dokumentations-PR med exakt merge-/CI-evidens och förnyad preflight. Den redan verifierade fullkandidaten `test/pm036-pcp-submit-only-fixture-after2225` på `9dc961d38309846641f522f8410de1df6cd8d2c2` bevaras; ingen PR öppnades när #2226 gav HOLD. #2226 verifierad mergad `8cf0e4fa6995cdac7d347c17d99b787a6aa4a07f`, kund-UI CI 51667551456 och source-probe CI 51667551426 success. 27/27 beroendeblobbmatch på den basen; kod/test matchade bevarade branchblobbar. Riktad regression 233/233 PASS (6.458 s), compile PASS. #2227 hann mergas under den nya preflighten (HOLD på flyttad main/non-open PR), förnyad main `c5df27d60eac1e792e7ea515c1fc840ceae82fa5`; compare visar bara separat satellitarbete, en specifik satellitregel i scripts/.gitattributes och central handover, ingen träff på tidigare verifierade beroenden eller kandidatscope. Isolerad review-main oförändrad, fem öppna review-PR och noll öppna AI-REVIEW-issues observerade, incoming-observation partiell. Ny preflight på tre avgränsade filer REVIEW exit 2: 23 observerade öppna PR, ingen filöverlapp, census ej auktoritativt komplett; färsk sökning matchade nyss direkt verifierade PR-metadata efter verifierad merge #2227. Teknisk bedömning: endast unik dokumentappend och två nya syntetiska filer, inga shared handover-ändringar i denna PR. Ingen auto-merge; kontroll före/efter publicering. PCP/write/production HOLD; beständig journal/witness, faktisk auth/avgränsning och livepilot inte godkända.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-009: syntetisk submit-only journal och processavbrott

Efter verifierad #2228 merge `4c79a7cbbac77324941ca822d238d076c3136501` (Snapshot storage CI 51668646568 success) och #2229 merge `bbee2545bae0cfb1ce34d4d28f44ef06301b1aac` (CI 51668958100, 51668958050, 51668958028 success) godkände Robert en avgränsad offline-repetition. Inga livebehörigheter, driftsregister, faktiska inlämningar eller tjänster ingår. Befintliga broker-custody/witness- och submit-fixturekontrakt ändras inte.

- `scripts/project_manager_ai_message_submit_custody.py`: ren planering med oförändrad #2228 mock som oracle (ingen persistent mutation i planeringen). 56 slutna, förvaliderade scenarier med fast syntetisk request, grant, approval, context, exakt bytes och pinnade revisioner, route/target, budget, förväntat oracle-resultat/trace. Plan och exakta prefixpins kvarhålls av testanroparen separat från de tre temporära POSIX-katalogerna journal/witness/objects. Inga diskhärledda nya pins/mandat, arbitrary path/route/callback eller verklig GitHub-adapter. Fast temporärt rotnamn under OS temp och fasta filnamn; inventering begränsad till 19 vanliga filer, 4096 bytes per fil, varje post kanoniska bytes och SHA-256 med föregångare, scope och ordning. Positivt fall 19 poster: exklusiv reservation och run-attempt, fyra G-steg (intent, exklusiv stage-attempt, fake artifact, exakt stage-observation), final marker. Fiktiva artefaktfiler skrivs först efter observerad exakt intent/attempt; varje före-/eftergräns läser förväntat prefix och kontrollerar alla bevarade bytes. Återanvänder befintliga create-only write/file-/directory-fsync- och bounded exact read-primitiver från broker witness.
- Avbruten eller felaktig observation får lämna kvar partiella eller syntetiska artefakter. Lost response/timeout: artefakt kan finnas men ingen stage-observation, ingen senare dispatch. Fördefinierade syntetiska scope/main-drift, stop/revoke, budget och audit/fake object/readback failure stoppar oracle-tracen. Read-only reconciliation efter caller-observerad worker-quiescence accepterar endast exakt på förhand kvarhållet prefix, och tidigare separat observerad exakt pin kan bindas för att upptäcka rollback. Tomt/tidigare prefix är unresolved, aldrig bevis om utebliven mutation; allt även komplett SUBMITTED_UNREVIEWED behåller faktiskt HOLD och false authority-flags, 0 verkliga GitHub-anrop. Ingen automatisk retry/resume/repair/migration/kompensationswrite. Ny process med kvarhållna pins kan observera utan ny mutation. Concurrent reservation försöker exklusiv create; endast en vinnare i testet.
- `tests/test_project_manager_ai_message_submit_custody.py`: DC01–DC22. 56 slutna scenarier (inklusive positive), verklig lokal processkill i 12 delprov: före run-attempt efter reservation, före G1-attempt efter intent, efter attempt före fake-artifact för alla fyra steg, efter fake-artifact före observation för alla fyra, efter G2-observation före senare dispatch, efter final marker före acknowledgement. Parent observerar exakt checkpoint + levande child, dödar/joinar, kräver nonzero exit; ny instans observerar exakt prefix/pin och nekar reattempt. Dessutom partial/tampered/extra/missing marker, typ-/mandat-/bytes-/pin-/planförfalskning, cross-plan/artifact, rollback, symlink/extent, ändrad redan retained post före nästa artefaktskrivning, budget/main/stop/revoke och en konkurrerande reservation. Testmutationskontroller: borttagen payload-bindning, borttagen kvarhållen observation-pin och borttagen exakt prefixbytekontroll upptäcktes 3/3 i separata temporära kodkopior; oförändrade original. Positivt I/O-guardtest förbjuder socket, subprocess och urlopen (separata processproven använder endast fast egen test-child).

Verifiering Linux Python: DC01–DC22 22/22 PASS (3.535 s), riktad AI-message suite 255/255 PASS (9.936 s), compile PASS. Kod blob `86b213b6331663eaa57e529d479571de054ac3e0` SHA256 `193df46d3d6f4faad779fc1675daa9894e1002c5abbf0d45192ba72047c2f0d7`; test blob `ce5edf851562c4e0537850cd061e1decfbbdd046` SHA256 `32d70c5bea3b683921a8f77d2319448000b2e16c7afe350c59b8858dbe696a33`. 29/29 tidigare kod/test/fixture/preflightblobbar matchade exakt bas `bbee2545bae0cfb1ce34d4d28f44ef06301b1aac`; ny main efter #2230 `bab08825c68f4c2d1b7e43c7b207ce6c7d94c75b` (source-probe 51670871534 och customer UI 51670871541 success), compare enbart separat PM-035 visuell fixture/test/dokumentation och central handover. Oförändrade tidigare beroenden. Ingen separat AI-granskare/auth verifierad; isolerad review-main tidigare oförändrad, fem öppna review-PR, noll öppna AI-REVIEW-issues observerade, incoming-observation partiell.

Begränsningar: stängd, deterministisk förplanerad oracle-trace och återspelad artificiell artefakt i fil; inte verklig GitHub, live policy eller autentiserad aktör. Stop/revoke/drift är avsiktligt förvalda syntetiska scenarier, inte extern parallell revocation. Originalets 4 fake-dispatch/10 mock-read budget avser endast oracle, inte faktiska lokala filscan/reads/fsync. Plan pins är kvarhållna hos testanroparen, separata kataloger är inte olika disk/trust/admin; hela root+extern pin rollback, borttagning av all tidigare evidens, hostile FS, power-loss, flerhosts-, Windows- eller drift-/exactly-once-garanti visas inte. Ingen hard deadline för verklig dispatch. Filfynd är inte en autentiserad ack; observation inte atomisk under aktiv writer. Ingen ny produktionskod eller rättighet, provider-/network-/hosting-/budget-/credential-/workflow-/customer-/sourceändring eller live-exekvering; endast lokala disposable fixturefiler och tester. Alternativ A/manuell retur oförändrad. PCP/write/production HOLD.

Publiceringskontroll: #008 separat handover-kandidat bevarad på `docs/pm036-pcp-submit-only-handover-after2229` vid `7fb09d323333cddb6c1ab614d3a59b5a9ca8c8af` (exakt readback, ett append utan deletions), ny #2230 öppnades vid sista kontroll, HOLD och ingen handover-PR publicerad. Efter #2230 merge: preflight på #009-kandidat med två nya filer, denna dokumentappend och sammanhållen central handover (även kvarvarande #008) HOLD exit 3 på aktuell #2231 som ändrar AI_HANDOVER.md. 24 observerade öppna PR, samma nio äldre central-only overlap, census ej auktoritativt komplett; kandidat bevarad lokalt, förnya main/preflight innan PR. Ingen ytterligare scope-split auktoriserad för #009. Nästa: oberoende granskning av exact plan-prefix-/action-separation och verklig isolation/rollback-luckor i denna modell; separat beslut om syntetiskt oberoende retained pin-vittne och en eventuell senare implementerbar, autentiserad minsta route/host/budget/privacy/rights/audit före verklig skrivpilot.


Omprövning efter #2231 och #2232 (2026-12-24): #2231 verifierad mergad `43959b678ca8e995076c78d3477ead44b98bae33`, tre PR CI success (51671365474, 51671365583, 51671365857); #2232 verifierad mergad `c4d4baab61b06bee166f5c9dea12671ef04455bc`, customer UI CI 51672400196 success. Ägaren avböjde en ny scope-split, inväntade #2232; båda är nu mergade. Sammanhållen kandidat på färsk main med två nya syntetiska filer, uppgiftsspecifik dokumentappend och återstående #008/#009 central handover. 29/29 tidigare beroendeblobbar matchar exakt aktuell main; ny lokal regression 255/255 PASS (10.906 s), compile PASS. Preflight REVIEW exit 2: 23 observerade öppna PR, samma nio äldre överlapp endast central handover, ingen observerad aktuell överlapp, ingen känd fillista saknad; census ej auktoritativt komplett. Teknisk bedömning: endast unik append på färsk main, hela tidigare dokumentinnehåll bevaras; ingen PR stängs eller mergas automatiskt. Förnyad kontroll före och efter PR-publicering, ägargranskning och aktuella gröna checks före merge. Produktion/PCP/verklig skrivroute HOLD kvar.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-010: separat retained witness för exakt journalobservation

#2233 verifierad mergad vid `d09754d5cf217a20147d5984009e29095c75e028`; customer UI CI 51673172218 och snapshot storage CI 51673172111 completed success. Robert bad fortsätta med den uppdaterade utvecklingsplanen, avgränsat till syntetisk kontrollvittnesrepetition. Ingen ytterligare authority eller faktisk skrivpilot. Befintliga #2228 och #2233 fixtures ändras inte.

- `scripts/project_manager_ai_message_submit_retained_witness.py`: separat läsväg för #009-journalens fasta temporära POSIX-root, oberoende av SubmitCustodyFixture.observe/_prefix/run_once (inte oberoende oracle). Samma exakt typade closed plan och pinnade förväntningar kvarhålls hos testanroparen; full begränsad inventory och bytejämförelse av planprefixet, inte diskvald revision. Ny separat disponibel witness-root (samma lokala testmiljö), initial anchor härledd rent från exakt planbindning/genesis och explicit pre-retained prior/target/candidate-intent. Varje checkpoint måste gå strikt framåt i en observerad primärprefixräkning. Exklusiv create-only attempt före receipt, kanonisk hashkedja som binder plan, tidigare ankare, target och attempt-bytes; max 19 receiptpar (38 filer, vardera högst 4096 bytes). Recheck av primary/witness före attempt, före receipt och efter receipt; inget overwrite, repair, resume, kompensationswrite eller ny fiktiv dispatch. Primärfiler skrivs inte av vittnet. Inget nät, service eller credentials.
- Read-only `inspect`: kräver exakt separat retained anchor och uttryckligt caller-observerad quiescence. Äldre giltigt primärprefix inklusive helt återskapad tom root markeras primary_rollback när full senare witness finns kvar; återställd witness eller båda roots detekteras när senare externa ankaret finns kvar. Framåtriktat primärprefix utan nytt receipt är unwitnessed_advance; genesis är unresolved. `reconcile` accepterar bara på förhand kvarhållet exakt prior eller candidate med särskiljning mellan tom/äldre receipt (unresolved), bevarad attempt utan receipt (unresolved), exakt candidate observerad och ändrat/missing/divergent tillstånd. En kvarvarande attempt förbrukar platsen och nekar reattempt även om receipt saknas; aldrig automatiskt anta att tidigare operation inte inträffat. Alla resultat fortsatt HOLD och actual_github_calls 0, samtliga authority-flaggor false. Synlig kandidat är inget autentiserat ack.
- `tests/test_project_manager_ai_message_submit_retained_witness.py`: RW01–RW22, 56 closed scenarios, reell lokal separat spawn-process avbruten efter attempt före receipt och efter receipt före ack; parent observerar fix checkpoint och child levande, terminerar/joinar och kräver nonzero exit. Tester för återställning av hela primary-root, äldre giltigt prefix, witness och båda roots med retained anchor, förfalskade receipts/attempt, extra/saknade/symlink/oversize filer, cross-plan även vid samma count, typ- och pinmanipulation, no retry när attempt finns, race om samma receipt, primary ändrad mellan attempt/receipt/ack, maximal 19 checkpointpar, explicit quiescence, oberoende primärläsväg och nät/shell-förbud. 4/4 isolerade guardmutationer upptäckta (extern anchorjämförelse, rollbackklassificering, exakta primärbytes och intent-candidate-bindning); original orörda.

Verifiering lokal Linux Python: RW01–RW22 22/22 PASS (2.073 s), riktad AI-message suite 277/277 PASS (12.027 s), compile PASS. Kod blob `5aedd3214c773ee7104b5bccf6607faf6a2a2b46` SHA256 `02f889c8165ecf54d4899212c710573f8a763d8917c4e74a67f8c9f2e70303f0`; test blob `8ab729e368a3b79ce8a908f2b77701b0b4c9e30d` SHA256 `e231fabf860fa9794f0863d69c347550997bc89ad5153e89c88c2b417730bad6`. 31/31 föregående kod/test/fixture/preflightblobbar exakt #2233 och färsk main efter #2234 `1b6569eb9cd6e917fee44f253ed21bbee2971bc3`. #2234 source probe 51674270625 och customer UI 51674270107 success; compare bara PM-035-scope och central handover. Isolerad review-main oförändrad (fe499094a8db9712bcd2f1b45bb2a136eb9b407a), fem öppna review-PR, noll öppna AI-REVIEW-issues observerade, incoming-census partiell.

Begränsningar och ingen ny authority: båda roots och testprocesser har samma OS/trust/admin och #009-plan/oracle delas. Identiskt planmaterial i annan root är inte autentiserbar unik session; ingen signering, separat fysisk disk/host/ACL/administratör, extern tid eller autentiserad aktör. Testanroparens externa ankare är ett exact retained värde, inte en persistent oberoende förvarare. Om båda roots och detta ankare rullas tillbaka kan modellen inte skilja från genesis; inte heller kan den bevisa osedd dispatch, rollback före första oberoende observation eller att förlorat/återställt attempt aldrig funnits. Testet visar uttryckligen genesis_visible_unresolved vid gemensamt återställt ankare, aldrig no-attempt eller ny authority. Retain_once har ingen retryväg efter bevarad attempt; full deletion av tidigare försöksbevis eller avbrott före marker kräver extern stoppdisciplin, inte en verifierad exactly-once-garanti. Quiescence är en caller-assertion, inget atomiskt lås eller verifierad verklig workerstatus; trusted POSIX roots, bounded läsning, file/dir fsync inte power-loss/hostile-FS/storage-garanti. Inga provider-/network-/hosting-/budget-/credential-/workflow-/customer-/sourceändringar, faktisk inlämning eller livebehörighet. PCP/write/production HOLD; manuell retur kvar.

Publiceringskontroll: vid pågående #2234 HOLD exit 3, 24 observerade PR; inväntad merge verifierad. Färsk main REVIEW exit 2, 23 observerade öppna PR, samma nio äldre AI_HANDOVER-only överlapp (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595), inga aktuella överlapp eller saknad känd fillista, census ej auktoritativt komplett; endast unikt append, tidigare dokument bytes bevaras. Förnyad kontroll före/efter PR, ägarmerge efter gröna kontroller och ny överlappskontroll.

Nästa: oberoende read-only granskning av exact plan, receipt-attempt och rollback/identitet/evidensluckor, beslut om faktisk oberoende trust domain och verifierbart unik identitet samt en minimal autentiserad submit-only route med explicit audit/expiry/budget/privacy/rights/host. En verifierad syntetisk fixture räcker inte för att öppna verkliga skrivverktyg; separat ägarbeslut + scope och faktisk granskning krävs. Ingen ny generell syntetisk etapp automatiskt; manuell retur fungerar fortsatt.

## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-011: readiness inför oberoende granskning och verklig route

#2235 verifierad mergad `0ea36467bea45da347261c2c026f0150f9bbf54e`, två PR CI success (51674899462/51674899469), 277/277 lokal regression PASS (11.960 s), compile PASS; 33/33 tidigare beroenden matchar #2235 och verifierad #2236 `6f0a8627282adcf0d1365c2ef2f98121ff2527c2`. [PCP_SUBMIT_ROUTE_READINESS_20261224.md](PCP_SUBMIT_ROUTE_READINESS_20261224.md) dokumenterar intern teknisk bedömning (inte oberoende attest), RG01–RG12 HOLD-grindar, verifierat dokumentärt skillnad mellan GitHub app-scopes och no-merge-regel, förberedd exakt sexfilig reviewbeställning och praktisk ordning. Contents write krävs för Git-object-route och kan användas för merge enligt GitHub REST; därför separat faktiskt skydd för main utan broker-bypass, inte enbart prompt eller route-allowlist. OAuth-principal, owner approval, modell/workspaceattest och GitHub App-aktör separeras. Retained witness #010 är separat lokal läsväg men inte operativt pre-dispatch-witness; unik sessionsbindning och oberoende trust/restore krävs. Mistrals workspace-ändring verifierad endast dokumentärt; organisationsinställningar oförändrade. Ingen extern review startad, ingen ny dataöverföring, credentials, permissions, host, budget, Settings, faktiska mutationer eller ny fixture. Nästa: Robert väljer och klarerar verifierbart avgränsad separat read-only review (modell, scope, kostnad, villkor) och därefter separat read-only owner capability/effective ruleset census. PCP/write/production HOLD; manuell retur oförändrad.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-012: rådgivande reviewdisposition

Efter #2237: [teknisk disposition](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md) verifierar 6/6 exakta review-inputbytes via Git blob och SHA-256, 33/33 aktuella beroendeblobbar och huvud-AI:s lokala 277/277 regression + compile. Riskgränserna gäller operativ exponering, inte nya belagda livebuggar; rått review-utkast kvar privat. RG01–12 operativt HOLD; ägardisposition, session/modell-/scope-/tids-/kostnadsbevis och effektiv no-merge/effects är inte färdigverifierade. Nästa: separat owner-led read-only census av RG02/RG04–06, därefter separat trust/auth/host- och transportbeslut enligt #011. Inga writeprov, nya behörigheter, auth-/host-/production-ändringar eller publicering av reviewtext.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-013: jämförande rådgivande granskning, budgetgrind FAIL

[Kompletterande teknisk disposition](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#7-pm-036-pcp-direct-return-013--jämförande-rådgivande-granskning-och-faktisk-budgetavvikelse-2026-12-24): 20/20 observerade exakta tool-resultat dekodade, 6/6 unika filer med Git blob/SHA-256 enligt manifest; redan första sex hade korrekt innehåll. Godkänt tak sex, 14 extra läsningar: genomförandeföljsamhet FAIL/HOLD, innehållsintegritet PASS, teknisk rådgivande REVIEW. Särskiljande review-ID saknas; session/modell/effektiv workspace/tid/kostnad och komplett call-audit ej attest. Ingen råtext offentliggörs. 33/33 aktuella kod/test/fixture/preflightblobbar, 277/277 lokal regression + compile PASS. SR20/SR22 och `plan` bekräftar inert payload, intern fixture-gräns och endast HOLD-auktoritet; ingen verklig budgetguard eller ny driftjournal. Behåll manuell retur/read-only. Nästa separat read-only census RG02/RG04–06 och krav på externverkställt atomärt attempt-/budgettak före dispatch, inkludera alla försök och stoppa före #7, ingen retry efter schemafel. Ingen ny extern review eller behörighetsändring; RG01–12 PCP/write/production HOLD.


## 2026-12-24 – PM-036-PCP-DIRECT-RETURN-014: partiell scope-census och offline read cap

[Kompletterande disposition](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md): review-repo public/main/ID 1503434851, main fe499094a8db9712bcd2f1b45bb2a136eb9b407a, repo merge-metodflaggor enabled, auto-merge false; GitHub-anslutningens egen metadata inte Mistral-scope. 0 observerade push runs för exakt main-pinn, ej bevis Actions off. RG02/RG04–06 fortsatt HOLD, sanerad ägarobservation av workspace/connector/App scope/rulesets/bypass/Actions/hooks krävs. Isolerad mock read cap (två filer): fast sex-scope, unique attempt före observation, O_EXCL, retained pin, seventh denied, schema/unknown/revoke stänger, ingen refetch/adoption efter processkill; 17/17 nya och 294/294 lokal regression PASS, compile PASS. 33/33 beroendeblobbar matchade bas. Same-trust, mock context och processlokal capture ej verklig auth/extern witness/live budgetguard. RG01–12 PCP/write/production HOLD. Ingen extern AI-review, ny rights/host/credential eller inställningsändring; manuell retur kvar.


Publiceringskontroll 2026-12-25 efter #2243: 33/33 tidigare beroendeblobbar matchar `d1211d8f1bce7df83c1480a39b48ff3d5345635a`; oförändrad checkpoint, 17/17 nya och 294/294 riktad regression omkörda PASS, compile PASS. Inget livebevis.


## 2026-12-25 – PM-036-PCP-DIRECT-RETURN-015: ruleset-evidens och kvarstående ägarobservation

[Disposition och ägarchecklista](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#9-pm-036-pcp-direct-return-015--read-only-ruleset-evidens-och-ägarledd-komplettering-2026-12-25): #2245 merged, CI success, 35/35 blobs och 294/294 lokal regression + compile PASS. Review-repot har observerat aktivt default-branch-ruleset [Protect main](https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/rules/29991134) (update/deletion/non-fast-forward, tom rapporterad bypass-lista; current-user-bypass avser läsande integration). Branch protected=true; klassisk protection detail 403. Pinnat review-main-träd innehåller inga .github-paths, ej bevis Actions off eller exekveringsisolering. Mistrals effektiva aktör/connector/installation, samlad denial/effects fortfarande ej attest. Read-only Mistral-admin stoppad före auth; inga behörighetsändringar. RG01–12 PCP/write/production HOLD. Nästa: ägarledd sanerad observation av workspace Permissions/Connections, GitHub App scope, Rules/Branches, Actions/Integrations/Webhooks; därefter separat auth/trust/host/rights/budget och staged transport utan skrivcredential. Ingen ny modellkörning eller mutation i review-repot; manuell retur kvar.


## 2026-12-25 – PM-036-PCP-DIRECT-RETURN-016: lokal dokumentär census-intake

[Disposition/kontrakt](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#10-pm-036-pcp-direct-return-016--avgränsat-mottagningskontrakt-för-census-2026-12-25): #2247 verifierad merged, CI success, 35/35 tidigare blobs. Ny separat lokal censusklassificering (två filer), exakt scope/revisionspins, 23 fasta sanerade enumfält, owner/connector-kanal skilda men ej autentiserade, max 16 KiB, strikt JSON och föreslaget 24h lokalt jämförelsefönster. Malformed scope/evidence avvisas helt; distinkta unknown/stale/future, konflikter bevaras, alla RG01–12 alltid HOLD. 18/18 nya och 312/312 riktad regression, compile PASS. Tre separata read-only GitHub GET bekräftar samma review-main/ruleset/tree; 5 connector-only och 18 unknown i lokal klassificering, 0 nya owner-fält. Ingen faktisk Mistral- eller brokerattest och inga credentials/settings/produktion/writes. Nästa: sanerade ägarobservationer enligt #015 och manuell disposition, först därefter separat auth/trust/host/rights/budget och staged transport utan skrivcredential.


Ägarkomplettering efter #2249 (tre privata bilder, inga råbilder publicerade): Skogssikt AI Restricted, 19/19 interactive Blocked, av 28 read-only 26 fullständiga statusrader (3 Allowed, 23 Blocked), sista två unknown. Installerad MistralAI endast review-repo valt, UI anger public repos read-only; appen har läsrätt actions/status/metadata och read/write checks/code/discussions/issues/PR/hooks/workflows. Appscope ej samma som workspace-denial. Inga settings ändrade, RG02/RG04 HOLD. Capture-tid ej styrkt: owner-koder `time_unknown` i separat slot, ej fresh; särskild repo-kod `selected_review_public_read` är ej full repo-isolering. 20/20 nya och 314/314 lokal regression + compile PASS. 5 färska connector-only +7 undaterade owner-koder +11 utan underlag, RG01–12 HOLD. Nästa sista två read-only statusraderna, Connections och owner-observationstid, därefter Actions/event/Rules; separat auth/trust/host/rights/budget kvar.

Ägaren bekräftar nytagna bilder och kompletterar två sista statusraderna: hela visade Permissions-katalogen 47/47, 3 read-only Allowed (get_commit/get_file_contents/pull_request_read), 44 Blocked, 19/19 interactive Blocked. read_resource not_listed, ej verifierad denial. Connections en default User Valid, Last verified just now, faktisk actor/scope okänd. Kvalitativ aktualitet ägarbekräftad, exakt capture UTC ej angiven; owner time_unknown kvar. Lokal jämförelse 5 fresh connector-only/10 undaterade owner-koder/8 utan underlag, RG01–12 HOLD. Nästa review-repo Rules/Branches + Actions/General/Webhooks/Integrations/events, ingen ny settings/credentials/modellkörning.


## 2026-12-25 – PM-036-PCP-DIRECT-RETURN-017: pinnad gren- och eventcensus

[Disposition och owner-checklista](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#11-pm-036-pcp-direct-return-017--pinnad-gren--och-eventcensus-2026-12-25): #2253 verifierad merged till `98cca8466d0f1fa29888b13b5e9431f10b914560`; CI UI 51689040065 och snapshot storage 51689040083 success. 37/37 lokala kod-/test-/preflightunderlagsblobbar matchade bas, 314/314 riktad unittest-regression PASS (13.321 s), compile PASS. Huvud-AI:s separata GitHub-läsning av granskningsrepot: fem öppna PR #2–6, samtliga från samma review-repo mot main, fem exakta kompletta head-träd utan .github-paths, tio avgränsade workflow-run-sökningar (push/pull_request per head) med noll returnerade runs. Main protected=true, ruleset 29991134 active default branch update/deletion/non-fast-forward, rapporterad bypass-lista tom, current-reader never (inte Mistrals effektiva aktör). Head/main/ruleset återobserverade 2026-12-24T23:54:19Z. Positiv men begränsad historisk connector-evidens, ej Actions-disabled, full eventisolering, externa hook/integrations eller faktisk Mistral-denial/attest. Ingen ny census-schemaändring, RG01–12 och authority fortsatt HOLD/false.

Nästa: ägarledd read-only census av review-repots Rules/Rulesets och Branches (aktivt läge, andra rulesets och bypass-status), Actions/General (enable/policy och workflow permissions), Webhooks (endast antal/status, ej URL/log/secret) och Integrations/GitHub Apps (endast antal/status). Notera capture UTC om möjligt; inga inställningar ändras. Default Workspace Allowed lämnas orört. Separata auth/trust/host/rights/budget-grindar, verifierad faktisk aktör och separat pilotmandat fortfarande krävs. Ingen ny modellkörning, ny credential, provider-/review-repo-mutation eller auto-merge.

Publiceringspreflight 2026-12-24T23:55:43Z: 24 observerade öppna PR i full sidlistning, direkta state/head/tid och filnamn verifierade, oförändrad main. Ny #2254 överlappar AI_HANDOVER.md; nio äldre handover-only overlap. HOLD exit 3, ingen ny PR ännu. Kandidat bevaras; efter #2254 terminal/merge krävs ny main-läsning, rebase via ny säker kandidat med bevarade append och färsk preflight. Ingen uppdelning av central överlämning utan ägarbeslut.

Publiceringsomkontroll efter verifierad #2254 merge till `c59888411836dade93649f765d9ad57c0778d00c`, aktuell main `0ad8463bb246d3ee8c25fc2110575eecdd987029`: compare visar mellanliggande CI-/kundvy-/enhetsmatrisändringar och central handover, ingen ändring av PM-036-kod/testunderlag eller de två uppgiftsspecifika dokumenten. 37/37 lokala kod-/test-/fixture-/preflightblobbar matchade aktuell main; 314/314 regression PASS (12.679 s), compile PASS. Historisk review-evidens och tidigare capture-tider oförändrade, ingen ny Mistral-körning eller owner-observation. Preflight 2026-12-25T14:52:08Z, 23 observerade öppna PR i paginerad listning med direkt state/head/tid/fillista, nio äldre handover-only overlap, inga aktuella överlapp eller saknad känd fillista, REVIEW exit 2. Unikt append på färsk main bevarar tidigare rader; tidigare kandidatgren bevarad. Ny kontroll efter publicering; ägargranskning och gröna checks före merge, ingen auto-merge.


## 2026-12-25 – PM-036-PCP-DIRECT-RETURN-018: kompletterad branch-census

[Disposition](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#12-pm-036-pcp-direct-return-018--avgränsad-komplettering-av-synliga-branch-refs-2026-12-25): #2272 verifierad merged till `c3603e1441cfcb03c942a6e054faa245204d4357`; PR UI CI 51802787626 och main UI CI 51802951093 success. 37/37 relevanta lokala kod-/test-/fixture-/preflightunderlagsblobbar matchar exakt main; 314/314 riktad unittest-regression PASS (13.173 s), compile PASS. Huvud-AI:s separata read-only branch-census i `dahlinrobert-lgtm/skogssikt-ai-reviews` 2026-12-25T14:56:49Z: sju observerade branches i sidlistning (under sidgränsen 100), main protected=true, sex övriga protected=false enligt branch-summary; samma fem öppna review-PR #2–6 med oförändrade head/base-pinnar som #017, och en tidigare ej inventerad branch `docs/bootstrap-review-inbox`. För denna exakta head `d6c29462e1fb770f9120a5f34f90eaadc2bf6a74` returnerade Git-commit `6acc8d5bbf45539702beff888e544a5461100f3c`, komplett rekursivt tree SHA-match, truncated=false, fyra entries, inga .github-paths; exakt push och pull_request run-sökning gav noll returnerade runs vardera. Bootstrap har samma tree som tidigare pinnat main, men egen commit-identitet. Upprepad branch-lista identisk. Alla sju observerade head-SHA:n har därmed tidigare eller nu pinnat träd utan .github-paths; föregående sex observationer är historiska och återstämplas inte. Tag-listan kunde inte läsas/valideras, status unknown. Ingen slutsats om andra refs, framtida förändringar, andra event, Actions General eller externa side effects. Branch-summary protected=false är inte verifierad rätt att mutera; protected=true är inte aktörsspecifik denial. Ingen ny auth, Mistral-körning, settingsändring, review-repo-mutation eller test av blockerade skrivfunktioner. RG01–12 och verifierings-/authorityflaggor fortsatt HOLD/false.

Nästa, utan ytterligare generell syntetisk expansion eller återupprepad katalogläsning: ägarledd read-only komplettering i review-repot (Rules/Rulesets + Branches, Actions → General, Webhooks/Integrations, samlade relevanta event/deploymentkopplingar om synliga). Ägaren kan från mobil lämna kort sanerad avskrift eller skärmbilder (inkl observationstid/tidszon om möjlig); om en sida inte kan visas, markera unknown. Inga secret-/token-/hook-URL-/rålogguppgifter, inga ändringar. Först därefter separat bedömning av auth/trust/host/rights/budget och externt enforced attempt-cap samt staged transport utan GitHub skrivcredential. Default Workspace Allowed lämnas orört. Manuell retur kvar.

Publiceringspreflight 2026-12-25T14:57:37Z: 24 observerade öppna PR i sidlistning med direkt state/head/updated_at/fillista, main oförändrad. Ny #2273 överlappar AI_HANDOVER.md, nio äldre handover-only overlap; HOLD exit 3, ingen ny PR ännu. Separat kandidat bevarad, ny preflight efter #2273 är terminal/mergad; ingen split eller auto-merge.

Publiceringsomkontroll efter verifierad #2273 merge till aktuell main `e397c6601905f8337e3b75792d3741b85877943b`: compare visar endast separat CI snapshot metadata-kod/test och tillhörande dokumentation/central handover, ingen PM-036-underlagsändring. #2273 PR UI 51803161183/snapshot 51803161188 success; main UI 51803638828 success, main snapshot 51803638769 pågick vid kontrollen. 37/37 lokala kod-/test-/fixture-/preflightblobbar matchade aktuell main; 314/314 riktad regression PASS (14.699 s), compile PASS. Historiska review-observationer/pinnar bevarade; inga nya owner-/provider-/Mistral-observationer. Preflight 2026-12-25T15:02:30Z, 23 observerade öppna PR i sidlistning med direkt state/head/updated_at/fillista; nio äldre handover-only overlap, inga aktuella överlapp eller saknad känd fillista, REVIEW exit 2. Unikt append på färsk main bevarar tidigare rader; tidigare kandidatgren bevarad. Ny kontroll efter publicering; ägargranskning och gröna checks samt färsk kontroll före merge, ingen auto-merge.


## 2026-12-25 – PM-036-PCP-DIRECT-RETURN-019: administrativ owner-evidens

[Disposition](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md#13-pm-036-pcp-direct-return-019--ägarledd-administrativ-evidenskomplettering-2026-12-25): #2274 verifierad merged till `02fff54437ebc9d5eccc3104a67be15ec88f43b2`; PR UI CI 51804037894 och main UI CI 51804450758 success. Fyra nya privata ägarbilder av samma `dahlinrobert-lgtm/skogssikt-ai-reviews` (Actions General, Protect main, Branches, Webhooks); endast sanerad status, ingen råbild/private data publiceras. Actions visar valt Disable actions, UI anger att inga workflows kan köras; klassas `actions_setting=disabled` dokumentärt, inte faktiskt runtime-denial-test. Protect main Active, target Default → main, Bypass list is empty, Restrict updates, Restrict deletions och Block force pushes ikryssade. Branches-sidan visar inga klassiska branch protection-regler, vilket inte motsäger active ruleset eller protected=true från connector. Webhooks-sidan visar ingen registrerad repowebhook i synlig lista (`webhooks=none_reported`, ej bevis om GitHub App-event/hooks eller externa integrationer). Workflow permissions-sektionen inte synlig i avklippt Actions-bild, behåll unknown (ej read_only/not_applicable härlett). Ingen capture UTC styrkt av bilderna, mottagningstid inte capture-tid.

Huvud-AI:s separata tre read-only GET vid 2026-12-25T15:11:41Z: ruleset 29991134 active branch default, inga exclusions, deletion/non_fast_forward/update, bypass_count=0, current-reader never (inte Mistral-aktör); main protected=true, SHA `fe499094a8db9712bcd2f1b45bb2a136eb9b407a`; tree `6acc8d5bbf45539702beff888e544a5461100f3c` exakt, truncated=false, 4 entries, ingen .github-path. Tre av de nya owner-fälten har likalydande dokumentära connector-koder men owner-tid unknown, ingen freshness-match eller samtidig attest. 37/37 lokal kod-/test-/fixture-/preflightunderlagsblobbar matchade main; 314/314 riktad unittest-regression PASS (13.751 s), compile PASS. Inget ändrat schema eller produktionskod. Befintlig local classifier med tidigare 10 undaterade owner-koder + 5 nya (3 ruleset/status + Actions + Webhooks) och 5 färska separat observerade connector-koder: 15 owner time_unknown, 5 connector fresh, 3 överlapp (undaterad owner), 17/23 dokumentär täckning jämfört med 15/23 tidigare; 6 fält utan källa. Comparison 5 connector_only/18 unknown, ingen autentisering, 0 provideranrop i klassificeraren och RG01–12 HOLD, samtliga authority-flaggor false. Även tidigare app write-scope/public-read-reservation och okänd workspace-/connection-scope kvar.

Nästa ägarledd read-only komplettering i review-repot: Settings → GitHub Apps/Integrations (endast installerade appars namn och status, maskera orelaterade identiteter och ej öppna hemligheter); Actions → General nedre Workflow permissions om synligt; Environments och Pages (endast existens/status, ej privata URL:er), samt andra relevanta event/deploymentkopplingar om synliga. Capture-tid och tidszon om möjligt, annars unknown. Inga inställningar ändras. De övriga fälten default_workspace_github, model_selection, alternate_routes kräver separat faktiskt underlag; Default Workspace Allowed lämnas orört. Ingen app-/provider-/review-repo-mutation eller ny Mistral-körning. Separat auth/trust/host/rights/budget och externt enforced attempt-cap, staged transport utan GitHub skrivcredential före eventuell separat godkänd pilot. Manuell retur kvar.

Publiceringspreflight 2026-12-25T15:12:40Z: 24 observerade öppna PR i sidlistning med direkt state/head/updated_at/fillista, oförändrad main. Ny #2275 överlappar AI_HANDOVER.md, nio äldre handover-only overlap; HOLD exit 3, ingen ny PR ännu. Separat kandidat bevarad; ny preflight efter #2275 terminal/merge, ingen split eller auto-merge.

Publiceringsomkontroll efter verifierad #2275 merge till `671d0e2c0a38a618a8b3c04989a3c776c7da00d9`: compare visar enbart separat CI snapshot sealed-worker-kod/test och tillhörande dokumentation/central handover, ingen PM-036-underlagsändring. 37/37 relevanta lokala blobbar matchade aktuell main; 314/314 riktad regression omkörd PASS (14.454 s), compile PASS. Historiska owner/connector-observationer och klassificering bundna till ursprunglig bas, inga capture-tider återstämplade. Preflight 2026-12-25T15:14:48Z, 23 observerade öppna PR i sidlistning med oförändrade direkt verifierade state/head/updated_at/fillistor; nio äldre handover-only overlap, inga aktuella överlapp eller saknad känd fillista, REVIEW exit 2. Unikt append på färsk main bevarar tidigare rader; tidigare kandidatgren bevarad. Ny kontroll efter publicering; ägargranskning och gröna checks samt färsk kontroll före merge, ingen auto-merge.

### PM-036-PCP-DIRECT-RETURN-020 – integrations- och workflowkomplettering (2026-12-25)

[Disposition §14](PCP_SUBMIT_REVIEW_DISPOSITION_20261224.md): privat ägarunderlag visar Actions disabled, default workflowtoken read-only, ej tillåten Actions PR-create/approve, två installerade GitHub Apps (ChatGPT Codex Connector och MistralAI), inga synliga Environments och Pages disabled. Dokumentär täckning 19/23 i historisk replay, nya owner-tider unknown; app-event, alternativa rutter, fullständigt autentiserad scope och faktisk denial fortfarande okända. Inga positiva authorityflaggor, mutationer eller nya providerprov; alla RG01–12 HOLD. Manuell retur kvar.

### PM-036-PCP-DIRECT-RETURN-021 – isolerad offline-authbindning (2026-12-25)

[Auth-boundary-kandidat](PCP_SUBMIT_AUTH_BOUNDARY_20261225.md): fast mock-grant/request/bytes, tre separata pinnade mock-receipts för klientsession, ägarapproval och modell/workspaceattest; explicit issuer/audience/subject/session, grant/payload, actor-receipt-hash, epoch/färskhet och stop/revoke. Saknad modellattest -> unknown/HOLD, deklarationskonflikt -> HOLD. Även full match är inert, all authority false, inga faktiska credentials, provideranrop, authserver eller exekvering; pins/clock/epoch är injected och inte autentiserade. 18 nya AB-testmetoder, 332/332 regression PASS; 37/37 befintliga underlagsblobbar matchade main. Nästa separat pre-dispatch intent/attempt/witness och budgetrehearsal, sedan oberoende granskning/ägarbeslut för riktig auth/trust/host/rights/budget. RG01–12 HOLD och manuell retur kvar.
