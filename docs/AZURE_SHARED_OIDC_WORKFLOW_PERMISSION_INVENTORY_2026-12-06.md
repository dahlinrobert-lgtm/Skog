## Built-in role definition cross-check

Microsoft Learn documents the following permissions for built-in `Storage Blob Data Contributor` (RoleDefinitionId `ba92f5b4-2d11-453d-a403-e96b0029c9fe`).

**Actions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/write`
- `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey/action`

**DataActions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action`

The published definition has no `NotActions` or `NotDataActions`. The role therefore permits more than the operations observed in the reviewed workflows: it also permits deleting containers, deleting/moving blobs, and writing container properties. At Storage Account scope, this permission surface spans containers under the account.

This is Microsoft's published built-in role definition, not a separate live export of the tenant's role definition. Source: [Microsoft Learn – Azure built-in roles for Storage](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/storage). The actual assignment and its Storage Account scope were separately verified in the Azure export documented in PR #1010.

**Implication:** do not use Storage Blob Data Contributor as the template for the Lantmäteriet container role. Derive a custom role from the operations required by the actual Lantmäteriet pipeline. Exclude container-delete and blob-delete/move if historical originals must be preserved. A role without delete still needs create-only uploads, unique names, and immutability where required; write permission alone is not append-only protection.

---

# Azure shared OIDC workflow permission inventory – 2026-12-06

## Scope and method

Reviewed the current `main` branch of `dahlinrobert-lgtm/Skog` after PR #1010 was merged. The review searched GitHub code for `azure/login@v2`, `AZURE_CLIENT_ID`, and `id-token: write`, then fetched and inspected the matching workflow files and relevant Python storage scripts.

This is a code/configuration inventory. It is not a live Azure authorization test and does not reveal GitHub secret values.

## Workflows using the shared repository secrets

The following 11 workflows use the same named repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, and `AZURE_SUBSCRIPTION_ID` with `azure/login@v2`:

| Workflow | Container(s) | Observed Azure operations |
|---|---|---|
| `test-azure-blob-oidc.yml` | `metadata` | List containers; delete pre-existing test blob; upload with overwrite enabled; read blob properties |
| `sync-kungjort-azure.yml` | `metadata`, `kungjort-raw`, `kungjort-changes` | Read state, batches and indexes; create-only batch writes; overwrite state and selected indexes; read back quality report |
| `migrate-kungjort-archive-to-azure.yml` | `kungjort-raw`, `kungjort-changes` | Inspect existing blobs and properties; create missing blobs with overwrite disabled; verify properties |
| `police-events.yml` | `police-events` | Create run segment and manifest with overwrite disabled; download and verify |
| `police-events-azure-audit.yml` | `police-events` | List blobs; read manifests, metadata and properties; deep audit downloads content for hash verification |
| `police-events-azure-restore.yml` | `police-events` | List and download archive objects; local restore only |
| `police-events-azure-backfill.yml` | `police-events` | Create container if absent; create legacy blob and manifest with overwrite disabled; download and verify |
| `police-event-history-analysis.yml` | `police-events` | Read/restore archive locally for analysis; publish GitHub Actions artifacts |
| `polisen-official-api-evaluation.yml` | `police-events` | Create snapshot and manifest with overwrite disabled; download and verify |
| `viltdata-azure-archive.yml` | `viltdata-kill-statistics` | Create-only snapshot upload; audit/list/read; download restore to a new local directory |
| `viltdata-azure-storage-smoke-test.yml` | `viltdata-kill-statistics` | Create container if absent; create-only synthetic blob and manifest; read back and verify |

## Findings

1. All 11 workflows reference the same *named* repository secrets. Secret values are not accessible through the GitHub integration, so source inspection alone cannot prove that every workflow authenticates as the exact Entra service principal named `skogskoll-github-actions`.
2. The Azure RBAC export documented in PR #1010 verifies a `Storage Blob Data Contributor` assignment at Storage Account scope on `stskogkolldata` for service principal Object ID `3e2c096b-326c-432e-aa0c-e6a161efd74e`.
3. The OIDC smoke test contains a blob delete operation and an upload with overwrite enabled. Kungjort synchronization overwrites state and selected index blobs. Most reviewed archival writes are create-only (`overwrite=False`).
4. Police backfill and Viltdata smoke test can create their target containers if absent. This is a container-management operation, distinct from blob data read/write.
5. The national-harvest workflows use dedicated identities/environment configuration and are excluded from the 11 shared-secret workflows.
6. No Lantmäteriet ingestion workflow is part of this shared identity inventory.

## Design implications for Lantmäteriet

Do not copy the shared Contributor role into the Lantmäteriet design. The separate `skogskoll-lantmateriet` app registration and federated credential should be used. The container already exists, so its workflow should not need container creation. Prefer unique object names, create-only writes, manifests and readback SHA-256 verification. Do not grant delete unless a documented pipeline operation requires it. Evaluate separate writer and reader identities if their needs differ.

## Remaining verification

- Confirm the repository secret's actual `AZURE_CLIENT_ID` against the Entra app registration and service principal; GitHub secret values cannot be read with the available integration.
- Inspect the complete built-in role definition, especially `Actions` and `DataActions`.
- After Lantmäteriet operations are implemented, derive a custom data-plane role from those concrete operations and test allowed and denied operations at container scope.

No Azure RBAC, Entra, OIDC, workflow, or blob configuration was changed during this inventory. No Azure data was uploaded or deleted. OAPIF remains separate.
