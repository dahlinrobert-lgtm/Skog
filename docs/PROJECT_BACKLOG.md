### PM-033 – Nationell insamlingsmotor och täckning för Skogsstyrelsens avverkningsdata

**Uppdatering 2026-12-03:** PM-033:s 10 000-feature benchmark #13 är verifierad (19 388 607 komprimerade byte; enkel linjär extrapolering cirka 2,50 GiB för 1 385 484 ID). Detta är endast ett estimat från 0,72 % urval. Nuvarande partitioneringsplan ger 139 partitioner och 13 855 batchar. Nästa tekniska steg är syntetiskt Azure write/readback/audit/restore-test mot separat godkänd testcontainer. Full nationell payloadhämtning är blockerad tills skriftliga villkor för tillfällig bearbetning, separat container/RBAC och retention/restore är klara. Ingen permanent historik, kommersiell användning eller kundvisning godkänns här.



| Fält | Värde |
|---|---|
| Prioritet | P1 – nationell täckning, fullständighet och arkivdrift |
| Status | In progress – planned-harvest finns nationellt; publicering blockerad av GitHub 100 MB-filgräns. Completed-harvest och Samråd är fortfarande Gräsmyr-piloter. |
| Issue | [#888 – PM-033](https://github.com/dahlinrobert-lgtm/Skog/issues/888) |
| Befintlig planned-harvest | `scripts/monitor_national.py` + `.github/workflows/national-monitor.yml`. Senast publicerat komplett manifest 2026-11-29: 133 392 poster, 534 batchar, två identiska ObjectID-inventeringar, 0 saknade/dubbletter/oväntade ID:n och `complete_scan=true`. |
| Senaste blockerare | Schemalagd run [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46778745369) 2026-12-02: insamlingen passerade, PR-publicering misslyckades eftersom `latest.json.gz` var 100.02 MB och överskred GitHubs 100.00 MB-gräns. |
| Viktig begränsning | `CHECKPOINT_DAYS=30` betyder periodisk full arkivkontrollpunkt, inte återupptagbar per-batch checkpoint. |
| Nästa steg | 1) Lös säker payloadlagring/publicering och verifiera audit/restore. 2) Bedöm återupptagbara batch-checkpoints. 3) Utöka utförda avverkningar nationellt. 4) Utöka Samråd point/line/area nationellt. 5) Två kompletta jämförbara körningar före schemaläggning. |
| Acceptanskriterier | Befintligt nationalarkiv och Git-historik bevaras; latest/manifest/payload är konsekventa; fullständighet verifieras; alternativ lagring har rättighets- och RBAC-evidens; restore är verifierad; varje nytt lager har eget nationellt scope, manifest och kompletthetsbevis. |
| Stoppregler | Ingen ofullständig körning ersätter senaste kompletta snapshot. Frånvaro är inte bevis på borttagning, avbokning eller utförd avverkning. Ingen kundvisning eller kundavisering. |

# Skog/Skogskoll – prioriterad projektbacklogg

**Baslinje:** 2026-11-18  
**Ägare av beslut:** Användaren  
**Regler:** Se [PROJECT_MANAGER_RULES.md](PROJECT_MANAGER_RULES.md). Prioriteringar är förslag, inte godkända arbetsorder.

## Prioriterade arbetsområden

## Överordnad prioritering

**P0 – Dagligt snapshotinformationsflöde är projektets primära leverans.** En daglig sammanställning ska visa status för samtliga registrerade källor och separata produkter/lager: senaste kompletta snapshot, senaste körningsförsök, running/success/partial/failed, aktualitet, scope/täckning, antal, jämförbarhet, förändringar, blockerare och länkar till workflow/manifest/artifact/PR. Okända statusvärden ska förbli okända, aldrig visas som noll eller godkända.

Detta är en daglig informationsprodukt och driftkontroll – inte ett krav att alla källor hämtas varje dag. Varje källa behåller en dokumenterad lämplig kadens. Rapporten uppdateras dagligen och visar källans färskhet i förhållande till sin kadens.

**Backloggen ska vara långsiktig och heltäckande men sekundär.** Fånga framtida arbete i separata nivåer; skapa inte fler aktiva spår än kapaciteten medger. Vid konflikt prioriteras P0, därefter fel/fullständighet i befintliga snapshots och nationell täckning, därefter plattform och kundfunktioner.

### PM-027 – Dagligt snapshot- och källinformationsflöde (P0)

| Fält | Värde |
|---|---|
| Prioritet | P0 – högsta operativa prioritet |
| Status | Senaste verifierade inventory: [Inventory #111](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50372945681) scheduled 2026-12-18, artifact 17259189252 direkt hämtad, 51078 byte SHA-256 `3952b919fb37f6546a311fe92bef5efca6a7f8aa961af086763f98d40879df00` matchar GitHub; observation 19:36:04 UTC, source registry commit `0d9135d808f518a96d06c910eeae01b91a3beabb`. 3/3 repos, 0 fel, 56 källor, 12/56 adapterevidens, 44 utan; 2 fresh/6 stale/38 unknown/10 not_scheduled, registry seed. Actual collect/artifact, hourly alert skipped. [Publisher #101](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50373132476) actual job 155404971999 rålogg: snapshot/manifest/latest pointer byte-readback success. Ej bevis full PM-029 schemaåterhämtning eller autentiserad dashboard. Tidigare referens: 2026-12-17: [inventory #103](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50121021508) artifact 17147217201 direkt hämtad och SHA-256 verifierad: 3/3 repos, 0 fel, 56 källor, 12/56 med adapterevidens, 44 utan, `adapter_coverage_incomplete`, projektregister `seed`; 2 fresh/6 stale/38 unknown/10 not_scheduled. #135 exact workflow-discovery verifierad, nationell latest attempt fortsatt failure, tidigare giltiga arkiv bevarat, nationell arkivfreshness fresh, sammansatt unknown, Gräsmyr not_scheduled, 133 809 poster. Brandrapport 1751 poster, stale; öppen #936 kräver separat granskning. #137 återvätningsadapter liveverifierad: senaste källattempt success, main rapport saknas, completeness/antal/freshness unknown. Separat manuellt granskad källartifact 17111149702 SHA-256 verifierad anger 244 förväntade/returnerade och 0 events, inte main-rapport eller oberoende payloadverifiering. #103 manuell alert skipped; publisher #93 verifierad faktisk byte-read-back. Skog #1625 mergad, offline CI #2 14/14 godkänd; #1628 mergad, offline CI #3 26/26 verifierad. #1629 mergad, offline CI #4 37/37 OK. Skog #1631 mergad; [offline CI #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50130573478) 56/56 verifierad. Skog #1632 mergad; [offline CI #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50148257964) 70/70 verifierad. Skog #1633 mergad; [offline CI #7](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50150483734) 87/87 verifierad. Skog #1635 mergad; [offline CI #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50151683955) 104/104 verifierad. Skog #1637 mergad; [offline CI #9](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50153087584) 121/121 verifierad. [Plan-only #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50153524344) success; artifact 17160638862 (1554 bytes), ZIP/manifest/inre SHA-256, canonical plan och run/revision verifierade genom faktisk nedladdning. Skog #1639 mergad; [offline CI #10](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50154858098) 134/134 verifierad. Skog #1642 mergad; [offline CI #11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50156339269) 148/148 verifierad. [Local egress observation #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50156722029) success; artifact 17164756830 (1211 bytes) oberoende SHA-256/manifest/context verifierad, fem lokala observationer tillgängliga, 1 IPv4 default, 0 IPv6 unqualified default, 1 loopback resolver, CAP_NET_ADMIN false, overrides false. Skog #1644 mergad; [offline CI #13](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50158570179) 160/160 verifierad. Offline revisionsbundet approval-request/engångsrehearsal staged, 175/175 lokala tester (15 nya), exact plan/census/review/decision/claim revision/workflowdigest/run attempt 1/nonce, max 15 min och artifactretention, atomisk lokal SQLite-reservation, execution/source-contact/live/publication false. Ej signerad/authenticated approval, trusted clock eller auktoritativ ledger; ingen verklig aktiveringsrevision eller begäran utfärdad. Skog #1646 mergad; [offline CI #14](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50160264786) 175/175 verifierad. Inaktiv workflow/identity census staged (187/187 lokala tester, 12 nya), exact committed workflow/entrypoint SHA-256 och Git blob, main attempt 1, inga inputs/id-token/transport/reservation/approval/publicering. #1647 mergad; [offline CI #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50161858450) 187/187 verifierad. [Inert candidate #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50162506794) success, artifact 17165443014 (1105 bytes) faktiskt hämtad och SHA-256/manifest/context/exakta revisionens workflow/entrypoint verifierade; 13 authority/live/source/publication-flaggor false. Offline reviewer staged (199/199 lokala tester, 12 nya), receipt aldrig återanvändbar för aktivering. #1651 mergad; [offline CI #16](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50164360637) 199/199 verifierad. Syntetisk policyneutral tidsgrind staged (210/210 lokala tester, 11 nya): exakt request/run, tre ordnade intervall före/efter reservation och före kontakt, exklusiv expiry/retention och full 30s budget strikt före expiry; clock/approval/ledger/authority false, inga verkliga tidskällor eller reservationsanrop. #1653 mergad; [offline CI #17](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50165544862) 210/210 verifierad. Syntetisk lokal tvåfils engångsjournal/checkpoint staged (230/230 lokala tester, 20 nya), unique plan/request/run/nonce, generation/canonical digest, journal-commit före checkpoint-CAS/commit och readback; faktisk process-exit före/mellan/efter commits, ambiguous ack, concurrency och single-file restore testade, mismatch stoppar även ny plan. Dual restore kan återställa båda lokala filer och återupprepa fixture-reservation, authority/execution false: oberoende skyddad custody krävs, ej produktions-anti-rollback. #1655 mergad; [offline CI #18](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50166582752) 230/230 verifierad. Retained in-memory witness staged (242/242 lokala tester, 12 nya): head före reserve, +1 successor/readback, missing/mismatch/lost ack hold. Dual restore nekas om witness behålls; ersatt witness vid genesis kan återupprepa fixture-reservation; alla authority/execution-flaggor false. #1657 mergad; [offline CI #19](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50167591858) 242/242 verifierad. Azure Blob feasibility med källbelagd logisk rollmatris, ej valt/verifierat konto/provider. Syntetisk fresh-head test-HMAC staged (254/254 lokala tester, 12 nya): exact expected epoch/generation/digest/request/run/challenge/exclusive fixture-expiry, korrekt MAC på stale head nekas, local single-use ej durable. Authority/clock/custody/execution false. #1659 mergad; [offline CI #20](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50168940308) 254/254 verifierad. Ägarkörd ARM GET-only Azure custody inventory staged (263/263 lokala tester, 9 nya), exact active AzureCloud/private subscription guard, bounded first-page metadata, anonymiserade account labels och RBAC/WORM/restore counts; denial/page/unknown stoppar eller rapporteras unknown. #1661 mergad; [offline CI #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50170422005) 263/263 verifierad. [Ägarrapporterad Azure metadata](PM027_REWETTING_AZURE_OWNER_EVIDENCE_20261217.md): ett Sweden Central StorageV2, Shared Key true, public network Enabled/default Allow, versioning true, soft delete 14d, nio containrar/en policy vars state unknown, två returnerade roller utan condition; ej effective permissions/custody. #1663 mergad; [offline CI #22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50172421144) 269/269 verifierad. [Ägarrapporterad policyfollowup och approval-val](PM027_REWETTING_AZURE_ROLE_AND_APPROVER_REVIEW_20261217.md): policy Unlocked/1 dag, append-flaggor unknown, inte verified witness. Ägaren valde personlig manuell approval + separat teknisk requester; ej verifierad personoberoende/auth eller utfärdad approval. #1666 mergad; [offline CI #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50175288317) 275/275 verifierad. [Ägarens role census och identity rehearsal](PM027_REWETTING_ROLE_EVIDENCE_AND_IDENTITY_REHEARSAL_20261217.md): hashpinnat skript owner OK; 2 assignments/2 definitions, 14/14 diagnostiska operationer minst ett potential grant (container_delete/delegation_key 2 vardera), 0 unknown; ej effective access. #1669 mergad; [offline CI #24](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50178121993) 288/288 verifierad. [Integrerad identity/journal/head rehearsal](PM027_REWETTING_INTEGRATED_IDENTITY_JOURNAL_REHEARSAL_20261217.md) #1673 mergad; [offline CI #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50179556305) 307/307 verifierad. [Separat POSIX supervisor/worker rehearsal](PM027_REWETTING_SUPERVISOR_WORKER_REHEARSAL_20261218.md) #1676 mergad; [offline CI #26](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181018359) 327/327 verifierad. [Tredje durable supervisor intent-fixture](PM027_REWETTING_DURABLE_SUPERVISOR_INTENT_20261218.md) [#1681 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1681); [offline CI #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50182539343) 349/349 verifierad. [Separat retained supervisor event-head witness](PM027_REWETTING_SUPERVISOR_EVENT_ANCHOR_20261218.md) [#1682 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1682); [offline CI #28](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50183931739) 359/359 verifierad. [Beständigt fjärde lokalt event-head-vittne](PM027_REWETTING_DURABLE_EVENT_ANCHOR_20261218.md) [#1684 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1684); [offline CI #29](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252387934) 375/375 verifierad. [Offline epoch-lineage review](PM027_REWETTING_EPOCH_LINEAGE_REVIEW_20261218.md) [#1687 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1687); [offline CI #30](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50275334654) 389/389 verifierad. [Beständig engångs-lineage-grind](PM027_REWETTING_LINEAGE_AUTHORITY_REHEARSAL_20261218.md) [#1691 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1691); [offline CI #31](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50326091086) 404/404 verifierad. [Riktad custody scope feasibility](PM027_REWETTING_CUSTODY_SCOPE_FEASIBILITY_20261218.md) [#1694 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1694); [offline CI #32](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327827139) 414/414 verifierad. [#1696 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1696); ägarrapporterad hash OK och scope-census 5 assignment-rader (3 container/1 account/1 subscription; 4 ServicePrincipal/1 User, 5 condition absent), deny returned page 0; ej effective permissions/independent custody. [Riktad scope-role review](PM027_REWETTING_SCOPE_EVIDENCE_ROLE_REVIEW_20261218.md) [#1700 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1700), [offline CI #33](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50330506940) rålogg 421/421 OK, pinnad fil byteidentisk med main och SHA-256 verifierad; [#1704 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1704); sista owner-run mottagen: 5 distinkta definitioner, 70 klassificeringar 18 allows/52 not_granted/0 unknown, ej effective access, alla authority flags false. [Separat custody-arkitektur](PM027_REWETTING_SEPARATE_CUSTODY_ARCHITECTURE_20261218.md) [#1706 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1706); ägarval tekniskt separerad admin med ensam ägare (personoberoende ej verifierat). [Resurs-/privilegie-/kostnadsmatris](PM027_REWETTING_CUSTODY_PRIVILEGE_COST_MATRIX_20261218.md) [#1709 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1709); [remote custody rehearsal](PM027_REWETTING_REMOTE_CUSTODY_REHEARSAL_20261218.md) [#1713 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1713), [offline CI #34](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50337119846) 442/442 verifierad; [bounded custody wire/pipe rehearsal](PM027_REWETTING_CUSTODY_WIRE_REHEARSAL_20261218.md) [#1718 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1718), [offline CI #35](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338659033) 465/465 verifierad; [snapshot pagination rehearsal](PM027_REWETTING_CUSTODY_PAGINATION_REHEARSAL_20261218.md) [#1722 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1722), [offline CI #36](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50340347719) 488/488 verifierad; [writer ACK/restart rehearsal](PM027_REWETTING_CUSTODY_ACK_REHEARSAL_20261218.md) [#1726 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1726), [offline CI #37](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50341909439) 514/514 verifierad; [ACK-process rehearsal](PM027_REWETTING_CUSTODY_ACK_PROCESS_REHEARSAL_20261218.md) [#1732 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1732), [offline CI #38](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50349474704) 533/533 verifierad; [ACK-lineage rehearsal](PM027_REWETTING_CUSTODY_ACK_LINEAGE_REHEARSAL_20261218.md) [#1737 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1737), [offline CI #39](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50373850134) 552/552 verifierad; [generation rehearsal](PM027_REWETTING_CUSTODY_GENERATION_REHEARSAL_20261218.md) #1741 mergad, [offline CI #40](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375323895) 573/573 verifierad; [samlad G2/G3 feasibility](PM027_REWETTING_CUSTODY_FEASIBILITY_20261218.md) staged, P01–P10 OPEN, bounded offline public retail review #1747 mergad, [CI #41](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763522) 588/588 verifierad; [versionslåst owner runbook](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md) #1751 mergad, exakt script SHA/bytes; owner separat godkännande EN offentlig GET; transkript visar två överlappande körningar, båda HOLD (scopeavvikelse, exakt request count ej verifierat). Inga verifierade priser/effective access/independent custody/budget/provider. Godkännande förbrukat; #1764 mergad, owner offline capture 1 5096 byte primary_meter_not_verified, återgiven hash 62 hex (ogiltig pin), capture 2 local_file_unavailable_or_invalid. Flag census hold_file_pin_or_shape, kan ej bevisa file loss: tidigare kommandos 62-hex pin kan aldrig matcha. #1769 mergad; owner fresh same-buffer 5096 bytes, 9/9 scope, 7 true/2 false primary, 64-hex fresh hash i 4 delar (prior continuity ej verifierad). Separat offline primary-only query candidate #1771 mergad; CI #42 599/599 verifierad, exact candidate/baseline pins. Lokal atomisk one-use fixture claim #1774 mergad, CI #43 612/612 verifierad. Integrerad offline gate [#1776 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1776), [CI #44](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398604995) rålogg 628/628 OK, snapshot/UI success; exact pins, fixed root/slot, bounded mock exchange, retained strict readback; ingen live authority. Ägarbeslut 2026-12-18: [prisdelspåret avslutat cost unknown / documented blocker](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md#12-slutstatus-2026-12-18--prisdelspår-avslutat-med-cost-unknown); inga fler GET/retry/pris-loopar, ingen provisioning eller sourcekontakt. Fortsätt PM-027: senaste verifierbara inventory + källspecifik metadata-only adaptermappning, full daglig rapport och separat autentiserad dashboard; behåll öppna custody-grindar. Separate in-memory retained generation 0→1 unknown held→2 sealed held, fresh fixture MAC proof/challenge and exact receipt recheck before handoff; fifth/all-five rollback blocked while witness survives, recreated witness negative control. Existing fifth-file one-shot CAS binds intent/slot/record/retained pin and latest exact confirmed allow row, claim before fixture dispatch, real parent exit after ACK, retained receipt read-only refusal. Fifth/all-five rollback can still replay inert fixture without external receipt pin. En direct POSIX child, 2 KiB frame/EOF/clean exit samma deadline, kill/reap bounded best effort; anonymous memory slot ej durable. Separat existing four-domain retained-census restart refusal, ej ACK-intent persistent binding. Typed retained memory-slot före handoff, bounded canonical ACK 2 KiB/fixture distinct HMAC, exact successor readback, shared 2 s deadline, lost/negative/ambiguous ACK => unknown held/no reissue; simulerad restart endast. Fixture-MAC manifest/query/head och ordered content hashes, 8 sidor/16 records per page/128 records/512 KiB, complete coverage och gemensam 2 s monotonic budget; typed fixture endast, single-page wire gate oförändrad. 768 KiB wire, exact frame/EOF, POSIX nonblocking deadline max 2 s, strict decode fixture MAC/complete single page; ej live transport eller producer cancellation. Tidigare explicit retained pin, bounded signerad full census, fixed slot/conditional create, exact successor readback, sticky instans-hold, alla authority false. Symbolisk C-J scope/add/read kandidat, 10 privilege paths, USD23.30–78.71 indikativ delsumma (ej totalpris/budget, regional meter-response ej tillgänglig, 90/365d ej retentionbeslut); historisk max 10 skript-CLI-anrop, exakt census-form och högst fem deduplicerade definition-GET, 14 mönster per scope, ej scope applicability. ARM metadata-only one shape-matched container at/above role/deny census, fem CLI-calls, no Graph/PIM/keys/SAS/data-plane/writes, all authority flags false. Befintlig miljö ej verifierat witness; ingen provider-/kostnads-/roll-/retentionbeslut. Control #277 publisher wait/identity/clock OPEN, no F03 verifierkontakt. Fifth lokal authority-fixture exact retained pin, atomic generation 0→1 CAS + receipt digest med alla fyra predecessor locks, actual process-exit/lost ACK, concurrent en commit, sticky held, no receipt reissue. Fifth-only rollback med valid old MAC kan upprepa inert review; ingen verklig authority/epoch transition. Completion gate för skyddad oberoende authority dokumenterad. Exact separate retained full census Pin, +1 custody/policy epoch, two-role synthetic HMAC, retained consumption, pending/unknown incomplete nonce marker, always held/inert receipt. All-four/same-event-head challenge rollback stoppas med retained pin; om pin återskapas från gamla filer kan stale review ske; recreated reviewer kan upprepa inert review, ej durable consumption. Ingen verklig transition/authority. Atomisk MAC-skyddad eventkedja + challenge census, faktisk process-exit före/efter current/intent/confirmation commits, tvåprocess-CAS/dedup, missing/invalid/rollback hold. All-four coherent rollback kan replaya och witness-only same-head rollback kan återanvända challenge; ingen oberoende monoton auktoritet. Fjärde syntetisk test-HMAC nyckel, exact epoch/seq/digest/challenge/expiry, intent anchor före dispatch, exact outcome successor och fresh reopen. Lost ACK/outage/mismatch hold; retained witness stoppar third-only/all-local rollback; om även witness återskapas kan replay ske. Ingen verklig oberoende custody. Intent före dispatch, exact ACK/readback confirmed/hold, pending spärr vid restart, confirmed local reattachment/dedup, no auto-bootstrap/retry. Negativa kontroller: all-three rollback samt third-only rollback före journalmutation kan ge replay/ny attempt; ej oberoende custody. Worker bounded ACK/EOF/clean exit + exact parent readback, timeout/unknown => sticky parent hold, explicit kill/reap och inget återförsök; parent loss + dual restore fortsatt negativ kontroll, ej independent custody. Unika request/plan/run/nonce/approval-ID/challenge, terminal deny, later revocation consumption+hold, journal/checkpoint CAS/readback och retained witness; actual process-exit med explicit supervisor hold. Dual restore + witness loss negativ kontroll replay möjlig; ej faktisk authority/custody. Ingen provider/roll/lock/konfiguration vald eller ändrad. Faktisk firewall/egress/source DNS/TLS/approval ej verifierade; ingen aktivering eller source-publicering. Ingen driftintegration, PM-029 schemaåterhämtning/full daglig rapport/autentiserad dashboard återstår. |
| Mål | Daglig read-only status över snapshots och insamlingsflöden för alla registrerade källor och separata produkter/lager |
| Ska visa | Senaste kompletta snapshot; senaste körningsförsök; running/success/partial/failed; stale-status; källans kadens; scope/täckning; antal; jämförbarhet; förändringar; blockerare; granskningsbehov; evidenslänkar |
| Acceptanskriterier | Daglig rapport; alla källor/lager med; senaste kompletta snapshot skild från senaste försök; okända statusar förblir okända; fel/partial synliggörs; read-only; inga kundwrites eller kundaviseringar |
| Beroenden | Källregister, workflow-run inventory, snapshotinventering, manifest/artifactlänkar, normaliserad statusmodell |
| Nästa steg | [PM PR #138](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/138) staged exakt `skogsstyrelsen.volume.omdrev3` (on_demand), validation-workflow + bounded report blob via tree identity/size, tre fast namngivna ZIP-prov 07/10/13 (5942179/1457683/17890176 bytes). Main validation report 2026-10-26 (3818 bytes) matchar sample names/sizes/CRS/resolution i lokal mock replay av observerad GitHub-metadata; asserted SHA-256 ej rehashat. Ingen nationell/pixel completeness, report time ej acquisition time, latest complete snapshot unknown, freshness not_scheduled. 11 nya tester, 163/163 hela suite lokalt, hosted CI återstår. Förväntad 13 konfigurerade adaptrar, ej liveverifierat. Ingen produktions-/rättighets-/kund-/källändring eller ZIP readback. Nästa: merge PM #138 efter grön CI, begär/observera faktiskt inventory-artifact (inte bara grön status), verifiera 13/56 om register oförändrat och kontrollera att den nya raden aldrig påstår complete/fresh. Fortsätt annan exakt källmappning, full daglig rapport och separat liveautentiserad dashboard. Azure-prisdelspår stängt cost unknown; återvätning/independent custody P01–P10 OPEN, G5–G7 NO-GO, inga nya anrop eller authority. Source status/data overview bedömda, ej ändrade (ingen ny källdata eller rättighetsstatus). Tidigare custody-grindar (oförändrade): Sista owner scope-role-census mottagen och avslutad. Ägaren har valt utredning av tekniskt separerad administration med ensam ägare (ej personoberoende). [Arkitekturkandidat](PM027_REWETTING_SEPARATE_CUSTODY_ARCHITECTURE_20261218.md): separat custody-prenumeration/dedikerat konto, OAuth-only och immutable monotona slots/conditional create/fresh head. [Resurs-/privilegie-/kostnadsmatris](PM027_REWETTING_CUSTODY_PRIVILEGE_COST_MATRIX_20261218.md) [#1709 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1709); [offline injicerad custody-interface rehearsal](PM027_REWETTING_REMOTE_CUSTODY_REHEARSAL_20261218.md) [#1713 mergad/grön CI](https://github.com/dahlinrobert-lgtm/Skog/pull/1713); [bounded wire/pipe deadline rehearsal](PM027_REWETTING_CUSTODY_WIRE_REHEARSAL_20261218.md) [#1718 mergad/grön CI](https://github.com/dahlinrobert-lgtm/Skog/pull/1718); [typed snapshot-pagination rehearsal](PM027_REWETTING_CUSTODY_PAGINATION_REHEARSAL_20261218.md) [#1722 mergad/grön CI](https://github.com/dahlinrobert-lgtm/Skog/pull/1722); [writer ACK/restart rehearsal](PM027_REWETTING_CUSTODY_ACK_REHEARSAL_20261218.md) [#1726 mergad/grön CI](https://github.com/dahlinrobert-lgtm/Skog/pull/1726); [ACK-process rehearsal](PM027_REWETTING_CUSTODY_ACK_PROCESS_REHEARSAL_20261218.md) [#1732 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1732), [offline CI #38](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50349474704) 533/533 verifierad; [ACK-lineage rehearsal](PM027_REWETTING_CUSTODY_ACK_LINEAGE_REHEARSAL_20261218.md) [#1737 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1737), [offline CI #39](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50373850134) 552/552 verifierad; [generation rehearsal](PM027_REWETTING_CUSTODY_GENERATION_REHEARSAL_20261218.md) #1741 mergad, [offline CI #40](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375323895) 573/573 verifierad; [samlad G2/G3 feasibility](PM027_REWETTING_CUSTODY_FEASIBILITY_20261218.md) staged, P01–P10 OPEN, bounded offline public retail review #1747 mergad, [CI #41](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763522) 588/588 verifierad; [versionslåst owner runbook](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md) #1751 mergad, exakt script SHA/bytes; owner separat godkännande EN offentlig GET; transkript visar två överlappande körningar, båda HOLD (scopeavvikelse, exakt request count ej verifierat). Inga verifierade priser/effective access/independent custody/budget/provider. Godkännande förbrukat; #1764 mergad, owner offline capture 1 5096 byte primary_meter_not_verified, återgiven hash 62 hex (ogiltig pin), capture 2 local_file_unavailable_or_invalid. Flag census hold_file_pin_or_shape, kan ej bevisa file loss: tidigare kommandos 62-hex pin kan aldrig matcha. #1769 mergad; owner fresh same-buffer 5096 bytes, 9/9 scope, 7 true/2 false primary, 64-hex fresh hash i 4 delar (prior continuity ej verifierad). Separat offline primary-only query candidate #1771 mergad; CI #42 599/599 verifierad, exact candidate/baseline pins. Lokal atomisk one-use fixture claim #1774 mergad, CI #43 612/612 verifierad. Integrerad offline gate [#1776 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1776), [CI #44](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398604995) rålogg 628/628 OK, snapshot/UI success; exact pins, fixed root/slot, bounded mock exchange, retained strict readback; ingen live authority. Ägarbeslut 2026-12-18: [prisdelspåret avslutat cost unknown / documented blocker](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md#12-slutstatus-2026-12-18--prisdelspår-avslutat-med-cost-unknown); inga fler GET/retry/pris-loopar, ingen provisioning eller sourcekontakt. Fortsätt PM-027: senaste verifierbara inventory + källspecifik metadata-only adaptermappning, full daglig rapport och separat autentiserad dashboard; behåll öppna custody-grindar. Nästa samlad G2/G3 provider/custody feasibility och design-to-evidence gate: region/SKU/pris/retention/effective roles/admin-restore/extern monotonic CAS och immutable snapshot proof, separat ägarbeslut före disposable proof. Ingen ny lokal DB, faktisk oberoende retained authority ej verifierad. Single-page wire gate kvar tills separat wire/provider proof; ej live transport; faktisk admin-/restore-domän och effektiv åtkomst ej verifierade, komplett region/SKU/kostnad/retention/roles och separat godkännande krävs före disposable proof; ingen auto-unhold/restore/dispatch; separat effective RBAC/ABAC/group/PIM/deny/Shared Key/SAS, admin-/restore-domain, retention/kostnad och F03/identity-authority kvarstår. Ingen deployment, retention lock, ny roll eller kostnad godkänd. [Custody-review](PM027_REWETTING_CHECKPOINT_CUSTODY_REVIEW_20261217.md): rekommenderad designfeasibility gemensam broker/authority och separat skyddad monoton checkpoint utanför runner/restore-domän; konkret roller/ACL/authenticated fresh head/CAS/epoch/recovery och stale head/outage-bevis kvarstår. Ingen auto-repair, provider vald eller cloud-/behörighetsändring. Ägarval 2026-12-17: mänsklig owner approval och separat teknisk requester; personoberoende ej verifierat. Clock source/freshness/uncertainty/custody ej verifierad; inga verkliga tids- eller ledger-anrop. Inert #1 oberoende byteverifierad. [Approval-beslutsgrind](PM027_REWETTING_INERT_REVIEW_AND_APPROVAL_GATE_20261217.md): rekommenderad gemensam trust-boundary först efter verifierad F03 och separat PM-027-scope/identity-policy; verifiera vald requester/approver/separation-of-duties, ingen self-approval-bypass i provisioning. Därpå offline kontrakt för oberoende approval/clock/ledger och crash/restore/rollback/unknown outcome-grind; ingen implicit self-approval. I väntan kan övrig källspecifik metadata-only adaptermappning fortsätta separat. Avslutad inert run får aldrig återanvändas för aktivering. Ägaren har uttryckligen valt standard GitHub-hosted engångspilot med strikt applikationsbegränsning utan verifierad brandvägg (2026-12-17); ej faktisk liveapproval. Granska betrodd ägaridentitet/godkännande, oberoende clock, skyddad policy och auktoritativ engångsjournal; Control F02–F04-principer relevanta men befintlig provisioning-scope/authority ej PM-027-godkännande. Ingen automatisk integration, parallell auktoritet eller nya behörigheter. Lokal census bevisar ej egress eller nästa runs host. Faktisk DNS/TLS först i godkänd pilot. Bind exakt verifierad planrevision/digest och granskad aktiveringsrevision, tidsbegränsat engångsbruk och artefaktretention. Explicit ägargodkännande knutet till exakt plan/revision och separat granskad aktivering för engångspilot krävs; ingen permanent aktivering. >500 ID stoppar; ingen automatisk budgetökning. Verklig read-only källkörning kräver separat godkännande och får inte publicera. Befintlig collector har endpoint-probe + ID före; kandidat två ID före/efter utan probe, nominellt lika många ID-anrop på normal path men inget livebelastningsbevis. Därefter verifierad source-side report/arkiv/historik och granskad remote publiceringsmodell; metadata-only PM-adaptervalidering först efter publicerad rapport. Fortsätt följa nationell fail-closed-diagnostik, brand-PR #936 separat, PM-029 schematriggers och alert-grind, publisher, stale Torvkarta/SIS/Trafikverket och autentiserad dashboard. Ingen ökad 1000-run-gräns, ingen payload-readback i PM-collectorn, inga ändrade källrättigheter, kundfeed eller kundavisering. |

#### PM-027 – nationell avverkningsmanifestadapter mergad (2026-11-28)

Projektledarrepots PR [#119](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/119) är mergad i commit `4f30b733b4a6088f9da1eb506954a3f9736a4cfa`. Adaptern läser Skogs `data/national/latest-manifest.json` metadata-only och validerar schema-/käll-/produktidentitet, komplett nationellt Sverige-scope, två stabila ID-inventeringar, reconciled antal, noll saknade/duplicerade/oväntade ID:n, tillåtna arkivreferenser, filstorlekar i Git-trädet, SHA-256-format och workflow-run-ID. Gräsmyr-piloten bevaras som separat `pilot_snapshot` och får inte styra nationell freshness.

- PR-kontroller: [Project manager tests #202](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196333106) och [Synthetic append-only tests #265](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196333122) passerade på slutlig PR-head.
- Post-merge [Project manager tests #268](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46196369645) passerade på merge commit.
- Senaste read-only inventory är fortfarande [#56](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46195675431), körd före PR #119. Ingen post-merge inventory har verifierat den nya adaptern.
- Kontroll mot Skog `main` 2026-11-28 gav 404 för `data/national/latest-manifest.json`; första livepublicering saknas därför fortfarande. Den planerade nationella körningen 2026-12-01 är nästa förväntade möjlighet, inte bevis på att manifestet kommer att publiceras.
- PM-adaptern laddar inte ned gzip-payloads och räknar inte om deras SHA-256; den kontrollerar manifestformat och Git-trädets storleksmetadata. Payloadintegritet behöver fortsatt verifieras separat av källarkivets audit.

**Dokumentationsbedömning:** PM-027-implementationen och CI-statusen är verifierade. Live nationell freshness, publicering av manifestet och read-only inventory efter merge är ännu ej verifierade. Källstatus, insamlingskadens, rättigheter och kundvisning ändras inte.


#### PM-027 inventory #44 och workflow-discovery-korrigering – 2026-11-27

Projektledarens [inventory #44](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46068427140) avslutades success med 3/3 repositories, 0 fel och åtta separata Skog source-evidence-poster. Källregistret innehöll 53 source_id, varav 16 med operations-block och 37 utan; fyra drift-/riskprofiler var kuraterade. `registry_status=seed` kvarstår, så detta är inte en fullständigt etablerad daglig rapport.

[PM-PR #103](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/103) är mergad. Om repository-wide workflowhistorik når 1 000-körningsgränsen innan alla konfigurerade exact paths hittas blir aggregate `latest_attempt=unknown`; kända träffar bevaras endast som `candidate_run`. CI passerade: [unit tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46069797977) och [synthetic append-only](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46069797976).

**Nästa verifiering:** kör en ny read-only inventory efter merge och bekräfta fail-closed-resultatet för avverkningsanmälningar. Granska även pending-run #45908028278 för Torvkarta/SIS innan den räknas in bland kuraterade kompletta körningar. Samråd och Älgdata har fortsatt fyra respektive tre jämförbara kompletta körningar; Trafikverkets två produkter är fortfarande varsin baslinje.

#### PM-027 – Torvkarta/SIS två kompletta jämförbara pilotprov – 2026-11-27

Den tidigare saknade föregående workflow-runnen för snapshot `20261116T125756Z` är verifierad som [run #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/43871258272), schemalagd och success. [Run #8](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45908028278) är den andra publicerade kompletta observationen, manuell och success. Båda har samma exakta workflow och samma Gräsmyr 1 km × 1 km samplegeometri i EPSG:3006.

Torvkarta jämfördes som 500 × 500 × 2 uint8 och SIS som 80 × 80 × 2 int16. Metadata- och pixelhashar är oförändrade och samtliga fyra band visar 0 ändrade pixlar. Snapshotmanifest och NPZ-filer för båda datumen finns i Skog `main`. Detta styrker två jämförbara kompletta sample-observationer, inte full rasterhämtning eller nationell täckning.

[PM-PR #104](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/104) är mergad. Torvkarta och SIS har separata `pilot_recurring`-profiler med två kompletta körningar vardera. Båda når endast tipping point för expansionsgranskning; leverantörsgränser är okända, retry/backoff saknas, `risk_assessed=false` och `scale_up_eligible=false`. Endast run #5 var schemalagd; post-fix schemalagd drift återstår.

Runs #6 och #7 klarade capture men misslyckades vid direktpush till skyddad main och räknas inte som publicerade kompletta snapshotar. PR #682 ersatte direktpush med PR-publicering; run #8 skapade data-PR #683, som mergades.

**Nästa verifiering:** ny read-only inventory efter PM-PR #104, följd av den schemalagda geodata timeline-körningen 2026-11-30 04:23 UTC. Verifiera även PM-PR #103:s fail-closed-resultat för avverkningsanmälningar. Rättighetsstatus och sample-scope förblir oförändrade.

#### PM-027 inventory #45 – verifiering efter PR #103 och #104 – 2026-11-27

[Inventory #45](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46071347643) avslutades success. Artifactens observationstid är `2026-11-27T21:36:11.704663Z`. PM-029 schedule gate och collector job passerade; 3/3 repositories, 0 fel. Read-only-säkerhetsfält passerade och central alert/write-job var skipped.

- Avverkningsanmälningar: latest attempt är `unknown` på grund av trunkerad 1 000-run discovery. Run 43881404640 bevaras endast som candidate_run. Senaste kompletta Gräsmyr-manifest (165 poster, 2026-11-22) är oförändrat.
- Torvkarta/SIS: båda har två jämförbara kompletta körningar, `pilot_recurring`, tipping point nådd och `review_expansion`. Latest attempt run 45908028278 success; senaste sample snapshot 20261126T225821Z jämförd med 20261116T125756Z. `risk_assessed=false`, `scale_up_eligible=false` och pending-review false.
- Samråd: fyra kompletta jämförbara Gräsmyr-pilotkörningar.
- Älgdata: tre kompletta jämförbara nationella körningar för report 3, säsong 2026/2027, 129 aktuella ÄFO.
- Trafikverkets två separata produkter: fortfarande varsin Gräsmyr-baslinje (27 respektive 7 lager).
- Länsstyrelsens diarier: senaste attempt failure, senast kompletta query-intervall bevarat separat.

**Nästa steg:** fortsätt käll-för-käll-mappningen. Verifiera Torvkarta/SIS:s första schemalagda körning efter PR #682 och jämför Trafikverkets nästa kompletta snapshots per produkt med 2026-11-25-baslinjen. Behåll scope och rättighetsgrindar oförändrade.
#### Arkitekturpassning och inventering – 2026-11-24

**Inventering genomförd mot aktuell `main` i Skog och det privata `skogskoll-project-manager-history`-repot.**

Verifierat befintligt att återanvända:

- `skogskoll-project-manager-history` har en read-only GitHub-inventory collector som läser registrerade aktiva repos, öppna issues/PR och de senaste 20 workflow-körningarna per repo. Den läser även Skogs `data-platform/config/sources.yml` och tar med källornas kadens, geografi och uttryckliga `operations`-fält.
- Det privata repot har en daglig schemalagd inventory-workflow (UTC 05/06 med Europe/Stockholm-schedule gate), samt en separat manuell Azure-publisher. Publiceringen validerar en exakt lyckad källkörning och skriver run-scopade snapshots med manifest och read-back-kontroll.
- En privat Azure-container `project-manager` och dedikerad OIDC-publisheridentitet finns dokumenterade. En första snapshot för källkörning `44958916377` publicerades och lästes tillbaka byte-för-byte i publisherkörningen `44959260856`.
- Skogs befintliga `docs/project-manager/app.js` läser en fast Blob-URL efter Entra-inloggning, kontrollerar schema, `observed_at_utc`, ålder över 24 timmar och partial-status. Den visar även källregistret och `operations`-status.
- Skogs `data-platform/config/sources.yml` och den genererade `SKOGSKOLL_SOURCE_STATUS.md` är auktoritativa för käll-/produktbeskrivning och registrerad operativ/rättighetsstatus. `data-platform/scripts/build_source_status_report.py` genererar statusrapporten.

**Identifierade luckor som PM-027 måste lösa:**

1. Projektinventeringen är repo-/workfloworienterad. De senaste 20 workflow-körningarna per repo är ett begränsat felsökningsfönster, inte ett komplett snapshotregister per datakälla/produkt/lager.
2. Källregistret beskriver kadens och operativa statusfält, men det finns ingen verifierad generell koppling mellan varje `source_id`/produkt/lager och dess exakta workflow, manifest, snapshot-URI, fullständighetskontroll och senaste kompletta observation.
3. Den befintliga Azure-publishern är manuell och run-scopad. Den första publicerade snapshoten är inte bevis på en återkommande historiktjänst eller ett dagligt källsnapshotflöde. En automatisk `latest`-pekare/containerlistning eller webbläsarbaserad blobinventering är inte dokumenterad som etablerad.
4. Project Manager-klienten använder en fast snapshotreferens. Den behöver en kontrollerad uppdaterings-/versionsstrategi innan den kan visa senaste dagliga rapporten utan att ändra kodreferensen vid varje körning.
5. Källstatusrapporten och projektledarens Azure-dashboarddata är separata read models. Deras observationstider och fullständighetsstatus måste hållas åtskilda; en färsk projektinventering innebär inte att varje datakälla har färska snapshots.
6. Den publika GitHub-integrationen kunde läsa kod och dokumentation men inte verifiera privat Azure Blob-innehåll eller livewebbläsarens Entra/CORS-läsning. Live-KPI och faktisk dashboardaktualitet är därför inte verifierade här.

**Arkitekturval enligt regel 4A:** utöka befintlig privat project-manager collector/read-model och befintlig Azure run-scoped snapshot/publisher efter separat kontraktsdesign. Återanvänd Skogs källregister som källa till käll-/produkt-/lageridentitet. Bygg inte en parallell collector, snapshotdatabas eller historikmodell. Behåll respektive källworkflow och dess egna manifest/snapshots som auktoritativ evidens; projektledaren ska indexera och sammanfatta referenser, inte kopiera källdata.

**Föreslaget minsta rapportkontrakt per källa/produkt/lager (fält kan vara okända):**

- identitet: `source_id`, produkt-/lager-ID och källans namn;
- ägarskap/evidens: repository, workflow path/ID, run ID/attempt, commit SHA, manifest- och artifact-/snapshotlänk;
- observation: senaste försökstid och status separat från senaste kompletta snapshotens tid/status;
- kvalitet: completeness-basis, jämförbarhet, scope/geografi, förväntat/observerat antal och paginerings-/täckningsresultat;
- aktualitet: registrerad kadens, ålder och klassning `fresh`/`stale`/`unknown` relativt kadensen;
- förändring: endast verifierad diff från befintlig källspecifik jämförelse, annars `not_available`;
- hinder/rättigheter: tekniska fel, blockerare, åtkomst, historik, kommersiell användning och kundvisning hålls separata;
- tidsstämpel för projektledarens egen observation och status för hela indexinsamlingen.

**Fail-closed-regler:** partial/failed försök får inte ersätta senaste kompletta snapshot. Saknat manifest eller okänd koppling ger `unknown`, inte noll/success. Frånvaro i en senare inventering betyder endast ej observerad. Ingen kundfeed, kundwrite eller avisering.

**Nästa steg:** utforma och testa en adapter/normaliserare som läser befintliga källregisterposter och källägda manifest-/snapshotindex och producerar ovanstående read model. Innan implementation måste inventeringen av befintliga manifest-/indexformat per prioriterad källa kompletteras och ett versionsstyrt source-to-workflow-mappningskontrakt beslutas. Därefter kan en separat PR implementera endast read-only aggregering och syntetiska success/partial/failed/stale/unknown-tester. Ingen schedule-, publisher-, Azure-behörighets- eller UI-ändring ingår i detta steg.

#### Inventering av faktiska källformat – 2026-11-24

Fortsatt read-only-granskning av kod, workflows och befintliga manifest på `main` visar att flera källor redan har användbara men **olika** kontrakt. De ska adapteras källspecifikt; de ska inte tvingas in i en ny gemensam snapshotlagring.

| Källflöde | Befintligt format/evidens | Fullständighet och begränsning |
|---|---|---|
| `skogsstyrelsen.harvest_notifications` | `data/skogsstyrelsen/harvest_notifications/grasmyr/latest.json` pekar på gzip-GeoJSON. Manifestet har `captured_at_utc`, scope, `count_before/count_after`, ID-/featureantal, stabil ID-inventering, `complete_scan`, SHA-256 och snapshotrelativ sökväg. | Stark pilotgrind: ID-inventering före/efter måste vara identisk. Workflow är manuell `workflow_dispatch`, inte ett verifierat sex-timmarsflöde. Gräsmyr 10 km är pilotgeografi, inte nationell täckning. |
| `skogsstyrelsen.samrad` | `scripts/collect_samrad.py` skriver gzipade, tidsstämplade snapshots och en muterbar `data/samrad_latest.json`. Payload har `schema_version`, `source_id`, `checked_at`, `status`, `scope_hash`, scope, separata point/line/area-lager, sidantal, hämtade poster och antal i scope. | Alla tre lager hämtas innan snapshot byggs; fel avbryter körningen. Stabilt ObjectId krävs och paginering har skydd. Snapshoten saknar i det granskade kontraktet ett fristående manifest med fil-SHA; payloadens scope hash är inte en snapshot-checksumma. Workflow har daglig schedule och skapar PR för arkivering. |
| `slu.peat_map.v1` och `skogsstyrelsen.standortsindex_sis` | `data/geodata_timeline/snapshots/{snapshot_id}.json`, `latest.json`, NPZ-sampel och append-only `events.jsonl`. Snapshot innehåller observationstid, sample-geometri, per service status, metadata-/pixelhash, arrayform/datatyp, NPZ-referens, bandjämförelse, föregående snapshot och change-status. | Veckovis sample/change detection, inte fullständig nationell rasterdump. Per-service fel kan samexistera med lyckade tjänster i samma snapshot; adapter måste behålla status per service och inte göra hela körningen success om någon service har error. Jämförelse kräver kompatibel grid och tidigare NPZ. |
| `lansstyrelsen.public_diary` | `data/lansstyrelsen-diary/snapshot-runs.jsonl` innehåller en manifestrad per försök. Varje lyckad county/phrase/interval ger en immutable JSONL-snapshot med run-ID, observationstid, county, diarienummer, sökfras, intervall och content hash. | `run_complete` kräver reconciled intervall, full paginering och match mellan källtotal och unika extraherade diarienummer. En komplett delkörning för county/fras är inte automatiskt en komplett nationell månad. Misslyckade försök får manifest men inga snapshotrader. |
| `trafikverket.miljoweb_landskap` | `data/trafikverket/snapshots/{date}/manifest.json` innehåller snapshotdatum, skapandetid, geografiskt pilotområde och per service/lager metadata, identitetsfält, förväntat/observerat antal, filreferens, storlek och SHA-256. | Manifestet har lagergranularitet och passar som direkt evidenskälla. Granskad manifestversion avser Gräsmyr pilot/envelope; `source_object_count` kan vara null och får inte ersättas med noll. |
| Gemensamt event bundle | `data-platform/schemas/event-bundle.schema.json` och exempel definierar ett separat semantiskt kontrakt med `source_runs`, `observations`, `events`, `evidence`, `relationships` och `chains`. | Detta är en härledd händelse-/evidensmodell, inte ett universellt råsnapshotmanifest. Behåll gränsen mellan källsnapshot och tolkad händelse. |

**Konsekvens för adapterkontraktet:**

- En källpost kan mappa till flera rapporteringsenheter: exempelvis Samråds tre geometrier/lager, rastertjänsterna Torvkarta/SIS och Trafikverkets många enskilda lager.
- Normalisera inte bort källspecifik fullständighetsbevisning. Spara en `completeness_basis`/evidence reference som anger exakt kontroll (ID inventory, paging+source total, per-layer status, raster comparison, manifest checksum etc.).
- Rapportera `latest_attempt` och `latest_complete_snapshot` separat. För Samråd och rastertimeline måste status även vara per lager/tjänst.
- Bevara både manifestets och snapshotfilens sökväg, checksumma när den finns, workflow/run-ID och källans scope hash. Om checksumma saknas ska fältet vara null/unknown – beräkna inte en påhittad historisk checksumma.
- `freshness` beräknas mot källregistrets kadens men får inte beskriva en pilot som nationell. Geografiskt scope och täckningsnivå måste följa med.
- Rättighetsfält i `sources.yml` förblir separat från teknisk fullständighet och åtkomst.

**Rekommenderad första adapterordning:** (1) Skogsstyrelsens avverkningsanmälningar och Samråd – tydliga vektorsnapshotformat och hög relevans för kärnbevakningen; (2) Torvkarta/SIS och Trafikverket Miljöwebb – manifest-/sample-/lagergranularitet; (3) Länsstyrelsens diarier – mer komplex multi-query/multi-county-kompletthet. Detta är en implementationordning, inte en ändring av källornas operativa prioritet eller kundrättigheter.

**Nästa steg:** definiera versionsstyrd mapping mellan `source_id`, produkt/lager, workflow path, manifest locator och scope. Därefter bygg en read-only adapter för första två vektorflödena med fixtures från befintliga format och tester för komplett/partial/failed/stale/unknown. Ingen ny snapshotlagring eller ändring av källinsamling behövs för den första leveransen.



#### PM-027 liveverifiering – 2026-11-25

Projektledarens read-only inventory [run #16](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/45644895332) avslutades `completed/success`: 3/3 aktiva repositories, 0 insamlingsfel, 75 Python-tester och dashboardens JS-syntaxkontroll godkända. Alert-jobbet var `skipped`.

- Avverkningsanmälningar: fortsatt verifierat manifestbevis för Gräsmyr 10 km-piloten, 165 poster; inte nationell täckning.
- Samråd: `manifest_complete_for_configured_scope` i inventory #16, 21 poster (0 punkter, 9 linjer, 12 polygoner), snapshot fångad 15:19:17.791517 UTC. 25 daterade snapshotfiler fanns vid inventorytillfället.
- Efter inventory #16 mergades Skog PR [#619](https://github.com/dahlinrobert-lgtm/Skog/pull/619), med en ny Samråd-snapshot från 16:41:33.484740 UTC. Aktuellt Skog main-manifest pekar på den snapshoten och arkivet innehåller 27 daterade filer. En ny project-manager inventory krävs för att verifiera uppdateringen i read model/publicering.
- Samråd-manifestets `source_total_reconciled=false`; inget av detta bevisar nationell täckning. Rättighets- och kundvisningsstatus är oförändrade.

Den separata frågan om event bundle-historik är registrerad som PM-031 och [issue #639](https://github.com/dahlinrobert-lgtm/Skog/issues/639). Den är en undersökning, inte en fastställd bugg.

### Backloggens långsiktiga täckningsområden

Backloggen ska successivt fånga följande områden. Detta är en planeringsram, inte en order att starta allt.

- **Källregister och nationell täckning:** varje källa/produkt/lager, nationell geografi, fullständighetsmetod, stabila ID:n och täckningsluckor.
- **Daglig drift och observability:** schemalagda körningar, freshness/SLA, felklassning, återhämtning, runbooks, kostnad och kapacitetsgränser.
- **Snapshots och historik:** gemensamt envelope, manifestschema, checksummor, append-only-arkiv, retention, deduplicering, checkpoints och restore.
- **Datakvalitet och geometri:** CRS, giltighet, topologi, precision, attribut, ID-stabilitet, dubbletter och scope-hash.
- **Källspecifika adaptrar:** ArcGIS/OGC API, raster, WMS, PxWeb/statistik, filhämtning, diarier och versionsstyrda geodata.
- **Analys och indikatorer:** förändringsdetektion, överlapp/union, arealberäkning, riskindikatorer, historiska jämförelser och osäkerhetsmått.
- **Skogskoll runtime:** auth, RLS, PostGIS, säker ingestion, bevakningsområden, matchning, API, testmiljö, backup och restore.
- **Kundupplevelse:** karta, historik, filter, sökning, förklaringar, proveniens, mobilanpassning och tillgänglighet.
- **Aviseringar:** tyst baslinje, opt-in, relevansfilter, deduplicering, transactional outbox, e-post/push och leveransstatus.
- **Rättigheter och regelefterlevnad:** teknisk åtkomst, lagring, bearbetning, derivat, kommersiell användning, kundvisning, redistribution, attribution, personuppgifter och sekretess per produkt/lager.
- **Kommersiell drift:** abonnemang, behörigheter, support, incidenter, kostnadsmodell, användningsvillkor och mätning av nytta.
- **Teknisk skuld och förvaltning:** beroendeuppdateringar, Node/Python-versioner, CI, dokumentation, kodägarskap, säkerhetsskanning, testtäckning och legacyavveckling.

| ID | Uppgift | Prioritet | Status | Beroenden / nästa steg |
|---|---|---|---|---|
| PM-001 | Bygg read-only projektinventering av issues, PR, workflows och dokumentstatus | P1 | v1/v2a verifierade; v2b Git + indefinite beslutat, design/implementation återstår | Användaren har valt separat skyddad Git-branch och indefinite retention. Teknisk design dokumenterad i `PROJECT_MANAGER_AGENT_V2B_TECHNICAL_DESIGN.md`. Offline-modulen är mergad via PR #440 och lokal restore-/round-trip-funktion via PR #441; PR #441:s samtliga checks passerade. Säkerhetsgranskningen finns i `PROJECT_MANAGER_AGENT_V2B_SECURITY_AUDIT.md`: rulesets-endpointen gav tom lista, men klassiskt branchskydd för main kunde inte läsas (HTTP 403). Historikbranch saknas ännu. Detta blockerar livepersistens tills administrativ verifiering och separat permissionsmodell är klara. CI push-paths korrigeras för history-modul och tester. Ingen v2c ännu. |
| PM-002 | Etablera AI-baserad projektledarrapport och beslutslista | P1 | Väntar på separat beslut | LLM/API, datahantering, secret, kostnadsram och eventuell schedule kräver uttryckligt beslut. v2 ska först förbli deterministisk och read-only. |
| PM-003 | Utred och verifiera Lantmäteriets beslut/villkor för Fastighetsindelning Direkt | P1 | Öppen | Ärenden LM2026/171963 och LM2026/171968; rättighets- och produktomfattning måste dokumenteras. |
| PM-004 | Felsök Skogsstyrelsens SIS metadataövervakning | P1 | Pågående – GET/404-rotorsak identifierad och POST-/PR-fixar mergade; liveverifiering och produktvillkor återstår | SIS-timeline #6/#7 hämtade raster utan källfel men stoppades av GH013; PR #682 och data-PR #683 verifierade PR-publicering manuellt i #8. De äldre metadatafelen var separata poll-körningar #10–#12 (13–15 nov): stora GET-batchar gav HTTP 404. Main har POST-batchfix #247dbe8, fail-fast-fix #11e1df7 och PR-publicering #5775476. Baseline publicerad 26 nov (146 637 metadatafeatures), men post-fix-schemakörning saknas i verifierad Actions-historik. Nästa: verifiera poller efter fixarna, SIS/Torvkarta schema 30 nov 04:23 UTC och granska SIS-produktbeskrivningens licens-/erkännandesektion. |
| PM-005 | Följ upp NVR:s 30-dagars observationstest och fullständighetsmodell | P1 | Pågående – 10 sammanhängande dagkörningar 2026-11-20–29 verifierade. OneDrive-metadata visar att daily-observation-katalogen skapades 20 nov; 11–19 nov är ej verifierade. DjurID 793921 saknas 23–29 nov efter att ha funnits 20–22 nov. | Fortsätt till 2026-12-10 utan produktionsimport. Äldre dagliga arkiv har inte hittats; markera 11–19 nov som ej verifierade, inte misslyckade. Följ DjurID 793921 mot varje ny komplett export. Fristående CLI `scripts/audit_nvr_multiday_absence.py` i öppen PR #817. 12/12 NVR-regressionstester passerade i Actions #39; full svit 492/492 i Actions #689 och Skogskoll UI-test #602 passerade. Testar manifestens olika rå-/djurpost-scopeformat, checksummor, byteidentitet, unika ID:n, återkomst, baslinje, scope-byte, avvisad körning och skydd mot rapportskrivning i källarkivet. Nästa: kör mot lokal kopia av OneDrive-arkivet och granska rapporten. 30-dagarstestet fortsätter till 2026-12-10 utan produktionsimport. Rå-/djurpostexport är byte-identisk i samtliga 10 körningar; frånvaro är endast diagnostik. |
| PM-006 | Slutför Rovbase geografiska kvalitetsgranskning | P1 | Pågående | Kör korrigerad full validering i separat output; utred 35 koordinatpar och bekräfta RT90-systemet med källägaren. |
| PM-007 | Verifiera Skogsstyrelsens avverkningsanmälningar med kompletta jämförbara körningar | P1 | Första kompletta Gräsmyr-observation verifierad; nationell täckning och observation 2 återstår | Run #8 (2026-11-22) och PR #524: 165/165 ID:n/geometrier, stabil ID-inventering, complete_scan=true, snapshot SHA-256 arkiverad. Nästa: andra kompletta jämförbara Gräsmyr-snapshoten; därefter nationell uttagsdesign och fullständighetsgrind. |
| PM-008 | Verifiera samråd separat per punkt-, linje- och polygonlager | P1 | Öppen | Fullständighet och snapshotmanifest per lager. |
| PM-009 | Fortsätt Torvkarta/SIS veckosnapshot och jämförbarhetstest | P1 | Pågående | Två jämförbara snapshots per tjänst innan geografisk breddning enligt issue #132. |
| PM-010 | Verifiera Viltdata rättigheter och beslut om Azure-arkivering | P1 | Blockerad | Invänta skriftligt besked om historisk lagring/arkivering och avsedda användningar; ingen riktig upload före beslut. |
| PM-011 | Granska NVDB nationell matchningspilot och bygg oberoende referensurval | P2 | Planerad | Benchmark, manuellt facit, täckning och prestanda; fortsatt review-only. |
| PM-012 | Fortsätt Länsstyrelsens diary discovery kontrollerat | P2 | Planerad | Kör en grupp åt gången; ingen schedule eller snapshotpublicering via discovery-workflow. |
| PM-013 | Registrera och bedöm Rovbase som separat källa | P2 | Blockerad | Rättighetsbesked och validerad datakvalitet före operativ källa/produktflöde. |
| PM-014 | Utvärdera SCA/Sveaskog-källspår | P3 | Öppen | Källåtkomst, fullständighet och rättigheter; ingen automatisk insamling före beslut. |
| PM-015 | Slutför Skogskoll produktionsberedskap för auth, RLS, PostGIS och ingestion | P2 | Planerad | Verifiera befintlig kod/CI och separat testprojekt; ingen produktionsaktivering ännu. |
| PM-016 | Implementera bevakningshistorik och aviseringar efter verifierad baslinje | P2 | Blockerad | Kräver PM-015, källgodkännande, användarsamtycke och tyst första baslinje. |
| PM-022 | Etablera Skogskolls snapshotbaserade dag-för-dag-flöde | P1 | Adapter, metadata-provider, workerintegration och snapshotregister mergade; isolerad Supabase-verifiering återstår | PR #531/#535 etablerade adapter och jämförbarhetskontrakt; PR #537 lade till ArcGIS-metadata från faktisk workerkonfiguration; PR #538 kopplade metadata till worker/store och införde migration 005 med `snapshot_envelopes`, immutabilitetsgrindar, idempotent registrering och återförsök. CI passerade med 85/85 UI-tester, begränsad source probe (300/300 unika ID:n) och migration/SQL-smoketest i disponibel PostgreSQL/PostGIS. Nästa steg: verifiera migration/RPC i separat Supabase-testmiljö och därefter live read-only metadatahämtning. Ingen produktionsmigration, kundfeed eller avisering utan separat godkännande. |

## Kända externa GitHub-issues att synka

- [#363 Viltdata snapshot-pilot](https://github.com/dahlinrobert-lgtm/Skog/issues/363)
- [#177 SCA inkrementell geometri/metadata](https://github.com/dahlinrobert-lgtm/Skog/issues/177)
- [#173 SCA överlapp/inneslutning](https://github.com/dahlinrobert-lgtm/Skog/issues/173)
- [#171 SCA kandidatgrupper/QA](https://github.com/dahlinrobert-lgtm/Skog/issues/171)
- [#170 SCA regression/tomma grupper](https://github.com/dahlinrobert-lgtm/Skog/issues/170)
- [#132 Skogsdatalabbet nationell täckningsprobe](https://github.com/dahlinrobert-lgtm/Skog/issues/132)
- [#119 Skogsindustriernas Skyddad skog](https://github.com/dahlinrobert-lgtm/Skog/issues/119)
- [#110 Sveaskog geodata](https://github.com/dahlinrobert-lgtm/Skog/issues/110)

## Backloggskrav

Varje ny uppgift ska innehålla:
- konkret mål och motivering,
- evidenslänk (issue, kod, workflow-run, dokument eller beslut),
- status och senaste verifieringsdatum,
- prioritet och uppskattad insats,
- beroenden/blockerare,
- acceptanskriterier,
- nästa konkreta steg,
- rättighets-/dataskyddsbedömning där relevant.

Avsluta inte en uppgift enbart för att en PR mergats. Kontrollera acceptanskriterier och faktisk drift/verifiering.


| PM-017 | Separat skrividentitet för privat historikrepo | P1 | Ej påbörjad / spärrad | Först efter ruleset, backup/restore och syntetiska negativa tester: utforma separat GitHub App installerad endast på `skogskoll-project-manager-history`, minsta Contents read/write + Metadata read. Ingen App/secret eller livepersistens före separat godkännande. |

- [ ] Kör och verifiera PR-CI för syntetiskt Git-append-test i feature/project-manager-v2b-synthetic-git-append. Testet ska visa isolerad lokal historikbranch, oförändrad main, exakt filinnehåll, idempotens och konflikt utan overwrite. Detta ersätter inte GitHub ruleset-/tokenverifiering.

| PM-018 | Verifiera GitHub-skrivisolering för privat historikrepo | P1 | Delvis verifierad – konfiguration klar | Ruleset `Protect history main` ID 27761134 är active, target exakt `refs/heads/main`, deletion/non_fast_forward blockerade, tom bypass-lista och current_user_can_bypass=never. Negativa operationstester återstår; därefter backup/restore och syntetiska tester. Ingen App, secret eller persistens. |

| PM-019 | Konfigurera och verifiera ruleset för privat historikrepo | P1 | Konfiguration verifierad | Ruleset ID 27761134: active, exakt `refs/heads/main`, deletion och non_fast_forward, ingen bypass. Klassisk branch protection endpoint ger 403; negativtester av faktisk push/deletion saknas. |

| PM-020 | Separat privat Git-repository för projektledarhistorik | P1 | Klart – bootstrap verifierad | `skogskoll-project-manager-history` är skapat och verifierat privat, default branch `main`; bootstrapdokumentation finns. Nästa: extern backup/restore och syntetiska negativa tester; ruleset verifierat (ID 27761134). Ingen App/secret/persistens. |


## PM-021 – Renodla Skogskoll kundwebb

| Fält | Värde |
|---|---|
| Prioritet | P1 |
| Status | Arkitekturgranskning dokumenterad; första UI-steget ej påbörjat |
| Mål | Skogskoll blir enda kundprodukt med separat navigation, gemensamt designsystem och tydlig gräns mot Skogs interna vyer |
| Evidens | [SKOGSKOLL_WEB_ARCHITECTURE.md](SKOGSKOLL_WEB_ARCHITECTURE.md) |
| Beroenden | Behåll befintliga domän-/worker-moduler och databasbeslut; verifiera publiceringssökvägar före flytt |
| Acceptanskriterier | Kundnavigationen länkar inte till interna Skog-sidor; relativa länkar fungerar; testläge förblir tydligt; befintliga Skog-sidor och tester påverkas inte |
| Nästa steg | Bygg UI i små, reversibla vertikala iterationer: app-shell/navigation först, därefter flöde/kort, karta och historik. Testa varje steg med syntetiska data, länk-/sökvägstester, responsivitet och manuell UX-granskning. UI ska vara frikopplat från worker/DB via kontrakt och klientgräns. |
| Rättighets-/driftgrind | Ingen källa eller datatyp blir kundsynlig utan verifierat godkännande; ingen auth, ingestion eller avisering aktiveras i UI-steget |


## PM-023 – Skogsstyrelsens ärendebaserade förändringskontroll

| Fält | Värde |
|---|---|
| Prioritet | P1 |
| Status | Read-only nationell feature-batchdiagnostik verifierad med 400/400 objekt i två identiska pass; fullständig nationell snapshot/historik återstår. |
| Mål | Fånga nya/ändrade ärenden löpande och kontrollera historikens fullständighet med periodiska snapshots för planerade avverkningar, Samråd och utförda avverkningar |
| Evidens | [SKOGSSTYRELSEN_CASE_CHANGE_MONITORING.md](SKOGSSTYRELSEN_CASE_CHANGE_MONITORING.md); workflow [skogsstyrelsen-monthly-source-audit.yml](../.github/workflows/skogsstyrelsen-monthly-source-audit.yml) |
| Scope | Gräsmyr pilotområde, 10 km radie. Planerade avverkningsanmälningar är endast bounded probe i första versionen. |
| Acceptanskriterier | Månatligt workflow lyckas; Samråd tre lager hämtas komplett; utförda avverkningar arkiveras med scope-hash; probe för planerade anmälningar sparas; fel/partial ger ingen giltig kontrollpunkt eller borttagningsslutsats |
| Beroenden | ArcGIS metadata/edit tracking-verifiering; full paginerad planned-harvest snapshot; jämförbara månadssnapshots |
| Nästa steg | Utforma en kontrollerad fullständig nationell feature-hämtning via befintlig `returnIdsOnly` + POST `objectIds`-batchmetod. Lägg till full ID-/feature-avstämning, batch- och retryspårning, count/ID-inventering före/efter och fail-closed vid transfer-limit eller källdrift. Kör därefter två kompletta jämförbara snapshots. Live stickprovet från 2026-11-28 är evidens för bounded sample, inte fullscan. |
| Rättigheter/drift | Endast teknisk pilotkontroll; ingen kundvisning eller kundavisering aktiveras |

## PM-023 uppföljning – publiceringsflöde behöver korrigeras

Första manuella månadskörningen verifierade insamlingarna men publicering misslyckades eftersom workflowet försökte pusha direkt till skyddad main. Korrigering på separat branch ska skapa en granskningsbar data-PR via peter-evans/create-pull-request. Status för PM-023 är därför: **insamling verifierad i första pilotkörning; beständig publicering inväntar korrigering och ny körning**.


## PM-023 – status efter publiceringskorrigering

PR #489 är mergad. PR-check run #5 passerade teststeget, men källinsamling och snapshot-PR skapades inte i denna körning eftersom de är avsiktligt avstängda vid `pull_request`. PM-023 är därför fortfarande **delvis verifierad**. Nästa acceptanssteg är en manuell `workflow_dispatch` från main och verifiering av att snapshot-PR skapas och kan granskas.


### PM-023 – uppdaterad verifieringsstatus 2026-11-22

Run #6 (workflow_dispatch) lyckades och skapade data-PR #491. Den PR-baserade publiceringsvägen är därmed driftverifierad. Snapshotdata väntar fortfarande på manuell granskning/merge. Samråd och utförda avverkningar har samlats in inom Gräsmyr 10 km-piloten. Planerade avverkningsanmälningar är fortsatt endast en 300-radersprobe av cirka 132 594 poster, inte en fullständig snapshot. PM-023 är **delvis verifierad** tills data-PR:n granskats och planerade anmälningar fått en fullständig, auditerbar insamlingslösning.


### PM-023 – slutstatus efter första snapshot-merge (2026-11-22)

Run #6 lyckades och skapade snapshot-PR #491, som därefter mergades till `main`. Dokumentations-PR #492 är också mergad. Därmed är första pilotens insamling och PR-baserade publiceringskedja verifierade. PM-023 är fortfarande delvis klar: planerade avverkningsanmälningar täcks endast av 300-radersprobe av cirka 132 594 poster; fullständig paginerad insamling, edit tracking och jämförbarhet mellan flera månadssnapshots återstår.


## PM-024 – Återställ säker PR-publicering för Samråd och Life2Taiga (2026-11-22)

**Status: teknisk publiceringskedja verifierad efter merge; schemalagd drift och data-PR-granskning återstår.**

- Samråd-fix #494 och Life2Taiga-fix #495 är mergade till `main`.
- Efterföljande push-utlösta körningar lyckades hela vägen och skapade data-PR #496 respektive #497.
- Båda data-PR:erna är öppna och kräver manuell granskning; ingen automatisk merge.
- Nästa acceptanssteg: granska data/manifest/täckning i #496 och #497, och verifiera därefter att nästa cron-körning för respektive workflow också skapar eller uppdaterar PR utan direktpush till `main`.
- Teknisk insamling innebär inte att datan är godkänd för kundvisning.


### PM-024 – uppdatering efter data-PR-merge (2026-11-22)

Samråd snapshot-PR #496 och Life2Taiga data-PR #497 är nu båda mergade till `main`. Deras merge commits är `f442d6a24832a347319bd7c70fa08e331b2a0674` respektive `467322df3f1c591717e58b0f650717471d2b80cc`.

**Återstående acceptanssteg:** verifiera en faktisk schemalagd körning efter ändringarna för vardera workflow och kontrollera att respektive automation skapar/uppdaterar en granskningsbar PR. Ingen automatisk merge. Ingen kundvisningsrätt följer av publiceringen.


### PM-024 – slutstatus för dokumentations- och data-PR:er (2026-11-22)

PR #498 är mergad (merge commit `21cfa30af358588eb6889d27f78b4e8bffc1fa9a`) och kund-UI-test efter merge passerade. Data-PR #496 (Samråd) och #497 (Life2Taiga) är också mergade. Återstående acceptanspunkt är faktisk schemalagd körning efter workflowfixarna #494/#495; push-utlösta körningar räcker inte som cron-verifiering. Därefter fortsätter fullständig paginering för planerade avverkningsanmälningar.


## PM-025 – Styr Skog/Skogskoll mot sammanhållen kundprodukt

| Fält | Värde |
|---|---|
| Prioritet | P1 |
| Status | Planen samordnad i dokumentation; implementation och acceptans sker stegvis |
| Mål | Säkerställa att dataplattformens arbete leder till en driftsäker, rättighetsklar och användbar Skogskoll-tjänst |
| Slutmål | Privat skogsägare kan registrera fastighet/bevakningsområde, få kvalitetssäkrade och geografiskt matchade skogshändelser, följa spårbar historik och välja aviseringar |
| Evidens | `PROJECT_ROADMAP.md`, `PROJECT_STATUS.md`, `SKOGSKOLL_DATA_OVERVIEW.md`, `skogskoll/README.md`, `skogskoll/INGESTION.md` |
| Nästa steg | Prioritera fyra huvudspår: (1) kärnbevakning, (2) gemensamt snapshot-/historikflöde, (3) liveverifiering av auth/RLS/PostGIS/ingestion i testmiljö, (4) källspecifika rättighetsbesked |
| Acceptanskriterier | End-to-end-flöde verifierat från källinsamling till kundens historik; fullständighets- och rättighetsgrindar passerar; ingen historisk baslinje aviseringas; partial kan inte skapa borttagning; aviseringar kräver opt-in; drift och återställning är testade |
| Säkerhetsgrind | Ingen kundvisning, fastighetskoppling eller avisering aktiveras innan rättigheter och tekniska kontroller är uttryckligen verifierade |

PM-025 är en styrningspost, inte ett påstående om att produkten är färdig. Datakällor som inte bidrar till prioriterade kundflöden ska inte automatiskt tränga undan blockerande kärnarbete.

## PM-026 – Nationell insamling per relevant datakälla

| Fält | Värde |
|---|---|
| Prioritet | P1 – övergripande programkrav |
| Status | Mål fastställt; källvisa nationella acceptansbevis återstår |
| Mål | Etablera verifierad nationell insamling för varje relevant datakälla och separat produkt/lager, där källans täckning, tekniska villkor och rättigheter medger det |
| Evidens | PROJECT_ROADMAP.md; SKOGSKOLL_DATA_OVERVIEW.md; Gräsmyr fullscan run #8 och arkiv-PR #524 |
| Omfattning | Samtliga relevanta källor i data-platform/config/sources.yml, prioriterade efter kundnytta, kvalitet, teknisk möjlighet, kostnad och rättigheter. Ingen automatisk utvidgning till kundproduktens scope. |
| Acceptanskriterier | Dokumenterad nationell omfattning per källa/lager; verifierad fullständig uttagsmetod; stabila ID:n och count reconciliation; snapshots/manifest/checksummor; fail-closed hantering; minst två kompletta jämförbara observationer; återkommande drift och restore; separat rättighetsbedömning. |
| Nästa steg | Slutför observation 2 för Skogsstyrelsens avverkningsanmälningar i Gräsmyr; utforma därefter nationell uttagsarkitektur. Fortsätt Samråd med separat täckningsbevis för punkt, linje och polygon. |
| Stoppregler | Regional pilot är inte nationell täckning. Katalogpost, karta, probe eller delmängd räknas inte som fullständig insamling. Partial/failed får aldrig skapa borttagning eller ersätta komplett snapshot. Ingen kundvisning/kommersiell användning utan källspecifikt stöd. |

### PM-022 uppdatering 2026-11-23

PR #531 och #532 är mergade och adaptern mappar befintliga `poll_runs` + `scan_sessions` till snapshot-envelope. PR #535 är också mergad (merge commit `429c15a000bdbe22f80275b2e55c042c82b30400`); CI `Skogskoll customer UI tests` passerade för head `cf5e8286b1cf57f78c812f94cf16bd83bfa6ef9f`. Adaptern kräver nu uttrycklig metadata för produkt, endpoint, lager, query-definition, coverage, schema och identitetsversion och skapar en deterministisk `comparability_key`. Ändring i någon av dessa dimensioner skapar en separat jämförelsebas. Saknad metadata kan inte ge `complete`; `partial/failed` fail-closed och kundvisning är fortsatt `not_assessed`.

**Nästa steg:** verifiera den mergade worker-/snapshotregisterintegrationen i en disponibel Supabase-testmiljö och kontrollera därefter ArcGIS metadatahämtning read-only. Inga produktionsmigrationer, fulla nationella körningar, kundfeeds eller aviseringar ingår utan separat beslut.


## PM-028 – Etablera designagent för Skogskolls webb och app

| Fält | Värde |
|---|---|
| Prioritet | P1 – möjliggör kvalitetssäkrad iterativ produktutveckling |
| Status | Mandat och arbetssätt dokumenteras; agenten är ännu inte tekniskt automatiserad |
| Mål | Ge Skogskoll en kontinuerlig produktdesigner/UX-granskare som analyserar gränssnitt, föreslår förbättringar och granskar iterationer |
| Omfattning | Webb och mobil webb först; PWA/native app bedöms först när användarbehov motiverar det |
| Evidens | PROJECT_MANAGER_RULES.md avsnitt 4C; PM-021; SKOGSKOLL_WEB_ARCHITECTURE.md |
| Acceptanskriterier | Agentinstruktion med tydligt uppdrag, granskningsformat, mandatgränser, evidenskrav och tillgänglighets-/responsivitetsgrind; designförslag ska vara små, reversibla och kopplade till testbara användaruppgifter |
| Nästa steg | Använd designagentens instruktion vid nästa PM-021 UI-iteration; välj första konkreta vy/flöde och granska nuläget innan kodändring |
| Stoppregler | Agenten får inte själv merge:a, publicera eller ändra datakontrakt; heuristisk granskning får inte beskrivas som användartest; prototypdata ska vara tydligt märkt |


### PM-022 implementation update 2026-11-22 – ArcGIS metadata provider

På branchen `feat/skogskoll-arcgis-snapshot-metadata` utökas befintlig `createArcGisSource` med en read-only `getSnapshotMetadata()`. Den hämtar lagerdefinitionen via samma ArcGIS-endpoint som källadaptern använder och bygger:
- produkt-ID från explicit worker-konfiguration,
- endpoint och lagernummer från den konfigurerade URL:en,
- query-definition från samma feature-parametrar som `getPage`, utan offset/sidlängd,
- coverage-identitet som uttryckligen betyder ofiltrerad lagerquery (inte nationell geografi),
- schema-version som SHA-256 av kanoniserade fält-/geometrimetadata,
- identitetsversion från ArcGIS OID-fältet och aktuell GeoJSON-ID-normalisering.

Källans metadata cachelagras per adapterinstans. Saknat fältschema, geometri-typ, OID-fält eller explicit lagernummer stoppar metadataframtagningen. Kundvisning är fortsatt `not_assessed`. Funktionen är ännu inte kopplad till snapshot-envelope eller persistens; inga migrationer eller livekörningar har gjorts. PR #537:s customer UI-test passerade 78/78 tester (run 45078075239). Read-only source-probe passerade (run 45078075046): 300/300 unika ID:n, noll dubbletter/saknade ID:n, men avsiktligt inte komplett. Liveanrop av den nya metadatafunktionen och fullständig scan återstår.

### PM-022 implementation update 2026-11-23 – worker integration and snapshot registry

PR #537 är mergad (merge commit 8ad923d9d4f5b2ef3b4e995c0b9aa15035e8256a). Integrationsarbetet fortsätter i PR på branchen feat/skogskoll-worker-snapshot-envelope-integration.

- Worker hämtar och fail-closed-validerar metadata före scan-start.
- Samma metadata sparas i run- och scan-sessionens diagnostics. Återupptagning kräver identisk kanoniserad metadata; metadata-/schema-/querydrift får inte blandas in i en befintlig scan.
- Ny migration 005 inför worker-only snapshot_envelopes med unik scan-session och oföränderlig envelope. Registrerings-RPC kontrollerar terminala statusar, kopplade run-/scan-ID:n, metadataöverensstämmelse och att complete endast kan registreras för fullständigt avslutad scan.
- Store mappar terminala poster genom befintlig snapshot-envelope-adapter och registrerar dem idempotent. Migrationen markerar registreringstidpunkt och en pending-RPC gör att oregistrerade terminala sessioner kan återförsökas vid nästa workerstart utan att skriva om en befintlig envelope.
- CI-utökning applicerar migration 005 och SQL-smoketestet täcker registrering. Inga live DB-/ArcGIS-anrop, produktionsmigrationer, alerts eller kundvisning ingår.

**Status efter merge:** PR #538 mergad i `main` med commit `38f2474ff75fc5d34dc491da059178c266590b58`. Slutliga PR-checkar passerade på kodhead `72c02f9`: UI 85/85, begränsad source probe 300/300 unika ID:n och database tests med migration 005 + PostGIS/SQL-smoketest. Ingen live Supabase eller live ArcGIS metadatahämtning ingick. Källstatus och rättighetsgrindar är oförändrade. Nästa steg är separat verifiering i disponibel Supabase-testmiljö.


### PM-015 uppdatering 2026-11-23 – Supabase-test och behörighetsmigration

Användaren har skapat den separata Supabase-testinstansen `skogskoll-test` (West EU/Ireland, Free/Nano) och rapporterat installation av grundschema samt migrationerna 002–005. I testinstansen visade read-only kontroll att sju tabeller och åtta RPC-funktioner finns och att RLS är aktiverat på de sju tabellerna. Användaren visade lyckade resultat för PostGIS-matchningstestet och atomiskt ingestion/snapshot-smoketest. Behörighetsrevisionen visade dock att API-rollerna saknade direkta tabellprivilegier. Kodgranskning visade att workern behöver direkta REST-SELECT på `scan_sessions` och `poll_runs`.

PR #540 är mergad och migration 006 är installerad i `skogskoll-test`. PR #541 dokumenterade verifieringen och är också mergad. Användarens 27-raders tabellprivilegiekontroll bekräftade: authenticated får CRUD på egna `watch_areas`/`push_subscriptions` och SELECT på egna `alert_events`; service_role får endast SELECT på `scan_sessions`/`poll_runs`; övriga interna tabeller är direkt oåtkomliga. Åtta worker-RPC:er är EXECUTE-begränsade till service_role. CI och manuella SQL-smoketester är godkända. Ingen worker är ännu ansluten; ingen produktionskoppling, kundfeed eller avisering är aktiverad.

**Nästa steg:** etablera en explicit manuell worker smoke-test-väg mot `skogskoll-test`, utan schedule. Den ska först verifiera live ArcGIS metadata read-only och därefter endast köra en uttryckligt avgränsad teknisk testbatch när testhemligheter är konfigurerade. Bekräfta att befintlig `run-scan.mjs` och adapter återanvänds; inga parallella ingestionimplementationer. Secrets ska vara worker-only och aldrig exponeras i logs eller frontend.


## PM-024 – Förbered publicering av Skogskoll som mobilapp

| Fält | Värde |
|---|---|
| Prioritet | P2 – efter stabilisering av kundwebb och produktionsförutsättningar |
| Status | Planerad – krav och arbetsmoment registrerade; teknisk inventering återstår |
| Evidens | [GitHub issue #573](https://github.com/dahlinrobert-lgtm/Skog/issues/573) |
| Mål | Förbereda en gemensam och förvaltningsbar mobilapp för Google Play och Apple App Store utan att skapa parallell backend eller kringgå befintliga rättighets-/säkerhetsgrindar |
| Omfattning | Ägarskap och utvecklarkonton; inventering av befintlig frontend; jämförelse PWA/Capacitor/React Native; butikarnas metadata-, integritets-, behörighets-, konto- och granskningskrav; testning; drift, signering, release och support |
| Kostnad | Preliminärt 25 USD engångsavgift för Google Play Console och 99 USD/år för Apple Developer Program. Beloppen är inte verifierade för beslut och ska kontrolleras mot officiella prisuppgifter, kontoform, moms och valutaväxling före registrering |
| Viktiga beroenden | PM-021 kundwebb; verifierad auth-/kontomodell; mobilanpassning; notifieringsdesign; beslutad juridisk utgivare |
| Acceptanskriterier | Aktuell kodbas inventerad; teknikval motiverat; kontoägare beslutad; aktuella butikskrav och avgifter verifierade; komplett checklista för integritet, behörigheter, kontoradering, granskaråtkomst, metadata, testning och drift; tids-/kostnadsestimat framtaget |
| Säkerhets-/rättighetsgrind | Ingen kontoregistrering/betalning före ägarbeslut. Ingen kundvisning, datakälleaktivering eller avisering som bieffekt. Källrättigheter bedöms fortsatt separat |
| Nästa steg | Read-only inventera befintlig frontend, mobilanpassning, autentisering, kartor och notifieringsflöden; jämför därefter tekniska alternativ och skapa butiksspecifik kravmatris |



#### PM-027 – beslut om arbetsordning efter källformatinventeringen (2026-11-24)

**Beslut:** formell kontraktsdesign skjuts upp. Det finns redan ett dokumenterat förslag till minsta rapportfält, men den befintliga projektledarens faktiska read model och publiceringsflöde behöver först prövas mot de två prioriterade källflödena. Att låsa ett nytt versionsstyrt kontrakt innan denna prövning riskerar att skapa abstraktioner eller fält som inte behövs.

**Verifierad befintlig förmåga i `skogskoll-project-manager-history`:**
- `scripts/collect_github.py` samlar repo-/issue-/PR-/workflowmetadata och läser Skogs publika `sources.yml` till `source_registry`.
- Källregistret innehåller identitet, kadens, geografi och registrerad operativ-/rättighetsstatus.
- `data/workflow_metadata.json` klassar workflow paths med geografi och rollout stage.
- `scripts/validate_inventory.py` validerar nuvarande inventory/read-model payload och `scripts/append_history.py` hanterar ett separat, syntetiskt append-only-format.
- Dashboarden visar källregisterstatus och de senaste 20 workflow-körningarna per repo. Den kopplar ännu inte verifierat ett enskilt `source_id`/lager till dess senaste kompletta källsnapshot.
- `docs/HISTORY_FORMAT.md` beskriver ett format för projektinventeringens historik; det är inte ett kontrakt för källornas egna snapshots.

**Nästa steg:** gör en avgränsad read-only genomförbarhetsprototyp i befintlig collector/read model för Skogsstyrelsens avverkningsanmälningar och Samråd. Använd faktiska befintliga manifest-/snapshotformat och explicit workflow-/scope-evidens. Börja med att visa vad som kan härledas utan att ändra insamlingsflöden, lagring eller publicering. Registrera saknade uppgifter som `unknown`/ej verifierade.

**Beslutspunkt efter prototypen:** avgör om befintliga payloadfält och metadata kan utökas minimalt eller om ett separat versionsstyrt kontrakt verkligen behövs. Formellt kontrakt får tas fram först när prototypen visar konkret behov och fältens semantik är verifierad.

**Skyddsräcken:** ingen parallell collector eller historikmodell; ingen kopiering av källdata till projektledararkivet; latest attempt hålls skild från latest complete snapshot; partial/failed får aldrig ersätta komplett status; rättigheter hålls separata; ingen kundfeed, kundwrite, alert eller ändrad Azure-publicering.



## PM-029 – Aktualisera projektledaren löpande med verifierade snapshots

| Fält | Värde |
|---|---|
| Prioritet | P1 – operativ överblick och snabb upptäckt av avvikelser |
| Status | 2026-12-17: #101 manuell inventory och automatiska publisher #91 verifierade inklusive immutable payload/manifest och latest read-back. Schemalagda #98/#99/#100 collect skipped trots success. PM-PR #134 mergad 17:29 UTC, [main CI #315](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/50114280895) 145/145 OK. Tre separata schema-slot-triggers på main. Ingen ny schemalagd inventory efter merge synlig vid kontroll; liveverifiering återstår. |
| Mål | Hålla den privata projektledarsidan aktuell med senaste kompletta GitHub-inventering utan att blanda ihop webbläsaruppdatering med faktisk källinsamling |
| Beslutat schema | Europe/Stockholm: insamling var 5:e minut vardagar 16.00–01.00 och helger 10.00–01.00; övrig tid en gång per timme. Webbläsaren kontrollerar efter ny snapshot varje minut under de aktiva tiderna och en gång per timme övrig tid |
| Arkitektur | Återanvänd befintlig read-only collector, validator, separata OIDC-publisheridentitet och privata Azure Blob-container. Ingen ny parallell collector eller publik projektdata |
| Acceptanskriterier | Tidsgrind testad över vardag/helg och midnatt; komplett inventory krävs före publicering; run-scoped snapshots och manifest bevaras; latest-pointer uppdateras först efter verifierad publicering; browser läser endast senaste pekare/snapshot efter Entra-autentisering; fel behåller senaste kompletta snapshot och visas tydligt |
| Säkerhetsgrind | Ingen containerlistning från webbläsaren; ingen anonym blobåtkomst; ingen ändring av befintliga Azure-identiteters scope; ingen partial/failed publicering; inga källfeaturedata eller kunddata i projektledarens inventory |
| Nästa steg | Följ minst tim- och aktivfönsterkörningar med verklig collection/artifact/publicering och alert-jobbets separata avgränsning, inklusive försenade triggers när de inträffar. Följ observationer över dygn; GitHub kan försena/tappa events, ingen SLA eller exakt en gång per klocktimme. Därefter verifiera autentiserad Pages-polling och freshness/stale-visning. |
| Övrigt | GitHub Actions schematriggers kan försenas eller tappas. Övervaka faktisk körning och freshness; schemat är önskad kadens, inte en SLA |




**PM-029 statusuppdatering 2026-11-24:** Schemaläggningsgrinden är implementerad i privata projektledarrepot genom PR #66 (merge commit `1317798385eff9a9eafd3998b1d27b36a77fb75a`). Main-CI run #117 passerade Python-tester och JS-syntaxkontroll. Grinden kör collector var femte minut i de beslutade aktiva fönstren och timvis övrig tid; issue-write hålls separat och timvis/opt-in. Detta är kod-/CI-verifiering, inte ännu bevis på återkommande schedule-drift. Azure latest-publicering och webbläsarpolling är fortfarande ej implementerade.

## PM-030 – Härda lokal lagringsinventering mot partiella körningar

| Fält | Värde |
|---|---|
| Prioritet | P1 – dataskydd, tillförlitlig lagringsöverblick och förebyggande av falska bortfall |
| Status | Kod och tester mergade/CI-verifierade; lokal driftsättning och schemalagd liveverifiering återstår |
| Evidens | [GitHub issue #597](https://github.com/dahlinrobert-lgtm/Skog/issues/597), [PR #600](https://github.com/dahlinrobert-lgtm/Skog/pull/600), [PR #603](https://github.com/dahlinrobert-lgtm/Skog/pull/603), [PR #604](https://github.com/dahlinrobert-lgtm/Skog/pull/604), `docs/STORAGE_INVENTORY.md` |
| Mål | Behålla befintlig daglig lokalinventering men göra status och förändringsjämförelse fail-closed samt minimera känsliga lokala sökvägar i rapporterna |
| Verifierat nuläge | Windows-aktivitet är tidigare verifierad som daglig 21:00 med standardrötter och `-IncludeRemovableDrives`; `-HashFiles` är avstängt. Senaste lokalt kontrollerade körning i inventeringen var 2026-11-23, resultatkod 0. |
| Implementerat | Schema 2.1; status per rot; felräkning; diff endast mellan kompletta jämförbara inventeringar med identiskt root-ID-set; ACL-test för nekad underkatalog; pseudonymiserade root-ID:n och relativa filsökvägar; inget datornamn eller absoluta sökvägar i rapporterna |
| Acceptanskriterier | Explicit `complete/partial/failed` per rot; enumereringsfel räknas; `missing` endast vid kompletta jämförbara root-set; scope-avvikelse redovisas separat; rapporten visar coverage/error counts; personuppgifter/sökvägar minimeras; tester täcker partiell åtkomst, saknad/ändrad rot, baseline och komplett jämförelse |
| Arkitektur | Återanvänd befintligt PowerShell-skript och befintlig Task Scheduler-aktivitet. Ingen parallell inventerare eller ny schemaläggning. |
| Nästa steg | Säkerhetskopiera lokalt skript och den faktiska rapportmappen; uppdatera lokal arbetskopia från main; kör manuellt en gång och granska schema 2.1, rotstatus, felantal och baselineutfall. Verifiera därefter en senare schemalagd körning utan att ändra Task Scheduler. |
| Säkerhetsgrind | Ingen radering/flytt av lokala filer, ingen publicering av rå inventeringsrapport, ingen aktivering av SHA-256 eller ändring av Task Scheduler utan separat godkännande. `root_id` är pseudonymisering och relativa sökvägar/filnamn finns kvar; rapporter hålls lokalt. |

**Projektledarwebb:** Skog är aktivt i projektledarens repo-register. Issue #597 stängdes vid merge. Dashboardens livevisning av denna stängda issue/implementation är inte verifierad.

**Statusuppdatering 2026-11-24:** PR #600 (fail-closed schema 2.0), PR #603 (ACL-regressionstest) och PR #604 (schema 2.1/path minimization) är mergade. PR #604:s merge commit är `a08163a8bee42848ed27d76c381103105fed9d7d`. Main workflow [Validate storage inventory scripts #45491349781](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/45491349781) har genomfört Windows PowerShell 5.1-parsning och regressionstester med success på jobbet; slutlig workflowkonklusion kontrolleras separat.

**Lokal driftsättning återstår:** användaren har ännu inte bekräftat säkerhetskopiering av lokalt skript och faktisk rapportkatalog. Fastställ rapportkatalogens verkliga sökväg innan backup. Task Scheduler ska lämnas oförändrad (dagligen 21:00, removable drives inkluderade) och `-HashFiles` fortsatt avstängt. Första schema 2.1-körningen ska vara tyst baseline eftersom äldre schema 2.0 inte jämförs.


## PM-031 – Verifiera ackumulerad Samråd-historik i event bundle

| Fält | Värde |
|---|---|
| Prioritet | P1 – historikens integritet och spårbarhet |
| Status | Öppen – read-only inventering krävs före eventuell kodändring |
| Evidens | [GitHub issue #639](https://github.com/dahlinrobert-lgtm/Skog/issues/639), [PR #612](https://github.com/dahlinrobert-lgtm/Skog/pull/612), [PR #623](https://github.com/dahlinrobert-lgtm/Skog/pull/623) |
| Mål | Säkerställa att den härledda Samråd-event-bundlen bevarar alla historiskt kompletta observationer som styrks av de oförändrade daterade snapshotsen |
| Verifierat nuläge | Byggaren läser `data/samrad_snapshots/samrad_*.json.gz` och använder `samrad_snapshot_is_complete()`. 27 daterade snapshotfiler finns på Skog main; aktuell bundle har tre Samråd source runs och 21 Samråd-händelser. Två tidigare observerade linjeobjekt saknas i bundle. Orsaken är ännu inte fastställd och kan bero på att äldre snapshots inte uppfyller nuvarande fullständighetsgrind. |
| Acceptanskriterier | Alla arkivfiler klassificerade med eligibility och orsak; äldre format inkluderas endast när fullständighet kan styrkas; partial/unknown/oläsbara filer ger aldrig frånvaroevidens; äldre observationer bevaras; bundle kan reproduceras från råarkivet; tester för äldre format, partial, dubbletter och senare frånvaro |
| Arkitektur | Utöka befintlig `scripts/build_harvest_event_bundle.py` och event-bundle-kontrakt. Ingen parallell historikmodell eller nytt insamlingsflöde. |
| Nästa steg | Read-only inventera samtliga 27 arkiverade snapshots mot nuvarande fullständighetsfunktion och jämför stabila objekt-/ärendeidentiteter med event bundle. Dokumentera vilka filer som exkluderas och varför innan kodändring. |
| Säkerhets-/rättighetsgrind | Bevara råsnapshotar och provenance. Ingen kommersiell rätt, kundvisning eller avisering följer av teknisk historik. |



#### PM-027 – Länsstyrelsens diarier får kuraterad driftprofil – 2026-11-27

[PM-PR #105](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/105) är mergad i projektledarrepos commit [327a04a](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/commit/327a04a1d9fc945f254b71777e5b3055a76fb76a). Profilen för `lansstyrelsen.public_diary` skiljer nu mellan den manuellt startade månadssnapshoten och den dagliga webbläsarsökningen. CI passerade: [Project manager tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46072821790) och [Synthetic append-only tests](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46072821619).

Profilen registrerar 36 kompletta manifestintervall och 36 snapshotfiler, 30 unika län/fras/period-grupper och två län. Detta är avgränsade sökintervall, inte nationell eller fullständig diarietäckning. Månadskörning #16 är en verifierad komplett baslinje för sex Norrbottenintervall i kategori B/oktober 2026. Daglig sökning #143 passerade sökning, persistence-validering och audit men publiceringssteget avvisades av GH013 eftersom workflowen försökte direktpush till skyddad main. Diagnostik #22 verifierade en femsidig sökning med 250/250 poster men sparade inga snapshots.

Profilen är pilot-only, `risk_assessed=false`, utan uppskalningsgodkännande. Leverantörsgränser och generell retry/backoff är okända. Senaste kompletta arkiv ska bevaras; misslyckade eller begränsade sökningar får inte tolkas som borttagningar. Rättigheter för metadata, handlingar, bilagor, lagring, kommersiell användning och kundvisning är fortsatt separata.

**Nästa steg:** verifiera att nästa read-only inventory läser in den sjunde profilen och håller daily run #143 som failed latest attempt skild från senaste kompletta manifestobservation. Åtgärda därefter direktpush/publiceringsproblemet i diariets dagliga workflow separat genom PR-baserad publicering; ingen insamlings- eller historikmodell ska bytas.


#### PM-027 – Länsstyrelsens diarieworkflows övergår till PR-publicering – 2026-11-27

[Skog PR #709](https://github.com/dahlinrobert-lgtm/Skog/pull/709) är mergad i commit [0fa8491](https://github.com/dahlinrobert-lgtm/Skog/commit/0fa8491ac402635c38e8efaf8c5e7c2df5baf030). Både den dagliga diariekörningen och den manuella månadssnapshoten använder nu `peter-evans/create-pull-request@v7` i stället för direktpush till skyddad `main`.

Flödena delar concurrency group `lansstyrelsen-diary-archive` och PR-branch `automation/lansstyrelsen-diary-history`, eftersom båda skriver till samma källägda append-only-arkiv. Den dagliga workflowen bygger om state/events mot senaste `main`, auditerar resultatet och skapar/uppdaterar därefter data-PR. Månadskörningen lägger till immutable snapshots och manifestrader i samma PR. PR-validering kör tester men hoppar över webbläsarinsamling, persistence och publicering.

CI för merge-PR: [daglig diarievalidering #147](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226420), [månadssnapshotvalidering #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226402) och [diariehistorikaudit #81](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073226313) passerade. Ett initialt CI-fel visade att Playwright-Pythonpaketet behövs även vid PR-tester; paketinstallation körs nu i båda workflows medan Chromium-installation och webbläsarkörning är avstängda för PR-validering.

**Post-merge utfall:** [daglig workflow #148](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073390751) passerade tester och history audit men misslyckades under källinsamling: 37 av 38 queryintervall lyckades; Västra Götaland / `vattenverksamhet` fick HTTP 500 vid `Page$6` efter 240 extraherade rader. Persistence och PR-skapande hoppades över; ingen data-PR skapades och arkivet ändrades inte. PR-publiceringen är CI-validerad men inte liveverifierad med en komplett data-PR.

Källinsamling, sökfraser, paginerings-/avstämningsregler, snapshotformat och rättighetsbedömning ändras inte. `SKOGSKOLL_SOURCE_STATUS.md` bedöms inte behöva ändras.


#### PM-027 – Länsstyrelsens högvolymspaginering verifierad – 2026-11-27

[PM-PR #106](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/106) är mergad i projektledarrepos commit [9aa4e59](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/commit/9aa4e59a9bf01573cb1f91ca292722829a3edd95). Den uppdaterade profilen innehåller två nya diagnostics-only observationer, utan att ändra den arkiverade täckningen:

- [Run #24](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073035588): Skåne/Halland/Västra Götaland, `vattenverksamhet`, 14/11/46 poster, en sida per intervall.
- [Run #25](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46073391186): Norrbotten/Västerbotten/Jämtland, testfras `an`, 848/874/820 poster på 17/18/17 sidor. Pagerfönster och ellipsnavigering genom `Page$6`, `Page$11`, `Page$16` fungerade; alla sidbyten bekräftades och inga duplicerade ID:n hittades.

Båda körningarna var diagnostics-only, utan persistence. De 36 kompletta manifestintervallen och 36 snapshotfilerna är oförändrade. Ingen utökad arkivgeografi eller kund-/kommersiell rätt följer av diagnostiken. `risk_assessed=false` kvarstår.

**Nästa steg:** verifiera run #148 och dess eventuella data-PR; därefter körs/avvaktas nästa read-only inventory för att bekräfta att sju manuellt kuraterade profiler läses in. Inventory #45 föregår PM-PR #105/#106.


### PM-023 – read-only ArcGIS-diagnostik och nästa pagineringstest (2026-11-28)

PR [#772](https://github.com/dahlinrobert-lgtm/Skog/pull/772) och dokumentations-PR [#773](https://github.com/dahlinrobert-lgtm/Skog/pull/773) är mergade. Livekörning [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46197560336) avslutades `success`; fem enhetstester passerade. Rapport-artifacten visar 133 471 i count före/efter, 133 471 unika OBJECTID, 0 dubbletter och 0 saknade/tomma ID:n. Sorterad ID-SHA-256: `61651379cb3449d6c2414c34c434c7998cf389d87766293e27c99b6b9a114442`.

Lagret annonserar `maxRecordCount=2000`, `supportsPagination=true` och `supportsOrderBy=true`; edit tracking, timeInfo och GlobalID saknas/null. Diagnostiken använde `returnIdsOnly=true` och hämtade inga feature-attribut eller geometrier. Den verifierar alltså inte faktisk feature-paginering, full snapshot eller ID-stabilitet mellan olika körningar. `Inkomdatum` är inte verifierat som ändringstid.

**Nästa steg:** separat begränsat read-only feature-pagineringstest med fast OBJECTID-sortering, test av sidgränser/luckor/överlapp/dubbletter, count före/efter och två identiska genomläsningar. Full featurehämtning och arkivering avvaktar. Partial/failed får aldrig ersätta senaste kompletta snapshot eller skapa frånvaroevidens. Rättigheter för historisk lagring, kommersiell användning, kundvisning och aviseringar bedöms separat.


### PM-023 – test av faktisk feature-batchhämtning (2026-11-28)

[PR #775](https://github.com/dahlinrobert-lgtm/Skog/pull/775) introducerar en manuell read-only diagnostik för befintlig `returnIdsOnly + objectIds POST-batch`-metod. Standardurvalet är 400 jämnt fördelade ID:n och hämtas två gånger med batchstorlek 100. Testet jämför fullständiga feature-payloads inklusive geometrier, kontrollerar exakt ID-täckning per batch och avstämmer nationell count/ID-inventering före och efter. PR-körning testar endast enhetstester; livefrågan körs manuellt och rapporteras som 30-dagars artifact.

Detta är inte offset-paginering och ska inte skapa en parallell insamlingsmetod. Befintlig nationell insamlare använder redan ID-batchning. **Status: implementation i PR, liveverifiering återstår.** Efter merge: kör workflowen manuellt och granska count, inventeringshashar, två feature-pass-hashar och samtliga kontrollflaggor. Ingen snapshot eller kund-/larmpublicering följer av diagnostiken.


### PM-023 – nationell feature-batchdiagnostik liveverifierad (2026-11-28)

[Workflow run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057) passerade med båda jobben success. Artifact [15284890340](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46198304057/artifacts/15284890340) visar count/ID-inventering 133 471 före och efter med identisk SHA-256, samt 400/400 unika objekt i vardera två feature-pass med identisk payload-SHA-256. Fyra POST-batcher per pass, batch size 100. Alla checks true. Ingen offset-paginering, snapshot, arkivskrivning eller kundlarm. Detta ersätter tidigare status om att diagnostiken endast förbereddes; det ändrar inte behovet av full nationell feature retrieval och två jämförbara kompletta snapshots.


#### PM-027 – read-model och dashboard verifierade i inventory #60 (2026-11-29)

Den manuella [inventory #60](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945) verifierade PM-027-adaptern efter merge av PR #121. Artifact [15307415664](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46253906945/artifacts/15307415664), SHA-256 `77c160888c51cb0fa9767d33d9de8530aea26824248b03668af12c44cffdabe1`, innehåller 53 källrader: 9 med adapterevidens och 44 utan. Freshness-fördelningen är 8 `fresh`, 10 `not_scheduled` och 35 `unknown`. Okända poster behåller null-antal och förklarande text.

Nationellt avverkningsmanifest visas som komplett och fresh med 133 392 features; Gräsmyr-piloten är separat. Samråd är komplett endast inom konfigurerat Gräsmyr 10 km-scope. Diariets query-interval-observation ger inte nationell freshness. 138 tester och dashboardens JS-syntaxkontroll passerade; 3/3 repositories samlades in. Alert-jobbet var skipped och inventoryn var read-only.

**Viktig driftkorrigering:** inventory #60 var `workflow_dispatch`, inte en schemalagd körning. PM-029-koden använder femminuters-trigger och lokal tidsgrind: vardagar 16:00–01:00, helger 10:00–01:00, samt timvis utanför dessa fönster. README och Operations Center i projektledarrepot har korrigerats från den tidigare felaktiga 07:17-beskrivningen. Schemalagd körning och autentiserad dashboardrendering återstår att liveverifiera.

**Nästa steg:** verifiera en schedule-triggad inventory med komplett artifact och fortsätt källspecifik adaptertäckning från 9/53. Behåll pilot/nationell separation, okända statusar och separata rättighetsgrindar.

#### PM-027/PM-029 – första schemalagda read-only inventory liveverifierad – 2026-11-29

[Projektledarrepots inventory #61](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46254612052) är den första verifierade schedule-triggade körningen efter inventory #60. Run avslutades completed/success på projektledarrepos main. Schedule-gate och collect-jobb passerade; 138 tester, JS-syntaxkontroll, read-only-tokenkontroll och Azure OIDC-login passerade. 3/3 repositories samlades in med success. Artifact [15307551361](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46254612052/artifacts/15307551361) har SHA-256 `31a46de2ae872e5275a8aa6b8c20a352cb64d67e0ae1a2b858c8c0044e99486e`.

Read model visar 53 source_id, 9 med adapterevidens och 44 utan; de 44 förblir unknown med null-antal. Source registry status är success. Projektregistret har separat toppnivåstatus seed; detta ska inte sammanblandas med källregistrets status. Tre projekt har success och 20 senaste workflow-runs vardera. Prioriterad backlogg lästes in med 10 poster; upprepade PM-ID:n flaggades.

Ingen källfeaturedata laddades ned och inga källrepon skrevs. Manifest-/Git-trädsmetadata lästes, men gzip-payloads eller deras hashvärden verifierades inte genom readback. Ingen slutsats om kommersiell rätt, kundvisning eller kundavisering följer av inventoryn.

**Nästa steg:** källspecifik adaptermappning från 9/53 med fortsatt unknown för övriga, samt separat liveverifiering av autentiserad dashboard-rendering och publiceringsväg. Fortsätt följa återkommande schedule-runs.


#### PM-027 – Life2Taiga-adapter mergad, liveverifiering återstår (2026-11-29)

Projektledarrepots [PR #126](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/126) är mergad i commit `53f523a5e689509563a57ffd44794eb18f5c2438`. Adaptern `lansstyrelsen.lifetaiga_actions` är därmed implementerad på projektledarrepots `main`. Både `unit-tests` och `synthetic-append-only` passerade.

Adaptern kontrollerar rapportens exakta källager, count reconciliation, förändringsräknare och förekomst av aktuell snapshotfil. Den exponerar bara ett projektlager och bevarar begränsningarna: inte nationell täckning, en post utan geometri, ingen payload-readback/hashverifiering och ingen slutsats om åtgärdernas faktiska genomförandestatus. Kommersiella rättigheter och kundvisning är separata och oförändrade.

**Status:** implementation mergad och CI-verifierad; ännu inte liveverifierad i read-only inventory. Den tidigare källrapporten på Skog `main` (observerad 2026-11-17) anger 339/339 objekt och en post utan geometri.

**Nästa steg:** granska nästa kompletta inventory-artifact från projektledarrepots `main`. Först när read model visar giltig Life2Taiga-evidens räknas adaptern som liveverifierad. Fortsätt hålla ej verifierade källor som `unknown`.


#### Källregisterdashboard – adapterstatus och Life2Taiga (2026-11-29)

Projektledarrepots [PR #128](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/pull/128) är mergad (commit `dbd8a85fffec64b7d0e974dd4944f6bdb0fc8af6`). Källregistervyn visar 53 registrerade källor, 16 med operativt `operations`-block och 37 utan, enligt Skog `sources.yml` (registerkontroll 2026-11-18). Adapterstatus visas separat från registerstatus.

Projektledarrepots `main` innehåller nu 10 källspecifika adapterimplementationer. Senaste verifierade inventory är fortfarande run #61, före Life2Taiga-adapterns merge, och innehåller därför endast 9 adapterposter. Life2Taiga räknas inte som liveverifierad förrän nästa kompletta inventory har bekräftat projektlagerrapporten och snapshotmetadata.

**Nästa steg:** granska nästa schemalagda inventory efter merge #126. Behåll status okänd vid saknad/inkonsistent evidens. Separera även fortsättningsvis registerstatus, implementation, snapshotfullständighet, aktualitet och kommersiella rättigheter/kundvisning.


### PM-033 – Nationell insamlingsmotor för Skogsstyrelsens avverkningsdata

| Fält | Värde |
|---|---|
| Prioritet | P1 – källfullständighet och tillförlitlig historik |
| Status | In progress – designfas; ingen nationell import aktiverad |
| Mål | Bygga verifierbar nationell insamling för planerade avverkningsanmälningar, utförda avverkningar och Samråd point/line/area |
| Issue | [#888 – PM-033](https://github.com/dahlinrobert-lgtm/Skog/issues/888) |
| Utgångsläge | Samråd och utförda avverkningar är Gräsmyr 10 km. Planned-harvest är en bounded probe om 3 × 100 poster och inte en komplett scan. Nationella brandområdesarkivet är en verifierad teknisk referens för ID-inventering, batchar, avstämning och PR-publicering. |
| Faser | 0: read-only källkontrakt/design. 1: fullständig planned-harvest scanner. 2: nationellt completed-harvest. 3: nationellt Samråd. 4: två kompletta jämförbara körningar, kapacitetsmätning och separat schemaläggningsbeslut. |
| Acceptanskriterier | Full nationell täckning verifierad per lager/partition; manifest med scope/schema-hash, status, antal och SHA-256; säkra återupptagbara checkpoints; ofullständiga körningar lämnar senaste kompletta snapshot orörd; tester för dubbletter, saknade/oväntade ID:n, transfer limits, avbrott och scopeändring. |
| Stoppregler | Frånvaro är aldrig bevis på borttagning, avbokning eller utförd avverkning. 300-radersproben kallas aldrig komplett. Ingen kundvisning eller kundavisering. Rättigheter bedöms separat per lager och ändamål. |
| Nästa steg | Read-only inventera planned-harvest ArcGIS metadata och querybeteende innan implementation av fullständig scanner. |

### PM-032 – AI Business & Growth: förbered framtida försäljning och marknadsföring

| Fält | Värde |
|---|---|
| Prioritet | P3 – långsiktig kommersiell förmåga; får inte tränga undan P0/P1 eller säkerhets-/rättighetsblockerare |
| Status | Planned – strategisk plan dokumenterad; ingen extern aktivitet eller agentimplementation aktiverad |
| Mål | Förbereda kontrollerad marknadsvalidering, försäljning, marknadsföring, kundrelationer och affärsanalys för Skogssikt |
| Omfattning | AI Business Manager, Sales Agent, Marketing Agent, Customer Success Agent och Business Analyst som logiska roller; inte krav på fem separata tekniska tjänster |
| Beroenden | Verifierad kundprodukt och kärnflöde; dokumenterade rättigheter för exakt kundvisning; entitlement-/åtkomstmodell; kundvillkor, integritet, support och kostnadsram |
| Acceptanskriterier | Segment och erbjudande validerade; mänskligt godkännande av extern kontakt/publicering/annonser/budget/pris; laglig och dataminimerad prospektering; mätetal och stoppkriterier beslutade; inga obestyrkta produktpåståenden |
| Nästa steg | Behåll som framtida plan. När M1–M5 och rättighetsgrindarna medger: genomför en avgränsad produkt-/marknadspositionering och kundintervjuguide innan CRM eller automatiserade kontaktflöden väljs. |
| Dokumentation | [AI Business & Growth Plan](AI_BUSINESS_GROWTH_PLAN.md) |

**Stoppregler:** Ingen prospektering, scraping, extern kontakt, publicering, annonsköp, CRM-integration, prissättning eller autonom kundkommunikation genomförs inom denna planeringsuppgift. Varje sådan aktivering kräver separat beslut, rättslig/teknisk granskning och mänskligt godkännande. Tillväxtspåret är sekundärt till projektets drift-, fullständighets-, säkerhets- och rättighetsprioriteringar.



### PM-023 – månadskontroll 2026-12-02 och publiceringsgrind

- Senaste manuella månadskörning är run #6 (2026-11-22, workflow_dispatch, success). Nästa schemalagda run #36 (2026-12-02 04:29:17 UTC) passerade alla steg och skapade data-PR #885.
- PR #885 bevarar tidigare arkivfiler: Samråd 29→30 och completed 772→773; inga tidigare snapshotfiler togs bort eller ändrades.
- Samråd i Gräsmyr 10 km: points 0, lines 9 inom cirkeln av 18 i envelope, areas 12 inom cirkeln av 14 i envelope; scope hash oförändrad.
- Completed-harvest: 1 631 objekt, jämförbar kontroll, 0 nya/0 saknade/0 geometriändrade. Den 479 byte stora deltafilen bygger på `completed_20261129T151747Z.geojson.gz`.
- Planned-harvest: 300 av 133 654 rapporterade poster (0,2245 %); `capped=true`, `complete_scan=false`. Artifactens coverage-fält räknade tidigare bara första sidan; [PR #887](https://github.com/dahlinrobert-lgtm/Skog/pull/887) korrigerar måttet. Full paginerad insamling återstår.
- **Blockerare före merge av PR #885:** månadskontrollens `add-paths` saknar `data/samrad_latest_manifest.json`. Main-manifestet pekar fortfarande på 2026-11-27-snapshoten. Korrigering och regressionstest finns i [PR #886](https://github.com/dahlinrobert-lgtm/Skog/pull/886). Efter att kodfixen granskats/mergats behöver månadskontrollen köras igen så att en PR med färskt manifest och matchande checksumma kan granskas. Mergning av #885 avvaktar detta.
- `baseline=false` för completed-lagret betyder att föregående latest fanns och jämförelse kunde göras; det är inte ett saknat baseline. Frånvaro tolkas aldrig som borttagning, avbokning eller utförd avverkning.
- Ingen kundvisning eller kundavisering aktiveras.
