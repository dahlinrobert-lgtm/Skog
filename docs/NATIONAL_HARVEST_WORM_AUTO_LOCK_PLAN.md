# Nationellt avverkningsarkiv – villkorad automatisk WORM-låsning

**Beslutsdatum:** 2026-11-28  
**Måldatum:** 2026-12-28 (en kalendermånad efter beslutet)  
**Omfattning:** Storage Account `stskogkolldata`, container `skogsstyrelsen-national-harvest`  
**Status:** Villkorad auto-lock är implementerad men fortfarande inaktiv fram till datumgrinden. GitHub Actions OIDC, Azure read-only inventory/policy readback och vänteläget `WAIT` verifierades i körning [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) den 2026-11-28. Ingen policy låstes eller ändrades.

## 1. Beslut

Den befintliga container-level time-based immutability-policyn ska ligga olåst under en månads utvärderingsperiod. Om relevanta förutsättningar är oförändrade vid eller efter 2026-12-28 ska policyn låsas automatiskt.

Detta är ett villkorat beslut om **en enda låsning av den befintliga policyn**. Det är inte ett godkännande att ändra retention, skapa en ny policy, lägga till legal hold, radera objekt, städa containern, ändra RBAC eller ändra Storage Account-/nätverkskonfiguration.

Låsning är irreversibel: en låst policy kan inte tas bort eller kortas. Därför ska automatiken vara fail-closed. Om någon kontroll inte kan genomföras eller ger ett oväntat resultat ska den avbryta utan att låsa.

## 2. Verifierad utgångspunkt 2026-11-28

- Storage Account: `stskogkolldata`, Resource Group `rg-skogskoll-data`, region `swedencentral`.
- Container: `skogsstyrelsen-national-harvest`, privat (`publicAccess=None`).
- Container-level time-based policy: retention 1 dag, `state=Unlocked`.
- Policy ETag vid senaste reader-inventering: `8df4d86f534b96a`.
- Legal hold: inaktiv; lease: `Available`.
- Reader inventory #6 rapporterade exakt 11 syntetiska BlockBlob-objekt.
- Ingen riktig Skogsstyrelsen-data har laddats upp enligt den verifierade inventeringen.
- Writer-identitetens befintliga roll saknar delete och policy-lock-behörighet. Den är inte en policy-administratör.
- Den gemensamma identiteten `skogskoll-github-actions` har bred Storage Account-scope och får inte återanvändas eller ändras.

Se [Azure WORM-bedömningen](NATIONAL_HARVEST_AZURE_WORM_ASSESSMENT.md) och [AI_HANDOVER](AI_HANDOVER.md) för test- och inventeringsevidens.

## 3. Vad "oförändrat" betyder

Automatisk låsning får endast ske om samtliga följande kontroller passerar:

1. Subscription, tenant, Storage Account, Resource Group och container matchar exakt den dokumenterade resursen.
2. Policyn finns fortfarande på samma container-scope, är fortfarande `Unlocked`, har retention exakt 1 dag och har samma policy-ETag `8df4d86f534b96a`.
3. Legal hold är fortsatt inaktiv och containern har ingen oväntad lease eller ändrad publik åtkomst.
4. Blobinventeringen matchar exakt den godkända baslinjen från reader inventory #6: samma 11 blobnamn och samma relevanta egenskaper (storlek, ETag och blobtyp). Nya, saknade eller ändrade objekt innebär avbrott.
5. Inga riktiga källdata eller objekt utanför den dokumenterade syntetiska testmängden finns i containern.
6. Den separata låsidentiteten och dess rolltilldelning motsvarar den i förväg granskade minsta behörigheten.
7. Aktuell tid är 2026-12-28 eller senare.

Om ett enda villkor inte kan bekräftas ska körningen rapportera `SKIPPED`/fel med orsaken och **inte** försöka låsa.

## 4. Identitet och behörighet – blockerande förutsättning

Befintlig writer-identitet ska inte utökas. Den ska inte heller ersättas av den gemensamma Storage Account-scope-identiteten.

En separat låsidentitet behöver utredas med minsta möjliga Azure-behörighet: readback av container/policy och objektinventering samt endast den nödvändiga policy-lock-operationen på exakt container-scope. Microsofts aktuella Storage RBAC-lista anger lock-actionen som `Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies/lock/action`. Azure CLI-kommandot `az storage container immutability-policy lock` kräver `--if-match` med policy-ETag. Det återstår att verifiera att den exakta custom role-definitionen kan kombineras med nödvändiga read-actions och att en container-scope-tilldelning fungerar i denna miljö innan rollen skapas. Se [Microsofts Storage RBAC-actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/storage) och [Azure CLI lock-kommandot](https://learn.microsoft.com/en-us/cli/azure/storage/container/immutability-policy).

**Ingen ny identitet, roll eller rolltilldelning har skapats.** Detta är en Azure-konfigurationsändring och kräver separat uttryckligt godkännande innan den genomförs. Ingen workflow får använda en bred befintlig identitet som genväg.

## 5. Automationsdesign – ännu inte aktiverad

Föreslagen GitHub Actions-lösning:

- Daglig schemalagd kontroll från och med 2026-12-28, med möjlighet till manuell read-only-diagnostik.
- Separat GitHub Environment och OIDC-federation för låsidentiteten.
- Första steget gör endast read-only-kontroller och skriver ut policy-/inventeringsfingeravtryck.
- Ett separat, strikt villkorat låssteg får köras endast efter att alla kontroller i avsnitt 3 passerat.
- Låskommandot ska använda villkorad ETag/If-Match om Azure-API:et stöder det för operationen. Om det inte stöds ska lösningen använda en säker read-then-lock-sekvens med omedelbar ny readback och avbryta vid konkurrerande ändring.
- Efter lyckad låsning ska workflowet läsa tillbaka policyn och verifiera `state=Locked`, oförändrad retention och rätt container.
- Körningen ska inte lista utökade rättigheter, ändra retention, radera eller skriva blobbar, skapa legal hold eller utföra cleanup.
- Schemaläggningen ska fortsätta vara ofarlig efter att policyn redan är låst: då ska den rapportera `ALREADY_LOCKED` och inte göra fler ändringar.

GitHub Actions schemalagda körningar kan försenas. Därför är måldatumet tidigaste tillåtna kördatum, inte en garanti om exakt minut.

## 6. Konsekvenser och kvarstående risker

- Låst container-level WORM gäller hela containern och kan inte tas bort eller kortas.
- Containern måste vara tom innan den kan tas bort.
- Retentionen är en dag från respektive blobbs skapandetid. Policylåsning ger inte automatiskt en ny en-dagsperiod från låsdatum för redan befintliga blobbar.
- En låst policy skyddar mot overwrite och delete under den tillämpliga retentionstiden. Den ersätter inte rättighetsbedömningen för permanent historisk lagring, kommersiell användning eller kundvisning.
- Olåst policy ger overwrite-skydd men inte delete-skydd. Den befintliga writer-rollens delete-denial är RBAC, inte WORM.
- Inga produktionsdata får flyttas till containern som en del av denna låsplan.

## 7. Nästa steg

1. Granska och mergea denna dokumentation.
2. Genomför separat read-only-verifiering av exakt policy, blobinventering och RBAC närmare måldatumet.
3. Föreslå separat, minsta möjliga Azure-låsidentitet/roll och begär uttryckligt godkännande innan Azure-konfiguration ändras.
4. Implementera och testa workflowets samtliga avbrottsgrenar med mockad/syntetisk policydata. Testa inte faktisk låsning i testmiljö med den riktiga policyn.
5. Aktivera den schemalagda låsningen först när identitet, behörighet, villkor och workflow är granskade.

**Ingen automatisk låsning är aktiv genom denna dokumentation. Ingen Azure-konfiguration har ändrats av denna dokumentationsändring.**


## 8. Förberedd fail-closed-automation (2026-11-28)

En implementeringsgren `feat/national-harvest-worm-auto-lock` förbereder följande komponenter:

- `data/national_harvest_worm_lock_baseline.json`: exakt baslinje från reader inventory #6 med policy-ETag och alla 11 blobbar, inklusive namn, storlek, blob-ETag och typ.
- `scripts/national_harvest_worm_lock_guard.py`: fail-closed-villkorskontroll. Den tillåter `READY` först 2026-12-28 eller senare och endast när policy, retention, legal hold, lease, publik åtkomst och hela blobinventeringen matchar baslinjen.
- `tests/test_national_harvest_worm_lock_guard.py`: regressionstester för datumgrind, policy-/ETag-avvikelse, ändrad retention, nya/saknade/ändrade blobbar, legal hold, lease och publik åtkomst.
- `config/azure/skog-national-harvest-worm-locker-role.json`: custom role med endast container-read, immutability-policy-read, policy-lock-action samt blob-read för inventering. Inga write/delete/dataändringsbehörigheter.
- `scripts/bootstrap_national_harvest_worm_locker.sh`: manuell engångsbootstrap för separat Entra-app/service principal, GitHub OIDC federated credential och container-scope role assignment.
- `.github/workflows/national-harvest-worm-auto-lock.yml`: PR-tester, säker avbrytning när OIDC-variabel saknas, daglig schemaläggning och villkorad låsning från tidigast 2026-12-28. Låsningen använder aktuell policy-ETag som `--if-match` och läser tillbaka `Locked` samt oförändrad retention.

**Viktigt:** detta är ännu en öppen utvecklingsgren, inte en aktiv låsning. Azure-identiteten/rolltilldelningen har inte skapats eftersom denna arbetsmiljö saknar direkt Azure-kontrollplansanslutning. Bootstrap-scriptet är förberett för manuell körning i Azure Cloud Shell efter granskning. När det har körts ska dess utskrivna `AZURE_WORM_LOCK_CLIENT_ID` läggas som **repository-level Actions variable** `AZURE_WORM_LOCK_CLIENT_ID` i GitHub. Workflow-jobbet använder samtidigt GitHub Environment `national-harvest-worm-lock`, vilket måste matcha OIDC-federationens subject. Ingen client secret behövs; autentisering sker via OIDC.

Rollen behöver `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read` som DataAction för att kunna lista och jämföra inventeringen. Den kan därmed även läsa blobinnehåll inom den exakta container-scope:n, men den kan inte skriva eller radera blobbar. Policy-låsningen är den enda policyändring den får göra. Detta är den minsta behörighet som den nuvarande lösningen har identifierat för att göra inventering och låsning i samma OIDC-jobb.

**Kvar före aktivering:** granska PR och tester; kör från repo-roten `bash scripts/bootstrap_national_harvest_worm_locker.sh` i Azure Cloud Shell med ett konto som har nödvändiga Entra-appregistreringsrättigheter samt Owner/Role Based Access Administrator för roll/assignment; verifiera federated credential och role assignment read-only; konfigurera repository-level Actions variable `AZURE_WORM_LOCK_CLIENT_ID`; kör workflow manuellt före måldatumet för att verifiera säker `WAIT`-status. Ingen faktisk låsning får testas före måldatumet.

## GitHub Actions-kontroll #23 – OIDC och WAIT verifierade (2026-11-28)

Den manuella körningen [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) från `main` (commit `de52e2cf17b8d78085398d4f3cb7afc7e814971f`) avslutades `success`.

Jobbet `conditional-lock` loggade in med den dedikerade Azure-identiteten via OIDC, satte prenumerationen, läste aktuell blobinventering och container-/policyegenskaper och körde fail-closed-guarden. Guardens faktiska utdata var `status=WAIT`, `ready=false`, med orsak att låsdatumet ännu inte inträffat och tidigaste datum är 2026-12-28.

Låsningssteget och verifieringen efter låsning var `skipped` enligt avsikt. Loggen säger uttryckligen `No Azure policy mutation was performed.`

**Verifierat:** GitHub-to-Azure OIDC, Azure CLI-login, read-only-avläsning och fail-closed-datumgrind.  
**Inte verifierat/inte utfört:** själva lock-operationen och post-lock readback.  
**Status:** policyn kvarstår olåst. Fortsätt låta workflowets dagliga kontroll övervaka att baslinjen och policyförutsättningarna är oförändrade. Låsning före 2026-12-28 är inte tillåten.

