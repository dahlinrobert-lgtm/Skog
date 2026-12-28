# GD9.6e5c.2 — isolated Azure test environment feasibility, cost and identity plan

2026-12-28 · INFRA-ONEDRIVE-ACCESS-001 · **HOLD — planning only.** Owner approves alternative A: prepare separate test environment, cost estimate and permission plan, without creating any resources. No authorization to provision, assign roles, connect to Azure, request credentials, deploy, dispatch a workflow or access real/private data.

## Evidence and choice

[GD9.6e5c](SKOGSSIKT_GD9_6E5C_EXISTING_TEST_SCOPE_CONTROL_PLAN_20261228.md) merged in #2570; [sanitized owner-side observation](https://github.com/dahlinrobert-lgtm/Skog/pull/2570#issuecomment-8154266992) reports 10 active containers visible in one known account, none identifiable as dedicated mutable synthetic-only test scope. No broader census/current role verification. No screenshot or private identifiers in this document. [Existing operations](azure-storage-operations.md) and [inventory](STORAGE_INVENTORY.md) document earlier account-scoped shared contributor rights; not a current grant export. Owner offline dashboard PASS 6/6 preserved.

| Option | Assessment | Decision candidate |
|---|---|---|
| Prefix/container inside existing production storage | Existing shared grants and common account policies may include it; production blast radius, not independent evidence | Excluded |
| New dedicated account and resource group in the same private project subscription | Distinct resource scope, separate configuration/cost tag/identity; inherited subscription/group permissions still have to be checked | Recommended minimal candidate |
| Separate subscription or tenant | Stronger boundary if inherited grants cannot be safely isolated; adds billing/governance overhead | Separate decision, not proposed provisioning |
| No resource, offline only | No Azure charge, cannot prove provider CAS | Fallback HOLD |

## Proposed smallest viable environment (names are logical aliases, not actual resource identifiers)

| Component | Proposal |
|---|---|
| Subscription | Existing private project subscription only, subject to owner confirmation; never employer subscription |
| Resource group | New dedicated test-only group, logical alias TEST-RG; cost filter/tag; no shared production resources |
| Storage account | One StorageV2 standard, Hot, LRS, Sweden Central, logical TEST-ST; no actual globally unique name selected |
| Blob container | One private, synthetic-only mutable block-blob container TEST-C; one fresh unique test object per separately authorized run; never production latest.json |
| Auth | Microsoft Entra ID dedicated test principal, no account key/connection string or SAS; disable Shared Key and anonymous blob access on test account only; HTTPS only, TLS >=1.2 |
| Networking | Prefer owner-authorized fixed egress / allowed network, no unrestricted public access by default. If hosted runner route cannot be restricted/verified, HOLD; no allow-all workaround. Private endpoint/DNS/runner is a separate cost/architecture candidate, not included. No workload compute, database, replication beyond LRS, paid diagnostic sink, private endpoint or backup provisioned by this plan. |
| Custody | Versioning/soft-delete candidate 7–14 days for deleted objects; versions/retained object can accrue recurring cost; no automatic deletion/lifecycle or retention policy changes. Owner explicitly accepts retained synthetic test objects and reviews cleanup separately. Mutable test blob not WORM/legal hold; no original data. |
| Monitoring | Proposed test RG cost filter, budget alerts and manual cost review; no automatic billing stop claimed. No scheduled tests, auto-retry or deployment. |

An isolated account is not a tenant/security sandbox: inherited grants, owner/admin access, firewall, Azure Policy, billing, role assignments and permission paths must be checked before activation. No weakening production settings. Candidate configuration may not be feasible from current subscription/runner. If policy or existing grants prevent isolated access, stop instead of broadening the grant. No data migration.

## Permission plan — candidate, not assigned

Provisioning owner (separate future approval) may configure only the exact proposed test group/account/container, not production. Use existing owner authority only in an authorized private context; no elevation or role changes now. No standing provisioning rights for the runner. Dedicated test principal with exact repository/environment/revision-bound OIDC federation only if hosted execution qualified; alternatively explicit owner-local identity path reviewed separately. No production/shared OIDC reuse, no default credential chain, key, SAS, device-code or alternate tenant fallback. Prefer exact audience/issuer/subject and pin workflow revision, environment approval/run attempt; do not assume GitHub plan supports required protections. If protection absent, HOLD.

Candidate custom data role at **TEST-C container scope only**: DataActions `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read` and `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`; management Actions empty, no blob delete/move, no container create/delete, account list/key operations, role assignment or delegation-key grant. Role definition assignable scope limited to test resource group (review Azure role constraints); actual role assignment only at named container, not group/account. Published Put Blob docs include write for create/replace and read for Get Blob; no claim that this alone has been tested. Rights are broader than exact GET/conditional PUT: read can list, write can overwrite/change properties. NotDataActions are not global denies. Require independent explicit role-scope verification including inherited/group/PIM/management paths, plus a reviewed exact object/method/header/body endpoint gate. Consider supported ABAC exact path and denial of Blob.List as a separate review (unverified) rather than claiming the basic role restricts either operation. No test of a production target. A bounded negative proof on isolated targets would require separate authorization. Separate human admin for cleanup; no cleanup authority in runner.

Sources reviewed 2026-12-28:
- [Microsoft Learn – authorize blob access](https://learn.microsoft.com/en-us/azure/storage/blobs/authorize-access-azure-active-directory), [Put Blob](https://learn.microsoft.com/en-us/rest/api/storageservices/put-blob), [REST data permissions](https://learn.microsoft.com/en-us/rest/api/storageservices/authorize-with-azure-active-directory), [role definitions](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions).
- [ABAC actions/attributes](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-auth-abac-attributes), [disable Shared Key](https://learn.microsoft.com/en-us/azure/storage/common/shared-key-authorization-prevent), [GitHub OIDC](https://learn.microsoft.com/en-us/azure/developer/github/connect-from-azure-openid-connect).

## Cost estimate — not a quotation or spending authority

Official [Azure Blob pricing](https://azure.microsoft.com/en-us/pricing/details/storage/blobs/) confirms billing by capacity, operations and transfer. Regional price cells were unavailable in retrieved page and [Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) query could not be fetched in this session. USD is Microsoft's retail reference; non-USD API data is indicative. Secondary regional comparison [Costfluent Sweden Central](https://costfluent.com/tools/storage/azure/swedencentral) displayed indicative Hot LRS rates USD 0.0184 per GB-month, 0.005 per 1,000 writes and 0.0004 per 1,000 reads; not independently verified official tariff. Use **assumed** 12 SEK/USD for planning (not live exchange rate), no VAT included. The following is arithmetic on these input assumptions, not a quote/invoice or capacity authorization. Count unsuccessful write conservatively as a billed transaction; additional management/identity/list/read/monitoring/egress costs not represented. Include retained versions in measured total capacity.

| Illustrative workload | Capacity GB-month | Writes | Reads | USD modeled subtotal | SEK modeled subtotal |
|---|---:|---:|---:|---:|---:|
| One bounded synthetic proof, conservative 1 MB-month retained | 0.001 | 3 | 2 | 0.0000342 | 0.0004104 |
| Small test month scenario, not approved | 1 | 1,000 | 1,000 | 0.0238 | 0.2856 |
| Sensitivity scenario, not approved | 10 | 100,000 | 100,000 | 0.724 | 8.688 |

Formula USD = GB-month * 0.0184 + writes/1000 * 0.005 + reads/1000 * 0.0004. Excludes VAT, transfer/egress, Azure management/extra services, paid logging/security plan, private networking, runner compute/time, separate identity licensing if required, additional transactions and account-specific contractual/currency charges. No commitment that these estimates are actual costs or that creating an account is free. Before establishing anything, owner must check exact Sweden Central Standard Hot LRS pricing, storage/version/soft-delete, all additional meters, subscription terms/tax and whether budget and alert rules can be configured at the test group. No unpriced optional service may be silently enabled.

**Proposed** test-only soft budget 10 SEK/month in test group, notifications at 50%, 80%, 100% (5/8/10 SEK if supported). If the minimum budget or cost cannot be confirmed, HOLD and review; no automatic larger cap. Azure budgets are alerting/monitoring, not a hard spend ceiling; billing lag can exceed alerts. [Microsoft budget documentation](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets). No paid resource or budget created. Check projection before every future run, keep one-shot dispatch disabled by default, review observed bill after test; no scheduled runs or auto-remediation. No claim of provider hard spend cap. No budget committed by this PR.

## Activation gates — separate decisions in order

1. Owner reviews proposal including logical scope and exact official regional pricing, taxes, optional costs, retention/cleanup, budget and allowed execution network. Confirm no inherited grant mismatch; exact private IDs, target names and role evidence kept owner-local. This document does not request secrets.
2. Separate authorization for exact provisioning and costs. Freeze one account/group/container, private subscription, region/SKU, network and retention, intended identity/role/conditions, metadata and postflight verification budget. If owner declines, continue offline. No generic CLI/resource creation instructions here; exact creation runbook requires review.
3. Separately qualify identity, boundary and reviewed inert runner, with explicit request/response/time caps; no implicit auth/management budget. No actual provider requests on this authority.
4. Only after positive qualification and distinct one-shot go decision, conduct [GD9.6e5 proof](SKOGSSIKT_GD9_6E5_ISOLATED_AZURE_CONDITIONAL_PROOF_20261228.md) on one synthetic unique object: five planned data requests (six ceiling, sixth denied), 120s, 1 KiB request body, 8 KiB summed response body proposed; no retry/redirect/discovery/delete/cleanup. True hard enforcement and provider capability still unverified.
5. Record sanitized receipt; separate cleanup/retained versions/cost decisions; GD9.6f production integration and GD9.7 actual recovery, 032 Boden (0/20) remain HOLD. No real data, migration or production authorization.

Publication: initial plan staged on current main `fd768a9b08e99b6eba3d105dfc134cd731c17aeb`; #2573 verified merged; refreshed main `bdb0b89f0893c1310e92654ec9f2344927d4ea63` preserves the complete current handover. Original staged branch retained; c.2 and c.3 published together as a review candidate after fresh preflight (23 observed open PR file sets, nine older central-only REVIEW, no active target overlap observed, census not authoritative). No automatic merge.
