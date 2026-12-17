# PM-027 – Ägarkörd skrivskyddad Azure custody-inventering

2026-12-17. **NO-GO för produktionsauktoritet eller verklig källpilot.** Inget provider-/konto-/rollval, ingen faktisk Azure-läsning i denna session och ingen infrastrukturändring. Ägarens fortsättningsbesked används för att förbereda inventeringen; explicit lokal bekräftelse av rätt privat prenumeration krävs vid körning. Det separata requester/approver-valet är ännu ej dokumenterat.

## Verifierat nuläge och metod

- [Skog #1659](https://github.com/dahlinrobert-lgtm/Skog/pull/1659) mergad i `ec07de932319fa8b3aa2a04548fa31d862a6655f`; [offline CI #20](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50168940308) rålogg 254/254 OK, snapshot storage #1642 och customer UI #2286 success.
- [Föregående feasibility](PM027_REWETTING_AZURE_CUSTODY_FEASIBILITY_20261217.md) kräver separat verifierad administrative/restore-domain, effective RBAC/ABAC, oberoende approval och clock. Tidigare fastighetsinventering `scripts/private_property_azure_candidate_inventory.sh` (main blob `f75158795a8c5a3f620606e97ccc2fd05b59a9a3`) visar ägarkörd CLI-princip men gäller annat scope; ingen tidigare Azure-config antas aktuell eller PM-027-godkänd.
- Ny `scripts/rewetting_pilot_azure_custody_inventory.py`: befintlig autentiserad Azure CLI, Python standardbibliotek, explicit --confirm-private-subscription och GUID som måste matcha aktiv Enabled AzureCloud-prenumeration. Ingen az login, account set, provider registration, dependency installation, keys/SAS, data-plane, Graph, blob/payload read, PUT/POST/DELETE, restore, policy/rolländring eller källkontakt.
- Dokumenterade ARM GET-ytor: [Storage accounts list 2025-06-01](https://learn.microsoft.com/en-us/rest/api/storagerp/storage-accounts/list?view=rest-storagerp-2025-06-01), [Blob services ARM get 2025-06-01](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-services/get-service-properties?view=rest-storagerp-2025-06-01), [Blob containers ARM list 2025-06-01](https://learn.microsoft.com/en-us/rest/api/storagerp/blob-containers/list?view=rest-storagerp-2025-06-01), [Role assignments list for scope 2022-04-01](https://learn.microsoft.com/en-us/rest/api/authorization/role-assignments/list-for-scope?view=rest-authorization-2022-04-01) med atScope() (vid/ovan omfång). Endpoint/scope valideras lokalt; inga nästa-sida-länkar följs. Max 6 konton (första sidan måste vara komplett), 1000 container-/rollrader per sektion, 25s per CLI-call, max 20 CLI-calls (inkl account show); 2 MiB response parse bound efter capture, inte transportgräns. Oväntad ID/scope/dot-segment/duplicate stoppar före fan-out. Additional pages/cap/permission denial/malformed -> unknown/incomplete utan falskt count=0.
- Rapport JSON en rad, anonym ordinal account_01 etc; endast Swedish Central/other/unknown, whitelisted kind, typed network/shared-key/public-access/HNS/version-level WORM-flaggor, versions-/change-feed-/soft-delete-/restore-flagga och dagar, container-aggregate immutability/legal hold/state counts, RBAC-aggregate at-account/other/unknown och condition present/absent/unknown. Ingen output av faktiska resurs-/container-/prenumerations-/principal-/role-ID, namn, tags, conditiontext, endpoint, IP, raw errors eller keys. Azure CLI kan hantera rå metadata lokalt; kör i privat betrodd miljö utan debug. Rollstatistik är INTE effective RBAC/ABAC, grupp/PIM/deny/bypass/restore- eller oberoende custody-bevis. Resultat kan ej välja provider, ge approval eller aktivera pilot.
- 263/263 lokala Python 3.12 tester OK (+9), 40 exakta GitHub blobmatchningar, hosted CI återstår. Fake CLI testar exakta GET paths, private subscription guard, obehörighet, nextLink/cap, foreign/malformed/dot/duplicate ID, typ/sekretess och output false-flaggor. Ingen verklig Azure CLI installerad i testmiljön; ingen actual endpoint response/provenance verifierad.

## Ägarens körinstruktion efter merge och grön CI

1. Öppna befintlig privat Azure Cloud Shell Bash i rätt privat katalog och prenumeration. Om Cloud Shell kräver ny lagring, resurs, installation, registrering eller login i fel katalog: stoppa. Kontrollera själv aktiv prenumeration i portalen innan körning (inte arbetsgivarens konto).
2. Hämta efter merge skriptet [scripts/rewetting_pilot_azure_custody_inventory.py](../scripts/rewetting_pilot_azure_custody_inventory.py) från current Skog main, kontrollera innehållet och spara det lokalt som `rewetting_pilot_azure_custody_inventory.py`. Kör inte en okontrollerad curl-to-shell pipeline.
3. I befintlig Cloud Shell med filen i aktuell katalog, kör:

```bash
python3 rewetting_pilot_azure_custody_inventory.py \
  --subscription "$(az account show --query id -o tsv)" \
  --confirm-private-subscription
```

Extra account show läser enbart aktiv ID till lokal command substitution. Ingen token/nyckel efterfrågas.
4. Returnera endast skriptets enskilda sanerade JSON-rad, aldrig råa az outputs, tokens, subscription-ID eller CLI debug. Rapporten är owner-reported observation, inte remote attestation. Okända/extra sidor kräver separat begränsad uppföljning. Ingen automatiskt val av befintligt konto/container.
5. Därefter granska konkret administrative/restore-domain, effektiva roller inkl grupp/PIM/deny/control-plane/Shared Key- och SAS-bypass, retention-/kostnads-/avvecklingsplan och separat requester/approver-policy. Inga verkliga roll-, lock-, retention-, provider-, Azure- eller pilotbeslut ingår här. I väntan på approval kan övrig metadata-only adaptermappning fortsätta separat.

PM #103 senast 12/56 adapterevidens, 44 utan; ingen ny inventory/källrapport verifierad. Inga kund-/rättighets-/schema-/publiceringsändringar.
