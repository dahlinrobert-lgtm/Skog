## 2026-12-06 – komplettering: officiell rolldefinition för Storage Blob Data Contributor

Microsoft Learn listar följande behörigheter för inbyggda rollen `Storage Blob Data Contributor` (RoleDefinitionId `ba92f5b4-2d11-453d-a403-e96b0029c9fe`):

**Actions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/write`
- `Microsoft.Storage/storageAccounts/blobServices/generateUserDelegationKey/action`

**DataActions**
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/delete`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/write`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/move/action`
- `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/add/action`

Rollen har enligt den publicerade definitionen inga `NotActions` eller `NotDataActions`. Det innebär att den omfattar mer än de operationer som de granskade Skog-workflows faktiskt använder: den tillåter även borttagning av containrar, borttagning/flytt av blobbar samt skrivning av container-egenskaper. På kontoscope blir behörighetsytan bred över kontots containrar.

Detta är den officiella publicerade rolldefinitionen, inte en separat live-export av tenantens roll-definition. Källan är [Microsoft Learn – Azure built-in roles for Storage](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/storage). Den faktiska rolltilldelningen och dess Storage Account-scope verifierades separat i Azure-exporten dokumenterad i PR #1010.

**Konsekvens:** använd inte Storage Blob Data Contributor som mall för Lantmäteriets container-scope-roll. Bygg en anpassad roll efter de operationer som den faktiska Lantmäteriet-pipelinen behöver. Det är särskilt viktigt att utesluta container-delete och blob-delete/move om historiska original ska bevaras. En roll utan delete behöver fortfarande kompletteras med create-only-uppladdning, unika namn och immutability där det krävs, eftersom write inte i sig är ett append-only-skydd.

---

## 2026-12-06 – workflow-inventering för delad Azure OIDC-identitet

Efter merge av PR #1010 har GitHub `main` granskats för Azure OIDC-användning. Kodgranskningen identifierar **11 workflows** som använder samma repository secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` och `AZURE_SUBSCRIPTION_ID` tillsammans med `azure/login@v2`:

1. `.github/workflows/test-azure-blob-oidc.yml`
2. `.github/workflows/sync-kungjort-azure.yml`
3. `.github/workflows/migrate-kungjort-archive-to-azure.yml`
4. `.github/workflows/police-events.yml`
5. `.github/workflows/police-events-azure-audit.yml`
6. `.github/workflows/police-events-azure-restore.yml`
7. `.github/workflows/police-events-azure-backfill.yml`
8. `.github/workflows/police-event-history-analysis.yml`
9. `.github/workflows/polisen-official-api-evaluation.yml`
10. `.github/workflows/viltdata-azure-archive.yml`
11. `.github/workflows/viltdata-azure-storage-smoke-test.yml`

### Verifierade operationer i kod

| Workflow/område | Container | Azure-operationer som framgår av workflow och granskad kod |
|---|---|---|
| OIDC-smoketest | `metadata` | Listar containrar; tar bort eventuell testblob före test; skriver testblob med overwrite; läser blobmetadata |
| Kungjort sync | `metadata`, `kungjort-raw`, `kungjort-changes` | Läser state/batcher/index; skriver nya batcher med overwrite avstängt; uppdaterar state och vissa index med overwrite påslaget; läser tillbaka kvalitetsrapport |
| Kungjort migration | `kungjort-raw`, `kungjort-changes` | Kontrollerar befintliga objekt och metadata; skapar saknade blobbar med overwrite avstängt; läser egenskaper för verifiering |
| Police ingest | `police-events` | Skapar nya run-segment och manifest med overwrite avstängt; läser tillbaka och verifierar innehåll |
| Police audit | `police-events` | Listar blobbar; läser manifest, metadata och blobegenskaper; deep audit laddar ned innehåll för hashkontroll |
| Police restore | `police-events` | Listar och laddar ned arkivobjekt; återställer lokalt, ingen Azure-uppladdning i restore-skriptet |
| Police backfill | `police-events` | Skapar containern om den saknas; skapar legacy-blob och manifest med overwrite avstängt; läser tillbaka och verifierar |
| Police history analysis | `police-events` | Läser/återställer arkivet lokalt för analys; rapporter publiceras som GitHub Actions-artifacts |
| Polisen official API | `police-events` | Skapar snapshot och manifest med overwrite avstängt; läser tillbaka och verifierar |
| Viltdata archive | `viltdata-kill-statistics` | Upload skapar endast nya objekt (overwrite avstängt); audit listar/läser och verifierar; restore laddar ned till ny lokal katalog |
| Viltdata smoke test | `viltdata-kill-statistics` | Skapar containern om den saknas; skriver syntetisk testblob/manifest med overwrite avstängt; läser tillbaka och verifierar |

### Viktig tolkning

- De elva workflows använder samma **namngivna GitHub repository secrets** i YAML. Själva secret-värdena är inte åtkomliga via kodgranskningen. Vi kan därför inte enbart från YAML bevisa att varje körning autentiserar som exakt den service principal som i Azure-exporten heter `skogskoll-github-actions`, även om detta är den avsedda gemensamma identiteten i tidigare projektunderlag.
- Azure RBAC-exporten verifierar att `skogskoll-github-actions` har `Storage Blob Data Contributor` på Storage Account-scope `stskogkolldata`. Den rolltilldelningen ska inte ändras innan alla beroenden har verifierats.
- Kodgranskningen visar minst en faktisk delete-operation i OIDC-smoketestet. Kungjort state och vissa index uppdateras med overwrite aktiverat. Övriga granskade arkivskrivningar använder huvudsakligen create-only/overwrite avstängt.
- Två workflows kan skapa container om den saknas: Police backfill och Viltdata smoke test. Det är en container-management-åtgärd utöver blob-dataoperationer.
- Inga granskade affärsflöden för Lantmäteriet finns i denna lista. Lantmäteriet ska använda den separata appregistreringen `skogskoll-lantmateriet` och dess federerade credential.
- National-harvest-workflows med dedikerade client IDs eller GitHub Environment variables är separata och ingår inte bland dessa elva. De ska inte räknas som beroenden av repository secrets ovan eller återanvändas för Lantmäteriet utan separat beslut.

### Konsekvens för least-privilege-design

Lantmäteriets container-scope-roll ska härledas från dess egna faktiska operationer, inte från den gemensamma identitetens Contributor-roll. För Lantmäteriet ska vi i första hand undvika container creation från workflow (containern finns redan), delete och overwrite av historiska original. Skapa unika blobnamn och manifest; skriv create-only där det är möjligt; läs tillbaka och verifiera SHA-256. Bedöm om separat writer och reader behövs.

**Återstår:** verifiera exakt Application (client) ID för repository secret `AZURE_CLIENT_ID` mot Entra service principal Object ID `3e2c096b-326c-432e-aa0c-e6a161efd74e`, samt granska fullständiga `Actions`/`DataActions` i roll-definitionen. GitHub secrets kan inte läsas ut med tillgänglig integration. Ingen Azure RBAC-, Entra-, OIDC-, workflow- eller blobkonfiguration har ändrats genom inventeringen. OAPIF hålls separat.

Evidensrapport: `docs/AZURE_SHARED_OIDC_WORKFLOW_PERMISSION_INVENTORY_2026-12-06.md`.

---

# Azure – konto- och kostnadsdrift för Skog/Skogskoll

**Senast verifierad:** 2026-12-05 (portalbild; manuellt underlag)  
**Verifieringsunderlag:** användarens skärmbilder från Azure Portal. Detta dokument beskriver observerat portalnuläge, inte en automatisk kontroll eller en garanti om framtida kostnad.

## Konto och prenumeration

- Storage Account: `stskogkolldata`.
- Prenumeration: `Azure subscription 1`.
- Prenumerations-ID: `e758647f-da18-4063-adfd-f1ce79d5d2af`.
- Prenumerationsstatus i Resource Manager: `Aktiv` (tidigare dokumenterad 2026-11-23; inte omkontrollerad i bilden 2026-12-05).
- Kontotyp: StorageV2 (general purpose v2), standardprestanda. Bekräftat i portalbild 2026-12-05.
- Region: `swedencentral` (Sweden Central). Bekräftat i portalbild 2026-12-05.
- Redundans: LRS (lokalt redundant lagring). Bekräftat i portalbild 2026-12-05.
- Publik blobåtkomst/anonym blobåtkomst: inaktiverad. Bekräftat i portalbild 2026-12-05.
- Offentlig nätverksåtkomst: aktiverad; åtkomstomfång visas som alla nätverk. Bekräftat i portalbild 2026-12-05. Detta är en nätverksregel och innebär inte anonym blobåtkomst.
- TLS-miniminivå: 1.2. Bekräftat i portalbild 2026-12-05.
- Säker överföring krävs: aktiverad. Bekräftat i portalbild 2026-12-05.
- Åtkomst med lagringskontonyckel: aktiverad. Bekräftat i portalbild 2026-12-05.
- Infrastrukturkryptering: inaktiverad. Bekräftat i portalbild 2026-12-05; detta är inte samma sak som att lagringskryptering saknas.
- GitHub Actions OIDC-identiteten `skogskoll-github-actions` har tidigare dokumenterats med `Storage Blob Data Contributor` på Storage Account-scope (`This resource`). Identiteten delas av flera Skog-workflows. Rolltilldelningen är inte omkontrollerad i portalbilden 2026-12-05. Ändra inte roll eller scope utan konsekvensanalys.

## Portalavläsning 2026-12-05 – dataskydd och nätverk

| Funktion | Observerat läge |
|---|---|
| Hierarkiskt namnrymd (HNS) | Inaktiverat |
| Standardåtkomstnivå | Hot |
| Anonym blobåtkomst | Inaktiverad |
| Mjuk borttagning för blobbar | Aktiverad, 14 dagar |
| Mjuk borttagning för behållare | Aktiverad, 14 dagar |
| Blobversionering | Aktiverad |
| Ändringsflöde (Change Feed) | Inaktiverat |
| NFS v3 | Inaktiverat |
| Åtkomst med lagringskontonyckel | Aktiverad |
| TLS-miniminivå | Version 1.2 |
| Infrastrukturkryptering | Inaktiverad |
| Offentlig nätverksåtkomst | Aktiverad |
| Åtkomstomfång för offentligt nätverk | Aktivera från alla nätverk |
| Privata slutpunktsanslutningar | 0 |
| Fil­tjänstens mjuka borttagning | Aktiverad, 7 dagar |
| Fil­tjänstens identitetsbaserade åtkomst | Inte konfigurerad |
| Fil­tjänstens standardbehörigheter på resursnivå | Inaktiverade |

Portalbilden visar inte behållarspecifika RBAC-tilldelningar, ACL:er, nätverksbrandväggens fullständiga regler eller GitHub OIDC-rollens aktuella principal/scope. Dessa punkter är därför **inte verifierade** av bilden.

## Säkerhetsbedömning för Lantmäteriets fastighetsdata

De tre ansökningskritiska infrastrukturvärdena är bekräftade i portalbilden: StorageV2, Sweden Central och LRS. Anonym blobåtkomst är inaktiverad. Däremot visar bilden att kontot accepterar nätverksåtkomst från alla nätverk och att åtkomst med lagringskontonyckel är aktiverad.

Detta innebär inte att data är offentligt läsbara, men det visar att åtkomstkontrollen ännu inte är verifierad som separat och begränsad för fastighetsmaterialet. Innan fastighetsdata skrivs till Azure ska vi:

1. Inventera befintliga behållare och deras ändamål utan att ändra dem.
2. Bestämma en separat behållare för Fastighetsindelning Nedladdning, vektor.
3. Granska behållarens data-plane RBAC/ACL och identifiera exakt vilka arbetslaster och personer som behöver åtkomst.
4. Verifiera GitHub Actions OIDC-identitetens faktiska rolltilldelning och scope.
5. Bedöma om nätverksåtkomst kan begränsas utan att bryta befintliga workflows eller den framtida backendens drift.
6. Bedöma om lagringskontonyckelåtkomst kan stängas av först när samtliga beroenden har inventerats och testats.

**Ändra inte nätverksåtkomst, Shared Key, befintliga RBAC-roller eller identiteter i detta dokumentationssteg.** Nuvarande konto delas av flera projektflöden; en ändring kan orsaka driftavbrott.

## Behållarinventering 2026-12-06 – Azure Portal

Användarens skärmbild av `stskogkolldata` → Behållare visar nio befintliga behållare. Samtliga visas med anonym åtkomstnivå **Privat** och läget **Tillgängligt**:

| Behållare | Senast ändrad (portalbild) | Anonym åtkomst |
|---|---|---|
| `logs` | 2026-11-04 20:31:50 | Privat |
| `kungjort-changes` | 2026-11-04 20:34:21 | Privat |
| `kungjort-raw` | 2026-11-04 20:34:10 | Privat |
| `metadata` | 2026-11-04 20:34:30 | Privat |
| `national-algdata` | 2026-11-18 22:35:04 | Privat |
| `police-events` | 2026-11-11 15:39:38 | Privat |
| `project-manager` | 2026-11-21 20:28:13 | Privat |
| `skogsstyrelsen-national-harvest` | 2026-11-28 20:36:54 | Privat |
| `viltdata-kill-statistics` | 2026-11-18 22:28:18 | Privat |

Ingen av de nio synliga behållarna är tydligt avsedd för Lantmäteriets Fastighetsindelning Nedladdning, vektor. `metadata` är generisk och ska inte återanvändas för GeoPackage-original eller nationella fastighetsreleaser utan uttryckligt arkitekturbeslut. Övriga behållare har separata namngivna ändamål.

### Rekommendation

Skapa en separat behållare med föreslaget namn `lantmateriet-fastighetsdata` för den beviljade nedladdningsprodukten LM2026/171968. Namnet är ett förslag, inte en redan skapad resurs. Behållare ska vara privat; anonym åtkomst ska inte aktiveras.

Innan skapande eller uppladdning ska vi:
1. fastställa avsedd uppdelning mellan originalpaket, staging, manifest och godkända kommun-/nationella releaser;
2. granska data-plane RBAC/ACL och ge minsta nödvändiga åtkomst till rätt arbetslaster;
3. kontrollera GitHub Actions OIDC-rollens principal och scope samt att befintliga workflows inte påverkas;
4. besluta om retention/versionering/immutability utifrån beslutet LM2026/171968 och GDPR-minimering.

Ingen behållare har skapats och inga befintliga behållare, behörigheter eller data har ändrats. Skärmbilden visar namn, senast ändrad, anonym åtkomst och status, men inte innehåll, RBAC/ACL, brandväggsregler eller fullständiga ändamål. OAPIF/Fastighetsindelning Direkt är fortsatt separat och omfattas inte av detta beslut.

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

## Microsoft Entra – katalogroller för företagsprogrammet 2026-12-06

Användarens Azure Portal-bild visar företagsprogrammet `skogskoll-github-actions` under **Roller och administratörer**. I den synliga vyn listas de inbyggda administrativa rollerna `Administratör av molnprogram` och `Rapportläsare`, båda med 0 tilldelningar.

Detta är katalogroller i Microsoft Entra ID. Vyn visar inte Azure RBAC för Storage Account och kan inte användas för att dra slutsatsen att tjänsteidentiteten saknar åtkomst till Azure-resurser. Den tidigare IAM-bilden visar separat att tjänsteidentiteten har `Storage Blob Data Contributor` på Storage Account-scope.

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

### Vad som ännu behöver verifieras i Entra

- Företagsprogrammets Application (client) ID och Object ID via Egenskaper.
- Motsvarande app registration och dess federerade credentials (issuer, subject, audience).
- Vilka GitHub repository/environment/branch-villkor som är tillåtna.
- Faktisk RBAC-roll och scope för reader/writer-identiteterna.
- Om den gemensamma identiteten används i fler workflows än de granskade exemplen ovan.

Ingen identitet, federerad credential, GitHub secret/variable, rolltilldelning, Azure-inställning eller behållare har ändrats.

## Faktureringsbudget och varningar

- Prenumerationen uppgraderades till Pay-As-You-Go och visades som aktiv vid tidigare kontroll.
- Budgetnamn: `Skogskoll-budget`.
- Belopp: 200 SEK per månad.
- Återställningsperiod: månadsvis.
- Portalens tidigare visade budgetperiod: 2026-11-01 till 2030-10-31.
- Kostnadsaviseringar: 50 % (100 SEK), 75 % (150 SEK) och 90 % (180 SEK).
- Aviseringsmottagare konfigurerades för projektets två angivna e-postadresser.
- Åtgärdsgrupp: Ingen.

**Viktig begränsning:** Azure Cost Management-budgetar och deras aviseringar är uppföljnings-/notifieringsmekanismer, inte ett hårt kostnadstak. De stoppar inte automatiskt resurser eller hindrar debitering när budgeten överskrids.

## Dataskydd – tidigare verifierade inställningar

Vid portalgranskning 2026-11-23 dokumenterades Azure Backup för blobbar inaktiverat, point-in-time restore inaktiverat, blob- och container-soft-delete 14 dagar, blobversionering aktiverad, ingen automatisk versionsgallring vald, Change Feed inaktiverat och versionsbaserad immutability inte aktiverad. Portalbilden 2026-12-05 bekräftar åter soft delete och versionering men visar inte alla dessa övriga inställningar på nytt.

## Beslut och driftprinciper

1. Bevara blobversionering och 14 dagars soft delete för blobbar och behållare tills separat retention-/kostnadsbedömning gjorts.
2. Aktivera inte generell gallring/radering av snapshots eller blobversioner utan separat konsekvensanalys.
3. Skapa inte fastighetsbehållare eller skriv fastighetsdata innan separat åtkomstmodell och dokumenterad datalagringsmodell är godkända.
4. Applikationens append-only-historik, snapshots, manifest och SHA-256-kontroller är separata från Azures versions- och soft-delete-skydd.
5. Genomför ett avgränsat restore-test för en icke-produktionskritisk testblob innan återställningsförmågan betraktas som verifierad.
6. Behåll skillnaden mellan teknisk åtkomst, rätt till lagring, kommersiell användning och kundvisning.

## Kvarstående kontroller

- Inventera behållare och deras nuvarande data-plane RBAC/ACL.
- Verifiera GitHub Actions OIDC-rolltilldelning, principal och scope.
- Granska Azure-nätverksregler, privata slutpunkter och beroenden innan eventuell begränsning.
- Inventera beroenden av Shared Key innan eventuell avstängning.
- Matcha Azure-avtalspart, relevanta underbiträden och Microsofts aktuella DPF-täckning mot villkoren.
- Genomför separat restore-test.
- Följ faktisk debitering och kostnadsaviseringar.

## Avgränsningar

Portalbilden är en manuell ögonblicksbild och bevisar inte kontinuerligt nuläge. Den bekräftar inte behållarspecifik isolering, fullständig RBAC-konfiguration, OIDC-rollens aktuella status eller juridiska rättigheter. Den bekräftar inte heller att fastighetsdata redan har laddats upp till Azure.

## Lantmäteriet – föreslagen containerdesign 2026-12-06

### Beslut som dokumenteras

För den beviljade produkten **Fastighetsindelning Nedladdning, vektor**, ärende `LM2026/171968`, används en egen privat Blob-container i befintligt Storage Account:

- Föreslaget namn: `lantmateriet-fastighetsdata`.
- Storage Account: `stskogkolldata` (StorageV2, Sweden Central, LRS enligt portalverifiering 2026-12-05).
- Anonym åtkomst: Privat/av.
- Ingen befintlig container återanvänds.
- **Detta är ett designbeslut/förslag. Containern är inte skapad.**

### Föreslagna prefix (virtuella mappar)

Azure Blob Storage använder blobnamn/prefix; följande är en logisk namngivningsstandard, inte fysiska kataloger:

```text
lantmateriet-fastighetsdata/
├── source/
│   └── packages/<delivery-id>/<package-id>/<original-filename>
├── staging/
│   └── runs/<run-id>/...
├── manifests/
│   ├── deliveries/<delivery-id>/manifest.json
│   └── releases/<release-id>/manifest.json
├── releases/
│   └── national/<release-id>/...
└── validation/
    └── runs/<run-id>/...
```

- `source/`: byte-identiska original från Lantmäteriets leveranser. Skriv aldrig över ett tidigare original; använd leverans-ID, paket-ID och originalfilnamn samt verifierad SHA-256.
- `staging/`: ofullständiga/temporära importer och bearbetning. En körning får inte markeras som publicerad förrän samtliga förväntade paket och kontroller är godkända. Ofullständig körning får inte ersätta en tidigare release.
- `manifests/`: maskinläsbara manifest med leverans-/release-ID, källreferens, mottagnings-/bearbetningstid, paketlista, storlek, SHA-256, CRS, datamängds-/produktversion och QA-status. Undvik personuppgifter och kundspecifika fastighetsfrågor i nationella manifest.
- `releases/national/`: endast kompletta, validerade och publiceringsgodkända nationella releaser. Varje release får ett unikt, oföränderligt ID; uppdatering skapar en ny release i stället för att skriva över den gamla.
- `validation/`: QA-rapporter, inventeringar och kontrollresultat knutna till run-/release-ID. Ingen kunddata eller onödiga kopior.

### Versionshantering, radering och immutability

Portalavläsningen 2026-12-05 visar på Storage Account-nivå: Blob versioning aktiverad, blob soft delete 14 dagar och container soft delete 14 dagar. Dessa är kontoinställningar enligt den tillgängliga bilden; kontrollera att de fortfarande gäller när containern skapas. De är inte ett substitut för applikationsstyrd historik och manifest.

- Skapa unika blobnamn för original, körningar och releaser. Förlita dig inte enbart på blobversionering för att bevara leveranshistorik.
- Skriv aldrig över eller radera godkända original/releaser i normal pipeline.
- Ingen WORM/immutability-policy aktiveras i detta steg. Tidigare dokumenterad WORM-testpolicy för en annan dedikerad container ska inte antas gälla här.
- Retention, eventuell immutability och gallring beslutas först efter kontroll av produktvillkor, lagringsbehov, personuppgiftsminimering och återställningskrav.
- LRS ger lokal redundans, inte geografisk katastrofåterställning. Backup/återläsning måste hanteras och testas separat om verksamhetskravet kräver det.

### Åtkomstmodell – målbild, inte konfigurerad

- Skapa separat Entra-appregistrering/service principal för Lantmäteriets pipeline; återanvänd inte `skogskoll-github-actions` eller national-harvest-identiteterna.
- Federerad credential ska begränsas till Skog-repot och en avsedd skyddad branch eller GitHub Environment. Använd verifierat immutable Organization ID `334291082` och Repository ID `1431628710`, med issuer `https://token.actions.githubusercontent.com` och audience `api://AzureADTokenExchange`.
- Tilldela minsta nödvändiga Blob-dataroll på container-scope för just `lantmateriet-fastighetsdata`. Välj rollen efter om pipelinen behöver skapa/skriva, läsa eller radera; anta inte att Storage Blob Data Contributor är minsta privilegium.
- Separera writer och reader om användningsfallen kräver olika rättigheter. Kund-/applikationsläsning ska inte automatiskt få pipeline-skrivbehörighet.
- Befintlig `skogskoll-github-actions` har enligt IAM-bilden Storage Blob Data Contributor på hela Storage Account. Ändra inte den rolltilldelningen innan alla beroenden har inventerats och testats.
- Nätverksåtkomst från alla nätverk och Shared Key är aktiverade enligt portalbilden. Ändra inte dessa kontoinställningar i samband med container-skapandet; bedöm dem separat efter beroendeinventering.

### Skapandeordning och kontrollpunkter

1. Bekräfta att container-namnet är ledigt och att Storage Account fortfarande har rätt region/redundans/säkerhetsinställningar.
2. Skapa `lantmateriet-fastighetsdata` med anonym åtkomst **Private**. Skapa inga blobs och ladda inte upp källdata i samma moment.
3. Verifiera container properties och att anonym åtkomst inte fungerar.
4. Skapa separat Entra-appregistrering och service principal; lägg till en enda GitHub OIDC federated credential för avsedd branch/environment.
5. Tilldela container-scope RBAC först efter att principal-ID verifierats.
6. Kör avgränsade positiva och negativa tester: avsedd identitet kan utföra endast nödvändiga operationer i den nya containern; den saknar åtkomst till övriga containrar. Kontrollera även att befintliga workflows fungerar oförändrat.
7. Först därefter börja ladda upp testmaterial och därefter godkända originalpaket.

### Avgränsning

Designen gäller endast Fastighetsindelning Nedladdning, vektor, `LM2026/171968`. Fastighetsindelning Direkt/OAPIF är en separat produkt med separat behörighetsprövning. Inga Azure-resurser, identiteter, behörigheter eller data har ändrats genom denna dokumentation.

## 2026-12-06 – Azure-behållare skapad och portalverifierad

Användaren har skapat containern `lantmateriet-fastighetsdata` i Storage Account `stskogkolldata`.

### Verifierat i Azure Portal-bilder 2026-12-06

- Containern visas öppnad under `stskogkolldata`.
- Behållarlistan visar totalt 10 objekt och den nya containern `lantmateriet-fastighetsdata`.
- Kolumnen **Anonym åtkomstnivå** visar `Privat` för den nya containern.
- Senast ändrad/skapat enligt behållarlistan: `2026-12-06 11:13:56` (portalens visning).
- Den öppnade behållaren visar `Visar alla 0 objekt` och `Inga objekt hittades`; ingen blobdata har laddats upp.
- Inga övriga behållare eller kontoinställningar har ändrats enligt användarens redovisning.

### Avgränsning av vad bilden bevisar

Behållarens anonymåtkomstnivå är Privat. Raden `Autentiseringsmetod: Åtkomstnyckel (Växla till Microsoft Entra-användarkonto)` i den öppnade behållarvyn beskriver portalens aktuella autentiseringsmetod för dataåtkomst, inte behållarens anonyma åtkomstnivå. Den ska inte tolkas som att containern är publik eller som verifiering av den kommande appidentitetens behörigheter.

### Status och nästa steg

- **Genomfört:** separat privat container skapad.
- **Verifierat:** rätt container i rätt Storage Account, anonym åtkomst Privat, tom container.
- **Inte genomfört:** separat Entra-appregistrering/service principal, federerad GitHub OIDC-credential, container-scope RBAC och positiva/negativa åtkomsttester.
- Nästa steg är att skapa separat Entra-appregistrering för Lantmäteriet och därefter konfigurera OIDC och container-scope RBAC. Skapa inga credentials eller rolltilldelningar på den befintliga delade `skogskoll-github-actions`-identiteten.
- Fastighetsindelning Direkt/OAPIF har fortsatt separat behörighetsprövning.

Ingen blobdata har laddats upp och inga befintliga identiteter, credentials, RBAC-tilldelningar eller andra containrar har ändrats i detta steg.

---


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



## 2026-12-06 – föreslagen separat Lantmäteriet-roll

En separat custom role-definition och dess begränsningar finns i `azure/roles/lantmateriet-blob-writer-role.json` och `docs/LANTMATERIET_CUSTOM_BLOB_ROLE_2026-12-06.md`. Förslaget ger endast blob read/write DataActions, saknar container-management och delete/move, och ska tilldelas endast på container-scope `lantmateriet-fastighetsdata`. Rollen är inte skapad eller tilldelad. Blob write kan fortfarande skriva över; importadaptern måste därför använda create-only-villkor, unika namn och verifierad readback. Ingen Azure-konfiguration har ändrats.


## 2026-12-06 – korrigering: Lantmäteriet-containern är inte skapad

Den tidigare formuleringen att containern redan är provisionerad var felaktig. Den auktoritativa portalinventeringen i `docs/LANTMATERIET_AZURE_CONTAINER_INVENTORY_2026-12-06.md` visar nio containrar och ingen `lantmateriet-fastighetsdata`. Även `docs/LANTMATERIET_AZURE_CONTAINER_DESIGN_2026-12-06.md` anger uttryckligen att containern är föreslagen och inte skapad.

Följaktligen är custom-rollen i `azure/roles/lantmateriet-blob-writer-role.json` endast en rollspecifikation. Den får inte tilldelas innan containern har skapats som en separat, uttryckligen godkänd infrastrukturåtgärd. Importworkflow ska inte skapa containern och ska fail-closed om den saknas. Ingen Azure-resurs eller RBAC-tilldelning ändras genom denna dokumentationskorrigering.
