# Lantmäteriet – föreslagen anpassad Blob Data-roll

**Datum:** 2026-12-06  
**Status:** Rollspecifikation för granskning – inte skapad eller tilldelad i Azure. Rolltilldelningen måste kompletteras med ABAC-conditionen nedan för att neka blob-listning.

## Syfte och avgränsning

Rollen är avsedd för den separata service principalen `skogskoll-lantmateriet` (Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba`) och endast container-scope:

`/subscriptions/e758647f-da18-4063-adfd-f1ce79d5d2af/resourceGroups/rg-skogskoll-data/providers/Microsoft.Storage/storageAccounts/stskogkolldata/blobServices/default/containers/lantmateriet-fastighetsdata`

Den befintliga delade identiteten `skogskoll-github-actions` och dess konto-scope-tilldelning påverkas inte.

## Föreslagen behörighetsdefinition

Rollens DataActions begränsas till:

- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`

Tomma `Actions` innebär att rollen inte får skapa/lista/radera containrar eller hantera deras egenskaper. Rollen saknar uttryckligen blob delete, move och container delete. Den ger inte rätt att lista andra containrar eftersom sådan kontrollplansbehörighet inte ingår. **Viktigt:** DataAction `blobs/read` omfattar även `Blob.List` inom den tilldelade containern. Utan en ABAC-condition skulle identiteten alltså kunna lista blobbar i just Lantmäteriet-containern.

Maskinläsbar definition: [lantmateriet-blob-writer-role.json](../azure/roles/lantmateriet-blob-writer-role.json).

`AssignableScopes` är prenumerationen, vilket gör rollen möjlig att tilldela på den specifika containerresursen. Det är **assignment scope**, inte `AssignableScopes`, som begränsar den faktiska åtkomsten till containern.


## Obligatorisk ABAC-condition: neka listning av blobbar

Microsoft dokumenterar att `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read` används både för att läsa en namngiven blob och för suboperationen `Blob.List`. Vill vi tillåta readback av kända paket och manifest men inte lista containerns innehåll måste rolltilldelningen ha följande condition:

```text
!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})
```

Condition version: `2.0`.

Conditionen ska sättas på **rolltilldelningen** till service principal `ef30cf06-9d72-49f9-b3f1-256882a442ba` på exakt container-scope, inte i role-definition JSON. Den nekar endast list-suboperationen för read-action och lämnar andra blob-read-operationer samt den tilldelade write-actionen tillgängliga. Detta behöver verifieras i Azure Portal/CLI efter tilldelning. Azure ABAC för Blob Storage är GA; vissa list-request-attribut för prefixfiltrering är preview, men denna condition använder endast `Blob.List`-suboperationen.

Exempel på tilldelningskommando efter att role definition skapats och dess ID verifierats:

```bash
az role assignment create \
  --assignee-object-id "ef30cf06-9d72-49f9-b3f1-256882a442ba" \
  --assignee-principal-type ServicePrincipal \
  --role "<VERIFIED_CUSTOM_ROLE_DEFINITION_ID>" \
  --scope "/subscriptions/e758647f-da18-4063-adfd-f1ce79d5d2af/resourceGroups/rg-skogskoll-data/providers/Microsoft.Storage/storageAccounts/stskogkolldata/blobServices/default/containers/lantmateriet-fastighetsdata" \
  --condition "!(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'} AND SubOperationMatches{'Blob.List'})" \
  --condition-version "2.0"
```

Detta kommando är dokumentation, inte genomfört. Kontrollera även att ingen annan direkt eller ärvd rolltilldelning ger identiteten bredare blob-behörigheter. Read-only-workflowet får inte köras förrän rolltilldelningen och en syntetisk canary är verifierade.

## Viktig säkerhetsbegränsning: write är inte append-only


Blob write kan skriva över ett befintligt blobnamn. RBAC saknar en separat generell "create but never overwrite"-åtgärd. Därför måste importkoden:
1. använda unika, deterministiska namn med leverans-ID, paket-ID och originalfilnamn;
2. skicka create-only-villkor (motsvarande `If-None-Match: *` / SDK `overwrite=False`);
3. behandla HTTP 409/412 som konflikt och aldrig försöka med overwrite;
4. verifiera uppladdat innehåll via storlek och SHA-256/readback;
5. skriva manifest sist och endast efter att samtliga paket är verifierade.

Om en blob med samma namn redan finns ska körningen verifiera om den har identiskt innehåll; den får inte ersätta den. Inget av detta är ännu implementerat eller testat mot Azure.

## Varför ingen container-listning eller container-management behövs

Containern `lantmateriet-fastighetsdata` skapades separat och portalverifierades 2026-12-06 som privat och tom. Importworkflow ska adressera det fasta containernamnet och fail-closed om den saknas; den får inte skapa containern, lista hela Storage Account, ändra container properties eller radera test-/produktionsblobbar. Containerexistensen ger inte i sig den nya service principalen dataåtkomst.

## Vad som återstår före tilldelning

- Den granskade importadaptern behöver endast skapa blobbar samt läsa blobegenskaper och innehåll för readback/idempotent retry. Den använder inte container- eller blob-listning. Eftersom `blobs/read` också ger `Blob.List` måste list-suboperationen nekas med ABAC-conditionen ovan.
- Containern är redan provisionerad privat. Skapa och validera roll-definitionen; tilldela den endast på container-scope efter kontroll av resurs-ID och ärvda tilldelningar.
- Importadaptern och syntetiska tester för create-only, idempotent retry, konflikt, readback-hash och ofullständig körning är implementerade och mergade via PR #1033.
- Ett separat manuellt utlöst read-only GitHub Actions-workflow med OIDC finns i `.github/workflows/lantmateriet-azure-readonly-access-test.yml`. Det använder den dedikerade Client ID:n och tenant-ID:t utan client secret, kräver dispatch från `main`, explicit bekräftelse på RBAC/ABAC-tilldelningen och en befintlig syntetisk canary under `__permission_probe__/`.
- Kör read-only-workflowet efter att rollen och ABAC-conditionen tilldelats. Det ska bekräfta positiv read av canary, nekad Blob.List i målcontainern, nekad containerlistning och nekad bloblistning i `metadata`. Workflowet skriver eller raderar inget.

Ingen custom Azure-roll har skapats eller tilldelats. Appregistreringen `skogskoll-lantmateriet`, service principalen och federerade OIDC-credentialen `lantmateriet-main` är skapade. Den privata containern `lantmateriet-fastighetsdata` är provisionerad men tom. Ingen separat Azure-importworkflow eller blobdata har skapats. Fastighetsindelning Direkt/OAPIF hålls separat. Readback behöver blob-read men inte Blob.List; ABAC-conditionen ovan är därför en förutsättning för att uppfylla avsedd minsta behörighet.


## 2026-12-06 – statuskorrigering efter containerprovisionering

Den ursprungliga portalinventeringen med nio containrar avsåg läget före skapandet. En senare Azure Portal-kontroll dokumenterad i `LANTMATERIET_AZURE_CONTAINER_DESIGN_2026-12-06.md` visar att `lantmateriet-fastighetsdata` därefter skapades privat och var tom. Container-IAM-inventeringen visar att den nya service principalen ännu inte har någon egen rolltilldelning där.

Custom-rollen i `azure/roles/lantmateriet-blob-writer-role.json` är fortfarande endast en rollspecifikation. Den får inte tilldelas förrän dess behörigheter, containerresursens exakta ID och ärvda behörigheter har verifierats. Importworkflow ska inte skapa containern och ska fail-closed om den saknas.


## Statuskorrigering 2026-12-06 efter OIDC-test #4

De äldre statusstyckena ovan beskriver läget före rolltilldelning och read-only-test och är historiska. Aktuell verifierad status: customrollen med ID `76b62011-4b1f-48f1-a03c-fa556d4a8897` är tilldelad service principal `ef30cf06-9d72-49f9-b3f1-256882a442ba` på exakt container-scope genom assignment `1a63f1a2-ce0e-4b5f-b422-9fb8a5870eb2`, condition version `2.0` nekar `Blob.List`. GitHub Actions-run [#4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/47702664405) verifierade OIDC-login, rätt subscription, nekad container-/bloblistning samt positiv namngiven blob-read. Detta verifierar inte Blob write. Nästa steg är ett separat manuellt syntetiskt create-only-upload/readback/retry-test; det kräver explicit användargodkännande och ska inte omfatta produktionspaket.
