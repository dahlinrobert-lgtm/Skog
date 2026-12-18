# PM-027 – Separat custody: resurs-, privilegie- och kostnadsmatris (2026-12-18)

**Status: offline design candidate, ej implementation/deployment. NO-GO för verklig sourcekontakt och produktionsauktoritet.** [#1706](https://github.com/dahlinrobert-lgtm/Skog/pull/1706) mergad `462cfaba9d103f39920aba237bc7b11474b6c244`, [customer UI #2379](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50333447892) success. Senaste offline implementations-CI #33 421/421; ingen ny runtimekod här. Ägarval tekniskt separerad administration med ensam ägare, personoberoendet ej verifierat. Utgår från [arkitekturkandidat](PM027_REWETTING_SEPARATE_CUSTODY_ARCHITECTURE_20261218.md) och [avslutad census](PM027_REWETTING_SCOPE_EVIDENCE_ROLE_REVIEW_20261218.md). Ingen ny Azure-census eller ändring av befintligt konto.

## 1. Konkret kandidatskiss – symboliska resurs-ID, ej provisioneringsinstruktion

Region Sweden Central, StorageV2 Hot ZRS som första pris-/redundanskandidat (tillgänglighet och kompatibilitet ej verifierade i ägarens prenumeration). Befintlig workload-domän utanför. Ny custody-prenumeration i separat teknisk admin/restore-domän **kandidat**; samma tenant/root/billing kan förena roller, ingen verifierad självständighet. Separat tenant/admin återbeslut om nödvändigt; inga verkliga ID/names väljs.

| Symbol | Resursgräns / funktion | Restriktion |
| --- | --- | --- |
| S-C | separat custody-prenumeration | Ingen workload admin, backup, runtime eller GitHub-deploy med bred behörighet; ancestry/tenant/root/billing verifieras. |
| RG-J | resource group: journal | Ett dedikerat StorageV2 konto ST-J; EN container C-J för liten metadata-only immutable ledger. Ingen källdata; inga andra appar. |
| ST-J/C-J | private container, block blob per canonical epoch/sequence | Shared Key disallowed, public blob access false, public data endpoint disabled som kandidat, OAuth-only, HNS off som kandidat, container-level WORM, protected append writes/All false. Inget live lock godkänt. |
| RG-A | custody authority-runtime, separat från workload och recovery | Två separata compute-identiteter och deployments: writer A-W, verifier A-R som första Flex Consumption-kandidater. Ingen samlokaliserad credential eller vanlig repo-deploy till båda. Ingen provider/hosting vald. |
| ST-HW/ST-HR | två separata runtime-host/deployment storagekonton | Enbart respektive apps boot/runtime, aldrig journal, ingen kopiering av head till authority; host privileges avgränsas och får inte ärvas till ST-J. Exakta host/deployment scopes och serviceberoenden måste utredas. |
| NET-C | privat VNet/DNS, separata integrationssubnät och service endpoints i form av Private Endpoints | A-W/A-R når C-J via private endpoint, inga direkta runner-/broker-grants. Authenticated ingress från broker, inga function keys som auktoritet. Ingress/egress/DNS/host-nät verifieras; 3–9 endpoints i prisexempel, inte verifierad deployment. |
| LOG-C | separat log sinks, immutable export/åtkomst TBD | Strikt sanerad logg, ingen credential eller payload; evidens får inte förfalska auktoritativ head. Log admin/retention ej samma runtime. |
| ID-W/ID-R | separata managed identities | immutable identity binding till exakt runtime, audience och resource. Inga federeringar från GitHub direkt till ST-J. Signing/freshness authority trust TBD; ingen ny parallell F03 authority. |
| ID-ADM/ID-REC | separat tekniska, ej normala runtime-sessioner | Separat kontrollerad administration/recovery, tidsbegränsad och spårbar; ingen auto-reenroll eller genesis. Samma mänskliga ägare, inte personoberoende. |

Kandidat för nätverksupplägg bygger på [Functions networking options](https://learn.microsoft.com/en-us/azure/azure-functions/functions-networking-options) (Flex stödjer VNet integration och private endpoint men det bevisar ej denna topologi). Exakta host-, network-, signer- och log-servicebehov måste bevisas före prisoffert/deployment. Både A-W och A-R är tekniska custody-komponenter under samma trust-boundary, inte två godkännandeutfärdare. Befintlig Control-broker är arkitekturmönster, inte redan driftsatt PM-027-broker eller gratis infrastruktur.

## 2. Kandidat för least privilege (inte Azure policy, inga tilldelningar)

Scope C-J = `/subscriptions/<S-C>/resourceGroups/<RG-J>/providers/Microsoft.Storage/storageAccounts/<ST-J>/blobServices/default/containers/<C-J>`. Ingen verklig identifier. Role definitions möjliga med AssignableScopes S-C, faktiska assignments endast till C-J. Exakt allowlist utan wildcard. Microsoft [Put Blob permissions](https://learn.microsoft.com/en-us/rest/api/storageservices/put-blob?tabs=microsoft-entra-id) anger att ny block blob kan skapas med `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action`, medan `.../blobs/write` även kan skriva över. [ABAC attributes](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-auth-abac-attributes) anger att add-action även kan avse append/snapshot; **add/action är därför en testkandidat, inte ett bevis på create-only**. [List Blobs permissions](https://learn.microsoft.com/en-us/rest/api/storageservices/list-blobs) använder `.../blobs/read`. [Custom roles](https://learn.microsoft.com/en-us/azure/role-based-access-control/custom-roles) och [role definitions](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions): NotActions/NotDataActions är inte en global deny; andra tilldelningar kan ge samma rättighet.

| Identitet | Föreslagen C-J DataActions | Testade krav (framtida, inte verifierade) |
| --- | --- | --- |
| ID-W | enbart `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action` | Tillåt exact ny block blob via conditional create, deny overwrite även utan header, append/snapshot/metadata/tags/delete/rename/copy variants, read/list, foreign path/container/account. Container-level WORM med append-flaggor false måste komplettera begränsningen; ingress API validerar canonical slot och exact scope; ABAC för container/path granskas, inte skydd mot alla direktanrop i sig. |
| ID-R | enbart `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read` | Tillåt Get Blob, Get Properties och bounded List utan tags, deny create/modify/delete/snapshot/metadata/tags, foreign scope. Signerad fresh head från separat autentiserad läsning; läsidentitet får inte delegera eller skriva. |
| Runner/requester, approval-session, broker | inga journal assignments | Verifiera att direkta data-/ARM-operationer nekas, även med annan audience/tenant/identity eller stale token; broker kan endast göra auktoriserad API-begäran, ej data-plane. |
| ID-ADM / ID-REC | ingen normal data-plane runtime | Privileged policy/role/recovery actions separat beslutad PIM/approval/audit; recovery ska aldrig korrumpera committed lineage, återställa genesis eller ge runtime role. |
| Host identities & log/monitoring | inga C-J grants | Begränsade separata scopes för runtime/logging, avgränsa alla host requirements (inte Data Owner på ST-J). |

Alla runtime Actions på ST-J/C-J tomma som designmål; host-role separat endast respektive host. Ingen delegation-key/account+service SAS/key-list, roleDefinition/assignment write, account/container/policy write/delete, restore eller management group privileges. Inga faktiskt beviljade eller nekade Azure-rättigheter påstås.

[Container-level WORM](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-container-level-worm-policies) dokumenterar att nya blobs kan skapas, befintliga innehåll/metadata inte skrivas över under policy och att unlocked policy inte ger låst delete-skydd. Append-flaggor av. Separat explicit lockbeslut efter disposable proof; olåst test får inte vara witness. Varken WORM, add/action, ETag eller RBAC-pattern ensamt är tillräckligt.

## 3. Privilege-path / negativa bevismatris

Samtliga status OPEN. Varje framtida test ska använda separat disposable kandidat och separat godkännande, inte befintlig miljö eller riktiga identiteter/data i detta steg.

| Path | Evidenskrav / blockerande villkor |
| --- | --- |
| P01 identity | Immutable tenant/object/client/audience, service identity och federation/app owners; ingen requester/approver-sammanblandning, stale/foreign token nekas; verifierad F03 separat. |
| P02 assignments | Exact C-J-scope respektive host, arv från RG/S-C/MG/root, grupper/PIM/conditions/deny och effective operations; all extra path eller unknown => hold. |
| P03 direct storage | ID-W ny slot endast; ID-R list/get endast; runner/broker/host/approval nekas. Negativa operations enligt tabell; ingen retry eller skapande av alternativ slot. |
| P04 key/SAS | OAuth-only bevisad, ingen runtime key-list, SAS eller delegation-key, ingen ability att re-enable shared key, ändra ACL eller credential. |
| P05 code/control | App deployment, config, managed identity attach, role-assignment/definition, GitHub workflow/edit, signer key lifecycle; workload/host admin får inte omdefiniera authority writer/readback eller policy. |
| P06 network | Private endpoint/DNS/ingress peer, egress, transport TLS och token identity separat; faktisk path ej antagen från topologi. Fail closed vid DNS/TLS/authority outage. |
| P07 data retention | Block blob immutable innehåll, disable protected append, deny overwrite/delete/restore/snapshot/metadata/policy-shortening; retention expiry får aldrig tolkas som ny genesis. Locked-policy test kräver uttryckligt separat approval. |
| P08 restore | Återställ workload/host utan att rulla tillbaka journal; common restore av admin-domain, deletion/recreation, backup granularity, signing key rotation/revocation och stale proof, no auto-reenrollment. |
| P09 ultimate admin | Management group/root, Global Administrator elevation, break-glass, tenant/app recovery, billing/subscription cancellation/support och identity reset. Samma mänskliga owner är uttryckligen en kvarstående common-control-risk; ej verified independent custody, ingen implicit waiver. |
| P10 cost/outage | Resource quota, throttling, budget/retention/charge failure, readback outage, lost ACK; hold/stop ny dispatch utan att radera eller låsa upp committed history. |

## 4. Kontrollpunktskontrakt inför nästa offline implementation

En canonical fixed slot per epoch/sequence; en commit innehåller exact reservation+consumption, predecessor digest, request/plan/revision/run/attempt/nonce/approval/policy digest, trusted time interval och state. Max record 64 KiB föreslagen designgräns, ingen source payload eller token. Injected write/readback transport, separata tekniska identities; ingen lokal persistent ny databas. Exact gen/prev digest, conditional put och authenticated fresh census/readback; mutable latest får aldrig ensam vara authority. Ingen multipel blobtransaktionsclaim. Överordnad authority måste verifiera fullständig kedja, unique consumption för alla accepterade identiteter, epoch lineage och fresh challenge. List pagination/duplicate/gap/fork/timeout/unknown => hold; test readback-kostnad och bounds, aldrig deklarera complete från en första sida. Kostnadsscenario nedan antar liten verifierbar head; full census vid växande historik kan kräva fler read/list och annan verifieringsdesign, inte en budgetoverride. Ingen dispatch/unhold/source contact från offline kontrakt.

## 5. Kvantifierat prisunderlag (USD exkl. moms, **indikativ delsumma**, inte offert)

Sweden Central Hot ZRS föreslagen journalregion. [Officiell Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) dokumenterad; exakt filtrerad public retail-response för Sweden Central Storage General Block Blob v2 Hot ZRS gick **inte att nå via web tool** i denna session. Därför inga verifierade aktuella meterId/effectiveStartDate/avtalsrater. Indikativa tredjepartsregionala rater från [Costfluent Sweden Central](https://costfluent.com/tools/storage/azure/swedencentral) (sida anger 2026-12-01 prislista; $0.023 / GB-mån, $0.00625 / 1000 writes, $0.0004 / 1000 reads för Hot ZRS). [Usage AI Sweden Central](https://instances.usage.ai/azure/blob-storage?region=swedencentral) ger jämförelse Hot LRS $0.0184 / GB-mån, $0.05 / 10000 write, $0.004 / 10000 read. Inte bevis att exakta rater gäller ägaravtal eller host storage. [Functions pricing](https://learn.microsoft.com/azure/azure-functions/pricing) offentlig on-demand referens $0.000026/GB-s och $0.40/million executions, räkna utan free grant; exakt region/offer måste kontrolleras. [Private Link pricing](https://azure.microsoft.com/en-us/pricing/details/private-link/) dynamisk region/offer, ej läsbara faktiska regionala rater; planeringsantagande $0.01/endpoint-hour och $0.01/GB behandlat (sekundär jämförelse [Lucidity](https://www.lucidity.cloud/feeds/blog/azure-private-endpoint-pricing) East US, **ej verifierat Sweden Central pris**). [Monitor Logs cost](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/cost-logs) ingestion/retention regionalt; $3/GB används endast som räkneantagande. DNS och egress också antaganden; ingen gratisnivå räknad.

| Volymantagande (ej beslutad pilotbudget/retention) | Låg | Hög |
| --- | ---: | ---: |
| Ledger record/dag | 10 | 100 |
| 30 dagar record | 300 | 3000 |
| Illustrativ bevarad horisont (dagar, ej lock) | 90 | 365 |
| Debiterad storleksmarginal per record | 128 KiB | 128 KiB |
| Ledger kapacitet vid full horisont, decimal GB | 0.1179648 | 4.784128 |
| Host storage sammanlagt GB | 1 | 10 |
| Journal writes/list per månad | 300/600 | 3000/12000 |
| Journal reads/månad | 1200 | 24000 |
| Host write/list / read per månad | 2000 / 5000 | 20000 / 50000 |
| Funktionen executions / sek / GB minne | 1200 / 2 / 0.5 | 12000 / 10 / 1 |
| GB-s compute | 1200 | 120000 |
| Log ingestion GB | 0.1 | 2 |
| Private endpoints (730 timmar/månad) | 3 | 9 |
| Private Link behandlad total GB (båda riktningar) | 1 | 10 |
| Egress GB | 0.1 | 2 |

3 endpoints = journal blob + två host blob (minimiskiss; ingen claim att host queue/table eller ingress kan utelämnas). 9 = ovan + 4 extra host queue/table + 2 app ingress; nätverksval, DNS och faktisk routing måste verifieras. 128 KiB/record är en konservativ beräkningsmarginal, inte påstående om Hot tier minsta debiterbara objekt. Lagringsmodell utgår från fylld horisont utan radering; ingen automatiserad expiry. Host pricing approximerad med journalens ZRS rates; faktisk host SKU/meter TBD. Alla belopp beräknades offline med Python från tabellens inputs.

| Kostnad USD/mån | Formel | Låg | Hög |
| --- | --- | ---: | ---: |
| Journal + host storage | (GB journal + GB host) × 0.023 | 0.0257 | 0.3400 |
| Writes + list | (journal writes/list + host writes/list) / 10000 × 0.0625 | 0.0181 | 0.2188 |
| Reads | total reads / 10000 × 0.004 | 0.0025 | 0.0296 |
| Functions | GB-s × 0.000026 + executions × 0.40/1000000 | 0.0317 | 3.1248 |
| Logs ingestion (antagande) | GB × 3 | 0.30 | 6.00 |
| Private endpoints | antal × 730 × 0.01 | 21.90 | 65.70 |
| DNS (antagande) | 1 / 3 | 1.00 | 3.00 |
| Private Link data | GB × 0.01 | 0.01 | 0.10 |
| Egress (antagande) | GB × 0.10 | 0.01 | 0.20 |
| **Indikativ delsumma** | summerat före avrundning | **23.30** | **78.71** |

**Ej total kostnad eller högsta möjliga pris.** Exkluderar broker (ingen redan vald driftsättning), signer/key vault/HSM, F03/Entra eventuella licenser, alert/export/immutability backup/log retention, private DNS resolver/NAT/VPN/firewall, drift/support/billing/skatt, faktisk host service/meters, test/failed operations/census-skalning utöver antagna volymer. Ingen förutsättning att någon komponent är gratis. Kostnadsunderlag ska före deployment kompletteras med offentlig exact meter-response eller aktuell offer quote för region/SKU, samtliga valda tjänster och bevarad originalpris/effective date/currency; använd [Azure calculator](https://azure.microsoft.com/en-us/pricing/calculator/) efter separat beslut. Föreslagen USD 100/mån endast planeringsreferens för dessa scenarier, inte approved budget, inte cutoff; budget/exit får inte tillåta kostnadsökning eller radering. [Azure budget docs](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets) larm stoppar inte i sig resursförbrukning. Inför explicit approved max attempts/bytes/ops och costing review före körning; vid cap hold, ingen auto-renew/auto-delete/auto-unlock. Stäng ned onödiga compute/network-resurser enligt separat godkänd exit utan att radera skyddad historik; kostnader kan kvarstå till retentionens slut.

## 6. Retention / completion gate

90 och 365 dagar är **endast beräkningsexempel**. Faktisk retention måste täcka hela approved request/receipt, unique nonce consumption, epoch lineage, återställnings-, incident- och verifieringshorisont; om retention löper ut utan verifierad successor/retained complete census => sticky hold, ingen ny genesis. Inget live lock, auto extension eller auto deletion. Testa först disposable unlocked kort testpolicy efter separat kostnads-/scopebeslut, aldrig verklig witness; irreversibel lock test kräver eget beslut. Slutlig total kostnad, retention och exakt region/SKU/identity/role/retained evidence före provisioning. Ingen planeringssumma används som budgetgodkännande.

G2/G3: resursskiss, privilegievägar och kvantifierad kostnad staged som design, fortfarande inga effective-access-/isolationsbevis eller komplett pris. G4 nästa: offline injicerad remote custody-interface, explicit create/read/conditional response semantics, exact scope and canonical slot, adversarial fixture tests (concurrency, replay, incomplete list, stale head, lost ACK, denied grants, expiry/restore); ingen live transport/authority, ingen sjätte lokal databas. G5/G6/G7 NO-GO. F03 publisher-wait/auth/clock oförändrat. PM #103 senaste verifierade i detta spår 12/56, 44 utan; återvätning unknown, ingen ny käll-/kund-/rättighetsdata. Source status/data overview bedömda, ej ändrade.

## Uppföljning efter #1709

[Injicerat remote custody-interface rehearsal](PM027_REWETTING_REMOTE_CUSTODY_REHEARSAL_20261218.md) staged, 442/442 lokala unittest (+21) OK, hosted CI återstår; single bounded census, explicit retained Pin, fixed slot/conditional create och exact readback, alla authority-flaggor false. Nästa bounded wire-response/interruptible transport-deadline och authenticated complete pagination/snapshot consistency samt unknown-outcome/restart-grind offline. G2/G3 faktiska bevis öppna, G5–G7 NO-GO.

## Uppföljning efter #1741

[#1741](https://github.com/dahlinrobert-lgtm/Skog/pull/1741) mergad; [offline CI #40](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375323895) 573/573 OK. [Samlad G2/G3 custody feasibility](PM027_REWETTING_CUSTODY_FEASIBILITY_20261218.md) dokumenterar öppna P01–P10, regional kostnad/retention/effective-access och design-to-evidence gate. Avgränsad offline public retail response review 15 nya tester, 588/588 lokala; hosted CI återstår. Ingen aktuell regional prisresponse, provider, budget, provisioning, oberoende custody eller source-contact verifierad/godkänd. Nästa: CI, exact script pin och separat avgränsat offentligt pris-GET-beslut. G5–G7 NO-GO.
