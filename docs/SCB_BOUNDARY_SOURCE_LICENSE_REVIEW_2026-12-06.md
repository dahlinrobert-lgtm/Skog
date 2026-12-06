# SCB:s kommungränsgeometrier – källidentitet, licens och analyslämplighet

**Kontrolldatum:** 2026-12-06  
**Omfattning:** read-only granskning av SCB:s publicerade villkor och arkivmanifestet för befintliga kommun-GML.

## Slutsats

SCB:s geodata är officiella myndighetsdata. SCB anger CC0 1.0 för statistik och geodata som publiceras som öppna data i statistikdatabasen och SCB:s geodataplattform. SCB anger även CC0 för sin produkt ”Digitala gränser”. Det räcker däremot inte ensamt för att bevisa att varje historiskt eller separat WFS-endpoint/lager som råkar ligga under domänen `geodata.scb.se` omfattas av exakt samma produktvillkor.

## Källor och vad de faktiskt säger

1. **SCB – användningsvillkor:** statistik och geodata som SCB tillgängliggör som öppna data i statistikdatabasen och geodataplattformen har CC0 1.0.  
   https://www.scb.se/om-scb/om-scb.se-och-anvandningsvillkor/
2. **SCB – Digitala gränser:** koordinatfiler för län, kommuner och regioner i SWEREF99 TM har CC0. SCB beskriver dem uttryckligen som enkla gränser anpassade för tematisering av statistik och säger att de inte är lämpliga för analyser. För exakta gränssnitt hänvisar SCB till Lantmäteriet.  
   https://www.scb.se/hitta-statistik/regional-statistik-och-kartor/regionala-indelningar/digitala-granser/
3. **SCB – WFS-vägledning:** beskriver den dokumenterade öppna WFS-tjänsten på `https://geodata.scb.se/geoserver/stat/wfs` och dess lager för SCB:s statistiska indelningar/avgränsningar.  
   https://www.scb.se/contentassets/302de7b6076847e08e260d112475dfc5/scbs-oppna-geodata-via-wms-och-wfs-tjanster_20250303.pdf

## Identifierad endpoint i vårt arkiv

OneDrive-manifestet `scb_manifest_2016_2026.json` anger:

- källa: SCB WFS
- WFS-version: 1.1.0
- endpoint: `https://geodata.scb.se/mapserver/mapserv.exe`
- MapServer-konfiguration: `/websites/geodata/pmn/mapfile/pmn2.map`
- lager: `Kommun_YYYY`
- CRS: EPSG:3006
- år: 2016–2026

Detta är en annan endpoint än SCB:s dokumenterade öppna WFS på `geoserver/stat/wfs`. Vi har ännu inte verifierat om MapServer-lagret är samma produkt som ”Digitala gränser”, en annan kommungränsprodukt eller ett internt/äldre publiceringslager.

## Geometrisk status för arkiverade filer

Read-only QA av 2024–2026 är dokumenterad i [SCB_MUNICIPAL_BOUNDARIES_2026_READONLY_QA.md](SCB_MUNICIPAL_BOUNDARIES_2026_READONLY_QA.md):

- 290/290 kommuner, exakt kodmängdsmatchning mot SCB:s 2026-kodregister.
- EPSG:3006 och inga null-/tomma geometrier.
- 2024: sex ogiltiga polygongeometrier.
- 2025 och 2026: en ogiltig geometri vardera, Leksand (2029), med självskärning.
- 2026 års SHA-256: `5b4d0d1833ef7ff2a01beed59fa1494cc8350bb901991606d7c830f5fff17121`.
- Ingen originalgeometri har ändrats. `make_valid` utfördes endast som icke-beständig diagnostik.

Antalet koordinater och den tekniska topologikontrollen bevisar inte i sig att gränserna är juridiskt exakta eller lämpliga för rasteranalys. Generaliseringsnivå, kust-/öhantering, hål, topologisk konsistens mellan kommuner och avsedd användning måste bedömas separat.

## Nästa verifieringssteg

1. Hämta WFS `GetCapabilities` för den exakta MapServer-endpointen och identifiera det fullständiga lagernamnet.
2. Hämta `DescribeFeatureType` och tillgängliga metadata för `Kommun_2026`: titel, abstract, ansvarig organisation, källa, referensdatum, skala/upplösning, generalisering och användningsvillkor.
3. Jämför metadata och geometri mot SCB:s publicerade ”Digitala gränser” och, om möjligt, mot en auktoritativ kommungränsprodukt från Lantmäteriet.
4. Om CC0-omfattning eller analyslämplighet inte kan styrkas: begär skriftlig bekräftelse från SCB innan kommersiell lagring, vidare distribution eller kundvisning.
5. Behåll 2024–2026 originalfiler och SHA-256 oförändrade. En eventuell topologireparation ska vara ett separat versionsmärkt derivat med dokumenterad metod och QA.

## Beslutsstatus

- **Verifierat:** SCB:s generella CC0-villkor för öppna geodata i statistikdatabasen/geodataplattformen; CC0 och analysvarningen för produkten Digitala gränser; arkivmanifestets MapServer-endpoint; geometrisk QA av 2024–2026.
- **Inte verifierat:** att arkivets `Kommun_YYYY`-lager är exakt samma produkt som Digitala gränser eller uttryckligen omfattas av den publicerade CC0-deklarationen; att geometrin är lämplig som analysmask för Sentinel-raster; att Leksandsgeometrin kan användas utan separat hantering.
- **Inte gjort:** ingen ny datahämtning, ingen ändring av original, ingen reparation, ingen Azure-write, ingen produktionsimport eller kundpublicering.
