# Rättighetsbedömning – Lantmäteriet Ortnamn Nedladdning, vektor

**Granskad:** 2026-11-30  
**Omfattning:** Produkten Ortnamn Nedladdning, vektor (STAC collection `ortnamn`, item `ortnamn_se`). Bedömningen omfattar inte andra Lantmäteriet-produkter, kartbakgrunder eller fastighetsinformation.

## Underlag

1. Geotorgets produktsida anger att produkten är avgiftsfri, tillgänglig via STAC API och kan integreras i egna system:  
   https://geotorget.lantmateriet.se/geodataprodukter/ortnamn-nedladdning-vektor-api
2. Gällande produktdokumentation är version 2025.02. Den beskriver användningsområdet och att ortnamnen uppdateras veckovis:  
   https://geotorget.lantmateriet.se/dokument/projects/ortnamn-nedladdning-vektor/released/2025.02/
3. Lantmäteriets användningsvillkor för värdefulla datamängder, DNR LM2025/009266, version 1.0, 2025-02-01, anger CC BY 4.0 och uttryckligen rätt att använda, sprida, bearbeta, modifiera och bygga vidare på informationen även kommersiellt. Vid publicering/spridning ska produktnamn, ©Lantmäteriet, uppgift om bearbetning (om sådan skett) och CC BY 4.0 anges:  
   https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/anvandningsvillkor_for_vardefulla_datamangder.pdf
4. Lantmäteriets avgifts- och leveransinformation beskriver Ortnamn Nedladdning, vektor som rikstäckande GeoPackage i SWEREF 99 TM (EPSG:3006), med kommunkod och koordinater för textplaceringen:  
   https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/avgifter_och_leveransinformation_for_geodata.pdf

## Bedömning

- **Teknisk åtkomst:** Verifierad genom autentiserad STAC-nedladdning 2026-11-13. En nationell GeoPackage med 990 073 objekt har inspekterats read-only.
- **Kommersiell användning:** Tillåten enligt CC BY 4.0 för den exakta produkten, med föreskriven attribution.
- **Bearbetning och härledda sökindex:** Tillåten enligt CC BY 4.0, med bibehållen attribution och information om bearbetning.
- **Lagring och historik:** Kopiering och lagring omfattas av rätten att använda informationen enligt CC BY 4.0. Bevara källversion, hämtningstid, produktidentitet och kontrollsumma för spårbarhet.
- **Kundvisning och vidare distribution:** Tillåten enligt CC BY 4.0 med föreskriven attribution. Denna bedömning gäller ortnamnsprodukten, inte andra Lantmäteriet-produkter eller kartbakgrunder som eventuellt används tillsammans med den.
- **Attribution som ska visas eller länkas i kundgränssnittet:**  
  `Källa: Ortnamn Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0.`  
  Attributionen ska anpassas om produkten visas utan bearbetning.
- **API och säkerhet:** STAC-autentisering får inte ske i webbläsaren. Inga API-nycklar eller kontouppgifter får läggas i Git eller klientkod. Kundappen ska konsumera ett separat, kontrollerat sök-API eller ett publicerat sökindex.
- **Personuppgifter:** Produktbeskrivningen avser geografiska namn och textplaceringskoordinater. Behåll normal integritetskontroll av fält och eventuella kompletterande attribut; dra inte slutsatser om personuppgifter från produktnamnet ensamt.

## Tekniska begränsningar som ska bevaras

- Källkoordinaterna är i EPSG:3006 och avser textplacering på kartan. De måste transformeras till WGS84 server-side före användning i Leaflet.
- En ortnamnspunkt får inte beskrivas som ortens exakta centrum, gräns eller fastighetsläge.
- `kommunkod` ska bevaras som fyrsiffrig sträng. Kommunnamn kräver en separat, versionssatt kod-/namnreferens; hitta inte på kommunnamn från ortnamnsposter.
- `detaljtyp` bevaras som källkod tills aktuell officiell kodlista har mappats och verifierats.
- `lopnummer` och `source_row_index` får inte användas som beständig applikationsidentitet. Ett sökresultat kan ha en sessionslokal nyckel, men bevakningsområdet ska lagra vald WGS84-position och användarens eget områdesnamn – inte en förmodat stabil källnyckel.

## Beslut och avgränsning

Källans rättighetsgrind kan sättas till **villkorad kundvisning med attribution och korrekt källomfattning**. Detta är inte ett generellt godkännande av alla Lantmäteriet-data.

Detta PR lägger endast till en testbar sökdomänmodul och dess kontrakt. Ingen nationell geodata kopieras till GitHub, ingen API-nyckel exponeras, ingen kundendpoint skapas och ingen kundvisning aktiveras.

## Nästa steg

1. Skapa och verifiera en separat kommunnummer–kommunnamn-crosswalk, helst från en auktoritativ administrativ referens.
2. Bygg ett kompakt, versionssatt sökindex eller server-side endpoint från den befintliga OneDrive-GeoPackage-filen.
3. Transformera EPSG:3006 till EPSG:4326 i backend och testa kända kontrollpunkter.
4. Integrera kommunväljare och ortnamnsautocomplete i kundformuläret med tydlig attribution.
5. Liveverifiera att val av ort fyller i latitud/longitud, att användaren kan justera punkten och att befintlig radie-/Supabase-logik fungerar oförändrad.
