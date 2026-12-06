# Lantmäteriet – create-only Azure Blob-importadapter

**Status:** Lokal adapter med syntetiska fake-client-tester och ett offline SDK-kontraktstest i CI; inte ansluten till Azure och inte produktionsaktiverad.

## Implementation

- `scripts/lantmateriet_azure_blob_import.py` tar emot en redan validerad lokal leveranskatalog och en injicerad Blob-containerklient. Modulen skapar inte Azure-anslutning eller autentisering.
- Kräver manifeststatus `complete`, `complete=true`, matchande leverans-ID, komplett fillista, storlek och SHA-256 för varje paket.
- Avvisar saknade filer, extra olistade filer, dubletter, osäkra relativa sökvägar och avvikande lokala checksummor innan någon uppladdning.
- Skriver paket med `overwrite=False`. Konflikt (409/412) accepteras som idempotent retry endast om befintlig metadata och nedladdat innehåll matchar förväntad SHA-256 och storlek.
- Manifestet skrivs sist, efter att alla paket skapats eller verifierats. Ett avbrott kan lämna olistade immutable paketobjekt, men ingen manifestpost som felaktigt markerar leveransen komplett.
- Ingen container-listning, blob-listning, container creation, delete eller overwrite-fallback finns i modulen. Azure-RBAC-rollen måste dessutom ha en ABAC-condition som nekar `Blob.List`, eftersom DataAction `blobs/read` annars omfattar listning trots att adaptern själv aldrig anropar den.

## Test

```bash
python -m pip install -r requirements-lantmateriet-azure.txt
python -m unittest tests.test_lantmateriet_azure_blob_import -v
```

Tester använder en lokal fake-container och syntetiska bytes. De täcker create-only, identisk retry, konflikt med befintligt objekt, partial leverans, checksummeavvikelse, extra filer och att manifest skrivs sist. Ett separat offline-kontraktstest importerar den installerade Azure Storage Blob-SDK:n, kontrollerar att adaptern skapar SDK:ns ContentSettings och att BlobClient.upload_blob erbjuder **kwargs för SDK:ns upload-inställningar (SDK v12 exponerar inte alla som explicita signaturparametrar). Testet skriver ut exakt SDK-version. Ingen nätverksanslutning eller Azure-autentisering används.

## Kvar före första Azure-testupload

1. **CI:** PR #1018 verifierade offline SDK-kontraktet. Den nya readback-regressionen och dess tester körs i den aktuella PR:n.
2. **Container:** `lantmateriet-fastighetsdata` är skapad och portalverifierad som privat och tom 2026-12-06. Den tidigare inventeringen med nio containrar är en äldre ögonblicksbild; se kompletteringen i `LANTMATERIET_AZURE_CONTAINER_INVENTORY_2026-12-06.md`.
3. **Identitet:** appregistrering/service principal `skogskoll-lantmateriet` och federerad credential `lantmateriet-main` är skapade. Client ID `785588a0-e338-4040-a18f-3631fd2be2ba`, service principal Object ID `ef30cf06-9d72-49f9-b3f1-256882a442ba`.
4. **RBAC:** custom role-specifikationen finns, men den är inte skapad/tilldelad. Container-IAM-inventeringen visar ännu ingen tilldelning till den nya service principalen. Kontrollera även ärvda behörigheter och exakt scope.
5. **ABAC-condition:** `blobs/read` ger även `Blob.List`. Tilldelningen måste använda condition version `2.0` som nekar `Blob.List` men tillåter namngivna blob-read-anrop. Kontrollera att inga ärvda tilldelningar kringgår detta.
6. **Workflow:** inget separat Lantmäteriet Azure OIDC-importworkflow finns ännu. Det ska vara manuellt utlöst, använda endast den separata identiteten, fail-closed om containern saknas och aldrig skapa/radera containern eller skriva över blobbar.
7. **Azure-test:** efter RBAC-tilldelning krävs positivt test på målcontainern och negativa tester mot annan container. Testa först ett syntetiskt ZIP-objekt, verifiera serverns create-only-beteende och readback SHA-256, och radera inte testobjektet genom pipeline. Faktisk Azure-upload har inte godkänts eller genomförts i denna ändring.

Ingen Azure-data har laddats upp genom adaptern. Ingen befintlig identitet eller rolltilldelning har ändrats. Readback behöver blob-read men inte Blob.List; ABAC-conditionen ovan är därför en förutsättning för att uppfylla avsedd minsta behörighet.


## Uppdatering 2026-12-06

PR #1018 är mergad. Offline SDK-kontraktstestet verifierar SDK:ns ContentSettings och upload_blob:s **kwargs-stöd; post-merge CI är grön. Detta ersätter tidigare punkt 1 ovan. Faktisk Azure Storage-skrivning och serverbeteende är fortfarande overifierade och kräver separat uttryckligt godkännande för en isolerad testresurs.


## Uppdatering 2026-12-06 – verifiera varje nyskrivet blobobjekt

Importadaptern verifierar nu även varje objekt som just har skapats i Azure innan den rapporterar uppladdningen som lyckad. Efter en create-only-upload hämtas blobegenskaper och objektinnehåll tillbaka; metadatafältet SHA-256 och byteantal samt den nedladdade strömmen jämförs mot den lokala källfilen. Samma readback-kontroll görs för leveransmanifestet efter att det skapats. Om readback misslyckas avbryts publiceringen; ett eventuellt redan skapat paketobjekt lämnas utan manifest och kan hanteras idempotent vid en senare körning.

Syntetiskt test täcker att den nya upload-vägen har rätt innehåll och kontrollmetadata. Detta är fortfarande endast fake-client-testning plus offline SDK-kontraktstest. Ingen verklig Azure Storage-upload eller server-side condition har verifierats. Readback kräver blob read-behörighet, vilket ingår i den föreslagna custom-rollen.

**Aktuell pilotgräns:** ingen produktionsworkflow eller Azure-anslutning läggs till i denna ändring. OIDC-autentisering, custom role-tilldelning och positivt/negativt test av container-scope måste vara klara innan en Azure-testupload. Ingen befintlig originalblob skrivs över eller raderas.
