# Lantmäteriet – Azure containerdesign

**Datum:** 2026-12-06  
**Status:** Föreslagen design, ännu inte implementerad.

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

