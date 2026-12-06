# Lantmäteriet – read-only STAC-discovery

**Status:** Första generiska discoveryadapter och syntetiska tester i PR. Inte körd mot autentiserad produktionskatalog.

## Syfte

Läsa STAC-katalogens exakta collection och samtliga item-sidor, så att en fullständig metadata-inventering kan byggas innan kommunpaket hämtas.

## Implementation

- `scripts/lantmateriet_stac_discovery.py` tar emot en injicerad `request_json(url)`-funktion. Autentisering och HTTP-session hanteras utanför modulen; inga credentials lagras eller skrivs ut.
- Matchar exakt en collection med uttryckligen angiven titel. Tvetydiga eller saknade matchningar stoppar körningen.
- Följer alla `rel=next`-länkar för collections och items. Pagination-loop, för många sidor, felaktig payload eller länk till annan origin stoppar körningen.
- Avvisar tom itemlista, dubbla item-ID:n, fel collection-ID samt saknade properties/assets/hrefs.
- Returnerar item-ID, collection-ID, `properties.updated` och assetmetadata (href, MIME-typ, titel, roller, storlek och checksumma där de finns).

## Avgränsningar

- Ingen kommunkod härleds från item-ID eller filnamn.
- Ingen asset väljs automatiskt som ZIP. Alla assets bevaras som kandidater.
- Inga asset-URL:er öppnas eller laddas ned.
- `updated` är källmetadata, inte juridiskt giltighetsdatum.
- En komplett paginationkedja visar endast att alla nåbara sidor lästs; den bevisar inte att källan själv exponerar rätt eller fullständig kommunmängd.
- Ingen befintlig kommunversion ändras och ingen saknad item tolkas som borttagen kommun.

## Nästa verifieringssteg

1. Kör adaptern mot autentiserad 2026.12-katalog med behörig klient efter att dess HTTP-/tokenflöde verifierats separat.
2. Dokumentera exakt collection-ID, item-ID-format, kommunnyckel, asset-key, MIME-typ, filstorlek och eventuell checksummeegenskap.
3. Jämför katalogens kommunmängd med den verifierade 290-kodsbaslinjen. Skillnad ska bli avvikelse för granskning, inte automatisk borttagning.
4. Först därefter bygg kommunvis ZIP-download med storlek/hash/CRC och befintlig GeoPackage-validator.

Ingen Azure-write, containerprovisionering, RBAC/OIDC, schemaläggning eller kundvisning ingår.


## Verifiering efter merge – 2026-12-06

PR #1019 är mergad i main (merge commit `fd070f5262833afc5022df40dcfdf539cdf6bbd5`). Post-merge Lantmäteriet GeoPackage validation #75 passerade med 78 tester totalt, inklusive samtliga åtta STAC-discoverytester. Snapshot storage #828 och Customer UI #1030 passerade också.

Adaptern är fortfarande endast verifierad med syntetiska STAC-svar. Den är inte körd mot autentiserad Fastighetsindelning Nedladdning 2026.12. Tidigare dokumenterad HTTP Basic-auth gäller andra Lantmäteriet-produkter och ska inte utan verifiering antas gälla för denna produkt.
