#!/usr/bin/env bash
# One-time Azure bootstrap for the dedicated national-harvest WORM policy locker.
# Run manually in Azure Cloud Shell after reviewing this script. It changes Azure RBAC/Entra.
set -euo pipefail

SUBSCRIPTION_ID="e758647f-da18-4063-adfd-f1ce79d5d2af"
TENANT_ID="1aca8cf3-88c0-4883-8e34-7ef391fec619"
RESOURCE_GROUP="rg-skogskoll-data"
ACCOUNT="stskogkolldata"
CONTAINER="skogsstyrelsen-national-harvest"
APP_NAME="skog-national-harvest-worm-locker"
ROLE_NAME="Skog National Harvest WORM Policy Locker"
GITHUB_REPOSITORY="dahlinrobert-lgtm/Skog"
GITHUB_ENVIRONMENT="national-harvest-worm-lock"

az account set --subscription "$SUBSCRIPTION_ID"
test "$(az account show --query tenantId -o tsv)" = "$TENANT_ID"

SCOPE="$(az storage account show -g "$RESOURCE_GROUP" -n "$ACCOUNT" --query id -o tsv)/blobServices/default/containers/$CONTAINER"
test -n "$SCOPE"
echo "Target scope: $SCOPE"

if az ad app list --display-name "$APP_NAME" --query '[0].appId' -o tsv | grep -q .; then
  echo "ABORT: app '$APP_NAME' already exists. Inspect it manually; this script is intentionally non-idempotent."
  exit 2
fi

APP_JSON="$(az ad app create --display-name "$APP_NAME" --sign-in-audience AzureADMyOrg -o json)"
APP_ID="$(python -c 'import json,sys; print(json.load(sys.stdin)["appId"])' <<< "$APP_JSON")"
APP_OBJECT_ID="$(python -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<< "$APP_JSON")"
SP_JSON="$(az ad sp create --id "$APP_ID" -o json)"
SP_OBJECT_ID="$(python -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<< "$SP_JSON")"

FEDERATED_FILE="$(mktemp)"
cat > "$FEDERATED_FILE" <<JSON
{
  "name": "github-actions-national-harvest-worm-lock",
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:dahlinrobert-lgtm@334291082/Skog@1431628710:environment:$GITHUB_ENVIRONMENT",
  "description": "GitHub Actions OIDC for the conditional one-time WORM policy lock workflow.",
  "audiences": ["api://AzureADTokenExchange"]
}
JSON
az ad app federated-credential create --id "$APP_OBJECT_ID" --parameters "@$FEDERATED_FILE" --output none
rm -f "$FEDERATED_FILE"

ROLE_FILE="$(mktemp)"
cat > "$ROLE_FILE" <<JSON
{
  "Name": "$ROLE_NAME",
  "IsCustom": true,
  "Description": "List/read blobs, read the target container and immutability policy, and lock that policy only. No blob write/delete or policy mutation other than lock.",
  "Actions": [
    "Microsoft.Storage/storageAccounts/blobServices/containers/read",
    "Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies/read",
    "Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies/lock/action"
  ],
  "NotActions": [],
  "DataActions": [\n    "Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read"\n  ],
  "NotDataActions": [],
  "AssignableScopes": ["/subscriptions/$SUBSCRIPTION_ID"]
}
JSON
az role definition create --role-definition "@$ROLE_FILE" --output none
rm -f "$ROLE_FILE"
ROLE_ID="$(az role definition list --name "$ROLE_NAME" --query '[0].name' -o tsv)"
az role assignment create --assignee-object-id "$SP_OBJECT_ID" --assignee-principal-type ServicePrincipal --role "$ROLE_ID" --scope "$SCOPE" --output none

echo
echo "Bootstrap completed. Verify the role assignment and federated credential before configuring GitHub."
echo "AZURE_WORM_LOCK_CLIENT_ID=$APP_ID"
echo "AZURE_TENANT_ID=$TENANT_ID"
echo "AZURE_SUBSCRIPTION_ID=$SUBSCRIPTION_ID"
echo "AZURE_WORM_LOCK_PRINCIPAL_ID=$SP_OBJECT_ID"
echo "ROLE_DEFINITION_ID=$ROLE_ID"
echo "SCOPE=$SCOPE"
