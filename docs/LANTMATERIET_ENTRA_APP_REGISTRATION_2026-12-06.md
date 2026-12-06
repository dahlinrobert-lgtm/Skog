# Lantmäteriet – separat Entra-appregistrering

**Status:** Skapad, OIDC och RBAC återstår.

## 2026-12-06 – separat Entra-appregistrering skapad

Användaren har skapat appregistreringen `skogskoll-lantmateriet` i Microsoft Entra ID. Azure Portal-bilden **Appregistreringar → skogskoll-lantmateriet → Översikt** visar:

- Visningsnamn: `skogskoll-lantmateriet`
- Program-ID / Application (client) ID: `785588a0-e338-4040-a18f-3631fd2be2ba`
- Objekt-ID för appregistreringen: `2ab7c171-e2b6-4f63-8cd8-c176c8c2f72b`
- Katalog-ID / Directory (tenant) ID: `1aca8cf3-88c0-4883-8e34-7ef391fec619`
- Kontotyper som stöds: Endast min organisation.
- Status: Aktiverad.

Appregistreringen har därmed skapats. Microsoft Entra skapar även motsvarande företagsprogram/service principal i katalogen, men separat kontroll av dess Object ID och eventuella rolltilldelningar återstår.

### Ännu inte konfigurerat/verifierat

- Federerad GitHub OIDC-autentiseringsuppgift för Skog-repot.
- GitHub Actions workflow och separat GitHub Environment/secret/variable för denna client ID.
- Azure RBAC för service principal på enbart containern `lantmateriet-fastighetsdata`.
- Positiva och negativa åtkomsttester mot den nya containern och andra containrar.

**Nästa steg:** lägg till en federerad autentiseringsuppgift i denna nya appregistrering. Begränsa den till organisationen `dahlinrobert-lgtm`, repository `Skog`, branch `main`, med issuer `https://token.actions.githubusercontent.com` och audience `api://AzureADTokenExchange`. Använd GitHubs immutable Organization ID `334291082` och Repository ID `1431628710` i subject-formatet. Kontrollera det genererade subject-värdet innan uppgiften sparas. Ändra inte den befintliga delade appregistreringen `skogskoll-github-actions`.

Ingen RBAC-tilldelning, blobdata eller workflowkonfiguration har ändrats. Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

---

