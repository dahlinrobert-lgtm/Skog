# Sentinel STAC – geografisk GET/POST-paritetskontroll

## Syfte

Isolera den tidigare geografiska POST-anomalin efter att den separata ID-baserade positiva kontrollen visat att både GET och POST kan returnera ett känt item. Kontrollen ändrar inte produktionsflödet och inför ingen fallback.

## Försöksdesign

Workflowet gör först katalog-/collection-preflight och väljer ett känt Sentinel-2 L2A-item från data/scene_index.json.

1. Ett exakt ID-baserat GET-anrop hämtar itemets geometri och properties.datetime i minnet. Item-ID sparas inte i rapporten.
2. Itemets egen footprint och ett tidsintervall på ±1 sekund kring dess acquisition-tid används som positiv geografisk kontroll. Samma collection, intersects, datetime, limit=1 och fälturval skickas via annonserad GET respektive POST. Båda ska returnera det kända itemet.
3. Den tidigare problematiska händelsefrågan byggs från samma kompletta snapshotbaserade sample index 6 som i minimalfrågediagnostiken. limit sätts till 1; collection, datumintervall och originalgeometri hålls identiska mellan GET och POST.
4. Rapporten jämför HTTP-/JSON-utfall, feature-antal, svarsstorlek, sanerade SHA-256-fingeravtryck samt requeststorlek. links inklusive eventuell next registreras endast som metadata; ingen pagination följs.

Totalt fem Item Search-anrop utöver katalog-/collection-preflight: ett ID-uppslag, två positiva geografiska kontrollfrågor och två identiska händelsefrågor.

## Tolkning

- Positiv footprint-kontroll ger känt item via både GET och POST: geometrifilter fungerar för en geometri som itemet självt täcker.
- Positiv kontroll fungerar via bara en metod: metodspecifik skillnad även i en kontrollerad positiv geometri.
- Positiv kontroll fungerar via båda, men händelsefrågan skiljer sig: skillnaden är knuten till händelsegeometrin/datumfrågan eller dess requeststorlek; rapportens URL-/body-byte och hashvärden används för vidare isolering.
- Båda händelsefrågorna returnerar samma antal: det visar paritet för detta fall, inte att resultatet är komplett eller geografiskt korrekt.
- Identiska svarshashar är en stark indikation på identiska svarsinnehåll, men olika hash behöver inte betyda olika träffmängd (t.ex. metadata-/länkordning kan skilja).
- En kontroll med itemets egen footprint bevisar inte svensk täckning. Den tidigare händelsefrågan är separat och ska tolkas mot sitt eget datum/geografiska område.

status=complete betyder att försöken registrerades, inte att sökningarna lyckades. positive_reference_unavailable betyder att kontrollobjektets geometri/datum inte kunde verifieras; då körs inga geografiska jämförelser.

## Säkerhetsgräns

- Endast metadata och STAC Item Search.
- Högst fem Item Search-anrop; limit=1 på alla.
- Ingen pagination, redirect, asset-, raster-, quicklook- eller pixelåtkomst.
- Item-ID, geometrier och request-/response bodies används endast i minnet.
- Rapporten innehåller endast sanerade statusar, antal, byte, parameternamn och SHA-256-fingeravtryck.
- Inga arkivändringar, Azure-skrivningar eller kundpubliceringar.
- Befintliga resultat, historik och produktionsflöden lämnas oförändrade.

## Körning

Manuellt workflow: .github/workflows/sentinel-stac-geographic-get-post-parity.yml, på main, med confirm_metadata_only=true. Granska artifact och samtliga jämförelser innan någon slutsats om endpointens geografiska filter eller transportstrategi dras.
