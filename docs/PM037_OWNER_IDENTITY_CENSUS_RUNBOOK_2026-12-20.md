# PM-037/038 – avgränsad ägarkörd identitetscensus (2026-12-20)

Ägaren godkände i chatten förberedelse av en skrivskyddad engångsinventering i befintlig privat Azure Cloud Shell. Ingen godkänd resurs-, roll-, nyckel-, consent-, licens- eller kostnadsändring. Ingen faktisk Azure-/Graph-körning i utvecklingssessionen. Owner choice tidigare: ensam ägare godkänner publicering, separat teknisk verifierare och checkpointförvaring. Ej personoberoende bevis.

## Varför endast befintlig pilot

Control [F03 pilot bootstrap](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/bee37df54dc3416d3c6e339ef95f50afb2bef9fa/docs/F03_ENTRA_PILOT_BOOTSTRAP.md) dokumenterar existerande single-tenant skogssikt-approval-pilot och associerad SP, owner-only assignment, tidigare ägarrapporterade tomma grants och privat baslinje. Det är inte en verifierad approval authority eller PM-scope. Bekräfta exakt original privat tenant/owner och pilot client ID lokalt från tidigare känd privat portal, aldrig via chatten eller modellantagande. PM-027:s tidigare inventory/rollcensus visar att delad admin/restore-domän inte är verifierad independent witness; upprepa inte hela den inventeringen eller läs annan lagring nu. Ingen verifierar-/custodian-identitet väljs eller provisioneras.

## Scope och dokumenterade läsytor

Fixerat max åtta CLI-invokationer (account show, sju explicita GET). Graph v1.0: /me (id), [application via appId](https://learn.microsoft.com/en-us/graph/api/application-get?view=graph-rest-1.0), [servicePrincipal via appId](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-get), [incoming assignment](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list-approleassignedto), [outgoing app role](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list-approleassignments?view=graph-rest-1.0), [delegated grant](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list-oauth2permissiongrants?view=graph-rest-1.0); [ARM subscription role assignment list](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-subscription?view=rest-authorization-2022-04-01) 2022-04-01 med exakt principalId-filter. Endast specificerad privat prenumeration/AzureCloud/Enabled/user, original tenant/owner, exakt pilot appId/namn/single tenant och SP tenant binding, högst 100 rader/sida, 25s per CLI-invocation, 2 MiB response parse bound efter capture. Ingen explicit pagination/retry, men Azure CLI kan internt förnya befintlig token/retry; invocation ceiling ej transportgräns. Ingen az login, account set, install, consent, ny credential/key/SAS eller blob/data plane/source contact. Ingen selektion av keyCredentials/passwordCredentials; credential metadata och MFA/CA/PIM/deny/effective privileges, verifierare/checkpoint/auktoritet kvar okända. Current SP grants/role counters är returnerade metadata, ej effektiva tenant-wide permissions. Graph kan ha eventual consistency. Vid avvikelse, denial eller nästa sida STOP; ingen permission escalation eller ny körning utan review. Ingen raw ID/URL/token/credential/grant text i report; booleans och counts, unknown null. Fullständigt metadataresultat är inte readiness.

## Ägarkörning efter merge och grön CI

Öppna **befintlig privat** Azure Cloud Shell Bash i rätt privat konto/katalog/prenumeration. Om Cloud Shell kräver ny resurs/lagring, inloggning i ny katalog, installation eller consent: stoppa. Kontrollera original privat tenant ID, subscription ID, owner object ID och den existerande pilotens Application (client) ID i egen känd portal. Svaren matas lokalt i dolda prompter, ska aldrig skickas till chatten eller läggas i shell-historik. Avbryt om terminalen inte kan dölja input. Kör exakt block en gång efter merge/gröna checks; lokal bekräftelse är inte en durable one-shot authority. Återrapportera endast slutlig sanerad JSON-rad eller HOLD-status; inga skärmdumpar med ID/namn. Ingen automatisk omkörning.

```bash
(
set -euo pipefail
umask 077
DIR="$(mktemp -d)"
FILE="$DIR/pm037_owner_identity_census.py"
curl --disable --proto '=https' --noproxy '*' --fail --silent --show-error \
  --connect-timeout 10 --max-time 25 --max-filesize 32768 --retry 0 \
  --output "$FILE" \
  'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/f9aefc6e998b757c3f4bd813ff38f71676c9a85f/scripts/pm037_owner_identity_census.py'
test "$(wc -c < "$FILE")" -eq 9137
printf '%s  %s\n' 'e463459977ec31e8c45abc16ea2b5a9c015ab8eae6be0a20f52a13e0741cdd6d' "$FILE" | sha256sum -c
python3 -I -B "$FILE" --plan
python3 -I -B "$FILE" --owner-run
)
```

Skriptpinnen f9aefc6e998b757c3f4bd813ff38f71676c9a85f, SHA-256 e463459977ec31e8c45abc16ea2b5a9c015ab8eae6be0a20f52a13e0741cdd6d, 9137 bytes. Sex lokala mocktester success, --plan verifierad offline; hosted CI återstår. Ingen live Graph eller ARM körd här. Först tolka sanerat underlag: avvikelse utreds read-only; om match, identifiera separat verifierare/checkpoint scope och granska F03 freshness/issuer/subject/decision binding. Ingen publicering eller giltig attest (tidigare #148 held). Ordinary collector/publisher/schedule oförändrade.
