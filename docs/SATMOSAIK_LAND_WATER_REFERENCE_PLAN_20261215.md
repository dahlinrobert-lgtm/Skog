# Satmosaik land-/vattenreferens – genomförbarhetsprövning 2026-12-15

## Utgångsläge och avsikt

[Rike #15](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49643750644) verifierar administrativ lagertäckning, inte svensk landyta. Denna fas väljer en kandidat för en separat geometrisk mark-/vattenreferens för **metadata-QA**, inte fastighets- eller kundvisning. Ingen leverans har beställts, autentiserats eller hämtats. Detta är en dokumenterad plan, inte en implementerad validator.

## Kontroll av offentliga produktbeskrivningar (2026-12-15)

| Kandidat | Dokumenterad grund | Begränsning / beslut |
|---|---|---|
| Topografi 1M | [Produktbeskrivning, 2023.02](https://geotorget.lantmateriet.se/dokument/projects/topografi-1m-nedladdning-vektor/released/2023.02/) anger CC0 och 1:500 000–1:1 000 000 | Grov kartografisk översikt; inte slutlig strandlinjereferens. |
| Topografi 50 | [Produkt 2026.05](https://geotorget.lantmateriet.se/dokument/projects/topografi-50-nedladdning-vektor/released/2026.05/) anger CC0, veckovis uppdatering och 1:15 000–1:50 000; [åtkomst och leverans](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/atkomst-och-leverans.html) anger län/rike, GeoPackage, EPSG:3006; [objekttyper](https://geotorget.lantmateriet.se/dokumentation/GEODOK/76/latest/informationsinnehall/tema-mark.html) anger mark- och vattenklasser | Förstahandskandidat för **grov QA**, inte godkänd dataleverans. Generalisering: vattendragsytor ca 17 m och bredare, sjö/anlagt vatten ca 850 m² och större; öar kan utelämnas. Hav redovisas också ut mot ekonomisk zon; måste begränsas till verifierad administrativ yta. |
| Topografi 10 | [Geotorget](https://geotorget.lantmateriet.se/geodataprodukter/topografi-10-nedladdning-vektor) anger 1:1 000–1:20 000, avgiftsfri men juridisk prövning och särskilda villkor för värdefulla datamängder med personuppgifter | Högre geometrisk detalj än Topografi 50; separat behörighet och rättighetsgranskning krävs; inte godkänd. |
| SCB | [Land- och vattenarealer 2026](https://www.scb.se/hitta-statistik/statistik-efter-amne/boende-bebyggelse-och-mark/markanvandning/land-och-vattenarealer/) och [framställningsbeskrivning](https://www.scb.se/contentassets/e4f47ca7e71d4bcd94513446a092849f/mi0802_staf_2026a01_v1_20260129.pdf) utgår från Topografi 10, mark/vatten och administrativ yta i SWEREF99 TM | Referens för aggregerad rimlighet, inte polygonleverans eller statistiskt oberoende källdata; skala/tid kan ge skillnader. |

Topografi 50 uppges vara generaliserad från Topografi 10. Den är en separat geometrisk produkt jämfört med Rike, men inte en oberoende myndighetsmätning. Offentligt CC0-besked för produkten är lovande, inte verifiering av den faktiska leveransens licens, innehåll eller behörighet. Rike har separat STAC-deklaration CC-BY-4.0 och kräver egen rättighets-/attributionsgranskning. Inget av besluten godkänner kundpublicering.

## Avgränsad pilot – kräver nytt uttryckligt godkännande

1. Välj ett kustlän, förslagsvis Norrbottens län (kust/skärgård och inland), inte hela Sverige. Inventera leveransalternativ och deklarerade storlekar, dokumentversion, licens och markerade lager före beställning. Ingen ny åtkomst med befintliga Rike-credentials utan separat godkännande. Avbryt om storlek/format/åtkomst inte kan begränsas eller om villkoren inte överensstämmer.
2. Upprätta eget read-only offline-kontrakt för exakt privat leverans: SHA-256, datum/version, ZIP CRC, kontrollerad extraktion utan sökvägsflykt, SQLite integrity_check, GeoPackage schema, EPSG:3006 och 2D giltiga polygoner. Tillåt endast granskad marktabell, kända objekttyper och kända kod/namn-par. Ingen rågeometri, identifierare eller credentials i logg; okända typer, NULL, saknade områden, byteändring och misslyckad overlay stoppar. Överför inte Rike-kodens 1 m² tolerans automatiskt till en annan datakälla/skala.
3. Separera kända vattentyper enligt produktdokumentation: Hav 2631, Sjö 2632, Vattendragsyta 2633, Anlagt vatten 2634. Glaciär 2635 och ej karterat område 2648 får uttrycklig egen kategori, inte tyst vatten eller land. Övriga markklasser kräver explicit granskat schema/allowlist. Använd inte hydrolinjer som godtyckligt buffrade vattenpolygoner. Verifiera att öar/hål bevaras; ingen make_valid, snap, simplifiering eller originalreparation.
4. Redovisa positiva klassade land-, vatten-, glaciär- och okända ytor inom verifierad referensgräns; utanför gränsen separat. Klipp havets utbredning till den gränsen. Kontrollera partitionen med faktisk union, positiva skärningar och luckor; saknad kartering är okänd, inte land. Jämför kommun/länsummeringar med SCB:s publicerade 2026-arealer, som separat referens men med explicit skillnad i generalisering, tidpunkt och definition. Granska avvikelser och definiera en ny empiriskt motiverad kvalitetsgräns innan nationalisering.
5. Positiva/negativa syntetiska testfall före pilot: kust, ö i vatten, sjö inom land, glaciär, okänd klass, fel CRS, dubbla eller överlappande ytor, saknad täckning, trasig geometri och avbruten körning. Testa också att utanför riksgränsen aldrig klassas som svenskt land.
6. Om länspilot godkänns, begär separat beslut för rikstäckande godkänd leverans och resursbudget. Först då privat jämförelse mot Satmosaik-originalet (3 747 metadata-/footprintposter, 434 utan WKID); behåll samtliga giltiga ring-/axelhypoteser och redovisa land/vatten/okänd, inte en automatiskt vald hypotes. Grov vatten-/land-QA kan flagga plausibilitet men ska aldrig bevisa pixelinnehåll, bilddatum eller leverantörens hörnordning. Historisk metadata 2004–2025 mot aktuell geografi med tidsbegränsning. Saknat WKID förblir saknat.

## Genomförandestatus

- Rike #15 verifierad i GitHub-logg: administrativ union klar, inte land-/vattenmask.
- Offentliga produktbeskrivningar granskade: Topografi 50 föreslagen, Topografi 10 alternativ efter separat granskning.
- Ny leverans, licens för faktisk leverans, autentisering, storlek, geometri och pilotresultat: EJ verifierade.
- Offline-kod och testning: planerade efter val av pilotens leveranskontrakt.
- Ingen automatisk hämtning, Azure-skrivning, produktionsintegration, pixel-/rasterhämtning eller kundpublicering.

**Nästa arbetssteg:** projektägaren beslutar om en enda begränsad Topografi 50-länspilot (förslagsvis Norrbotten) eller tillhandahåller privat behörigt erhållen GeoPackage med licens/leveransmetadata. Inga kundrättigheter eller landgränser anses godkända genom denna plan.
