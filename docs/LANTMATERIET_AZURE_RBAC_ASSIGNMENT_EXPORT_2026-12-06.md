# Azure RBAC-rolltilldelning – exportgranskning 2026-12-06

## Syfte

Dokumentera den faktiska rolltilldelningen för den befintliga identiteten `skogskoll-github-actions` efter export från Azure Portal → `stskogkolldata` → Åtkomstkontroll (IAM) → Rolltilldelningar.

## Källa och integritet

- Filnamn: `role-assignments-2026-12-06.csv`
- SHA-256: `cc964d8a56f996665a2521914cb44d2faec7f2563c7c7400567edf844062a68a`
- Antal datarader: 2
- Kolumner: `RoleAssignmentId`, `Scope`, `DisplayName`, `SignInName`, `RoleDefinitionName`, `RoleDefinitionId`, `ObjectId`, `ObjectType`, `RoleAssignmentDescription`, `ConditionVersion`, `Condition`.

## Identifierad tilldelning: skogskoll-github-actions

| Fält | Värde |
|---|---|
| DisplayName | `skogskoll-github-actions` |
| ObjectType | `ServicePrincipal` |
| ObjectId | `3e2c096b-326c-432e-aa0c-e6a161efd74e` |
| RoleDefinitionName | `Storage Blob Data-deltagare` |
| RoleDefinitionId | `ba92f5b4-2d11-453d-a403-e96b0029c9fe` |
| RoleAssignmentId | `b6075bef-1c75-471c-ba24-1fb5173fa413` |
| SignInName | Tom |
| RoleAssignmentDescription | Tom |
| ConditionVersion | Tom |
| Condition | Tom |

### Exakt scope

```text
/subscriptions/e758647f-da18-4063-adfd-f1ce79d5d2af/resourcegroups/rg-skogskoll-data/providers/Microsoft.Storage/storageAccounts/stskogkolldata
```

Scope är alltså lagringskontot `stskogkolldata` i resursgruppen `rg-skogskoll-data`. Tilldelningen är gjord på lagringskontot och gäller underordnade resurser inom dess scope; på en container visas den som ärvd från överordnad resurs.

Tomma `Condition` och `ConditionVersion` betyder att exporten inte anger något RBAC-tilldelningsvillkor för denna tilldelning.

## Övrig rad i exporten

| Fält | Värde |
|---|---|
| DisplayName | Robert Dahlin |
| ObjectType | `User` |
| ObjectId | `4c272146-bd92-4524-846f-d1f8b097c009` |
| RoleDefinitionName | `Ägare` |
| RoleAssignmentId | `734b627b-8af0-4ae0-a56c-85be69f2ca91` |
| Scope | Prenumerationen `e758647f-da18-4063-adfd-f1ce79d5d2af` |

Detta är en separat användartilldelning, inte en del av tjänstens huvudnamns tilldelning.

## Vad exporten bevisar – och inte bevisar

**Bevisar:**
- vilken service principal som har tilldelningen,
- vilken inbyggd roll och roll-definitionens ID som används,
- tilldelningens unika ID,
- att tilldelningen ligger på lagringskontot,
- att villkorsfälten är tomma i exporten.

**Bevisar inte:**
- rollens fullständiga `Actions` och `DataActions`,
- om deny assignments eller andra kontrollager påverkar faktisk åtkomst,
- samtliga tilldelningar på andra scopes utanför den exporterade vyn,
- vilka enskilda GitHub-workflows som använder identiteten vid körning.

## Säkerhetsbedömning

Den befintliga identiteten har en rolltilldelning på lagringskontonivå, inte endast på Lantmäteriets container. Den får därför inte återanvändas som identitet för den separata Lantmäteriet-pipelinen. Den befintliga tilldelningen ska lämnas orörd tills beroenden och workflows har inventerats.

För `skogskoll-lantmateriet` ska vi utforma en separat tilldelning på container-scope `lantmateriet-fastighetsdata`. Rollens dataåtgärder ska väljas efter verifierad pipelinebehovsanalys. Om historiska original inte ska kunna raderas ska delete inte ingå i rollen. Observera att frånvaro av delete inte i sig förhindrar överskrivning; unika blobnamn och immutability-skydd behöver fortsatt användas.

## Nästa steg

1. Inventera GitHub-workflows som autentiserar med den befintliga `skogskoll-github-actions`-identiteten.
2. Granska den fullständiga rolldefinitionen, särskilt `Actions` och `DataActions`.
3. Härled minsta nödvändiga behörigheter från Lantmäteriets faktiska lagringsoperationer.
4. Föreslå en separat container-scope-roll och genomför positiva/negativa åtkomsttester först efter uttryckligt godkännande.

Ingen Azure- eller GitHub-konfiguration har ändrats i samband med denna exportgranskning. Ingen data har laddats upp. OAPIF hålls separat.
