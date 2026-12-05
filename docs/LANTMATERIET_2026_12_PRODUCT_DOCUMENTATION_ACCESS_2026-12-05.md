## 2026-12-05 – Lantmäteriets publika STAC-rot och förklaring till tom exempelfil

- Den publika STAC-roten `https://api.lantmateriet.se/stac-vektor/v1` svarar med en STAC Catalog för Lantmäteriets vektordata. Katalogbeskrivningen anger CC BY 4.0 för avgiftsfria vektordata och förklarar samtidigt att vissa informationsmängder kräver juridisk prövning enligt fastighetsregisterlagen och/eller GDPR samt godkännande av särskilda användningsvillkor.
- STAC-roten länkar till `/collections`, `/search`, `/queryables` och OpenAPI-beskrivningen. I denna kontroll gick det att läsa katalogroten men inte att läsa collections-/OpenAPI-innehållet via webbläsarverktyget. Det är därför inte verifierat vilka schema-/objekttypsdetaljer som exponeras där.
- Lantmäteriets officiella PDF i exempelfilens katalog säger uttryckligen att produktdokumentationen för Fastighetsindelning Nedladdning, vektor 2026.12 har flyttats till Geotorget och att exempelfilen är tom eftersom produkten kräver ändamålsprövning för åtkomst. Detta förklarar varför den publika exempelfilen inte kan användas för att inspektera verkliga features.
- Lantmäteriets produktnyhet anger hård övergång: 2021.10 och 2025.02 avvecklades 30 november 2026 och 2026.12 blev tillgänglig i produktion 1 december 2026 via STAC.
- Rättighetsreferensen LM2026/171968 är redan dokumenterad i repot som bifallen för den specifika ansökan och det beskrivna ändamålet. Den ska inte blandas ihop med den publika katalogens generella beskrivning eller användas som stöd för Fastighetsindelning Direkt/OAPIF, obegränsad rådatahistorik eller framtida bolagsövertagande.
- Källor: [STAC-katalogrot](https://api.lantmateriet.se/stac-vektor/v1), [Lantmäteriets exempelfilskatalog och PDF](https://www.lantmateriet.se/geodata_data/demodata_testdata/Testdata/Fastighetsindelning/Dokumentationen%20har%20flyttats%20till%20Geotorget/Dokumentationen%20har%20flyttats%20till%20Geotorget%20Fastighetsindelning.pdf), [produktnyhet om övergången](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/paminnelse-om-hard-overgang-mellan-versioner-av-fastighetsindelning-nedladdning-vektor/).

---

# Lantmäteriet Fastighetsindelning Nedladdning, vektor 2026.12 – dokumentationskontroll

**Kontrolldatum:** 2026-12-05  
**Omfattning:** Officiell produktinformation, åtkomst-/leveransmetadata och tillgänglighet för den detaljerade 2026.12-produktdokumentationen.  
**Arbetssätt:** Endast läsning av offentliga Lantmäteriet-sidor. Ingen autentisering, beställning, API-åtkomst eller nedladdning av skyddat material har gjorts.

## Verifierat i officiella källor

1. Lantmäteriet anger att version 2026.12 ersätter 2021.10 och 2025.02 och blev tillgänglig från 1 december 2026 via STAC-API. Den nya informationsmodellen kräver förberedelse inför övergången.  
   Källa: [Påminnelse om hård övergång, 22 oktober 2026](https://www.lantmateriet.se/sv/geodata/vara-produkter/Produktnyheter/Fastighetsinformation/paminnelse-om-hard-overgang-mellan-versioner-av-fastighetsindelning-nedladdning-vektor/).

2. Den officiella Geotorget-produktvyn anger:
   - produkt: Fastighetsindelning Nedladdning, vektor
   - API: STAC
   - åtkomstpunkt: `https://api.lantmateriet.se/stac-vektor/v1`
   - format: GeoPackage
   - licensavgift: 0,00 kr
   - juridisk prövning: Ja
   - villkor: hänvisning till användningsvillkor för värdefulla datamängder som innehåller personuppgifter
   - uttrycklig reservation: gränserna i produkten är inte juridiskt gällande.
   
   Källa: [Geotorget – produktvy/version 2026.12](https://geotorget.lantmateriet.se/geodataprodukter/fastighetsindelning-nedladdning-vektor-api?page=F%C3%B6r%C3%A4ndringsf%C3%B6rteckning.html&version=2026.12&view=dokumentation).

3. Lantmäteriets demodatasida anger att exempelfilen för 2026.12 är en tom GeoPackage som visar filstrukturen; demodata med verkliga objekt erbjuds inte för den nya produkten på den sidan. Sidan anger också att demodata som listas där är avsedd för test och utvärdering och att kommersiell verksamhet eller vidareförädling/spridning kräver avtal. Den senare formuleringen gäller demodata och ska inte utan vidare tolkas som fullständiga villkor för den beställda 2026.12-produkten.
   
   Källa: [Lantmäteriet – Demodata](https://www2.lantmateriet.se/sv/geodata/vara-produkter/produktsupport/demodata/).

## Dokumentationsåtkomst och begränsningar

- Länken till den detaljerade 2026.12-dokumentationen och förändringsförteckningen öppnar Geotorget, men den dokumentationsvyn returnerar i den här kontrollen endast meddelandet att JavaScript måste tillåtas. Innehållet i de detaljerade avsnitten kunde därför inte läsas eller verifieras.
- Den offentliga produktvyn exponerar produktmetadata och en innehållsnavigering (Fastighetsindelning och Förändringsförteckning), men inte de faktiska objekttypsdefinitionerna, attributtabellerna eller översättningstabellen i läsbar form.
- Geotorgets sökindex visar en versionsväljare där 2026.12 fortfarande etiketteras ”Kommande”, samtidigt som Lantmäteriets daterade produktnyhet anger att versionen blev tillgänglig 1 december 2026. Vi behandlar därför den daterade produktnyheten som belägg för lanseringsdatumet och noterar att produktvyns versionsetikett inte är synkroniserad i det indexerade utdraget.
- Äldre dokumentation för 2025.02/2021.10 finns offentligt, men den används inte som normerande semantik för 2026.12. Den får endast användas som historisk jämförelse när förändringsförteckningen har verifierats.

## Konsekvenser för Skog

- Avgiftsfrihet är inte samma sak som obegränsad rätt att använda, vidareförädla, lagra eller visa uppgifterna kommersiellt. Juridisk prövning och tillämpliga användningsvillkor måste hanteras separat från teknisk API-åtkomst.
- Produkten ska behandlas som kart-/registerinformation för överblick och analys, inte som juridiskt bindande fastighetsgränsunderlag.
- Geometrisk överlappning i våra 17 paket kan inte klassas som tillåten eller felaktig utifrån den produktöversikt som gick att läsa. Vi behöver de fullständiga 2026.12-definitionerna och förändringsförteckningen innan semantisk klassning.
- Ingen geometri ska repareras, unioneras eller dedupliceras på grundval av denna dokumentationskontroll.

## Nästa konkreta steg

1. Hämta eller exportera de detaljerade 2026.12-avsnitten **Fastighetsindelning** och **Förändringsförteckning** från Geotorget med en behörig webbläsarsession och lägg dem som underlag i projektet.
2. Extrahera objekttyper, attribut, identitetsregler, urvalsregler och översättningar från föregående version.
3. Mappa först de objekttyper som förekommer i de 7 501 polygonöverlappen och de tre traktyteöverlappen.
4. Separat: verifiera vilka användningsvillkor som gäller för den avsedda kommersiella tjänsten. Ingen slutsats om kundvisning eller vidareförädling dras enbart från att licensavgiften visas som 0 kr.

## Ingen ändring av drift eller data

Denna kontroll har inte ändrat produktionskod, import, historik, källdata, Azure, Supabase, kundvisning eller schemalagda körningar.
