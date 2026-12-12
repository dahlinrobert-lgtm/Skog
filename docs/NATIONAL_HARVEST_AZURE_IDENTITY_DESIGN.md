# Nationellt avverkningsarkiv – separat Azure-identitet och behörighetsdesign

**Datum:** 2026-11-28  
**Status:** Ursprungligt designunderlag; se statusnoteringen 2026-12-12 nedan. Dedikerad container, separata reader-/writer-identiteter, containeravgränsad RBAC/OIDC och syntetisk verifieringskedja har därefter etablerats. Den daterade nationella analyskopian av snapshot 2026-12-02 är uppladdad och verifierad i privat Azure; ingen livefeed eller automatiserad produktionsläsare är driftsatt.  
**Omfattning:** Syntetisk pilot för Azure Blob write/readback/audit/restore

## Statusnotering 2026-12-12 – syntetisk Azure-pilot genomförd

Den ursprungliga designen ovan har delvis genomförts och verifierats med syntetiska data:

- Privat container `skogsstyrelsen-national-harvest` finns i Storage Account `stskogkolldata`, Resource Group `rg-skogskoll-data`, region `swedencentral`; public access är None.
- Dedikerad reader-identitet `6348d03f-5b10-45b8-8e50-40022b901b49` har container-scope `Storage Blob Data Reader`. Reader run [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175296730) verifierade listning och nekad upload. Reader inventory [#6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46183045642) såg exakt 11 dokumenterade syntetiska blobbar.
- Dedikerad writer-identitet `67c08a68-0d58-4968-bb70-e3ed81b2c036` har separat container-scope custom role. Writer run [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175605189) verifierade syntetisk upload/readback och nekad delete.
- Syntetisk kedja [#2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181104835) verifierade manifest-/SHA-256-audit, återläsning och oberoende reader-inventering. Syntetisk kedja [#3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46182519266) verifierade server-side overwrite-denial med `BlobImmutableDueToPolicy`, byte-for-byte-readback och restore.
- Container-level time-based WORM är en dag och `Unlocked`. Overwrite-denial är verifierad under retention; olåst WORM ger inte delete-skydd. Writer-delete-denial är RBAC. Villkorad auto-lock har tidigaste datum 2026-12-28 och kräver fortsatt godkänd guard; anta inte att policyn är låst utan en ny verifierad körning.

**Kvarstående produktionsgrind:** den daterade analyskopian är verifierad med oberoende reader-readback (se statusavsnittet 2026-12-12 och AI_HANDOVER.md). Detta är inte en löpande nationell arkivpipeline eller automatiserad tjänsteläsare. Framtida runtime kräver separat tjänsteidentitet, minsta RBAC, nätverksgranskning och dataskydds-/kundvisningsbeslut. Rätt till permanent historisk lagring måste dokumenteras före uppladdning. Kommersiell användning och kundvisning är separata beslut. Befintlig Git-publicering och historik ska vara oförändrad tills övergången är separat godkänd.

Azure är den föredragna målplattformen för framtida automatiserad tjänsteläsning efter rättighetsgrinden. Den redan verifierade reader-identiteten ska användas; skapa inte en ny identitet eller återanvänd den breda gemensamma `skogskoll-github-actions`-identiteten.


## 1. Beslut och avgränsning

Målet är att testa arkivmönstret för nationella avverkningsanmälningar utan att återanvända eller ändra den gemensamma OIDC-identiteten `skogskoll-github-actions`.

Föreslagen lösning är en separat Microsoft Entra-applikation/service principal för skrivning och en separat läsidentitet för audit/restore. Båda federeras via GitHub Actions OIDC och får behörighet endast på en särskild container i det befintliga Storage Account `stskogkolldata`. Detta beskriver det ursprungliga designläget; container och dedikerade GitHub OIDC-identiteter är sedan etablerade och verifierade enligt statusnoteringen 2026-12-12.

Föreslaget container-namn: `skogsstyrelsen-national-harvest`.

**Ingen riktig Skogsstyrelsen-källdata får användas i piloten.** Syntetiska payloads ska vara egenkonstruerade och tydligt märkta som testdata. Permanent historisk lagring av den verkliga produkten kräver en separat dokumenterad rättighetsbedömning.

## 2. Verifierat nuläge

- Storage Account: `stskogkolldata`, region `swedencentral`.
- Kontot har privat blobåtkomst, TLS-miniminivå 1.2, LRS, blobversionering och 14 dagars soft delete enligt portalgranskningen 2026-11-23.
- Gemensam identitet `skogskoll-github-actions` har `Storage Blob Data Contributor` på Storage Account-scope och används av flera workflows.
- Viltdata-arkivets kod ger ett återanvändbart mönster för create-only upload, SHA-256/byte count, readback, djup audit och restore. Det är källspecifik kod och ska inte kopieras utan anpassning.
- Viltdata-containern har syntetisk write/readback-evidens, men Viltdata-arkivets fullständiga upload/audit/restore är inte live-verifierade.
- Container, separata GitHub OIDC-identiteter, containeravgränsad RBAC och GitHub environment är etablerade och verifierade. Den daterade analyskopian är dessutom verifierad i Azure. Permanent retention, framtida runtime och kundvisning är fortfarande separata beslut.

## 3. Identiteter och RBAC

### 3.1 Skrividentitet

Skapa en särskild Entra-applikation/service principal, exempelvis `skog-national-harvest-archive-writer`.

- Federerad inloggning från GitHub Actions OIDC; inga klienthemligheter eller lagrade credentials.
- Rolltilldelning begränsas till den särskilda nationalarkivcontainern.
- Behörigheten ska stödja create-only blobskrivning samt readback-verifiering.
- Använd inte bred `Storage Blob Data Contributor` på kontonivå.
- Föredra en egen anpassad dataroll utan delete-behörighet. Exakta `dataActions` ska härledas från SDK-anropen och verifieras med ett negativt delete-test innan piloten godkänns. Om detta inte kan verifieras ska ingen skrivroll tilldelas.

### 3.2 Läsidentitet

Skapa en separat Entra-applikation/service principal, exempelvis `skog-national-harvest-archive-reader`.

- Federerad via GitHub Actions OIDC.
- Inbyggd `Storage Blob Data Reader` på endast samma container.
- Används för inventering, djup audit och restore.
- Ska inte kunna skapa, ändra eller radera blobbar.

Två identiteter ger en tydlig gräns mellan skrivning och läsande verifiering. Det är acceptabelt att en begränsad syntetisk upload-körning använder writer-identiteten för omedelbar readback; den oberoende audit/restore-körningen ska använda reader-identiteten.

### 3.3 Container-scope

Rolltilldelningens scope ska vara exakt:

`/subscriptions/<subscription-id>/resourceGroups/<resource-group>/providers/Microsoft.Storage/storageAccounts/stskogkolldata/blobServices/default/containers/skogsstyrelsen-national-harvest`

Den faktiska Resource Group `rg-skogskoll-data` och containern har senare verifierats i Azure. Denna text beskriver den ursprungliga förkontrollen; verifierad status finns i statusnoteringen 2026-12-12.

Skapa containern separat med administrativt konto/behörighet innan dataidentiteterna får åtkomst. Workflows ska inte ha behörighet att skapa containrar eller ändra Storage Account-konfiguration.

## 4. GitHub Actions OIDC

Etablerat GitHub Environment: `national-harvest-archive` (använt av de dedikerade OIDC-workflows).

- Begränsa environment till `main`; konfigurera vid behov godkännandekrav innan skrivjobb får köras.
- Lägg respektive `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` och `AZURE_SUBSCRIPTION_ID` som environment secrets/variables enligt vald workflow-konvention. Inga hemliga nycklar behövs för OIDC.
- Federerad credential använder issuer `https://token.actions.githubusercontent.com` och audience `api://AzureADTokenExchange`.
- Subject ska matcha GitHub-repot och det skyddade environmentet, exempelvis `repo:dahlinrobert-lgtm/Skog:environment:national-harvest-archive`.
- Kontrollera att workflow-jobbet uttryckligen anger `environment: national-harvest-archive` och endast begär `id-token: write` där Azure-inloggning behövs.
- Använd separata client IDs för writer och reader. Dela inte den befintliga Viltdata-/gemensamma identiteten.

Den faktiska OIDC-inloggningen för de dedikerade GitHub Actions-identiteterna är verifierad i de dokumenterade smoke-/copy-workflows. Eventuella framtida runtime-credentials måste granskas separat; de får inte antas ärva dessa verifieringar.

## 5. Syntetisk verifieringsplan (ursprunglig plan; genomförd enligt statusnoteringen 2026-12-12)

Genomför i denna ordning efter separat uttryckligt godkännande och när Azure-administrativ åtkomst finns:

1. Bekräfta Storage Account, region, Resource Group, nätverksregler och att föreslagen container inte redan används.
2. Skapa separat container och två identiteter; tilldela writer-rollen utan delete och reader-rollen på container-scope.
3. Skapa skyddat GitHub environment och federerade credentials. Verifiera att OIDC fungerar från rätt repo/branch/environment.
4. Kör syntetisk upload med ett litet, deterministiskt testdataset och manifest. Sätt metadata med testmarkering, objekt-ID, byte count och SHA-256.
5. Läs tillbaka varje blob och manifest och jämför exakta bytes, storlek, metadata och hash.
6. Kör djup audit med reader-identiteten: inventera alla objekt, upptäck saknade/extra/orphan-objekt och kontrollera manifestreferenser.
7. Kör restore till en ny tom katalog med reader-identiteten. Jämför återställda filer byte-för-byte med testkällan.
8. Negativa tester: reader får inte skriva; writer får inte radera; båda identiteterna nekas åtkomst till andra containrar och konton.
9. Spara körnings-ID, loggar, manifest, hashvärden och RBAC-scope som verifieringsevidens. Ta inte bort testobjekt innan audit/restore-evidensen är bevarad; städa endast enligt separat godkänd plan.

Godkänt syntetiskt test kräver att samtliga positiva och negativa tester passerar. En lyckad OIDC-inloggning ensam är inte tillräcklig.

## 6. Retention, skydd och kostnad – öppna beslut

Nuvarande konto har versionering och 14 dagars soft delete, men immutability, Azure Backup, point-in-time restore och Change Feed är inte aktiverade enligt senaste portalunderlaget. Detta är kontonivåinställningar och kan påverka andra arkiv.

Innan produktionsarkiv beslutas ska följande bedömas separat:
- om container-/blobnivåns immutability policy behövs och om den ska vara tidsbaserad eller legal hold,
- hur versionering och soft delete påverkar faktisk lagring och kostnad,
- om lifecycle-regler alls är förenliga med kravet att bevara historik,
- om nätverksåtkomst kan begränsas utan att störa befintliga workflows,
- kostnad för transaktioner, läsback, versioner och retention.

Ändra inte kontogemensamma skyddsinställningar som del av den syntetiska identitetspiloten.

## 7. Rättighetsgrind för riktiga data

Teknisk åtkomst, OIDC och lyckad syntetisk arkivering ger ingen rätt att lagra Skogsstyrelsens nationella avverkningsanmälningar permanent. Innan en verklig payload får lämna GitHub måste dokumenterat underlag täcka åtminstone:
- exakt produkt/lager och datainnehåll,
- permanent historisk lagring och bevarandeperiod,
- kopiering till Azure och eventuell geografisk placering,
- bearbetning, delta-/checkpoint-historik och återställning,
- kommersiell användning, kundvisning och eventuell vidare distribution.

Om rättighetsläget är oklart fortsätter Git-publiceringen oförändrad. Ingen riktig källdata får laddas upp under denna design/pilot.

## 8. Arkitekturpassning och påverkan

Detta utökar befintligt nationalarkiv och återanvänder verifieringsprinciperna från Viltdata-arkivet; det skapar inte en ny snapshotmotor. Den framtida adaptern ska använda befintligt full-/delta-/checkpoint-format och fail-closed-regler. Producent, manifestpekare, audit, restore och workflow ska ändras samordnat först efter att pilotens verifieringsgrindar passerat.

Ingen ändring görs nu i `scripts/monitor_national.py`, `.github/workflows/national-monitor.yml`, befintliga snapshots eller Git-historik.

## 9. Ursprungliga nästa steg (historik – ersatta av statusnoteringen 2026-12-12)

1. Granska och godkänn denna design.
2. Verifiera aktuell Azure Resource Group och om den föreslagna containern finns.
3. Först därefter, med uttryckligt godkännande, skapa container, separata identiteter, federerade credentials och minsta RBAC.
4. Kör enbart syntetisk end-to-end-verifiering.
5. Uppdatera denna design och `STORAGE_INVENTORY.md` med faktisk evidens innan någon produktionsmigrering övervägs.


## 10. Container-level WORM – rekommenderad nästa säkerhetsgrind (2026-11-28)

Den separata bedömningen och syntetiska testplanen finns i [NATIONAL_HARVEST_AZURE_WORM_ASSESSMENT.md](NATIONAL_HARVEST_AZURE_WORM_ASSESSMENT.md).

Förstahandsalternativet är en olåst, kort time-based immutability policy på endast `skogsstyrelsen-national-harvest`. Container-level WORM kräver inte att blobversionering aktiveras och skyddar befintliga och nya blobbar i containern mot overwrite när policyn är aktiv.

**Viktig precisering från Microsoft Learn:** en olåst containerpolicy ger inte delete-skydd. Den kan användas för att verifiera server-side overwrite-skydd, medan nuvarande negativa delete-test med writer endast verifierar RBAC. WORM-skydd mot delete kräver låst policy. Låsning är irreversibel i den meningen att policyn inte kan tas bort eller kortas; containern måste vara tom före borttagning. Låsning är därför en separat, ännu inte godkänd driftbeslutspunkt.

Ingen policy har skapats eller ändrats. Ingen riktig källdata har laddats upp. Git-publicering, snapshots, produktionsinsamling och gemensam Storage Account-konfiguration är oförändrade.


## 2026-12-12 – Förtydligande: GitHub reader är inte framtida runtime-identitet

Den befintliga reader-identiteten (`6348d03f-5b10-45b8-8e50-40022b901b49`) är federerad för GitHub Actions Environment `national-harvest-archive` och används för inventory, audit och readback. Den har container-scope `Storage Blob Data Reader`, vilket innebär list-/läsbehörighet för hela containern. Den är inte en Managed Identity för en applikationsruntime och ska inte utan separat beslut återanvändas som kundtjänstens identitet.

En framtida runtime ska använda en separat Managed Identity om den körs i Azure, annars separat workload federation/OIDC. Begränsa läsningen till ett curated serving-lager eller annan minsta datayta. Prefixbegränsning följer inte automatiskt av vanlig container-scope RBAC; utred separat container eller verifierade ABAC-villkor. Inventera ärvda konto-/resursgrupps-/prenumerationsroller för den nya principalen och verifiera nekad write/delete/policy-/role-/container-hantering.

Dataskydd och kundvisning är separata från CC0 och från teknisk läsbehörighet. Se `NATIONAL_HARVEST_SERVICE_READER_SECURITY_REVIEW.md`.
