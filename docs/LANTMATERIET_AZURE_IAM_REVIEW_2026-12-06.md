# Azure IAM-granskning för Lantmäteriets fastighetsdata

**Datum:** 2026-12-06  
**Storage Account:** `stskogkolldata`  
**Underlag:** användarens Azure Portal-skärmbild, Åtkomstkontroll (IAM) → Rolltilldelningar.

## IAM-kontroll 2026-12-06 – Azure Portal

Användarens skärmbild av `stskogkolldata` → Åtkomstkontroll (IAM) → Rolltilldelningar visar två rolltilldelningar i den filtrerade vyn:

| Identitet | Typ | Roll | Omfång |
|---|---|---|---|
| Robert Dahlin | Användare | Ägare | Prenumeration (Ärvd) |
| `skogskoll-github-actions` | Tjänstens huvudnamn (service principal) | Storage Blob Data-deltagare / Storage Blob Data Contributor | Den här resursen (Storage Account `stskogkolldata`) |

Den andra tilldelningen bekräftar att GitHub Actions-identiteten har data-plane-rollen Storage Blob Data Contributor på hela Storage Account-resursen. Omfånget är alltså bredare än en enskild behållare och gäller behållarna under kontot, inte bara en framtida fastighetsbehållare. Bilden visar också en separat prenumerationsärvd Owner-tilldelning för användaren.

### Säkerhetsbedömning

- Detta är en faktisk IAM-rolltilldelning som syns i portalen, inte enbart tidigare dokumentation.
- Identiteten är av typen tjänstens huvudnamn. Bilden visar inte OIDC-federationskonfigurationen, federated credential, klient-/objekt-ID i fullständighet eller vilka GitHub-workflows som använder identiteten.
- Rollen är på Storage Account-scope. Vi ska därför inte anta att en ny container automatiskt får en separat identitetsgräns.
- Ingen rolländring eller borttagning rekommenderas nu: identiteten kan användas av befintliga Skog-workflows. Att minska omfånget innan beroenden kartlagts kan orsaka avbrott.
- För Lantmäteriets separata behållare bör målbilden vara en särskild arbetsidentitet eller en separat, container-scope-begränsad tilldelning, med minsta nödvändiga behörighet. Innan dess måste vi kartlägga och testa vilka befintliga workflows som behöver nuvarande account-scope.
- Azure RBAC på behållarnivå och eventuell ACL ska verifieras efter att behållaren skapats; den här skärmbilden visar endast tilldelningen på kontot och inte alla effektiva behörigheter.

### Nästa kontroll

Öppna rolltilldelningen `skogskoll-github-actions` genom att klicka på raden/rollnamnet och visa detaljpanelen. Kontrollera principalens objekt-ID, rollens definition och omfång samt eventuella villkor. Ändra ingenting. Därefter granskar vi GitHub-repots workflow-filer och federerade credentials för att se vilka arbetsflöden som faktiskt använder identiteten.

**Ingen Azure-konfiguration, rolltilldelning, behållare eller data har ändrats.** OAPIF är fortsatt separat från beviljad nedladdningsprodukt LM2026/171968.



## Avgränsning

Skärmbilden visar en rolltilldelning och dess scope. Den bevisar inte hur GitHub OIDC är konfigurerat, vilka workflows som använder identiteten eller att container-scope RBAC/ACL redan finns. Inga live-anrop mot Azure RBAC har genomförts.

