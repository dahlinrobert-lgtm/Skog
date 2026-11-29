# Nationellt avverkningsarkiv – bedömning av Container-level WORM

**Datum:** 2026-11-28  
**Status:** Syntetisk WORM-testkedja verifierad. Senast verifierat genom reader inventory #6: en-dagars containerpolicy är olåst och 11 syntetiska objekt finns i containern. Ingen riktig källdata har laddats upp och policyn har inte låsts. 
**Omfattning:** Endast den dedikerade containern `skogsstyrelsen-national-harvest` i Storage Account `stskogkolldata`. Endast syntetiska testobjekt får användas.

## 1. Rekommendation

Utred och testa **container-level time-based immutability (WORM)** på den redan dedikerade containern `skogsstyrelsen-national-harvest` innan andra skyddsmekanismer övervägs.

Detta är den mest avgränsade lösningen för arkivets create-only-mål:
- Policyn gäller alla blobbar i just containern och kräver inte att en ny policy aktiveras på hela Storage Account.
- Container-level WORM kräver inte att blobversionering aktiveras. Det undviker ett nytt beroende av kontogemensam versioneringskonfiguration.
- Nya snapshots, deltan och manifest kan få unika, deterministiska objektnamn och därefter skyddas mot overwrite.
- Servern upprätthåller skyddet; klientflaggan `--overwrite false` är inte längre den enda spärren mot oavsiktlig overwrite.

Detta utökar den befintliga nationella full-/delta-/checkpoint-arkitekturen och återanvänder separata OIDC writer-/reader-identiteter. Det skapar inte en parallell snapshotmotor.

## 2. Viktig precisering: olåst och låst policy skiljer sig åt

Microsofts dokumentation innehåller en viktig detalj som måste styra testplanen:

- **Olåst policy:** kan användas för kortvarig testning och kan ändras eller tas bort. En aktiv olåst containerpolicy blockerar overwrite, men Microsoft anger uttryckligen att olåsta policies **inte ger skydd mot blob-radering**.
- **Låst policy:** ger det avsedda WORM-skyddet mot både overwrite och delete under retentionperioden. Den kan inte tas bort eller kortas. Retentionperioden kan bara förlängas; för container-scope tillåts högst fem ökningar av den effektiva retentionstiden under policyens livstid.
- När en container har en container-level WORM-policy måste den vara tom innan den kan tas bort. En låst policy kan inte först tas bort för att förenkla återställning eller avveckling.
- En containerpolicy omfattar alla blobbar i containern, inte bara ett särskilt prefix eller en vald testfil.

**Konsekvens för piloten:** en olåst policy kan verifiera server-side overwrite-skydd. Det befintliga writer-kontot nekas redan delete genom RBAC; ett lyckat negativt delete-test med den identiteten bevisar därför RBAC, inte WORM:s delete-skydd. Vi ska inte påstå att en olåst policy skyddar mot radering. Att verifiera WORM:s delete-skydd kräver en låst policy och en identitet som annars har delete-behörighet. Det är en separat, irreversibel beslutspunkt och ingår inte i den första piloten.

## 3. Jämförelse av skydd

| Mekanism | Skyddar mot overwrite | Skyddar mot delete | Avgränsning och konsekvens |
|---|---|---|---|
| Container-level WORM, olåst | Ja, under aktiv policy | Nej, inte genom policyn | Endast aktuell container; policyn kan tas bort eller ändras |
| Container-level WORM, låst | Ja | Ja, under retention | Endast aktuell container; kan inte tas bort/kortas och containern måste tömmas före borttagning |
| Version-level WORM | Skyddar enskilda versioner | Skyddar skyddade versioner | Kräver blobversionering; fler lagrade versioner kan öka kostnaden |
| Blob-/container soft delete | Återställningsskydd är inte samma sak som WORM | Återställning inom retention, med separata begränsningar | Skyddar inte mot alla overwrite-/konto-/administrativa scenarier; container soft delete behövs för återställning av en hel container |
| RBAC utan delete | Nej, inte mot overwrite med nuvarande writer-roll | Ja, för identiteter utan delete-rätt | Behörighetsgräns, inte immutability; nuvarande writer kan fortfarande ha overwrite via `blobs/write` |

Soft delete är ett kompletterande återställningsskydd, inte en ersättning för WORM. Storage Account-scope-inställningar ska inte ändras som del av denna pilot.

## 4. Nuläge som testet ska utgå från

Följande är dokumenterat i projektets aktuella main och tidigare verifiering:

- Storage Account: `stskogkolldata`, region `swedencentral`.
- Dedikerad privat container: `skogsstyrelsen-national-harvest`.
- Separat writer- och reader-OIDC är live-verifierade.
- Writer har genomfört syntetisk upload och readback med matchande SHA-256; delete nekades genom RBAC.
- Reader har kunnat lista containern men nekats upload.
- Writer-rollens `blobs/write` medger overwrite på behörighetsnivå; `--overwrite false` är endast klientbeteende.
- Writer-smoketestets syntetiska objekt finns kvar: `synthetic/writer-oidc-smoke-46175605189.txt`.
- Den gemensamma identiteten `skogskoll-github-actions` har bred Storage Account-scope och ska inte återanvändas eller ändras.
- Storage Account-inventeringen anger att blobversionering och 14 dagars blob-/container-soft-delete redan är aktiverade. Container-level WORM kräver inte att versionering aktiveras; inga kontogemensamma inställningar ska ändras.

Dessa punkter är inte en ny live-inventering av Azure. Aktuell policy, containerinnehåll, nätverksregler och rolltilldelningar ska läsas av på nytt precis före testet.

## 5. Syntetisk testplan – olåst policy

Testet kräver separat uttryckligt godkännande och Azure-behörighet. Det ska köras enbart mot containern ovan och endast med syntetiska data.

### Steg 0 – read-only-förkontroll

1. Bekräfta Storage Account, Resource Group, region och exakt container-ID.
2. Läs aktuell immutability-policy och dess state; bekräfta att ingen policy redan är aktiv eller låst.
3. Lista samtliga blobbar och registrera namn, storlek, metadata, ETag, version/snapshot-information där tillgängligt.
4. Identifiera det befintliga writer-smoketestobjektet och klassificera det som syntetiskt.
5. Bekräfta att inga riktiga Skogsstyrelsen-data finns i containern.
6. Spara före-testets policy- och objektinventering som evidens. Avbryt om innehåll eller policy är oväntat.

### Steg 1 – skapa testkedjan före policyaktivering

Skapa en liten, deterministisk syntetisk kedja med unika namn, exempelvis:
- en full snapshot,
- två deltan som bygger vidare på snapshoten,
- manifest för varje objekt med schema-/objekt-ID, typ, körnings-ID, byte count och SHA-256,
- ett separat kedjemanifest som anger ordning och basreferenser.

Använd tydlig metadata som `test=true` och `dataset=synthetic-national-harvest-worm`. Använd aldrig riktiga källposter, geometrier eller identifierare.

Läs tillbaka samtliga objekt och kontrollera exakta bytes, byte count och SHA-256 innan WORM-policy skapas.

### Steg 2 – skapa olåst containerpolicy

1. Skapa en kort, olåst time-based retention policy på container-scope. Retentionperioden ska väljas och dokumenteras före körningen; den ska vara tillräcklig för att genomföra audit/restore men så kort som Azure tillåter för testets syfte.
2. Lås inte policyn.
3. Vänta minst 35 sekunder efter konfigurationen innan negativa skrivtester. Microsoft anger att en containerpolicy kan ta upp till 35 sekunder att få effekt.
4. Läs tillbaka policytyp, scope, retentionperiod, state och append-inställningar. Avbryt om state inte är olåst eller om scope inte är exakt containern.

### Steg 3 – positiva och negativa identitetstester

Med dedikerad writer:
- skapa ett nytt objekt med unikt namn – ska lyckas,
- läs tillbaka objektet – ska lyckas och SHA-256 ska matcha,
- försök skriva ändrade bytes till exakt samma blobnamn – ska nekas av servern medan WORM-policyn är aktiv,
- försök skapa ett annat objekt med nytt namn – ska lyckas,
- försök radera ett skyddat objekt – förväntas nekas av nuvarande RBAC. Registrera detta som RBAC-resultat, inte som bevis på WORM-delete-skydd.

Med dedikerad reader:
- lista och läsa testobjekten – ska lyckas,
- skapa, skriva över och radera – ska nekas av RBAC.

Testa inte en tillfällig utökning av writer-behörigheten för att försöka bevisa olåst WORM-delete-skydd. Det är uttryckligen inte vad den olåsta policyn garanterar.

### Steg 4 – manifest, audit och återställning

1. Läs tillbaka alla objekt och manifest med reader-identiteten.
2. Kontrollera att manifestens referenser är fullständiga och att inga saknade, extra eller orphan-objekt finns.
3. Verifiera byte count och SHA-256 för varje objekt.
4. Återspela full snapshot och deltan i angiven ordning med den befintliga arkivmodellen.
5. Återställ till en ny, tom testkatalog och jämför återställda filer byte-för-byte med syntetiska original.
6. Kontrollera att återställt kanoniskt tillstånd motsvarar det förväntade tillståndet och att felaktig/partiell kedja avbryts fail-closed.
7. Spara loggar, manifest, kontrollsummor, policyegenskaper och identitets-/RBAC-scope som testresultat.

### Steg 5 – avslut av olåst test

Den olåsta policyn får inte lämnas aktiv av misstag. Efter att evidens säkrats ska dess fortsatta tillstånd beslutas separat. En olåst policy kan tas bort eller ändras, men borttagning får endast ske efter kontroll av policy-ID/ETag, testobjekt och retentionkonsekvenser. Ta inte bort eller skriv över befintliga objekt som del av testets städning.

## 6. Separat beslutspunkt – låst WORM

Låsning ingår **inte** i den första testleveransen.

Före ett eventuellt låsningsbeslut måste följande vara uttryckligen godkänt:
- vald retentionperiod och varför den motsvarar bevarandekravet,
- att policy inte kan tas bort eller kortas,
- att containern inte kan tas bort förrän alla blobbar är raderingsbara och containern är tom,
- hur återställning, incidenthantering, felaktigt publicerade objekt och avveckling ska fungera,
- hur framtida manifest, snapshots, deltan och checkpoints får unika namn,
- vem som får förlänga retention och hur de högst fem tillåtna ökningarna ska hanteras,
- om ett separat disposable testkonto/container behövs för ett negativt delete-test med en identitet som har delete-rätt.

En låst policy ska inte användas som ett experimentellt sätt att upptäcka retentionperioden. Den är ett bestående driftbeslut.

## 7. Kostnad och driftpåverkan

- Microsoft anger ingen separat kapacitetsavgift för immutable storage; lagrade bytes debiteras enligt vanlig Blob Storage-prissättning.
- Transaktioner för policyändringar, upload, readback, listning och audit debiteras enligt respektive operationstyp.
- Container-level WORM kräver inte att versionering aktiveras. Version-level WORM gör det och kan öka kostnaden genom att flera versioner lagras.
- Soft-deleted blobbar/containrar och kvarhållna versioner fortsätter att påverka lagrad datavolym enligt respektive pris-/retentionsmodell.
- Den syntetiska kedjan ska hållas liten. Ingen kostnadsuppskattning i kronor görs innan faktisk region, redundans, volym, transaktionsmönster och retention har räknats.

## 8. Beslut och skyddsräcken

| Fråga | Beslut i denna leverans |
|---|---|
| Förstahandsalternativ | Utred container-level time-based WORM på befintlig dedikerad container |
| Första testpolicy | Olåst, kort retention, endast syntetiska objekt |
| Låsning | Inte godkänd och inte del av testet |
| Riktiga Skogsstyrelsen-data | Får inte laddas upp |
| Git-publicering och historik | Oförändrade |
| Produktionsinsamling | Oförändrad |
| Gemensam Azure-identitet/RBAC | Får inte återanvändas eller ändras |
| Storage Account-konfiguration | Inga ändringar |
| Kommersiell användning/kundvisning | Separata rättighetsgrindar; påverkas inte av WORM |

## 9. Microsoft-dokumentation

- [Immutable Storage for Blob Data Overview](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview)
- [Container-level WORM policies](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-container-level-worm-policies)
- [Configure immutability policies for containers](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-policy-configure-container-scope)
- [Version-level WORM policies](https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-version-level-worm-policies)
- [Blob soft delete](https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview)
- [Container soft delete](https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview)

---

**Dokumentationsstatus:** Bedömning och testplan dokumenterade. Ingen Azure-policy har skapats, ändrats eller låsts. Inga riktiga Skogsstyrelsen-data har laddats upp.


## 10. Genomförd aktivering – olåst en-dagars container-WORM (2026-11-28)

Efter uttryckligt godkännande och ny read-only-förkontroll skapades policyn för stskogkolldata/skogsstyrelsen-national-harvest med Azure CLI. Skapanderesultat och separat read-back bekräftar immutabilityPeriodSinceCreationInDays=1, state=Unlocked och append-write-inställningar null. Policy ETag: 8df4d86f534b96a.

Policyn gäller hela containern, även de sex befintliga syntetiska objekten. Inga riktiga källdata har laddats upp. Inga blobbar har raderats, policyn har inte låsts och inga konto-/RBAC-/nätverks-/produktionsinställningar har ändrats. Olåst container-WORM skyddar mot overwrite men ger inte delete-skydd.

**Återstår:** köra ett syntetiskt negativt overwrite-test som kräver felkoden BlobImmutableDueToPolicy och verifierar att originalbytes är oförändrade, därefter reader-baserad manifest-/SHA-256-/restore-audit. Policyn ska inte låsas eller tas bort utan separat beslut.


## 11. Server-side overwrite-skydd och restore verifierade – test #3 (2026-11-28)

GitHub Actions [National harvest archive Azure synthetic WORM chain test #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46182519266) avslutades `completed/success`.

Azure nekade försöket att skriva ändrade bytes till samma `latest.json.gz`-blob med felkoden `BlobImmutableDueToPolicy`. Därefter lästes originalet tillbaka och jämfördes byte-för-byte utan avvikelse. Detta är direkt evidens för server-side overwrite-skydd, inte endast klientens create-only-beteende eller RBAC.

Efterföljande restore/audit passerade:
- manifest byte-för-byte identiskt,
- `status=ok`,
- `objects_verified=4`,
- en full snapshot och två deltas,
- inga auditfel,
- hela syntetiska kedjan återställd byte-för-byte.

Testet använde endast syntetiska objekt under `synthetic/worm-chain-46182519266/`. Inga riktiga källdata användes eller laddades upp. Inga blobbar raderades och policyn är fortsatt olåst. Olåst container-level WORM ger inte delete-skydd.

**Återstår:** separat read-only reader-inventering efter run #3 samt ett separat beslut om policyhantering efter avslutat test. Låsning, borttagning av policyn och cleanup är inte godkända genom denna verifiering.


## 12. Oberoende reader-inventering efter WORM-test #3 (2026-11-28)

GitHub Actions [National harvest archive Azure reader read-only inventory #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46183045642) avslutades `completed/success`.

Reader-identiteten listade exakt 11 BlockBlob-objekt: sex tidigare objekt och fem nya under `synthetic/worm-chain-46182519266/`. Inga ytterligare blobbar redovisades.

Reader läste också containerstatus via ARM: immutability policy finns, retention en dag, `state=Unlocked`, legal hold inaktiv (`hasLegalHold=false`, tomma tags), lease `Available`, public access `None`; policy ETag `8df4d86f534b96a`.

**Samlad teknisk verifiering:** syntetisk writer-upload, Azure server-side overwrite denial (`BlobImmutableDueToPolicy`), oförändrade originalbytes, manifest byte-för-byte, fyra payload-objekt med SHA-256, en full snapshot + två deltas, restore/audit `status=ok` och separat reader-inventering av samtliga objekt/policystatus är godkända.

**Begränsningar och återstående beslut:** olåst container-WORM ger inte delete-skydd. Ingen riktig källdata har laddats upp. Policyn är fortfarande olåst och aktiv. Beslut krävs separat om den ska lämnas aktiv eller tas bort; varken låsning, borttagning eller cleanup ingår i denna verifiering. Permanent historisk lagring, kommersiell användning och kundvisning kräver separat rättighetsbedömning.


## 13. Villkorad automatisk låsning efter utvärderingsmånad (2026-11-28)

PR [#764](https://github.com/dahlinrobert-lgtm/Skog/pull/764) dokumenterar beslutet att behålla den olåsta en-dagars policyn under en månad och låsa den tidigast 2026-12-28 endast om policy och samtliga 11 objekt i reader inventory #6 är oförändrade. Policyn är fortsatt olåst; ingen automatisk låsning är aktiv.

En separat implementering förbereds i `feat/national-harvest-worm-auto-lock`. Den använder en fryst inventeringsbaslinje, fail-closed-kontroller, en separat container-scope-identitet och ETag-villkorad låsning. Den nya rollen har ingen blob write/delete, ingen policy create/update/delete/extend och ingen legal-hold-behörighet. Den behöver endast blob-read för inventering, container-/policy-read och policy lock-action.

Azure-identiteten och rolltilldelningen har ännu inte skapats; det kräver manuell körning av det granskade bootstrap-scriptet i Azure Cloud Shell eftersom arbetsmiljön saknar direkt Azure-kontrollplansanslutning. Inga Azure-resurser eller inställningar har ändrats av denna implementering.

## 2026-11-28 – GitHub Actions WORM-locker OIDC verifierad

Workflow [National harvest conditional Azure WORM auto-lock #23](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46185064396) lyckades logga in med den dedikerade locker-identiteten via GitHub Actions OIDC. Azure CLI bekräftade lyckad OIDC-inloggning och korrekt vald prenumeration. Jobbet läste containerinventeringen och immutability-policy och den fail-closed-baserade Python-guarden returnerade `WAIT` eftersom tidigaste låsdatum är 2026-12-28. Låsningssteg och post-lock-verifiering kördes inte; loggen bekräftar att ingen Azure-policyändring utfördes.

Detta kompletterar tidigare verifiering av federerad credential och container-scope rolltilldelning med en faktisk lyckad GitHub Actions-autentisering och read-only-kontroll. Det bevisar inte ännu att lock-action och efterföljande readback fungerar. Policyn är fortsatt `Unlocked`; behåll den så fram till datumgrinden och lås endast om samtliga villkor i planen fortfarande är uppfyllda. Ingen riktig källdata har laddats upp och kommersiella rättigheter/kundvisning påverkas inte.



## 14. Guardens datumgrind – kontrollgap identifierat (2026-11-29)

Kodgranskning efter den lyckade OIDC-körningen #23 visade att `evaluate()` i `scripts/national_harvest_worm_lock_guard.py` returnerade `WAIT` om datumet var före 2026-12-28 innan den jämförde policy-ETag, retention, legal hold, lease, publik åtkomst och blobinventering mot den frysta baslinjen. Workflow #23 genomförde Azure read-only-anropen, men guardens resultat bevisar därför inte att dessa värden matchade baslinjen. Den dagliga schemaläggningen skulle annars rapportera WAIT utan att upptäcka drift före måldatumet.

PR [#786](https://github.com/dahlinrobert-lgtm/Skog/pull/786) flyttar datumgrinden efter samtliga read-only-baslinjekontroller. Oförändrad baslinje ska fortsatt ge WAIT före måldatumet; varje avvikelse ska ge BLOCKED. Låssteget förblir villkorat av READY och får inte köras före 2026-12-28. Inga Azure-inställningar eller blobbar ändras av kodfixen.


## 15. Datumgrindsfix mergad – 2026-11-29

PR [#786](https://github.com/dahlinrobert-lgtm/Skog/pull/786) mergades till main i commit `80d3837c62a61b54ea7d74e195dc4d88fc27da41`. Datumgrinden ligger nu efter kontrollerna av policy, ETag, retention, legal hold, lease, public access och exakt blobinventering. Regressionstesterna verifierar att oförändrad baslinje före 2026-12-28 ger WAIT och att policy-/blobdrift ger BLOCKED. PR-körningen passerade 18 guardtester och 461 tester totalt. Post-merge build, test, customer UI och deploy passerade. Ingen Azure-policy eller blob ändrades. Nästa livekontroll är en manuell workflow-dispatch från main; den ska ge WAIT om baslinjen fortfarande är oförändrad. Faktisk låsning är fortsatt förbjuden före 2026-12-28.


## 16. Liveverifiering av korrigerad WORM-guard – workflow #27 (2026-11-29)

Manuell [workflow #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46255318264) från main commit `b2fe4bcdc784218d96ac10796fc68b1892202f6a` avslutades `completed/success`.

Dedikerad OIDC-login och subscription selection lyckades. Azure-steget för policy och blobinventering lyckades. Den korrigerade guarden kontrollerade baslinjen och returnerade `WAIT` eftersom den var oförändrad och låsdatumet 2026-12-28 ännu inte inträffat. Låsningssteget och post-lock-readback var `skipped`; loggen bekräftar `No Azure policy mutation was performed.`

Detta är live-evidens för att datumgrinden nu ligger efter baslinjevalideringen och att oförändrad baslinje hanteras säkert. Det bevisar inte att lock-action eller post-lock-readback fungerar, eftersom de inte kördes. Policyn är inte låst genom denna körning. Ingen rättighetsstatus, kundvisning eller historisk arkivering ändrades.
