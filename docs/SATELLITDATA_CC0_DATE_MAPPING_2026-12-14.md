# Satellitdata 2.0 – kundtjänstbesked 2026-12-14

Källa: mejl från Skogsstyrelsens kundtjänst återgivet av projektägaren i chatten 2026-12-14. Originalmejlets headers och bilagor har inte granskats. Detta är en saklig sammanfattning, inte ett publicerat produktavtal.

## Bekräftat i beskedet

- Kundtjänsten bekräftar projektets tolkning av ImageYear (mosaikens årsangivelse) och ProductionDate (produktframställning, inte pixelns observationstid; mejlet stavar fältet ProduktionDate).
- Mission anger endast övergripande datakälla (Landsat, SPOT eller Sentinel-2), inte komplett scenproveniens.
- Datasetet uppges vara licensierat med CC0 av Lantmäteriet. Projektets licensbedömning för detta dataset: intern analys, lagring, bearbetning, kommersiell återanvändning och distribution tillåtna enligt [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.sv), med sedvanliga reservationer för andra rättigheter. Rekommenderad källangivelse och proveniens bevaras. Beskedet utsträcks inte till andra produkter eller framtida metadata utan kontroll. Tekniska åtkomstvillkor, belastning och eventuell tredjepartsrätt måste bedömas separat.
- 2026 års data väntas sannolikt produktionssättas först 2027; ingen fast leveranstid.

## Väntande extern leverans

Kundtjänsten avser att återkomma med en textfil som kopplar år och index till datum. Filen är ännu inte mottagen. Ett framtida datumband övervägs (dagnummer, unixday eller datumsträng), möjligen under vintern, utan leveranslöfte. Befintlig tjänstmetadata rapporterade redan fem band; beskedet om ett femte band får därför inte tolkas som verifierad bandordning eller schemaändring.

Tidigare katalogaudit: 22 årsobjekt 2004–2025; band 4 dokumenterat som metadataindex motsvarande mosaic_index i .dim. Se [fältgranskning](SENTINEL_IMAGESERVER_PRODUCTIONDATE_REVIEW_2026-12-09.md) och [katalogaudit](SENTINEL_IMAGESERVER_LIVE_CATALOG_AUDIT_2026-12-07.md).

## Nästa steg och grindar

1. Vid mottagande: bevara originalfil, leveransdatum, källa och SHA-256; kontrollera licensomfattning, format, årstäckning, nyckelunikhet (år/index), datumsemantik, NoData, okända index och eventuell versionskoppling till mosaiken. Saknade eller tvetydiga datum ska förbli okända.
2. Utforma offline datumtolkare med syntetiska tester; ingen gissning av index eller observationstid.
3. Separat uttryckligt godkännande före begränsad pixelpilot; verifiera bandordning, upplösning, indexparitet och datum mot källan. Observationsdatum är inte avverkningsdatum.
4. Utvärdera historiska förändringar och eventuell Azure-arkivering först efter pilot, belastnings- och kostnadsbedömning. Copernicus fortsätter som separat spår för aktuell bevakning. Historisk mosaik är inte oberoende facit för satellitbaserade avverkningsetiketter.

Ingen ny pixel-/raster-/assetåtkomst, Azure-write, produktionsmonitor, larm eller kundpublicering godkänns av denna dokumentationsändring. Historik bevaras; första baslinjen får inte skapa historiska larm och ofullständiga körningar får inte orsaka falska borttagningar.
