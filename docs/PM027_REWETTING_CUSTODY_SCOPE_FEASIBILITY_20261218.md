# PM-027 – Separat custody feasibility och bounded container-scope census

2026-12-18 (svensk tid). **NO-GO** för verklig sourcekontakt, produktionsauktoritet eller Azure-provisionering.

## Verifierat nuläge

Skog [#1691](https://github.com/dahlinrobert-lgtm/Skog/pull/1691) mergad `e389da2c1b382292d6e3aaeb7c2020d19817eb06`; [offline CI #31](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50326091086) rålogg 404/404 OK, snapshot #1679/customer UI #2348 success. Lokala one-shot lineage-grinden verifierad inom fixture, ingen oberoende authority. Befintlig Azure owner-reported census 2026-12-17: Shared Key allowed, public network enabled/default Allow, versioning/soft delete 14 dagar, en policy Unlocked/1 dag, två role-definition-rader med potentiella grants för alla 14 probes inom urval. Ingen effektivitets-/kompromissbedömning; befintligt konto får inte användas som verifierat witness. Scope follow-up staged: explicit opt-in --scope-followup, fem CLI-calls max inklusive account show, ARM GET-only för en shape-matchad container och role/deny atScope metadata, högst 32 rader per first page; inget Graph/PIM/data-plane/keys/SAS/restore/write; endast sanerad counts/enum/status, unknown eller avvikande shape stoppar/incomplete. 414/414 lokala Python 3.12 tester OK (+10), hosted CI återstår.

Control [F02–F04 trust boundary](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/APPROVAL_TRUST_BOUNDARY_F02_F04.md) och [signed approval](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/SIGNED_APPROVAL_ASSERTION_DESIGN.md) main återlästa (provisioning scope, inte PM authority). Control [#277](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/pull/277) merger `bee37df54dc3416d3c6e339ef95f50afb2bef9fa`; [current F03 dependency checklist](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/docs/F03_CHECKPOINT_AND_KEY_LIFECYCLE_REVIEW_20261216.md) fortsatt dokumenterat publisher wait, archive/runtime/clock/real MFA/authority OPEN, historical 3/8 not completion percent. Ingen ny mailboxkontroll eller verifierkontakt, ingen Microsoft/Azure/Entra-kontakt från F03 verifier. Owner befintlig privat Cloud Shell metadata är ett separat scope och inte F03/effective authority.

## Post-merge verifiering – 2026-12-18

Skog [#1694](https://github.com/dahlinrobert-lgtm/Skog/pull/1694) mergad `905c0e17d55349b072aefb3240f57c2212548ece`; [offline CI #32](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50327827139) rålogg 414/414 OK, snapshot #1682 och customer UI #2355 success. Skriptet på commit `4e936d01e2094afa0c69b54ebaf0a2ffb4242201` återläst och byteidentiskt med main (Git blob `a48000af787c34818e0db4fba17a1aad9b682cb5`, 29384 byte, lokal SHA-256 `0b7c5a9c876e5ee18b0f83d0e5868fede2de1345e4b1e3b1772d841a15ff7fc0`). Ägaren har meddelat att fortsätta med nästa konkreta arbetssteg. Avgränsad owner-run metadata endast via [pinnad Cloud Shell-runbook](PM027_REWETTING_CUSTODY_SCOPE_FEASIBILITY_20261218.md), i befintlig privat Enabled AzureCloud-prenumeration, aldrig F03 verifier. Väntar på sanerad JSON eller stopp; ingen faktisk Azure-inventory verifierad ännu. Ingen ny login/katalog/installation/roll/policy/lock/kostnad, key/SAS, data-plane eller källkontakt. Alla authority-flaggor false; ingen effektiv åtkomst eller oberoende custody verifierad. Nästa: efter mottaget resultat, bedöm scope/deny observationer, eventuell ofullständighet och behov av separat uttryckligt beslut om vidare feasibility. F03 blockerad oförändrat. Source status/data overview bedömda, ej ändrade.

## Metadataavgränsning

Ingen faktisk Azure-körning i denna session. Microsoft Learn Role Assignments List For Scope och Deny Assignments List For Scope (2022-04-01) kontrollerade: atScope() omfattar tilldelningar på/ovanför frågat scope. Returnerade rader är inte bevis på effektiv rättighet. Exakt tidigare en-account/nio-container/1 immutability-flag shape; samtliga container-ID och namn verifieras lokalt, aldrig follow nextLink. Counts per container/account/RG/subscription, management group/tenant root unverified; principalType/condition för roles; system-protected, doNotApplyToChildScopes, principal/exclusion-list presence och condition för denies. No raw identifiers, names, conditions, errors, permission patterns. Empty page endast observerat 0; denials/pagination/cap/unknown ej frånvaro. Testar exact paths/cap, page/denial, hierarchy mismatch/duplicate, missing/unknown/foreign shape, opt-in and CLI exclusivity.

API-källor: [Role Assignments – List For Scope](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-scope?view=rest-authorization-2022-04-01), [Deny Assignments – List For Scope](https://learn.microsoft.com/en-us/rest/api/authorization/deny-assignments/list-for-scope?view=rest-authorization-2022-04-01). Klassificeringen är avsiktligt inte en RBAC-/ABAC-utvärderare. Scope label för management group/tenant root är oberoende ej verifierad ancestry; ingen ytterligare begäran till dessa scopes. PIM eligibility/active state, transitive grupper, principal/owner/broker mapping, deny permissions/exclusion semantics, Shared Key/SAS, management group hierarchy och effective permissions är utanför scope. Tidigare observerad shape är inte beständig resursidentitet; kontot/container är inte valt som kandidat. CLI timeout 25 s/call och 2 MiB response parse bound efter capture, ej wire-byte cap. Inga automatiska omförsök i skriptet, inga nya installationer/permissions. CLI SDK:s interna beteende påstås inte verifierat.

## Provider-neutral beslutsmatris

| Alternativ | Preliminär bedömning | Bevis innan val |
|---|---|---|
| Befintligt konto/container | Inte godkänt som witness; observerade riskvägar och olåst 1-dagars policy, ej konstaterad kompromiss. | Använd inte eller ändra för pilot. |
| Separat namespace/konto inom samma admin-/restore-domän | Otillräckligt om samma principal/backup kan återställa båda; ingen automatisk säkerhet genom separation av namn. | Bevisad oberoende effektiva write/delete/restore/key/role/policy rights och monoton head. |
| Separat administration för checkpoint i gemensam broker-design | Prioriterad feasibility, inte providerbeslut. | Dokumenterad scope/identitet/effective access, oberoende återställningspolicy, authenticated fresh CAS/receipt, separat recovery, F03. |
| Ingen tillräcklig separat kontroll möjlig | NO-GO för riktig engångspilot. | Ägarbeslut om nytt förtroende-/administrationsupplägg, ingen försvagning av grindar. |

Ägarens beslut 2026-12-17 om personlig manuell owner approval och teknisk separat requester kvarstår; inte två verifierat oberoende människor. Control provisioning no-self-approval oförändrad. Kostnads-/retentionsförslag kräver vald kandidat och faktiskt regionalt prisunderlag; ingen ny kostnadsuppskattning utan resursmodell. Beräkna baseline service/lagring, transactions/auth/audit/network, version/WORM-retention, recovery och avveckling inkl kvarvarande retention innan separat kostnadsgodkännande. Retention måste täcka godkänd proof/lifecycle/incident review; antal dagar ej beslutat. Ingen lock-operation för att prova.

## Ägarkörd read-only uppföljning (efter merge/grön CI och explicit godkännande)

Kör endast i befintlig privat Azure Cloud Shell med redan autentiserad korrekt Enabled AzureCloud-prenumeration, aldrig i F03 verifier. Avbryt vid avvikelse eller om byte av katalog, login, installation eller nya rättigheter krävs. Exakt skriptcommit `4e936d01e2094afa0c69b54ebaf0a2ffb4242201`, SHA-256 `0b7c5a9c876e5ee18b0f83d0e5868fede2de1345e4b1e3b1772d841a15ff7fc0`; ny tempfil, hash före --help och före körning. Kommandot hämtar en offentlig GitHub-fil, inte data från källan; endast en avgränsad ARM census. Ingen ny resurs eller ändring.

```bash
FILE="$(mktemp -d)/rewetting_pilot_azure_custody_inventory.py"
EXPECTED="0b7c5a9c876e5ee18b0f83d0e5868fede2de1345e4b1e3b1772d841a15ff7fc0"
curl --fail --silent --show-error --max-time 30 \
  "https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/4e936d01e2094afa0c69b54ebaf0a2ffb4242201/scripts/rewetting_pilot_azure_custody_inventory.py" \
  -o "$FILE" &&
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c &&
python3 "$FILE" --help &&
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c &&
python3 "$FILE" --subscription "$(az account show --query id -o tsv)" \
  --confirm-private-subscription --scope-followup
```

Ägaren delar endast sanerad JSON-rad eller stoppersak utan råa fel/identifierare. Scope status completed/incomplete är observation, aldrig readiness. Ingen automatisk utvidgning vid denial eller cap. Notera att det yttre kommandot för att bekräfta aktiv prenumeration adderar en separat account show utöver skriptets fem calls.

## Nästa steg

Nästa: efter merge/grön CI och uttryckligt ägarval, ägaren kan köra en gång separat privat Cloud Shell --scope-followup med commit-/SHA256-pinnad fil under nedanstående runbook; returnera endast sanerad JSON eller stopp. Ingen ny login/katalog/installation/roll/retention lock/kostnad/provider godkänd. Bedöm därefter om separat teknisk admin-/restore-domän faktiskt är möjlig (personoberoende inte verifierat för ensam ägare); nytt ägarbeslut för riktad group/PIM/effective grants evidence och eventuell kandidat/budget/retention. Ingen fler lokal vittnesdatabas. F03 och binder/clock/authority/recovery kvarstår. PM #103 12/56 adapterevidens, 44 utan enligt tidigare verifierad observation i detta spår; ingen ny inventory/källrapport, återvätning unknown. Source status/data overview bedömda, ej ändrade. Inga kund-/rättighets-/schema-/publiceringsändringar.
