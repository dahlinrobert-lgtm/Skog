# Sentinel V2 – separat Azure-lagring: kostnads- och säkerhetsgrind

**Datum:** 2026-12-13. **Status:** planeringsmodell, inte priskvotering eller provisioneringsgodkännande.

## Verifierad utgångspunkt
- PR #1361 är mergad i Skog `main` (merge-SHA `8012ae33e7f736fc4687fa277cf1e7a128d6390b`).
- Befintliga `stskogkolldata` har bred kontoärvd Blob Data Contributor för aktiva `skogskoll-github-actions`, enligt dokumenterad begränsad Azure CLI-inventering. Ett separat container i samma konto löser inte isoleringen.
- Control-repot `skog-infrastructure-control` anger F-03 (oberoende godkännandemyndighet) och F-04 (broker-ägd skyddad policy) som öppna. Dess runner-provisionerare gäller syntetisk VM, **inte** Sentinel-lagring. Ingen befintlig runner-gate får tas som automatisk lagringsauktorisation.
- Budgetlogg 2026-12-10: `Skogskoll-budget` 200 SEK/månad; notifieringar 50/75/90 %, **ingen hård kostnadsgräns**. Budgeten omfattar annan möjlig Azure-användning.

## Föreslagen jämförelsematris (ingen resurs skapad)
| Dimension | Pilotkandidat | Alternativ eller spärr |
|---|---|---|
| Region | Sweden Central (`swedencentral`) | Verifiera faktisk regiontillgänglighet och regelefterlevnad |
| Konto | Separat general-purpose v2 Block Blob-konto | Inget nytt container i `stskogkolldata` |
| Redundans | LRS för billig syntetisk pilot | ZRS endast efter pris-/resiliensbeslut; LRS är inte geografisk backup |
| Tier | Hot för omedelbar syntetisk readback | Cool/Cold först efter faktisk åtkomst- och retentionmodell, med retrieval/minimitid |
| Nät | Ingen anonym åtkomst; Shared Key av; HTTPS/TLS 1.2+; default deny om korrekt privat åtkomst kan verifieras | Nätverksdesign, GitHub-hosted egress, privat endpoint/DNS och kostnad är öppna |
| RBAC | Separat OIDC writer och oberoende reader på minsta möjliga container-scope | Konto-, RG- och abonnemangsärvda roller måste kontrolleras; ingen återanvändning av bred SP |
| Säkerhet | Immutable run-ID/manifest/digests, create-only och readback; logga inga råa footprints offentligt | Kontrollerad soft delete/versioning/retention och audit-policy krävs |

## Parametriserad månadskalkyl
Låt `G` = genomsnittlig fakturerad GiB under månaden (även versioner, borttagna men återställbara blobs, metadata/overhead), `W` = skrivtransaktioner, `R` = lästransaktioner, `D` = uthämtade GiB från avgiftsbelagd tier, `E` = utgående GiB och `M` = ytterligare monitorerings-/nätverkskostnad. Låt aktuella priser från **Microsoft Azure Retail Prices API** för `swedencentral`, rätt `Hot/Cool` och `LRS/ZRS` vara `pG` (per GiB-månad), `pW` och `pR` (per specificerat antal transaktioner), `pD`, `pE`. Räkna först i prislistans valuta:
```
monthly = G*pG + ceil(W/batchW)*pW + ceil(R/batchR)*pR + D*pD + E*pE + M
```
Normalisera **faktureringsenheter** enligt respektive mätare; avrundning i formeln är en konservativ budgetmodell, inte ett påstående om Azures faktiska avrundning. SEK-belopp kräver dokumenterad valutakurs, skatteantagande och eventuell avtalsrabatt. Det går inte att ge en verifierad SEK-total utan aktuella individuella mätarpriser.

### Dimensioneringsfall att fylla med uppmätta data
| Scenario | Genomsnittlig lagring | Skrivningar | Läsningar | Ytterligare kostnader |
|---|---:|---:|---:|---|
| Syntetisk verifiering | 0,1 GiB (antagande) | 100 (antagande) | 100 (antagande) | egress/nät/diagnostik utreds |
| Begränsad V2 metadata | 1 GiB (antagande) | 1 000 (antagande) | 1 000 (antagande) | egress/nät/diagnostik utreds |
| Tillväxttest | 10 GiB (antagande) | 10 000 (antagande) | 10 000 (antagande) | versioner/soft delete, egress, nät utreds |

**Dessa värden är illustrativa kapacitetsantaganden, inte observerad Sentinel-datamängd eller kostnad.** Jämför faktisk uppskattning mot hela återstående 200 SEK/månad och lägg till säkerhetsmarginal.

## Exakt priskontroll före beslut
1. Hämta alla relevanta Storage-mätare från [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) med `armRegionName eq 'swedencentral'` och `priceType eq 'Consumption'`; filtrera produkt/SKU/tier/redundans och dokumentera mätarnamn, enhet, `retailPrice`, valuta, `effectiveStartDate`, tidpunkt och länk.
2. Beräkna kapacitet, transaktioner, retrieval, egress, soft-delete/versioner, loggning och eventuellt Private Endpoint/DNS. Kontrollera kostnaden för oavsiktligt kvarlämnade resurser.
3. Läs nuvarande budget/återstående konsumtion i Azure read-only och besluta om explicit **separat kostnadstak för piloten** och avvecklingsplan. Budgetlarm ersätter inte avveckling.
4. Kontrollera faktiskt ärvda RBAC-tilldelningar på nytt separat konto (när det existerar), särskilt abonnemangs-/RG-scope, med effektiva data-plane-rättigheter. Isolering är inte verifierad i förväg.
5. Ta fram en ny strikt allowlist för Sentinel storage i oberoende broker/policy. F-03/F-04 samt no-cloud proofs måste vara godkända innan någon skrivande Azure-identitet får verkställighet.
6. Begär därefter separat uttryckligt användargodkännande för kostnad och exakt provisioneringsåtgärd. Ingen automatisk skapandeåtgärd följer av denna PR.

## Säkerhetsgrind (fail closed)
- **BLOCKED:** Azure storage account, container, OIDC-federation, nya RBAC-roller, nätändringar och riktiga STAC-anrop.
- **Tillåtet nu:** read-only revision, priskalkyl och syntetiska offline-tester.
- **Framtida bevis:** endast godkänd provisionering, två separata OIDC-roller, create-only syntetisk uppladdning, oberoende readback med exakt digest och rättighetsnegativa tester kan föra grinden vidare.
- Sentinel V1-historisk footprintparitet är fortfarande olöst; V2 får en separat versionsbunden baslinje och får inte tyst tolka den som historisk validering.

## Granskade källor
- `Skog/docs/AI_HANDOVER.md`, `Skog/docs/STORAGE_INVENTORY.md`, PR #1361.
- `skog-infrastructure-control/docs/AZURE_INVENTORY_AND_COST_LOG.md`.
- `skog-infrastructure-control/docs/AZURE_INDEPENDENT_PROVISIONING_APPROVAL_DESIGN.md`.
- `skog-infrastructure-control/docs/APPROVAL_TRUST_BOUNDARY_F02_F04.md`.
- Microsoft Azure [kostnadsmodell för Blob Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/blob-storage-estimate-costs) och [Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices).

**Nästa arbetssteg:** verifiera reala aktuella prismätare och motsvarande kostnadsintervall; komplettera separat no-cloud Sentinel-storage policy/approval-design. Fortsatt ingen live provisionering.

## 2026-12-13 – Retail API evidence (user Cloud Shell)
User-provided PowerShell transcript from the Sweden Central Storage Consumption query, paginated via NextPageLink, contains General Block Blob v2 (not HNS) Hot LRS/ZRS meters. Region/filter are inherited from the preceding command, not printed per row. USD list prices, not subscription quote:

| Meter | Unit | LRS | ZRS |
|---|---|---:|---:|
| Data Stored (highest returned tier price) | 1 GB/month | 0.0184 | 0.023 |
| Write Operations | 10K | 0.05 | 0.0625 |
| Read Operations | 10K | 0.004 | 0.004 |
| All Other Operations | 10K | 0.004 | 0.004 |
| List and Create Container Operations | 10K | 0.05 | 0.0625 |

LRS effective dates 2021-06-08; ZRS storage/write/list 2022-12-01, read/other 2022-11-01. Lower capacity prices returned: LRS 0.017664/0.016928; ZRS 0.02208/0.02116. Tier thresholds and meter IDs were not printed. Use highest rate conservatively. For 0.1/1/10 billed GB and 100/1000/10000 writes and reads each, proportional core USD estimates are LRS 0.00238/0.0238/0.238 and ZRS 0.002965/0.02965/0.2965. At illustrative 10 SEK/USD (not observed FX), 10 GB case is 2.38/2.965 SEK before tax. Conservative whole-batch rounding from the earlier model gives higher small-scenario estimates. Excludes list/other operations, egress, network, DNS, diagnostics and additional retained bytes. No all-in estimate or approval yet. Next obtain meter IDs, tierMinimumUnits, region and remaining subscription budget; review current control trust boundary and separate no-cloud storage policy. No cloud writes or live STAC authorized.

## 2026-12-13 – Meter metadata and billing observation
PR #1366 merged at bdabc6a0f927832c61202844586a376ffc5bf651. User Cloud Shell output explicitly confirms swedencentral and capacity tierMinimumUnits 0, 51200, 512000 for both SKUs. Meter IDs:
| Meter | LRS | ZRS |
|---|---|---|
| Capacity | 39d8c6c1-22c0-5719-9330-593a56b3a2e0 | cafbbbf4-3ae8-5529-8559-499dd6c15371 |
| Write | 0ce2115f-eedc-5ac1-82ed-b0651b1d7e5b | b9180483-43cc-5118-b655-90efd68eda68 |
| Read | 9f764feb-a8b0-5a2a-b7f4-0fd86cb48011 | b6ecd6e2-cbe1-5c47-b71a-a4898d1c8373 |
| List/create container | 339bb841-344a-588e-84d3-b1ff0df06a24 | 369bb8eb-c6b5-5ff8-a5b6-a3e8ab3f83fa |
| Other | 54fb26f0-ed74-5178-9e5a-7a406732b087 | 54fb26f0-ed74-5178-9e5a-7a406732b087 |

User portal screenshot reports approximately SEK 0.00177 month-to-date pre-tax at billing-account scope. This is not subscription-scoped actual cost, forecast or verified remaining budget. Do not retain billing identifiers. Network, DNS, diagnostics, FX and tax remain open.

## Draft storage policy boundary (not executable or approved)
Separate operation/profile proposed: provision.sentinel_storage / sentinel-storage-synthetic-v1. Existing runner approval must never authorize this operation. Control main trust-boundary and provisioner documents reviewed; docs/AI_HANDOVER.md in Control returned 404, so latest overall control status is not established. Do not infer F-03/F-04 closure from older design documents.
- Broker-owned exact subscription, pre-existing dedicated resource group, account name, region swedencentral, StorageV2 Standard_LRS Hot, HNS off, one private synthetic container; exact identifiers remain unset pending read-only discovery and approval.
- HTTPS only, TLS >=1.2, anonymous and Shared Key disabled; network default deny, no bypass unless separately reviewed. No live access until private or tightly scoped network path is verified. No changes to existing accounts.
- Separate provisioner, writer, reader and cleanup boundaries; no caller-defined RBAC or role assignment authority. Writer create-only semantics require conditional creation plus enforceable authorization/immutability review; a client condition alone is not a security boundary. Reader cannot write/delete. No real Sentinel payloads.
- Broker pins operation, resource profile, policy version, exact workflow identity and trusted revision, authenticated run/attempt, independent approval and request digest. No reuse of runner assertions. No cloud token before validated approval and atomic replay consumption. Explicit all-in cost envelope, expiry, retention and cleanup plan required; values remain unset.
- Proposed offline acceptance cases: valid synthetic plan only; deny wrong region/SKU/account/group, extra container, public access/shared key, widened network, caller-supplied policy, runner assertion, missing/expired/self approval, replay, missing budget or cleanup, unavailable authority. Verify zero Azure calls on every denial. These are test specifications, not executed tests.
