#!/usr/bin/env bash
# Targeted read-only follow-up after the owner-reported v1 inventory.
(
set -u
export AZURE_EXTENSION_USE_DYNAMIC_INSTALL=no AZURE_CORE_COLLECT_TELEMETRY=no
for tool in az jq curl timeout; do
    command -v "$tool" >/dev/null 2>&1 || { echo 'STOP: required tool unavailable'; exit 1; }
done
account="$(timeout 20s az account show --query '{id:id,state:state}' --only-show-errors -o json 2>/dev/null)" || { echo 'STOP: subscription unavailable'; exit 1; }
sub="$(printf '%s' "$account" | jq -er 'select(.state=="Enabled") | .id | select(type=="string" and test("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"))' 2>/dev/null)" || { echo 'STOP: enabled subscription not confirmed'; exit 1; }
unset account
region=swedencentral
# Never emit raw stdout/stderr. Exit code 124 indicates a timeout.
capture() {
    local section="$1" filter="$2" raw rc=0 evidence=null
    shift 2
    raw="$("$@" 2>/dev/null)" || rc=$?
    if [ "$rc" -eq 0 ]; then
        evidence="$(printf '%s' "$raw" | jq -ec "$filter" 2>/dev/null)" || evidence=null
    fi
    jq -nc --arg section "$section" --argjson rc "$rc" --argjson evidence "$evidence" '{section:$section,exit_code:$rc,evidence:$evidence}'
}
azread() {
    timeout 120s az "$@" --subscription "$sub" --only-show-errors -o json
}
printf '%s\n' '{"schema":"property_azure_candidate_followup_v1","region":"swedencentral","pilot_ready":false,"provisioning_authorized":false}'
# Target cheapest candidate only, exact match after CLI partial-size search.
capture sku_d4as 'select(type=="array") | {returned_count:length,rows:[.[]|select(.name=="Standard_D4as_v5")|{name,vcpu:([.capabilities[]?|select(.name=="vCPUs")|.value|tonumber?]|if length==1 then .[0] else null end),memory_gib:([.capabilities[]?|select(.name=="MemoryGB")|.value|tonumber?]|if length==1 then .[0] else null end),restriction_count:(.restrictions|if type=="array" then length else null end),location_restrictions:(.restrictions|if type=="array" then map(select(.type=="Location"))|length else null end),zone_restrictions:(.restrictions|if type=="array" then map(select(.type=="Zone"))|length else null end)}]}' \
    azread vm list-skus --location "$region" --size Standard_D4as_v5 --resource-type virtualMachines --all
# Direct documented ARM GET, retains pagination state instead of hiding it.
capture quota 'select(type=="object" and (.value|type=="array")) | {returned_count:(.value|length),more_pages:(.nextLink!=null and .nextLink!=""),rows:[.value[]|select(.name.value|type=="string" and test("^(cores|standard(DAS|DDS|EBDS)v5Family)$";"i"))|{family:.name.value,used:(.currentValue|if type=="number" then . else null end),limit:(.limit|if type=="number" then . else null end)}]}' \
    azread rest --method get --url "https://management.azure.com/subscriptions/$sub/providers/Microsoft.Compute/locations/$region/usages?api-version=2025-04-01"
capture route_tables 'select(type=="array" and all(.[];(.location|type)=="string")) | {regional_count:([.[]|select(.location=="swedencentral")]|length)}' \
    azread network route-table list
capture image_disk_metadata 'select(type=="object") | {disk_gib:(.osDiskImage.sizeInGb // .osDiskImage.sizeInGB // null|if type=="number" then . else null end),disk_bytes:(.osDiskImage.sizeInBytes|if type=="number" then . else null end),generation:(.hyperVGeneration|if IN("V1","V2") then . else null end),architecture:(.architecture|if IN("x64","Arm64","arm64") then . else null end),trust_verified:false}' \
    azread vm image show --location "$region" --urn Canonical:ubuntu-24_04-lts:server:24.04.202612030
# Public price endpoint: filter on meter rather than previous SKU/product pair.
# Individual filters are exact queries, missing rows/pagination are unknowns.
for meter in 'E3 LRS Disk' 'E4 LRS Disk' 'E6 LRS Disk'; do
    capture "disk_$meter" 'select(type=="object" and (.Items|type=="array")) | {more_pages:(.NextPageLink!=null and .NextPageLink!=""),rows:[.Items[]|select(.currencyCode=="SEK" and (.retailPrice|type=="number") and (.meterName|IN("E3 LRS Disk","E4 LRS Disk","E6 LRS Disk")))|{product:.productName,meter:.meterName,sku:.skuName,price_sek:.retailPrice,unit:.unitOfMeasure,primary:.isPrimaryMeterRegion}]}' \
        curl --fail --silent --show-error --connect-timeout 10 --max-time 60 --max-filesize 2097152 --get --data-urlencode "currencyCode='SEK'" --data-urlencode "\$filter=armRegionName eq '$region' and meterName eq '$meter' and priceType eq 'Consumption'" 'https://prices.azure.com/api/retail/prices'
done
printf '%s\n' '{"section":"final","pilot_ready":false,"provisioning_authorized":false,"data_transfer_authorized":false}'
)
