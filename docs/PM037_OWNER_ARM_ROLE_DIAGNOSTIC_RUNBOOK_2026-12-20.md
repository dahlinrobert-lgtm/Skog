# PM-037/038 – riktad ARM-rolläsningsdiagnostik (2026-12-20)

## Ägarrapporterad delobservation

Skog #1991 mergad c16e4425a32bf9128ef940c8141ef7f5418dae57; [Snapshot #2083 uppföljande körning](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647307879) success, [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50647307883) success. Ägaren rapporterade först input-guard hold, 0 invokationer (bekräftelselösenord i ID-fälten), därefter korrigerad ägarkörning av oförändrad pin f9aefc6e998b757c3f4bd813ff38f71676c9a85f, SHA-256 match. Åtta CLI-invokationer: context/owner/app/SP match true; SP enabled och assignment required true, incoming=1 och endast ägarens default User-tilldelning true; required API resources=0, publicClient/spa/web redirects=0/0/0; outgoing appRoles=0; delegated grants=0. Sista ARM subscription_roles stage held, returned_subscription_role_count=null, metadata_complete=false. Detta är owner-reported, inte oberoende API-verifiering. Ingen raw Azure error, ID eller credential bevaras. Första sju invokationerna (account + sex Graph GET) returnerade de förväntade typerna; sista invokationen försöktes men användbart svar saknas. Inte bevis om nekad behörighet: timeout, CLI failure, response bounds/shape, continuation eller foreign principal möjliga. Null är okänt, aldrig noll. Ingen faktisk effektivitets-/MFA-/approval-/custody-/personoberoende verifiering; ingen publicering eller execution authority.

## Avgränsning och ägarval

Ägaren valde i chatten förberedelse av separat riktad read-only diagnostik enbart för sista kontrollen. Max fyra CLI-invokationer: account show (match original private tenant/subscription/Enabled/AzureCloud/user), Graph /me exact owner-id, exakt pilot servicePrincipal via appId (kontrollera tenant, namn, typ, enabled/assignment-required), därefter exakt tidigare ARM subscription roleAssignments GET 2022-04-01 med principalId eq SP. [ARM list for subscription](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-subscription?view=rest-authorization-2022-04-01). Ingen ny query, alternativ endpoint, retry/pagination, ny behörighet, consent, login/ny resurs, nyckel/credential, data-plane eller write. Max 25s/invokation, 2 MiB per stdout/stderr efter capture, 100 rader; CLI kan internt förnya token/retry. Kör i redan befintlig privat Cloud Shell. Resultat endast sanerade counts, fasta kategorier och eventuell exakt allowlist-token observerad i stderr/stdout, inte auktoritativ felkod eller raw error. Ingen automatisk omkörning; rollsidans count ej effective RBAC. 8/8 mockade lokala tester plus offline plan. Ingen verklig diagnostikkörning i utvecklingssessionen.

## Kör en gång efter merge och grön CI

Använd samma fyra originalidentifierare från känd privat portal, endast i dolda prompter. Bekräfta med PM037_ARM_DIAGNOSTIC_ONCE endast på sista frågan. Vid krav på ny behörighet/resurs/login/install/consent, avbryt. Returnera endast sanerad JSON eller HOLD. Pinnen 22225922852f63abf71403454f82d87132fb9e76, SHA256 84dd49a3a30827239678040c450f3f16b6ca3f440cb39b57386e55805de9527e, 8329 byte.

```bash
(
set -euo pipefail
umask 077
DIR="$(mktemp -d)"
FILE="$DIR/pm037_owner_arm_role_diagnostic.py"
curl --disable --proto '=https' --noproxy '*' --fail --silent --show-error \
  --connect-timeout 10 --max-time 25 --max-filesize 32768 --retry 0 \
  --output "$FILE" \
  'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/22225922852f63abf71403454f82d87132fb9e76/scripts/pm037_owner_arm_role_diagnostic.py'
test "$(wc -c < "$FILE")" -eq 8329
printf '%s  %s\n' '84dd49a3a30827239678040c450f3f16b6ca3f440cb39b57386e55805de9527e' "$FILE" | sha256sum -c
python3 -I -B "$FILE" --plan
python3 -I -B "$FILE" --owner-run
)
```

Därefter tolka kategorin, inte automatiskt öppna rättigheter. Om den returnerade sidan är komplett kan count registreras som separat metadataobservation; ingen inferens om alla effektiva rättigheter, identitetsauktoritet eller oberoende extern checkpoint. Om held, stoppa och bedöm exakt nästa avgränsning med ägaren. PM-037-D partial, #148 held, ordinarie sentinel-only publicering oförändrad.
