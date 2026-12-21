# Skogssikt – projektets risk- och kontrollregister

**Dokumentgranskning:** 2026-12-21 (GitHub main `93990b51bea1e99908d314a08656a405d2245798`; ursprunglig dokumentgranskning `261e857ab3c24148fe165f427b0abe18a360f750`).  
**Beslutsägare:** Robert. **Förvaltning/samordning:** huvud-AI/projektledaren inom befintligt mandat.  
**Status:** styrningsunderlag för granskning; inte liveinventering, säkerhetsintyg eller releasegodkännande.

## 1. Omfattning och auktoritet

Moderniserar riskstrukturen R-01–R-07 från [historisk PR #579](https://github.com/dahlinrobert-lgtm/Skog/pull/579) och föreslår R-08 för informationssäkerhet. Original-PR och dess historik bevaras. Registret kompletterar [projektöversikt](PROJECT_STATUS.md), [backlogg](PROJECT_BACKLOG.md), [beslutslogg](PROJECT_DECISIONS.md), [projektledarregler](PROJECT_MANAGER_RULES.md), [AI_HANDOVER](AI_HANDOVER.md), [källstatus](SKOGSKOLL_SOURCE_STATUS.md) och [dataöversikt](SKOGSKOLL_DATA_OVERVIEW.md). Dessa är auktoritativa för respektive aktuell status och beslut. Detta är inte en ny backlogg, automatisk riskmotor, kostnadsrapport eller dashboarddatakälla. Ingen risknivå ändrar fastställd P0/P1-ordning, behörighet, schema eller säkerhetsgrind.

Kontrollstatus betyder **dokumenterad evidens** (avgränsad, historisk och revisionsbunden), **delvis styrkt**, eller **okänd/ej inventerad**; öppet issue är inte bevis om genomförande. Risknivåerna nedan är preliminära kvalitativa granskningsförslag (Hög/Medel), inte bedömd sannolikhet, kvantifierad förlust eller beslutad prioritet. Ingen risk får markeras som eliminerad utan konkret scopebundet bevis och ägarens disposition. Okänt får aldrig omtolkas till noll, klart eller tillstånd. Alla numrerade issues nedan är GitHub-ärenden, inte nyskapade PM-uppgifter.

## 2. Risköversikt

| ID | Riskområde | Preliminär risknivå | Dokumenterad kontrollstatus | Befintlig arbetskoppling |
|---|---|---|---|---|
| R-01 | Belastning, tillgänglighet och återhämtning hos externa källor | Hög | Delvis styrkt per källa; samlad täckning okänd | [#576](https://github.com/dahlinrobert-lgtm/Skog/issues/576); PM-026, PM-033 |
| R-02 | Stale/partial/failed observationer förbises | Hög | Avgränsad inventory och rapport-/dashboardbevis; full cadence och adaptertäckning ej styrkta | [#575](https://github.com/dahlinrobert-lgtm/Skog/issues/575); PM-027, PM-029 |
| R-03 | Kostnadsökning och kapacitetsgränser | Medel | Vissa mätförsök; faktisk tvärtjänstkostnad okänd | [#577](https://github.com/dahlinrobert-lgtm/Skog/issues/577); PM-037 |
| R-04 | Dataförlust, korruption eller otillräcklig restore | Hög | Avgränsad audit/restore och historikbevis; systemtäckning okänd | [#578](https://github.com/dahlinrobert-lgtm/Skog/issues/578); PM-030, PM-033-A, PM-034 |
| R-05 | Otillåten återanvändning, personuppgiftsbehandling eller kundvisning | Hög | Källspecifik dokumentation; ingen generell klarering | PM-025-D, PM-026, källstatus; #1072 och #595 under dokumentationsgranskning |
| R-06 | Missvisande kundinformation genom okänd kvalitet/proveniens | Medel | Kontrakt och avgränsade tester; full kundresa och releaseacceptans återstår | PM-025-A/B/D, PM-027, PM-033 |
| R-07 | Historikförlust/falska borttagningar vid scopebyte eller partial | Hög | Fail-closed och avgränsade historiktester; full täckning ej styrkt | PM-030-D, PM-031, PM-033-B/E, [#893](https://github.com/dahlinrobert-lgtm/Skog/issues/893) |
| R-08 | Obefogad åtkomst, privilegieökning, identitets- eller godkännandefel | Hög | Avgränsade tester och uttryckliga grindar; bred liveacceptans ej styrkt | PM-025-C/D, PM-027-D/F; F03 och separata säkerhetsrunbooks |

### Förväxlingskontroll för äldre PM-ID

PR #579 betecknade #576 som PM-029 (källskydd), #577 som PM-030 (kostnad), #578 som PM-031 (backup). Den 21 december var #575–#578 fortfarande öppna enligt direkt GitHub-metadata. Behåll issue-ID för de ursprungliga målen, men använd **nuvarande** [backlogg](PROJECT_BACKLOG.md) för PM-nummer:
- PM-029 = aktualisera projektledaren löpande med verifierade snapshots.
- PM-030 = härda lokal lagringsinventering mot partiella körningar.
- PM-031 = verifiera ackumulerad Samråd-historik i event bundle.
- PM-037 = resurs-, tids- och kostnadsplanering; PM-038 = dynamisk prioritering/veckoplanering.
- PM-027 = dagligt snapshot- och källinformationsflöde; PM-033 = befintlig aktiv avverkningsarkiv-/nationell insamlingsuppgift med A–E. Historiska PM-poster, issue-titlar och aktuella ID får inte slås samman automatiskt. Ingen ny uppgift, status, omnumrering eller issue-ändring görs här.

## 3. Kontrollkort

### R-01 – Skonsam källhämtning
**Risk:** för hög frekvens, samtidighet eller retry belastar eller blockerar tjänster. Teknisk nåbarhet betyder varken åtkomstmandat eller garanterad drift.  
**Evidens/gräns:** källstatus och backlogg kräver separata scope, kompletthet och rättigheter; #576 är öppen. Dokumenterad [Skogsstyrelsen-probe #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48871844512) skiljer hosted timeout från lokal åtkomst, inte verifierad grundorsak. Inga nya källanrop.  
**Kontroll/åtgärd:** inventera befintliga klienter och loggar read-only per produkt; dokumentera källspecifik budget, timeout, samtidighet, retry/backoff/jitter, Retry-After, 429/503, circuit breaker och checkpoint. Syntetiska negativa tester före utökning.  
**Vid avvikelse:** bevara senaste kompletta snapshot, visa stale/partial/failed och eskalera; ingen blind retry eller ökad kadens. Verifierad källspecifik policy och separat ägargodkännande före schema-/anropsändring.

### R-02 – Aktualitet och observationer
**Risk:** senaste försök förväxlas med senaste kompletta observation, vilket döljer fel.  
**Evidens/gräns:** PM-027-A har dokumenterad inventoryevidens; B adaptergap, C rapport, D dashboard, E cadence och F separat custody har kvarstående grindar i backloggen. Detta register ersätter inte dagens autentiserade inventory.  
**Kontroll/åtgärd:** PM-027/029: per lager rapportera scope, antal, jämförbarhet, observationstid, cadence, latest attempt, latest complete och evidens. Bekräfta faktisk återkommande rapport och avvikelsegrind, inklusive saknad eller gammal data.  
**Vid avvikelse:** okänt/partial/stale markeras; ingen falsk frånvaro, kundfeed eller avisering. Endast klarerade källor, inga nya scheman.

### R-03 – Resurser och kostnad
**Risk:** växande historik, compute, lagring, CI eller AI-användning kan öka kostnad och nå kvoter.  
**Evidens/gräns:** [CI-inventering](PR_CI_INVENTORY_20261220.md) dokumenterar nio optimeringsområden och avveckling av tolv automatiska experiment; faktisk fakturabaserad besparing ännu okänd. Uppföljningsperiod 22–28 dec, utvärdering tidigast 29 dec; inget här påstår att engångsuppföljning schemalagts. PM-037 skiljer dokumenterat utfall, estimat och godkänt kostnadstak. #577 öppen. Tidigare budgetbelopp och konfiguration är historiska och får inte återanvändas som nuvarande.  
**Kontroll/åtgärd:** återanvänd befintlig budget och PM-037:s verifierade mätkällor; skilj fakturerat från loggspan, kapacitet från kostnad, engångskostnad från löpande. Inga fabricerade tokens, kronor eller prognoser.  
**Vid avvikelse:** rapportera osäkerhet och föreslå ägarbeslut; ingen automatisk uppgradering, provisionering, paus, gallring eller ny betalning.

### R-04 – Backup, restore och kontinuitet
**Risk:** förlust, korruption, felpublicering eller avbrott kan ge irreversibel dataförlust.  
**Evidens/gräns:** PM-033-A beskriver avgränsad planned-harvest audit/restore, inte täckning för alla system; PM-030 beskriver lokal inventering med fail-closed-grind. Ingen ny lokal inventering, privata rapporter eller Azure-kontroll har gjorts. #578 öppen; källans original och [AGENTS.md](../AGENTS.md) gäller.  
**Kontroll/åtgärd:** read-only kartlägg per system/data backupkälla, retention, ansvar, manifest/hash, RPO/RTO och restoreordning; okända värden förblir okända. Isolerad återställningsrepetition med separat ägargodkännande när verklig data/compute berörs.  
**Vid avvikelse:** föreslå stopp för drabbad skrivväg, bevara original och bevis; ingen produktionsöverskrivning, gallring, låsning eller migration. Ändra inte retention eller behörighet genom registret.

### R-05 – Rättigheter och integritet
**Risk:** teknisk åtkomst tillskrivs felaktigt lagrings-, bearbetnings-, kommersialiserings-, kundvisnings- eller redistributionsrätt.  
**Evidens/gräns:** källstatus/dataöversikt och PM-025-D är styrande; de äldre #1072/#595 avser dokumentationsuppföljning och är inte i sig rättighetsbeslut. Historiskt antal godkända lager ska inte uppfattas som dagsaktuell bevakning.  
**Kontroll/åtgärd:** håll separata fält per exakt lager för åtkomst, historik, bearbetning, kommersiell användning, kundvisning, redistribution, attribution och integritetsbegränsning med evidens/datum. Minimera personuppgifter; ingen privat rådata i publikt repo.  
**Vid avvikelse:** håll den berörda produkten utanför kundflödet, begär relevant ägar-/rättighetsbeslut. Ingen ny extern kommunikation eller juridisk slutsats i detta register.

### R-06 – Kundkvalitet och proveniens
**Risk:** händelser kan visas utan korrekt observationstid, geometri, scope, osäkerhet eller jämförbarhet; tolkning kan förväxlas med verifierad observation.  
**Evidens/gräns:** PM-025 och [V1-readiness](SKOGSSIKT_V1_WEB_LAUNCH_READINESS_2026-12-18.md) dokumenterar avgränsad utveckling och releasegrindar. Ingen fullständig end-to-end-verifiering påstås.  
**Kontroll/åtgärd:** återanvänd befintligt snapshot-/feedkontrakt, kontrollera metadata, scope, tidsbegrepp, dubbletter, kvalitet och styrd rättighetsgrind före kundvisning. Separat syntetisk och senare klarerad acceptans för kundresan.  
**Vid avvikelse:** visa okänd eller håll tillbaka enligt beslutad produktpolicy; ingen automatisk juridisk tilldelning, kundpublicering eller larm.

### R-07 – Jämförbarhet och historik
**Risk:** ofullständig observation, ändrat scope eller saknad baslinje blir felaktig borttagning eller falskt larm.  
**Evidens/gräns:** backloggens PM-030-D, PM-031, PM-033-B/E och dokumenterade regionala historiktester (se AI_HANDOVER, #917) utgör avgränsade bevis, inte full nationell driftacceptans. #893 följs separat.  
**Kontroll/åtgärd:** append-only historik, manifest/checksumma, scope-fingerprint, checkpoint, kompletthets- och paritetsgrind; tyst första baslinje. Testa partial/failed/scopebyte, återstart och oförklarade ID-avvikelser per lager.  
**Vid avvikelse:** undertryck borttagnings-/larmhändelse, bevara föregående komplett och märk granskningsbehov; ingen automatisk historikreparation eller radering.

### R-08 – Informationssäkerhet och godkännandekedja (föreslaget tillägg)
**Risk:** identitetsförväxling, otillåten åtkomst, replay, felaktig scope, oberoende attestbrist eller till synes grön CI kan leda till obehörig data-/driftåtgärd.  
**Evidens/gräns:** PM-025-C/D och V1-readiness beskriver avgränsade tester och separat live-auth/RLS-grind; PM-027-F är blocked i backloggen med F03 olösta kontroller. AI_HANDOVER innehåller senare avgränsade bevis, men inget här utgör ny F03-, Azure-, produktions- eller kundreleaseacceptans. [PR-preflight](PR_PUBLICATION_PREFLIGHT.md) är rådgivande och inte säkerhetsspärr.  
**Kontroll/åtgärd:** minsta behörighet, separata identiteter och godkännanden; verifiera scope, freshness, återspel, spärrade negativa utfall, återställning och oberoende bevis innan respektive grinds nästa steg. Tvåkontos-RLS och verklig auth får inte härledas ur syntetiska tester. Kontrollera PR-överlapp utan att stänga/avbryta andra aktiviteter.  
**Vid avvikelse:** HOLD på berörd åtgärd; bevara bevis, hänvisa till ägaren och säkerhetsrunbook. Ingen ändring av rättigheter, skydd, rådata eller drift.

## 4. Förvaltning och acceptans

- Huvud-AI tar upp berörd risk vid ordinarie planering, incident, ny evidens, scope-/rättighetsändring eller verifierad kontroll. Robert beslutar prioritet, undantag, acceptans och eventuell ändring av mandat. Ingen ny bevakning/trigger.
- Förändring dokumenteras i en avgränsad granskad PR med datum, risk-ID, evidenslänk, scope, bedömd osäkerhet, återstående kontroll och ägarens disposition. Historisk bedömning bevaras i Git-historik.
- Inga statusvärden eller hardcodade riskrader förs in i dashboarden nu. För framtida visning återanvänds befintlig autentiserad projektledarvy/inventory och länkar till de auktoritativa dokumenten, efter separat granskning; inga privata data i statisk publik sida.
- Acceptanskriterier för detta dokument: R-01–R-07 bevarade, R-08 explicit nytt förslag, gamla #575–#578 spårbara, inga gamla PM-029–031-målnamn införs som aktuella, alla risker har kontroll/evidensgräns/åtgärd/stoppregel, okänt kvarstår okänt. Ingen ändring av backlogs, source/data status, AI_HANDOVER eller dashboard i denna kandidat. #579 får endast stängas efter granskad merge och separat ägarbeslut; övriga tre äldre förändringsfiler ersätts inte okritiskt.

**Publiceringsavstämning:** ursprunglig kandidat bevarad på separat gren. Ny main innehåller två mellanliggande commits med Sentinel/FTPS-kod, tester och handover; ingen ändring av riskregister, backlogg eller källstatus. Den nya dokumenterade Windows-policyspärren och native fixture är avgränsade bevis, inte en upphävd F03-/driftgrind. Ägaren godkände avgränsad ersättnings-PR trots känt äldre #579-filöverlapp; #579 kvarstår öppen och oförändrad. Ingen annan fil ändras.

**Nästa steg:** ägargranska detta styrningsunderlag. Samordna därefter #1072, #595 och #790 i separata dokumentationsspår. Central navigationslänk och eventuell dashboardvisning planeras senare, utan ny parallell sanningskälla.
