# Sentinel V2 – Ortofoto: ny konto- och metadataevidens 2026-12-17

## Status och beslut

PR [#1660](https://github.com/dahlinrobert-lgtm/Skog/pull/1660) mergad i `ec1eb2ab3a105d00e06d323ccef224cc58a63c7f`. [GitHub-fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50169297443), jobb 154712718428, logg verifierad 161/161 OK. Kund-UI och snapshot CI gröna.

Ägaren rapporterar ny behörighet; medföljande Geotorget-skärmbild visar uttryckligen **Ortofoto Nedladdning** och `https://api.lantmateriet.se/stac-bild/v1`. Detta ersätter tidigare konto-observation (enbart vektor/Geotorget). Kontoentitlement har därmed stöd av användarens skärmbild; autentiserad API-funktion är inte testad. Inga kontouppgifter, bilder, ursprungliga datafiler eller credentials kopieras till GitHub.

[Offentlig produktöversikt](https://geotorget.lantmateriet.se/geodataprodukter/ortofoto-nedladdning-api) kontrollerad via publik sökning, anger avgiftsfri tillgång och att juridisk prövning inte krävs. Äldre/listningsvyer har tidigare varit motstridiga; ingen självständig kontospecifik juridisk bedömning eller rättslig prövningsbeslut har inhämtats. [Produktdokument 2025.02](https://geotorget.lantmateriet.se/dokument/projects/ortofoto-nedladdning/released/2025.02/) bifogat av ägaren (20 sidor, version uppdaterad 2025-09-16 enligt s. 20), anger på s. 18 att produkten är avgiftsfri, Basic eller OAuth2 och att villkor för avgiftsfria produkter som innehåller personuppgifter gäller.

## Villkor – dokumenterad produktinformation, inte slutligt driftsgodkännande

Bifogade [användningsvillkor](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/anvandningsvillkor-for-avgiftsfria-geodataprodukter-som-innehaller-pu.pdf) är 3 sidor, version 1.2, 2026-12-04, DNR LM2025/009269. Avsnitt 3.1 medger kommersiell vidareanvändning under CC BY 4.0 med tydlig produktkälla, Lantmäteriets copyright, uppgift om bearbetning och licens vid spridning. Inte CC0. Avsnitt 3.2 beskriver ansvar för personuppgifter och GDPR; 3.3–3.4 avser FRL-data och ska inte automatiskt läggas på ortofoton. 3.5 gäller behandling inklusive lagring av personuppgifter inom EU/EES med eventuella beslutade undantag och särskilda villkor för USA-ägda molntjänster. Inget ställningstagande till faktisk laglig grund, om specifikt framtida innehåll innehåller personuppgifter, lämplighet hos en viss molnmiljö eller eventuell överföring. Inget kundpubliceringsgodkännande. Produktvillkorsunderlag dokumenterat; faktisk behandlings-/lagringsmiljö och användningsfall ska bedömas separat innan bilddata eller potentiella personuppgifter hämtas.

## Datum- och yttäckningskontrakt (produkt-PDF s. 4–9, 18–19)

| Fält | Dokumenterad innebörd |
|---|---|
| created | Tidpunkt då ortofotot lades på leveranslager |
| datetime | Fotograferingstid för ingående flygbild med störst area i ortofotot |
| start_datetime / end_datetime | Äldsta respektive nyaste ingående flygbildens fotograferingstid |
| flygar | Flygår för huvuddelen av ytan; flera flygår kan förekomma |
| proj:epsg | 3006 för moderna data; 3021 för äldre före 2006, enstaka tidiga år i RT90 |
| upplosning / spektraltyp | Dokumenterad pixelstorlek och spektral variant |
| ingående flygbildsmetadata | Bildidentitet/tidpunkt och polygoner som beskriver sömlinjer |

Dokumenterade item-assets är bildfil (COG) och flygbildsmetadata (GeoJSON). Faktiska collection-ID, fälttyper, länkformat, per-item asset-nycklar och tillgänglig sömlinjemetadata är inte liveverifierade. Dokumentet anger sömlinjer saknas för 2006–2009; 1988–2005 saknas ingående flygbildsmetadata helt. Ett distinkt datum i STAC-item är inte ett bevis för AOI-datum om flera flygbilder bidrar. Vid senare godkänd pilot måste AOI:s täckning och hela relevanta tidsspann etableras utan att gissa; vid osäkerhet abstain. GeoJSON är en asset och ska inte hämtas i första capability-probe. Ortofoton radiometriskt korrigerade, inte kalibrerat Sentinel-radiometrifacit. Före/efter lövsprickning och olika bildgeometrier måste hanteras.

## Offline inventering av ägarens två bifogade utfallsarkiv

Endast Python-standardbibliotek, ZIP CRC, SHP/SHX-header/record-framing samt DBF-schema, räknare och utvalda aggregerade års-/upplösnings-/spektralfält i minnet. Ingen extraktion på disk, native GIS-import, geometri-/koordinatvalidering, AOI-analys, käll- eller assetanrop. De bifogade originalen oförändrade.

| Fil | Byte | SHA-256 | Resultat |
|---|---:|---|---|
| ortofoto-nedladdning-2025.02.pdf | — | 6a1d2774d3bc643aa3714936c1d1e45dd951f51ca9c439dcd92aa5e5ecec9876 | Text läst, 20 sidor |
| anvandningsvillkor-for-avgiftsfria-geodataprodukter-som-innehaller-pu.pdf | — | 419182cf6d1d092ca4d00676fe7436208f9a3a87a6da937c152659d5b2d8543d | Text läst, 3 sidor |
| utfall_ortofoto_arsvis_from2006.zip | 226449 | 0419efc0781642586369d6f02be0969c26df66bf3d4474831beded1c896dce44 | CRC OK; 105 medlemmar, 21 shapefile-grupper (2006–2026), 806 poster |
| utfall_ortofoto_shape.zip | 8558 | c1b61cea00ba1b5a34d4e2dd59902bb29934374ea53fce3147d0884db0f9413d | CRC OK; 5 medlemmar, 1 shapefile-grupp 2026, 21 poster |

Båda: exakt PRJ-text deklarerar EPSG:3006; shapetype 5 (Polygon); SHP/SHX deklarerade filstorlekar, framing och index-offset/längd kontrollerade per record mot DBF count; DBF har noll markerade borttagningar. Årsarkivet: `flygfoto_a, omrplan, upplosning, spektralty, katalog`; 806/806 flygfotoår matchar mapparna. Upplösningsfördelning 0,25 m: 271; 0,5 m: 241; 0,16 m: 233; 0,4 m: 61; spektraltyp rgb 239, cir 273, 4kan 294. Årsvisa count 2006–2026 i ordning: 56,72,53,37,26,29,34,33,30,41,27,42,32,43,31,44,33,50,36,45,12. Säsongsarkivet: `OMRPLAN,pixel`; 17 poster 0,16 m och 4 poster 0,4 m. Inga katalogvärden, koordinater, personuppgifter eller råposter publiceras i detta underlag.

De två arkiven är utfall/täckningsindex, inte ortofotobilder eller exakta fotograferingsdatum, och inte nödvändigtvis disjunkta (2026 ingår i båda); poster får inte summeras till unika bildområden eller reference labels. Ursprungskälla enligt ägarens filer och produktbeskrivning; ingen leverantörssignerad hash, aktualitet, polygoninnehåll, nationell fullständighet eller faktisk AOI-täckning verifierad. Inget bevis på oberoende positiv avverkning eller negativ stabilitet. Referensinventarium fortfarande 0/0.

Ägaren angav även [produktstöd](https://www.lantmateriet.se/geotorgetproduktstod), [bildförsörjningsprogram](https://www.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/Bildforsorjningsprogram/), [webbkarta 1](https://webgisportal2.lantmateriet.se/portal/apps/experiencebuilder/experience/?id=4efbafe918d34a39b16c603144941c6e), [webbkarta 2](https://webgisportal2.lantmateriet.se/portal/apps/experiencebuilder/experience/?id=89c7c1271e93476b96cfd9d8154cf262). Länkarna registrerade som vägledning; inga kartlager eller livekartinnehåll verifierade nu.

## Nästa konkreta grind

Kontoentitlement observerad och produktvillkorsdokument identifierat. Föreslå separat ägargodkännande för att **förbereda** lokal read-only STAC capability-probe (ingen livekörning i denna PR). Särskilt: välj betrodd lokal miljö, bekräfta att den tänkta metadata-only behandling/lagring och kontots villkor är lämpliga. Föreslagen gräns: max tre GET mot exakt HTTPS-host/api-path root, conformance, collections (dokumenterade/annonserade länkar, inga externa redirect, max en sida vardera), max 1 MiB per svar, 15 s per anrop och 60 s total, ingen automatisk retry/pagination. Kontots befintliga Basic eller OAuth2-åtkomst måste verifieras separat utan secrets i loggar eller repo; lokal konsol/secret-inmatning endast vid senare separat godkännande. Endast schema, aggregate count och godkända collection-ID; inga raw body, asset-URL, koordinater, användaruppgifter eller osanerade fel. Stoppa vid osäkerhet; ingen search/items/asset/GeoJSON/COG, AOI eller bild. Dessa budgetar är förslag, inte implementerade eller körda.

Efter grön CI och godkänd live capability: särskilt avgränsad metadata-täckningspilot med maximalt 5 potentiella positiva + 5 möjliga kontroller i Luleå/Boden-kustområdet (ej utvalda) med utfallsarkiven som preliminär urvalsram. Native geometri/topologi fortfarande HOLD; ingen live spatial behandling eller ny native installation. Separat beslut om asset-metadata, faktisk bildåtkomst, granskning, modellutvärdering och kundanvändning. F03/F04, Expat/native HOLD, Norrbotten-topologi, nationell land/vattenreferens och 3 747 Satmosaik-poster oförändrade. Inga nya order, autentiserade anrop, pixels, Azure eller produktionsändringar.
