# Sentinel STAC – känd positiv Item Search-kontroll

## Syfte

Denna separata metadata-only-kontroll testar om nya CDSE STAC-katalogens Item Search kan returnera ett känt Sentinel-2 L2A-item. Den bygger inte på att ett geografiskt/datum-baserat urval förväntas ge träff; den använder ett item-ID som redan finns i repositoryts `data/scene_index.json`.

## Metod

- Välj första indexerade item med collection `sentinel-2-l2a` och ett giltigt `acquired_at`.
- Skicka en STAC Item Search med exakt collection, exakt `ids` och `limit=1`.
- Skicka semantiskt motsvarande fråga via katalogens annonserade GET respektive POST.
- Kontrollera i minnet att returnerad FeatureCollection innehåller exakt det kända item-ID:t.
- Rapportera endast collection, acquisition date, transportmått, feature-antal och booleskt resultat. Item-ID, råa URL-parametrar och råa request-/response bodies sparas inte.

## Tolkning

- Båda metoderna returnerar känt item: positiv kontroll godkänd; transport och ID-filter fungerar för detta item.
- Endast en metod returnerar känt item: metodspecifik skillnad; ingen fallback införs automatiskt.
- Giltig FeatureCollection men ingen exakt item-match: positiv kontroll ej bekräftad. Detta kan bero på indexets proveniens/ålder, katalogens indexering eller querytolkning och kräver fortsatt avgränsning.
- HTML, HTTP-fel eller transportfel: sökvägsproblemet kvarstår; rapportera endast sanerad felklassificering.

Detta test bevisar inte geografisk täckning i Sverige, komplett kataloginventering, pagination eller pixel-/assetåtkomst.

## Säkerhetsgräns

- Endast katalog-/collection-preflight och två Item Search-anrop.
- `limit=1`; ingen pagination eller redirect följs.
- Inga asset-, raster-, quicklook- eller pixelanrop.
- Item-ID och payloads används endast i minnet.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.
- Fail-closed och befintligt produktionsflöde lämnas oförändrade.

## Körning

Manuellt workflow: `.github/workflows/sentinel-stac-known-item-positive-control.yml`, på `main`, med `confirm_metadata_only=true`. Granska artifact innan ytterligare tekniska slutsatser.
