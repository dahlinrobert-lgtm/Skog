## Microsoft Entra-granskning – skogskoll-github-actions

**Datum:** 2026-12-06  
**Underlag:** användarens Azure Portal-bild av Företagsprogram → Roller och administratörer samt aktuell GitHub-main workflow-kod.

Den synliga katalogrollsvyn visar de inbyggda rollerna `Administratör av molnprogram` och `Rapportläsare`, båda med noll tilldelningar. Dessa är Microsoft Entra-katalogroller och ska inte förväxlas med Azure RBAC. Tidigare separat Storage Account IAM-bild visar `Storage Blob Data Contributor` för `skogskoll-github-actions` på kontonivå.

### GitHub OIDC – verifierad kodkonfiguration på main

Följande workflows använder `azure/login@v2`, `id-token: write` och GitHub OIDC:

- `.github/workflows/test-azure-blob-oidc.yml` – använder repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`; listar containrar och gör upload/read/delete-smoketest i `metadata`.
- `.github/workflows/sync-kungjort-azure.yml` – använder samma repository secrets för Azure-synk.
- `.github/workflows/migrate-kungjort-archive-to-azure.yml` – använder samma repository secrets för arkivmigration.
- `.github/workflows/police-events.yml` – använder samma repository secrets för uppladdning till `police-events`.
- `.github/workflows/viltdata-azure-archive.yml` – använder samma repository secrets för Viltdata-arkivets upload/audit/restore.
- `.github/workflows/national-harvest-writer-oidc-smoke-test.yml` – använder separat writer client ID `67c08a68-0d58-4968-bb70-e3ed81b2c036`, GitHub Environment `national-harvest-archive` och OIDC.
- `.github/workflows/national-harvest-reader-oidc-smoke-test.yml` – använder environment variable `AZURE_CLIENT_ID` tillsammans med samma GitHub Environment och OIDC.

Kodgranskningen visar vilka client-ID-källor/workflows som används, men den bevisar inte den aktuella Entra-federerade credential-konfigurationen, vilka app registrations som motsvarar varje ID, eller nuvarande Azure RBAC-rolltilldelningar.

### Arkitekturbeslut för Lantmäteriet

Återanvänd inte den gemensamma `skogskoll-github-actions`-identiteten eller national-harvest reader/writer-identiteterna för fastighetsmaterial. Skapa i stället en separat Lantmäteriet-identitet och federerad credential efter att behållaren och dess ändamål är fastställda. Tilldela minsta nödvändiga data-roll på endast behållaren `lantmateriet-fastighetsdata`. Behåll befintliga identiteter och rolltilldelningar oförändrade.

### Kvarstående verifiering

- Företagsprogrammets Application (client) ID och Object ID via Egenskaper.
- Motsvarande app registration och dess federerade credentials (issuer, subject, audience).
- GitHub repository/environment/branch-villkor.
- Faktisk RBAC-roll och scope för reader/writer-identiteterna.
- Om den gemensamma identiteten används i fler workflows än de granskade exemplen ovan.

Skärmbilden bekräftar endast att de två visade katalogrollerna inte har tilldelningar. Den visar inte federated credentials, app registration IDs eller Azure RBAC. Nästa portalsteg är att öppna **Egenskaper** för att läsa Application ID och Object ID. Därefter öppnas motsvarande app registration → Certificates & secrets → Federated credentials för read-only-granskning.

Ingen identitet, federerad credential, GitHub secret/variable, rolltilldelning, Azure-inställning eller behållare har ändrats.


## Nya verifierade identifierare – 2026-12-06

Azure Portal → Företagsprogram → `skogskoll-github-actions` → Egenskaper visar:

- Application (client) ID / Program-ID: `3a9a0242-7e24-4c8d-be1d-1f0eef56610c`
- Enterprise application Object ID / Objekt-ID: `3e2c096b-326c-432e-aa0c-e6a161efd74e`
- Aktiveringsstatus: Aktiverat; användarinloggning aktiverad; tilldelning krävs inte; synlighet för användare är Nej.

Application ID identifierar appregistreringen. Object ID från företagsprogramsvyn identifierar service principal i tenant och är inte appregistreringens Object ID.

**Återstår:** hitta appregistreringen genom Application ID och granska dess Federated credentials (issuer, subject, audience). Bilden visar inte dessa inställningar. Ändra eller skapa inget.
