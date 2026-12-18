# PM-027 – ägarens scopeobservation och avgränsad rolldefinitionsgranskning (2026-12-18)

## Mottagen evidens

[#1696](https://github.com/dahlinrobert-lgtm/Skog/pull/1696) mergad `fa1adbadf9f3b326923946cc460df4328d5bd865`. [#1694](https://github.com/dahlinrobert-lgtm/Skog/pull/1694) och [offline CI #32](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327827139) tidigare verifierade 414/414. Ägarens Cloud Shell-utskrift (2026-12-18) visar OK två gånger för förväntad SHA-256 `0b7c5a9c876e5ee18b0f83d0e5868fede2de1345e4b1e3b1772d841a15ff7fc0` på commit `4e936d01e2094afa0c69b54ebaf0a2ffb4242201`, hjälp med --scope-followup och sanerad JSON med schema `pm027_azure_custody_scope_followup_v1`, status `scope_metadata_observed_not_effective_access`. Detta är ägarrapporterad observation, inte oberoende Azure-attestation.

| Returnerad metadata | Antal |
| --- | ---: |
| Role assignments | 5 |
| Container / account / subscription | 3 / 1 / 1 |
| Resource group / unverified management group / unverified tenant root | 0 / 0 / 0 |
| ServicePrincipal / User (rader, inte unika identiteter) | 4 / 1 |
| Övrig eller unknown principal type | 0 |
| Condition absent / present / unknown | 5 / 0 / 0 |
| Deny assignments | 0 |

Båda page-status returned_page_observed; samtliga deny-underkategorier 0. Ingen deny i returnerad sida bevisar inte frånvaro av samtliga deny-vägar eller effektiv åtkomst. Effective permissions, principal mapping, groups, management group ancestry, PIM, independent custody, execution, provider selected, provisioning och source contact återstår/false. Formmatchning bevarar inte identiteter över tid.

Tidigare ägarrapporterad policy Unlocked/1 dag, Shared Key allowed och två rollrader med potentiella grants för alla 14 fasta diagnostiska operationer kvarstår som separata observationer. Inget kompromissbevis; inget verifierat witness. Ingen ändring av befintligt konto eller låsning rekommenderas på detta underlag.

## Offline kandidat

Nytt explicit ömsesidigt exklusivt --scope-role-followup återanvänder scope-census och kräver exakt observerad form (5 rader, 3/1/1 scopes, 4/1 principal types, alla utan condition, 0 deny och två kompletta returnerade sidor). Annars stopp utan rolldefinitionsanrop. Shape är inte identitetsbindning. Alla referenser valideras före definition-GET; högst fem distinkta referenser i samma prenumeration eller global rolldefinitionsväg, deduplicerade. Högst tio CLI-invokationer i skriptet inklusive account show; inga retries, pagination, Graph/PIM, tokenutskrift, data-plane, keys/SAS, policy/role writes, restore eller källkontakt. Endast sanerade fasta counts/status; raw identifiers och permissions returneras inte.

14 redan definierade operationer granskas per returnerat assignment-scope med samma actions/notActions/dataActions/notDataActions-mönster som tidigare. Resultatet är en **definitionsmönsterklassificering**, inte en utvärdering av scope-applicability (exempel: ett konto-actionmönster i en container-roll betyder inte att den tilldelningen ger kontoåtkomst). Saknade/nekade/felaktiga definitioner blir unknown och incomplete. Ej union per principal, ABAC, deny/PIM/group eller effective grants. Alla tidigare fail-closed-flaggor false; scope_applicability_evaluated=false.

Microsoft Learn: [role definitions](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-definitions), [role assignment scope](https://learn.microsoft.com/en-us/azure/role-based-access-control/scope-overview). Implementation använder befintlig begränsad GET och definitionsvalidering, inte en komplett Azure RBAC evaluator.

Testat lokalt Python 3.12.16: 38/38 Azure-fixturetester; hela offline-sviten 421/421 (+7). Kontroll av exakt anropsväg, dedup/8 respektive 10 anrop, separata scope-counts, ändrad form, foreign/malformed references, nekade/felaktiga definitioner, privat context och CLI-exklusivitet. Hosted CI återstår. Ingen faktisk Azure-körning i utvecklingssessionen.

## Nästa ägarbeslut och fortsatt plan

1. Merge och grön offline CI; verifiera main mot pinnad källa. Endast därefter, om ägaren separat godkänner, en riktad metadata-only körning enligt runbook. Detta är sista planerade definition-pattern census i befintlig miljö; ingen bredare census utan konkret ny fråga/beslut. RETURNERA endast sanerad JSON eller stopp.
2. Avgör om en separat teknisk admin-/restore-domän med ensam ägare kan utredas eller om en separat administratör/medgodkännare krävs. Ägarens tidigare val av personlig manuell approval + separat teknisk requester kvarstår; personoberoendet ej verifierat. Nytt administrationsval inväntas; inget val implicerar godkänd custody.
3. Separat kandidat- och effektivitetsbedömning (RBAC/ABAC, grupp/PIM, deny, nyckel/SAS, recovery/restore, admin-domän och retention/kostnad). Först uttryckligt ägarbeslut om kandidat och eventuell provisioning; ingen förändring eller retention lock i detta steg.
4. Gemensam broker-boundary med F03 för separat PM-027 scope förutsätter verifierad F03-auth/clock samt skyddad auktoritativ engångsstate. F03 publisher-wait kvarstår oförändrat; ingen kontakt från verifier. Inget verkligt source-call, unhold, dispatch eller publicering. Övrig adaptermappning kan fortgå separat.

## Post-merge verifiering – 2026-12-18

[#1700](https://github.com/dahlinrobert-lgtm/Skog/pull/1700) mergad `c8c9964fc938a236d4bd350ba7fa0fe9f08e7aad`. [Offline CI #33](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50330506940) på PR-head `811faafdcec8b1f54b6b81f60addf6a3a9517a72`: rålogg job 155256591818, 421/421 OK, 21.380 s, samtliga sju nya testfall OK. Snapshot #1686 och customer UI #2367 success. Main och pinnad scriptcommit återlästa via GitHub: byteidentiska (blob `65e92ad389fc1809a54a97be14955ee2a4607cc2`, 33406 byte, lokal SHA-256 `46988440e3f09e8b1669b2e979d3f65b444879b86753f6fb7f90d02be74c6708`). Ägaren har bett fortsätta; merge/CI/filgrind passerad, owner-run nedan är nästa steg endast genom ägarens avsiktliga engångskörning i redan autentiserad privat prenumeration. Ingen Azure-körning eller effektiv behörighet verifierad i sessionen. Väntar på sanerad JSON eller stopp; ingen automatisk retry.

## Villkorad runbook – kör inte före godkänd main/CI och separat godkännande

Befintlig privat AzureCloud-prenumeration, befintlig autentiserad Cloud Shell; ingen ny login/katalog/installation. Avbryt vid mismatch, fel eller ändrad shape; inga upprepningar utan nytt beslut. Exakt script-commit `7e340f1d61d87d1194e13fe3e1e82b75b2792a86`, 33406 byte, SHA-256 `46988440e3f09e8b1669b2e979d3f65b444879b86753f6fb7f90d02be74c6708`. Shellens yttre account show tillkommer utöver skriptets max tio invokationer.

```bash
(
set -e
DIR="$(mktemp -d)"
FILE="$DIR/rewetting_pilot_azure_custody_inventory.py"
EXPECTED="46988440e3f09e8b1669b2e979d3f65b444879b86753f6fb7f90d02be74c6708"
curl --fail --silent --show-error --max-time 30 \
  "https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/7e340f1d61d87d1194e13fe3e1e82b75b2792a86/scripts/rewetting_pilot_azure_custody_inventory.py" \
  -o "$FILE"
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c
python3 "$FILE" --help
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c
python3 "$FILE" \
  --subscription "$(az account show --query id -o tsv)" \
  --confirm-private-subscription \
  --scope-role-followup
)
```

Source status och data overview bedömda, ej ändrade. PM #103 senaste verifierade inventory i detta spår 12/56 adapterevidens, 44 utan; återvätning unknown, ingen ny källa eller rapport. Ingen kund-/rättighets-/schemaändring.
