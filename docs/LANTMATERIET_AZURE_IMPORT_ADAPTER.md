# Lantmäteriet – create-only Azure Blob-importadapter

**Status:** Lokal adapter med syntetiska fake-client-tester och ett offline SDK-kontraktstest i CI; inte ansluten till Azure och inte produktionsaktiverad.

## Implementation

- `scripts/lantmateriet_azure_blob_import.py` tar emot en redan validerad lokal leveranskatalog och en injicerad Blob-containerklient. Modulen skapar inte Azure-anslutning eller autentisering.
- Kräver manifeststatus `complete`, `complete=true`, matchande leverans-ID, komplett fillista, storlek och SHA-256 för varje paket.
- Avvisar saknade filer, extra olistade filer, dubletter, osäkra relativa sökvägar och avvikande lokala checksummor innan någon uppladdning.
- Skriver paket med `overwrite=False`. Konflikt (409/412) accepteras som idempotent retry endast om befintlig metadata och nedladdat innehåll matchar förväntad SHA-256 och storlek.
- Manifestet skrivs sist, efter att alla paket skapats eller verifierats. Ett avbrott kan lämna olistade immutable paketobjekt, men ingen manifestpost som felaktigt markerar leveransen komplett.
- Ingen container-listning, container creation, delete eller overwrite-fallback finns i modulen.

## Test

```bash
python -m pip install -r requirements-lantmateriet-azure.txt
python -m unittest tests.test_lantmateriet_azure_blob_import -v
```

Tester använder en lokal fake-container och syntetiska bytes. De täcker create-only, identisk retry, konflikt med befintligt objekt, partial leverans, checksummeavvikelse, extra filer och att manifest skrivs sist. Ett separat offline-kontraktstest importerar den installerade Azure Storage Blob-SDK:n, kontrollerar att adaptern skapar SDK:ns ContentSettings och att BlobClient.upload_blob erbjuder **kwargs för SDK:ns upload-inställningar (SDK v12 exponerar inte alla som explicita signaturparametrar). Testet skriver ut exakt SDK-version. Ingen nätverksanslutning eller Azure-autentisering används.

## Kvar före Azure

1. Låt CI köra adaptertesterna och granska resultatet. Ett tidigare explicit signaturantagande i SDK-kontraktstestet korrigeras i PR #1018.
2. SDK-klass-/signaturkompatibilitet kontrolleras offline i CI. Verifiera därefter faktisk villkorad create-only-uppladdning mot en isolerad Azure-testresurs först efter separat uttryckligt godkännande.
3. Provisionera `lantmateriet-fastighetsdata` separat efter uttryckligt godkännande.
4. Skapa/tilldela custom role på exakt container-scope efter kontroll av resurs-ID.
5. Lägg till separat OIDC-workflow först efter ovanstående; workflow ska fail-closed om containern saknas.

Ingen Azure-resurs, roll, RBAC, OIDC, GitHub secret eller befintlig workflow ändras här.


## Uppdatering 2026-12-06

PR #1018 är mergad. Offline SDK-kontraktstestet verifierar SDK:ns ContentSettings och upload_blob:s **kwargs-stöd; post-merge CI är grön. Detta ersätter tidigare punkt 1 ovan. Faktisk Azure Storage-skrivning och serverbeteende är fortfarande overifierade och kräver separat uttryckligt godkännande för en isolerad testresurs.
