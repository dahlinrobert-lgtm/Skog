# PM-027 – Samlad custody-genomförbarhet och design-to-evidence gate (2026-12-18)

**Status: G2/G3 design candidate, G4 offline evidence only, G5–G7 NO-GO.** Ingen vald provider, faktisk custody, kostnad, provisioning, sourcekontakt eller aktivering. [#1741](https://github.com/dahlinrobert-lgtm/Skog/pull/1741) mergad `0287f397e68dec8890ba09065d3a6e44542279c9`; [offline CI #40](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50375323895) job 155412613854 raw log 573/573 OK (27.196 s, +21), snapshot #1728/UI #2451 success. Separat in-memory generation/witness survives local rollback; recreated-witness control visar gränsen. Varken verklig remote persistence eller administrativt oberoende bevisat.

## 1. Kandidater och tidigare observationer

- B0 befintligt konto: NO-GO som oberoende witness. Ägarrapporterad ARM census: ett konto, Sweden Central, Shared Key enabled, en container med Unlocked 1 dag, versioning/soft delete 14 dagar; scope-rollcensus fem observerade assignments (3 container, 1 account, 1 subscription; 4 service principals, 1 user), inga returnerade deny assignments, 18/70 pattern allows (2 account, 4 container, 12 subscription), 52 pattern not granted. Ej effektiva privilegier, inget bevis för frånvaro av övriga tilldelningar. Inga nya ARM- eller data-plane-anrop.
- C design: separat subscription S-C (samma ägare/tenant), dedikerad RG-J/ST-J StorageV2 Hot ZRS Sweden Central, C-J metadata-only, immutability utan protected append, OAuth-only/private endpoint; separata W/R managed identities och separata hostkonton, Flex Consumption är kandidat, särskild ingress/DNS/loggning. Ingen runner/broker eller hostidentitet med direkt journalåtkomst. Teknisk separation enligt ägarval; personoberoende ej verifierat, ultimate admin-risk kvarstår. Ingen av resurserna eller konfigurationen antas finnas. Se [resurs- och privilegiekostnadsmatris](PM027_REWETTING_CUSTODY_PRIVILEGE_COST_MATRIX_20261218.md).

## 2. P01–P10: konkret bevismatris

Alla rader OPEN; före eventuell G5 krävs granskad exakt design, kostnads- och riskbedömning samt separat uttryckligt ägarbeslut. Högra kolumnen är möjliga framtida prov, **inte** instruktion att utföra dem nu. Ett avslag, okänt eller ofullständigt bevis => hold.

| Väg | Designkrav före separat disposable approval | Bevis som senare krävs |
|---|---|---|
| P01 identity | Exakta requester/owner/reader/writer identiteter och trust scopes, disjoint bindings, F03 beroende | Signerad revisionsbunden auth; fel identity/audience/nonce nekas; inget personoberoende påstås |
| P02 assignments | Full scope ancestry, group/PIM/deny/ABAC, role definition och effective access-review | Bounded effective allow/deny för varje testprincipal, inte endast rollmönster |
| P03 direct storage | Inga direkta journal grants till runner/broker/host; W/R minsta scope; fixed slot | Cross-scope/bypass negativa kontroller, reader write denied, writer mutation denied |
| P04 keys/SAS | Shared Key disabled, delegation/role elevation paths granskas, inga keys/SAS i protokoll | Separata säkerhetsbevis för auth-metoder och delegation; inga aktiva key/SAS-prov utan särskilt beslut |
| P05 code/control | Separat administration för W/R, host accounts, deployment config, signer och identity binding | Verifierad release pin och privilege boundaries; ersatt kod/receipt får ej accepteras |
| P06 nät | Regional SKU/VNet/endpoint/ingress/DNS/egress design, runner applikationsbegränsad | Faktisk tillämplighet i avsedd miljö; ingen verifierad runner-brandvägg hävdas |
| P07 retention | Exakt retention över request/receipt/nonce/lineage och incidenthorisont; WORM-val utan append | Separat policybevis och mutationstest på disposable data; irreversibel lock kräver separat beslut |
| P08 restore | Extern generation och witness måste överleva rollback/restore av journal, ingen reset/genesis vid unknown | Separat authority, durable conditional CAS, fresh proof/receipt readback och immutable complete snapshot; restore-prov kräver separat beslut |
| P09 ultimate admin | Samma ägare/tenant/root elevation risk dokumenteras; inget absolut oberoende | Verifiera och acceptera residualrisk separat; otillräcklig skyddsgräns => NO-GO |
| P10 kostnad/outage | Exakta regionala meters/SKU, full kalkyl, retention, tak/exit och outage-hold | Kostnadskontroll och explicit ägarbudget; vid cap/unknown sticky hold utan automatisk radering |

## 3. Officiell dokumentgranskning (ej miljöbevis)

- [Immutable storage](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview): unlocked policy är inte samma skyddsgräns som locked; bevisa aktuell scope och retention. Inget policy-lås godkänt.
- [Put Blob](https://learn.microsoft.com/en-us/rest/api/storageservices/put-blob) och [storage permissions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/storage): add/action kan medge skapande men används även för andra operationer; är inte ett bevis på create-only. [Conditional headers](https://learn.microsoft.com/en-us/rest/api/storageservices/specifying-conditional-headers-for-blob-service-operations): If-None-Match: * är en kandidat för villkorad create, inte global CAS.
- [Shared Key](https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent): även vid disabled Shared Key kan user delegation SAS vara möjlig. [Role definitions](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions): NotActions är inte en global deny. [Elevated access](https://learn.microsoft.com/en-us/azure/role-based-access-control/elevate-access-global-admin): tenantadministratörens root elevation måste beaktas.
- [Blob concurrency](https://learn.microsoft.com/en-us/azure/storage/blobs/concurrency-manage): strong consistency/snapshot isolation inom partition är inte bevis för atomisk flersidig census. [List Blobs](https://learn.microsoft.com/en-us/rest/api/storageservices/list-blobs): NextMarker kan finnas även vid kort sida; behandla som opaque och stoppa vid ofullständig coverage.
- [Flex Consumption](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan): regional/VNet-feasibility kandidat, inte bekräftad användbarhet för valt konto/subscription.
- [Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices): offentliga prisrader med meter, unit, region, effective date och pagination. [Budgets](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets): budgetlarm är inte automatiskt kostnadsstopp.

## 4. Prisbevis – avgränsad offlinegranskare

Tidigare USD 23.30–78.71/månad är **delkostnadsscenarier**, ej komplett aktuell kalkyl; 90/365 dagar är exempel, USD 100 endast planeringsreferens. Broker, signering, separat authority, loggning, drift, egress, regionala priser och retentionseffekter måste inkluderas. Exakt public retail response kunde inte hämtas i detta arbete. Ingen aktuell regional meter, offert, budget eller provider verifierad.

Ny `scripts/rewetting_pilot_custody_retail_review.py` är endast offline. `--plan` skriver en fast offentlig HTTPS-query för Sweden Central Storage / General Block Blob v2 / Hot ZRS / Consumption / USD; etiketter är kandidater, ej verifierade SKU. `--input` analyserar EN lokal regular file (POSIX, 256 KiB/64 rader), med explicit `--as-of YYYY-MM-DD` (ej betrodd klocka). Stoppar vid pagination, count mismatch, tomt/skevt svar, dubblettnycklar, fel currency/region/product/SKU/type, ej primary meter, invalid meter/tier/date/price, fil-/storleksfel. Bevarar originalets SHA-256/byteantal och public meter-ID/unit/tier/effective date/pris som kandidatdata; gör inget urval, summering, autentisering, HTTP eller pagination. Samtliga authority/approval-flaggor false; transport/provenance ej verifierad. Syntetiska fixtures: 15 nya tester, hela befintliga offline suite 588/588 lokalt (32.123 s); hosted CI återstår. Befintliga path filters utökade utan nya triggers/permissions.

## 5. Nästa konkreta steg

1. Merge och verifiera hosted CI; pin exakt script-SHA och review av exakt query/runbook i separat steg. Först därefter begär avgränsat ägarbeslut för en offentlig HTTPS GET till `prices.azure.com` (ingen az/login/token, ingen sourcekontakt). Max en request, 20 s, 256 KiB; inga redirects/retries, ingen pagination. Behåll original lokalt; offline-granska med explicit observationsdatum. Om response misslyckas/är paginerad/etikett avviker: hold; separat smalare query-review, aldrig automatisk continuation.
2. Efter godkänd observation, kartlägg varje vald meter, tier, giltighet, enhet, volym och övriga tjänster innan faktisk total kalkyl. Retentionbehov och exakta scopes/privilegier kvarstår.
3. Förbered separat G5 disposable proof plan först: explicit resurs-/roll-/kostnadsscope, max antal anrop/bytes/tid, exitplan, endast syntetiska test-ID:n, initialt unlocked testpolicy, ingen verklig witness eller källdata. Inget lock/restore/delete/account/key/role-change utöver uttryckligen separat beslutat scope. Faktiska negativa kontroller kräver de godkända isolerade resurserna och ömsesidigt separerade identities; kan inte hävdas innan prov.
4. G6 kräver verkligt skyddad extern monotonic authority/generation och fresh immutable census/CAS/readback efter crash/restore, samt F03 identity/clock och slutliga bevis. G7 endast separat aktiveringsbeslut. Tills dess ingen ny DB, ingen sourcekontakt, no retry/unknown hold, no customer publication.

PM #103 senaste verifierade här 12/56, 44 utan; återvätning unknown. F03 publisher-wait/auth/clock oförändrat. Ändrar inte källa, rättigheter, kundfeed eller PM-collectorns kadens. Source status/data overview bedömda, ej ändrade.

## Uppföljning efter #1747

[#1747](https://github.com/dahlinrobert-lgtm/Skog/pull/1747) mergad `bb6a4c57d84d93df888e0c9df386d0eb704ee6db`. [CI #41](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763522) 588/588 OK (21.483 s), snapshot #1735/UI #2461 success efter omkörning av checkout-fel. [Versionslåst owner runbook](PM027_REWETTING_CUSTODY_RETAIL_OWNER_RUNBOOK_20261218.md) staged med exakt SHA-256, bytes, en offentlig query, 20 s/256 KiB/no redirects/retry/pagination; offline bash syntax + sex mocked scenarios OK. Nästa: merge och separat uttryckligt ägarbeslut före en enda public price GET. Ingen faktisk prisresponse, budget, provisioning, sourcekontakt eller execution authority. G5–G7 NO-GO.
