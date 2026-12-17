# PM-027 – Ägarrapporterad policyuppföljning, godkännandemodell och RBAC-metadata

2026-12-17. **NO-GO** för verklig sourcekontakt och produktionsauktoritet. Ingen Azure-konfiguration, roll, retention eller ny resurs godkänd/ändrad.

## Evidens

[Skog #1663](https://github.com/dahlinrobert-lgtm/Skog/pull/1663) mergad i `2bd6ff268e317c20cf7a558128e12279a6d54942`. [Offline CI #22](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50172421144) rålogg verifierad 269/269 OK; snapshot storage #1648 och customer UI #2294 success.

Ägaren rapporterade en sanerad JSON-rad efter körning av lokalt namngivet `rewetting_pilot_azure_custody_inventory2.py --policy-followup` i befintlig privat Cloud Shell. Schema `pm027_azure_custody_policy_followup_v1`, scope `one_confirmed_subscription_one_container_policy_arm_metadata_only`, status `policy_metadata_observed_not_readiness`. Ägarrapporterad observation (ingen oberoende Azure-attestation eller lokal skriptbytekontroll i denna session).

| Fält | Observerat |
|---|---|
| Policy state | Unlocked |
| Retention | 1 dag |
| allow_protected_append_writes / all | null / null (okänt, inte false) |
| effective_permissions_verified / independent_custody_verified / provider_selected / provisioning_authorized / source_contact_authorized / execution_allowed | false samtliga |

Den rapporterade policyn är olåst och kortlivad; den ska inte återanvändas som verifierad oberoende monoton witness. Tidigare [ägarrapporterad inventory](PM027_REWETTING_AZURE_OWNER_EVIDENCE_20261217.md) visade Shared Key tillåten, public network enabled/default Allow, versioning/soft delete 14 dagar, två account/ancestor assignment-rader utan condition. Ingen kompromiss eller anonym exponering har bevisats. Kontot/container kan tjäna andra arbetsflöden; ändra inte dess inställningar, retention eller lås. En separat skyddad administrative/restore-domain förblir kandidat, inte providerbeslut.

## Uttryckligt ägarval: PM-027 requester/approver (2026-12-17)

Robert valde: personlig manuell ägarapproval med personlig autentisering; requester är en separat teknisk tjänsteidentitet. Detta är explicit arkitekturval för fortsatt feasibility, inte en utfärdad approval eller produktionsbehörighet. Två olika identiteter, inte två bevisat oberoende personer. Ingen personoberoende separation påstås verifierad.

- Requester: exakt betrodd workload identity och scope; endast begära en plan/run-bindning, aldrig utfärda owner-approval, återställa eller skriva auktoritativ head.
- Approver: ägarens separat autentiserade mänskliga identitet, explicit deny/allow för exakt revision/request/run/nonce/expiry. Inte en service-session, runner-token eller delegerad imitation. Personlig autentisering/MFA, issuer/audience/subject och signerad binding måste verifieras; inga faktiska identitets-ID eller auth-claims är valda.
- Broker: separat verifierad authority/policy, durable consumption och skyddad checkpoint; ingen bypass via ägaren som administratör, recovery, nätverksbortfall eller okänd status. Den tidigare Control F02–F04 no-self-approval-regeln för provisioning ändras inte. Ingen automatisk återanvändning av Control authority; F03 trust-verifiering och PM-scope måste vara klara först.
- Om rollen inte kan separeras/tydligt attribueras, om samme tekniska subject kan agera approver, eller personoberoende krävs av slutlig policy, stoppa. Utred explicit recovery/break-glass och separation från runner/restore-domain innan faktisk resurs/aktivering.

## Avgränsad roll-definition census

Utökad befintlig [inventory](../scripts/rewetting_pilot_azure_custody_inventory.py) med opt-in `--role-followup`, övriga modes oförändrade, mutually exclusive. Samma aktiv Enabled AzureCloud/privat subscription guard. Max 5 CLI-calls (inkl account show), endast konto-list + atScope() role assignment-list + högst två distinct role-definition GET. API [Role Definitions Get By ID 2022-04-01](https://learn.microsoft.com/en-us/rest/api/authorization/roledefinitions/getbyid?view=rest-authorization-2022-04-01), [Azure role definition semantik](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions), [Storage operation names](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/storage).
Exakt ett observerat Sweden Central StorageV2, exakt två assignment-rader (en account, en samma resource group/subscription), strikta unika assignment-ID/scope och role-ID (samma subscription eller dokumenterad tenant-level definition refererad av en av raderna); annan ancestor, främmande subscription, omatchad ID, extra page eller antal stoppar. Identity shape är inte beständig identitet. 25s per CLI-call, 2 MiB response parse bound efter capture. Ingen raw output, inga principal/role names/IDs/conditiontext, inga secrets eller keys/SAS-anrop. Ingen Graph, data-plane, restore, writes, role assignment/deployment eller källkontakt.

Returnerar **mönsterstatistik för de två observerade tilldelningsraderna**, inte användare, unika principals eller alla roller. 14 fasta diagnostiska operationer: account write/delete, key list, account/service SAS, delegation key, restore, policy write/delete, container delete, role assignment/definition write, blob write/delete. Matchar case-insensitive Azure wildcard * och subtraherar NotActions/NotDataActions endast i respektive permission block; union över block, ingen sammanblandning control/data plane. Definition med felaktigt/okänt svar/ID/permission shape ger unknown (inte noll). Max 32 blocks, 1000 patterns per list, 256 chars per pattern; endast enkla wildcard/actiontecken. Ett pattern_allows är potentiellt grant i roll-definitionen, pattern_not_granted är inte deny/effective access. Ej fullständig lista över bypass, deny assignments, ABAC conditions, grupper, PIM, descendant scopes, SAS-utställning, inbyggd policy, management group/tenant-administration, eller recovery/backup. Alla sex authority-flaggor false; även två negativa pattern-resultat ger inte readiness.

275/275 lokala Python 3.12-tester OK (+6): exakta GET paths, duplicate role definition dedup, scope/identity/paginering/denial/malformed/overflow, wildcard och NotActions-union samt control/data separation. Ingen verklig Azure CLI i testet; hosted CI återstår.

## Ägarkörd uppföljning efter merge och grön CI

Hämta aktuellt main-skript på nytt, granska innehållet, kontrollera privat katalog/prenumeration. Spara filen som `rewetting_pilot_azure_custody_inventory.py`. I befintlig Cloud Shell:

```bash
python3 rewetting_pilot_azure_custody_inventory.py \
  --subscription "$(az account show --query id -o tsv)" \
  --confirm-private-subscription --role-followup
```

Returnera endast sanerad JSON-rad. Stoppa om ny resurs, login/katalogbyte/installation eller behörighet krävs. Vid scope/shape-avvikelse: rapportera stopp, vidga inte automatiskt.

## Utvecklingsplan

1. Bedöm rollmönster som begränsat underlag för separat custody-domän. Full effective RBAC/ABAC/grupp/PIM/deny, Shared Key/SAS och admin-/restore-domän kvarstår; ingen befintlig container godkänns. Separat beslut om kandidat, retention/kostnad/avveckling.
2. Förbered offline explicit role-/subject-binding testkontrakt för valt requester/owner-approver-upplägg. Negativa kontroller för samma subject, falsk service-owner, fel issuer/audience/scope/request/run, återkallelse, krasch/replay och oberoende administrativ recovery. Personlig approval och faktisk F03/authenticated clock/custody måste senare verifieras; inga riktiga anrop/behörigheter.
3. Verifierad oberoende custody, authenticated fresh head/CAS/epoch, clock/expiry/revocation/recovery, ny granskad aktiveringsrevision och explicit autentiserad tidsbegränsad engångsapproval före verklig källkontakt. Tidigare inert run får aldrig återanvändas.
4. Senast verifierad PM #103 12/56 adapterevidens, 44 utan; återvätning completeness/freshness unknown. Övrig metadata-only adaptermappning kan fortgå separat. Inga kund-/rättighets-/schema-/publiceringsändringar.
