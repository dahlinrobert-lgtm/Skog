# Nationellt avverkningsarkiv – villkorad automatisk WORM-låsning

**Beslutsdatum:** 2026-11-28  
**Måldatum:** 2026-12-28 (en kalendermånad efter beslutet)  
**Omfattning:** Storage Account `stskogkolldata`, container `skogsstyrelsen-national-harvest`  
**Status:** Villkorad auto-lock-workflow är mergad till `main` och har en fungerande dedikerad OIDC-identitet. Körning [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) den 2026-11-28 bekräftade OIDC-login, Azure CLI-prenumeration och lyckade read-only-anrop för blobinventering samt container-/policyegenskaper, men guarden returnerade `WAIT` innan baslinjen jämfördes. PR [#786](https://github.com/dahlinrobert-lgtm/Skog/pull/786) är nu mergad i commit 80d3837c62a61b54ea7d74e195dc4d88fc27da41 och flyttar datumgrinden efter alla policy-/inventeringskontroller. PR-körningen verifierade 18 guardtester och 461 tester totalt; post-merge build, full testsvit, customer UI och deploy har passerat. En read-only workflow-dispatch från main återstår för att verifiera live-`WAIT` på aktuell Azure-baslinje. Ingen policy har låsts eller ändrats.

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

## 4. Identitet och behörighet – OIDC verifierad, lock-action ej live-testad

Befintlig writer-identitet ska inte utökas. Den ska inte heller ersättas av den gemensamma Storage Account-scope-identiteten.

En separat låsidentitet är konfigurerad och användes i workflow #23. Loggen visar OIDC-login, vald prenumeration, lyckad blob-listning och lyckad läsning av container-/policyegenskaper. Detta bekräftar att federationen och nödvändig läsbehörighet fungerar. Själva policy-lock-actionen har ännu inte körts och dess behörighet är därför inte liveverifierad genom en lock-operation. En separat read-only-granskning av Entra-appens federerade credential och container-scope role assignment återstår. Azure CLI-kommandot `az storage container immutability-policy lock` ska fortsatt använda `--if-match` med aktuell policy-ETag. Se [Microsofts Storage RBAC-actions](https://learn.microsoft.com/en-us/azure/role-based-access-control/permissions/storage) och [Azure CLI lock-kommandot](https://learn.microsoft.com/en-us/cli/azure/storage/container/immutability-policy).

**Verifierad konfiguration:** workflow #23 använde en dedikerad client ID (`071b823e-18a8-442b-9d53-493d4c150817`) via OIDC-subject för environment `national-harvest-worm-lock`. Azure CLI-login, subscription selection, blob-listning och läsning av container-/policyegenskaper lyckades. Detta visar att den separata identiteten/federationen och nödvändig läsbehörighet är konfigurerade. Loggen är inte en fullständig separat export av Entra-appens rolltilldelning; sådan inventering kan fortfarande göras read-only. Den gemensamma identiteten får inte användas.

## 5. Automationsdesign – workflow aktiv, låsning villkorad

Föreslagen GitHub Actions-lösning:

- Daglig schemalagd kontroll är konfigurerad i main (cron 10:17 UTC), med möjlighet till manuell read-only-diagnostik. Före datumgrinden ska den endast verifiera och rapportera baslinjen; faktisk låsning får ske tidigast 2026-12-28.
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

1. **Genomfört 2026-11-29:** manuell read-only-kontroll [workflow #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46255318264) från main. OIDC-login, policy-/blobinventering och guard lyckades. Baslinjen var oförändrad och guarden returnerade `WAIT`. Låsning och post-lock-verifiering hoppades över.
2. Fortsätt med daglig baslinjekontroll och granska varje `BLOCKED`- eller körningsfel; en lyckad `WAIT` är inte en låsning.
3. Närmare 2026-12-28: gör en ny read-only Azure-inventering av policy, alla 11 blobbar, identitet och container-scope role assignment.
4. Lås endast tidigast 2026-12-28 och endast genom den ETag-villkorade workflowen om samtliga villkor fortfarande passerar. Ingen manuell genväg eller bred identitet.

**Ingen policy-låsning har utförts.** Workflow #27 bekräftade status `WAIT` och loggen säger uttryckligen att ingen Azure policy mutation utfördes. Policyn är fortsatt olåst enligt denna körning. Ingen Azure-konfiguration ändrades av verifieringen.


## 8. Implementerad fail-closed-automation (2026-11-28)

PR [#765](https://github.com/dahlinrobert-lgtm/Skog/pull/765) mergade den 2026-11-28 den villkorade auto-lock-implementeringen till `main`. Följande komponenter finns nu i main:

- `data/national_harvest_worm_lock_baseline.json`: exakt baslinje från reader inventory #6 med policy-ETag och alla 11 blobbar, inklusive namn, storlek, blob-ETag och typ.
- `scripts/national_harvest_worm_lock_guard.py`: fail-closed-villkorskontroll. Den tillåter `READY` först 2026-12-28 eller senare och endast när policy, retention, legal hold, lease, publik åtkomst och hela blobinventeringen matchar baslinjen.
- `tests/test_national_harvest_worm_lock_guard.py`: regressionstester för datumgrind, policy-/ETag-avvikelse, ändrad retention, nya/saknade/ändrade blobbar, legal hold, lease och publik åtkomst.
- `config/azure/skog-national-harvest-worm-locker-role.json`: custom role med endast container-read, immutability-policy-read, policy-lock-action samt blob-read för inventering. Inga write/delete/dataändringsbehörigheter.
- `scripts/bootstrap_national_harvest_worm_locker.sh`: manuell engångsbootstrap för separat Entra-app/service principal, GitHub OIDC federated credential och container-scope role assignment.
- `.github/workflows/national-harvest-worm-auto-lock.yml`: PR-tester, säker avbrytning när OIDC-variabel saknas, daglig schemaläggning och villkorad låsning från tidigast 2026-12-28. Låsningen använder aktuell policy-ETag som `--if-match` och läser tillbaka `Locked` samt oförändrad retention.

**Viktigt:** workflowen är aktiv i main och den dedikerade identiteten är live-verifierad i körning #23. GitHub Actions använder repository variable `AZURE_WORM_LOCK_CLIENT_ID` och environment `national-harvest-worm-lock`. Azure-login och read-only-inventering lyckades. Ingen client secret används; autentisering sker via OIDC. Låsning är fortsatt spärrad före 2026-12-28.

Rollen behöver `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read` som DataAction för att kunna lista och jämföra inventeringen. Den kan därmed även läsa blobinnehåll inom den exakta container-scope:n, men den kan inte skriva eller radera blobbar. Policy-låsningen är den enda policyändring den får göra. Detta är den minsta behörighet som den nuvarande lösningen har identifierat för att göra inventering och låsning i samma OIDC-jobb.

**Kvar före eventuell låsning:** verifiera den dagliga baslinjekontrollen efter guard-fixen; gör read-only-granskning av den befintliga identitetens federated credential och container-scope role assignment; bekräfta policy-ETag och samtliga 11 blobbar på nytt närmare måldatumet. Ingen faktisk låsning får testas före 2026-12-28.

## GitHub Actions-kontroll #23 – OIDC och WAIT verifierade (2026-11-28)

Den manuella körningen [#23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) från `main` (commit `de52e2cf17b8d78085398d4f3cb7afc7e814971f`) avslutades `success`.

Jobbet `conditional-lock` loggade in med den dedikerade Azure-identiteten via OIDC, satte prenumerationen, läste aktuell blobinventering och container-/policyegenskaper och körde fail-closed-guarden. Guardens faktiska utdata var `status=WAIT`, `ready=false`, med orsak att låsdatumet ännu inte inträffat och tidigaste datum är 2026-12-28.

Låsningssteget och verifieringen efter låsning var `skipped` enligt avsikt. Loggen säger uttryckligen `No Azure policy mutation was performed.`

**Verifierat:** GitHub-to-Azure OIDC, Azure CLI-login, read-only-avläsning och fail-closed-datumgrind.  
**Inte verifierat/inte utfört:** själva lock-operationen och post-lock readback.  
**Status:** policyn kvarstår olåst. Fortsätt låta workflowets dagliga kontroll övervaka att baslinjen och policyförutsättningarna är oförändrade. Låsning före 2026-12-28 är inte tillåten.



## 9. Liveverifiering #27 efter datumgrindsfixen – 2026-11-29

Manuell [National harvest conditional Azure WORM auto-lock #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46255318264) kördes från main commit `b2fe4bcdc784218d96ac10796fc68b1892202f6a` och avslutades `completed/success`.

Verifierade steg i `conditional-lock`:
- Dedikerad Azure OIDC-login: success.
- Subscription selection: success.
- Read policy and inventory immediately before lock decision: success.
- Guarden returnerade `status=WAIT`, `ready=false`.
- Skälet var exakt: `Baseline is unchanged; lock date has not arrived; earliest allowed date is 2026-12-28.`
- Låsningssteget och verifiering efter låsning: `skipped`.
- Safe-skip-steget: success och loggen bekräftar `No Azure policy mutation was performed.`

Workflowens övriga jobb `identity-not-configured` och `guard-tests` var `skipped`, eftersom körningen var en manuell dispatch med konfigurerad identitet; PR-körningen hade redan verifierat guardens tester. Detta är en framgångsrik livekontroll av OIDC, Azure read-only-avläsning och den korrigerade datumgrinden, inte en verifiering av själva lock-actionen.

**Slutsats:** datumgrindsfixen fungerar live på den aktuella oförändrade Azure-baslinjen. Policyn låstes inte. Ingen retention, blob, roll, identitet eller Storage Account-inställning ändrades. Låsning är fortfarande spärrad före 2026-12-28 och ska bara ske via den ETag-villkorade workflowen om en ny full kontroll då passerar.
