#!/usr/bin/env bash
# Read-only Azure candidate inventory. Run in an existing Bash Cloud Shell,
# after verifying that its active subscription is the intended private one.
# No registration, installation, provisioning, data transfer or pilot approval.
(
set -u
export AZURE_EXTENSION_USE_DYNAMIC_INSTALL=no
export AZURE_CORE_COLLECT_TELEMETRY=no
for tool in az jq curl timeout; do
    command -v "$tool" >/dev/null 2>&1 || { printf '%s\n' 'STOP: required existing tool unavailable'; exit 1; }
done
region=swedencentral
account="$(timeout 20s az account show --query '{id:id,state:state}' --only-show-errors -o json 2>/dev/null)" || {
    printf '%s\n' 'STOP: subscription unavailable'; exit 1;
}
sub="$(printf '%s' "$account" | jq -er 'select(.state=="Enabled") | .id | select(type=="string" and test("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"))' 2>/dev/null)" || {
    printf '%s\n' 'STOP: enabled subscription not confirmed'; exit 1;
}
unset account
# Every authenticated command below is read-only and pinned to one subscription.
azget() {
    local value
    value="$(timeout 45s az "$@" --subscription "$sub" --only-show-errors -o json 2>/dev/null)" || { printf null; return; }
    printf '%s' "$value"
}
normalize() {
    local raw="$1" filter="$2" result
    result="$(printf '%s' "$raw" | jq -ec "$filter" 2>/dev/null)" || { printf null; return; }
    printf '%s' "$result"
}
printf '%s\n' '{"schema":"property_azure_candidate_inventory_v1","region":"swedencentral","subscription_enabled":true,"pilot_ready":false,"provisioning_authorized":false,"verdict":"read_only_inventory_no_go"}'
for ns in Microsoft.Compute Microsoft.Network Microsoft.Storage Microsoft.Consumption; do
    raw="$(azget provider show --namespace "$ns" --query registrationState)"
    value="$(normalize "$raw" 'select(type=="string" and IN("Registered","NotRegistered","Registering","Unregistering"))')"
    jq -nc --arg section provider --arg ns "$ns" --argjson state "$value" '{section:$section,namespace:$ns,state:$state}'
done

raw="$(azget vm list-skus --location "$region" --resource-type virtualMachines --all --query "[?name=='Standard_D4as_v5'||name=='Standard_D4ds_v5'||name=='Standard_E4bds_v5'].{name:name,family:family,capabilities:capabilities,restrictions:restrictions}")"
skus="$(normalize "$raw" 'select(type=="array") | map(select(.name|IN("Standard_D4as_v5","Standard_D4ds_v5","Standard_E4bds_v5")) | {name, family:(.family|select(type=="string" and test("^[A-Za-z0-9]{1,80}$"))), vcpu:([.capabilities[]? | select(.name=="vCPUs") | .value|tonumber?]|if length==1 then .[0] else null end), memory_gib:([.capabilities[]? | select(.name=="MemoryGB") | .value|tonumber?]|if length==1 then .[0] else null end), temp_mb:([.capabilities[]? | select(.name=="MaxResourceVolumeMB") | .value|tonumber?]|if length==1 then .[0] else null end), restrictions:(.restrictions|if type=="array" then {count:length, location_count:([.[]|select(.type=="Location")]|length), zone_count:([.[]|select(.type=="Zone")]|length)} else null end)})')"
jq -nc --argjson rows "$skus" '{section:"sku_candidates",rows:$rows}'

raw="$(azget vm list-usage --location "$region" --query '[].{family:name.value,used:currentValue,limit:limit}')"
quota="$(normalize "$raw" 'select(type=="array") | map(select(.family=="cores" or (.family|type=="string" and test("^standard(DAS|DDS|EBDS)v5Family$";"i"))) | {family,used:(.used|numbers),limit:(.limit|numbers)})')"
jq -nc --argjson rows "$quota" '{section:"regional_and_family_quota",rows:$rows}'

for kind in vnet nsg route-table public-ip; do
    raw="$(azget network "$kind" list --query "length([?location=='$region'])")"
    value="$(normalize "$raw" 'numbers|select(.>=0 and floor==.)')"
    jq -nc --arg kind "$kind" --argjson count "$value" '{section:"network_inventory_count",kind:$kind,count:$count}'
done
raw="$(azget network nat gateway list --query "length([?location=='$region'])")"
value="$(normalize "$raw" 'numbers|select(.>=0 and floor==.)')"
jq -nc --argjson count "$value" '{section:"network_inventory_count",kind:"nat_gateway",count:$count}'

# This is an existence/size check of the prior documented image, not trust.
image=Canonical:ubuntu-24_04-lts:server:24.04.202612030
raw="$(azget vm image show --location "$region" --urn "$image" --query '{diskGiB:osDiskImage.sizeInGb,hyperVGeneration:hyperVGeneration,architecture:architecture}')"
value="$(normalize "$raw" 'select(type=="object") | {disk_gib:(.diskGiB|if type=="number" then . else null end), generation:(.hyperVGeneration|if IN("V1","V2") then . else null end), architecture:(.architecture|if IN("x64","Arm64","arm64") then . else null end)}')"
jq -nc --arg urn "$image" --argjson metadata "$value" '{section:"historic_image_candidate",urn:$urn,metadata:$metadata,trust_verified:false}'

# GET only; names, contact information and subscription IDs are eliminated.
raw="$(azget rest --method get --url "https://management.azure.com/subscriptions/$sub/providers/Microsoft.Consumption/budgets?api-version=2024-08-01" --query '{budgets:value[].properties.{amount:amount,timeGrain:timeGrain,currentSpend:currentSpend.amount,unit:currentSpend.unit},next:nextLink}')"
value="$(normalize "$raw" 'select(type=="object" and (.budgets|type=="array")) | {rows:(.budgets|map({amount:(.amount|if type=="number" then . else null end),timeGrain:(.timeGrain|if IN("Monthly","Quarterly","Annually","BillingMonth","BillingQuarter","BillingAnnual") then . else null end),current_spend:(.currentSpend|if type=="number" then . else null end),currency:(.unit|if IN("SEK","USD","EUR") then . else null end)})),more_pages:(.next!=null and .next!="")}')"
jq -nc --argjson evidence "$value" '{section:"budget_metadata",evidence:$evidence,hard_cap_verified:false}'

# Public retail-price requests contain no Azure subscription ID or credentials.
# No automatic pagination; incomplete/duplicate/no matching meters need review.
price() {
    local kind="$1" key="$2" filter="$3" raw evidence
    raw="$(curl --fail --silent --show-error --connect-timeout 8 --max-time 25 --max-filesize 2097152 --get --data-urlencode "currencyCode='SEK'" --data-urlencode "\$filter=$filter" 'https://prices.azure.com/api/retail/prices' 2>/dev/null)" || raw=null
    evidence="$(normalize "$raw" 'select(type=="object" and (.Items|type=="array")) | {more_pages:(.NextPageLink!=null and .NextPageLink!=""),rows:(.Items|map(select(.currencyCode=="SEK" and (.retailPrice|type=="number") and (.meterName|type=="string") and (.productName|type=="string") and (.skuName|type=="string")) | select(([.meterName,.productName,.skuName]|join(" ")|test("Windows|Spot|Low Priority";"i"))|not) | {product:.productName,sku:.skuName,meter:.meterName,unit:.unitOfMeasure,price_sek:.retailPrice,effective:.effectiveStartDate,meter_id:.meterId,primary:.isPrimaryMeterRegion}))}')"
    jq -nc --arg kind "$kind" --arg candidate "$key" --argjson evidence "$evidence" '{section:"retail_prices",kind:$kind,candidate:$candidate,evidence:$evidence,quote_verified:false}'
}
for sku in Standard_D4as_v5 Standard_D4ds_v5 Standard_E4bds_v5; do
    price compute "$sku" "armRegionName eq '$region' and serviceName eq 'Virtual Machines' and armSkuName eq '$sku' and priceType eq 'Consumption'"
done
for disk in 'E3 LRS' 'E4 LRS'; do
    price disk "$disk" "armRegionName eq '$region' and productName eq 'Standard SSD Managed Disks' and skuName eq '$disk' and priceType eq 'Consumption'"
done
printf '%s\n' '{"section":"final","pilot_ready":false,"provisioning_authorized":false,"data_transfer_authorized":false,"status":"inventory_only_review_required"}'
)
