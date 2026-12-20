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


## 2026-12-20 – targeted ARM diagnostic executed, HOLD; portal observation proposed

#2027 verified merged at 61f7f3f808b5bb08db414d9db4be2f4eb33862a8; [Snapshot CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50681078872) and [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50681078846) success. Owner reported one targeted run of exact 22225922852f63abf71403454f82d87132fb9e76 pin, SHA/size check OK, cli_invocations=4; context_matches/owner_matches/pilot_sp_matches=true. Last stage subscription_roles, status=held, diagnostic_category=cli_nonzero, observed_error_token=null, role_page_complete=false, returned_subscription_role_count=null. All authority, effectiveness, fresh MFA, verifier, checkpoint and execution/publication flags false. This is owner-reported evidence, not an independent attestation. Code confirms cli_nonzero means subprocess returned nonzero after stdout/stderr size check, not timeout, JSON parsing or role-page validation. Null token means no unique allowlisted match; it does not identify a cause or establish access denial, and null count is not zero. No raw text/identifiers retained. The bounded owner-run authorization is consumed; do not rerun.

Offline comparison: [Microsoft REST RBAC guide](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-list-rest) shows quoted principalId filter while [SDK scope documentation](https://learn.microsoft.com/en-us/python/api/azure-mgmt-authorization/azure.mgmt.authorization.v2022_04_01.aio.operations.roleassignmentsoperations?view=azure-python) describes it without quotes. Existing code uses unquoted UUID in URL-encoded filter; syntax/CLI/auth/transport are hypotheses, no proven cause. Prefer separate owner read-only portal observation before more scripted calls: existing exact private subscription > Access control (IAM) > Check access > User, group, or service principal > exact existing skogssikt-approval-pilot service principal, match its object ID locally (not app registration object ID). [Microsoft portal instructions](https://learn.microsoft.com/en-us/azure/role-based-access-control/check-access?tabs=default). Report only identity match, visible role count or unavailable, scope at/inherited and any denial indicator if visible; no IDs, screenshots with private data, or other principals. This portal view does not list child-scope assignments and is not equivalent to the original API query, effective permissions, or proof of independence. Stop if unavailable; do not add/activate role, consent, change permissions, or create resources. No automatic fallback/retry or new scripted call authorized. PM-037-D partial, #148 held and sentinel-only publisher unchanged; separate real verifier/checkpoint, owner auth/freshness, live ordinary PM-038 acceptance/history remain held. No changes to backlog, source status, data overview, runtime, scheduled workflow or costs.


## 2026-12-20 – Owner portal observation inconclusive; retain HOLD

Skog #2035 verified merged at 7ca7362f8629fbf1eff6dade744ef9f436da4490, UI PR CI [50685334006](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50685334006) success. Owner supplied a screenshot of the selected existing pilot by display name at subscription IAM current assignments: rendered role assignments 0 and deny assignments 0, simultaneously a red generic error banner. Record displayed counts only, not verified zeros: observation incomplete, actual count unknown (null); local exact SP identity comparison not independently observed, eligible/child scopes not verified. No raw image, identifiers, private subscription name or access data retained in repo. Both CLI and portal failed to produce reliable role inventory; no cause proven, no new role/permission/consent/activation or retry. Pause this real Azure identity branch; #148/PM-037-D held/partial; independent verifier, checkpoint and owner freshness/authority remain unverified. Resume only after separate agreed scope and reliable metadata, without automatic privilege expansion.
