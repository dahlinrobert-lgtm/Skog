# Sentinel STAC – minimalfråga och requeststorlek

## Syfte

Den här diagnostiken isolerar om Item Search-felet på den nya CDSE-katalogen påverkas av query-innehåll eller requeststorlek. Den körs separat från produktionsinventeringen och ändrar inte befintlig transportstrategi.

## Försöksordning

1. En minimal fråga med endast collection, datumintervall och `limit=1`, utan `intersects`. GET och POST provas separat.
2. Samma datum-/collection-fråga med händelsegeometrin förenklad i EPSG:6933 med toleranserna 100, 500 och 2 000 meter. GET och POST provas separat.
3. För varje försök rapporteras endast metod, steg, geometrins koordinatantal, kodad URL-längd, JSON-bodyns byteantal och sanerat svar/fel.

En enda representativ händelse används (sample index 6), eftersom den tidigare ingick i både den nya endpointens felande prov och den äldre endpointens fungerande POST-kontroll. `limit=1` håller svaren små. Diagnostiken följer inte pagination.

## Tolkning

- Om minimalfrågan fungerar men geometri-frågorna misslyckas pekar det mot query-/geometrihantering eller requeststorlek.
- Om POST fungerar men GET misslyckas på samma steg pekar det mot metod-/URL-transportskillnad.
- Om båda metoderna misslyckas redan utan geometri är stor geometri inte nödvändig för att återskapa felet.
- Om förenkling ändrar utfallet är det evidens för en storleks-/komplexitetskoppling, men inte i sig bevis för en specifik gateway- eller backendorsak.
- `status=complete` betyder att alla åtta försök registrerades, inte att sökningarna lyckades.

## Säkerhetsgräns

- Endast katalog-/collection-preflight och åtta begränsade Item Search-anrop.
- Endast Sentinel-2 L2A metadata, `limit=1`; ingen pagination.
- Inga asset-, raster-, quicklook- eller pixelanrop.
- Inga redirects följs.
- Geometrier och request-/response bodies används endast i minnet. Rapporten innehåller inte råa bodies, URL-parametervärden, koordinater, event-ID:n eller assetlänkar.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.
- Resultatet ger inte tillstånd att byta endpoint eller ändra produktionsflödet. Fail-closed kvarstår.

## Status

Implementationen och offline-regressionstesterna ligger på en separat PR-branch. Livekörningen är avsiktligt manuell och kräver `confirm_metadata_only=true` i GitHub Actions efter merge. Resultat och nästa steg dokumenteras efter granskning av artifacten.
