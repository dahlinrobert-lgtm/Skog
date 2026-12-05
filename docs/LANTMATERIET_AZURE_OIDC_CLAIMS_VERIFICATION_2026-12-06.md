# Verifiering av GitHub OIDC-claims i Entra ID

**Datum:** 2026-12-06  
**Appregistrering:** `skogskoll-github-actions`  
**Underlag:** två detaljbilder från Azure Portal → Appregistreringar → Certifikat och hemligheter → Federerade autentiseringsuppgifter → Redigera autentiseringsuppgift.

## Credential: Main (Skog)

| Claim/inställning | Visat värde |
|---|---|
| Scenario | GitHub Actions distribuerar Azure-resurser |
| Issuer | `https://token.actions.githubusercontent.com` |
| Organization | `dahlinrobert-lgtm` |
| Organization ID | `334291082` |
| Repository | `Skog` |
| Repository ID | `1431628710` |
| Entity type | Gren |
| Branch | `main` |
| Subject | `repo:dahlinrobert-lgtm@334291082/Skog@1431628710:ref:refs/heads/main` |
| Name | `Main` |
| Audience | `api://AzureADTokenExchange` |

## Credential: alg-grasmyr-main

| Claim/inställning | Visat värde |
|---|---|
| Scenario | GitHub Actions distribuerar Azure-resurser |
| Issuer | `https://token.actions.githubusercontent.com` |
| Organization | `dahlinrobert-lgtm` |
| Organization ID | `334291082` |
| Repository | `alg-grasmyr` |
| Repository ID | `1423468723` |
| Entity type | Gren |
| Branch | `main` |
| Subject | `repo:dahlinrobert-lgtm@334291082/alg-grasmyr@1423468723:ref:refs/heads/main` |
| Name | `alg-grasmyr-main` |
| Audience | `api://AzureADTokenExchange` |

## Bedömning

- Båda credentials använder GitHubs officiella OIDC issuer och Azure token-exchange audience.
- Båda är begränsade till respektive repositories `main`-branch; de är inte branch- eller environment-obundna enligt de visade villkoren.
- Subject-formatet innehåller både immutable Organization ID och Repository ID. Det överensstämmer med varningen i Azure-portalen om att använda det nya subject identifier-formatet med immutable IDs.
- Skog och alg-grasmyr delar fortfarande samma Entra-appregistrering, men har separata federerade subject-villkor.
- Detta verifierar credential-konfigurationens issuer, subject och audience i portalen. Det bevisar inte i sig vilka workflow-körningar som använder client ID:t, eller om varje körning har lyckats autentisera.

## Konsekvens för Lantmäteriet

Skapa en separat Entra-appregistrering/service principal för Lantmäteriets fastighetsdata. Lägg till en enda federerad credential som begränsas till avsett Skog-repository och en avsedd GitHub Environment eller skyddad branch. Använd motsvarande immutable Organization ID och Repository ID-format. Ge separat identitet endast nödvändig data-plane-roll på behållaren `lantmateriet-fastighetsdata`, inte på Storage Account-scope.

Behåll `skogskoll-github-actions` och dess två credentials oförändrade. Ändra inte befintlig OIDC-trust.

## Kvarstående kontroll

- Verifiera genom GitHub Actions-körning att den nya Lantmäteriet-identiteten kan autentisera och endast nå sin avsedda behållare.
- Verifiera negativt att den inte kan lista/läsa/skriva andra behållare och inte kan ändra eller radera data utanför avsett scope.
- Verifiera appregistreringens tenant och RBAC-rolltilldelning separat.

Ingen Azure-konfiguration, credential, rolltilldelning, GitHub secret eller behållare har ändrats under denna granskning. Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.
