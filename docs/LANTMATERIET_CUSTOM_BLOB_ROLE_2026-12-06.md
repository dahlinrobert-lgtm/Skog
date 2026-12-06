# Lantmäteriet – föreslagen anpassad Blob Data-roll

**Datum:** 2026-12-06  
**Status:** Förslag för granskning – inte skapad eller tilldelad i Azure.

## Syfte och avgränsning

Rollen är avsedd för den separata service principalen `skogskoll-lantmateriet` (Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba`) och endast container-scope:

`/subscriptions/e758647f-da18-4063-adfd-f1ce79d5d2af/resourceGroups/rg-skogskoll-data/providers/Microsoft.Storage/storageAccounts/stskogkolldata/blobServices/default/containers/lantmateriet-fastighetsdata`

Den befintliga delade identiteten `skogskoll-github-actions` och dess konto-scope-tilldelning påverkas inte.

## Föreslagen behörighetsdefinition

Rollens DataActions begränsas till:

- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`

Tomma `Actions` innebär att rollen inte får skapa/lista/radera containrar eller hantera deras egenskaper. Rollen saknar uttryckligen blob delete, move och container delete. Den ger inte rätt att lista andra containrar eftersom sådan kontrollplansbehörighet inte ingår.

Maskinläsbar definition: [lantmateriet-blob-writer-role.json](../azure/roles/lantmateriet-blob-writer-role.json).

`AssignableScopes` är prenumerationen, vilket gör rollen möjlig att tilldela på den specifika containerresursen. Det är **assignment scope**, inte `AssignableScopes`, som begränsar den faktiska åtkomsten till containern.

## Viktig säkerhetsbegränsning: write är inte append-only

Blob write kan skriva över ett befintligt blobnamn. RBAC saknar en separat generell "create but never overwrite"-åtgärd. Därför måste importkoden:
1. använda unika, deterministiska namn med leverans-ID, paket-ID och originalfilnamn;
2. skicka create-only-villkor (motsvarande `If-None-Match: *` / SDK `overwrite=False`);
3. behandla HTTP 409/412 som konflikt och aldrig försöka med overwrite;
4. verifiera uppladdat innehåll via storlek och SHA-256/readback;
5. skriva manifest sist och endast efter att samtliga paket är verifierade.

Om en blob med samma namn redan finns ska körningen verifiera om den har identiskt innehåll; den får inte ersätta den. Inget av detta är ännu implementerat eller testat mot Azure.

## Varför ingen container-listning eller container-management behövs

Containern är redan provisionerad och privat enligt portalunderlaget. Workflow ska adressera det kända containernamnet direkt. Den ska inte lista hela Storage Account, skapa containern, ändra properties eller radera test-/produktionsblobbar.

## Vad som återstår före tilldelning

- Bekräfta att den tänkta importadaptern endast behöver upload, readback och eventuellt blob-listning. Om den behöver listning ska den exakta DataAction verifieras separat innan rollen ändras.
- Skapa och validera roll-definitionen i Azure med read-only förhandskontroll; tilldela den inte ännu.
- Bygg importadaptern och tester för create-only, idempotent retry, konflikt, readback-hash och ofullständig körning.
- Bygg separat manuellt utlöst GitHub Actions-workflow med OIDC för appens Client ID `785588a0-e338-4040-a18f-3631fd2be2ba` och tenant `1aca8cf3-88c0-4883-8e34-7ef391fec619`. Använd inga client secrets.
- Testa positiv åtkomst endast i Lantmäteriet-containern och negativa försök mot andra containrar innan produktionsimport.

Ingen Azure-roll har skapats eller tilldelats. Ingen OIDC-credential, GitHub secret/variable, workflow, container eller blobdata har ändrats. Fastighetsindelning Direkt/OAPIF hålls separat.
