# Lantmäteriet – GitHub OIDC credential

## 2026-12-06 – federerad GitHub OIDC-autentiseringsuppgift skapad

Användaren har lagt till och sparat en federerad autentiseringsuppgift i appregistreringen `skogskoll-lantmateriet`. Azure Portal-bilderna visar både formuläret före sparande och listan efter sparande med en credential.

### Verifierade värden i Azure Portal

| Fält | Värde |
|---|---|
| Namn | `lantmateriet-main` |
| Scenario | GitHub Actions distribuerar Azure-resurser |
| Issuer | `https://token.actions.githubusercontent.com` |
| Organisation | `dahlinrobert-lgtm` |
| Organization ID | `334291082` |
| Repository | `Skog` |
| Repository ID | `1431628710` |
| Entitetstyp | Gren |
| Branch | `main` |
| Subject | `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main` |
| Audience | `api://AzureADTokenExchange` |

Efter sparande visar portalen **Federerade autentiseringsuppgifter (1)** och raden `lantmateriet-main` med ovanstående subject. Detta verifierar att credential-posten finns i den nya appregistreringen.

### Säkerhetsmässig innebörd och avgränsning

- Trust-regeln är begränsad till Skog-repot och `main`-branchen enligt subject-värdet.
- Denna credential är skapad i den separata appregistreringen `skogskoll-lantmateriet`; den delade `skogskoll-github-actions`-appen har inte ändrats.
- Credential-skapandet ger inte i sig Azure Storage-behörighet. Ingen RBAC-roll har ännu tilldelats.
- Ingen workflow har ännu verifierats med denna nya Client ID och federerade credential. Faktisk tokenutväxling och dataåtkomst återstår att testa.
- Inga klienthemligheter eller certifikat har skapats.

### Nästa steg

1. Kontrollera företagsprogrammet/service principal som hör till appregistreringen och fastställ dess **service principal Object ID** (skilj det från appregistreringens Object ID).
2. Inventera befintliga RBAC-tilldelningar på `stskogkolldata` och den nya containern.
3. Tilldela minsta nödvändiga Blob-dataroll på endast container-scope `lantmateriet-fastighetsdata`, efter att nödvändiga pipeline-operationer har fastställts.
4. Skapa/uppdatera ett separat GitHub Actions-workflow med OIDC och den nya appens Client ID/tenant ID. Förvara icke-hemliga identifierare som vars eller secrets enligt projektets befintliga secret-hantering; skapa ingen client secret.
5. Kör positivt test mot avsedd container och negativa tester mot andra containrar.

Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning. Ingen blobdata har laddats upp och ingen RBAC-tilldelning eller workflow har ändrats genom detta steg.

---

