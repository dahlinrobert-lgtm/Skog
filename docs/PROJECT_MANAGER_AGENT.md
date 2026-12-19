# Skogskoll AI-projektledare – agent v1 och v2-plan

## Arkitektur
Fristående Python-komponent i Skog-repot:
- Entrypoint: `scripts/project_manager_agent.py`
- Tester: `tests/test_project_manager_agent.py`
- GitHub Actions: `.github/workflows/project-manager.yml`
- Resultat: `inventory.json` och `report.md` som tidsbegränsad Actions-artifact.

## Vad v1 gör
Read-only inventering med repository-scopad `GITHUB_TOKEN` av issues (separerade från PR), pull requests inklusive merge-status, workflows och 50 senaste workflow-körningarna, senaste commits samt förekomst/blob-SHA för projektets styr- och överlämningsdokument. Rapporten visar öppna uppgifter, öppna PR, misslyckade körningar och saknade styrdokument. Insamlingsfönster och begränsningar redovisas.

## Säkerhetsgränser
- Token har endast `contents: read`, `issues: read`, `pull-requests: read` och `actions: read`.
- Inga POST/PATCH/DELETE-anrop görs.
- Ingen fil, issue, PR, branch, secret eller produktionsresurs ändras av agenten.
- Ingen schemaläggning; inventering körs endast vid manuell `workflow_dispatch`.
- Artifact behålls i 14 dagar.
- Issue-body, secrets och tokens skrivs inte till rapporten.
- Misslyckade körningar är granskningssignaler, inte bevis på källfel.

## Begränsningar i v1
Detta är en deterministisk inventerings- och rapportmotor, ännu inte en språkmodellbaserad AI-analys. Modell/API, secret, kostnadsgräns och återkommande körning kräver separat beslut.

## Körning
GitHub: Actions → Skogskoll AI project manager → Run workflow på `main`. Hämta artifact `skogskoll-project-manager-report`.

Lokal körning kräver en read-only GitHub-token i miljövariabeln `GITHUB_TOKEN`:
```powershell
$env:GITHUB_TOKEN = "github_pat_..."
$env:GITHUB_REPOSITORY = "dahlinrobert-lgtm/Skog"
python scripts/project_manager_agent.py --output-dir project-manager-output
```
Skriv aldrig token i skript, filer, kommandologgar eller issues.

## Nästa steg
Se [v2-plan och acceptanskriterier](PROJECT_MANAGER_AGENT_V2.md). Arbetet delas upp i pagination (v2a), separat beslut om append-only-baslinjelagring (v2b), historisk jämförelse (v2c) och rapportförbättring (v2d). LLM/API och schedule kräver separata beslut. Alla förslag förblir utkast; inga automatiska issue-/PR- eller kodändringar.


## v2a – pagination och täckning

Implementerad och sammanslagen via PR #436 (merge commit `fffad6fd9ccb9af356c89e7c486bdbac7ee53ce5`). Issues och pull requests följer GitHubs `Link`-header tills ingen `rel=next` återstår, med hård gräns 10 sidor à 100 poster per lista. Inventeringen redovisar status, hämtade sidor/poster, sidstorlek, maxgräns och trunkering separat för respektive lista. Om fler sidor finns vid säkerhetsgränsen markeras uttaget `truncated`; API-fel avbryter körningen. Workflow runs och commits är fortsatt separat begränsade. Manuell livekörning #10 passerade 2026-11-19; artifact innehåller `inventory.json` och `report.md`. Se [körningen](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/44456582601). Ingen historiklagring eller jämförelse ingår.


## v2b – Git-historik beslutad, persistens ej aktiverad

Användaren har valt separat skyddad Git-branch och indefinite retention (ingen automatisk gallring). Nuvarande Actions-artifact med 14 dagars retention behålls som transport-/granskningsartifact. Inventeringsjobbet förblir read-only; endast separat persistence-jobb kan efter separat godkännande få begränsad `contents: write` till historikbranchen. Före aktivering krävs verifierade syntetiska tester, branchskydd, permissions-isolering, SHA-256, readback och restore. Se [v2b-beslutsunderlaget](PROJECT_MANAGER_AGENT_V2B_STORAGE_DECISION.md). Ingen historikjämförelse eller schedule ingår ännu.


## v2b – teknisk design

Beslutet om Git-historikbranch och indefinite retention är mergat via PR #438. Teknisk design/testmatris finns i [PROJECT_MANAGER_AGENT_V2B_TECHNICAL_DESIGN.md](PROJECT_MANAGER_AGENT_V2B_TECHNICAL_DESIGN.md). Första implementationen ska vara ren Python-logik med syntetiska tester och utan GitHub-skrivning. Persistensworkflow och skrivbehörighet hålls utanför tills verifiering och separat godkännande.


## v2b – offline manifestmodul under verifiering

PR-branch för första kodsteget innehåller `scripts/project_manager_history.py` (validering, deterministiskt manifest, SHA-256 och read-only append-only-kontroll) samt `tests/test_project_manager_history.py`. Befintligt workflow utökat för att köra testerna, med oförändrade read-only-behörigheter. Ingen persistens, GitHub-skrivning, ny branch eller workflow för arkivering ingår.


## v2b – lokal restore-verifiering

Efter verifierad merge av offline manifestmodulen i PR #440 byggs nästa isolerade steg: lokal återställning från manifest och två bytepayloads med kontroll av schema, filuppsättning, filnamn, storlek och SHA-256 före och efter readback. Målkatalog får inte finnas sedan tidigare. Ingen Git/GitHub-åtkomst eller produktionspersistens införs.

## v2b – syntetiskt Git-branch-/commit-test

En ny testgren lägger till ett lokalt Git-test i temporär repository. Det verifierar separat historikbranch, append-commit med endast körningsfiler, oförändrad main, idempotent dubblett och konflikt vid avvikande innehåll. Testet använder ingen remote eller GitHub-skrivning. PR-CI ska verifiera testet; detta är inte ett godkännande eller aktivering av livepersistens.

## v2b – syntetiskt Git-test verifierat

PR #445 är mergad och PR-CI passerade: project-manager tests-job success och Snapshot storage tests-job success (full unittest discovery). Testet validerar en lokal temporär Git-repository, inte GitHub rulesets eller credential-scope. Ingen GitHub-skrivning eller livepersistens ingår.


## Prioriterad backlogg i den privata projektledarvyn

Projektledarsidan visar även de strukturerade PM-uppgifterna från den auktoritativa `docs/PROJECT_BACKLOG.md` i Skog-repot. Den privata projektledarens befintliga read-only collector hämtar backloggfilen från `main`, extraherar uppgiftsrubrik, prioritet, status och nästa steg och inkluderar källfilens blob-SHA i inventeringspayloaden.

- Backloggen förblir enda sanningskällan; ingen separat kopia av uppgiftsstatus underhålls i projektledarrepot.
- Endast PM-avsnitt med uttryckligt strukturerade fält för prioritet och status visas.
- Dubbletter av PM-ID:n visas separat och markeras; de slås inte ihop eller döljs.
- Om backloggen inte kan hämtas eller tolkas blir inventeringen partiell. UI visar då att uppgiftslistan inte är verifierad i stället för att visa en tom lista.
- Uppgiftsvisningen är planeringsinformation. Den ger inte i sig godkännande att starta, ändra eller merge:a arbete.



### Kompakt prioriterad arbetsöversikt (2026-12-18)

Projektledarvyn grupperar befintliga strukturerade PM-poster efter P0–P3 och okänd prioritet; P0 visas först. Status och nästa steg har uttryckligt markerade korta förhandsvisningar; fäll ut detaljer för hela snapshottexten, mål, evidensfält och källänk. Gamla långa snapshotar kan fortfarande visas utan ändrat schema. Inga uppgifter filtreras bort, dubblett-ID:n slås inte ihop och partiell backlogg får fortsatt inte presenteras som tom. Delmål A–F för PM-027, respektive planeringsdelmål för övriga, finns i den auktoritativa backloggen; PM-027:s tidigare långa status/nästa steg finns ordagrant i ett fryst historiskt dokument. Inget separat register eller ändring av collector, publisher, auth, schema eller källstatus. Denna PR är en presentations- och dokumentationsändring; autentiserad Pages-verifiering och nytt inventory krävs för faktisk livevisning.


### Strukturerade delmål v1 (staged 2026-12-18)

Pilot PM-027 A–F: samma ID i den auktoritativa backloggen, uttrycklig status (verified, partial, in_progress, planned, blocked, unknown), lägeskommentar, beroenden, GitHub-evidens och klart-när-villkor. Collector-kompatibelt tillägg per task (`milestones`), schema_version 1 bevaras; äldre snapshots saknar delmål och visar ej strukturerat, aldrig 0%. Parsern avvisar ogiltiga/duplicerade delmåls-ID:n, saknade interna beroenden, cykler, osäkra evidensreferenser och verified utan länk eller uppfyllt internt beroende. Externa beroenden får inte automatiskt ge verifierad status. Kurerad evidenslänk är inte automatisk bevisgranskning. Dashboard beräknar endast antal helt verifierade delmål enligt backloggen, inte projektprocent. Ogiltig delmålsdata ger ingen framstegsberäkning. Underliggande uppgiftsstatus/known gaps och dubblettvarningar oförändrade. Ingen auth, publisher, cadence eller rättighetsändring.

ID-kollisioner i nuvarande backlogg: PM-023 har 8 rubriker/1 strukturerad uppgift; PM-024 4/1 (historisk publicering kontra mobilapp); PM-027 9/1; PM-033 2/2 (två separata strukturerade poster). Ny census `id_collisions` skiljer rubriker från strukturerade uppgifter; inget ID omnumreras eller slås ihop. PM-033 kräver separat ägargranskad identitetsmigrering. Övriga planeringsdelmål kvar i backlogg, migreras efter pilot med individuell evidens; ingen automatisk statusöverföring.

Sakstatus: #1785 merge verifierad, main webb-CI success; ännu inget jämförbart inventory efter #138/#1785 i kontrollerade schedule/manual runs på PM main. #139 offline rapportkandidat och Skog #1789 separat parallellt spår; samordna innan merge så A–F inte ersätts/omnumreras och inga delmål höjs utan bevis. Nytt inventory och autentiserad Pages-verifiering kvarstår. Ingen ytterligare skrivning till main eller livekörning krävs av denna PR.


### Breddad planeringsstruktur och samordning #1789 (2026-12-18)

PM #140 och Skog #1790 mergade; huvudmodellen behålls. PM-027 A–F bevaras; äldre A–E-förslag i [leveransstatus](PM027_DELIVERY_STATUS_20261218.md) är historiskt, dess slutgranskning är nu övergripande acceptansgrind. #139 offline rapportkandidat öppen/CI success, full drift ej verifierad. Tio entydiga strukturerade PM-poster får fyra uttryckliga planeringsdelmål vardera (40 nya, status unknown och evidens ej angiven tills individuell statusgranskning). Totalt 11 av 13 strukturerade uppgifter har delmål (46 IDs); två PM-033-poster avvaktar ägargranskad identitet. Inga huvudstatusar/prioriteter för övriga uppgifter ändras. Beroenden/klart-när härledda från befintlig arbetsordning/acceptanskriterier, ingen arbetsorder eller ny befogenhet. Planeringsindex bevaras. Enbart unknown visar ingen progressindikator; blandade rader visar antal unknown utöver antal helt verifierade. Inga nya källanrop, alert, publisher, auth eller schemaändringar. Ny inventory med backlogg-blob/delmål och autentiserad Pages-verifiering kvarstår. PM-033:s identitetsbeslut separat; nästa bedömning av individuella delmål mot faktisk evidens.

## Uppdatering 2026-12-19

Inventory #112 (3/3 projekt, 56 källor, 13 adapterrader, 43 utan) och publisher #102 är verifierade; offline rapport mot exakt artifact gav 2 fresh, 6 stale, 38 unknown, 10 not_scheduled. Autentiserad livevyn återstår. Full proveniens, SHA-256 och nästa steg finns i [AI_HANDOVER.md](AI_HANDOVER.md) under Projektstyrning – verifiering 2026-12-19.
Ägarbeslut: en aktiv PM-033 med fem delmål, historisk design arkiverad. Samlad delmålsöversikt per prioritet visar täckning och status, inte procent av hela projektet; all-unknown och ogiltig/tvetydig data ger ingen samlad beräkning. Nästa steg: verifiera ny inventory med 12 uppgifter och 51 delmål, samt autentiserad dashboard.

## 2026-12-19 – evidensgranskning efter #1795

[Delmålsevidens och liveacceptans](PM_MILESTONE_EVIDENCE_REVIEW_20261219.md): 43 tidigare unknown individuellt granskade, 6 saknar fortfarande tillräcklig evidens. #114/publisher #104 verifierar #1795:s 12 uppgifter/51 delmål, ägaren bekräftar inloggning och visuell huvudkontroll. Nästa: faktisk inventory/publicering efter denna statusrevision, kompletterande ägarverifiering av rapport/freshness och löpande polling/felgrind. Ingen käll-, schema-, Azure- eller auth-ändring.

## Dashboard QoL 2026-12-19

15 huvud- och sammanfattningsrutor kan minimeras separat via native details/summary; rubrik och diskret plus/minusikon syns även minimerad, alla öppna vid sidladdning. Inloggningsruta och datanotis förblir synliga enligt befintliga auth-grindar. Inga ändringar av snapshot-/auth-logik eller lagring av UI-preferenser. Struktur-/JS/DOM-test passerade; offline grafiskt Chromium-test blockerat av saknad binär. Efter merge: ägarens visuella klick-/tangentbordskontroll; första post-#1799 inventory och full polling/felacceptans återstår separat.

## PM-029 – verifierad browserpolling 2026-12-19

Kandidat: samma privata Entra-scope, 1-minutspolling Stockholm aktiv tid (vardag 16–01, helg 10–01), övrig tid timgräns. Oförändrad latest läses utan ny payload; monotont nyare snapshot kontrolleras mot bytes/hash/observation/fullständighet före render. Tillfälligt läs-/valideringsfel behåller senast verifierad vy med tydlig notis; 401/403/token-/kontofel och logout döljer/rensar vyn och stoppar polling. Syntetiska polling-, DOM- och syntaxprov godkända lokalt. Livepolling och första post-#1799 inventory återstår; se AI_HANDOVER för acceptans. Ingen schema- eller rättighetsändring.

Ägarverifiering 2026-12-19 efter #1803: användaren bekräftar i denna konversation att en huvudruta och en sammanfattningsruta på den mergade autentiserade projektledarsidan kan minimeras och återställas oberoende. Grundläggande QoL-interaktion därmed ägarverifierad; inte ett separat mobil-/tangentbordstest eller pollingbevis.

## Projektstyrning efter #1806 (2026-12-19)

[Verifiering och acceptanslogg](PM_PROJECT_MANAGER_ACCEPTANCE_20261219.md): #115–#117 och publisher #105–#107 verifierar #1799:s nya statusstruktur. Main-CI efter #1806 success; faktisk #1806-render och kompletthetsgrind verifierade offline mot tre verkliga artifacts. Normal ägarverifiering av livepolling och första post-#1806 inventory återstår. PM-027/029 operativa grindar kvar; ingen förändring av auth, källa, Azure, rättighet eller schema.


## Ägarbeslut 2026-12-19 – löpande projektstyrning

Efter merge av [#1808](https://github.com/dahlinrobert-lgtm/Skog/pull/1808) har ägaren beslutat att avsluta verktygets avgränsade organisations-/implementationsspår och övergå till löpande projektstyrning. Normal livepollingkontroll efter #1806 är inte uttryckligen rapporterad; post-#1806 inventory, PM-027/029 operativa grindar och övriga produktdelmål kvarstår i ordinarie backlogg. Befintliga mandat, prioriteringsregler, godkännandegrindar och scheman oförändrade. Se [AI_HANDOVER.md](AI_HANDOVER.md) för arbetssätt och nästa steg. Inga nya automatiseringar eller driftåtgärder godkänns.

## AI-granskningsinkorg 2026-12-19

Projektledarsidan staged ny minimerbar ruta som härleder öppna Skog-`[AI-REVIEW]`-issues från befintliga `open_work_items` i autentiserad snapshot. Exakt repo, issue (inte PR), titelprefix, öppen itemstatus, giltiga distinkta nummer; partiell/malformerad observation visar okänt, stale historisk, endast 25 visade av faktiskt räknade poster. Fasta kanoniska GitHub-issue-länkar, text-rendering och samma logout-/fel-/pollinggrind. Ingen rapporttext, disposition, stängda ärenden, ny collector, schema eller Azure-ändring. [Inkorg](ai-reviews/README.md). Separat daglig read-only villkorsbevakning i ChatGPT aktiverad, första run ej verifierad; inga nya GitHub-/Actions-scheman eller automatiska ärendeändringar.


### AI-granskningsinkorg – post-merge och återstående acceptans (2026-12-19)

[#1824](https://github.com/dahlinrobert-lgtm/Skog/pull/1824) och [#1825](https://github.com/dahlinrobert-lgtm/Skog/pull/1825) mergade; första manuella inlämningen och separat disposition registrerade, #1823 öppet. Webb-JS, PM och kund-UI CI på #1825 success, Pages på efterföljande #1824-main success; snapshot-CI pågick vid kontroll. Första ChatGPT-bevakningen verifierad mot dåvarande main, ingen ny post då. [Uppdaterad återstående utvecklingsplan och acceptans](ai-reviews/README.md#uppdaterad-återstående-utvecklingsplan--2026-12-19-efter-18241825): invänta befintlig scheduled inventory/publicering som faktiskt omfattar review-issuet; ägarverifiera autentiserad ruta, minimering, refresh och logout. Direktväg förberedd men inte aktiverad, frivillig separat pilot först efter uttryckligt mandat. PM-027/029 och befintlig backlogg styr fortsatt prioritering, inga status- eller behörighetsändringar.
