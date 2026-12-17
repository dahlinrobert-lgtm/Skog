# PM-027 – Ägarrapporterad Azure custody-metadata och begränsad policyuppföljning

2026-12-17. **NO-GO** för verklig återvätningspilot och produktionsauktoritet. Ingen Azure-resurs, leverantör, container eller roll vald; ingen Azure-konfiguration ändrad.

## Evidens

[Skog #1661](https://github.com/dahlinrobert-lgtm/Skog/pull/1661) mergad i `3fe920a8fb9126326c8169dc9c412e11f927f546`. [Offline CI #21](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50170422005) success, rålogg 263/263 OK; snapshot storage #1646 och customer UI #2290 success.

Ägaren rapporterade en sanerad JSON-rad från befintlig privat Azure Cloud Shell efter merge (schema `pm027_azure_custody_inventory_v1`, status `metadata_observed_not_readiness`). Ingen oberoende Azure-läsning eller attestering i utvecklingssessionen; detta är en owner-reported observation, inte bevis om all åtkomst eller uthållighet.

| Observationsområde | Rapporterat |
|---|---|
| Konto | En observerad StorageV2, Sweden Central, anonym ordinal account_01 (inte beständig resursidentitet) |
| Nätverk | allowBlobPublicAccess=false; allowSharedKeyAccess=true; publicNetworkAccess=Enabled; network default Allow |
| Service | versioning=true; blob och container soft delete 14 dagar; change feed och point-in-time restore okända |
| Container | Nio; en rapporterar immutability policy, åtta inte; ingen rapporterar legal hold; policy state okänd för samtliga nio; version-level immutability=false för samtliga |
| Konto-HNS/version-level WORM | Båda okända |
| RBAC | Två returnerade tilldelningsrader vid/ovan konto; en account, en other, båda condition absent. Inte en inventering av samtliga effektiva roller, identiteter eller container-scope |
| Beslutsgrindar | effective_permissions_verified, independent_custody_verified, provider_selected, provisioning_authorized, source_contact_authorized, execution_allowed samtliga false |

Public network enabled/default Allow är inte bevis för anonym blobåtkomst. Shared Key tillåts, men ingen faktisk nyckelanvändning eller kompromiss har observerats. Soft delete/versioning är återställningsfunktioner, inte bevis för oberoende, monoton, icke-rollbackbar checkpoint custody. Inget låst/olåst policytillstånd är verifierat; okänt betyder inte olåst eller frånvaro av lås. Återanvändning av befintligt konto/container rekommenderas inte som verifierad witness nu; en separat skyddad administrative/restore-domain förblir arkitekturkandidat, utan provisioningbeslut. Eventuell befintlig policy kan skydda ett helt annat arbetsflöde och får inte ändras eller återanvändas automatiskt.

## Nästa avgränsade metadataobservation

Utökad befintlig [inventory](../scripts/rewetting_pilot_azure_custody_inventory.py) med opt-in `--policy-followup` (default v1 oförändrad). Samma private subscription/active Enabled AzureCloud guard. Max fyra CLI-calls (inkl account show), endast konto-list, container-list och exakt en ARM GET till [Get Immutability Policy, API 2025-06-01](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/get-immutability-policy?view=rest-storagerp-2025-06-01). Stoppar om första sidan inte är komplett, om inte exakt ett Sweden Central StorageV2 med giltigt account-ID, exakt nio containerrader och exakt en true/åtta false policyflagga. Endast ordinary validated lowercase container name, matchande ARM-ID och unik målidentitet; kontots och containrarnas form är inte beständig identitet eller bevis att samma resurs kvarstår. 25s per CLI-call, 2 MiB response parse bound efter capture. Ingen nextLink, inga nycklar/SAS/data-plane/blob eller restore, inga roll-/policyändringar, inga källanrop. Vid avvikelse eller denial rapporteras unknown/stop. Endast enum Locked/Unlocked/null, retention days och två typed protected-append-flaggor (null vid avsaknad), inga råa namn/ID/ETag/errors. Även komplett policyobservation innebär inte readiness; samtliga sex authority-grindar kvar false. Ingen live CLI-körning i CI.

Efter merge och grön CI, hämta aktuellt main-skript på nytt till befintlig privat Cloud Shell, granska filen och kontrollera själv rätt prenumeration:

```bash
python3 rewetting_pilot_azure_custody_inventory.py \
  --subscription "$(az account show --query id -o tsv)" \
  --confirm-private-subscription --policy-followup
```

Returnera endast sanerad JSON-rad; stoppa om ny resurs, installation, login/katalogbyte eller annan behörighet krävs. Ingen ändring av befintlig immutability policy ens om Unlocked. 269 lokala Python 3.12-tester passerade, inklusive sex nya offline mockade policyfall (exakta fyra calls, scope, avvikande shape/paginering/identitet, denial, unknown/Unlocked). Hosted CI återstår.

## Kvarstående grindar

1. Bedöm policyobservationsresultatet; separat role-definition/effective RBAC/ABAC, grupp/PIM/deny, SAS/Shared Key och admin-/restore-domän. En policy är inte ensam tillräcklig.
2. Besluta explicit requester/approver/separation-of-duties; tidigare fråga utan uttryckligt val. Ingen self-approval-bypass i Control provisioning.
3. Separat beslut om kandidat för skyddad custody, retention/kostnad/avveckling. Ingen provisioning/roll/lock godkänd.
4. Verifierad oberoende custody, authenticated fresh head/CAS/epoch, clock/expiry/revocation och crash/restore utan replay; först därefter separat granskad aktiveringsrevision och autentiserad tidsbegränsad engångsapproval. Inert run får aldrig återanvändas.
5. PM #103 senast 12/56 adapterevidens, 44 utan; ingen ny PM inventory eller source report verifierad. Återvätning freshness/completeness unknown, övrig metadata-only adaptermappning kan fortgå separat. Inga ändrade kundflöden, kundaviseringar, rättigheter eller source status/data overview.
