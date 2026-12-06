# Lantmäteriet – create-only Azure Blob-importadapter

**Status:** Lokal adapter med syntetiska tester; inte ansluten till Azure och inte produktionsaktiverad.

## Implementation

- `scripts/lantmateriet_azure_blob_import.py` tar emot en redan validerad lokal leveranskatalog och en injicerad Blob-containerklient. Modulen skapar inte Azure-anslutning eller autentisering.
- Kräver manifeststatus `complete`, `complete=true`, matchande leverans-ID, komplett fillista, storlek och SHA-256 för varje paket.
- Avvisar saknade filer, extra olistade filer, dubletter, osäkra relativa sökvägar och avvikande lokala checksummor innan någon uppladdning.
- Skriver paket med `overwrite=False`. Konflikt (409/412) accepteras som idempotent retry endast om befintlig metadata och nedladdat innehåll matchar förväntad SHA-256 och storlek.
- Manifestet skrivs sist, efter att alla paket skapats eller verifierats. Ett avbrott kan lämna olistade immutable paketobjekt, men ingen manifestpost som felaktigt markerar leveransen komplett.
- Ingen container-listning, container creation, delete eller overwrite-fallback finns i modulen.

## Test

```bash
python -m unittest tests.test_lantmateriet_azure_blob_import -v
```

Tester använder en lokal fake-container och syntetiska bytes. De täcker create-only, identisk retry, konflikt med befintligt objekt, partial leverans, checksummeavvikelse, extra filer och att manifest skrivs sist.

## Kvar före Azure

1. Låt CI köra adaptertesterna och granska resultatet.
2. Verifiera Azure SDK-version och villkorad create-only-uppladdning med den installerade klientversionen.
3. Provisionera `lantmateriet-fastighetsdata` separat efter uttryckligt godkännande.
4. Skapa/tilldela custom role på exakt container-scope efter kontroll av resurs-ID.
5. Lägg till separat OIDC-workflow först efter ovanstående; workflow ska fail-closed om containern saknas.

Ingen Azure-resurs, roll, RBAC, OIDC, GitHub secret eller befintlig workflow ändras här.
