# Granskning av federerade autentiseringsuppgifter – skogskoll-github-actions

**Datum:** 2026-12-06  
**Underlag:** Azure Portal-bild från Appregistreringar → `skogskoll-github-actions` → Certifikat och hemligheter → Federerade autentiseringsuppgifter. Kompletterat med read-only granskning av GitHub Actions-workflows på `main`.

## Observerat i Azure Portal

Vyn visar **2 federerade autentiseringsuppgifter**:

| Namn | Visat matchningsuttryck för subject |
|---|---|
| `alg-grasmyr-main` | `repo:dahlinrobert-lgtm@334291082/alg-grasmyr@1423468723:ref:refs/heads/main` |
| `Main` | `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main` |

Detta innebär att den befintliga appregistreringen `skogskoll-github-actions` har federerade trust-regler för **två olika GitHub-repositories**, begränsade till respektive `main`-branch enligt de synliga subject-uttrycken.

Det är därmed en delad Azure-identitet mellan Skog och alg-grasmyr, inte en identitet som enbart är reserverad för Skog.

## Vad skärmbilden inte visar

Listvyn visar inte credential-detaljernas fullständiga värden för:
- issuer
- audience
- fullständiga claim-/matchningsvillkor utöver den synliga subject-strängen
- eventuella andra federerade autentiseringsuppgifter utanför den visade listan (vyn visar totalt 2).

Öppna respektive post (`Main` och `alg-grasmyr-main`) för att läsa issuer, subject och audience i detalj. Ändra eller ta inte bort någon credential.

## GitHub-kodkontroll

På Skog `main` använder följande granskade workflows `azure/login@v2`, `id-token: write` och repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`:
- `.github/workflows/test-azure-blob-oidc.yml`
- `.github/workflows/sync-kungjort-azure.yml`
- `.github/workflows/migrate-kungjort-archive-to-azure.yml`
- `.github/workflows/police-events.yml`
- `.github/workflows/viltdata-azure-archive.yml`

Workflow-koden visar inte de faktiska secret-värdena. Därför kan vi inte enbart från YAML bekräfta att varje workflow använder just client ID:t `3a9a0242-7e24-4c8d-be1d-1f0eef56610c`; portalens federerade subject visar dock att Skog-repot har en branch-bunden trust-regel i appregistreringen.

## Säkerhetsbedömning och beslut

1. Ändra inte den befintliga appregistreringen eller någon av dess federerade credentials. De kan användas av flera repositories och befintliga produktionsflöden.
2. Skapa en separat Entra-appregistrering och service principal för Lantmäteriets fastighetsdata.
3. Lägg endast till den GitHub OIDC-trust som behövs för det avsedda Skog-repot och ett avgränsat GitHub Environment eller branchvillkor. Undvik att ge andra repositories trust.
4. Tilldela minsta nödvändiga Azure Blob-dataroll på endast den särskilda behållaren `lantmateriet-fastighetsdata`, inte på hela Storage Account.
5. Separera vid behov läs- och skrividentiteter om publicerings- och kundläsningsflöden kräver olika rättigheter.

## Nästa steg

Öppna först federerad credential `Main` och därefter `alg-grasmyr-main`. Dokumentera issuer, subject och audience från detaljvyn. Detta är fortsatt read-only. Inga Azure-resurser, credentials, RBAC-tilldelningar eller GitHub secrets har ändrats.

Rättighetsavgränsning: detta gäller endast Fastighetsindelning Nedladdning, vektor, LM2026/171968. Fastighetsindelning Direkt/OAPIF har separat behörighetsprövning.
