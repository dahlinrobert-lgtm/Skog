# Skogskoll: fastighetssökning via Lantmäteriet

## Beslut

Använd Lantmäteriets officiella **Fastighetsindelning Direkt (OAPIF)** för en framtida sök- och geometriintegration. Bygg inte produktionsflödet på den interna endpoint som Min karta använder.

Produktinformation: https://geotorget.lantmateriet.se/geodataprodukter/fastighetsindelning-direkt-api  
API-bas: `https://api.lantmateriet.se/ogc-features/v1/fastighetsindelning`

Lantmäteriet anger att produkten är avgiftsfri, uppdateras dagligen och kräver beställd API-behörighet samt juridisk prövning/användningsvillkor. Geometrierna är översiktsunderlag och fastighetsgränserna är inte juridiskt gällande.

## Rättighets- och åtkomststatus 2026-12-06

Lantmäteriets avgiftsdokument 2026, version 2.32 (2026-10-20), anger för **Fastighetsindelning Direkt**: OGC API-Features, SWEREF 99 TM (EPSG:3006), licensavgift 0 kr. Produkten omfattas samtidigt av juridisk prövning enligt fastighetsregisterlagen och GDPR samt särskilda användningsvillkor som måste godkännas.

Geodatasupportens mejlsvar 2026-10-30 om Skogskolls planerade kommersiella tjänst anger:
- Kommersiell användning är inte utesluten, men slutligt besked kräver formell ändamålsprövning.
- Lagring av geometri, bearbetning och kundvillkor ska prövas efter ansökan.
- Extern molnlagring/-behandling kräver särskilt beslut.
- Själva Fastighetsindelning Direkt uppgavs vara avgiftsfri.

Beslut LM2026/171968 gäller **Fastighetsindelning Nedladdning, vektor**. Det är ett bifall för den separat beskrivna nedladdningsprodukten, inte för OAPIF, och ger inte automatiskt behörighet eller rättigheter för OAPIF. Se `docs/rights-and-restrictions-matrix.md` och handover för det beviljade användningsområdet och villkoren. Förväxla inte heller Fastighetsindelning Direkt (OGC API-Features) med Fastighet och samfällighet Direkt inom Fastighetsinformation Direkt (REST), som har transaktionsavgifter.

**Status:** OAPIF är inte godkänd för Skogsspan ännu. Ingen separat OAPIF-ansökan/ändamålsprövning eller slutligt beslut har identifierats i tillgängligt underlag. API-behörighet och autentiserad anslutning är inte testade. API-nycklar ska ligga på serversidan, inte i webbläsaren.

Före implementation ska ansökan uttryckligen beskriva kommersiell abonnemangstjänst, sökning/hämtning av geometri, lagring som bevakningsområde, CRS-/formatbearbetning, kombination med andra datakällor, molnleverantör/region, retention/historik, kundvisning/export och attribution. Begär särskilt beslut för extern molnlagring. Se `docs/LANTMATERIET_FASTIGHETSINDELNING_DIREKT_RIGHTS_REVIEW_2026-12-06.md`.

---

## Föreslaget användarflöde

1. Användaren söker på kommun, trakt och fastighetsbeteckning.
2. Appen visar kandidater med full beteckning och kommun, så att användaren kan välja rätt fastighet.
3. Backend hämtar områdesgeometrier för vald registerenhet.
4. Alla delområden visas på en karta. Användaren kan granska och bekräfta dem innan de sparas som bevakning.
5. Bevakningen lagras som Polygon/MultiPolygon i WGS84/EPSG:4326; flera fristående delar ska inte tappas bort.
6. Manuell GeoJSON-import finns kvar under Avancerat som reserv.

## Säkerhets- och CRS-krav

- **Inga API-nycklar i webbläsaren.** Autentisering och anrop till Lantmäteriet ska ske från en serverfunktion/proxy som kontrollerar behörighet.
- Kontrollera CORS, autentiseringsmetod, samtliga användningsvillkor och godkänd användning innan integration aktiveras.
- Läs CRS från OGC API-svaret/headers och dokumentationen. Koordinater i storleksordningen hundratusentals och miljoner är projicerade koordinater, inte longitud/latitud.
- Anta inte EPSG:3006 enbart från koordinatstorleken. Verifiera det uttryckligen och transformera med ett testat CRS-bibliotek.
- Lägg till tester med kända kontrollpunkter i Västerbotten/Norrbotten, validera polygonernas giltighet och kontrollera att resultatet hamnar på rätt plats innan lagring.
- Om samma registerenhet har flera områdesnummer ska geometridelarna samlas i MultiPolygon eller sparas som flera sammanhängande geometrier med gemensamt fastighets-ID.
- Visa tydligt att geometrierna är vägledande och inte juridiskt bevis på ägande eller exakt gräns.
- Spara datakälla, hämtningstid, källans objektidentitet och eventuell version/tidsstämpel så att en ändrad geometri kan upptäckas senare.

## Nuvarande status

Den statiska Skogskoll-prototypen sparar områden endast i webbläsarens localStorage. Den har ingen serverfunktion, ingen Lantmäteriet-behörighet och ingen automatisk fastighetssökning. Nästa implementeringssteg som kräver extern förutsättning är att ordna API-behörighet och godkänd användning. Därefter kan serveradapter och UI kopplas ihop utan att exponera hemligheter i klienten.

## Produktbeslut 2026-12-08 – neutral fastighetsredovisning

Fastighetssökningen ska hjälpa användaren att hitta och välja sitt bevakningsområde. Den ska inte presentera Skogskolls geometriska matchning som ett beslut om juridiskt korrekt fastighet eller gräns.

När en händelse senare redovisas mot flera fastigheter ska kundvyn visa alla kvalificerade fastighetsreferenser med överlappsarea och andel av händelsepolygonen. Ingen fastighet utses till ”rätt” fastighet. En föreslagen presentationsgräns på 1 m² får användas först efter validering; mindre råa överlapp bevaras. Källhänvisning ska skilja Lantmäteriets fastighetsunderlag från Skogskolls egen beräkning och Skogsstyrelsens händelsegeometri.

## Fastighetssökrutan – genomförbarhet och beroenden

Kundsidans skogskoll/index.html innehåller redan en platshållare för fastighetspolygon och beskriver sökning på fastighetsbeteckning. Det finns ännu ingen fungerande fastighetssökning, serverfunktion eller ansluten Lantmäteriet-resolver i kundflödet.

Den avsedda vägen är fortsatt Fastighetsindelning Direkt (OAPIF), inte Min kartas interna endpoint. Följande måste ske före riktig sökning:

1. Separat formell OAPIF-ändamålsprövning och skriftligt beslut för kommersiell tjänst, sökning, geometrihämtning, kombination med andra källor, kundvisning/export och lagring av användarvalt bevakningsområde.
2. Särskilt besked om extern molnlagring/-behandling samt retention/historik och attribution.
3. Beställd OAPIF-produktbehörighet och systemkonto för serveranrop. Beslut LM2026/171968 gäller Fastighetsindelning Nedladdning, vektor och ger inte OAPIF-behörighet.
4. Verifiera aktuell autentisering, collections/queryables, sökbara fält, filter, pagination, begränsningar och CRS mot den behöriga produktversionen.
5. Bygg en serverbaserad adapter/proxy som håller hemligheter på serversidan, kontrollerar användning och returnerar endast tillåtna kandidatfält/geometrier.
6. Koppla UI: sök kommun + fastighetsbeteckning, visa kandidatlista, låt användaren välja, visa samtliga geometrier på karta och låt användaren uttryckligen bekräfta bevakningsområdet innan det sparas.
7. Testa CRS-transformation, geometri-/delområdesbevarande, fel/timeout, pagination, åtkomstisolering och källproveniens.

**Vad kan göras före beslut?** UI-skal/prototyp kan byggas utan nätverksanrop, med sökfält tydligt markerat som inaktivt och syntetiska testdata endast i testmiljö. Ingen verklig sökning, datahämtning eller kundlagring av OAPIF-geometri får aktiveras. Befintlig radiebevakning och manuell GeoJSON-import ska finnas kvar.

**Bedömning:** sökrutan som gränssnitt är nära; en fungerande myndighetskopplad sökning är beroende av OAPIF-beslut, systembehörighet och serveradapter och är därför inte redo att aktiveras ännu.
